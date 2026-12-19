from pathlib import Path
root = Path("crates/yapfast-iced/src")
def edit(file, old, new):
    p = root/file
    s = p.read_text(encoding="utf-8")
    assert s.count(old)==1, old
    p.write_text(s.replace(old,new), encoding="utf-8")

edit("layout.rs","pub readable_text: bool,", "pub readable_text: bool,\n    pub liquid_ui: Option<u8>,\n    pub liquid_tune: Option<[u8; 3]>,\n    pub liquid_favorite: Option<[u8; 4]>,")
a="settings/appearance.rs"
edit(a,"ReadableText(bool),","ReadableText(bool),\n    Liquid(u8),\n    LiquidTune([u8; 3]),\n    LiquidSave([u8; 4]),\n    LiquidLoad([u8; 4]),")
edit(a,"Event::ReadableText(on) => {",'''Event::LiquidTune(values) => {
                cx.layout.liquid_tune = Some(values);
                cx.keep("liquid_tune", values);
                cx.touch();
            }
            Event::LiquidSave(values) => {
                cx.layout.liquid_favorite = Some(values);
                cx.keep("liquid_favorite", values);
                cx.touch();
            }
            Event::LiquidLoad([n, intensity, speed, hue]) => {
                let values = [intensity, speed, hue];
                cx.layout.liquid_ui = Some(n);
                cx.layout.liquid_tune = Some(values);
                cx.keep("liquid_ui", n);
                cx.keep("liquid_tune", values);
                cx.request(Request::Changed(Shown::Theme));
            }
            Event::Liquid(n) => {
                cx.layout.liquid_ui = Some(n);
                cx.keep("liquid_ui", n);
                cx.request(Request::Changed(Shown::Theme));
            }
            Event::ReadableText(on) => {''')
