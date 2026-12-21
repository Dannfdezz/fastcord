//! Parsing for the current account's purchased profile cosmetics.
//! Ownership is confirmed by Discord; this module never makes purchases or claims.
use serde_json::Value;

const MAX_PRODUCTS: usize = 256;
const MAX_ITEMS_PER_PRODUCT: usize = 8;

#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum Kind { Avatar, Effect, Nameplate, Frame }

impl Kind {
    fn parse(value: u64) -> Option<Self> {
        match value { 0 => Some(Self::Avatar), 1 => Some(Self::Effect), 2 => Some(Self::Nameplate), 3 => Some(Self::Frame), _ => None }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OwnedCosmetic {
    pub kind: Kind,
    pub sku: u64,
    pub name: String,
    pub expires_at: Option<i64>,
    pub requires_nitro: bool,
}

impl OwnedCosmetic {
    /// Whether this returned item is currently eligible for an explicit equip.
    pub fn available(&self, full_nitro: bool, unix_seconds: i64) -> bool {
        self.expires_at.is_none_or(|expires| expires > unix_seconds)
            && (!self.requires_nitro || full_nitro)
    }
}

/// Decode individual purchases only. Unknown or incomplete products do not
/// become eligible, and unexpectedly large inventories are rejected.
pub fn parse_inventory(value: &Value) -> Result<Vec<OwnedCosmetic>, &'static str> {
    let products = value.as_array().ok_or("La colección de Discord tiene un formato desconocido")?;
    if products.len() > MAX_PRODUCTS { return Err("La colección de Discord es demasiado grande"); }
    let mut result = Vec::new();
    for product in products {
        let Some(items) = product.get("items").and_then(Value::as_array) else { continue };
        if items.len() > MAX_ITEMS_PER_PRODUCT { return Err("Un producto tiene demasiados elementos"); }
        let requires_nitro = match product.get("purchase_type").and_then(Value::as_u64) {
            Some(1 | 5 | 6 | 10) => false,
            Some(7) => true,
            _ => continue,
        };
        let expires_at = match product.get("expires_at") {
            None | Some(Value::Null) => None,
            Some(Value::String(value)) => match chrono::DateTime::parse_from_rfc3339(value) {
                Ok(date) => Some(date.timestamp()),
                Err(_) => continue,
            },
            _ => continue,
        };
        let name: String = product.get("name").and_then(Value::as_str).unwrap_or("")
            .chars().filter(|ch| !ch.is_control()).take(128).collect();
        for item in items {
            let Some(kind) = item.get("type").and_then(Value::as_u64).and_then(Kind::parse) else { continue };
            let Some(sku) = item.get("sku_id").and_then(Value::as_str).and_then(|id| id.parse::<u64>().ok()).filter(|id| *id != 0) else { continue };
            if result.iter().any(|old: &OwnedCosmetic| old.kind == kind && old.sku == sku) { continue; }
            if result.len() >= MAX_PRODUCTS { return Err("La colección de Discord es demasiado grande"); }
            let title = if name.is_empty() { match kind { Kind::Avatar => "Decoración de avatar", Kind::Effect => "Efecto de perfil", Kind::Nameplate => "Placa de nombre", Kind::Frame => "Marco de perfil" }.to_owned() } else { name.clone() };
            result.push(OwnedCosmetic { kind, sku, name: title, expires_at, requires_nitro });
        }
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn parses_four_types_and_only_affirmative_ownership() {
        let data = json!([
            {"name":"Leopardo", "purchase_type":1, "items":[{"type":0,"sku_id":"10"},{"type":3,"sku_id":"11"}]},
            {"name":"Efecto", "purchase_type":7, "expires_at":"2030-01-01T00:00:00Z", "items":[{"type":1,"sku_id":"12"}]},
            {"name":"Placa", "purchase_type":1, "items":[{"type":2,"sku_id":"13"}]},
            {"name":"Sin confirmar", "items":[{"type":0,"sku_id":"14"}]},
            {"name":"Inválido", "purchase_type":1, "expires_at":"bad", "items":[{"type":0,"sku_id":"15"}]}
        ]);
        let items = parse_inventory(&data).unwrap();
        assert_eq!(items.len(), 4);
        assert_eq!(items.iter().map(|item| item.kind).collect::<Vec<_>>(), vec![Kind::Avatar,Kind::Frame,Kind::Effect,Kind::Nameplate]);
        assert!(!items[2].available(false, 0));
        assert!(items[2].available(true, 0));
        assert!(!items[2].available(true, 2_000_000_000));
    }
    #[test]
    fn includes_gifts_promotions_and_quest_items() {
        let data = json!([5,6,10].map(|purchase_type| json!({"name":"Premio", "purchase_type":purchase_type,"items":[{"type":0,"sku_id":purchase_type.to_string()}]})));
        assert_eq!(parse_inventory(&data).unwrap().len(), 3);
    }
    #[test]
    fn rejects_unexpected_response_and_deduplicates() {
        assert!(parse_inventory(&json!({"items":[]})).is_err());
        let item = json!({"type":0,"sku_id":"10"});
        let result = parse_inventory(&json!([{"name":"a","purchase_type":1,"items":[item.clone(),item]}])).unwrap();
        assert_eq!(result.len(), 1);
    }
}

/// Construct an explicit global-profile edit from a freshly read profile.
/// Existing effect/frame SKUs are retained, including kinds unknown to us.
pub fn prepare_global_change(
    profile: &Value,
    own_user_id: &str,
    inventory: &[OwnedCosmetic],
    kind: Kind,
    selected: Option<u64>,
    unix_seconds: i64,
) -> Result<(&'static str, Value), &'static str> {
    if own_user_id.parse::<u64>().ok().filter(|id| *id != 0).is_none()
        || profile.pointer("/user/id").and_then(Value::as_str) != Some(own_user_id)
        || profile.pointer("/user/bot").and_then(Value::as_bool) == Some(true)
        || profile.get("private").and_then(Value::as_bool) == Some(true)
    { return Err("Discord no ha confirmado el perfil de la cuenta activa"); }
    if let Some(sku) = selected {
        let nitro = profile.get("premium_type").and_then(Value::as_u64) == Some(2);
        if !inventory.iter().any(|item| item.kind == kind && item.sku == sku && item.available(nitro, unix_seconds)) {
            return Err("Este artículo no está confirmado como disponible en tu cuenta");
        }
    }
    let sku = selected.map(|id| id.to_string());
    match kind {
        Kind::Avatar => Ok(("/users/@me", serde_json::json!({"avatar_decoration_sku_id":sku}))),
        Kind::Nameplate => Ok(("/users/@me", serde_json::json!({"nameplate_sku_id":sku}))),
        Kind::Effect | Kind::Frame => {
            let profile_data = profile.get("user_profile").and_then(Value::as_object)
                .ok_or("No se han podido comprobar los elementos actuales del perfil")?;
            let current: &[Value] = match profile_data.get("collectibles") {
                Some(Value::Array(items)) if items.len() <= 16 => items.as_slice(),
                Some(Value::Null) => &[],
                _ => return Err("No se han podido comprobar los elementos actuales del perfil"),
            };
            let changing_type = if kind == Kind::Effect { 1 } else { 3 };
            let mut ids = Vec::new();
            for item in current {
                let item_type = item.get("type").and_then(Value::as_u64).ok_or("Elemento actual desconocido")?;
                let id = item.get("sku_id").and_then(Value::as_str).ok_or("Elemento actual desconocido")?;
                if id.parse::<u64>().ok().filter(|id| *id != 0).is_none() { return Err("Elemento actual desconocido"); }
                if item_type != changing_type { ids.push(id.to_owned()); }
            }
            // Legacy effect records are preserved when editing a frame.
            if kind == Kind::Frame && let Some(effect) = profile_data.get("profile_effect").filter(|v| !v.is_null()) {
                let id = effect.get("id").and_then(Value::as_str).ok_or("Efecto actual desconocido")?;
                if id.parse::<u64>().ok().filter(|id| *id != 0).is_none() { return Err("Efecto actual desconocido"); }
                if !ids.iter().any(|old| old == id) { ids.push(id.to_owned()); }
            }
            if let Some(sku) = sku && !ids.contains(&sku) { ids.push(sku); }
            if ids.len() > 16 { return Err("Demasiados elementos en el perfil"); }
            Ok(("/users/@me/profile", serde_json::json!({"collectibles_sku_ids":ids})))
        }
    }
}

#[cfg(test)]
mod update_tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn preserves_other_equipped_items_and_rejects_unowned() {
        let inventory = vec![OwnedCosmetic {kind:Kind::Effect,sku:8,name:"Efecto".into(),expires_at:None,requires_nitro:false}];
        let profile = json!({"user":{"id":"1"}, "user_profile":{"collectibles":[{"type":91,"sku_id":"7"},{"type":1,"sku_id":"9"}]}});
        let (path, body) = prepare_global_change(&profile,"1",&inventory,Kind::Effect,Some(8),0).unwrap();
        assert_eq!(path, "/users/@me/profile");
        assert_eq!(body, json!({"collectibles_sku_ids":["7","8"]}));
        assert!(prepare_global_change(&profile,"1",&inventory,Kind::Effect,Some(42),0).is_err());
        assert!(prepare_global_change(&profile,"2",&inventory,Kind::Effect,Some(8),0).is_err());
    }
    #[test]
    fn does_not_overwrite_unknown_profile_contents() {
        let profile = json!({"user":{"id":"1"},"user_profile":{}});
        assert!(prepare_global_change(&profile,"1",&[],Kind::Frame,None,0).is_err());
        let profile = json!({"user":{"id":"1"},"user_profile":{"collectibles":null,"profile_effect":{"id":"9"}}});
        let (_,body) = prepare_global_change(&profile,"1",&[],Kind::Frame,None,0).unwrap();
        assert_eq!(body,json!({"collectibles_sku_ids":["9"]}));
    }
}

/// Verify Discord's fresh profile after a global edit, including other items
/// sent through the replacement profile collection.
pub fn confirm_global_change(profile: &Value, own_user_id: &str, kind: Kind, selected: Option<u64>, body: &Value) -> bool {
    if profile.pointer("/user/id").and_then(Value::as_str) != Some(own_user_id) { return false; }
    let sku = |value: Option<&Value>| value.and_then(Value::as_str).and_then(|id| id.parse::<u64>().ok());
    let optional_sku = |value: Option<&Value>| -> Result<Option<u64>, ()> {
        match value {
            Some(Value::Null) => Ok(None),
            Some(Value::Object(_)) => sku(value.and_then(|v| v.get("sku_id"))).filter(|id| *id != 0).map(Some).ok_or(()),
            _ => Err(()),
        }
    };
    match kind {
        Kind::Avatar => optional_sku(profile.pointer("/user/avatar_decoration_data")) == Ok(selected),
        Kind::Nameplate => match profile.pointer("/user/collectibles") {
            Some(Value::Null) => selected.is_none(),
            Some(Value::Object(object)) => optional_sku(object.get("nameplate")) == Ok(selected),
            _ => false,
        },
        Kind::Effect | Kind::Frame => {
            let Some(expected) = body.get("collectibles_sku_ids").and_then(Value::as_array) else { return false };
            let Some(metadata) = profile.get("user_profile").and_then(Value::as_object) else { return false };
            let Some(actual) = metadata.get("collectibles") else { return false };
            let mut ids = Vec::new();
            let mut chosen = None;
            let target = if kind == Kind::Effect { 1 } else { 3 };
            match actual {
                Value::Null => {},
                Value::Array(items) if items.len() <= 16 => for item in items {
                    let Some(id) = sku(item.get("sku_id")) else { return false };
                    let Some(item_type) = item.get("type").and_then(Value::as_u64) else { return false };
                    if item_type == target { if chosen.is_some() { return false; } chosen = Some(id); }
                    ids.push(id);
                },
                _ => return false,
            }
            if let Some(id) = sku(metadata.get("profile_effect").and_then(|effect| effect.get("id"))) {
                if kind == Kind::Effect {
                    if chosen.is_some_and(|existing| existing != id) { return false; }
                    chosen = Some(id);
                }
                if !ids.contains(&id) { ids.push(id); }
            }
            let Some(mut wanted) = expected.iter().map(|value| sku(Some(value))).collect::<Option<Vec<_>>>() else { return false };
            ids.sort_unstable(); wanted.sort_unstable();
            chosen == selected && ids == wanted
        }
    }
}

#[cfg(test)]
mod readback_tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn checks_server_readback_including_other_profile_items() {
        let requested = json!({"collectibles_sku_ids":["7","8"]});
        let saved = json!({"user":{"id":"1"},"user_profile":{"collectibles":[{"type":1,"sku_id":"8"},{"type":91,"sku_id":"7"}]}});
        assert!(confirm_global_change(&saved,"1",Kind::Effect,Some(8),&requested));
        assert!(!confirm_global_change(&saved,"2",Kind::Effect,Some(8),&requested));
        assert!(!confirm_global_change(&saved,"1",Kind::Frame,Some(8),&requested));
        assert!(!confirm_global_change(&saved,"1",Kind::Effect,Some(8),&json!({"collectibles_sku_ids":["8"]})));
        assert!(!confirm_global_change(&saved,"1",Kind::Avatar,None,&json!({})));
        assert!(confirm_global_change(&json!({"user":{"id":"1","avatar_decoration_data":null}}),"1",Kind::Avatar,None,&json!({})));
    }
}
