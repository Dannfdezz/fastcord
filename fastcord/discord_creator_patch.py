from pathlib import Path

ui = Path("crates/yapfast-iced/src/settings/theme_creator.rs")
core = Path("crates/yapfast-core/src/themes/creator.rs")
package = Path("crates/yapfast-core/src/themes/package.rs")

def edit(path, old, new):
    s = path.read_text()
    assert s.count(old) == 1, (str(path), old[:100], s.count(old))
    path.write_text(s.replace(old, new))

edit(package, 'pub const BRUSHES: [&str; 6] = ["rail", "sidebar", "chat", "panel", "raised", "accent"];', 'pub const BRUSHES: [&str; 7] = ["rail", "sidebar", "chat", "panel", "raised", "accent", "stage"];')
edit(core, "    pub accent: u32,\n    /// The colour whose hue", """    pub accent: u32,
    /// Custom gradient stops are optional for backwards compatibility.
    pub gradient_colours: Vec<u32>,
    pub gradient_positions: Vec<u8>,
    pub gradient_angle: u16,
    pub gradient_intensity: u8,
    /// The colour whose hue""")
edit(core, "            accent: 0xffbf47,\n            ground:", """            accent: 0xffbf47,
            gradient_colours: Vec::new(),
            gradient_positions: Vec::new(),
            gradient_angle: 0,
            gradient_intensity: 74,
            ground:""")
edit(core, "    let colours: serde_json::Map<String, Value> = derived", "    let mut colours: serde_json::Map<String, Value> = derived")
edit(core, '''    let mut theme = json!({
        "theme_api": THEME_API,''', '''    if spec.gradient_colours.len() >= 2 && spec.background != Background::Picture {
        let intensity = f32::from(spec.gradient_intensity.min(100)) / 100.0;
        let dark = derived.dark;
        let stops: Vec<String> = spec.gradient_colours.iter().take(8).map(|colour| {
            let amount = if dark { intensity * 0.30 } else { intensity * 0.17 };
            let base = if dark { [7.0_f32, 8.0, 12.0] } else { [250.0_f32, 250.0, 252.0] };
            let source = [(*colour >> 16) & 255, (*colour >> 8) & 255, *colour & 255];
            let ch = |i: usize| (base[i] * (1.0 - amount) + source[i] as f32 * amount).round() as u32;
            format!("#{:02X}{:02X}{:02X}", ch(0), ch(1), ch(2))
        }).collect();
        let gradient = format!("linear({}deg, {})", spec.gradient_angle % 360, stops.join(", "));
        for token in ["rail", "sidebar", "panel", "chat", "raised", "stage"] {
            colours.insert(token.to_owned(), Value::String(gradient.clone()));
        }
        // Every stop must remain readable, not just the original solid surface.
        let inks = if derived.dark {
            [("text", "#FFFFFF"), ("secondary", "#F2F4F8"), ("muted", "#E6E9F0"),
             ("link", "#C6DDFF"), ("accent-text", "#C6DDFF"), ("mention-chip", "#FFFFFF")]
        } else {
            [("text", "#101318"), ("secondary", "#181C24"), ("muted", "#20252E"),
             ("link", "#102F68"), ("accent-text", "#102F68"), ("mention-chip", "#101318")]
        };
        for (token, colour) in inks {
            colours.insert(token.to_owned(), Value::String(colour.to_owned()));
        }
    }
    let mut theme = json!({
        "theme_api": THEME_API,''')

# Keep the actual gradient calculation separately testable without a UI.
edit(core, '''    if spec.gradient_colours.len() >= 2 && spec.background != Background::Picture {
        let intensity = f32::from(spec.gradient_intensity.min(100)) / 100.0;
        let dark = derived.dark;
        let stops: Vec<String> = spec.gradient_colours.iter().take(8).map(|colour| {
            let amount = if dark { intensity * 0.30 } else { intensity * 0.17 };
            let base = if dark { [7.0_f32, 8.0, 12.0] } else { [250.0_f32, 250.0, 252.0] };
            let source = [(*colour >> 16) & 255, (*colour >> 8) & 255, *colour & 255];
            let ch = |i: usize| (base[i] * (1.0 - amount) + source[i] as f32 * amount).round() as u32;
            format!("#{:02X}{:02X}{:02X}", ch(0), ch(1), ch(2))
        }).collect();
        let gradient = format!("linear({}deg, {})", spec.gradient_angle % 360, stops.join(", "));''',
'''    if spec.background != Background::Picture
        && let Some(gradient) = fastcord_gradient(&spec.gradient_colours, &spec.gradient_positions, spec.gradient_intensity, spec.gradient_angle, derived.dark) {''')
