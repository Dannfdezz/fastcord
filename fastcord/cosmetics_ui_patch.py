from pathlib import Path

def edit(path, old, new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(str(p),old[:80],s.count(old));p.write_text(s.replace(old,new))
chat='crates/yapfast-core/src/chat.rs';app='crates/yapfast-core/src/application.rs';profile='crates/yapfast-core/src/application/profile_editor.rs';worker='crates/yapfast-core/src/discord_text/own_profile.rs'
edit(chat,'/// Commands only the linked Discord account carries out.','''#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OwnedProfileCosmetic { pub kind: u8, pub sku: u64, pub name: String, pub picture: String, pub available: bool }

/// Commands only the linked Discord account carries out.''')
edit(chat,'    OwnProfile {\n        server: Option<String>,\n    },','''    OwnProfile { server: Option<String> },
    ReadOwnedCosmetics { kind: u8 },
    ApplyOwnedCosmetic { kind: u8, sku: Option<u64> },''')
edit(chat,'    OwnProfile {\n        server: Option<String>,\n        result: Result<OwnProfile, String>,\n    },','''    OwnProfile { server: Option<String>, result: Result<OwnProfile, String> },
    OwnedCosmetics { user: String, result: Result<Vec<OwnedProfileCosmetic>, String> },
    OwnedCosmeticApplied { user: String, result: Result<(), String> },''')
edit(worker,'        DiscordCommand::OwnProfile { server } => {','''        DiscordCommand::ReadOwnedCosmetics { kind: requested_kind } => {
            let Ok(discord) = discord else {
                let _ = events.send(Event::OwnedCosmetics { user: String::new(), result: Err("Discord no está conectado".into()) }); return None;
            };
            let discord = discord.clone();
            tokio::spawn(async move {
                use yapfast_discord::owned_cosmetics::Kind;
                let snapshot = discord.snapshots();
                let user = snapshot.borrow().user_id.clone().unwrap_or_default();
                let nitro = snapshot.borrow().account.as_ref().is_some_and(|account| account.premium_type == 2);
                let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map_or(0, |time| time.as_secs() as i64);
                use futures_util::{stream, StreamExt};
                let result = match discord.owned_cosmetics().await {
                    Ok(items) => Ok(stream::iter(items).map(|item| {
                        let discord = discord.clone();
                        async move {
                            let kind = match item.kind { Kind::Avatar=>0, Kind::Effect=>1, Kind::Nameplate=>2, Kind::Frame=>3 };
                            let mut picture = yapfast_discord::collectibles::picture(item.sku);
                            if kind == requested_kind && kind == 1 {
                                if let Ok(Ok(Some(effect))) = tokio::time::timeout(std::time::Duration::from_secs(3), discord.profile_effect(&item.sku.to_string())).await {
                                    if let Some(src) = effect.still.clone().or_else(|| effect.layers.first().map(|layer| layer.src.clone())) { picture = src; }
                                }
                            }
                            if kind == requested_kind && kind == 3 {
                                if let Ok(Ok(Some(layers))) = tokio::time::timeout(std::time::Duration::from_secs(3), discord.profile_frame(&item.sku.to_string())).await {
                                    if let Some(layer) = layers.first() { picture = layer.src.clone(); }
                                }
                            }
                            let available = item.available(nitro, now);
                            crate::chat::OwnedProfileCosmetic { kind, sku: item.sku, name: item.name, picture, available }
                        }
                    }).buffered(6).collect::<Vec<_>>().await),
                    Err(error) => Err(format!("Discord no ha enviado tu colección: {error}")),
                };
                let _ = events.send(Event::OwnedCosmetics { user, result });
            });
        }
        DiscordCommand::ApplyOwnedCosmetic { kind, sku } => {
            let Ok(discord) = discord else { let _ = events.send(Event::OwnedCosmeticApplied { user: String::new(), result: Err("Discord no está conectado".into()) }); return None; };
            let discord = discord.clone();
            tokio::spawn(async move {
                use yapfast_discord::owned_cosmetics::Kind;
                let user = discord.snapshots().borrow().user_id.clone().unwrap_or_default();
                let kind = match kind { 0=>Some(Kind::Avatar), 1=>Some(Kind::Effect), 2=>Some(Kind::Nameplate), 3=>Some(Kind::Frame), _=>None };
                let result = match kind { Some(kind) => discord.set_owned_cosmetic(kind, sku).await.map_err(|error| format!("Discord no ha confirmado el cambio: {error}")), None => Err("Tipo de cosmético desconocido".into()) };
                let _ = events.send(Event::OwnedCosmeticApplied { user, result });
            });
        }
        DiscordCommand::OwnProfile { server } => {''')
edit(app,'    SaveProfile,\n    /// Change this account','''    SaveProfile,
    OpenOwnedCosmetics(u8), CloseOwnedCosmetics, SelectOwnedCosmetic(Option<u64>), ApplyOwnedCosmetic,
    /// Change this account''')
edit(app,'            Action::SaveProfile => self.save_profile(),','''            Action::SaveProfile => self.save_profile(),
            Action::OpenOwnedCosmetics(kind) => self.open_owned_cosmetics(kind),
            Action::CloseOwnedCosmetics => { if let Some(editor) = self.state.edited_profile() { editor.cosmetic_kind = None; } vec![] },
            Action::SelectOwnedCosmetic(sku) => { if let Some(editor) = self.state.edited_profile() { editor.cosmetic_selection = Some(sku); } vec![] },
            Action::ApplyOwnedCosmetic => self.apply_owned_cosmetic(),''')
edit(app,'            Event::OwnProfile { server, result } => return self.own_profile_loaded(server, result),','''            Event::OwnedCosmetics { user, result } => { self.owned_cosmetics_loaded(user, result); },
            Event::OwnedCosmeticApplied { user, result } => return self.owned_cosmetic_applied(user, result),
            Event::OwnProfile { server, result } => return self.own_profile_loaded(server, result),''')
edit(profile,'    pub error: Option<String>,\n}','''    pub error: Option<String>,
    pub cosmetic_kind: Option<u8>,
    pub cosmetic_items: Option<Vec<crate::chat::OwnedProfileCosmetic>>,
    pub cosmetic_selection: Option<Option<u64>>,
    pub cosmetic_error: Option<String>,
    pub cosmetic_saving: bool,
}''')
edit(profile,"    /// Opens Discord's Nitro page, from the editor's offer.",'''    pub(super) fn open_owned_cosmetics(&mut self, kind: u8) -> Vec<Effect> {
        if kind > 3 || self.state.discord_user.is_none() { return vec![]; }
        let Some(editor) = self.state.edited_profile().filter(|editor| editor.main()) else { return vec![]; };
        editor.cosmetic_kind = Some(kind); editor.cosmetic_items = None; editor.cosmetic_selection = None; editor.cosmetic_error = None;
        vec![Effect::Backend(Command::Discord(DiscordCommand::ReadOwnedCosmetics { kind }))]
    }
    pub(super) fn owned_cosmetics_loaded(&mut self, user: String, result: Result<Vec<crate::chat::OwnedProfileCosmetic>, String>) {
        if !user.is_empty() && self.state.discord_user.as_deref() != Some(user.as_str()) { return; }
        if let Some(editor) = self.state.edited_profile().filter(|editor| editor.cosmetic_kind.is_some()) {
            match result { Ok(items) => editor.cosmetic_items = Some(items), Err(error) => editor.cosmetic_error = Some(error) }
        }
    }
    pub(super) fn apply_owned_cosmetic(&mut self) -> Vec<Effect> {
        let Some(editor) = self.state.edited_profile().filter(|editor| !editor.cosmetic_saving) else { return vec![]; };
        let (Some(kind), Some(sku)) = (editor.cosmetic_kind, editor.cosmetic_selection) else { return vec![]; };
        if sku.is_some_and(|sku| !editor.cosmetic_items.as_ref().is_some_and(|items| items.iter().any(|item| item.kind == kind && item.sku == sku && item.available))) { return vec![]; }
        editor.cosmetic_saving = true; editor.cosmetic_error = None;
        vec![Effect::Backend(Command::Discord(DiscordCommand::ApplyOwnedCosmetic { kind, sku }))]
    }
    pub(super) fn owned_cosmetic_applied(&mut self, user: String, result: Result<(), String>) -> Vec<Effect> {
        if !user.is_empty() && self.state.discord_user.as_deref() != Some(user.as_str()) { return vec![]; }
        let Some(editor) = self.state.edited_profile() else { return vec![]; };
        editor.cosmetic_saving = false;
        match result {
            Ok(()) => { editor.cosmetic_kind = None; editor.refreshing = true; editor.sent = None; vec![Effect::Backend(Command::Discord(DiscordCommand::OwnProfile { server: None }))] },
            Err(error) => { editor.cosmetic_error = Some(error); vec![] }
        }
    }

    /// Opens Discord's Nitro page, from the editor's offer.''')
ui='crates/yapfast-iced/src/profile/editor/mod.rs';styles='crates/yapfast-iced/src/profile/editor/styles.rs'
edit(ui,'    Undo,\n    Save,','''    Undo,
    CosmeticOpen(u8), CosmeticClose, CosmeticSelect(Option<u64>), CosmeticApply,
    Save,''')
edit(ui,'            Event::Save => {','''            Event::CosmeticOpen(kind) => cx.dispatch(Action::OpenOwnedCosmetics(kind)),
            Event::CosmeticClose => cx.dispatch(Action::CloseOwnedCosmetics),
            Event::CosmeticSelect(sku) => cx.dispatch(Action::SelectOwnedCosmetic(sku)),
            Event::CosmeticApply => cx.dispatch(Action::ApplyOwnedCosmetic),
            Event::Save => {''')
edit(ui,'    // The effect\'s still, on its tile.','''    if let Some(core) = ctx.state.profile_editor.as_ref() && core.cosmetic_kind.is_some() {
        if let Some(items) = &core.cosmetic_items { urls.extend(items.iter().map(|item| item.picture.clone())); }
    }
    // The effect's still, on its tile.''')

edit(styles,'    let nameplate = cell(ctx, nameplate_face, 42.0, None, shop());','    let nameplate = cell(ctx, nameplate_face, 42.0, None, ready.then(|| message(Event::CosmeticOpen(2))));')
edit(styles,'''        100.0,
        None,
        shop(),
    );
    let style = cell(''','''        100.0,
        None,
        ready.then(|| message(Event::CosmeticOpen(0))),
    );
    let style = cell(''')
edit(styles,'''        100.0,
        None,
        shop(),
    );
    let frame = cell(ctx, plus(), 100.0, None, shop());''','''        100.0,
        None,
        ready.then(|| message(Event::CosmeticOpen(1))),
    );
    let frame = cell(ctx, plus(), 100.0, None, ready.then(|| message(Event::CosmeticOpen(3))));''')
edit(ui, '    Some(opaque(layers))\n}', '''    if let Some(kind) = core.cosmetic_kind {
        layers = layers.push(crate::controls::dimmed(message(Event::CosmeticClose), crate::controls::DIM));
        layers = layers.push(container(styles::owned_cosmetics_view(ctx, editor, core, kind)).center(Length::Fill));
    }
    Some(opaque(layers))
}''')
p=Path(styles)
p.write_text(p.read_text()+'''

pub(super) fn owned_cosmetics_view<'a>(ctx: crate::ctx::Ctx<'a>, editor: &'a Editor, core: &'a ProfileEditor, kind: u8) -> Element<'a, Message> {
    let theme = ctx.look.theme;
    let title = match kind { 0 => "Cambiar decoración de avatar", 1 => "Cambiar efecto de perfil", 2 => "Cambiar placa de nombre", _ => "Cambiar marco de perfil" };
    let selected = core.cosmetic_selection == Some(None);
    let tile = button(container(text("⊘\nNinguno").size(14).color(theme.text)).center(Length::Fill))
        .width(78).height(78).on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticSelect(None))))
        .style(move |_, _| button::Style { background: Some((if selected { theme.active } else { theme.raised }).into()), ..Default::default() });
    let mut grid = column![].spacing(8);
    let mut current = row![tile].spacing(8);
    let mut count = 1;
    if let Some(items) = &core.cosmetic_items {
        for item in items.iter().filter(|item| item.kind == kind) {
            if count % 3 == 0 { grid = grid.push(current); current = row![].spacing(8); }
            let selected = core.cosmetic_selection == Some(Some(item.sku));
            let still = crate::profile::profile_picture(ctx, &editor.shown, &item.picture, 78, 78, true);
            let face: Element<'a, Message> = match still { Some(still) => Pic::new(still, Size::new(72.0,72.0)).radius(6.0).into(), None => text(item.name.as_str()).size(12).color(theme.text).into() };
            let choice = button(container(face).center(Length::Fill)).width(78).height(78)
                .on_press_maybe((item.available && !core.cosmetic_saving).then(|| message(Event::CosmeticSelect(Some(item.sku)))))
                .style(move |_, _| button::Style { background: Some((if selected { theme.active } else { theme.raised }).into()), ..Default::default() });
            current = current.push(choice); count += 1;
        }
    }
    grid = grid.push(current);
    if let Some(error) = &core.cosmetic_error { grid = grid.push(text(error.as_str()).size(12).color(theme.danger_text)); }
    else if core.cosmetic_items.is_none() { grid = grid.push(text("Cargando tu colección…").size(12).color(theme.muted)); }
    let selected_item = core.cosmetic_selection.flatten().and_then(|sku| core.cosmetic_items.as_ref()?.iter().find(|item| item.sku == sku && item.kind == kind));
    let selected_name = selected_item.map(|item| item.name.as_str()).unwrap_or("Ninguno");
    let inks = crate::profile::inks(ctx, &editor.shown.look, Mode::Side);
    let preview = crate::profile::editor::card::editor_middle(ctx, editor, core, &inks);
    let mut preview = stack![container(preview).width(300).height(390).clip(true)];
    if let Some(item) = selected_item {
        if let Some(still) = crate::profile::profile_picture(ctx, &editor.shown, &item.picture, 300, 300, true) {
            preview = preview.push(container(Pic::new(still, Size::new(300.0, 300.0))).width(300));
        }
    }
    let cancel = button(text("Cancelar").color(theme.text)).padding(10).on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticClose)));
    let apply = button(text(if core.cosmetic_saving { "Aplicando…" } else { "Aplicar" }).color(theme.text)).padding(10).on_press_maybe((!core.cosmetic_saving && core.cosmetic_selection.is_some()).then(|| message(Event::CosmeticApply)));
    let left = column![text("Tus artículos").font(SEMIBOLD).color(theme.text), scroll_view(grid).height(Length::Fill)].spacing(10).width(255);
    let right = column![preview, text(selected_name).font(SEMIBOLD).color(theme.text)].spacing(10).width(300);
    container(column![text(title).size(20).font(BOLD).color(theme.text), row![left, right].spacing(22).height(Length::Fill), row![Space::new().width(Length::Fill), cancel, apply].spacing(8)].spacing(16).padding(20))
        .width(625).height(560).style(move |_| rounded(theme.panel, 12)).into()
}
''')
