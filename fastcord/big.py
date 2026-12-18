"""FastCord native settings. Apply after the base and updater overlays."""
from pathlib import Path
import json
ui = Path("crates/yapfast-iced/src")
core = Path("crates/yapfast-core/src")
def edit(file, old, new):
    p = ui/file if isinstance(file,str) else file
    data = p.read_text()
    assert data.count(old)==1,(file,old)
    p.write_text(data.replace(old,new))

edit("plugin_safe.rs","&& !app.crash_later","""&& !app.crash_later
        && app.win.settings.get().is_some_and(|s| s.section == Some(crate::settings::Section::Plugins))""")
edit("app/view.rs","crate::plugin_safe::view(self.crash_later,", "crate::plugin_safe::view(!crate::plugin_safe::asking(self),")
edit("tests/plugins_safe.rs",'    open_plugins(&mut app);\n    assert!(shows(&app, TITLE), "asked, in a dialog");','''    assert!(!crate::plugin_safe::asking(&app));
    assert!(!present(&app, TITLE));
    assert!(app.client.state().plugin_crash.is_some());
    open_plugins(&mut app);
    assert!(shows(&app, TITLE), "asked, in a dialog");''')
edit("layout.rs","pub struct Prefs {","""pub struct Prefs {
    pub keep_live_preview: bool,
    pub direct_voice_switch: bool,""")
edit(core/"application.rs","pub struct Application {","pub struct Application {\n    pub direct_voice_switch: bool,")
edit("app/mod.rs","layout.remember(&mut client.app);","""layout.remember(&mut client.app);
        client.app.direct_voice_switch = layout.prefs.direct_voice_switch;""")
edit(core/"application/calls.rs","self.state.switch_voice = Some(id);","""self.state.switch_voice = Some(id);
                if self.direct_voice_switch && self.state.pending_camera.is_none()
                    && self.state.pending_watch.is_none() {
                    return self.confirm_voice_switch();
                }""")
stage="call/stage/mod.rs"
edit(stage,"!(app.shell.focused || window)", "!(app.shell.focused || window || app.layout.prefs.keep_live_preview)")
edit(stage,"let watching: Vec<&str> = voice","""if app.layout.prefs.keep_live_preview && voice.sharing.is_some()
        && !popped(app).contains(&Focus::OwnScreen) {
        return Pip::Shared;
    }
    let watching: Vec<&str> = voice""")
for f in [stage,"call/corner.rs"]:
    edit(f,"live && !app.shell.focused {","live && !app.shell.focused && !app.layout.prefs.keep_live_preview {")
edit("call/corner.rs","share_status(voice).to_owned(),",'format!("{} · {} {} FPS", share_status(voice), tr("Target"), voice.quality.fps),')
pages="settings/pages/mod.rs"
edit(pages,"    EnhancedLivePreview(bool),","""    KeepLivePreview(bool),
    DirectVoiceSwitch(bool),
    QuickMode(u8),
    EnhancedLivePreview(bool),""")
edit(pages,"            Pref::EnhancedLivePreview(on) => {",'''            Pref::KeepLivePreview(on) => {
                prefs.keep_live_preview = on;
                cx.keep("keep_live_preview", on);
            }
            Pref::DirectVoiceSwitch(on) => {
                prefs.direct_voice_switch = on;
                cx.client.app.direct_voice_switch = on;
                cx.keep("direct_voice_switch", on);
            }
            Pref::QuickMode(mode) => {
                self.pref(Pref::KeepLivePreview(mode == 1), cx);
                self.pref(Pref::EnhancedLivePreview(mode == 1), cx);
                self.pref(Pref::CompactDisplay(mode == 2), cx);
            }
            Pref::EnhancedLivePreview(on) => {''')
cat="settings/catalog.rs"
edit(cat,"    LivePreview in Video:",'''    KeepLivePreview in Video: later("Keep preview live in background"),
        later("Prioritize your stream in the corner when leaving the call view."), "", "pip vista previa directo";
    DirectVoiceSwitch in Input: later("Switch calls without confirmation"),
        later("Joining another voice channel will disconnect the current call."), "", "voz cambio rapido canal";
    QuickMode in Video: later("Quick profiles"),
        later("Streaming keeps a detailed preview. Minimal uses compact chat. Call resets both."), "", "perfiles rapido minimal";
    LivePreview in Video:''')
edit(cat,"        Key::LivePreview =>",'''        Key::KeepLivePreview => back_off(prefs.keep_live_preview, Pref::KeepLivePreview),
        Key::DirectVoiceSwitch => back_off(prefs.direct_voice_switch, Pref::DirectVoiceSwitch),
        Key::LivePreview =>''')
v="settings/voice.rs"
edit(v,"        let unmute = self.cx.layout.unmute_on_join.unwrap_or(true);","""        card = card.push(self.flip(Key::DirectVoiceSwitch, self.cx.layout.prefs.direct_voice_switch, Pref::DirectVoiceSwitch));
        let unmute = self.cx.layout.unmute_on_join.unwrap_or(true);""")
edit(v,"        self.card(Card::Video)",'''        self.card(Card::Video)
            .push(self.row(Key::QuickMode).below(form::buttons([
                action(theme, tr("Call"), Kind::Plain, Some(pref_message(Pref::QuickMode(0)))).small().into(),
                action(theme, tr("Streaming"), Kind::Plain, Some(pref_message(Pref::QuickMode(1)))).small().into(),
                action(theme, tr("Minimal"), Kind::Plain, Some(pref_message(Pref::QuickMode(2)))).small().into(),
            ])).view(look))
            .push(self.flip(Key::KeepLivePreview, self.cx.layout.prefs.keep_live_preview, Pref::KeepLivePreview))''')
translations={
"Keep preview live in background":"Mantener la vista previa en segundo plano",
"Prioritize your stream in the corner when leaving the call view.":"Da prioridad a tu transmisión en la esquina al salir de la vista de llamada.",
"Switch calls without confirmation":"Cambiar de llamada sin confirmación",
"Joining another voice channel will disconnect the current call.":"Al entrar en otro canal de voz se desconectará la llamada actual.",
"Quick profiles":"Perfiles rápidos",
"Streaming keeps a detailed preview. Minimal uses compact chat. Call resets both.":"Directo mantiene la vista previa mejorada. Minimal compacta el chat. Llamada restablece ambos.",
"Target":"Objetivo","Call":"Llamada","Streaming":"Directo","Minimal":"Minimal"}
for code in ["es-ES","es-419"]:
    p=Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po"
    data=p.read_text()
    for en,es in translations.items():
        key='msgid '+json.dumps(en)
        if key not in data:
            data+='\n'+key+'\nmsgstr '+json.dumps(es,ensure_ascii=False)+'\n'
    p.write_text(data)

# One list for initial selection, live changes and the Discord command validator.
edit(core/"voice.rs","pub const FRAME_RATES: [u32; 4] = [5, 15, 30, 60];",
     "pub const FRAME_RATES: [u32; 5] = [5, 15, 30, 60, 120];")
assert "pub const MOST_FPS: u32 = 120;" in (core/"stream_worker.rs").read_text()

# Reuse the native stream tile with its viewer controls for every remote share.
grid="call/stage/layout.rs"
def span(file,start,end,value=""):
    data=(ui/file).read_text()
    i=data.index(start)
    edit(file,data[i:data.index(end,i)],value)
span(grid,"    /// Those whose streams","    pub fn streams","    /// Each remote stream has a tile independent of its camera.\n")
edit(grid,"person.streaming && person.video.is_some() && !person.local","person.streaming && !person.local")
span(grid,"    /// Whether someone's stream shows","    fn index")
edit(grid,"!self.hide_non_video || self.stream_in_tile(person)","!self.hide_non_video")
span(grid,"            Slot::Person(person) => {\n                let person = &self.participants[person];\n                if self.stream_in_tile","        }\n    }\n\n    /// The tiles the stage",'''            Slot::Person(person) => Focus::Person(self.participants[person].id.clone()),
''')
span(grid,"            (Slot::Person(person), Focus::Stream(id))","            _ => false,")
span(grid,"                } else if self.stream_in_tile(person)","                } else {")
span(stage,"/// How wide the Watch stream pill","/// The controls' row")
span(stage,"            // Someone who shares without a camera","            let filmed = camera_shown")
span(stage,"            } else if let Some(watching) = watching {","            } else {\n                // Their picture")
span(stage,"            if streams_here && !watched {","            let mut marks")
edit(stage,"            let marks_count = marks.len();\n","")
edit(stage,"person.streaming && (person.local || person.video.is_none())","person.streaming && person.local")
edit(stage,"            let full_stream = full && streams_here;\n","")
edit(stage,".ring(ring.filter(|_| !full_stream))",".ring(ring)")
edit(stage,"ring.filter(|_| full_stream),","None,")
span(stage,"            if streams_here && !watched && size.height","            tile\n        }\n    };")
for old,new in [
("a_stream_takes_its_own_tile_only_beside_a_camera","remote_streams_take_their_own_tiles_with_or_without_cameras"),
("stage.streams().collect::<Vec<_>>(), [2]","stage.streams().collect::<Vec<_>>(), [1, 2]"),
("                Slot::Stream(2),","                Slot::Stream(1),\n                Slot::Stream(2),"),
('Focus::Stream("bo".into())), Some(1)','Focus::Stream("bo".into())), Some(2)'),
('Some(3),\n            "in her tile"','Some(1),\n            "in the stream tile"'),
('Focus::Person("cy".into())), Some(5)','Focus::Person("cy".into())), Some(6)'),
("for slot in 0..6 {","for slot in 0..7 {"),("stage.focus_at(6), None","stage.focus_at(7), None"),
("[Slot::OwnScreen, Slot::Person(1), Slot::Person(3)]","[Slot::OwnScreen, Slot::Stream(1), Slot::Person(3)]"),
("stage.pip_slot(Pip::Watched(1)), Some(1)","stage.pip_slot(Pip::Watched(1)), Some(0)"),
("[Slot::Person(0), Slot::Person(1), Slot::Person(2)]","[Slot::Stream(1), Slot::Person(0), Slot::Person(1), Slot::Person(2)]"),
("for slot in 0..3 {","for slot in 0..4 {"),
("Ana's stream shows in her tile; popped out, her tile shows her.","Popping out Ana's stream leaves her avatar in place."),
('stage.tile_of(Slot::Person(1)), Focus::Stream','stage.tile_of(Slot::Stream(1)), Focus::Stream')]:
    edit(grid,old,new)

