"""Compile the actual gesture and release handlers against a counting test double."""
from pathlib import Path
import sys

ui = Path("crates/yapfast-iced/src")
editor = (ui / "settings/theme_creator.rs").read_text()
studio = (ui / "settings/appearance.rs").read_text()
assert editor.count(".on_release(message(Event::ControlReleased(") == 5
assert studio.count(".on_release(theme_message(Event::LiquidCommit))") == 2
assert "fn liquid_active(" in (ui / "theme_effects.rs").read_text()
assert '#[serde(default = "default_gpu_rendering")]' in (ui / "layout.rs").read_text()
assert "preview.handle(spec.blur, glass)" in editor
drag = editor[editor.index("    fn drag_control("):editor.index("    fn creator_change(")]
release = editor.split("Event::ControlReleased(generation) => {",1)[1].split("            Event::Neutral(on)",1)[0]
enum = editor.split("enum DragControl {",1)[1].split("}",1)[0]
harness = """
mod yapfast_core { pub mod themes { pub mod window { pub const MOST: u8 = 90; } } }
#[derive(Clone, Copy, PartialEq, Eq)]
enum DragControl {""" + enum + """}
#[derive(Default, Clone, Copy)]
struct Window { amount:u8, frost:u8 }
#[derive(Default, Clone, Copy)]
struct Spec { blur:u8, dim:u8, corners:u8, window:Window }
#[derive(Default)]
struct Creator { spec:Spec, active_drag:Option<DragControl>, generation:u64, history:Vec<Spec>, refreshes:usize }
impl Creator {
    fn remember(&mut self) { self.history.push(self.spec); self.active_drag = None; }
    fn refresh(&mut self, _:bool) { self.refreshes+=1; }
}
struct Settings { creator:Option<Creator>, loads:usize }
impl Settings {
    fn show_creator(&mut self,_:&mut ()) { self.loads+=1; }
""" + drag + """
    fn release(&mut self,generation:u64,cx:&mut ()) {
""" + release + """
}
#[test]
fn rapid_drags_do_not_rebuild_the_window_until_release() {
    use DragControl::*;
    let mut settings=Settings { creator:Some(Creator::default()),loads:0 };
    for (n,control) in [Blur, Dim, Corners, Amount, Frost].into_iter().enumerate() {
        for value in 0..=100 { settings.drag_control(control,value); }
        let c=settings.creator.as_ref().unwrap();
        assert_eq!(c.history.len(),n+1);
        assert_eq!(c.refreshes,n);
        assert_eq!(settings.loads,n);
        settings.release(99,&mut ());
        assert_eq!(settings.loads,n);
        settings.release(0,&mut ());
        settings.release(0,&mut ());
        assert_eq!(settings.loads,n+1);
        assert_eq!(settings.creator.as_ref().unwrap().refreshes,n+1);
    }
    let spec=settings.creator.unwrap().spec;
    assert_eq!((spec.blur,spec.dim,spec.corners,spec.window.amount,spec.window.frost),(100,100,100,90,100));
}
#[test]
fn unchanged_value_and_closed_editor_do_nothing() {
    let mut s=Settings { creator:Some(Creator::default()),loads:0 };
    s.drag_control(DragControl::Blur,0);
    s.release(0,&mut ());
    s.creator=None;
    s.drag_control(DragControl::Dim,100);
    s.release(0,&mut ());
    assert_eq!(s.loads,0);
}
"""
Path(sys.argv[1]).write_text(harness)
