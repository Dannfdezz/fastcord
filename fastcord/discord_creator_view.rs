impl<'a> Page<'a> {
    /// Compact gradient creator, preserving the existing picture editor.
    fn simple_gradient_creator(self, creator: &'a Creator) -> Element<'a, Message> {
        let theme = self.cx.look.theme;
        let dark = creator.spec.background != Background::Light;
        let mut stops = row![].spacing(6);
        for (index, &colour) in creator.spec.gradient_colours.iter().enumerate() {
            if index > 0 { stops = stops.push(Space::new().width(Length::Fill)); }
            let selected = creator.gradient_selected == index;
            let fill = rgb(colour);
            stops = stops.push(button(
                container(text(if selected { "✓" } else { "" }).size(15).color(Color::WHITE))
                    .center(30)
            ).padding(0).on_press(message(Event::GradientSelect(index)))
            .style(move |_, _| button::Style {
                background: Some(fill.into()),
                border: iced::Border {
                    color: if selected { Color::WHITE } else { Color::TRANSPARENT },
                    width: if selected { 2.0 } else { 0.0 },
                    radius: 5.0.into(),
                },
                ..Default::default()
            }));
        }
        let colours: Vec<Color> = creator.spec.gradient_colours.iter().map(|value| rgb(*value)).collect();
        let strip = stack![
            container(Space::new()).width(Length::Fill).height(42)
                .style(move |_| {
                    let mut gradient = iced::gradient::Linear::new(iced::Degrees(90.0));
                    for (index, colour) in colours.iter().enumerate() {
                        gradient = gradient.add_stop(index as f32 / (colours.len().saturating_sub(1).max(1) as f32), *colour);
                    }
                    container::Style {
                        background: Some(gradient.into()),
                        border: iced::Border { radius: 8.0.into(), ..Default::default() },
                        ..Default::default()
                    }
                }),
            container(stops).padding(6).width(Length::Fill).height(42),
        ];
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
