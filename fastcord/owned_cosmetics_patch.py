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