anchor="let mut parts: Vec<Element<'a, Message>> = self.theme_note().into_iter().collect();"
edit(a,anchor,anchor+'''
        let mode = layout.liquid_ui.unwrap_or(1).min(6);
        let [power, rate, hue] = layout.liquid_tune.unwrap_or([70,45,0]);
        let current = [mode,power,rate,hue];
        let saved = layout.liquid_favorite;
        let tint = theme.accent;
        let foreground = theme.text;
        let soft = theme.muted;
        let ground = theme.raised;
        let rule = theme.line;
        let tile = move |name: &'static str, detail: &'static str, active: bool, event: Event| {
            let face = column![
                text(name).font(BOLD).size(14).color(foreground),
                text(detail).size(12).color(soft)
            ].spacing(3);
            button(face).width(Length::Fill).padding([9,12])
                .style(move |_: &iced::Theme, status| {
                    let over = matches!(status, iced::widget::button::Status::Hovered |
                        iced::widget::button::Status::Pressed);
                    iced::widget::button::Style {
                        background: Some((if active { tint.scale_alpha(0.16) }
                            else if over { tint.scale_alpha(0.09) } else { ground }).into()),
                        text_color: foreground,
                        border: Border {color: if active {tint} else {rule},
                            width: if active {1.6} else {1.0}, radius: 11.0.into()},
                        ..Default::default()
                    }
                }).on_press(theme_message(event))
        };
        let mut studio = column![
            row![
                text("Liquid UI").font(BOLD).size(19).color(foreground).width(Length::Fill),
                text(if mode==0 {"Desactivado"} else if layout.reduced_motion() {"Movimiento reducido"}
                    else {"Vista previa en directo"}).size(12).color(soft)
            ].align_y(Alignment::Center)
        ].spacing(10);
        let sample = container(row![
            text("#").font(BOLD).size(18).color(soft),
            text("general").font(MEDIUM).size(15).color(foreground).width(Length::Fill),
            text("FastCord   /   V3").size(12).color(soft)
        ].spacing(10).align_y(Alignment::Center)).width(Length::Fill)
          .padding([13,15]).style(move |_| crate::style::rounded(ground,11.0));
        studio = studio.push(crate::theme_effects::selected_row(sample,self.cx,true));
        let variants = [
            ("Onda suave","Un reflejo recorre el borde"),
            ("Pulso","Luz que respira despacio"),
            ("Nube","Halos de luz en movimiento"),
            ("Marea","Dos ondas entrelazadas"),
            ("Órbita","Puntos que rodean el canal"),
            ("Esquinas","Destellos en diagonal"),
        ];
        for (i,pair) in variants.chunks(2).enumerate() {
            let mut line = row![].spacing(8);
            for (j,&(title,detail)) in pair.iter().enumerate() {
                let id = (i*2+j+1) as u8;
                line = line.push(tile(title, detail, mode==id, Event::Liquid(id)));
            }
            studio = studio.push(line);
        }
        let mut colours = row![].spacing(6);
        for (n,title) in ["Tema","Violeta","Menta","Rosa"].into_iter().enumerate() {
            let next = n as u8;
            colours = colours.push(action(theme,title,if hue==next {Kind::Primary} else {Kind::Plain},
                Some(theme_message(Event::LiquidTune([power,rate,next])))).small());
        }
        studio = studio.push(colours)
            .push(controls::slider("Intensidad",u32::from(power),100,move |v|
                theme_message(Event::LiquidTune([v as u8,rate,hue])))
                .shown(format!("{power}%")).view(theme))
            .push(controls::slider("Velocidad",u32::from(rate),100,move |v|
                theme_message(Event::LiquidTune([power,v as u8,hue])))
                .shown(format!("{rate}%")).view(theme));
        let footer = row![
            action(theme,if mode==0 {"Activar"} else {"Desactivar"},Kind::Plain,
                Some(theme_message(Event::Liquid(if mode==0 {1} else {0})))).small(),
            action(theme,"Restablecer",Kind::Plain,
                Some(theme_message(Event::LiquidLoad([1,70,45,0])))).small(),
            Space::new().width(Length::Fill),
            action(theme,"Mi estilo",Kind::Plain,
                saved.map(|v| theme_message(Event::LiquidLoad(v)))).small(),
            action(theme,if saved==Some(current) {"Guardado"} else {"Guardar estilo"},Kind::Primary,
                Some(theme_message(Event::LiquidSave(current)))).small()
        ].spacing(6).align_y(Alignment::Center);
        parts.push(studio.push(footer).into());''')
f="theme_effects.rs"
def fx(old,new): edit(f,old,new)
fx("struct Effects {","struct Effects {\n    liquid: u8,\n    amount: f32,\n    rate: f32,\n    liquid_running: bool,\n    marked: bool,\n    ink: Color,")
fx("struct State {\n    hovered:", "struct State {\n    splash: Option<(Instant,Point)>,\n    hovered:")
fx("    if click.is_none() && hover.is_none() && select.is_none() && foil.is_none() {",'''    // Stock palettes report Performance::Light because they have no theme art.
    // Liquid UI belongs to the user, independently of the theme package.
    let (liquid, liquid_running) = liquid_state(ctx.layout.liquid_ui,
        room == 0.0 && foil_surface.is_none(), ctx.layout.reduced_motion(), ctx.pace.runs());
    let [power, rate, hue] = ctx.layout.liquid_tune.unwrap_or([70,45,0]);
    let liquid = if power == 0 { 0 } else { liquid };
    let liquid_running = liquid_running && rate != 0 && power != 0;
    let theme = ctx.look.theme;
    let ink = match (hue,theme.dark) {
        (1,true) => Color::from_rgb8(173,146,255),
        (1,false) => Color::from_rgb8(93,56,198),
        (2,true) => Color::from_rgb8(99,226,205),
        (2,false) => Color::from_rgb8(8,124,111),
        (3,true) => Color::from_rgb8(255,144,191),
        (3,false) => Color::from_rgb8(187,43,113),
        _ => crate::theme::mix(theme.accent,theme.text,if theme.dark {0.64} else {0.86}),
    };
    let marked = matches!(highlighter,Some((EventSlot::Select,true,_)));
    if liquid == 0 && click.is_none() && hover.is_none() && select.is_none() && foil.is_none() {''')