# Use the same live server snapshot, hierarchy and backend command as the member menu.
members=core/"application/members.rs"
edit(members,"    pub fn role_choices(&self, place:",'''    pub fn profile_role_choices(&self, user: &str) -> Vec<RoleChoice> {
        #[cfg(feature = "discord")]
        if self.state.discord_online && self.state.server_settings.is_none()
            && let Some(place) = self.member_place(user)
            && self.may_in_server(place, Permission::ManageRoles)
            && let Some((server, _, _)) = self.discord_place(place)
        {
            // Avoid treating an unknown membership as an empty list of roles.
            let known = self.discord.as_ref()
                .and_then(|d| d.names.read().shared_roles(&server.id, user)).is_some();
            if known || self.state.members.iter().flatten()
                .flat_map(|group| group.iter()).any(|member| member.id == user) {
                return self.role_choices(place, user);
            }
        }
        let _ = user;
        Vec::new()
    }

    pub fn role_choices(&self, place:''')
pm="profile/mod.rs"
edit(pm,"pub enum Event {",'''pub enum Event {
    RolePicker(String),
    SetServerRole { place: String, user: String, role: String, add: bool },''')
edit(pm,"pub struct Profiles {","pub struct Profiles {\n    role_picker: Option<String>,")
edit(pm,"self.card = Some(Card { user, at });","self.role_picker = None;\n        self.card = Some(Card { user, at });")
edit(pm,"            Event::Befriend(user) =>",'''            Event::RolePicker(user) => {
                self.role_picker = (self.role_picker.as_ref() != Some(&user)).then_some(user);
            }
            Event::SetServerRole { place, user, role, add } => {
                if cx.state().selected.as_ref() == Some(&place)
                    && cx.state().profile.as_ref().is_some_and(|p| p.profile.id == user)
                    && cx.client.app.profile_role_choices(&user).iter()
                        .any(|c| c.role.id == role && c.grantable && c.held != add) {
                    self.role_picker = None;
                    cx.dispatch(Action::ChangeMember {
                        place, user, change: yapfast_core::chat::MemberChange::Role { role, add },
                    });
                }
            }
            Event::Befriend(user) =>''')
body="profile/body.rs"
edit(body,"    if !profile.roles.is_empty() {",'''    let roles = if matches!(mode, Mode::Card | Mode::Side) && !look.view.loading && !look.view.kept {
        ctx.app.profile_role_choices(&profile.id)
    } else { Vec::new() };
    if !profile.roles.is_empty() || roles.iter().any(|r| r.grantable || r.held) {''')
edit(body,"role_chips(ctx, shown, &inks),","role_chips(ctx, shown, &inks, roles),")
edit(body,"fn role_chips<'a>(ctx: crate::ctx::Ctx<'a>, shown: &'a Shown, inks: &Inks)", """fn role_chips<'a>(ctx: crate::ctx::Ctx<'a>, shown: &'a Shown, inks: &Inks,
    roles: Vec<yapfast_core::application::RoleChoice>)""")
edit(body,"    for role in &profile.roles {",'''    let set_role = |role: &str, add| Message::Profile(Event::SetServerRole {
        place: ctx.state.selected.clone().unwrap_or_default(),
        user: profile.id.clone(), role: role.to_owned(), add,
    });
    let current: Vec<chat::ProfileRole> = if roles.is_empty() {
        profile.roles.clone()
    } else {
        roles.iter().filter(|c| c.held).map(|c| chat::ProfileRole {
            id: c.role.id.clone(), name: c.role.name.clone(), color: c.role.color,
        }).collect()
    };
    for role in &current {''')
edit(body,"text(role.name.as_str()).size(12).font(SEMIBOLD).color(ink)","text(role.name.clone()).size(12).font(SEMIBOLD).color(ink)")
# Keep the role name inert. Only the small trailing cross removes a role.
edit(body,"        let dot = role.color.map_or(faint, hex);",'''        let dot = role.color.map_or(faint, hex);
        let remove = roles.iter().any(|c| c.role.id == role.id && c.grantable)
            .then(|| button(text("×").size(14).color(faded(ink, 0.8)))
                .padding([1, 4])
                .style(move |_, status| button::Style {
                    background: matches!(status, button::Status::Hovered | button::Status::Pressed)
                        .then(|| faded(ink, 0.16).into()),
                    ..Default::default()
                })
                .on_press(set_role(&role.id, false)));''')
edit(body,"text(role.name.clone()).size(12).font(SEMIBOLD).color(ink)\n            ]",
          "text(role.name.clone()).size(12).font(SEMIBOLD).color(ink)\n            ]\n            .extend(remove.into_iter().map(Element::from))")
edit(body,"            border: crate::style::edge(faded(ink, 0.2), chip_radius),",'''            background: Some(faded(ink, 0.055).into()),
            border: crate::style::edge(faded(ink, 0.09), chip_radius),''')
edit(body,"        chips = chips.push(chip);",'''        chips = chips.push(chip);
    }
    if roles.iter().any(|c| c.grantable && !c.held) {
        let open = ctx.profiles.role_picker.as_ref() == Some(&profile.id);
        let quiet = move |_: &iced::Theme, status: button::Status| button::Style {
            background: Some(faded(ink, if matches!(status, button::Status::Hovered | button::Status::Pressed) {
                0.16
            } else { 0.055 }).into()),
            border: crate::style::edge(faded(ink, 0.09), chip_radius),
            ..Default::default()
        };
        chips = chips.push(button(text(if open { "×" } else { "+" }).size(15).color(ink))
            .padding([2, 8]).height(24).style(quiet)
            .on_press(Message::Profile(Event::RolePicker(profile.id.clone()))));
        if open {
            for c in roles.iter().filter(|c| c.grantable && !c.held) {
                chips = chips.push(button(text(format!("+ {}", c.role.name)).size(12).color(ink))
                    .padding([3, 6]).style(quiet).on_press(set_role(&c.role.id, true)));
            }
        }''')

# Resolve permissions and role IDs against the clicked voice room, even while
# reading a different text channel. sub_act already dispatches to menu.voice.
edit(members,"                self.voice_moderation(room, user, me, &mut choices);",'''                if self.state.discord_online && self.may_in_server(room, Permission::ManageRoles)
                    && self.role_choices(room, user).iter().any(|c| c.grantable) {
                    choices.push(MenuChoice::Roles);
                }
                self.voice_moderation(room, user, me, &mut choices);''')
edit("call/popups/person.rs","if choice == C::MoveTo {","if matches!(choice, C::MoveTo | C::Roles) {")
edit("person_menu.rs","MenuChoice::Roles => match (state.selected.as_deref(), user) {",
     "MenuChoice::Roles => match (voice.map(|(room, _)| room).or(state.selected.as_deref()), user) {")

# Count the RTP end marker once per outgoing frame after successful UDP send.
# The separate retransmission path does not increment this counter.
transport=Path("crates/yapfast-discord/src/stream_connection.rs")
edit(transport,"    video_packets: AtomicU64,","    video_frames: AtomicU64,\n    video_packets: AtomicU64,")
edit(transport,"            video_packets: AtomicU64::new(0),","            video_frames: AtomicU64::new(0),\n            video_packets: AtomicU64::new(0),")
edit(transport,"pub struct SentSoFar {","pub struct SentSoFar {\n    pub video_frames: u64,")
edit(transport,"            video_packets: load(&self.shared.video_packets),","            video_frames: load(&self.shared.video_frames),\n            video_packets: load(&self.shared.video_packets),")
edit(transport,"shared.video_packets.fetch_add(1, Ordering::Relaxed);",'''shared.video_packets.fetch_add(1, Ordering::Relaxed);
                                if packet.get(1).is_some_and(|byte| *byte & 0x80 != 0) {
                                    shared.video_frames.fetch_add(1, Ordering::Relaxed);
                                }''')
worker=core/"stream_worker.rs"
edit(worker,"    measured: (Instant, u64),","    measured: (Instant, u64, u64),")
edit(worker,"measured: (Instant::now(), 0),","measured: (Instant::now(), 0, 0),")
edit(worker,"let (since, before) = self.measured;","let (since, before, previous_frames) = self.measured;")
edit(worker,"self.measured = (Instant::now(), sent.video_bytes);",'''let frames = sent.video_frames.saturating_sub(previous_frames);
        let fps = ((frames * 1000 + milliseconds / 2) / milliseconds) as u32;
        self.measured = (Instant::now(), sent.video_bytes, sent.video_frames);''')
edit(worker,"    fn sending(\n        &mut self,\n        fps: u32,","    fn sending(\n        &mut self,")
edit(worker,"video.sending(self.fps, self.captured)","video.sending(self.captured)")
edit(stage,"/// One tile on the stage.",'''/// Encoder output and measured outgoing frames, refreshed by the stream worker.
pub(super) fn outgoing_badge(app: &App) -> Option<Element<'static, Message>> {
    let voice = &app.client.state().voice;
    if voice.sharing.as_ref()?.phase != SharePhase::Live { return None; }
    let stats = voice.link.as_ref()?.read().stream?;
    if stats.width == 0 || stats.height == 0 { return None; }
    let label = format!("{}×{}  ·  {} FPS", stats.width, stats.height, stats.fps);
    Some(container(text(label).size(12).font(crate::fonts::SEMIBOLD).color(Color::WHITE))
        .padding([0, 9]).height(26).align_y(Alignment::Center)
        .style(|_| rounded(GLASS, 13)).into())
}

/// One tile on the stage.''')
for f,condition,prefix in [(stage,"matches!(slot, Slot::OwnScreen)",""),("call/popout.rs","matches!(&popout.tile, Focus::OwnScreen)","stage::")]:
    edit(f,"    if let Some(viewers) = viewers {\n        tile = tile.top_right(viewers);",f'''    if {condition} && size.width >= 280.0
        && let Some(badge) = {prefix}outgoing_badge(app) {{
        tile = tile.top_right(badge);
    }}
    if let Some(viewers) = viewers {{
        tile = tile.top_right(viewers);''')
