pub mod media {
    use super::*;
    use crate::media::Shot;
    use yapfast_core::application::{GifPicture, GifView};
    // `column!` comes in through `use super::*` as well, and the prelude has
    // another one named the same: import it explicitly to pick this one.
    use iced::widget::{column, scrollable, text_input};
    use std::{io::Write, time::Duration};

    #[derive(Debug,Clone)]
    pub enum Input {
        Open(ProfilePicture), Close, Browse, Type(String), Search(u64), Term(String),
        Popular, More, Pick(String,String), Recent(usize),
        Ready(u64,Result<Arc<tempfile::NamedTempFile>,String>),
    }
    fn msg(input: Input) -> Message { message(Event::Media(input)) }
    #[derive(Default)]
    pub(super) struct Picker {
        pub(super) kind: Option<ProfilePicture>,
        browsing: bool, query: String, serial: u64, pending: bool,
        error: Option<String>, file: Option<Arc<tempfile::NamedTempFile>>,
        asked: Vec<(String,u32,u32)>, offset: usize,
    }
    fn next() -> u64 {
        use std::sync::atomic::{AtomicU64,Ordering};
        static ID: AtomicU64 = AtomicU64::new(1);
        ID.fetch_add(1,Ordering::Relaxed)
    }

    fn temporary(data:&[u8]) -> Result<Arc<tempfile::NamedTempFile>,String> {
        let mut f=tempfile::NamedTempFile::new().map_err(|e|e.to_string())?;
        f.write_all(data).map_err(|e|e.to_string())?;
        Ok(Arc::new(f))
    }

    // Only the provider CDN receives this unauthenticated request.
    async fn fetch(url:&str) -> Option<Vec<u8>> {
        let url=reqwest::Url::parse(url).ok()?;
        if url.scheme()!="https" || url.port().is_some() || !url.username().is_empty()
            || url.password().is_some() || !matches!(url.host_str()?,
            "static.klipy.com"|"media.tenor.com"|"media.tenor.co"|"c.tenor.com"|"media.giphy.com"|"i.giphy.com") { return None; }
        let client=reqwest::Client::builder().redirect(reqwest::redirect::Policy::none())
            .timeout(Duration::from_secs(14)).build().ok()?;
        let mut res=client.get(url).send().await.ok()?.error_for_status().ok()?;
        if !res.status().is_success() {return None;}
        let mut bytes=Vec::new();
        while let Some(part)=res.chunk().await.ok()? {
            if bytes.len()+part.len()>8*1024*1024 {return None;}
            bytes.extend_from_slice(&part);
        }
        Some(bytes)
    }

    fn convert(bytes:Vec<u8>) -> Option<Vec<u8>> {
        use image::{AnimationDecoder,ImageDecoder};
        if bytes.starts_with(b"GIF89a") || bytes.starts_with(b"GIF87a") {return Some(bytes);}
        let mut webp=image::codecs::webp::WebPDecoder::new(std::io::Cursor::new(bytes)).ok()?;
        let (w,h)=webp.dimensions();
        if !webp.has_animation() || w>2048 || h>2048 {return None;}
        webp.set_limits(image::Limits::default()).ok()?;
        let mut data=Vec::new();
        let mut count=0;
        {
            use image::codecs::gif::{GifEncoder,Repeat};
            let mut enc=GifEncoder::new_with_speed(&mut data,25);
            enc.set_repeat(Repeat::Infinite).ok()?;
            for frame in webp.into_frames() {
                count+=1;
                if count>360 || count*u64::from(w)*u64::from(h)>32_000_000 {return None;}
                enc.encode_frame(frame.ok()?).ok()?;
            }
        }
        (count>1 && data.len()<=8*1024*1024).then_some(data)
    }

    async fn download(original:String, preview:String) -> Result<Arc<tempfile::NamedTempFile>,String> {
        for url in [original,preview] {
            if let Some(data)=fetch(&url).await
                && let Ok(Some(gif))=tokio::task::spawn_blocking(move ||convert(data)).await {
                return temporary(&gif);
            }
        }
        Err("No se pudo preparar este GIF. Prueba otro o sube un archivo GIF.".into())
    }