fx("        Effects {\n            click,",'''        Effects {
            liquid, liquid_running, marked, ink,
            amount: f32::from(power.min(100))/100.0,
            rate: 0.2 + f32::from(rate.min(100))*0.018,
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
                    Color::from_rgba(1.0,0.31,0.65,0.34*self.amount*(1.0-u*u)),d/2.0);
            }
        }

        let t=if self.liquid_running { s.elapsed.as_secs_f32()*self.rate } else { 0.0 };
        let strength = self.amount * if self.marked {1.0} else if s.hovered {0.84} else {0.52};
        let ink=self.ink.scale_alpha(strength);
        let pulse=0.5+0.5*(t*2.0).sin();
        let frame=|r:&mut crate::widgets::Renderer,i:f32,a:f32| {
            r.fill_quad(renderer::Quad{bounds:rect(i,i,w-i*2.0,h-i*2.0),
                border:iced::Border::default().rounded(9.0).width(1.0).color(ink.scale_alpha(a)),
                ..Default::default()},Color::TRANSPARENT);
        };
        frame(r,0.5, match self.liquid {2=>0.24+0.65*pulse,6=>0.18,_=>if self.marked {0.76} else {0.33}});
        if self.marked { frame(r,1.5,0.15); }
        match self.liquid {
            1|4=>{
                let span=(w*0.52).min(158.0);
                let center=(w-span)*(0.5+0.5*(t*1.35).sin());
                for (left,edge,dir) in [(center,h-2.0,-1.0),(w-center-span,0.6,1.0)] {
                    for i in 0..28 {
                        let f=(i as f32+0.5)/28.0;
                        let k=(std::f32::consts::PI*f).sin().powi(2);
                        let dy=k*if self.liquid==4 { 2.8+1.6*(t*2.7+f*7.0).sin() } else {1.2};
                        let x=left+f*span;
                        let dx=span/28.0+0.3;
                        let y=edge+dir*dy;
                        quad(r,rect(x,y,dx,1.45),ink.scale_alpha(k),0.7);
                        quad(r,rect(x,y-2.2,dx,5.8),ink.scale_alpha(k*0.18),1.0);
                        if self.liquid==4 {
                            quad(r,rect(x,edge+dir*(4.8-dy)*k,dx,1.0),ink.scale_alpha(k*0.58),0.5);
                        }
                    }
                }
            }
            2=>for i in 1..5 { frame(r,i as f32+0.5,pulse*0.28/i as f32); },
            3=>for i in 0..3 {
                let x=w*(0.5+0.43*(t*0.68+i as f32*2.1).sin());
                for j in 1..9 {
                    let d=j as f32*h*0.19;
                    quad(r,rect(x-d/2.0,if i==1 { -d*0.29 } else {h-d*0.71},d,d),
                         ink.scale_alpha(0.083),d/2.0);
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



# V3 has a separate local profile, instance lock and Windows app identity.
# Leave FastCord's existing account manager alone: it already uses the OS store.
edit(Path("crates/yapfast-core/src/lib.rs").resolve(),
    'ProjectDirs::from("io.github", "yapfast", "Yapfast")',
    'ProjectDirs::from("io.github", "Dannfdezz", "FastCordV3Lab")')
edit(Path("src/main.rs").resolve(),
    'const APP_ID: &str = "io.github.Dannfdezz.CuelloCord";',
    'const APP_ID: &str = "io.github.Dannfdezz.FastCordV3Lab";')
edit(Path("src/desktop.rs").resolve(),
    'fn updates(&self) -> Option<&dyn yapfast_iced::Updates> {\n        Some(self)',
    'fn updates(&self) -> Option<&dyn yapfast_iced::Updates> {\n        None')
edit(Path("src/protocol.rs").resolve(),
    'pub const SUPPORTED: bool = cfg!(any(windows, target_os = "linux"));',
    'pub const SUPPORTED: bool = false;')
edit(Path("src/autostart.rs").resolve(),
    'const NAME: &str = "FastCord";', 'const NAME: &str = "FastCord V3 Lab";')
edit(Path("src/notify.rs").resolve(),
    'Some("DisplayName"), "FastCord"', 'Some("DisplayName"), "FastCord V3 Lab"')
edit("shell.rs",'''0 => "FastCord".to_owned(),
            1..=99 => format!("({waiting}) FastCord"),
            _ => "(99+) FastCord".to_owned(),''','''0 => "FastCord V3 · Pruebas".to_owned(),
            1..=99 => format!("({waiting}) FastCord V3 · Pruebas"),
            _ => "(99+) FastCord V3 · Pruebas".to_owned(),''')
# Use the default palette as the starting point. Other palettes retain their hues.
edit("themes.rs", "            shown.worked_out()",'''            if id == "bonfire" {
                let rgb = Color::from_rgb8;
                shown.rail = rgb(15,16,24);
                shown.sidebar = rgb(22,23,34);
                shown.panel = rgb(26,27,42);
                shown.chat = rgb(30,31,45);
                shown.stage = rgb(21,22,32);
                shown.sunken = rgb(19,20,30);
                shown.raised = rgb(40,42,60);
                shown.field = rgb(43,45,65);
                shown.active = rgb(55,53,88);
                shown.hover = rgb(41,42,61);
                shown.row_hover = rgb(36,37,54);
                shown.line = rgb(54,55,76);
                shown.edge = rgb(64,65,88);
                shown.outline_field = rgb(79,79,106);
                shown.accent = rgb(116,91,224);
                shown.accent_hover = rgb(103,78,207);
                shown.accent_soft = rgb(59,52,98);
                shown.on_accent = Color::WHITE;
                shown.text = rgb(242,243,255);
                shown.secondary = rgb(201,202,223);
                shown.muted = rgb(166,169,196);
                shown.link = rgb(154,194,255);
            }
            shown.worked_out()''')
edit("rail.rs", "let ink = theme.pill();",
    "let ink = if marks.selected && theme.own_pill.is_none() { crate::theme::mix(theme.accent, theme.text, 0.62) } else { theme.pill() };")
edit("sidebar/channels.rs",'theme.token_colour("row-selected", theme.active)',
    'theme.token_colour("row-selected", crate::theme::mix(theme.accent, theme.active, 0.14))')
edit("sidebar/channels.rs",'border.radius = theme.row_radius(6.0).into();',
    'border.radius = theme.row_radius(9.0).into();')
edit("header.rs",'let background = theme.header_ground();',
    '''let background = theme.header_ground().or_else(|| {
        (theme.id == "bonfire").then(|| crate::theme::mix(theme.panel, theme.chat, 0.52).into())
    });''')
edit("composer.rs",'theme.token_colour("composer-focus", faded(theme.muted, 0.55))',
    'theme.token_colour("composer-focus", faded(crate::theme::mix(theme.accent, theme.text, 0.64), 0.85))')
edit("composer.rs",'theme.surface_radius("composer", 10.0)', 'theme.surface_radius("composer", 15.0)')
edit("composer.rs",'theme.surface_shadow("composer", iced::Shadow::default())',
    '''theme.surface_shadow("composer", iced::Shadow {
        color: if ctx.composer.focused { theme.accent.scale_alpha(0.13) } else { iced::Color::BLACK.scale_alpha(0.07) },
        offset: iced::Vector::new(0.0, 3.0),
        blur_radius: 12.0,
    })''')
edit("account.rs","rounded(ground, 8)", "rounded(ground, 12)")