edit("call/corner.rs","    if let Some(viewers) = viewers {",'''    let viewers = if pip == Pip::Shared && size.width >= 310.0
        && let Some(badge) = crate::call::stage::outgoing_badge(app) {
        Some(row![badge].extend(viewers).spacing(5).align_y(Alignment::Center).into())
    } else { viewers };
    if let Some(viewers) = viewers {''')

# All focused tiles use the same direct grid action as the stage background.
edit(stage, """        on_press = Message::Nothing;
        tile = tile.on_double(Message::Call(Event::Full(!full)));""", """        if full || app.call.stream_zoom.zoomed() {
            on_press = Message::Nothing;
            tile = tile.on_double(Message::Call(Event::Full(!full)));
        } else {
            on_press = Message::Call(Event::Focus(None));
        }""")

# An interactive card beside the voice row. No preview fetch or implicit join.
pop=Path("crates/yapfast-iced-kit/src/popover.rs")
edit(pop,"pub enum Side {","pub enum Side {\n    Beside,")
edit(pop,"            Side::Above => above", "            Side::Beside => false,\n            Side::Above => above")
edit(pop,"let room = if over { above } else { below }.max(0.0);",'''let room = if self.side == Side::Beside { bounds.height - 2.0 * MARGIN }
            else if over { above } else { below }.max(0.0);''')
edit(pop,"        let x = if self.centred {",'''        if self.side == Side::Beside {
            let x = (base.x + base.width + self.gap).min(bounds.width - MARGIN - size.width).max(MARGIN);
            let y = (base.y - 6.0).min(bounds.height - MARGIN - size.height).max(MARGIN);
            return node.move_to(Point::new(x, y));
        }
        let x = if self.centred {''')
edit(pop,"fn bridge(base: Rectangle, popup: Rectangle) -> Rectangle {",'''fn bridge(base: Rectangle, popup: Rectangle) -> Rectangle {
    if popup.x >= base.x + base.width && popup.y < base.y + base.height && popup.y + popup.height > base.y {
        return Rectangle { x: base.x + base.width, y: base.y,
            width: popup.x - base.x - base.width, height: base.height };
    }''')
side="sidebar/voice.rs"
edit(side,"            None => listed,",'''            Some(other) => Self { streaming: listed.streaming || other.streaming, ..listed },
            None => listed,''')
edit(side,"        let area = mouse_area(","""        let offer = marks.streaming && !marks.elsewhere && !live.is_some_and(|p| p.local)
            && self.cx.state.discord_user.as_ref() != Some(&person.id)
            && self.cx.menu.is_none();
        let card = if offer && pointed {
            let key = crate::call::stage::stream_key(&person.id);
            let picture: Element<'a, Message> = if self.cx.state.voice.watching.iter().any(|w| w.user == person.id)
                && self.cx.video.has(&key) {
                crate::video::Video::new(self.cx.video, key, Color::BLACK).into()
            } else {
                self.cx.avatar(person.avatar.as_deref(), &person.name, 58.0, 29.0, 1.0).into()
            };
            let name = self.cx.cover(crate::privacy::Detail::DisplayNames,
                elide(person.name.as_str()).size(14.0).font(BOLD).color(theme.text));
            let header = row![container(name).width(Length::Fill),
                controls::live_pill_in(theme, false, None)].spacing(8).align_y(Alignment::Center);
            let watch = iced::widget::button(
                container(text(tr("Watch stream")).size(14).font(BOLD).color(Color::WHITE))
                    .center_x(Length::Fill))
                .width(Length::Fill).padding(8)
                .style(controls::lit_style(Some(Color::from_rgb8(0, 128, 83)),
                    Color::from_rgb8(0, 106, 69), 7.0))
                .on_press(Message::Call(crate::call::Event::ShowPerson(room.to_owned(), person.id.clone())));
            let panel = theme.raised;
            let ground = theme.chat;
            let content = column![header, container(picture).center_x(Length::Fill)
                .center_y(130).style(move |_| rounded(ground, 7)), watch].spacing(9);
            Some(container(content).padding(12).width(280)
                .style(move |_| rounded(panel, 12)).into())
        } else { None };
        let area = mouse_area(""")
edit(side,"        .on_exit(Message::Side(Event::Point(id, false)));",'''        ;
        let leave = Message::Side(Event::Point(id, false));
        let area = if offer { area } else { area.on_exit(leave.clone()) };''')
edit(side,"        if let Some(tip) = plugged.tip.filter(|_| !marks.elsewhere) {",'''        let _ = &plugged.tip;
        if offer {
            return crate::popover::Popover::new(drags, card, crate::popover::Side::Beside)
                .width(crate::popover::Width::Own(280.0)).gap(6.0).on_leave(leave).into();
        }
        #[cfg(feature = "plugins")]
        if let Some(tip) = plugged.tip.filter(|_| !marks.elsewhere) {''')

# FiveM diagnostics only observe the normal, validated Discord IPC handshake.
rpc=Path("crates/yapfast-discord/src/rpc.rs")
edit(rpc.parent/"lib.rs","mod rpc;",'''mod rpc;
#[cfg(any(target_os = "linux", windows))]
pub use rpc::fivem_status;''')
edit(rpc,"pub(crate) fn start(",'''static CFX: std::sync::atomic::AtomicU8 = std::sync::atomic::AtomicU8::new(0);
const CFX_ID: &str = "1473308775258525930";
pub fn fivem_status() -> u8 { CFX.load(std::sync::atomic::Ordering::Relaxed) }
fn cfx_status(value: u8) { CFX.store(value, std::sync::atomic::Ordering::Relaxed); }

pub(crate) fn start(''')
edit(rpc,"    let (activity, receiver) = watch::channel(None);","    cfx_status(0);\n    let (activity, receiver) = watch::channel(None);")
edit(rpc,"                    serve(socket, api, snapshots, &activity).await;","                    cfx_status(1);\n                    serve(socket, api, snapshots, &activity).await;")
edit(rpc,"    let mut assets = None;\n    let mut images",'''    if client == CFX_ID && user["id"].as_str().is_some_and(|id| id != "0" && !id.is_empty()) {
        cfx_status(2);
    }
    let mut assets = None;
    let mut images''')
edit(rpc,'        if cmd != "SET_ACTIVITY" {','''        if client == CFX_ID && cmd == "AUTHORIZE" { cfx_status(3); }
        if cmd != "SET_ACTIVITY" {''')
edit("settings/pages/games.rs","        // The custom games, then",'''        #[cfg(windows)]
        let sharing = sharing.push(form::note(theme, tr(if !shown || !linked {
            "FiveM · Link Discord and enable game sharing to allow local detection."
        } else {
            match yapfast_core::yapfast_discord::fivem_status() {
                1 => "FiveM · Start FiveM after FastCord. Waiting for a local connection.",
                2 => "FiveM · Discord ID sent. Server acceptance is not confirmed.",
                3 => "FiveM · Authorization requested. Use the official Discord app to authorize FiveM.",
                _ => "FiveM · Local Discord connection unavailable.",
            }
        })));
        // The custom games, then''')
edit(cat,'"rich presence status playing";','"rich presence status playing fivem cfx";')
for code in ["es-ES","es-419"]:
    p=Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po"
    with p.open("a") as out:
        for en,es in {
            "Link Discord and enable game sharing to allow local detection.":"Vincula Discord y activa la actividad de juego para permitir la detección local.",
            "Start FiveM after FastCord. Waiting for a local connection.":"Esperando conexión local. Abre FiveM después de FastCord.",
            "Discord ID sent. Server acceptance is not confirmed.":"ID de Discord enviada. El servidor aún debe validarla.",
            "Authorization requested. Use the official Discord app to authorize FiveM.":"Se requiere autorización. Autoriza FiveM desde Discord oficial.",
            "Local Discord connection unavailable.":"Conexión local de Discord no disponible.",
        }.items():
            out.write(f'\nmsgid "FiveM · {en}"\nmsgstr "FiveM · {es}"\n')

# Allow the explicit 1440p preset to upscale a desktop or window. Leave Source,
# smaller presets, thumbnails, and the camera pipeline at their native limits.
share="call/popups/share.rs"
edit(share,"let supported = resolution == Resolution::Source","let supported = matches!(resolution, Resolution::Source | Resolution::P1440)")
edit(share,"        resolution == Resolution::Source\n            || self","        matches!(resolution, Resolution::Source | Resolution::P1440)\n            || self")
edit(share,"        if resolution == Resolution::Source\n            && let Some((width, height))",'''        if resolution == Resolution::P1440 && self.dimensions().is_some_and(|(w,h)| w < 2560 && h < 1440) {
            return tr("1440p (upscaled)").into();
        }
        if resolution == Resolution::Source
            && let Some((width, height))''')