    impl Picker {
        pub(super) fn finish(&mut self,cx:&mut Cx<'_>) {
            if self.kind.take().is_some() { cx.dispatch(Action::CloseGifs); }
            self.serial=next();
            self.pending=false;
            self.browsing=false;
            self.query.clear();
            self.asked.clear();
            self.error=None;
            self.offset=0;
        }
        pub(super) fn sync(&mut self,cx:&mut Cx<'_>) {
            if self.kind.is_none(){return;}
            let g=&cx.state().gifs;
            let mut list=Vec::new();
            if g.view==GifView::Home {
                if let Some(t)=&g.trending_preview {list.push((t.src.clone(),200,130));}
                list.extend(g.categories.iter().take(if self.browsing {15} else {1}).map(|c|(c.src.clone(),200,130)));
            } else {
                list.extend(g.results.iter().skip(self.offset).take(12).map(|t|(t.src.clone(),200,130)));
            }
            if self.asked!=list {
                self.asked=list.clone();
                cx.client.dispatch(Action::GifsShown {shown:list,near_end:false});
            }
        }
        pub(super) fn update(&mut self,input:Input,cx:&mut Cx<'_>)->Task<Message> {
            cx.touch();
            match input {
                Input::Open(kind)=>{
                    self.finish(cx);
                    self.kind=Some(kind);
                    cx.dispatch(Action::ShowGifs(GifView::Home));
                    cx.dispatch(Action::OpenGifs);
                }
                Input::Close=>self.finish(cx),
                _ if self.kind.is_none()=>(),
                Input::Browse=>{self.browsing=true;}
                Input::Type(s)=>{
                    self.query=s;
                    self.serial=next();
                    self.offset=0;
                    return crate::after(Duration::from_millis(300),msg(Input::Search(self.serial)));
                }
                Input::Search(id) if id==self.serial=>cx.dispatch(Action::SearchGifs(self.query.clone())),
                Input::Term(s)=>{
                    self.serial=next();
                    self.offset=0;
                    self.query=s.clone();
                    if s.is_empty() {cx.dispatch(Action::ShowGifs(GifView::Home));} else {cx.dispatch(Action::SearchGifCategory(s));}
                }
                Input::Popular=>{
                    self.query.clear();
                    self.serial=next();
                    self.offset=0;
                    cx.dispatch(Action::ShowGifs(GifView::Trending));
                }
                Input::More=>{
                    self.offset=if self.offset+12<cx.state().gifs.results.len(){self.offset+12}else{0};
                }
                Input::Pick(a,b)=>{
                    let id=next();
                    self.serial=id;
                    self.pending=true;
                    self.error=None;
                    return Task::perform(download(a,b),move |r|msg(Input::Ready(id,r)));
                }
                Input::Recent(i)=>{
                    let state=cx.state();
                    if let Some((user,pic))=state.gifs.recent_avatars.get(i)
                        && state.discord_user.as_ref()==Some(user) {
                        let data=pic.data.clone();
                        let id=next();
                        self.serial=id;
                        self.pending=true;
                        return Task::perform(async move {temporary(&data)},move |r|msg(Input::Ready(id,r)));
                    }
                }
                Input::Ready(id,r) if self.serial==id=>{
                    self.pending=false;
                    match r {
                        Ok(f)=>{
                            let kind=self.kind.unwrap();
                            let path=f.path().to_owned();
                            self.file=Some(f);
                            self.finish(cx);
                            cx.dispatch(Action::PickProfilePicture{kind,path});
                        }
                        Err(e)=>self.error=Some(e),
                    }
                }
                _=>(),
            }
            Task::none()
        }
    }

