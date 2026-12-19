# Extract the exact gateway branch and window transitions applied by FastCord.
from pathlib import Path
src = Path("fastcord/big.py").read_text()
exec(src[:src.index('edit("plugin_safe')] + 'stage="call/stage/mod.rs"\n' + src[src.index('# Toggle the same'):])
exec(Path("../fastcord/css_assets.py").read_text())
def between(path, start, end):
    text = path.read_text()
    i = text.index(start)
    return text[i:text.index(end, i)]
voice_case = between(live_events, '        Event::VoiceStateUpdate if data["user_id"] == me', '        // Answers to the member requests')
voice_test = between(live_events, '    fn only_explicit_local_voice_removal', '    #[test]\n    fn a_burst')
fit = between(ui/call_ui, 'pub fn fit_screen(', '/// Noise suppression off').replace('cfg!(windows)', 'true')
assert 'Event::TileMenu(room.clone(), user.clone(), crate::call::Focus::OwnScreen' in (ui/'call/corner.rs').read_text()
assert 'Layer::FullCall => crate::call::update(self, crate::call::Event::Full(false))' in (ui/'app/layers.rs').read_text()
assert 'session == server.session_id' in (core/'discord_voice.rs').read_text()
assert 'Vista en segundo plano' in Path('assets/translations/es-ES/LC_MESSAGES/yapfast-ui.po').read_text()
voice = (core/'discord_voice.rs').read_text()
for marker in ['Live::VoiceRemoved { guild: removed', 'Some(reason) = endings.recv()']:
    branch = voice[voice.index(marker):][:650]
    assert branch.index('closed.disconnected();') < branch.index('snapshots.send_replace(closed);')
assert 'if !removed_by_server {\n        state.phase = Phase::Leaving;' in voice
assert 'ShareEvent::HideCursor' in (ui/'call/popups/share.rs').read_text()
Path('checks/src').mkdir(parents=True,exist_ok=True)
Path('checks/Cargo.toml').write_text('[package]\nname="checks"\nversion="0.1.0"\nedition="2024"\n[dependencies]\nserde_json="1"\n[workspace]\n')
Path('checks/src/lib.rs').write_text("""
#![allow(dead_code,unused_imports)]
use serde_json::{Value,json};
use std::sync::RwLock;
const PRIVATE:&str="private";
enum Live { VoiceRemoved{guild:String,session:String}, VoiceChannel{guild:String,channel:String}, VoiceElsewhere{guild:String} }
enum Event { VoiceStateUpdate }
fn live_events(me:&str,session:Option<&str>,_:&RwLock<()>,event:&Event,data:&Value,_:Option<()>) -> Vec<Live> {
    match event {
""" + voice_case + """
        _ => vec![]
    }
}
#[test]
""" + voice_test + """
struct Message;
struct Task<T>(Vec<&'static str>,std::marker::PhantomData<T>);
impl<T> Task<T> {
    fn none()->Self { Self(vec![],std::marker::PhantomData) }
    fn chain(mut self, next:Self)->Self { self.0.extend(next.0); self }
}
mod iced { pub mod window {
    use crate::{Task,Message};
    pub enum Mode { Fullscreen, Windowed }
    pub fn maximize(_:u8,on:bool)->Task<Message> { Task(vec![if on {"maximize"}else{"restore"}],std::marker::PhantomData) }
    pub fn set_mode(_:u8,mode:Mode)->Task<Message> { Task(vec![match mode {Mode::Fullscreen=>"full",Mode::Windowed=>"window"}],std::marker::PhantomData) }
}}
mod call { pub mod stage { pub fn full_shown(app:&crate::App)->bool { app.show } } }
struct App { show:bool, call:Call, shell:Shell }
struct Call { screen:Option<(u8,bool)>,restore_maximized:bool }
struct Shell { window:Option<u8>,full_screen:bool,maximized:bool }
""" + fit + """
#[test]
fn window_order() {
    for (maximized, full_screen, enter, leave) in [
        (true,false,vec!["restore","full"],vec!["window","maximize"]),
        (false,false,vec!["full"],vec!["window"]),
        (false,true,vec![],vec![]),
    ] {
        let mut app=App { show:true,call:Call{screen:None,restore_maximized:false},shell:Shell{window:Some(1),maximized,full_screen} };
        assert_eq!(fit_screen(&mut app).0,enter);
        assert!(fit_screen(&mut app).0.is_empty());
        app.show=false;
        assert_eq!(fit_screen(&mut app).0,leave);
        assert!(fit_screen(&mut app).0.is_empty());
    }
}
""")

