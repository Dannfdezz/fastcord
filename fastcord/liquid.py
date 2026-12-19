from pathlib import Path
root = Path("crates/yapfast-iced/src")
def edit(file, old, new):
    p = root/file
    s = p.read_text(encoding="utf-8")
    assert s.count(old)==1, old
    p.write_text(s.replace(old,new), encoding="utf-8")

edit("layout.rs","pub readable_text: bool,", "pub readable_text: bool,\n    pub liquid_ui: Option<u8>,")
a="settings/appearance.rs"
edit(a,"ReadableText(bool),","ReadableText(bool),\n    Liquid(u8),")
edit(a,"Event::ReadableText(on) => {",'''Event::Liquid(n) => {
                cx.layout.liquid_ui = Some(n);
                cx.keep("liquid_ui", n);
                cx.request(Request::Changed(Shown::Theme));
            }
            Event::ReadableText(on) => {''')
anchor="let mut parts: Vec<Element<'a, Message>> = self.theme_note().into_iter().collect();"
edit(a,anchor,anchor+'''
        parts.push(text("Liquid UI").size(17).color(theme.text).into());
        let styles = ["Desactivado", "Onda lateral", "Contorno respirando", "Nube lenta",
                      "Agua en movimiento", "Gotas conectadas", "Esquinas vivas"];
        for (i,pair) in styles.chunks(2).enumerate() {
            let mut line = row![].spacing(6);
            for (j,&name) in pair.iter().enumerate() {
                let n = (2*i+j) as u8;
                let active = layout.liquid_ui.unwrap_or(1)==n;
                let label = if active { format!("●  {name}") } else { name.to_owned() };
                let control = button(text(label).size(13)).width(Length::Fill)
                    .style(move |theme: &iced::Theme, status| {
                        let palette = theme.extended_palette();
                        let selected = active;
                        let hovered = matches!(status, iced::widget::button::Status::Hovered);
                        iced::widget::button::Style {
                            background: Some((if selected { palette.primary.weak.color } else if hovered { palette.secondary.weak.color } else { Color::TRANSPARENT }).into()),
                            text_color: if selected { palette.primary.weak.text } else { palette.background.base.text },
                            border: iced::Border { color: if selected { palette.primary.base.color } else { palette.background.strong.color }, width: 1.0, radius: 7.0.into() },
                            ..Default::default()
                        }
                    })
                    .on_press(theme_message(Event::Liquid(n)));
                line = line.push(crate::theme_effects::selected_row(control,self.cx,active));
            }
            parts.push(line.into());
        }''')
f="theme_effects.rs"
def fx(old,new): edit(f,old,new)
fx("struct Effects {","struct Effects {\n    liquid: u8,\n    liquid_running: bool,\n    marked: bool,\n    ink: Color,")
fx("struct State {\n    hovered:", "struct State {\n    splash: Option<(Instant,Point)>,\n    hovered:")
fx("    if click.is_none() && hover.is_none() && select.is_none() && foil.is_none() {",'''    // Stock palettes report Performance::Light because they have no theme art.
    // Liquid UI belongs to the user, independently of the theme package.
    let (liquid, liquid_running) = liquid_state(ctx.layout.liquid_ui,
        room == 0.0 && foil_surface.is_none(), ctx.layout.reduced_motion(), ctx.pace.runs());
    let marked = matches!(highlighter,Some((EventSlot::Select,true,_)));
    if liquid == 0 && click.is_none() && hover.is_none() && select.is_none() && foil.is_none() {''')
fx("        Effects {\n            click,",'''        Effects {
            liquid, liquid_running, marked, ink: ctx.look.theme.accent,
            click,''')
fx("        let now = Instant::now();\n        match event {",'''        let now = Instant::now();
        if self.liquid_running
            && matches!(event,iced::Event::Mouse(iced::mouse::Event::ButtonPressed(iced::mouse::Button::Left)))
            && let Some(p) = at.cursor.position().filter(|p| at.bounds.contains(*p)) {
            state.splash = Some((now,Point::new(p.x-at.bounds.x,p.y-at.bounds.y)));
            shell.request_redraw();
        }
        match event {''')
fx("                if self.running && state.animating(self, *at) {",'''                if self.liquid_running {
                    shell.request_redraw_at(crate::themes::next_tick(*at,1000/self.fps.min(30)));
                }
                if self.running && state.animating(self, *at) {''')
fx("            child(renderer);\n\n            let now = Instant::now();",'''            child(renderer);
            if self.liquid != 0 && bounds.width >= 18.0 && bounds.height >= 16.0 {
                self.paint_liquid(renderer,bounds,state);
            }

            let now = Instant::now();''')