edit(core, "/// The theme's `theme.json`: its id is `local.creator.<id>`.\npub fn manifest(", """/// A readable gradient from the creator's selected colours.
fn fastcord_gradient(selected: &[u32], positions: &[u8], intensity: u8, angle: u16, dark: bool) -> Option<String> {
    if selected.len() < 2 { return None; }
    let intensity = f32::from(intensity.min(100)) / 100.0;
    let mut indexed: Vec<(usize, &u32)> = selected.iter().take(8).enumerate().collect();
    let position = |index: usize| positions.get(index).copied().unwrap_or(((index * 100) / (selected.len() - 1)) as u8).min(100);
    indexed.sort_by_key(|(index, _)| position(*index));
    let stops: Vec<String> = indexed.iter().map(|(index, colour)| {
        let colour = **colour;
        let amount = if dark { intensity * 0.30 } else { intensity * 0.17 };
        let base = if dark { [7.0_f32, 8.0, 12.0] } else { [250.0_f32, 250.0, 252.0] };
        let source = [(colour >> 16) & 255, (colour >> 8) & 255, colour & 255];
        let ch = |i: usize| (base[i] * (1.0 - amount) + source[i] as f32 * amount).round() as u32;
        format!("#{:02X}{:02X}{:02X} {}%", ch(0), ch(1), ch(2), position(*index))
    }).collect();
    Some(format!("linear({}deg, {})", angle % 360, stops.join(", ")))
}

/// The theme's `theme.json`: its id is `local.creator.<id>`.
pub fn manifest(""")

edit(ui, "    pub accent_hex: String,", """    pub accent_hex: String,
    gradient_selected: usize,
    gradient_hex: String,
    gradient_drag: bool,
    gradient_pending: bool,""")
edit(ui, "        spec: Spec,\n        theme: palette::Theme,", "        mut spec: Spec,\n        theme: palette::Theme,")
edit(ui, "        let initial = Snapshot {\n            spec: spec.clone(),", """        if spec.background != Background::Picture && spec.gradient_colours.len() < 2 {
            spec.gradient_colours = vec![spec.ground & 0xffffff, spec.accent & 0xffffff];
            spec.glass = false;
        }
        if spec.gradient_positions.len() != spec.gradient_colours.len() {
            let count = spec.gradient_colours.len().saturating_sub(1).max(1);
            spec.gradient_positions = (0..spec.gradient_colours.len()).map(|i| (i * 100 / count) as u8).collect();
        }
        let gradient_first = spec.gradient_colours.first().copied().unwrap_or(spec.accent);
        let initial = Snapshot {
            spec: spec.clone(),""")
edit(ui, "            accent_hex: String::new(),", """            accent_hex: String::new(),
            gradient_selected: 0,
            gradient_hex: format!("#{:06X}", gradient_first),
            gradient_drag: false,
            gradient_pending: false,""")
edit(ui, "            hsv: Hsv::default(),", "            hsv: rgb_hsv(gradient_first),")
edit(ui, "        self.assets = snapshot.assets;\n        self.fill();", """        self.assets = snapshot.assets;
        self.gradient_selected = self.gradient_selected.min(self.spec.gradient_colours.len().saturating_sub(1));
        if let Some(&colour) = self.spec.gradient_colours.get(self.gradient_selected) {
            self.gradient_hex = format!("#{:06X}", colour);
            self.hsv = rgb_hsv(colour);
        }
        self.gradient_pending = false;
        self.gradient_drag = false;
        self.fill();""")