    impl Picker {
        pub(super) fn panel<'a>(&'a self,ctx:crate::ctx::Ctx<'a>,core:&ProfileEditor)->Option<Element<'a,Message>> {
            let kind=self.kind?;
            let g=&ctx.state.gifs;
            let surface=ctx.look.theme.raised;
            let width=(ctx.look.window.width-60.0).clamp(210.0,446.0);
            let half=((width-40.0)*0.5).floor();
            let tile=|src:&str,title:String,input:Input,h:f32| -> Element<'a,Message> {
                let mut layers=stack![container(Space::new()).width(half).height(h)
                    .style(|_|rounded(Color::from_rgb8(54,44,62),9))];
                if let Some(GifPicture::Shown(p))=g.pictures.get(src).map(|p| &p.picture) {
                    layers=layers.push(ctx.shot(Shot::new(Some(p),iced::Size::new(half,h)).radius(9.0).bare()));
                }
                if !title.is_empty() {
                    layers=layers.push(container(text(title).size(15).font(SEMIBOLD).color(Color::WHITE))
                        .center_x(half).center_y(h).style(|_|rounded(Color::from_rgba8(12,9,16,0.48),9)));
                }
                button(layers).padding(0).on_press(msg(input)).into()
            };
            let mut body=column![row![
                text(if self.browsing {"Elegir GIF"} else {"Selecciona una imagen"}).font(BOLD).size(20),
                Space::new().width(Length::Fill),
                button(text("×").size(20)).on_press(msg(Input::Close))
            ].align_y(Alignment::Center)].spacing(14);
            if self.pending {
                body=body.push(text("Preparando GIF…"));
            } else if !self.browsing {
                let cover=g.trending_preview.as_ref().map(|t|t.src.as_str())
                    .or_else(||g.categories.first().map(|c|c.src.as_str())).unwrap_or("");
                body=body.push(row![
                    button(container(text("＋  Subir imagen").font(SEMIBOLD)).center_x(half).center_y(156))
                        .padding(0).on_press(message(Event::Local(kind))),
                    tile(cover,"Elegir GIF".into(),Input::Browse,156.0)
                ].spacing(8));
                if kind==ProfilePicture::Avatar {
                    body=body.push(text("Avatares recientes").font(SEMIBOLD));
                    let mut recent=row![].spacing(5);
                    let size=((width-60.0)/6.0).floor();
                    let mut any=false;
                    for (i,(owner,pic)) in g.recent_avatars.iter().enumerate() {
                        if ctx.state.discord_user.as_ref()!=Some(owner){continue;}
                        let face=ctx.shot(Shot::new(Some(&pic.preview),iced::Size::new(size,size)).radius(size/2.0).bare());
                        recent=recent.push(button(face).padding(0).on_press(msg(Input::Recent(i))));
                        any=true;
                    }
                    body=body.push(text("Tus últimos 6 avatares guardados en esta sesión.").size(13));
                    if any {body=body.push(recent);}
                    if !core.animated(){body=body.push(text("Discord requiere Nitro para guardar un avatar animado.").size(13));}
                }
            } else {
                body=body.push(text_input("Buscar en KLIPY",&self.query)
                    .on_input(|s|msg(Input::Type(s))).on_submit(msg(Input::Search(self.serial))).padding(10));
                let mut cells=Vec::new();
                if g.view==GifView::Home {
                    cells.push(tile(g.trending_preview.as_ref().map_or("",|t|t.src.as_str()),
                        "GIFs populares".into(),Input::Popular,106.0));
                    for c in g.categories.iter().take(15) {
                        cells.push(tile(&c.src,c.name.clone(),Input::Term(c.name.clone()),106.0));
                    }
                    if let Some(e)=&g.home_error {body=body.push(text(e.clone()).size(13));}
                } else {
                    body=body.push(button("‹ Categorías").on_press(msg(Input::Term(String::new()))));
                    if g.loading {
                        body=body.push(text("Buscando…"));
                    } else if let Some(e)=&g.error {
                        body=body.push(text(e.clone()).size(13));
                    } else if g.results.is_empty() {
                        body=body.push(text("Sin resultados. Prueba otra búsqueda."));
                    } else {
                        for gif in g.results.iter().skip(self.offset).take(12) {
                            cells.push(tile(&gif.src,String::new(),Input::Pick(gif.gif_src.clone(),gif.src.clone()),125.0));
                        }
                    }
                }
                let mut grid=column![].spacing(7);
                let mut it=cells.into_iter();
                while let Some(left)=it.next(){
                    let mut line=row![left].spacing(8);
                    if let Some(right)=it.next(){line=line.push(right);}
                    grid=grid.push(line);
                }
                body=body.push(scrollable(grid).height((ctx.look.window.height-310.0).clamp(120.0,435.0)));
                if g.view!=GifView::Home && g.results.len()>12 {
                    body=body.push(button(if self.offset+12<g.results.len() {"Ver más"}else{"Volver al inicio"}).on_press(msg(Input::More)));
                }
            }
            if let Some(e)=&self.error {body=body.push(text(e.clone()).size(14));}
            Some(container(body).width(width).padding(15).style(move |_|rounded(surface,13)).into())
        }
    }
}
