"""Generate and integrate Aurora's original native UI, not a second fake client."""
from pathlib import Path
import math, json, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = Path(__file__).resolve().parent
SRC = Path("src")
UI = Path("crates/yapfast-iced/src")
CORE = Path("crates/yapfast-core/src")
ASSETS = SRC / "aurora_assets"
ASSETS.mkdir(exist_ok=True)

def edit(path, old, new, n=1):
    p = Path(path)
    s = p.read_text()
    assert s.count(old) == n, (str(p), old, s.count(old))
    p.write_text(s.replace(old, new))

themes = [
    ("amethyst", "Amethyst", (129, 83, 240), (56, 205, 244)),
    ("ocean", "Ocean", (46, 147, 234), (61, 226, 189)),
    ("crimson", "Crimson", (223, 64, 106), (255, 164, 112)),
    ("diamond", "Diamond", (148, 183, 255), (134, 247, 241)),
    ("sunset", "Sunset", (235, 119, 108), (172, 104, 239)),
    ("obsidian", "Obsidian", (115, 128, 167), (108, 180, 193)),
    ("rose-gold", "Rose Gold", (222, 130, 177), (255, 199, 157)),
    ("v4-neon-city", "V4 · Neon City", (125, 68, 238), (29, 215, 241)),
    ("v4-frozen-forest", "V4 · Frozen Forest", (75, 141, 200), (58, 211, 176)),
    ("v4-red-eclipse", "V4 · Red Eclipse", (224, 52, 78), (250, 133, 87)),
]
def hx(rgb): return "#" + "".join(f"{v:02x}" for v in rgb)
def mix(a, b, t): return tuple(round(x*(1-t)+y*t) for x,y in zip(a,b))
def scene(w,h,a,b):
    img = Image.new("RGB",(w,h))
    pix = img.load()
    for y in range(h):
        v = y/(h-1)
        for x in range(w):
            u = x/(w-1)
            g = math.exp(-((u-.22)**2*5+(v-.08)**2*9))
            k = math.exp(-((u-.88)**2*8+(v-.76)**2*5))
            wave = v-(.43+.13*math.sin(4*u-1)+.14*u)
            ribbon = math.exp(-wave**2*105)*(.3+.7*math.sin(math.pi*u))
            glow = math.exp(-wave**2*9)
            pix[x,y] = tuple(min(255,round((10,12,24)[i]+a[i]*(.23*g+.15*ribbon+.07*glow)+b[i]*(.16*k+.09*ribbon))) for i in range(3))
    return img

def v4_backdrop(kind, a, b):
    """Original, bundled landscapes: no external images or network access."""
    w, h = 1280, 720
    im = scene(w, h, a, b)
    d = ImageDraw.Draw(im, "RGBA")
    if kind == "v4-neon-city":
        d.ellipse((825, 65, 1105, 345), fill=(*b, 45), outline=(*b, 110), width=3)
        for i in range(25):
            x = i * 57 - 12
            top = 295 + (i * 137 % 185)
            d.rectangle((x, top, x + 47, h), fill=(7, 9, 24, 230))
            for y in range(top + 20, h - 40, 26):
                for wx in range(x + 8, x + 43, 13):
                    if (wx * 3 + y * 7) % 11 < 5:
                        d.rectangle((wx, y, wx + 4, y + 9), fill=(*b, 95))
        d.polygon([(0, 610), (1280, 520), (1280, 720), (0, 720)], fill=(12, 9, 32, 180))
        d.line([(0, 635), (1280, 545)], fill=(*a, 160), width=4)
    elif kind == "v4-frozen-forest":
        d.ellipse((845, 45, 1145, 345), fill=(205, 235, 255, 38))
        for layer in range(3):
            baseline = 450 + layer * 90
            for i in range(14):
                x = i * 105 + layer * 31 - 80
                height = 145 + (i * 73 + layer * 43) % 145
                width = height // 3
                d.polygon([(x, baseline-height), (x-width, baseline), (x+width, baseline)],
                          fill=(5 + layer * 4, 17 + layer * 6, 32 + layer * 7, 165 + layer * 25))
            d.rectangle((0, baseline, w, h), fill=(4, 14, 26, 40))
    else:
        d.ellipse((760, 35, 1150, 425), fill=(*a, 100), outline=(*b, 125), width=5)
        d.ellipse((810, 8, 1180, 378), fill=(10, 11, 23, 235))
        d.polygon([(0, 585), (300, 360), (525, 590), (735, 405), (990, 600), (1280, 395), (1280, 720), (0, 720)], fill=(9, 8, 18, 220))
        for i in range(7):
            d.line([(i * 230 - 200, 720), (900 + i * 32, 220)], fill=(*a, 35), width=3)
    return im.filter(ImageFilter.GaussianBlur(1.5))
fontdir = Path("/usr/share/fonts/truetype/dejavu")
def font(name,size):
    return ImageFont.truetype(str(fontdir / name),size)
