from pathlib import Path

def edit(path, old, new):
 p=Path(path);s=p.read_text();assert s.count(old)==1,(str(p),old[:80],s.count(old));p.write_text(s.replace(old,new))
chat='crates/yapfast-core/src/chat.rs';app='crates/yapfast-core/src/application.rs';profile='crates/yapfast-core/src/application/profile_editor.rs';worker='crates/yapfast-core/src/discord_text/own_profile.rs'
edit(chat,'/// Commands only the linked Discord account carries out.','''#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OwnedProfileCosmetic { pub kind: u8, pub sku: u64, pub name: String, pub picture: String, pub available: bool }

/// Commands only the linked Discord account carries out.''')
edit(chat,'    OwnProfile {\n        server: Option<String>,\n    },','''    OwnProfile { server: Option<String> },
    ReadOwnedCosmetics,
    ApplyOwnedCosmetic { kind: u8, sku: Option<u64> },''')
edit(chat,'    OwnProfile {\n        server: Option<String>,\n        result: Result<OwnProfile, String>,\n    },','''    OwnProfile { server: Option<String>, result: Result<OwnProfile, String> },
    OwnedCosmetics { user: String, result: Result<Vec<OwnedProfileCosmetic>, String> },
    OwnedCosmeticApplied { user: String, result: Result<(), String> },''')
edit(worker,'        DiscordCommand::OwnProfile { server } => {','''        DiscordCommand::ReadOwnedCosmetics => {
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
                let result = discord.owned_cosmetics().await.map(|items| items.into_iter().map(|item| {
                    let kind = match item.kind { Kind::Avatar=>0, Kind::Effect=>1, Kind::Nameplate=>2, Kind::Frame=>3 };
                    crate::chat::OwnedProfileCosmetic { kind, sku: item.sku, name: item.name.clone(), picture: yapfast_discord::collectibles::picture(item.sku), available: item.available(nitro, now) }
                }).collect()).map_err(|error| format!("Discord no ha enviado tu colección: {error}"));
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
        vec![Effect::Backend(Command::Discord(DiscordCommand::ReadOwnedCosmetics))]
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
edit(styles,'    let theme = ctx.look.theme;\n    let shown = &editor.shown;','''    let theme = ctx.look.theme;
    if let Some(kind) = core.cosmetic_kind { return owned_cosmetics_view(ctx, core, kind); }
    let shown = &editor.shown;''')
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
p=Path(styles)
p.write_text(p.read_text()+'''

/// The account's owned cosmetics, with a staged choice and explicit apply.
fn owned_cosmetics_view<'a>(ctx: crate::ctx::Ctx<'a>, core: &'a ProfileEditor, kind: u8) -> Element<'a, Message> {
    let theme = ctx.look.theme;
    let title = match kind { 0 => "Cambiar decoración de avatar", 1 => "Cambiar efecto de perfil", 2 => "Cambiar placa de nombre", _ => "Cambiar marco de perfil" };
    let mut list = column![text("Tus artículos").size(14).font(SEMIBOLD).color(theme.text), text("Selecciona un artículo para ver su aspecto antes de aplicarlo.").size(11).color(theme.muted)].spacing(10);
    let selected = core.cosmetic_selection == Some(None);
    let none = button(text(if selected { "✓  Ninguno" } else { "Ninguno" }).size(14).color(theme.text))
        .padding(10).width(Length::Fill).on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticSelect(None))))
        .style(move |_, _| button::Style { background: Some((if selected { theme.active } else { theme.raised }).into()), ..Default::default() });
    list = list.push(none);
    if let Some(error) = &core.cosmetic_error {
        list = list.push(text(error.as_str()).size(12).color(theme.danger_text));
    } else if let Some(items) = &core.cosmetic_items {
        let mut count = 0;
        for item in items.iter().filter(|item| item.kind == kind) {
            count += 1;
            let selected = core.cosmetic_selection == Some(Some(item.sku));
            let icon = ctx.avatar(Some(item.picture.as_str()), &item.name, 68.0, 12.0, 1.0);
            let label = if item.available { item.name.clone() } else { format!("{} · no disponible", item.name) };
            let choice = button(row![icon, text(label).size(14).font(SEMIBOLD).color(theme.text).width(Length::Fill), text(if selected { "✓ Seleccionado" } else { "Ver" }).size(11).color(theme.muted)].spacing(12).align_y(Alignment::Center))
                .padding(12).width(Length::Fill).on_press_maybe((item.available && !core.cosmetic_saving).then(|| message(Event::CosmeticSelect(Some(item.sku)))))
                .style(move |_, _| button::Style { background: Some((if selected { theme.active } else { theme.raised }).into()), ..Default::default() });
            list = list.push(choice);
        }
        if count == 0 { list = list.push(text("No hay artículos de este tipo en tu colección.").size(12).color(theme.muted)); }
    } else { list = list.push(text("Cargando tu colección…").size(12).color(theme.muted)); }
    let cancel = button(text("Atrás").color(theme.text)).padding(9).on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticClose)));
    let apply = button(text(if core.cosmetic_saving { "Aplicando…" } else { "Aplicar" }).color(theme.text)).padding(9)
        .on_press_maybe((!core.cosmetic_saving && core.cosmetic_selection.is_some()).then(|| message(Event::CosmeticApply)));
    container(column![row![column![text(title).size(18).font(BOLD).color(theme.text), text("Vista previa y selección de cosméticos").size(11).color(theme.muted)].spacing(3), Space::new().width(Length::Fill), button(text("✕").size(16).color(theme.text)).padding(8).on_press_maybe((!core.cosmetic_saving).then(|| message(Event::CosmeticClose)))].align_y(Alignment::Center), scroll_view(list).height(Length::Fill), row![cancel, Space::new().width(Length::Fill), apply].spacing(8)].spacing(14).padding(18).height(Length::Fill)).width(Length::Fill).height(Length::Fill).into()
}
''')
