//! Map safe BetterDiscord CSS properties to native FastCord theme data.
use std::collections::BTreeMap;

fn set_shape_radius(manifest: &mut serde_json::Value, target: &str, radius: f64) {
    let Some(root) = manifest.as_object_mut() else { return };
    let shape = root.entry("shape".to_owned()).or_insert_with(|| serde_json::json!({}));
    let Some(shape) = shape.as_object_mut() else { return };
    if target == "radii.medium" {
        let radii = shape.entry("radii".to_owned()).or_insert_with(|| serde_json::json!({}));
        if let Some(radii) = radii.as_object_mut() { radii.insert("medium".to_owned(), serde_json::json!(radius)); }
    } else {
        let item = shape.entry(target.to_owned()).or_insert_with(|| serde_json::json!({}));
        if let Some(item) = item.as_object_mut() { item.insert("radius".to_owned(), serde_json::json!(radius)); }
    }
}

fn apply_native_css_styles(bytes: &[u8], manifest: &mut serde_json::Value) {
    let Ok(css) = std::str::from_utf8(bytes) else { return };
    let clean = comments_removed(css);
    let mut body_size = None;
    for block in clean.split('}') {
        let Some((selector, declarations)) = block.split_once('{') else { continue };
        let selector = selector.to_ascii_lowercase();
        let target = if selector.contains("avatar") { Some("avatar") }
            else if selector.contains("button") { Some("button") }
            else if selector.contains("textarea") || selector.contains("input") || selector.contains("composer") { Some("field") }
            else if selector.contains("message") { Some("message") }
            else if selector.contains("embed") { Some("embed") }
            else if selector.contains("tooltip") { Some("tooltip") }
            else if selector.contains("dialog") || selector.contains("modal") { Some("dialog") }
            else if selector.contains("card") || selector.contains("profile") { Some("card") }
            else { None };
        for declaration in declarations.split(';') {
            let Some((property, value)) = declaration.trim().split_once(':') else { continue };
            let property = property.trim().to_ascii_lowercase();
            let value = value.trim();
            if property == "border-radius" {
                if let (Some(target), Some(radius)) = (target, css_radius(value)) {
                    set_shape_radius(manifest, target, radius);
                }
            } else if property == "font-size"
                && (selector.contains(":root") || selector == "body" || selector.contains("appmount") || selector.contains("chat"))
            {
                let size = value.trim_end_matches("!important").trim().trim_end_matches("px").trim().parse::<f64>().ok();
                if let Some(size) = size.filter(|size| size.is_finite() && (10.0..=24.0).contains(size)) {
                    body_size = Some(size);
                }
            }
        }
    }
    if let Some(size) = body_size {
        if let Some(root) = manifest.as_object_mut() {
            let kind = root.entry("type".to_owned()).or_insert_with(|| serde_json::json!({}));
            if let Some(kind) = kind.as_object_mut() {
                let body = kind.entry("body".to_owned()).or_insert_with(|| serde_json::json!({}));
                if let Some(body) = body.as_object_mut() { body.insert("size".to_owned(), serde_json::json!(size)); }
            }
        }
    }
}

pub fn convert_css_with_images(
    bytes: &[u8],
    fallback: &str,
    images: Vec<(String, Vec<u8>)>,
) -> Result<Fetched, String> {
    use std::path::PathBuf;
    let mut fetched = convert_css(bytes, fallback)?;
    let mut manifest: serde_json::Value = serde_json::from_str(&fetched.files.manifest).map_err(|e| e.to_string())?;
    apply_native_css_styles(bytes, &mut manifest);
    let mut files = std::collections::BTreeMap::<PathBuf, Vec<u8>>::new();
    let mut paths = std::collections::BTreeMap::<String, String>::new();
    for (index, (surface, raw)) in images.into_iter().take(6).enumerate() {
        if !matches!(surface.as_str(), "window" | "chat" | "sidebar" | "members") { continue; }
        if raw.len() as u64 > check::MAX_IMAGE_BYTES { continue; }
        let Ok(prepared) = creator::prepare_picture(&raw) else { continue };
        let digest = Sha256::digest(&prepared.jpeg).iter().map(|b| format!("{b:02x}")).collect::<String>();
        let path = if let Some(path) = paths.get(&digest) {
            path.clone()
        } else {
            let path = format!("art/css-background-{}.jpg", files.len());
            files.insert(PathBuf::from(&path), prepared.jpeg.clone());
            paths.insert(digest, path.clone());
            path
        };
        let art = manifest.as_object_mut().unwrap()
            .entry("art".to_owned()).or_insert_with(|| serde_json::json!({}));
        let art = art.as_object_mut().ok_or("El tema no es válido.")?;
        let surfaces = art.entry("surfaces".to_owned()).or_insert_with(|| serde_json::json!({}));
        let surfaces = surfaces.as_object_mut().ok_or("El tema no es válido.")?;
        let layers = surfaces.entry(surface).or_insert_with(|| serde_json::json!([]));
        if !layers.is_array() {
            let previous = std::mem::replace(layers, serde_json::json!([]));
            if !previous.is_null() { layers.as_array_mut().unwrap().push(previous); }
        }
        layers.as_array_mut().unwrap().push(serde_json::json!({
            "image": path, "fit": "cover", "opacity": 1.0, "dim": 0.12
        }));
    }
    // Include fetched image bytes in the id so a changed asset is a distinct import.
    let mut hash = Sha256::new();
    hash.update(bytes);
    for (path, data) in &files { hash.update(path.to_string_lossy().as_bytes()); hash.update(data); }
    let digest = hash.finalize().iter().map(|b| format!("{b:02x}")).collect::<String>();
    if let Some(root) = manifest.as_object_mut() {
        root.insert("id".to_owned(), serde_json::Value::String(format!("local.creator.css-{}", &digest[..24])));
    }
    fetched.source = format!("css-import:{digest}");
    fetched.files.manifest = manifest.to_string();
    fetched.files.files.extend(files);
    fetched.report = check::check(&fetched.files, check::Strictness::Install);
    if let Some(reason) = fetched.report.reason() { return Err(reason.to_string()); }
    Ok(fetched)
}


#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn imports_known_style_values() {
        let css = br##".button { border-radius: 12px; } body { font-size: 16px; }"##;
        let mut manifest = serde_json::json!({});
        apply_native_css_styles(css, &mut manifest);
        assert_eq!(manifest["shape"]["button"]["radius"], 12.0);
        assert_eq!(manifest["type"]["body"]["size"], 16.0);
    }
}
