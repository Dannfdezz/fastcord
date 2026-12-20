from pathlib import Path

root = Path('crates/yapfast-discord/src')
lib = root / 'lib.rs'
api = root / 'api.rs'

def edit(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old[:80], text.count(old))
    path.write_text(text.replace(old, new))

edit(lib, 'pub mod collectibles;', 'pub mod collectibles;\npub mod owned_cosmetics;')
(root / 'owned_cosmetics.rs').write_text(Path(__file__).with_name('owned_cosmetics.rs').read_text())
edit(api, '    pub async fn modify_me(&self, body: &Value) -> Result<Value> {', '''    /// Reads the current account's own purchased profile cosmetics.
    pub async fn owned_cosmetics(&self) -> Result<Vec<crate::owned_cosmetics::OwnedCosmetic>> {
        let data = self.json(self.request(Method::GET,
            "/users/@me/collectibles-purchases?variants_return_style=1")).await?;
        crate::owned_cosmetics::parse_inventory(&data).map_err(|error| anyhow::anyhow!("{error}"))
    }

    pub async fn modify_me(&self, body: &Value) -> Result<Value> {''')
service = root / 'service.rs'
edit(service, '    pub async fn own_profile(&self, guild: Option<&str>) -> Result<profile::OwnProfile> {', '''    /// The signed-in account's owned avatar decorations, effects, frames and nameplates.
    pub async fn owned_cosmetics(&self) -> Result<Vec<crate::owned_cosmetics::OwnedCosmetic>> {
        self.api.owned_cosmetics().await
    }

    pub async fn own_profile(&self, guild: Option<&str>) -> Result<profile::OwnProfile> {''')
edit(service, '    pub async fn own_profile(&self, guild: Option<&str>) -> Result<profile::OwnProfile> {', '''    /// Apply one already-owned cosmetic to the active global Discord profile.
    /// A fresh inventory/profile is required and a readback confirms success.
    pub async fn set_owned_cosmetic(&self, kind: crate::owned_cosmetics::Kind, selected: Option<u64>) -> Result<()> {
        let me = self.snapshots.borrow().user_id.clone()
            .ok_or_else(|| anyhow!("Discord aún no ha confirmado la cuenta activa"))?;
        let items = self.api.owned_cosmetics().await?;
        let profile = self.api.profile(&me, None).await?;
        let now = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH)
            .map_or(0, |time| time.as_secs() as i64);
        let (path, body) = crate::owned_cosmetics::prepare_global_change(&profile, &me, &items, kind, selected, now)
            .map_err(|error| anyhow!("{error}"))?;
        if self.snapshots.borrow().user_id.as_deref() != Some(me.as_str()) {
            anyhow::bail!("La cuenta activa ha cambiado; vuelve a abrir el selector");
        }
        if path == "/users/@me" { self.api.modify_me(&body).await?; }
        else { self.api.modify_profile_me(&body).await?; }
        let saved = self.api.profile(&me, None).await?;
        if !crate::owned_cosmetics::confirm_global_change(&saved, &me, kind, selected, &body) {
            anyhow::bail!("Discord no ha confirmado el cambio; vuelve a cargar el perfil");
        }
        Ok(())
    }

    pub async fn own_profile(&self, guild: Option<&str>) -> Result<profile::OwnProfile> {''')