fx("state.tick(*at, self.running);", "state.tick(*at, self.running || self.liquid_running);")
with (root/f).open("a",encoding="utf-8") as out:
    out.write(r'''
fn liquid_state(style: Option<u8>, eligible: bool, reduced: bool, awake: bool) -> (u8, bool) {
    let n = style.unwrap_or(1);
    let id = if eligible && n <= 6 { n } else { 0 };
    (id, id != 0 && !reduced && awake)
}

impl Effects {
    fn paint_liquid(&self, r: &mut crate::widgets::Renderer, b: Rectangle, s: &State) {
        let (w,h)=(b.width,b.height);
        let rect=|x,y,width,height| Rectangle{x:b.x+x,y:b.y+y,width,height};
        if self.liquid_running && let Some((start,p))=s.splash {
            let u=age(Instant::now(),start)/0.67;
            if u<1.0 {
                let d=2.0*w.hypot(h)*(1.0-(1.0-u).powi(3));
                quad(r,rect(p.x-d/2.0,p.y-d/2.0,d,d),
                    Color::from_rgba(1.0,0.31,0.65,0.44*(1.0-u*u)),d/2.0);
            }
        }

        let t=if self.liquid_running { s.elapsed.as_secs_f32() } else { 0.0 };
        let base=match self.liquid {
            4|6=>Color::from_rgb(0.35,0.88,0.89),
            5=>Color::from_rgb(0.57,0.76,1.0),
            _=>Color::from_rgb(0.66,0.63,1.0)
        };
        let ink=Color::from_rgb(base.r*0.8+self.ink.r*0.2,base.g*0.8+self.ink.g*0.2,base.b*0.8+self.ink.b*0.2);
        let pulse=0.5+0.5*(t*2.0).sin();
        let frame=|r:&mut crate::widgets::Renderer,i:f32,a:f32| {
            r.fill_quad(renderer::Quad{bounds:rect(i,i,w-i*2.0,h-i*2.0),
                border:iced::Border::default().rounded(6.0).width(1.2).color(ink.scale_alpha(a)),
                ..Default::default()},Color::TRANSPARENT);
        };
        frame(r,0.5,match self.liquid {2=>0.35+0.6*pulse,6=>0.18,_=>0.68} * if self.marked || s.hovered {1.0} else {0.5});
        match self.liquid {
            1|4=>{
                for i in 0..96 {
                    let x=i as f32/96.0;
                    let peak=(0.5+0.5*(x*6.2831855-t*1.65).cos()).powi(6);
                    let y=peak*(h*0.26)*(0.72+0.28*(x*16.0-t*3.0).sin());
                    let left=5.0+x*(w-10.0);
                    let dx=(w-10.0)/96.0+0.3;
                    quad(r,rect(left,h-1.0-y,dx,y+0.5),ink.scale_alpha(0.36*peak),0.0);
                    quad(r,rect(left,h-2.0-y,dx,1.6),ink.scale_alpha(peak),0.0);
                    if self.liquid==4 {
                        quad(r,rect(left,h-2.0-y*0.48,dx,1.0),ink.scale_alpha(0.8*peak),0.0);
                    }
                }
            }
            2=>for i in 1..5 { frame(r,i as f32+0.5,pulse*0.28/i as f32); },
            3=>for i in 0..3 {
                let x=w*(0.5+0.43*(t*0.68+i as f32*2.1).sin());
                for j in 1..12 {
                    let d=j as f32*h*0.16;
                    quad(r,rect(x-d/2.0,if i==1 { -d*0.37 } else {h-d*0.63},d,d),
                         ink.scale_alpha(0.054),d/2.0);
                }
            },
            5=>{
                let (a,c)=(w-6.0,h-6.0);
                for i in 0..4 {
                    let z=(t*0.16+i as f32*0.25).fract()*2.0*(a+c);
                    let (x,y)=if z<a {(z,0.0)} else if z<a+c {(a,z-a)}
                        else if z<2.0*a+c {(2.0*a+c-z,c)} else {(0.0,2.0*(a+c)-z)};
                    quad(r,rect(x-2.0,y-2.0,10.0,10.0),ink.scale_alpha(0.22),5.0);
                    quad(r,rect(x,y,6.0,6.0),ink,3.0);
                }
            }
            6=>for (x,y,v) in [(0.0,0.0,pulse),(w-9.0,h-8.0,pulse),
                (w-9.0,0.0,1.0-pulse),(0.0,h-8.0,1.0-pulse)] {
                let k=ink.scale_alpha(0.28+0.72*v);
                quad(r,rect(x,if y==0.0 {0.0}else{h-2.0},9.0,2.0),k,1.0);
                quad(r,rect(if x==0.0 {0.0}else{w-2.0},y,2.0,8.0),k,1.0);
            },
            _=>{}
        }
    }
}
''')


