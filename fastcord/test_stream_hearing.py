"""Compile the patched Watch entry points with an in-memory stream worker."""
from pathlib import Path
import sys

core = Path("crates/yapfast-core/src")
voice = (core / "discord_voice.rs").read_text()
volume = (core / "volume.rs").read_text()
worker = (core / "stream_worker.rs").read_text()
# Voice and the stream worker must never share the self-deafen switch.
start = voice.index("Some(command @ (Command::Mute(false)")
commands = voice[start:voice.index("Some(Command::Devices)", start)]
assert "Watch::" not in commands
assert "capture = None;" in commands and "state.muted = true;" in commands
assert all(f"hearing.set_deafened({on});" in commands for on in ("true", "false"))
assert "Watch::sync_hearing(&mut watches, &participants, &mut streams_blocked);" in voice
assert "Ok(()) = volumes.changed() => Watch::volume(&mut watches)" in voice
assert voice.count("Watch::hear(") == 0
for origin in ("server", "next"):
    assert f"watches[at].open(&{origin}, state, streams_blocked)" in voice
assert "AtomicBool::new(!deafened)" in worker

def section(source, start, stop):
    i = source.index(start)
    return source[i:source.index(stop, i)]

methods = section(voice, "    fn sync_hearing(", "    fn start(discord:")
methods += section(voice, "    fn shown<'a>(&self, state:", "    /// Stops watching on Discord")
heard = section(volume, "pub fn heard(", "/// Sets how loud the microphone")
harness = '''
use std::sync::Arc;
type Result<T> = std::result::Result<T, &'static str>;
mod tracing {
    macro_rules! fail_control { ($($t:tt)*) => { panic!("failed worker control") }; }
    pub(crate) use fail_control as warn;
}
mod volume {
    use std::cell::Cell;
    thread_local! {pub static MUTED: Cell<bool> = const { Cell::new(false) };}
    #[derive(Clone, Copy)] pub enum Kind { Stream }
    fn muted(_: Kind, person: &str) -> bool { person=="a" && MUTED.with(|m| m.get()) }
    fn get(_: Kind, person: &str) -> f32 { if person=="a" {0.5} else {1.0} }
    fn speakers() -> f32 { 0.5 }
''' + heard + '''
}
struct Participant { local: bool, server_deafened: bool, deafened: bool }
struct State { speaker: Option<String>, deafened: bool, watching: Vec<Watching> }
struct Watching { user: String, frames: Option<Arc<()>> }
struct StreamServer;
struct Worker { hearing: bool, volume: f32, changes: usize }
impl Worker {
    fn watch(_: &StreamServer, _: Option<String>, blocked: bool, volume: f32) -> Result<(Self, (), ())> {
        Ok((Self { hearing: !blocked, volume, changes: 0 }, (), ()))
    }
    fn hear(&mut self, on: bool) -> Result<()> {
        self.changes += 1;
        self.hearing = on;
        Ok(())
    }
    fn volume(&mut self, gain: f32) -> Result<()> { self.volume = gain; Ok(()) }
}
struct Watch { user: String, opening: Option<()>, worker: Option<(Worker, ())> }
impl Watch {
    fn new(user: &str) -> Self {
        Self { user: user.into(), opening: Some(()), worker: None }
    }
    fn sound(&self) -> &Worker { &self.worker.as_ref().unwrap().0 }
''' + methods + '''
}
fn person(local: bool, deafened: bool, server_deafened: bool) -> Participant {
    Participant { local, deafened, server_deafened }
}
fn state() -> State { State { speaker: None, deafened: false, watching: vec![] } }

#[test]
fn existing_new_and_reconnected_streams_play_when_self_deafened() {
    let mut state = state();
    let mut watches = [Watch::new("a"), Watch::new("b")];
    let mut blocked = false;
    watches[0].open(&StreamServer, &mut state, blocked).unwrap();
    state.deafened = true;
    Watch::sync_hearing(&mut watches, &[person(true,true,false),person(false,true,true)], &mut blocked);
    assert!(watches[0].sound().hearing);
    assert_eq!(watches[0].sound().changes, 0);
    watches[1].open(&StreamServer, &mut state, blocked).unwrap();
    watches[0].open(&StreamServer, &mut state, blocked).unwrap();
    assert!(watches.iter().all(|w| w.sound().hearing));
    assert_eq!(watches[0].sound().volume, 0.25);
    assert_eq!(watches[1].sound().volume, 0.5);
}

#[test]
fn manual_mute_is_independent_and_server_deafen_is_respected() {
    let mut state = state();
    let mut watches = [Watch::new("a"), Watch::new("b")];
    let mut blocked = false;
    for w in &mut watches { w.open(&StreamServer, &mut state, blocked).unwrap(); }
    volume::MUTED.with(|m| m.set(true));
    Watch::volume(&mut watches);
    Watch::sync_hearing(&mut watches, &[person(true,true,false)], &mut blocked);
    Watch::sync_hearing(&mut watches, &[person(true,false,false)], &mut blocked);
    assert_eq!(watches[0].sound().volume, 0.0);
    assert_eq!(watches[1].sound().volume, 0.5);
    assert_eq!(watches[1].sound().changes, 0);
    Watch::sync_hearing(&mut watches, &[person(true,true,true)], &mut blocked);
    assert!(watches.iter().all(|w| !w.sound().hearing));
    Watch::sync_hearing(&mut watches, &[], &mut blocked);
    watches[0].open(&StreamServer, &mut state, blocked).unwrap();
    assert!(!watches[0].sound().hearing);
    Watch::sync_hearing(&mut watches, &[person(true,true,false)], &mut blocked);
    assert!(watches[1].sound().hearing);
    assert_eq!(watches[0].sound().volume, 0.0);
    volume::MUTED.with(|m| m.set(false));
    Watch::volume(&mut watches);
    assert_eq!(watches[0].sound().volume, 0.25);
}
'''
Path(sys.argv[1]).write_text(harness)
