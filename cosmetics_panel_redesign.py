from pathlib import Path

def edit(path, old, new):
    source = path.read_text()
    count = source.count(old)
    assert count == 1, (str(path), old[:100], count)
    path.write_text(source.replace(old, new))

styles = Path("crates/yapfast-iced/src/profile/editor/styles.rs")

# Give the cosmetics drawer real width. The ordinary styles sidebar stays
# at its original width; only the cosmetics picker gets the wider layout.
edit(
    styles,
    "    Wrap::new(panel, SlidingPanel((SIDE + 1.0) * reveal)).into()",
    """    let width = if core.cosmetic_kind.is_some() { 380.0 } else { SIDE };
    Wrap::new(panel, SlidingPanel { visible: (width + 1.0) * reveal, width }).into()""",
)
edit(styles, "struct SlidingPanel(f32);", "struct SlidingPanel { visible: f32, width: f32 }")
edit(
    styles,
    "Size::new(Length::Fixed(self.0), Length::Fill)",
    "Size::new(Length::Fixed(self.visible), Length::Fill)",
)
edit(
    styles,
    """        let side = SIDE + 1.0;
        let panel = child(&layout::Limits::new(
            Size::new(side, 0.0),
            Size::new(side, limits.max().height),
        ));
        let width = self.0.min(limits.max().width);""",
    """        let side = self.width + 1.0;
        let panel = child(&layout::Limits::new(
            Size::new(side, 0.0),
            Size::new(side, limits.max().height),
        ));
        let width = self.visible.min(limits.max().width);""",
)
edit(styles, "self.0 >= SIDE + 1.0", "self.visible >= self.width + 1.0")

