impl<'a> Page<'a> {
    /// Compact gradient creator, preserving the existing picture editor.
    fn simple_gradient_creator(self, creator: &'a Creator) -> Element<'a, Message> {
        let theme = self.cx.look.theme;
        let dark = creator.spec.background != Background::Light;
        let strip = Element::new(GradientStrip {
            stops: creator.spec.gradient_colours.iter().enumerate().map(|(i, colour)| {
                (*colour, creator.spec.gradient_positions.get(i).copied().unwrap_or(0))
            }).collect(),
            selected: creator.gradient_selected,
            generation: creator.generation,
        });
        let name = form::field(theme, "gradient-theme-name", "Nombre del tema", &creator.name)
            .on_input(|value| message(Event::Name(value)))
            .size(14).padding(8);
        let code = form::field(theme, "gradient-colour", "#RRGGBB", &creator.gradient_hex)
            .on_input(|value| message(Event::GradientHex(value))).size(14).padding(8);
        let appearance = row![
            action(theme, "🌙  Oscuro", if dark { Kind::Primary } else { Kind::Plain },
                Some(message(Event::GradientMode(true)))).small(),
            action(theme, "☀  Claro", if !dark { Kind::Primary } else { Kind::Plain },
                Some(message(Event::GradientMode(false)))).small()
        ].spacing(8);
        let color_pad = ColourPad::new(creator.hsv, |hsv| message(Event::GradientHsv(hsv)))
            .on_release(move || message(Event::GradientRelease(creator.generation)));
        let colour_row = row![
            container(code).width(Length::Fill),
            action(theme, "−", Kind::Plain,
                (creator.spec.gradient_colours.len() > 2).then(|| message(Event::GradientRemove))).small()
        ].spacing(6).align_y(Alignment::Center);
        let add = action(theme, "+ Añadir color", Kind::Plain,
            (creator.spec.gradient_colours.len() < 8).then(|| message(Event::GradientAdd)));
        let direction = slider("Dirección del degradado", u32::from(creator.spec.gradient_angle), 360, |value| {
            message(Event::GradientAngle(value as u16))
        }).step(1).shown(format!("{}°", creator.spec.gradient_angle)).mark(false)
          .on_release(message(Event::GradientRelease(creator.generation))).view(theme);
        let intensity = slider("Intensidad del color", u32::from(creator.spec.gradient_intensity), 100, |value| {
            message(Event::GradientIntensity(value as u8))
        }).step(1).shown(format!("{}%", creator.spec.gradient_intensity)).mark(false)
          .on_release(message(Event::GradientRelease(creator.generation))).view(theme);
        let mut controls = column![
            text("Personalizar tu tema").size(17).font(BOLD).color(theme.text),
            name,
            form::heading(theme, "APARIENCIA"), appearance,
            form::heading(theme, "COLORES"), strip,
            color_pad, colour_row, add,
            form::heading(theme, "CONTROLES"), direction, intensity,
            action(theme, "🎲 ¡Sorpréndeme!", Kind::Plain, Some(message(Event::GradientSurprise))),
            action(theme, "Restablecer", Kind::Plain, creator.can_undo().then(|| message(Event::StartOver))),
        ].spacing(12).width(Length::Fill);
        if let Some((note, true)) = &creator.note {
            controls = controls.push(form::note_in(note.clone(), theme.danger_text));
        }
        let footer = row![
            action(theme, "Atrás", Kind::Plain, Some(message(Event::Cancel))),
            Space::new().width(Length::Fill),
            action(theme, "Aplicar", Kind::Primary, creator.valid().then(|| message(Event::Save))),
        ].spacing(8).align_y(Alignment::Center);
        let side = column![
            crate::widgets::scroll_view(controls).height(Length::Fill),
            footer
        ].spacing(12).padding(14).width(320).height(Length::Fill);
        row![Space::new().width(Length::Fill), side].height(Length::Fill).into()
    }
}


/// A draggable gradient stop strip; each marker keeps its own position.
struct GradientStrip {
    stops: Vec<(u32, u8)>,
    selected: usize,
    generation: u64,
}
#[derive(Default)]
struct GradientStripState { held: Option<usize> }
impl iced::advanced::Widget<Message, iced::Theme, iced::Renderer> for GradientStrip {
    fn size(&self) -> iced::Size<Length> { iced::Size::new(Length::Fill, Length::Fixed(42.0)) }
    fn tag(&self) -> iced::advanced::widget::tree::Tag { iced::advanced::widget::tree::Tag::of::<GradientStripState>() }
    fn state(&self) -> iced::advanced::widget::tree::State { iced::advanced::widget::tree::State::new(GradientStripState::default()) }
    fn layout(&mut self, _: &mut iced::advanced::widget::Tree, _: &iced::Renderer, limits: &iced::advanced::layout::Limits) -> iced::advanced::layout::Node {
        iced::advanced::layout::Node::new(limits.resolve(Length::Fill, 42.0, iced::Size::ZERO))
    }
    fn update(&mut self, tree: &mut iced::advanced::widget::Tree, event: &iced::Event, layout: iced::advanced::Layout<'_>, cursor: iced::advanced::mouse::Cursor, _: &iced::Renderer, _: &mut dyn iced::advanced::Clipboard, shell: &mut iced::advanced::Shell<'_, Message>, _: &iced::Rectangle) {
        use iced::advanced::mouse;
        let bounds = layout.bounds();
        let state = tree.state.downcast_mut::<GradientStripState>();
        match event {
            iced::Event::Mouse(mouse::Event::ButtonPressed(mouse::Button::Left)) if cursor.is_over(bounds) => {
                if let Some(point) = cursor.position() {
                    let x = ((point.x - bounds.x - 15.0) / (bounds.width - 30.0).max(1.0) * 100.0).clamp(0.0, 100.0);
                    if let Some((index, _)) = self.stops.iter().enumerate().min_by_key(|(_, (_, p))| ((*p as f32 - x).abs() * 100.0) as u32) {
                        state.held = Some(index);
                        shell.publish(message(Event::GradientSelect(index)));
                        shell.capture_event();
                    }
                }
            }
            iced::Event::Mouse(mouse::Event::CursorMoved { .. }) => {
                if let Some(index) = state.held && let Some(point) = cursor.position() {
                    let value = (((point.x - bounds.x - 15.0) / (bounds.width - 30.0).max(1.0)) * 100.0).round().clamp(0.0, 100.0) as u8;
                    shell.publish(message(Event::GradientMove(index, value)));
                    shell.capture_event();
                }
            }
            iced::Event::Mouse(mouse::Event::ButtonReleased(mouse::Button::Left)) => {
                if state.held.take().is_some() {
                    shell.publish(message(Event::GradientRelease(self.generation)));
                    shell.capture_event();
                }
            }
            _ => {}
        }
    }
    fn mouse_interaction(&self, _: &iced::advanced::widget::Tree, layout: iced::advanced::Layout<'_>, cursor: iced::advanced::mouse::Cursor, _: &iced::Rectangle, _: &iced::Renderer) -> iced::advanced::mouse::Interaction {
        if cursor.is_over(layout.bounds()) { iced::advanced::mouse::Interaction::Pointer } else { iced::advanced::mouse::Interaction::default() }
    }
    fn draw(&self, _: &iced::advanced::widget::Tree, renderer: &mut iced::Renderer, _: &iced::Theme, _: &iced::advanced::renderer::Style, layout: iced::advanced::Layout<'_>, _: iced::advanced::mouse::Cursor, _: &iced::Rectangle) {
        use iced::advanced::Renderer as _;
        let b = layout.bounds();
        let mut stops = self.stops.clone();
        stops.sort_by_key(|(_, p)| *p);
        let mut gradient = iced::gradient::Linear::new(iced::Degrees(90.0));
        for (c, p) in stops { gradient = gradient.add_stop(p as f32 / 100.0, rgb(c)); }
        renderer.fill_quad(iced::advanced::renderer::Quad { bounds: b, border: iced::Border { radius: 8.0.into(), ..Default::default() }, ..Default::default() }, gradient);
        for (i, (colour, position)) in self.stops.iter().enumerate() {
            let x = b.x + 15.0 + (b.width - 30.0).max(1.0) * *position as f32 / 100.0;
            let bounds = iced::Rectangle { x: x - 12.0, y: b.y + 9.0, width: 24.0, height: 24.0 };
            renderer.fill_quad(iced::advanced::renderer::Quad { bounds, border: iced::Border { color: Color::WHITE, width: if i == self.selected { 2.0 } else { 1.0 }, radius: 4.0.into() }, ..Default::default() }, rgb(*colour));
        }
    }
}