sound_page = (ui/'settings/pages/sounds.rs').read_text()
assert 'Event::ToggleAlert(slot)' in sound_page and 'if custom || voice.adjust_each_sound' not in sound_page
assert 'muted_alerts.contains(&SoundSlot::of_sound(sound))' in (ui/'layout.rs').read_text()

# Compile the production microphone sync logic and backend state capture in CI.
from pathlib import Path
call = Path("crates/yapfast-iced/src/call/mod.rs").read_text()
start = call.index("#[derive(Default)]\nstruct CallAudioMemory")
end = call.index("/// After the core's state changed:", start)
voice = Path("crates/yapfast-core/src/voice.rs").read_text()
a = voice.index("    pub(crate) fn remember_call_audio(")
z = voice.index("    pub(crate) fn disconnected(", a)
rust = call[start:end] + """
#[derive(Clone, Copy)]
enum Phase { Disconnected, Joining, Connected, Reconnecting, Leaving }
struct State {
    phase: Phase,
    call_epoch: u64,
    muted: bool,
    deafened: bool,
    unmute_on_undeafen: bool,
    last_call_audio: Option<(u64, bool, bool)>,
}
impl State {
""" + voice[a:z] + """
}
#[test]
fn self_audio_is_saved_before_reset() {
    let mut state = State {
        phase: Phase::Connected, call_epoch: 7, muted: false, deafened: false,
        unmute_on_undeafen: false, last_call_audio: None,
    };
    state.remember_call_audio();
    assert_eq!(state.last_call_audio, Some((7, true, false)));
    state.muted = true;
    state.remember_call_audio();
    assert_eq!(state.last_call_audio, Some((7, false, false)));
    state.phase = Phase::Reconnecting;
    state.deafened = true;
    state.unmute_on_undeafen = true;
    state.remember_call_audio();
    assert_eq!(state.last_call_audio, Some((7, true, true)));
    for phase in [Phase::Joining, Phase::Leaving, Phase::Disconnected] {
        state.phase = phase;
        state.call_epoch = 8;
        state.remember_call_audio();
        assert_eq!(state.last_call_audio, Some((7, true, true)));
    }
}
"""

with Path('checks/src/lib.rs').open('a') as out:
    out.write(rust)

# Test server moderation policy and voice-room action routing.
import runpy
with Path('checks/src/lib.rs').open('a') as out:
    out.write(runpy.run_path(str(Path(__file__).with_name('moderation.py')))["source"]())

# Verify actual webcam target and native fallback order.
import subprocess
camera_rust, camera_cpp = runpy.run_path(str(Path(__file__).with_name('camera.py')))["sources"]()
with Path('checks/src/lib.rs').open('a') as out:
    out.write(camera_rust)
Path('checks/camera_modes.cpp').write_text(camera_cpp)
subprocess.run(['c++', '-std=c++17', 'checks/camera_modes.cpp', '-o', 'checks/camera_modes'], check=True)
subprocess.run(['checks/camera_modes'], check=True)

# Test CSS conversion parser and checked local/remote import wiring.
with Path('checks/src/lib.rs').open('a') as out:
    out.write(runpy.run_path(str(Path(__file__).with_name('css_import.py')))["source"]())