edit(share,"a_screen_disables_presets_above_its_height","a_screen_can_explicitly_request_upscaled_1440p")
edit(share,"assert!(!share.supports(Resolution::P1440));","assert!(share.supports(Resolution::P1440));")
edit(share,"assert_eq!(share.resolution(), Resolution::Source);","assert_eq!(share.resolution(), Resolution::P1440);")
edit(share,"effective_resolution: Resolution::Source,","effective_resolution: Resolution::P1440,")
edit(core/"discord_voice.rs","if resolution == crate::voice::Resolution::Source","if matches!(resolution, crate::voice::Resolution::Source | crate::voice::Resolution::P1440)")
edit(worker,"pub const WATCH_WIDTH: u32 = 1920;","pub const WATCH_WIDTH: u32 = 2560;")
edit(worker,"pub const WATCH_HEIGHT: u32 = 1080;","pub const WATCH_HEIGHT: u32 = 1440;")
edit(worker,"fn i420(picture: &I420Buffer)",'''fn desktop_size(w: u32, h: u32, bounds: (u32,u32)) -> (u32,u32) {
    if bounds != (2560,1440) || w == 0 || h == 0 || w >= bounds.0 || h >= bounds.1 {
        return fit(w,h,bounds);
    }
    // Preserve aspect ratio and use even dimensions for I420 chroma.
    let even = |n: u32| (n & !1).max(2);
    if w * bounds.1 >= h * bounds.0 {
        (bounds.0, even(h * bounds.0 / w))
    } else {
        (even(w * bounds.1 / h), bounds.1)
    }
}

fn i420(picture: &I420Buffer)''')
edit(worker,"let size = fit(width, height, sink.bounds);","let size = desktop_size(width, height, sink.bounds);")
for code in ["es-ES","es-419"]:
    with (Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po").open("a") as out:
        out.write('\nmsgid "1440p (upscaled)"\nmsgstr "1440p (reescalado)"\n')

# Use the volume control's rail and thumb horizontally. While dragging, only
# repaint the local controls. Do not send a decoder seek for every mouse event.
player="playback.rs"
edit(player,"    pub clip_time: Option<u64>,","    pub clip_time: Option<u64>,\n    pub clip_drag: Option<f32>,")
edit(player,"    Seek(f32),","    Seek(f32),\n    ScrubTo(f32),\n    FinishScrub,")
edit(player,"            app.playback.clip_time = None;","            app.playback.clip_time = None;\n            app.playback.clip_drag = None;")
edit(player,"        Clip::Full(full) => {","        Clip::Full(full) => {\n            app.playback.clip_drag = None;")
edit("shell.rs","                self.focus_changed(focused);","                if !focused { self.playback.clip_drag = None; }\n                self.focus_changed(focused);")
edit(player,"        Clip::Seek(at) => {",'''        Clip::ScrubTo(at) => {
            if video.and_then(|v| v.duration_ms).is_some_and(|d| d > 0) {
                app.playback.clip_drag = Some(at.clamp(0.0, 1.0));
            }
            return Task::none();
        }
        Clip::FinishScrub => {
            let Some(at) = app.playback.clip_drag.take() else { return Task::none(); };
            return clip_event(app, Clip::Seek(at));
        }
        Clip::Seek(at) => {
            app.playback.clip_drag = None;''')
edit(player,"            app.client.dispatch(Action::Video(VideoCommand::Seek(at)));","            app.playback.clip_time = Some(at);\n            app.client.dispatch(Action::Video(VideoCommand::Seek(at)));")
edit(player,"(pointed || !video.playing || ctx.playback.clip_volume > 0)","(pointed || !video.playing || ctx.playback.clip_volume > 0 || ctx.playback.clip_drag.is_some())")
edit(player,"    let at = match video.duration_ms {\n        Some(duration) if video.ended",'''    let at = match video.duration_ms {
        Some(duration) if ctx.playback.clip_drag.is_some() =>
            (f64::from(ctx.playback.clip_drag.unwrap_or_default()) * duration as f64) as u64,
        Some(duration) if video.ended''')
edit(player,"    let time = video_time(at, video.duration_ms);",'''    let progress = ctx.playback.clip_drag.unwrap_or(progress);
    let time = video_time(at, video.duration_ms);
    let digits = video.duration_ms.map_or(time.len(), |d| video_time(d, Some(d)).len());
    let time_width = digits as f32 * 7.0;''')
edit(player," + time.len() as f32 * 7.0 + 6.0;"," + time_width + 6.0;")
edit(player,"bar = bar.push(text(time).size(12).color(Color::WHITE));","bar = bar.push(text(time).size(12).width(time_width).color(Color::WHITE));")
src=(ui/player).read_text()
a=src.index(".style(|_, _| iced::widget::slider::Style {",src.index("fn volume_slider"))
style=src[a:src.index(";\n    let boxed",a)]
span(player,"    bar = bar.push(Scrub::new(track(progress)", "    if show_mute {",'''    if video.duration_ms.is_some_and(|d| d > 0) {
        let seek = iced::widget::slider(0.0_f32..=1.0, progress, |at| Message::Clip(Clip::ScrubTo(at)))
            .step(0.00001)
            .on_release(Message::Clip(Clip::FinishScrub))
            .width(Length::Fill)
            .height(CLIP_BAR)
            '''+style+''';
        bar = bar.push(seek);
    } else {
        bar = bar.push(track(progress));
    }
''')

# Windows loopback excludes the entire process tree. Add only the two
# local media outputs, never the main speaker mix or a watched stream.
edit(core/"lib.rs","pub mod stream_audio;",'''pub mod stream_audio;
#[cfg(all(windows, feature = "discord"))]
mod fastcord_media;''')
edit(worker,"        let mut child = command\n            .spawn()",'''        #[cfg(windows)]
        if matches!(job, Job::Play { .. } | Job::Share { .. })
            && std::env::var_os("YAPFAST_STREAM_WORKER").is_none() {
            crate::fastcord_media::configure(&mut command, matches!(job, Job::Share { .. }));
        }
        let mut child = command
            .spawn()''')
edit(core/"voice_message.rs","        Output::write(self, samples)\n",'''        Output::write(self, samples)?;
        #[cfg(windows)]
        crate::fastcord_media::send(true, samples.iter().copied());
        Ok(())
''')
edit(core/"video_player.rs",'''                "stopped playing the video's sound"
            );
            return;
        }''','''                "stopped playing the video's sound"
            );
            return;
        }
        #[cfg(windows)]
        crate::fastcord_media::send(false, chunk.iter().map(|x| (x * 32767.0) as i16));''')
edit(core/"stream_audio.rs","        let capture = listen(inputs.clone(), stop.clone(), audio)?;",'''        #[cfg(windows)]
        let media = matches!(&audio, crate::voice::StreamAudio::All);
        let capture = listen(inputs.clone(), stop.clone(), audio)?;''')
edit(core/"stream_audio.rs","        let mixer = std::thread::Builder::new()",'''        #[cfg(windows)]
        if media {
            for voice in [false, true] {
                let queue = inputs.clone();
                if let Some(thread) = crate::fastcord_media::receive(voice, stopping.clone(), move |pcm| {
                    queue.lock().unwrap_or_else(|e| e.into_inner())
                        .entry(u32::MAX - voice as u32).or_default()
                        .push(pcm.chunks_exact(2).map(|p| i16::from_le_bytes([p[0],p[1]]) as f32 / 32768.0));
                }) {
                    capture.threads.push(thread);
                }
            }
        }
        let mixer = std::thread::Builder::new()''')
(core/"fastcord_media.rs").write_text(r'''
use std::{process::Command,sync::{Arc,OnceLock,atomic::{AtomicBool,Ordering}},thread,time::Duration};
use tokio::{io::{AsyncReadExt,AsyncWriteExt},net::windows::named_pipe::{ClientOptions,ServerOptions},time::{sleep,timeout}};
const VAR: [&str;2] = ["FASTCORD_PLAYER_BUS","FASTCORD_NOTE_BUS"];
fn keys() -> &'static [String;2] {
    static KEYS: OnceLock<[String;2]> = OnceLock::new();
    KEYS.get_or_init(|| std::array::from_fn(|_| format!("{:032x}{:032x}{:032x}",
        rand::random::<u128>(),rand::random::<u128>(),rand::random::<u128>())))
}
pub fn configure(cmd:&mut Command, share:bool) {
    cmd.env(VAR[0], &keys()[0]);
    if share { cmd.env(VAR[1], &keys()[1]); }
}
fn inherited(voice:bool)->Option<String>{
    std::env::var(VAR[voice as usize]).ok().filter(|s|s.len()==96 && s.bytes().all(|b|b.is_ascii_hexdigit()))
}
fn path(key:&str)->String { format!(r"\\.\pipe\fastcord-media-{}", &key[..32]) }
const LIMIT:Duration=Duration::from_millis(150);
type Tx=std::sync::mpsc::SyncSender<Vec<u8>>;
// Never block the audio device on IPC. Each player runs in its own process.
pub fn send(voice:bool, samples:impl Iterator<Item=i16>) {
    static TX: [OnceLock<Option<Tx>>;2] = [OnceLock::new(),OnceLock::new()];
    let tx=TX[voice as usize].get_or_init(||{
        let key=if voice {keys()[1].clone()} else {inherited(false)?};
        let (tx,rx)=std::sync::mpsc::sync_channel::<Vec<u8>>(4);
        thread::Builder::new().name("media-output".into()).spawn(move||{
            let Ok(rt)=tokio::runtime::Builder::new_current_thread().enable_all().build() else{return};
            let mut active=None;
            while let Ok(block)=rx.recv() {
                let result=rt.block_on(timeout_write(&key,&mut active,&block));
                if !result {
                    active=None;
                    thread::sleep(Duration::from_millis(30));
                    while rx.try_recv().is_ok() {}
                }
            }
        }).ok()?;
        Some(tx)
    });
    if let Some(tx)=tx { let _=tx.try_send(samples.flat_map(i16::to_le_bytes).collect()); }
}
async fn timeout_write(key:&str,active:&mut Option<tokio::net::windows::named_pipe::NamedPipeClient>,block:&[u8])->bool {
    matches!(timeout(LIMIT, async {
        if active.is_none(){
            let mut pipe=ClientOptions::new().open(path(key))?;
            pipe.write_all(&key.as_bytes()[32..64]).await?;
            let mut proof=[0;32];
            pipe.read_exact(&mut proof).await?;
            if proof[..]!=key.as_bytes()[64..] {return Ok::<bool,std::io::Error>(false)}
            *active=Some(pipe);
        }
        if let Some(pipe)=active {pipe.write_all(block).await?;}
        Ok(true)
    }).await,Ok(Ok(true)))
}
pub fn receive(voice:bool,stop:Arc<AtomicBool>,mut feed:impl FnMut(&[u8])+Send+'static)->Option<thread::JoinHandle<()>>{
    let key=inherited(voice)?;
    thread::Builder::new().name("media-mix".into()).spawn(move||{
        let Ok(rt)=tokio::runtime::Builder::new_current_thread().enable_all().build() else{return};
        rt.block_on(async {
            tokio::select!{
                _=async {while !stop.load(Ordering::Relaxed){sleep(Duration::from_millis(25)).await;}}=>{},
                _=async {
                    loop {
                        let Ok(mut pipe)=ServerOptions::new().first_pipe_instance(true).reject_remote_clients(true).create(path(&key)) else {
                            sleep(Duration::from_millis(100)).await;
                            continue
                        };
                        if pipe.connect().await.is_err(){continue}
                        let mut proof=[0;32];
                        if !matches!(timeout(LIMIT,pipe.read_exact(&mut proof)).await,Ok(Ok(_))) ||
                            proof[..]!=key.as_bytes()[32..64] {continue}
                        if !matches!(timeout(LIMIT,pipe.write_all(&key.as_bytes()[64..])).await,Ok(Ok(_))) {continue}
                        let mut bytes=[0u8;8192];
                        let mut tail=0;
                        while let Ok(n)=pipe.read(&mut bytes[tail..]).await {
                            if n==0 {break}
                            let end=tail+n;
                            let aligned=end/4*4;
                            feed(&bytes[..aligned]);
                            bytes.copy_within(aligned..end,0);
                            tail=end-aligned;
                        }
                    }
                }=>{}
            }
        });
    }).ok()
}
''')
p=ui/"call/popups/share.rs"
s=next(line for line in p.read_text().splitlines() if "Excludes " in line and "own audio" in line)
edit(p,s,'''                    (*audio == StreamAudio::All).then_some(if cfg!(windows) {
                        tr("Includes FastCord media, excludes this call").into()
                    } else { "Excludes FastCord's own audio".into() });''')
for code in ["es-ES","es-419"]:
    with (Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po").open("a") as out:
        out.write('\nmsgid "Includes FastCord media, excludes this call"\nmsgstr "Incluye vídeos y audios de FastCord, excepto la llamada"\n')

# Carry the decoder measurement with its own frame source, including secondary streams.
frames=core/"frames.rs"
edit(frames,"pub struct Frames {","""pub struct Frames {
    received: Mutex<Option<(Instant,u32,u32,u32)>>,""")
edit(frames,"            front: Mutex::new(2),","            received: Mutex::new(None),\n            front: Mutex::new(2),")
edit(frames,"impl Frames {","""impl Frames {
    pub(crate) fn record_received(&self,w:u32,h:u32,fps:u32) {
        *self.received.lock().unwrap_or_else(|e|e.into_inner()) =
            (w>0 && h>0).then_some((Instant::now(),w,h,fps));
    }
    pub fn received_quality(&self)->Option<(u32,u32,u32)> {
        let (at,w,h,fps)=(*self.received.lock().unwrap_or_else(|e|e.into_inner()))?;
        (at.elapsed()<Duration::from_secs(3)).then_some((w,h,fps))
    }
""")
edit(core/"discord_voice.rs","WatchEvent::Report(Some(Report::Receiving(stats))) => {","""WatchEvent::Report(Some(Report::Receiving(stats))) => {
                            if let Some(frames) = watches[at].shown(state).and_then(|watching| watching.frames.as_ref()) {
                                frames.record_received(stats.width,stats.height,stats.fps);
                            }""")
edit(stage,'    let label = format!("{}×{}  ·  {} FPS", stats.width, stats.height, stats.fps);','''    quality_badge(stats.width,stats.height,stats.fps)
}

pub(super) fn incoming_badge(app:&App,user:&str)->Option<Element<'static, Message>> {
    let source=app.client.state().voice.watching.iter().find(|w| w.user==user && !w.opening)?;
    let (w,h,fps)=source.frames.as_ref()?.received_quality()?;
    quality_badge(w,h,fps)
}

fn quality_badge(w:u32,h:u32,fps:u32)->Option<Element<'static, Message>> {
    let label = format!("{w}×{h}  ·  {fps} FPS");''')
for f,expr in [(stage,'stop.as_deref().and_then(|id|incoming_badge(app,id))'),("call/popout.rs",'match &popout.tile { Focus::Stream(id)=>stage::incoming_badge(app,id), _=>None }')]:
    anchor="    if let Some(viewers) = viewers {\n        tile = tile.top_right(viewers);"
    edit(f,anchor,"    if size.width >= 280.0 {\n        let incoming = "+expr+";\n        if let Some(badge)=incoming { tile=tile.top_right(badge); }\n    }\n"+anchor)
edit("call/corner.rs","""    let viewers = if pip == Pip::Shared && size.width >= 310.0
        && let Some(badge) = crate::call::stage::outgoing_badge(app) {""","""    let quality_badge = match pip {
        Pip::Shared => crate::call::stage::outgoing_badge(app),
        Pip::Watched(i) => voice.participants.get(i).and_then(|p| crate::call::stage::incoming_badge(app,&p.id)),
        _ => None,
    };
    let viewers = if size.width >= 310.0 && let Some(badge) = quality_badge {""")

# Toggle the same persisted preference from either live menu.
edit("menus.rs","    StreamAudio,","    LivePreviewToggle,\n    StreamAudio,")
edit("menus.rs","        | MenuAct::StreamAudio","        | MenuAct::LivePreviewToggle\n        | MenuAct::StreamAudio")
edit("menus.rs","        MenuAct::StreamAudio =>",'''        MenuAct::LivePreviewToggle => {
            let on = ticked.unwrap_or(!app.layout.prefs.keep_live_preview);
            app.layout.prefs.keep_live_preview = on;
            crate::layout::store(app.client.root(), "keep_live_preview", on);
            crate::call::stage::place_videos(app);
            iced::Task::none()
        }
        MenuAct::StreamAudio =>''')
edit("call/popups/person.rs","    match target {\n        Some(Focus::OwnScreen) => {",'''    if matches!(target, Some(Focus::OwnScreen)) ||
        (local && voice.sharing.is_some() && voice.room.as_ref() == Some(&room)) {
        rows.push(MenuRow {
            check: Check::Box(app.layout.prefs.keep_live_preview),
            ..MenuRow::plain(MenuAct::LivePreviewToggle, tr("Background preview"))
        });
    }
    match target {
        Some(Focus::OwnScreen) => {''')
edit("call/popups/share.rs","            check: Check::Box(voice.stream_audio != StreamAudio::Off),",'''            check: Check::Box(app.layout.prefs.keep_live_preview),
            ..MenuRow::plain(MenuAct::LivePreviewToggle, tr("Background preview"))
        },
        MenuRow {
            check: Check::Box(voice.stream_audio != StreamAudio::Off),''')
for code in ["es-ES","es-419"]:
    with (Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po").open("a") as out:
        out.write('\nmsgid "Background preview"\nmsgstr "Vista en segundo plano"\n')

# Background preview belongs to the local share, including the sidebar and PiP.
edit(stage, "                .map(|person| person.id.clone());", """                .map(|person| person.id.clone())
                .or_else(|| app.client.state().discord_user.clone());""")
edit("call/corner.rs","    // Over its grip the pointer says",'''    let held: Element<'_, Message> = if pip == Pip::Shared
        && let Some(room) = voice.room.clone()
        && let Some(user) = voice.participants.iter().find(|p| p.local)
            .map(|p| p.id.clone()).or_else(|| app.client.state().discord_user.clone())
    {
        crate::widgets::RightPress::new(held, move |at| {
            Message::Call(Event::TileMenu(room.clone(), user.clone(), crate::call::Focus::OwnScreen, at))
        }).into()
    } else { held.into() };
    // Over its grip the pointer says''')

# Leave maximized mode before switching to the monitor's full bounds on Windows.
call_ui = "call/mod.rs"
edit(call_ui, "pub struct Call {", "pub struct Call {\n    restore_maximized: bool,")
edit(call_ui, "                window::set_mode(id, window::Mode::Fullscreen)", """                app.call.restore_maximized = cfg!(windows) && app.shell.maximized;
                let enter = window::set_mode(id, window::Mode::Fullscreen);
                if app.call.restore_maximized {
                    window::maximize(id, false).chain(enter)
                } else { enter }""")
edit(call_ui, "                window::set_mode(made, window::Mode::Windowed)", """                let leave = window::set_mode(made, window::Mode::Windowed);
                if std::mem::take(&mut app.call.restore_maximized) {
                    leave.chain(window::maximize(made, true))
                } else { leave }""")

# Only an explicit null channel for this account and session ends a connected call.
service = Path("crates/yapfast-discord/src/service.rs")
live_events = service.parent/"service/live.rs"
edit(service,"    /// This account is in \x60channel\x60, a voice channel of \x60guild\x60:", """    /// The gateway removed this session from voice.
    VoiceRemoved { guild: String, session: String },
    /// This account is in \x60channel\x60, a voice channel of \x60guild\x60:""")
edit(live_events, "                (_, Some(_)) if !here =>", """                (guild, None) if here && data.get("channel_id").is_some_and(Value::is_null)
                    && data["session_id"].as_str().is_some_and(|s| !s.is_empty()) => {
                    vec![Live::VoiceRemoved {
                        guild: guild.unwrap_or(PRIVATE).to_owned(),
                        session: data["session_id"].as_str().unwrap_or_default().to_owned(),
                    }]
                }
                (_, Some(_)) if !here =>""")
# Publish the final UI state before shutting down hardware, without
# clearing any worker-owned handles required by the cleanup code.
edit(core/"voice.rs","    fn disconnected(&mut self) {","    pub(crate) fn disconnected(&mut self) {")
voice_path = core/"discord_voice.rs"
edit(voice_path,"    let result = async {", """    let mut removed_by_server = false;
    let result = async {""")
edit(voice_path,"    state.phase = Phase::Leaving;\n    snapshots.send_replace(state.clone());", """    if !removed_by_server {
        state.phase = Phase::Leaving;
        snapshots.send_replace(state.clone());
    }""")
notify_removed = """removed_by_server = true;
                        let mut closed = state.clone();
                        closed.disconnected();
                        snapshots.send_replace(closed);
                        sending_sounds.clear();"""
edit(voice_path,'                    tracing::warn!(%reason, "Discord voice disconnected");',
     '                    '+notify_removed+'\n                    tracing::warn!(%reason, "Discord voice disconnected");')
edit(core/"discord_voice.rs","                    // Joined on another client, which takes the call over, as",'''                    Live::VoiceRemoved { guild: removed, session }
                        if removed == guild && session == server.session_id => {
                        '''+notify_removed+'''
                        break;
                    }
                    // Joined on another client, which takes the call over, as''')
edit(live_events, "    fn a_burst_of_reactions_adds_one_for_each_person() {",'''    fn only_explicit_local_voice_removal_ends_the_call() {
        let names = RwLock::default();
        let events = |data: Value| live_events("1", Some("ours"), &names, &Event::VoiceStateUpdate, &data, None);
        let mut data = json!({"user_id":"1","session_id":"ours","guild_id":"10","channel_id":null});
        assert!(matches!(events(data.clone()).as_slice(), [Live::VoiceRemoved { guild, session }] if guild=="10" && session=="ours"));
        data["channel_id"] = json!("11");
        assert!(matches!(events(data.clone()).as_slice(), [Live::VoiceChannel { .. }]));
        data.as_object_mut().unwrap().remove("channel_id");
        assert!(events(data.clone()).is_empty());
        data["channel_id"] = Value::Null;
        data["session_id"] = json!("other");
        assert!(events(data.clone()).is_empty());
        data["session_id"] = json!("ours");
        data["user_id"] = json!("2");
        assert!(events(data).is_empty());
    }

    #[test]
    fn a_burst_of_reactions_adds_one_for_each_person() {''')

# The Windows screen path used to draw a second cursor via WebRTC, even
# after games had hidden it. Let Windows supply it together with the pixels
# as it does for window capture. Never synthesize one on fallback backends.
desktop_cpp = Path("vendor/webrtc-sys/src/desktop_capturer.cpp")
edit(desktop_cpp, """#if defined(_WIN64)
  const bool compose_cursor =
      options.include_cursor && options.source_type == SourceType::Screen;""", """#if defined(_WIN64)
  // Windows Capture owns cursor visibility, including borderless games.
  const bool compose_cursor = false;""")
assert "set_prefer_cursor_embedded(options.include_cursor &&" in desktop_cpp.read_text()
assert "options.set_include_cursor(include_cursor);" in (core/"stream_worker.rs").read_text()

# Set the existing privacy preference before starting the capture worker.
share_ui = "call/popups/share.rs"
edit(share_ui, "    HighQuality,\n    Go,", "    HighQuality,\n    HideCursor,\n    Go,")
edit(share_ui, "        ShareEvent::HighQuality => {", """        ShareEvent::HideCursor => {
            if let Some(share) = &mut app.call.share && !share.switching {
                share.side = None;
                let hide = !app.layout.voice.hide_share_cursor;
                app.layout.voice.hide_share_cursor = hide;
                yapfast_core::stream_worker::set_hide_cursor(hide);
                crate::layout::store(app.client.root(), "hide_share_cursor", hide);
            }
        }
        ShareEvent::HighQuality => {""")
edit(share_ui, "            ROW_GAP + TOGGLE\n", "            ROW_GAP + TOGGLE + ROW_GAP + controls::ITEM\n")
edit(share_ui, "        let (hint, quality) = if ctx.layout.voice.gpu_encoding.unwrap_or(true) {", """        settings = settings.push(
            mouse_area(crate::call::popups::popup_row(
                ctx,
                tr("Hide cursor when sharing"),
                None,
                None,
                Check::Box(ctx.layout.voice.hide_share_cursor),
                Some(event(ShareEvent::HideCursor)),
            ))
            .on_enter(event(ShareEvent::Side(None))),
        );
        let (hint, quality) = if ctx.layout.voice.gpu_encoding.unwrap_or(true) {""")

# Independent event mutes survive changing sound sets, volume and files.
edit("layout.rs","    pub custom_sound_set: Option<bool>,", """    pub custom_sound_set: Option<bool>,
    pub(crate) muted_alerts: BTreeSet<SoundSlot>,""")
edit("layout.rs","        use yapfast_core::sounds::gain;", """        if self.muted_alerts.contains(&SoundSlot::of_sound(sound)) { return 0.0; }
        use yapfast_core::sounds::gain;""")
edit("layout.rs","        ring::set_custom(Tone::ALL.map(|tone| {", """        ring::set_custom(Tone::ALL.map(|tone| {
            if self.muted_alerts.contains(&custom_sounds::ring_slot(tone)) {
                return Some(std::sync::Arc::<[i16]>::from(vec![0_i16; 48000]));
            }""")
sounds_ui = "settings/pages/sounds.rs"
edit(sounds_ui,"    Enable(bool),","    ToggleAlert(SoundSlot),\n    Enable(bool),")
edit(sounds_ui,"            Event::Enable(on) => {", """            Event::ToggleAlert(slot) => {
                files.menu = None;
                files.ring_preview = None;
                let muted = &mut cx.layout.voice.muted_alerts;
                if !muted.remove(&slot) { muted.insert(slot); }
                cx.keep("muted_alerts", &cx.layout.voice.muted_alerts);
                if matches!(slot, SoundSlot::Ring | SoundSlot::Ringback) {
                    cx.layout.voice.apply_rings();
                }
            }
            Event::Enable(on) => {""")
edit(sounds_ui,"                            cx.layout.voice.custom_sounds.insert(slot, samples);", """                            if !cx.layout.voice.uses_custom_sounds() {
                                cx.layout.voice.custom_sounds = custom_sounds::load(cx.client.root());
                                cx.layout.voice.custom_sound_set = Some(true);
                                cx.keep("custom_sound_set", true);
                                cx.layout.voice.apply_rings();
                            }
                            cx.layout.voice.custom_sounds.insert(slot, samples);""")
edit(sounds_ui,"        if custom || voice.adjust_each_sound {","        {")
edit(sounds_ui,"            if custom {\n                for (slot, name)", "            {\n                for (slot, name)")
edit(sounds_ui,"                    text(name).size(15).color(theme.text).into()", "                    text(tr(name)).size(15).color(theme.text).into()")
edit(sounds_ui,"""        if !voice.uses_custom_sounds() {
            return form::beside(label, play);
        }""","""        let muted = voice.muted_alerts.contains(&slot);
        let toggle = action(look.theme,
            if muted { tr("Enable alert") } else { tr("Mute alert") },
            Kind::Plain, Some(message(Event::ToggleAlert(slot)))).small();""")
edit(sounds_ui,"        let actions = actions.push(source).push(play);","        let actions = actions.push(source).push(toggle).push(play);")
edit(sounds_ui,"        let row = if page_width < 370.0 {","        let row = if page_width < 620.0 || voice.adjust_each_sound {")
for code in ["es-ES","es-419"]:
    with (Path("assets/translations")/code/"LC_MESSAGES/yapfast-ui.po").open("a") as out:
        out.write('\nmsgid "Mute alert"\nmsgstr "Silenciar"\n\nmsgid "Enable alert"\nmsgstr "Activar"\n')
edit(sounds_ui,"slider(name, value, 100,", "slider(tr(name), value, 100,")

# Windows: capture clean pixels and use the OS visibility flag on each frame.
header = Path("vendor/webrtc-sys/include/livekit/desktop_capturer.h")
edit(header, "#include <memory>", "#include <memory>\n#include <vector>")
edit(header, "  bool select_source(uint64_t id) const { return capturer->SelectSource(id); }", """  bool select_source(uint64_t id) const {
    if (!capturer->SelectSource(id)) return false;
    selected_source = id;
    return true;
  }
  mutable uint64_t selected_source = 0;
  bool follow_pointer = false;
  bool capture_window = false;""")
edit(header,"  const uint8_t* data() const { return frame->data(); }", """  const uint8_t* data() const { return pixels.empty() ? frame->data() : pixels.data(); }
  void draw_visible_pointer(uint64_t selected, bool window);
  std::vector<uint8_t> pixels;""")
edit(desktop_cpp,"  // Windows Capture owns cursor visibility, including borderless games.", "  // Windows frames are requested without an embedded pointer.")
edit(desktop_cpp,"""  webrtc_options.set_prefer_cursor_embedded(options.include_cursor &&
                                            !compose_cursor);""","""#ifdef _WIN64
  webrtc_options.set_prefer_cursor_embedded(false);
#else
  webrtc_options.set_prefer_cursor_embedded(options.include_cursor &&
                                            !compose_cursor);
#endif""")
edit(desktop_cpp,"  return std::make_unique<DesktopCapturer>(std::move(capturer));","""  auto result = std::make_unique<DesktopCapturer>(std::move(capturer));
  result->follow_pointer = options.include_cursor;
  result->capture_window = options.source_type == SourceType::Window;
  return result;""")
edit(desktop_cpp,"""    (*callback)->on_capture_result(
        ret_result, std::make_unique<DesktopFrame>(std::move(frame)));""","""    auto output = std::make_unique<DesktopFrame>(std::move(frame));
#ifdef _WIN64
    if (follow_pointer && ret_result == CaptureResult::Success)
      output->draw_visible_pointer(selected_source, capture_window);
#endif
    (*callback)->on_capture_result(ret_result, std::move(output));""")
edit(desktop_cpp, "using SourceList =", """#ifdef _WIN64
#include <windows.h>
#include <cstring>
#endif
using SourceList =""")
edit(desktop_cpp, "void DesktopCapturer::start(", """#ifdef _WIN64
void DesktopFrame::draw_visible_pointer(uint64_t selected, bool window) {
  CURSORINFO cursor{};
  cursor.cbSize = sizeof(cursor);
  if (!frame || !GetCursorInfo(&cursor) || cursor.flags != CURSOR_SHOWING ||
      !cursor.hCursor || width() <= 0 || height() <= 0 || stride() <= 0 ||
      size_t(width()) * 4 > size_t(stride()) || !frame->data()) return;
  POINT origin{left() + GetSystemMetrics(SM_XVIRTUALSCREEN),
               top() + GetSystemMetrics(SM_YVIRTUALSCREEN)};
  if (window) {
    HWND hwnd = reinterpret_cast<HWND>(selected);
    RECT bounds{};
    if (!hwnd || !GetWindowRect(hwnd, &bounds)) return;
    origin = {bounds.left, bounds.top};
    RECT client{};
    if (GetClientRect(hwnd, &client) && client.right == width() &&
        client.bottom == height()) {
      origin = {0, 0};
      if (!ClientToScreen(hwnd, &origin)) return;
    }
  }
  const int px = cursor.ptScreenPos.x - origin.x;
  const int py = cursor.ptScreenPos.y - origin.y;
  if (px < 0 || py < 0 || px >= width() || py >= height()) return;
  ICONINFO icon{};
  if (!GetIconInfo(cursor.hCursor, &icon)) return;
  BITMAP shape{};
  const bool valid = GetObjectW(icon.hbmColor ? icon.hbmColor : icon.hbmMask,
                                sizeof(shape), &shape) != 0;
  if (icon.hbmMask) DeleteObject(icon.hbmMask);
  if (icon.hbmColor) DeleteObject(icon.hbmColor);
  const int w = shape.bmWidth, h = shape.bmHeight / (icon.hbmColor ? 1 : 2);
  if (!valid || w <= 0 || h <= 0 || w > 512 || h > 512 ||
      icon.xHotspot >= unsigned(w) || icon.yHotspot >= unsigned(h)) return;
  int x = px - int(icon.xHotspot), y = py - int(icon.yHotspot);
  int x0 = x < 0 ? 0 : x, y0 = y < 0 ? 0 : y;
  int x1 = x+w > width() ? width() : x+w;
  int y1 = y+h > height() ? height() : y+h;
  BITMAPINFO info{};
  info.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
  info.bmiHeader.biWidth = w;
  info.bmiHeader.biHeight = -h;
  info.bmiHeader.biPlanes = 1;
  info.bmiHeader.biBitCount = 32;
  HDC dc = CreateCompatibleDC(nullptr);
  if (!dc) return;
  void* bits = nullptr;
  HBITMAP image = CreateDIBSection(dc, &info, DIB_RGB_COLORS, &bits, nullptr, 0);
  HGDIOBJ old = image ? SelectObject(dc, image) : nullptr;
  if (old && bits) {
    auto tile = [&](int row) { return static_cast<uint8_t*>(bits) + ((row-y)*w+x0-x)*4; };
    auto offset = [&](int row) { return size_t(row)*stride()+size_t(x0)*4; };
    for (int row=y0; row<y1; ++row)
      std::memcpy(tile(row), frame->data()+offset(row), (x1-x0)*4);
    if (DrawIconEx(dc, 0, 0, cursor.hCursor, w, h, 0, nullptr, DI_NORMAL)) {
      GdiFlush();
      // Keep WebRTC's reusable frame pristine to avoid cursor trails.
      pixels.resize(size_t(stride()) * height());
      for (int row=0; row<height(); ++row)
        std::memcpy(pixels.data()+size_t(row)*stride(),
                    frame->data()+size_t(row)*stride(), size_t(width())*4);
      for (int row=y0; row<y1; ++row)
        std::memcpy(pixels.data()+offset(row), tile(row), (x1-x0)*4);
    }
    SelectObject(dc, old);
  }
  if (image) DeleteObject(image);
  DeleteDC(dc);
}
#endif

void DesktopCapturer::start(""")

# Voice snapshots can skip the disconnected phase on a fast channel switch.
# Give each actual join a unique identity and retain the final *self* audio
# controls before the worker resets them. Server mute and PTT aren't preferences.
edit(core/"voice.rs", "pub struct State {\n    pub phase: Phase,", """pub struct State {
    pub call_epoch: u64,
    pub last_call_audio: Option<(u64, bool, bool)>,
    pub phase: Phase,""")
edit(core/"voice.rs", "            phase: Phase::Disconnected,\n            room: None,", """            call_epoch: 0,
            last_call_audio: None,
            phase: Phase::Disconnected,
            room: None,""")
edit(core/"voice.rs", "    pub(crate) fn disconnected(&mut self) {\n        self.phase", """    pub(crate) fn remember_call_audio(&mut self) {
        if matches!(self.phase, Phase::Connected | Phase::Reconnecting) {
            self.last_call_audio = Some((
                self.call_epoch,
                !self.muted || (self.deafened && self.unmute_on_undeafen),
                self.deafened,
            ));
        }
    }

    pub(crate) fn disconnected(&mut self) {
        self.remember_call_audio();
        self.phase""")
edit(core/"voice.rs", "            Command::Join(id) => {\n                state.error", """            Command::Join(id) => {
                static NEXT_CALL: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(1);
                state.call_epoch = NEXT_CALL.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                state.error""")
edit(core/"discord_voice.rs", "    if !removed_by_server {\n        state.phase = Phase::Leaving;", """    state.remember_call_audio();
    if !removed_by_server {
        state.phase = Phase::Leaving;""")

# Keep the existing join preferences and explicit settings changes. A settled
# call's last self-mute/deafen becomes the next preference, unless the user
# edited those preferences during the call. Consume each completed call once.
edit(call_ui, "    pub ready: bool,", """    pub ready: bool,
    audio_memory: CallAudioMemory,""")
edit(call_ui, "/// After the core's state changed: a new stream starts large,", """#[derive(Default)]
struct CallAudioMemory {
    joined: Option<(u64, (bool, bool))>,
    saved: Option<u64>,
}

impl CallAudioMemory {
    fn sync(
        &mut self,
        ready: bool,
        was_ready: bool,
        epoch: u64,
        last: Option<(u64, bool, bool)>,
        prefs: (bool, bool),
    ) -> (Option<(bool, bool)>, bool) {
        let mut save = None;
        if let Some((ended, unmuted, deafened)) = last {
            if self.saved != Some(ended) {
                self.saved = Some(ended);
                if self.joined == Some((ended, prefs)) {
                    save = Some((unmuted, deafened));
                }
            }
        }
        let fresh = ready && (!was_ready || self.joined.map(|(id, _)| id) != Some(epoch));
        if fresh {
            self.joined = Some((epoch, save.unwrap_or(prefs)));
        }
        (save, fresh)
    }
}

#[test]
fn fastcord_mic_rejoin() {
    let mut memory = CallAudioMemory::default();
    let on = (true, false);
    let muted = (false, false);
    let deaf = (true, true);
    // Initial connection obeys preferences; ongoing snapshots do nothing.
    assert_eq!(memory.sync(true, false, 1, None, on), (None, true));
    assert_eq!(memory.sync(true, true, 1, None, on), (None, false));
    // A channel switch can skip every disconnected/joining snapshot.
    assert_eq!(memory.sync(true, true, 2, Some((1, true, false)), on), (Some(on), true));
    // User muted before leaving. Restore mute even though the next join starts muted.
    assert_eq!(memory.sync(false, true, 2, Some((2, false, false)), on), (Some(muted), false));
    assert_eq!(memory.sync(true, false, 3, Some((2, false, false)), muted), (None, true));
    // Preserve deafen with its underlying self-mute, and don't replay stale end state.
    assert_eq!(memory.sync(true, true, 4, Some((3, true, true)), muted), (Some(deaf), true));
    assert_eq!(memory.sync(true, true, 4, Some((3, true, true)), deaf), (None, false));
    // Explicit preference change wins over the previous call state.
    assert_eq!(memory.sync(false, true, 4, Some((4, true, true)), muted), (None, false));
    // Failed attempts don't replace the last successful call's preferences.
    assert_eq!(memory.sync(false, false, 5, Some((4, true, true)), muted), (None, false));
    assert_eq!(memory.sync(true, false, 6, Some((4, true, true)), muted), (None, true));
}

/// After the core's state changed: a new stream starts large,""")
edit(call_ui, """    if ready && !app.call.ready {
        let unmuted = app.layout.unmute_on_join.unwrap_or(true);""", """    let prefs = (app.layout.unmute_on_join.unwrap_or(true), app.layout.deafen_on_join);
    let (save, fresh) = app.call.audio_memory.sync(
        ready, app.call.ready, voice.call_epoch, voice.last_call_audio, prefs,
    );
    if let Some((unmuted, deafened)) = save {
        // Keep the existing controls and on-join preference in agreement.
        app.layout.unmute_on_join = Some(unmuted);
        app.layout.deafen_on_join = deafened;
        let root = app.client.root();
        crate::layout::store(root, "unmute_on_join", app.layout.unmute_on_join);
        crate::layout::store(root, "deafen_on_join", deafened);
    }
    if fresh {
        let unmuted = app.layout.unmute_on_join.unwrap_or(true);""")

# Server-member moderation must resolve against the clicked voice room, not
# the currently selected text channel (which may be in another server).
members = core/"application/members.rs"
edit(members, "                self.voice_moderation(room, user, me, &mut choices);", """                self.voice_moderation(room, user, me, &mut choices);
                if !me && self.state.discord_online {
                    self.server_member_moderation(room, user, &mut choices);
                }""")
edit(members, """        if self.may_moderate(place, user, Permission::Moderate) && !self.is_admin(place, user) {
            choices.push(if self.timed_out(place, user) {
                MenuChoice::RemoveTimeout
            } else {
                MenuChoice::Timeout
            });
        }
        if self.may_moderate(place, user, Permission::Kick) {
            choices.push(MenuChoice::Kick);
        }
        if self.may_moderate(place, user, Permission::Ban) {
            choices.push(MenuChoice::Ban);
        }""", """        self.server_member_moderation(place, user, &mut choices);""")
edit(members, '    #[cfg(feature = "discord")]\n    fn voice_mutes(', '''    #[cfg(feature = "discord")]
    fn server_member_moderation(&self, place: &str, user: &str, choices: &mut Vec<MenuChoice>) {
        if self.may_moderate(place, user, Permission::Moderate) && !self.is_admin(place, user) {
            choices.push(if self.timed_out(place, user) {
                MenuChoice::RemoveTimeout
            } else {
                MenuChoice::Timeout
            });
        }
        if self.may_moderate(place, user, Permission::Kick) {
            choices.push(MenuChoice::Kick);
        }
        if self.may_moderate(place, user, Permission::Ban) {
            choices.push(MenuChoice::Ban);
        }
    }

    #[cfg(feature = "discord")]
    fn voice_mutes(''')
person_menu = "call/popups/person.rs"
edit(person_menu, "    application::MenuChoice,", "    application::{Action, MenuChoice, PersonAsk},")
edit(person_menu, """    let choices = if stream {
        Vec::new()
    } else {
        core.voice_person_choices(&room, &person)
    };""", """    let choices = if stream {
        core.voice_person_choices(&room, &person).into_iter()
            .filter(|choice| matches!(choice, C::Timeout | C::RemoveTimeout | C::Kick | C::Ban))
            .collect()
    } else {
        core.voice_person_choices(&room, &person)
    };""")
edit(person_menu, "/// A row of someone's voice menu: a checkbox's new state, or what the", """fn voice_member_action(room: &str, user: &str, choice: MenuChoice) -> Option<Action> {
    let ask = match choice {
        MenuChoice::Timeout => PersonAsk::Timeout,
        MenuChoice::Kick => PersonAsk::Kick,
        MenuChoice::Ban => PersonAsk::Ban,
        MenuChoice::RemoveTimeout => return Some(Action::ChangeMember {
            place: room.to_owned(),
            user: user.to_owned(),
            change: MemberChange::Timeout { until_ms: None, reason: String::new() },
        }),
        _ => return None,
    };
    Some(Action::AskMember { place: room.to_owned(), user: user.to_owned(), ask })
}

/// A row of someone's voice menu: a checkbox's new state, or what the""")
edit(person_menu, """    use yapfast_core::application::Action;
    let keep =""", """    if let Some(action) = voice_member_action(&room, &user, choice) {
        app.client.dispatch(action);
        return app.sync();
    }
    let keep =""")
# Extend the real upstream permission fixture; the role overlay is present
# in full builds but not the lightweight extracted regression harness.
member_tests = core/"application/members/tests.rs"
edit(member_tests, """            DisableVideo,
            MoveTo,
            ServerMute,
            ServerDeafen,
            Disconnect,
            CopyId
        ]
    );
    // Her own""", """            DisableVideo,
            Roles,
            MoveTo,
            ServerMute,
            ServerDeafen,
            Disconnect,
            Timeout,
            Kick,
            Ban,
            CopyId
        ]
    );
    // Her own""")
edit(member_tests, "        [Profile, MoveTo, ServerMute, ServerDeafen, CopyId]", "        [Profile, Roles, MoveTo, ServerMute, ServerDeafen, CopyId]")
edit(member_tests, "    assert!(dave.contains(&LocalMute));", """    assert!(dave.contains(&LocalMute));
    for action in [Timeout, RemoveTimeout, Kick, Ban] {
        assert!(!dave.contains(&action));
        assert!(!app.voice_person_choices(LOUNGE, "1").contains(&action));
    }
    let mut switched = staff();
    switched.dispatch(Action::Navigate(Navigation::DirectMessages));
    assert!(switched.voice_person_choices(LOUNGE, "4").contains(&Ban));
    switched.dispatch(Action::AskMember {
        place: LOUNGE.into(), user: "4".into(), ask: PersonAsk::Ban,
    });
    let dialog = switched.state.person_dialog.as_ref().unwrap();
    assert_eq!(dialog.server.as_deref(), Some(SERVER));""")

# Discord webcam quality is independent of screen sharing and Matrix.
# Advertise the same maximum that capture and the encoder request. Keep
# native resolution (never upscale a lower-quality webcam into fake 1080p).
camera_rs = core/"camera.rs"
edit(camera_rs, """    pub async fn start(replaced: Option<Self>, id: Option<String>, mut sink: Sink) -> Result<Self> {
        let (first, came)""", """    pub async fn start(replaced: Option<Self>, id: Option<String>, sink: Sink) -> Result<Self> {
        Self::start_at(replaced, id, (WIDTH, HEIGHT, FPS), sink).await
    }

    /// Starts with the caller's requested capture limits.
    pub async fn start_at(
        replaced: Option<Self>, id: Option<String>, size: Size, mut sink: Sink,
    ) -> Result<Self> {
        let (first, came)""")
edit(camera_rs, "            Self::open(id.as_deref(), sink)", "            Self::open_at(id.as_deref(), size, sink)")
cam_video = core/"discord_video.rs"
edit(cam_video, """/// The camera's bitrate, in kbit/s: about what Discord's clients send 720p
/// at.
const BITRATE: u32 = 1500;""", """// The maximum requested webcam profile. The driver can deliver a smaller
// picture or fewer frames; timestamps still come from actual capture.
const CAMERA_PROFILE: camera::Size = (1920, 1080, 60);

fn camera_bitrate((width, height): (u32, u32)) -> u32 {
    let pixels = u64::from(width) * u64::from(height);
    if pixels > 1280 * 720 { 4500 }
    else if pixels >= 1280 * 720 { 2500 }
    else { 1500 }
}""")
edit(cam_video, "call.film(camera::WIDTH, camera::HEIGHT, camera::FPS)", "call.film(CAMERA_PROFILE.0, CAMERA_PROFILE.1, CAMERA_PROFILE.2)")
edit(cam_video, "Camera::start(self.camera.take(), id.map(str::to_owned), self.sink())", "Camera::start_at(self.camera.take(), id.map(str::to_owned), CAMERA_PROFILE, self.sink())")
edit(cam_video, "                    camera::FPS,\n                    BITRATE,", "                    CAMERA_PROFILE.2,\n                    camera_bitrate(size),")

# A device can advertise a mode but fail to open it (e.g. USB bandwidth).
# Try lower modes only if the high-quality open actually fails. Every
# attempt owns its own capture module and keeps the original aspect ratio.
native_camera = Path("crates/yapfast-core/native/camera.cc")
edit(native_camera, """class Sink : public webrtc::RawVideoSinkInterface {""", """struct CameraMode { int width, height, fps; };
std::vector<CameraMode> camera_modes(int width, int height, int fps) {
  std::vector<CameraMode> modes{{width, height, fps}};
  if (width == 1920 && height == 1080 && fps == 60) {
    modes.push_back({1920, 1080, 30});
    modes.push_back({1280, 720, 60});
    modes.push_back({1280, 720, 30});
  }
  return modes;
}

class Sink : public webrtc::RawVideoSinkInterface {""")
edit(native_camera, """  webrtc::VideoCaptureCapability wanted;
  wanted.width = width;
  wanted.height = height;
  wanted.maxFPS = fps;
  webrtc::VideoCaptureCapability chosen;
  // A device that lists no capabilities takes what was asked.
  if (info->GetBestMatchedCapability(id, wanted, chosen) < 0) chosen = wanted;
  chosen.maxFPS = std::min(chosen.maxFPS > 0 ? chosen.maxFPS : fps, fps);

  auto camera = std::make_unique<yapfast_camera>();
  camera->module = webrtc::VideoCaptureFactory::Create(id);
  if (!camera->module) return nullptr;
  camera->sink = std::make_unique<Sink>(width, height, frame, user);
  camera->module->RegisterCaptureDataCallback(camera->sink.get());
  if (camera->module->StartCapture(chosen) != 0) {
    camera->module->DeRegisterCaptureDataCallback();
    return nullptr;
  }
  return camera.release();""", """  for (const CameraMode &mode : camera_modes(width, height, fps)) {
    webrtc::VideoCaptureCapability wanted;
    wanted.width = mode.width;
    wanted.height = mode.height;
    wanted.maxFPS = mode.fps;
    webrtc::VideoCaptureCapability chosen;
    // Use the nearest real camera capability, never invent a supported mode.
    if (info->GetBestMatchedCapability(id, wanted, chosen) < 0) chosen = wanted;
    chosen.maxFPS = std::min(chosen.maxFPS > 0 ? chosen.maxFPS : mode.fps, mode.fps);

    auto camera = std::make_unique<yapfast_camera>();
    camera->module = webrtc::VideoCaptureFactory::Create(id);
    if (!camera->module) continue;
    camera->sink = std::make_unique<Sink>(mode.width, mode.height, frame, user);
    camera->module->RegisterCaptureDataCallback(camera->sink.get());
    if (camera->module->StartCapture(chosen) == 0) return camera.release();
    camera->module->StopCapture();
    camera->module->DeRegisterCaptureDataCallback();
  }
  return nullptr;""")
