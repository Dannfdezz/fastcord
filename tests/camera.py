"""Verify the webcam profile, encoder budget and native fallback modes."""
from pathlib import Path
import sys

def sources():
    video = Path("crates/yapfast-core/src/discord_video.rs").read_text()
    camera = Path("crates/yapfast-core/src/camera.rs").read_text()
    native = Path("crates/yapfast-core/native/camera.cc").read_text()
    a = video.index("const CAMERA_PROFILE:")
    b = video.index("/// How often the decoding thread", a)
    c = native.index("struct CameraMode {")
    d = native.index("class Sink :", c)
    assert "call.film(CAMERA_PROFILE.0, CAMERA_PROFILE.1, CAMERA_PROFILE.2)" in video
    assert "Camera::start_at(self.camera.take(), id.map(str::to_owned), CAMERA_PROFILE, self.sink())" in video
    assert "CAMERA_PROFILE.2,\n                    camera_bitrate(size)," in video
    assert "Self::open_at(id.as_deref(), size, sink)" in camera
    assert "Self::start_at(replaced, id, (WIDTH, HEIGHT, FPS), sink)" in camera
    assert "for (const CameraMode &mode : camera_modes(width, height, fps))" in native
    assert "std::min({1.0, (double)max_width_ / width, (double)max_height_ / height})" in native
    assert "std::min(chosen.maxFPS > 0 ? chosen.maxFPS : mode.fps, mode.fps)" in native
    rust = """mod fastcord_webcam_checks {
mod camera { pub type Size = (u32, u32, u32); }
""" + video[a:b] + """
#[test]
fn webcam_profile_and_bitrate() {
    assert_eq!(CAMERA_PROFILE, (1920, 1080, 60));
    assert_eq!(camera_bitrate((1920, 1080)), 4500);
    assert_eq!(camera_bitrate((1280, 720)), 2500);
    assert_eq!(camera_bitrate((640, 360)), 1500);
}
}
"""
    cpp = "#include <cassert>\n#include <vector>\n" + native[c:d] + """
int main() {
    auto high = camera_modes(1920, 1080, 60);
    assert(high.size() == 4);
    assert(high[0].width == 1920 && high[0].height == 1080 && high[0].fps == 60);
    assert(high[1].width == 1920 && high[1].height == 1080 && high[1].fps == 30);
    assert(high[2].width == 1280 && high[2].height == 720 && high[2].fps == 60);
    assert(high[3].width == 1280 && high[3].height == 720 && high[3].fps == 30);
    auto standard = camera_modes(640, 360, 30);
    assert(standard.size() == 1 && standard[0].width == 640 && standard[0].fps == 30);
}
"""
    return rust, cpp

if __name__ == "__main__":
    rust, cpp = sources()
    Path(sys.argv[1]).write_text(rust)
    Path(sys.argv[2]).write_text(cpp)
