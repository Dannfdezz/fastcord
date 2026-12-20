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
            Some(1) => false,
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
    fn rejects_unexpected_response_and_deduplicates() {
        assert!(parse_inventory(&json!({"items":[]})).is_err());
        let item = json!({"type":0,"sku_id":"10"});
        let result = parse_inventory(&json!([{"name":"a","purchase_type":1,"items":[item.clone(),item]}])).unwrap();
        assert_eq!(result.len(), 1);
    }
}
