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
    od.ellipse((62*sc,87*sc,213*sc,147*sc),outline=(*b,180),width=2*sc)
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
    d.text((W*sc//2,180*sc),"fastcord aurora.",font=font("DejaVuSans-Bold.ttf",23*sc),fill=(244,246,255,255),anchor="mm")
    d.text((W*sc//2,212*sc),"E V O L U T I O N",font=font("DejaVuSans.ttf",10*sc),fill=(178,196,230,255),anchor="mm")
    d.text((W*sc//2,276*sc),"V3.0",font=font("DejaVuSans.ttf",11*sc),fill=(172,190,224,255),anchor="mm")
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
    scene(640,360,a,b).save(ASSETS/f"{id}.png",optimize=True)
    (ASSETS/f"{id}.bgra").write_bytes(splash(a,b).tobytes("raw","BGRX"))
    bundle.append(f'("{id}", include_str!("aurora_assets/{id}.json"), include_bytes!("aurora_assets/{id}.png"), include_bytes!("aurora_assets/{id}.bgra"))')
(SRC/"aurora_assets.rs").write_text('pub const PACKS: &[(&str, &str, &[u8], &[u8])] = &[\n'+',\n'.join(bundle)+'\n];\n')
shutil.copyfile(HERE/"aurora.rs",SRC/"aurora.rs")

# Independent app, data and credential identities. Never share sign-out with stable.
for path in [CORE/"lib.rs", SRC/"main.rs", SRC/"autostart.rs", SRC/"notify.rs", UI/"shell.rs"]:
    p=Path(path);s=p.read_text()
    s=s.replace("FastCordV3Lab","FastCordAurora").replace("FastCord V3 Lab","FastCord Aurora").replace("FastCord V3 · Pruebas","FastCord Aurora V3")
    p.write_text(s)
for path in [Path("crates/yapfast-discord/src/token.rs"),CORE/"session/store.rs"]:
    p=Path(path);s=p.read_text()
    assert "io.github.Dannfdezz.CuelloCord" in s
    p.write_text(s.replace("io.github.Dannfdezz.CuelloCord","io.github.Dannfdezz.FastCordAurora"))
edit(SRC/"desktop.rs","fn updates(&self) -> Option<&dyn yapfast_iced::Updates> {\n        None","fn updates(&self) -> Option<&dyn yapfast_iced::Updates> {\n        Some(self)")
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
# Immersive voice: arrange real participants around a central speaking signal.
# Existing stage logic is preserved for cameras, streams, focused tiles and small screens.
stage=UI/"call/stage/mod.rs"
edit(stage,'    let (tiles, content) = tiles(\n        slots.len(),','''    if focused.is_none() && !full && let Some(bounds) = aurora_orbit(app, &slots, size) {
        return (slots, None, bounds, size.height);
    }
    let (tiles, content) = tiles(
        slots.len(),''')
edit(stage,'/// What the corner picture shows while the call is off screen.','''fn aurora_orbit(app: &App, slots: &[Slot], size: Size) -> Option<Vec<Rectangle>> {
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
            text("◈  ◇  ◈").size(23).color(tint),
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
# Select only Aurora prereleases and the precise installer, never a stable release.
update=SRC/"update.rs"
p=update;s=p.read_text()
begin=s.index('        .filter(|release| !release.draft && !release.prerelease)')
end=s.index('        .filter_map(|release| {',begin)
s=s[:begin]+'''        .filter(|release| !release.draft && release.prerelease && aurora_tag(&release.tag_name))
'''+s[end:]
anchor='/// Reads GitHub\'s list of releases'
i=s.index(anchor)
s=s[:i]+'''fn aurora_tag(tag: &str) -> bool {
    let Some(n) = tag.strip_prefix("v3.0.0-alpha.") else { return false; };
    !n.is_empty() && n.len() <= 9 && !n.starts_with('0') &&
        n.bytes().all(|b| b.is_ascii_digit())
}

#[cfg(test)]
#[test]
fn aurora_rejects_stable_and_legacy_tags() {
    assert!(aurora_tag("v3.0.0-alpha.1"));
    assert!(aurora_tag("v3.0.0-alpha.99"));
    for tag in ["v2.0.5","v3.0.0","v3.0.0-alpha.0","v3.0.0-alpha.01","v3.0.0-beta.2","v3.0.0-nightly.1","v3.0.0-alpha.1+other"] {
        assert!(!aurora_tag(tag), "{tag}");
    }
}

'''+s[i:]
s=s.replace('if channel == Channel::Development {','if channel == Channel::Development && current.core != [3,0,0] {')
s=s.replace('.filter(|release| nightlies || !release.version.is_nightly())','.filter(|release| aurora_tag(&release.tag) && (nightlies || !release.version.is_nightly()))')
p.write_text(s)
installer=SRC/"update/install.rs"
edit(installer,"/fastcord/main/updates/keys/", "/fastcord/aurora-v3/updates/keys/")
edit(installer,'    let appimage = std::env::var_os("APPIMAGE").map(PathBuf::from);','''    if program.file_name().and_then(|n| n.to_str()) != Some("FastCord-Aurora.exe") {
        return Err("La actualización solo está disponible para FastCord Aurora instalado.".into());
    }
    let appimage = std::env::var_os("APPIMAGE").map(PathBuf::from);''')
edit(installer,'.find(|asset| of_flavour(&asset.name, suffix, flavour))',
     '.find(|asset| of_flavour(&asset.name, suffix, flavour) && asset.name == format!("FastCord-Aurora-{}-windows-x64-setup.exe", release.tag.trim_start_matches(\'v\')))')
edit(installer,'join("yapfast-update")','join("fastcord-aurora-update")',n=2)
# Keep update checks automatic, and allow explicit opt-in auto-install (no surprise restart).
updates=UI/"updates.rs"
edit(updates,'    if app.announce_updates && updates.shown(&choices).status != UpdateStatus::Checking {','''    let shown = updates.shown(&choices);
    if app.layout.prefs.fastcord_auto_install && !app.client.state().voice.active() &&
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