# Replace the first-pass, narrow list with a wider Aurora-styled collection
# panel. The existing selection/apply actions and Discord ownership checks
# remain unchanged.
source = styles.read_text()
marker = "/// The account's owned cosmetics, with a staged choice and explicit apply."
assert source.count(marker) == 1, source.count(marker)
source = source[:source.index(marker)] + r'''
/// The account's owned cosmetics, with a staged choice and explicit apply.
fn owned_cosmetics_view<'a>(ctx: crate::ctx::Ctx<'a>, core: &'a ProfileEditor, kind: u8) -> Element<'a, Message> {
    let theme = ctx.look.theme;
    let (category, title) = match kind {
        0 => ("AVATAR", "Decoración de avatar"),
        1 => ("EFECTOS", "Efecto de perfil"),
        2 => ("PLACAS", "Placa de nombre"),
        _ => ("MARCOS", "Marco de perfil"),
    };
    let close = button(text("×").size(20).color(theme.text))
        .padding([5, 10])
        .on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticClose)))
        .style(move |_, _| button::Style {
            background: Some(theme.raised.into()),
            border: iced::Border { color: theme.edge, width: 1.0, radius: 10.0.into() },
            ..Default::default()
        });
    let header = row![
        column![
            text("FASTCORD AURORA  /  PERSONALIZACIÓN").size(10).font(SEMIBOLD).color(theme.accent),
            text(title).size(22).font(BOLD).color(theme.text),
            text("Elige un diseño de tu colección para aplicarlo a tu perfil.").size(12).color(theme.muted),
        ].spacing(5).width(Length::Fill),
        close,
    ].spacing(12).align_y(Alignment::Start);

    let selected_none = core.cosmetic_selection == Some(None);
    let none_face = row![
        column![
            text("Ninguno").size(15).font(SEMIBOLD).color(theme.text),
            text("Quitar el cosmético actual").size(11).color(theme.muted),
        ].spacing(3).width(Length::Fill),
        text(if selected_none { "✓ SELECCIONADO" } else { "QUITAR" })
            .size(10).font(SEMIBOLD).color(if selected_none { theme.accent } else { theme.muted }),
    ].align_y(Alignment::Center);
    let none = button(none_face)
        .padding([13, 16])
        .width(Length::Fill)
        .on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticSelect(None))))
        .style(move |_, _| button::Style {
            background: Some((if selected_none { theme.active } else { theme.raised }).into()),
            border: iced::Border {
                color: if selected_none { theme.accent } else { theme.edge },
                width: if selected_none { 1.5 } else { 1.0 },
                radius: 12.0.into(),
            },
            ..Default::default()
        });

    let mut list = column![none].spacing(10);
    if let Some(error) = &core.cosmetic_error {
        list = list.push(
            container(text(error.as_str()).size(12).color(theme.danger_text))
                .padding(12)
                .width(Length::Fill),
        );
    } else if let Some(items) = &core.cosmetic_items {
        let mut count = 0usize;
        for item in items.iter().filter(|item| item.kind == kind) {
            count += 1;
            let selected = core.cosmetic_selection == Some(Some(item.sku));
            let name = item.name.as_str();
            let status = if !item.available {
                "NO DISPONIBLE"
            } else if selected {
                "✓ SELECCIONADO"
            } else {
                "VISTA PREVIA"
            };
            let icon = ctx.avatar(Some(item.picture.as_str()), name, 76.0, 12.0, 1.0);
            let card = row![
                icon,
                column![
                    text(name).size(15).font(SEMIBOLD).color(theme.text),
                    text(status).size(10).font(SEMIBOLD)
                        .color(if selected { theme.accent } else { theme.muted }),
                ].spacing(6).width(Length::Fill),
                text(if selected { "✓" } else { "›" }).size(18)
                    .color(if selected { theme.accent } else { theme.muted }),
            ].spacing(14).align_y(Alignment::Center);
            let choice = button(card)
                .padding([12, 14])
                .width(Length::Fill)
                .on_press_maybe((item.available && !core.cosmetic_saving)
                    .then(|| message(Event::CosmeticSelect(Some(item.sku)))))
                .style(move |_, _| button::Style {
                    background: Some((if selected { theme.active } else { theme.raised }).into()),
                    border: iced::Border {
                        color: if selected { theme.accent } else { theme.edge },
                        width: if selected { 1.5 } else { 1.0 },
                        radius: 14.0.into(),
                    },
                    ..Default::default()
                });
            list = list.push(choice);
        }
        if count == 0 {
            list = list.push(
                container(
                    column![
                        text("Todavía no tienes artículos de este tipo").size(14)
                            .font(SEMIBOLD).color(theme.text),
                        text("Los cosméticos que consigas en Discord aparecerán aquí.")
                            .size(12).color(theme.muted),
                    ].spacing(6),
                )
                .padding(18)
                .width(Length::Fill),
            );
        }
    } else {
        list = list.push(text("Cargando tu colección…").size(12).color(theme.muted));
    }

    let count = core.cosmetic_items.as_ref()
        .map(|items| items.iter().filter(|item| item.kind == kind).count())
        .unwrap_or(0);
    let section_head = row![
        column![
            text(category).size(10).font(SEMIBOLD).color(theme.muted),
            text("Tus artículos").size(15).font(SEMIBOLD).color(theme.text),
        ].spacing(3),
        Space::new().width(Length::Fill),
        text(if core.cosmetic_items.is_some() { format!("{count} disponibles") } else { " " .to_owned() })
            .size(11).color(theme.muted),
    ].align_y(Alignment::Center);

    let back = button(text("Volver").size(13).font(SEMIBOLD).color(theme.text))
        .padding([11, 16])
        .on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticClose)))
        .style(move |_, _| button::Style {
            background: Some(theme.raised.into()),
            border: iced::Border { color: theme.edge, width: 1.0, radius: 10.0.into() },
            ..Default::default()
        });
    let apply = button(
        text(if core.cosmetic_saving { "Aplicando…" } else { "Aplicar al perfil" })
            .size(13).font(SEMIBOLD).color(theme.text),
    )
        .padding([11, 18])
        .on_press_maybe((!core.cosmetic_saving && core.cosmetic_selection.is_some())
            .then(|| message(Event::CosmeticApply)))
        .style(move |_, _| button::Style {
            background: Some(theme.active.into()),
            border: iced::Border { color: theme.accent, width: 1.2, radius: 10.0.into() },
            ..Default::default()
        });
    let footer = row![back, Space::new().width(Length::Fill), apply]
        .spacing(10).align_y(Alignment::Center);
    let line = theme.line;
    container(
        column![
            header,
            container(Space::new()).width(Length::Fill).height(1)
                .style(move |_| rounded(line, 0)),
            section_head,
            scroll_view(list).height(Length::Fill).style(scrollbar(theme)),
            footer,
        ]
        .spacing(15)
        .padding(18)
        .height(Length::Fill),
    )
    .width(Length::Fill)
    .height(Length::Fill)
    .style(move |_| rounded(theme.panel, crate::style::corners([super::FRAME_RADIUS - 1.0, 0.0, 0.0, super::FRAME_RADIUS - 1.0])))
    .into()
}
'''
styles.write_text(source)
