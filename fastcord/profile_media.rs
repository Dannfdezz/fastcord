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

    /// A small round button: a step back, more results, or the close mark.
    fn flat<'a>(label:&'a str,color:Color,ink:Color,input:Input)->Element<'a,Message> {
        button(text(label).size(13).font(SEMIBOLD).color(color))
            .padding(7)
            .on_press(msg(input))
            .style(move |_, status| button::Style {
                background: Some((if lights(status) {faded(ink,0.14)} else {faded(ink,0.07)}).into()),
                border: crate::style::round(10),
                ..Default::default()
            })
            .into()
    }

    impl Picker {
        pub(super) fn panel<'a>(&'a self,ctx:crate::ctx::Ctx<'a>,core:&ProfileEditor)->Option<Element<'a,Message>> {
            let kind=self.kind?;
            let g=&ctx.state.gifs;
            let surface=ctx.look.theme.raised;
            let line=ctx.look.theme.line;
            let ink=ctx.look.theme.text;
            let quiet=ctx.look.theme.secondary;
            let danger=ctx.look.theme.danger;
            let width=(ctx.look.window.width-64.0).clamp(222.0,420.0);
            let radius=14.0;
            let half=((width-36.0-10.0)*0.5).floor();
            // A tile: its picture, or a quiet ground while it comes, all round.
            let tile=|src:&str,title:String,input:Input,h:f32| -> Element<'a,Message> {
                let mut layers=stack![container(Space::new()).width(half).height(h)
                    .style(move |_| rounded(faded(ink,0.07),radius))];
                if let Some(GifPicture::Shown(p))=g.pictures.get(src).map(|p| &p.picture) {
                    layers=layers.push(ctx.shot(Shot::new(Some(p),iced::Size::new(half,h)).radius(radius).bare()));
                }
                if !title.is_empty() {
                    layers=layers.push(container(text(title).size(13).font(SEMIBOLD).color(Color::WHITE))
                        .center_x(half).center_y(h)
                        .style(move |_| rounded(faded(Color::BLACK,0.26),radius)));
                }
                button(layers).padding(0).on_press(msg(input))
                    .style(move |_, status| button::Style {
                        background: Some((if lights(status) {faded(ink,0.12)} else {Color::TRANSPARENT}).into()),
                        border: crate::style::round(radius),
                        ..Default::default()
                    })
                    .into()
            };
            let mut body=column![row![
                text(if self.browsing {"Elegir GIF"} else {"Selecciona una imagen"}).font(BOLD).size(19).color(ink),
                Space::new().width(Length::Fill),
                flat("✕",quiet,ink,Input::Close)
            ].align_y(Alignment::Center)].spacing(16);
            if self.pending {
                body=body.push(text("Preparando GIF…").size(14).color(quiet));
            } else if !self.browsing {
                let cover=g.trending_preview.as_ref().map(|t|t.src.as_str())
                    .or_else(||g.categories.first().map(|c|c.src.as_str())).unwrap_or("");
                body=body.push(row![
                    button(container(column![
                        text("＋").size(22).color(quiet),
                        text("Subir imagen").size(13).font(SEMIBOLD).color(quiet)
                    ].spacing(5).align_x(Alignment::Center))
                        .width(half).height(112).center_x(half).center_y(112)
                        .style(move |_| crate::style::panel(faded(ink,0.05),faded(ink,0.16),radius)))
                        .padding(0).on_press(message(Event::Local(kind)))
                        .style(move |_, status| button::Style {
                            background: Some((if lights(status) {faded(ink,0.05)} else {Color::TRANSPARENT}).into()),
                            border: crate::style::round(radius),
                            ..Default::default()
                        }),
                    tile(cover,"Elegir GIF".into(),Input::Browse,112.0)
                ].spacing(10));
                if kind==ProfilePicture::Avatar {
                    body=body.push(text("Avatares recientes").size(13).font(SEMIBOLD).color(quiet));
                    let mut recent=row![].spacing(6);
                    let size=((width-36.0)/7.0).floor();
                    let mut any=false;
                    for (i,(owner,pic)) in g.recent_avatars.iter().enumerate() {
                        if ctx.state.discord_user.as_ref()!=Some(owner){continue;}
                        let face=ctx.shot(Shot::new(Some(&pic.preview),iced::Size::new(size,size)).radius(size/2.0).bare());
                        recent=recent.push(button(face).padding(0).on_press(msg(Input::Recent(i)))
                            .style(|_, _| button::Style { background: Some(Color::TRANSPARENT.into()), ..Default::default() }));
                        any=true;
                    }
                    body=body.push(text("Tus últimos 6 avatares guardados en esta sesión.").size(12).color(faded(quiet,0.8)));
                    if any {body=body.push(recent);}
                    if !core.animated(){body=body.push(text("Discord requiere Nitro para guardar un avatar animado.").size(12).color(faded(quiet,0.8)));}
                }
            } else {
                body=body.push(text_input("Buscar en KLIPY",&self.query)
                    .on_input(|s|msg(Input::Type(s))).on_submit(msg(Input::Search(self.serial))).padding(11));
                let mut cells=Vec::new();
                if g.view==GifView::Home {
                    cells.push(tile(g.trending_preview.as_ref().map_or("",|t|t.src.as_str()),
                        "GIFs populares".into(),Input::Popular,92.0));
                    for c in g.categories.iter().take(15) {
                        cells.push(tile(&c.src,c.name.clone(),Input::Term(c.name.clone()),92.0));
                    }
                    if let Some(e)=&g.home_error {body=body.push(text(e.clone()).size(12).color(danger));}
                } else {
                    body=body.push(flat("‹  Categorías",quiet,ink,Input::Term(String::new())));
                    if g.loading {
                        body=body.push(text("Buscando…").size(14).color(quiet));
                    } else if let Some(e)=&g.error {
                        body=body.push(text(e.clone()).size(12).color(danger));
                    } else if g.results.is_empty() {
                        body=body.push(text("Sin resultados. Prueba otra búsqueda.").size(14).color(quiet));
                    } else {
                        for gif in g.results.iter().skip(self.offset).take(12) {
                            cells.push(tile(&gif.src,String::new(),Input::Pick(gif.gif_src.clone(),gif.src.clone()),96.0));
                        }
                    }
                }
                let mut grid=column![].spacing(8);
                let mut it=cells.into_iter();
                while let Some(left)=it.next(){
                    let mut line=row![left].spacing(10);
                    if let Some(right)=it.next(){line=line.push(right);}
                    grid=grid.push(line);
                }
                body=body.push(scrollable(grid).height((ctx.look.window.height-300.0).clamp(120.0,420.0)));
                if g.view!=GifView::Home && g.results.len()>12 {
                    body=body.push(flat(if self.offset+12<g.results.len() {"Ver más"}else{"Volver al inicio"},quiet,ink,Input::More));
                }
            }
            if let Some(e)=&self.error {body=body.push(text(e.clone()).size(13).color(danger));}
            Some(container(body).width(width).padding(18)
                .style(move |_| crate::style::panel(surface,faded(line,0.65),20.0)).into())
        }
    }
}