edit(ui, "        self.fields.iter().all(|(_, _, wrong)| !wrong)", """        self.fields.iter().all(|(_, _, wrong)| !wrong)
            && (self.spec.background == Background::Picture
                || palette::parse(&self.gradient_hex).is_some())""")
edit(ui, '''        let assets = Self::source_assets(cx.client.root(), source.as_deref(), &mut spec);
        let start = palette::starts(&cx.themes.custom).position(|start| start.id == chosen);''', '''        if spec.background == Background::Picture {
            spec.background = if theme.dark { Background::Dark } else { Background::Light };
            spec.picture = None;
            spec.glass = false;
        }
        let assets = Self::source_assets(cx.client.root(), source.as_deref(), &mut spec);
        let start = palette::starts(&cx.themes.custom).position(|start| start.id == chosen);''')
edit(ui, "    Step(Step),\n    Name(String),", """    Step(Step),
    GradientSelect(usize),
    GradientMove(usize, u8),
    GradientHex(String),
    GradientHsv(Hsv),
    GradientAdd,
    GradientRemove,
    GradientAngle(u16),
    GradientIntensity(u8),
    GradientMode(bool),
    GradientSurprise,
    GradientTick(u64),
    GradientRelease(u64),
    Name(String),""")
edit(ui, "            Event::Name(name) => {", """            Event::GradientSelect(index) => {
                if let Some(creator) = self.creator.as_mut()
                    && let Some(&colour) = creator.spec.gradient_colours.get(index) {
                    creator.gradient_selected = index;
                    creator.gradient_hex = format!("#{:06X}", colour);
                    creator.hsv = rgb_hsv(colour);
                }
            }
            Event::GradientMove(index, value) => {
                let Some(creator) = self.creator.as_mut() else { return Task::none(); };
                if creator.spec.gradient_positions.get(index).is_some_and(|old| *old != value) {
                    if !creator.gradient_drag { creator.remember(); creator.gradient_drag = true; }
                    creator.spec.gradient_positions[index] = value.min(100);
                    if !creator.gradient_pending {
                        creator.gradient_pending = true;
                        return crate::after(std::time::Duration::from_millis(120), message(Event::GradientTick(creator.generation)));
                    }
                }
            }
            Event::GradientHex(text) => {
                let Some(creator) = self.creator.as_mut() else { return Task::none(); };
                creator.gradient_hex = text.clone();
                if let Some(colour) = palette::parse(&text) {
                    let value = colour.rgb_part();
                    let index = creator.gradient_selected;
                    if creator.spec.gradient_colours.get(index).is_some_and(|old| *old != value) {
                        creator.remember();
                        creator.spec.gradient_colours[index] = value;
                        creator.hsv = rgb_hsv(value);
                        creator.refresh(true);
                        self.show_creator(cx);
                    }
                }
            }
            Event::GradientHsv(hsv) => {
                let Some(creator) = self.creator.as_mut() else { return Task::none(); };
                let index = creator.gradient_selected;
                let value = hsv_rgb(hsv);
                creator.hsv = hsv;
                if creator.spec.gradient_colours.get(index).is_some_and(|old| *old != value) {
                    if !creator.gradient_drag { creator.remember(); creator.gradient_drag = true; }
                    creator.spec.gradient_colours[index] = value;
                    creator.gradient_hex = format!("#{:06X}", value);
                    if !creator.gradient_pending {
                        creator.gradient_pending = true;
                        return crate::after(std::time::Duration::from_millis(120), message(Event::GradientTick(creator.generation)));
                    }
                }
            }
            Event::GradientAngle(value) => {
                if let Some(creator) = self.creator.as_mut() {
                    if !creator.gradient_drag { creator.remember(); creator.gradient_drag = true; }
                    creator.spec.gradient_angle = value.min(360);
                    if !creator.gradient_pending {
                        creator.gradient_pending = true;
                        return crate::after(std::time::Duration::from_millis(120), message(Event::GradientTick(creator.generation)));
                    }
                }
            }
            Event::GradientIntensity(value) => {
                if let Some(creator) = self.creator.as_mut() {
                    if !creator.gradient_drag { creator.remember(); creator.gradient_drag = true; }
                    creator.spec.gradient_intensity = value.min(100);
                    if !creator.gradient_pending {
                        creator.gradient_pending = true;
                        return crate::after(std::time::Duration::from_millis(120), message(Event::GradientTick(creator.generation)));
                    }
                }
            }
            Event::GradientTick(generation) => {
                if let Some(creator) = self.creator.as_mut()
                    && creator.generation == generation && creator.gradient_pending {
                    creator.gradient_pending = false;
                    creator.refresh(false);
                    self.show_creator(cx);
                }
            }
            Event::GradientRelease(generation) => {
                if let Some(creator) = self.creator.as_mut()
                    && creator.generation == generation {
                    creator.gradient_pending = false;
                    creator.gradient_drag = false;
                    creator.refresh(false);
                    self.show_creator(cx);
                }
            }
            Event::GradientAdd => {
                if let Some(creator) = self.creator.as_mut() && creator.spec.gradient_colours.len() < 8 {
                    creator.remember();
                    let colour = creator.spec.gradient_colours.last().copied().unwrap_or(0x5865f2);
                    creator.spec.gradient_colours.push(colour);
                    creator.spec.gradient_positions.push(50);
                    creator.gradient_selected = creator.spec.gradient_colours.len() - 1;
                    creator.gradient_hex = format!("#{:06X}", colour);
                    creator.hsv = rgb_hsv(colour);
                    creator.refresh(false);
                    self.show_creator(cx);
                }
            }
            Event::GradientRemove => {
                if let Some(creator) = self.creator.as_mut() && creator.spec.gradient_colours.len() > 2 {
                    creator.remember();
                    creator.spec.gradient_colours.remove(creator.gradient_selected);
                    creator.spec.gradient_positions.remove(creator.gradient_selected);
                    creator.gradient_selected = creator.gradient_selected.min(creator.spec.gradient_colours.len()-1);
                    let colour = creator.spec.gradient_colours[creator.gradient_selected];
                    creator.gradient_hex = format!("#{:06X}", colour);
                    creator.hsv = rgb_hsv(colour);
                    creator.refresh(false);
                    self.show_creator(cx);
                }
            }
            Event::GradientMode(dark) => self.creator_change(cx, true, |spec| {
                spec.background = if dark { Background::Dark } else { Background::Light };
            }),
            Event::GradientSurprise => {
                let seed = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
                    .map_or(0, |time| time.subsec_nanos());
                let first = accent_from_hue((seed % 360) as f32);
                let last = accent_from_hue(((seed % 360 + 145) % 360) as f32);
                self.creator_change(cx, true, |spec| {
                    spec.gradient_colours = vec![first, last];
                    spec.gradient_positions = vec![0, 100];
                    spec.gradient_angle = (seed % 360) as u16;
                });
                if let Some(creator) = self.creator.as_mut() {
                    creator.gradient_selected = 0;
                    creator.gradient_hex = format!("#{:06X}", first);
                    creator.hsv = rgb_hsv(first);
                }
            }
            Event::Name(name) => {""")
edit(ui, "    pub(super) fn creator_view(self, creator: &'a Creator) -> Element<'a, Message> {\n        let theme", """    pub(super) fn creator_view(self, creator: &'a Creator) -> Element<'a, Message> {
        if creator.spec.background != Background::Picture {
            return self.simple_gradient_creator(creator);
        }
        let theme""")
ui.write_text(ui.read_text().rstrip() + "\n\n" + Path(__file__).with_name("discord_creator_view.rs").read_text())


# Reopen the currently selected custom theme for editing, not as a copy.
edit(ui, """        self.close_editor(cx);
        let chosen = cx.themes.chosen_id();
        let (base, theme, name, source) =""", """        self.close_editor(cx);
        let chosen = cx.themes.chosen_id().to_owned();
        if cx.themes.custom.iter().any(|custom| custom.id == chosen && custom.creator.is_some()) {
            self.edit_creator(&chosen, cx);
            return;
        }
        let chosen = chosen.as_str();
        let (base, theme, name, source) =""")
