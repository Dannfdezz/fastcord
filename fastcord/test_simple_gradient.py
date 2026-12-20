from pathlib import Path
import sys

source = Path("crates/yapfast-core/src/themes/creator.rs").read_text()
start = source.index("fn fastcord_gradient(")
end = source.index("\n/// The theme's `theme.json`", start)
Path(sys.argv[1]).write_text(source[start:end] + r"""

#[test]
fn gradient_requires_two_colours_and_bounds_the_stops() {
    assert!(fastcord_gradient(&[], &[], 50, 0, true).is_none());
    assert!(fastcord_gradient(&[0xff0000], &[], 50, 0, true).is_none());
    let value = fastcord_gradient(&[0xff0000; 20], &[], 100, 360, true).unwrap();
    assert!(value.starts_with("linear(0deg, "));
    assert_eq!(value.matches('#').count(), 8);
}

#[test]
fn direction_intensity_and_dark_mode_change_the_real_gradient() {
    let colours = [0xff0000, 0x0000ff];
    let a = fastcord_gradient(&colours, &[], 40, 0, true).unwrap();
    let b = fastcord_gradient(&colours, &[], 90, 90, true).unwrap();
    let c = fastcord_gradient(&colours, &[], 90, 90, false).unwrap();
    let moved = fastcord_gradient(&colours, &[25, 75], 40, 0, true).unwrap();
    assert!(moved.contains("25%"));
    assert!(moved.contains("75%"));
    assert_ne!(a, moved);
    assert_ne!(a, b);
    assert_ne!(b, c);
    assert!(b.starts_with("linear(90deg, "));
    assert!(b.ends_with(')'));
}
""")