def splash(a,b):
    # Rasterized original faceted mark and spectral glass, in physical pixels.
    W,H=275,305
    sc=3
    im=scene(W,H,a,b).resize((W*sc,H*sc),Image.Resampling.BICUBIC)
    d=ImageDraw.Draw(im,"RGBA")
    def pts(values): return [(round(x*sc),round(y*sc)) for x,y in values]
    d.rounded_rectangle((3*sc,3*sc,(W-4)*sc,(H-4)*sc),radius=22*sc,outline=(*a,220),width=2*sc)
    d.rounded_rectangle((7*sc,7*sc,(W-8)*sc,(H-8)*sc),radius=18*sc,outline=(224,240,255,42),width=sc)
    for x in range(7, W-7):
        beam = math.exp(-((x-42)/35)**2)+math.exp(-((x-235)/22)**2)
        d.line((x*sc,8*sc,(x+36)*sc,60*sc),fill=(*b,int(16*beam)),width=sc)
    orbit=Image.new("RGBA",im.size)
    od=ImageDraw.Draw(orbit)
    od.ellipse((68*sc,42*sc,206*sc,180*sc),outline=(*b,180),width=2*sc)
    orbit=orbit.rotate(22,resample=Image.Resampling.BICUBIC,center=(137*sc,117*sc))
    im=Image.alpha_composite(im.convert("RGBA"),orbit.filter(ImageFilter.GaussianBlur(5*sc)))
    im=Image.alpha_composite(im,orbit)
    d=ImageDraw.Draw(im)
    d.polygon(pts([(137,50),(88,151),(113,141),(137,86)]),fill=(191,228,255,255))
    d.polygon(pts([(137,50),(187,151),(160,141),(137,86)]),fill=(*a,255))
    d.polygon(pts([(137,50),(137,86),(147,110),(151,82)]),fill=(244,250,255,255))
    d.polygon(pts([(113,141),(128,117),(148,117),(160,141),(137,133)]),fill=(*b,255))
    d.line(pts([(88,151),(137,50),(187,151)]),fill=(237,247,255,255),width=sc)
    d.ellipse((192*sc,90*sc,198*sc,96*sc),fill=(244,252,255,255))
    d.text((W*sc//2,195*sc),"FastCord Aurora",font=font("DejaVuSans-Bold.ttf",23*sc),fill=(244,246,255,255),anchor="mm")
    d.text((W*sc//2,223*sc),"E V O L U T I O N",font=font("DejaVuSans.ttf",10*sc),fill=(178,196,230,255),anchor="mm")
    d.text((36*sc,29*sc),"V3",font=font("DejaVuSans.ttf",11*sc),fill=(172,190,224,255),anchor="mm")
    d.rounded_rectangle((36*sc,248*sc,239*sc,251*sc),radius=2*sc,fill=(61,74,103,255))
    return im.convert("RGB").resize((W,H),Image.Resampling.LANCZOS)
bundle=[]
for id,name,a,b in themes:
    base=(12,15,28)
    surface=lambda t: hx(mix(base,a,t))
    # Palette uses bright accent with dark on-accent text for contrast.
    accent=hx(mix(a,(255,255,255),.35))
    edge=hx(mix((45,46,72),a,.4))
    colours={
      "rail":surface(.035),"sidebar":surface(.065),"panel":surface(.10),
      "chat":surface(.065),"stage":surface(.075),"raised":surface(.15),
      "field":surface(.14),"sunken":surface(.02),"hover":surface(.18),
      "active":surface(.28),"row-hover":surface(.13),"line":edge,"edge":edge,
      "outline":edge,"outline-chat":edge,"outline-field":edge,
      "text":"#F5F5FF","secondary":"#CECEE7","muted":"#AFB5D0",
      "accent":accent,"accent-hover":hx(mix(a,(255,255,255),.45)),"on-accent":"#101323",
      "accent-text":accent,"link":"#9FCBFF","row-selected":surface(.24),"row-selected-text":"#F5F5FF",
      "composer":surface(.125),"members":surface(.085),"account":surface(.13),
      "menu":surface(.16),"tooltip":surface(.16),"pill":accent,
      "composer-focus":accent,"button-default":surface(.17),"button-default-hover":surface(.25)
    }
    shape={k:{"radius":v,"border":1,"border_colour":edge} for k,v in [
        ("composer",16),("card",20),("menu",14),("dialog",18),("call",24),
        ("picker",16),("popout",16),("field",10),("button",10),("rail-icon",18),("stream",16)
    ]}
    shape["avatar"]={"radius":50}
    shape["card-section"]={"radius":12,"ground":surface(.11),"bar":surface(.13),"text":"#F5F5FF"}
    shape["row"]={"radius":9,"inset":[4,1]}
    shape["header"]={"radius":10,"ground":surface(.09)}
    manifest={
        "theme_api":1,"id":"com.fastcord.aurora."+id,"name":"Aurora · "+name,
        "version":"1.0.0","authors":["FastCord"],"license":"GPL-3.0-or-later",
        "description":"Aurora Future Glass: paneles de cristal y luz espectral.",
        "variants":{"dark":{"base":"bonfire"}},
        "colours":colours,"shape":shape,
        "art":{
            "surfaces":{"window":{"image":"atmosphere.png","fit":"cover"},
                        "card":{"image":"atmosphere.png","fit":"cover","dim":.58},
                        "header":{"image":"atmosphere.png","fit":"cover","dim":.55},
                        "call":{"image":"atmosphere.png","fit":"cover","dim":.5}},
            "glass":{"surfaces":["rail","sidebar","chat","members","account","menu","card","picker"],
                     "blur":20,"opacity":.78,"gap":7,"radius":16,
                     "highlight":accent,"rim":{"colour":edge,"width":1}},
            "events":{"select":{"effect":"highlighter","colour":accent,"duration":260},
                      "hover":{"effect":"gloss","colour":hx(b),"duration":350}},
            "foil":{"surfaces":["card"],"colours":[accent,hx(b),"#F2EAFE"],"opacity":.13,"period":7000}
        },
        "chrome":{"topbar":{"height":36,"size":12,"centre":"{channel}","right":"{time}","workspaces":0,"ground":surface(.04)}}
    }
    (ASSETS/f"{id}.json").write_text(json.dumps(manifest,ensure_ascii=False))
    (v4_backdrop(id,a,b) if id.startswith("v4-") else scene(640,360,a,b)).save(ASSETS/f"{id}.png",optimize=True)
    (ASSETS/f"{id}.bgra").write_bytes(splash(a,b).tobytes("raw","BGRX"))
    bundle.append(f'("{id}", include_str!("aurora_assets/{id}.json"), include_bytes!("aurora_assets/{id}.png"), include_bytes!("aurora_assets/{id}.bgra"))')
(SRC/"aurora_assets.rs").write_text('pub const PACKS: &[(&str, &str, &[u8], &[u8])] = &[\n'+',\n'.join(bundle)+'\n];\n')
shutil.copyfile(HERE/"aurora.rs",SRC/"aurora.rs")

edit(SRC/"main.rs",'mod autostart;', 'mod autostart;\n#[cfg(feature = "desktop")]\nmod aurora;')
edit(SRC/"main.rs",'    // First, so nothing a desktop handed over', '''    #[cfg(feature = "desktop")]
    if arguments.len() == 1 && arguments[0] == "--aurora-theme-check" {
        return aurora::validate();
    }
    // First, so nothing a desktop handed over''')
edit(SRC/"main.rs",'    let result = crash::run(&root, || {','''    let _splash = aurora::start(&root, !start.background && !preview);
    if let Err(error) = aurora::install(&root) {
        tracing::warn!(%error, "Aurora theme installation failed");
    }
    aurora::progress(48);
    let result = crash::run(&root, || {''')
edit(SRC/"main.rs",'headline: build.headline(),','headline: format!("FastCord Aurora {}", build.version()),')
edit(SRC/"main.rs",'channel: build.channel().label().to_owned(),','channel: "Aurora V3".to_owned(),')
edit(SRC/"main.rs",'summary: build.summary(),','summary: format!("FastCord Aurora {}", build.version()),')
edit(SRC/"main.rs",'    let ran = yapfast_iced::run(','''    aurora::progress(75);
    let ran = yapfast_iced::run(''')
# Make splash completion follow the first real native main window opening.
with (CORE/"startup.rs").open("a") as out:
    out.write('''\nstatic AURORA_OPENED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
pub fn aurora_opened() {
    AURORA_OPENED.store(true, std::sync::atomic::Ordering::Release);
}
pub fn aurora_is_open() -> bool {
    AURORA_OPENED.load(std::sync::atomic::Ordering::Acquire)
}
''')
edit(UI/"shell.rs",'        self.shell.minimized = false;\n        self.focus_changed(true);','''        yapfast_core::startup::aurora_opened();
        self.shell.minimized = false;
        self.focus_changed(true);''')
# The native art engine handles glass, reduced motion, GIFs, menus and real data.
# Retain the previous motion controls as optional settings, but use Aurora assets
# rather than Liquid as the default visible treatment.
edit(UI/"settings/appearance.rs",'text("Liquid UI")','text("Aurora Studio")')
edit(UI/"settings/appearance.rs",'text("FastCord   /   V3")','text("Aurora  /  V3")')
# Aurora Island uses live call and activity state and no simulated user data.
edit(UI/"app/view.rs",'    let centre = chrome::fill(&bar.centre, &values);','''    let aurora = app.theme.id.starts_with("installed:com.fastcord.aurora.");
    let centre = if aurora && state.voice.active() {
        format!("◉  Voz conectada   ·   {} en llamada", state.voice.participants.len())
    } else if aurora && !now_playing.is_empty() {
        format!("♪  {now_playing}")
    } else if aurora {
        format!("◌  {}", if app.header.name.is_empty() { "Inicio" } else { app.header.name.as_str() })
    } else {
        chrome::fill(&bar.centre, &values)
    };''')
edit(UI/"app/view.rs",'    // As in Slint: the workspaces at the left, the centre label in the','''    if aurora {
        let ground = app.theme.rail;
        let tint = app.theme.accent;
        let edge = app.theme.line;
        let pill = container(text(centre).size(12).color(app.theme.text))
            .padding([6,18])
            .style(move |_| iced::widget::container::Style {
                background: Some(ground.into()),
                border: iced::Border { color: tint.scale_alpha(0.65), width: 1.0, radius: 18.0.into() },
                ..Default::default()
            });
        return Some(container(stack![
            row![text("FastCord Aurora").font(crate::fonts::BOLD).size(18).color(tint),
                Space::new().width(Length::Fill),
                text(right).size(12).color(app.theme.muted)]
                .align_y(iced::Alignment::Center).height(Length::Fill),
            container(pill).width(Length::Fill).height(Length::Fill)
                .align_x(iced::Alignment::Center).align_y(iced::Alignment::Center)
        ]).padding([0,13]).height(bar.height)
          .style(move |_| iced::widget::container::Style {
              background: Some(ground.into()),
              border: iced::Border { color: edge, width: 1.0, radius: 12.0.into() },
              ..Default::default()
          }).into());
    }
    // As in Slint: the workspaces at the left, the centre label in the''')
# Immersive calls: streams use a large stage with participant cards below,
# while voice-only calls keep a central speaking signal with an orbital strip.
# Existing stage logic is preserved for cameras, focused tiles and small screens.
stage=UI/"call/stage/mod.rs"
edit(stage,'    let (tiles, content) = tiles(\n        slots.len(),','''    if focused.is_none() && !full && let Some((bounds, content)) = aurora_layout(app, &slots, size) {
        return (slots, None, bounds, content);
    }
    let (tiles, content) = tiles(
        slots.len(),''')
edit(stage,'/// What the corner picture shows while the call is off screen.','''fn aurora_layout(app: &App, slots: &[Slot], size: Size) -> Option<(Vec<Rectangle>, f32)> {
    if !app.theme.id.starts_with("installed:com.fastcord.aurora.")
        || !voice_panel(app)
        || size.width < 530.0
        || size.height < 330.0
    {
        return None;
    }

    let main = slots.iter().position(|slot| {
        matches!(slot, Slot::OwnScreen | Slot::Stream(_))
    });
    let Some(main) = main else {
        return aurora_orbit(app, slots, size).map(|bounds| (bounds, size.height));
    };

    let inset = 20.0;
    let gap = 12.0;
    let span = size.width - 2.0 * inset;
    let others = slots.len().saturating_sub(1);
    let strip_height = if others == 0 {
        0.0
    } else {
        let strip_width = ((span - (others as f32 - 1.0) * gap) / others as f32)
            .clamp(120.0, 192.0);
        let strip_columns = ((span + gap) / (strip_width + gap))
            .floor()
            .min(others as f32)
            .max(1.0) as usize;
        let strip_rows = others.div_ceil(strip_columns);
        let tile_height = strip_width * 9.0 / 16.0;
        strip_rows as f32 * tile_height
            + (strip_rows as f32 - 1.0).max(0.0) * gap
    };
    let strip_room = if others == 0 { 0.0 } else { strip_height + gap };
    let top = inset;
    let main_height = (size.height - top - strip_room - inset).max(160.0);
    let mut bounds =
        vec![Rectangle::new(iced::Point::new(0.0, size.height), Size::ZERO); slots.len()];
    let round = |x: f32, y: f32, width: f32, height: f32| Rectangle {
        x: x.round(),
        y: y.round(),
        width: width.round(),
        height: height.round(),
    };
    bounds[main] = round(inset, top, span, main_height);

    if others > 0 {
        let strip_width = ((span - (others as f32 - 1.0) * gap) / others as f32)
            .clamp(120.0, 192.0);
        let tile_height = strip_width * 9.0 / 16.0;
        let strip_columns = ((span + gap) / (strip_width + gap))
            .floor()
            .min(others as f32)
            .max(1.0) as usize;
        let strip_rows = others.div_ceil(strip_columns);
        let strip_height = strip_rows as f32 * tile_height
            + (strip_rows as f32 - 1.0).max(0.0) * gap;
        let actual_width = strip_columns as f32 * strip_width
            + (strip_columns as f32 - 1.0).max(0.0) * gap;
        let first_x = (size.width - actual_width) / 2.0;
        let strip_top = size.height - inset - strip_height;
        let mut place = 0;
        for (index, slot) in slots.iter().enumerate() {
            if index == main {
                continue;
            }
            let column = place % strip_columns;
            bounds[index] = round(
                first_x + column as f32 * (strip_width + gap),
                strip_top + (place / strip_columns) as f32 * (tile_height + gap),
                strip_width,
                tile_height,
            );
            place += 1;
        }
    }

    let content = size.height.max(top + main_height + strip_room + inset);
    Some((bounds, content))
}

fn aurora_orbit(app: &App, slots: &[Slot], size: Size) -> Option<Vec<Rectangle>> {
    if !app.theme.id.starts_with("installed:com.fastcord.aurora.") ||
        !voice_panel(app) || !(3..=8).contains(&slots.len()) ||
        size.width < 530.0 || size.height < 330.0 {
        return None;
    }
    let voice = &app.client.state().voice;
    if !slots.iter().all(|slot| match *slot {
        Slot::Person(i) => voice.participants.get(i).is_some_and(|p| !p.streaming && p.video.is_none()),
        _ => false
    }) { return None; }
    let n=slots.len();
    let side=(size.width.min(size.height) * 0.26).clamp(72.0,142.0);
    let rx=(size.width-side)/2.0-18.0;
    let ry=(size.height-side)/2.0-14.0;
    Some((0..n).map(|i| {
        let angle=i as f32 * std::f32::consts::TAU/n as f32-std::f32::consts::FRAC_PI_2;
        Rectangle {x:size.width/2.0+rx*angle.cos()-side/2.0,
            y:size.height/2.0+ry*angle.sin()-side/2.0,width:side,height:side}
    }).collect())
}

/// What the corner picture shows while the call is off screen.''')
edit(stage,'    for (place, (slot, bounds)) in slots.iter().zip(&tiles).enumerate() {','''    if focused.is_none() && aurora_orbit(app, &slots, size).is_some() {
        let active = app.client.state().voice.participants.iter().filter(|p| speaking(p)).count();
        let tint = if active > 0 { app.theme.live } else { app.theme.accent };
        let face = container(column![
            text(match active { 0=>"· · · · ·", 1=>"▂▄█▄▂", _=>"▅█▃█▅" }).size(23).color(tint),
            text("Aurora Voice").size(13).color(app.theme.text),
            text(format!("{} en llamada", slots.len())).size(11).color(app.theme.muted)
        ].spacing(3).align_x(Alignment::Center)).center(108.0)
          .style(move |_| iced::widget::container::Style {
              background: Some(tint.scale_alpha(0.075).into()),
              border: iced::Border { color:tint.scale_alpha(0.65), width: 1.0, radius:54.0.into() },
              ..Default::default()
          });
        layers = layers.push(pin(face).x(size.width/2.0-54.0).y(size.height/2.0-54.0));
    }
    for (place, (slot, bounds)) in slots.iter().zip(&tiles).enumerate() {''')
# Keep the call leave action circular in Aurora while preserving the gel leave pill elsewhere.
edit(stage,"fn call_controls(app: &App) -> Element<'_, Message> {",
     """fn call_controls(app: &App) -> Element<'_, Message> {
    let aurora = app.theme.id.starts_with("installed:com.fastcord.aurora.");""")
edit(stage,'            (76.0, ROUND),',
     '(if aurora { ROUND } else { 76.0 }, ROUND),')
edit(stage,'.width(76)\n    .height(ROUND)',
     '.width(if aurora { ROUND } else { 76.0 })\n    .height(ROUND)')

# Keep update checks automatic, and allow explicit opt-in auto-install (no surprise restart).
updates=UI/"updates.rs"
edit(updates,'    if app.announce_updates && updates.shown(&choices).status != UpdateStatus::Checking {','''    let shown = updates.shown(&choices);
    if !app.layout.prefs.fastcord_checks_disabled && app.layout.prefs.fastcord_auto_install && !app.client.state().voice.active() &&
        shown.can_install && shown.status == UpdateStatus::Available && !shown.installing &&
        shown.install_error.is_empty() {
        updates.install(&choices);
    }
    if app.announce_updates && shown.status != UpdateStatus::Checking {''')
about=UI/"settings/pages/about.rs"
edit(about,'        let ink = crate::theme::rgb(theme.text);','''        let updates = updates.push(
            form::setting("Instalar actualizaciones de Aurora automáticamente")
                .switch(theme, prefs.fastcord_auto_install,
                    Some(pref(Pref::Nightlies(!prefs.fastcord_auto_install))))
                .view(look),
        );
        let ink = crate::theme::rgb(theme.text);''')
# Until a supported native commerce integration is available, provide explicit
# links to Discord's own service (no simulated balances, no credential sharing).
side=UI/"sidebar/mod.rs"
edit(side,'    Requests,\n    Browse,','    Requests,\n    AuroraShop,\n    AuroraQuests,\n    AuroraNitro,\n    Browse,')
edit(side,'        Event::Browse => app.client.dispatch(Action::BrowseChannels),','''        Event::AuroraShop => { crate::browser::open("https://discord.com/shop"); }
        Event::AuroraQuests => { crate::browser::open("https://discord.com/quests"); }
        Event::AuroraNitro => { crate::browser::open("https://discord.com/nitro"); }
        Event::Browse => app.client.dispatch(Action::BrowseChannels),''')
edit(side,'        let mut top = column![header];','''        let mut top = column![header];
        if self.s.header.server.is_none() && theme.id.starts_with("installed:com.fastcord.aurora.") {
            let ink = theme.text;
            let ground = theme.panel;
            let tint = theme.accent;
            let link = |label: &'static str, event: Event| {
                iced::widget::button(iced::widget::text(label).size(12).color(ink))
                    .width(Length::Fill).padding([7,10])
                    .on_press(Message::Side(event))
                    .style(move |_: &iced::Theme, status| iced::widget::button::Style {
                        background: Some((if matches!(status, iced::widget::button::Status::Hovered) {
                            tint.scale_alpha(0.17)
                        } else { ground }).into()),
                        border: iced::Border { color: tint.scale_alpha(0.22), width: 1.0, radius: 8.0.into() },
                        text_color: ink,
                        ..Default::default()
                    })
            };
            top = top.push(container(column![
                iced::widget::text("DISCORD · NAVEGADOR").size(10).color(theme.muted),
                link("✦ Nitro ↗", Event::AuroraNitro),
                link("◇ Tienda de orbes ↗", Event::AuroraShop),
                link("◈ Misiones ↗", Event::AuroraQuests)
            ].spacing(4)).padding([7,8]));
        }''')

# Original FastCord Aurora faceted A for taskbar, executable and rail.
icon = Image.new("RGBA",(192,192))
d = ImageDraw.Draw(icon)
d.ellipse((12,73,180,136),outline=(111,210,248,255),width=5)
d.polygon([(96,12),(37,167),(68,153),(96,66)],fill=(197,234,255,255))
d.polygon([(96,12),(155,167),(124,153),(96,66)],fill=(149,106,249,255))
d.polygon([(68,153),(82,126),(110,126),(124,153),(96,144)],fill=(106,226,250,255))
d.line([(37,167),(96,12),(155,167)],fill=(237,247,255,255),width=3)
icon.save("assets/icons/app/yapfast.ico",sizes=[(16,16),(32,32),(48,48),(64,64)])
# The existing native rail glyph requires an SVG asset; this is our own mark.
svg = """<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 192 192"><ellipse cx="96" cy="104" rx="84" ry="31.5" fill="none" stroke="#6fd2f8" stroke-width="5"/><path d="M96 12 37 167 68 153 96 66Z" fill="#c5eaff"/><path d="M96 12 155 167 124 153 96 66Z" fill="#956af9"/><path d="M68 153 82 126 110 126 124 153 96 144Z" fill="#6ae2fa"/><path d="M37 167 96 12 155 167" fill="none" stroke="#edf7ff" stroke-width="3"/></svg>"""
for path in ["assets/icons/ui/logo.svg","assets/icons/app/icon.svg"]:
    Path(path).write_text(svg)

edit(UI/"settings/updates.rs",'            let mut install = column![', '''            let mut install = column![
                text("Aurora está evolucionando").size(19).color(theme.text),
                text("FastCord Aurora V3 · Nueva actualización").size(13).color(theme.muted),
                text(format!("{:.0}%", fraction * 100.0)).size(26).color(theme.accent),''')
edit(UI/"profile/body.rs", "        pointed,\n        inks.ground,\n        mode,", """        pointed,
        if ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.") { ctx.look.theme.accent } else { inks.ground },
        mode,""")
edit(UI/"layout.rs", "        if layout.voice.uses_custom_sounds() {", """        if root.join(".aurora-themes-v1").is_file() && layout.first_version.as_deref() != Some("3.0.0") && !root.join(".aurora-migrated").exists() {
            if matches!(layout.theme.as_deref(), None | Some("bonfire")) {
                layout.theme = Some("installed:com.fastcord.aurora.amethyst".into());
                store(root, "theme", &layout.theme);
            }
            let _ = std::fs::write(root.join(".aurora-migrated"), b"1");
        }
        if layout.voice.uses_custom_sounds() {""")

edit(UI/"profile/body.rs", "    let ring = size + 12.0;", """    let pointed = pointed || (ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.")
        && !ctx.layout.reduced_motion() && ctx.pace.runs());
    let aurora_gifs = ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.");
    let ring = size + 12.0;""")

# Aurora profile GIFs play on visible profile cards, not only on hover or
# when the global "other images" category is enabled. Still respect Animate
# and reduced-motion preferences, and keep fetching GIF frames on demand.
pictures=UI/"pictures.rs"
edit(pictures, "    pub fn moving(self, url: &str, size: Size, at: Rectangle, cover: bool) -> Option<Animated<'a>> {", """    fn profile_gif(
        self,
        picture: &Arc<Picture>,
        size: Size,
        at: Rectangle,
        cover: bool,
    ) -> Option<Animated<'a>> {
        if !self.plays || self.layout.reduced_motion() || picture.animation.is_none() {
            return None;
        }
        let hover = false;
        let still = if hover {
            self.fit(picture, at.width as u32, at.height as u32, cover)
        } else {
            None
        };
        Some(
            self.pictures
                .animated(picture, size, at, cover, self.media_look())
                .still(still)
                .on_hover(hover),
        )
    }

    pub fn moving_profile_gif(
        self,
        url: &str,
        size: Size,
        at: Rectangle,
        cover: bool,
    ) -> Option<Animated<'a>> {
        let picture = self.state.pictures.get(url)?;
        self.profile_gif(picture, size, at, cover)
    }

    pub fn picked_profile_gif(
        self,
        picture: &Arc<Picture>,
        size: Size,
        at: Rectangle,
        cover: bool,
    ) -> Option<Animated<'a>> {
        self.profile_gif(picture, size, at, cover)
    }

    pub fn moving(self, url: &str, size: Size, at: Rectangle, cover: bool) -> Option<Animated<'a>> {""")

edit(UI/"profile/body.rs", "    let moving = profile.banner.as_deref()", """    let aurora_gifs = ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.");
    let moving = profile.banner.as_deref()""")
edit(UI/"profile/body.rs", """    let moving = profile.banner.as_deref()
        .filter(|_| background)
        .and_then(|url| shown.picked.borrow().get(url).cloned())
        .and_then(|pic| ctx.picked_gif(&pic, banner_size, Rectangle::with_size(banner_size)))
        .or_else(|| profile
        .banner
        .as_deref()
        .filter(|_| background)
        .and_then(chat::moving_banner)
        .and_then(|url| ctx.moving(&url, banner_size, Rectangle::with_size(banner_size), true)));""", """                let moving = profile.banner.as_deref()
        .filter(|_| background)
        .and_then(|url| shown.picked.borrow().get(url).cloned())
        .and_then(|pic| {
            if aurora_gifs {
                ctx.picked_profile_gif(&pic, banner_size, Rectangle::with_size(banner_size), true)
            } else {
                ctx.picked_gif(&pic, banner_size, Rectangle::with_size(banner_size))
            }
        })
        .or_else(|| profile
            .banner
            .as_deref()
            .filter(|_| background)
            .and_then(|url| {
                if aurora_gifs {
                    chat::moving_banner(url).and_then(|url|
                        ctx.moving_profile_gif(&url, banner_size, Rectangle::with_size(banner_size), true))
                } else {
                    chat::moving_banner(url).and_then(|url|
                        ctx.moving(&url, banner_size, Rectangle::with_size(banner_size), true))
                }
            }));""")
edit(UI/"profile/body.rs", """    let moving = profile.avatar.as_deref()
        .and_then(|url| shown.picked.borrow().get(url).cloned())
        .and_then(|pic| ctx.picked_gif(&pic, ring_size, at))
        .or_else(|| profile
        .avatar
        .as_deref()
        .filter(|_| pointed)
        .and_then(looks::moving_avatar)
        .and_then(|url| ctx.moving(&url, ring_size, at, true)));""", """    let moving = profile.avatar.as_deref()
        .and_then(|url| shown.picked.borrow().get(url).cloned())
        .and_then(|pic| {
            if aurora_gifs {
                ctx.picked_profile_gif(&pic, ring_size, at, true)
            } else {
                ctx.picked_gif(&pic, ring_size, at)
            }
        })
        .or_else(|| profile.avatar.as_deref().and_then(|url| {
            if aurora_gifs {
                looks::moving_avatar(url).and_then(|url|
                    ctx.moving_profile_gif(&url, ring_size, at, true))
            } else {
                pointed.then(|| looks::moving_avatar(url))
                    .flatten()
                    .and_then(|url| ctx.moving(&url, ring_size, at, true))
            }
        }));""")

edit(UI/"profile/mod.rs", """        if pointed || shown.look.view.large {
            urls.extend(decoration.map(looks::animated_url));
            // A Nitro avatar's GIF, only while it would play.
            if ctx.plays_kind(crate::layout::AnimationKind::Other) {
                urls.extend(profile.avatar.as_deref().and_then(looks::moving_avatar));
            }
        }""", """        let aurora_gifs = ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.")
            && ctx.plays && !ctx.layout.reduced_motion();
        if pointed || shown.look.view.large {
            urls.extend(decoration.map(looks::animated_url));
        }
        if aurora_gifs || ((pointed || shown.look.view.large)
            && ctx.plays_kind(crate::layout::AnimationKind::Other)) {
            urls.extend(profile.avatar.as_deref().and_then(looks::moving_avatar));
        }""")
edit(UI/"profile/editor/mod.rs", """    let mut urls: Vec<String> = [
        profile.avatar.clone(),
        banner.map(str::to_owned),""", """    let moving_avatar = (ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.")
        && ctx.plays && !ctx.layout.reduced_motion())
        .then(|| profile.avatar.as_deref().and_then(crate::looks::moving_avatar))
        .flatten();
    let mut urls: Vec<String> = [
        profile.avatar.clone(),
        moving_avatar,
        banner.map(str::to_owned),""")

edit(UI/"profile/editor/card.rs", """    let moving = profile.banner.as_deref()
        .filter(|_| background)
        .and_then(|url| shown.picked.borrow().get(url).cloned())
        .and_then(|pic| ctx.picked_gif(&pic, banner_size, Rectangle::with_size(banner_size)))
        .or_else(|| profile
        .banner
        .as_deref()
        .filter(|_| background && width == still_width)
        .and_then(chat::moving_banner)
        .and_then(|url| ctx.moving(&url, banner_size, Rectangle::with_size(banner_size), true)));""", """    let aurora_gifs = ctx.look.theme.id.starts_with("installed:com.fastcord.aurora.");
    let moving = profile.banner
        .as_deref()
        .filter(|_| background)
        .and_then(|url| shown.picked.borrow().get(url).cloned())
        .and_then(|pic| {
            if aurora_gifs {
                ctx.picked_profile_gif(&pic, banner_size, Rectangle::with_size(banner_size), true)
            } else {
                ctx.picked_gif(&pic, banner_size, Rectangle::with_size(banner_size))
            }
        })
        .or_else(|| profile.banner.as_deref().filter(|_| background)
            .and_then(|url| {
                if aurora_gifs {
                    chat::moving_banner(url).and_then(|url|
                        ctx.moving_profile_gif(&url, banner_size, Rectangle::with_size(banner_size), true))
                } else if width == still_width {
                    chat::moving_banner(url).and_then(|url|
                        ctx.moving(&url, banner_size, Rectangle::with_size(banner_size), true))
                } else {
                    None
                }
            }));""")

# FastCord Aurora search: find friends and DMs by nickname, display name,
# Discord username or a short misspelling, instead of requiring exact text.
edit(UI/"sidebar/rows.rs", "pub fn sidebar_in(", """fn fastcord_query_text(value: &str) -> String {
    value
        .trim()
        .to_lowercase()
        .chars()
        .filter(|c| c.is_alphanumeric())
        .collect()
}

fn fastcord_query_distance(left: &str, right: &str) -> usize {
    let left: Vec<char> = left.chars().collect();
    let right: Vec<char> = right.chars().collect();
    let mut previous: Vec<usize> = (0..=right.len()).collect();
    for (row, a) in left.iter().enumerate() {
        let mut current = vec![row + 1];
        for (column, b) in right.iter().enumerate() {
            current.push(
                if a == b {
                    previous[column]
                } else {
                    (previous[column] + 1)
                        .min(previous[column + 1] + 1)
                        .min(current[column] + 1)
                },
            );
        }
        previous = current;
    }
    previous[right.len()]
}

fn fastcord_query_match(value: &str, query: &str) -> bool {
    let haystack = fastcord_query_text(value);
    let needle = fastcord_query_text(query);
    if needle.is_empty() {
        return true;
    }
    if haystack.contains(&needle) {
        return true;
    }
    if needle.len() < 3 {
        return false;
    }
    let distance_limit = if needle.len() <= 5 {
        1
    } else if needle.len() <= 10 {
        2
    } else {
        3
    };
    haystack
        .split_whitespace()
        .any(|word| fastcord_query_distance(word, &needle) <= distance_limit)
        || fastcord_query_distance(&haystack, &needle) <= distance_limit
}

fn fastcord_room_match(state: &AppState, room: &ChatRoom, query: &str) -> bool {
    if fastcord_query_match(&room.name, query) {
        return true;
    }
    room.person.as_deref().is_some_and(|id| {
        state.friends.iter().any(|friend| {
            friend.id == id
                && (fastcord_query_match(&friend.name, query)
                    || friend
                        .nickname
                        .as_deref()
                        .is_some_and(|nickname| fastcord_query_match(nickname, query)))
        })
    })
}

pub fn sidebar_in(""")
edit(UI/"sidebar/rows.rs",
     ".filter(|room| room.name.to_lowercase().contains(&query))",
     ".filter(|room| fastcord_room_match(state, room, &query))",
     2)
edit(UI/"sidebar/rows.rs",
     "if !name.to_lowercase().contains(&query) {",
     "if !fastcord_query_match(name, &query) {")

edit(UI/"friends/mod.rs",
     "fn friends_shown<'a>(ctx: crate::ctx::Ctx<'a>) -> Vec<&'a Friend> {",
     """fn fastcord_friend_match(friend: &Friend, query: &str) -> bool {
    let normalize = |value: &str| {
        value
            .trim()
            .to_lowercase()
            .chars()
            .filter(|c| c.is_alphanumeric())
            .collect::<String>()
    };
    let needle = normalize(query);
    if needle.is_empty() {
        return true;
    }
    let haystack = normalize(&friend.name);
    if haystack.contains(&needle) {
        return true;
    }
    if let Some(nickname) = friend.nickname.as_deref() {
        if normalize(nickname).contains(&needle) {
            return true;
        }
    }
    let distance = |left: &str, right: &str| {
        let left: Vec<char> = left.chars().collect();
        let right: Vec<char> = right.chars().collect();
        let mut previous: Vec<usize> = (0..=right.len()).collect();
        for (row, a) in left.iter().enumerate() {
            let mut current = vec![row + 1];
            for (column, b) in right.iter().enumerate() {
                current.push(
                    if a == b {
                        previous[column]
                    } else {
                        (previous[column] + 1)
                            .min(previous[column + 1] + 1)
                            .min(current[column] + 1)
                    },
                );
            }
            previous = current;
        }
        previous[right.len()]
    };
    if needle.len() < 3 {
        return false;
    }
    let limit = if needle.len() <= 5 { 1 } else if needle.len() <= 10 { 2 } else { 3 };
    distance(&haystack, &needle) <= limit
        || friend.nickname.as_deref().is_some_and(|nickname| {
            distance(&normalize(nickname), &needle) <= limit
        })
}

fn friends_shown<'a>(ctx: crate::ctx::Ctx<'a>) -> Vec<&'a Friend> {""")
edit(UI/"friends/mod.rs",
     ".filter(|friend| query.is_empty() || friend.name.to_lowercase().contains(&query))",
     ".filter(|friend| fastcord_friend_match(friend, &query))")

edit(stage, "    if focused.is_none() && aurora_orbit(app, &slots, size).is_some() {", """    let orbital = focused.is_none() && aurora_orbit(app, &slots, size).is_some();
    if orbital {""")
edit(stage, "focused == Some(place), full);", "focused == Some(place), full, orbital);")
edit(stage, """    large: bool,
    full: bool,
) -> Element<'_, Message> {""", """    large: bool,
    full: bool,
    orbital: bool,
) -> Element<'_, Message> {""")
edit(stage, "                let side = side.round();", """                let side = if orbital { (size.height - below - 6.0).max(16.0).round() } else { side.round() };""")
edit(stage, "                (content.into(), theme.raised)", """                (content.into(), if orbital { Color::TRANSPARENT } else { theme.raised })""")
edit(stage, '    tile = tile.surface(theme, "call");', '''    if orbital {
        tile = tile.radius(size.width * 0.5);
    } else {
        tile = tile.surface(theme, "call");
    }''')

edit(UI/"profile/editor/page.rs", "fn picture_buttons<", """pub(super) fn picture_buttons<""")

edit(UI/"profile/editor/page.rs", "ProfilePicture::Avatar => tr(\"Change Avatar\"),\n        ProfilePicture::Banner => tr(\"Change Banner\"),", """ProfilePicture::Avatar if core.animated() => "Cambiar avatar · GIF o imagen",
        ProfilePicture::Banner if may => "Cambiar banner · GIF o imagen",
        ProfilePicture::Avatar => tr("Change Avatar"),
        ProfilePicture::Banner => tr("Change Banner"),""")

edit(UI/"profile/editor/mod.rs", "                            .add_filter(tr(\"Pictures\"), &[\"png\", \"jpg\", \"jpeg\", \"gif\", \"webp\"])", """                            .add_filter(tr("Pictures"), &["png", "jpg", "jpeg", "gif", "webp"])
                            .add_filter("GIF animado", &["gif"])""")

edit(UI/"profile/mod.rs", "        urls.extend(cosmetics.background(profile.banner.clone()));", """        urls.extend(cosmetics.background(profile.banner.clone()));
        urls.extend(profile.avatar.clone());
        if ctx.plays && !ctx.layout.reduced_motion() {
            urls.extend(cosmetics.background(profile.banner.as_deref()).and_then(chat::moving_banner));
            urls.extend(profile.avatar.as_deref().and_then(looks::moving_avatar));
            urls.extend(cosmetics.decoration(profile.decoration.as_deref()).map(looks::animated_url));
        }
        urls.extend(cosmetics.decoration(profile.decoration.as_deref()).map(str::to_owned));""")

edit(UI/"profile/body.rs", "pub(super) fn profile_avatar", """pub(crate) fn profile_avatar""")

edit(UI/"profile/body.rs", "    let mut top = stack![", """    let mut banner = mouse_area(banner);
    if let Some(url) = profile.banner.as_deref().filter(|url| background && url.starts_with("https://")) {
        banner = banner.on_press(Message::Image(crate::image_viewer::Event::OpenAvatar(
            profile.name.clone(), chat::moving_banner(url).unwrap_or_else(|| url.to_owned())
        ))).interaction(iced::mouse::Interaction::Pointer);
    }
    let mut top = stack![""")

edit(UI/"status.rs", "        let ring = inks.ground;", """        let mut banner_area = mouse_area(banner);
        if let Some(url) = profile.and_then(|p| p.banner.as_deref()).filter(|url| background && url.starts_with("https://")) {
            let full = yapfast_core::chat::moving_banner(url).unwrap_or_else(|| url.to_owned());
            banner_area = banner_area.on_press(Message::Image(crate::image_viewer::Event::OpenAvatar(
                account.name.clone(), full
            ))).interaction(iced::mouse::Interaction::Pointer);
        }
        let ring = inks.ground;""")

edit(UI/"status.rs", "        if let Some(picture) = card\n            .filter(|_| background)", """        let size = iced::Size::new(POPOVER, BANNER);
        let animated = profile.and_then(|p| p.banner.as_deref())
            .filter(|_| background)
            .and_then(yapfast_core::chat::moving_banner)
            .and_then(|url| self.cx.moving_profile_gif(&url, size, iced::Rectangle::with_size(size), true));
        if let Some(frames) = animated {
            banner = banner.push(frames.radius_each([8.0, 8.0, 0.0, 0.0]));
        } else if let Some(picture) = card
            .filter(|_| background)""")

edit(UI/"status.rs", "            banner,\n            placed(account.viewable_avatar(face), 12.0, 36.0),", """            banner_area,
            placed(account.viewable_avatar(face), 12.0, 36.0),""")

edit(UI/"status.rs", "        let mut name = row![", """        let face: Element<'a, Message> = match card {
            Some(shown) if shown.look.profile().avatar.is_some() => {
                let mut portrait = stack![crate::profile::body::profile_avatar(
                    self.cx, shown, 76.0, true, ring, crate::profile::Mode::Card
                )];
                if shown.look.presence.is_none()
                    && let Some(dot) = self.cx.mark(Mark::Dot(status.indicator(), rgb(ring))) {
                    portrait = portrait.push(placed(Pic::square(dot, DOT), 66.0, 65.0));
                }
                portrait.into()
            }
            _ => face.into(),
        };
        let mut name = row![""")


# FastCord: expose the native wallpaper theme creator directly.
edit(UI/"settings/theme_creator.rs", "pub enum Event {\n    Open,", "pub enum Event {\n    Open,\n    OpenPicture,")
edit(UI/"settings/theme_creator.rs", "            Event::Open => {", "            Event::OpenPicture => {\n                self.open_creator(cx);\n                return self.creator.as_ref().map_or_else(Task::none, |creator| pick_picture(creator.generation));\n            }\n            Event::Open => {")
edit(UI/"settings/theme_page.rs", "                action(theme, \"Importar desde archivo\", Kind::Plain,", "                action(theme, \"Elegir imagen de fondo\", Kind::Plain,\n                    Some(theme_message(Event::Creator(theme_creator::Event::OpenPicture)))),\n                action(theme, \"Importar desde archivo\", Kind::Plain,")
edit(UI/"settings/theme_creator.rs", "\"Choose a picture for your theme\"", "\"Elige una imagen de fondo\"")
edit(UI/"settings/theme_creator.rs", "\"Choose another picture\"", "\"Cambiar imagen de fondo\"")
edit(UI/"settings/theme_creator.rs", "\"Choose a picture\"", "\"Elegir imagen de fondo\"")
edit(UI/"settings/theme_creator.rs", "\"The picture goes behind FastCord, and its colours become the theme's.\"", "\"La imagen se aplica detrás de FastCord. Ajusta la transparencia, el brillo y el desenfoque y guarda tu tema.\"")
edit(UI/"settings/theme_creator.rs", "\"Save theme\"", "\"Guardar tema\"")

# Standalone V4 identity and disabled stable registrations/updates.
edit(CORE/"lib.rs", "ProjectDirs::from(\"io.github\", \"yapfast\", \"Yapfast\")", "ProjectDirs::from(\"io.github\", \"CUELLO\", \"FastCord V4 Prueba\")")
edit(CORE/"session/store.rs", "const SERVICE: &str = \"io.github.Dannfdezz.CuelloCord\";", "const SERVICE: &str = \"io.github.Dannfdezz.FastCordV4\";")
edit(Path("crates/yapfast-discord/src/token.rs"), "const SERVICE: &str = \"io.github.Dannfdezz.CuelloCord\";", "const SERVICE: &str = \"io.github.Dannfdezz.FastCordV4\";")
edit(SRC/"main.rs", "const APP_ID: &str = \"io.github.Dannfdezz.CuelloCord\";", "const APP_ID: &str = \"io.github.Dannfdezz.FastCordV4\";")
edit(SRC/"main.rs", "        if protocol::SUPPORTED {\n            protocol::refresh(&root);\n        }\n        autostart::refresh();", "        // Standalone V4 preview: leave stable client registrations alone.")
edit(SRC/"desktop.rs", "fn updates(&self) -> Option<&dyn yapfast_iced::Updates> {\n        Some(self)\n    }", "fn updates(&self) -> Option<&dyn yapfast_iced::Updates> {\n        None\n    }")
edit(SRC/"desktop.rs", "(crate::autostart::SUPPORTED && !self.preview).then(crate::autostart::mode)", "None")
edit(SRC/"desktop.rs", "(crate::protocol::SUPPORTED && !self.preview)\n            .then(|| crate::protocol::discord_enabled(root))", "None")
edit(SRC/"main.rs", "headline: format!(\"FastCord Aurora {}\", build.version()),", "headline: format!(\"FastCord V4 Prueba {}\", build.version()),")
edit(SRC/"main.rs", "channel: \"Aurora V3\".to_owned(),", "channel: \"V4 Prueba\".to_owned(),")
edit(SRC/"main.rs", "summary: format!(\"FastCord Aurora {}\", build.version()),", "summary: format!(\"FastCord V4 Prueba {}\", build.version()),")
