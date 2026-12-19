"""Convert safe CSS design hints and background art into FastCord's native theme format."""
from pathlib import Path

core = Path("crates/yapfast-core/src")
ui = Path("crates/yapfast-iced/src")

def replace_once(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old, text.count(old))
    path.write_text(text.replace(old, new))

css_path = core / "themes/css_import.rs"
css = css_path.read_text()
marker = "#[cfg(test)]\nmod tests {"
extra = r"""
fn css_url(value: &str, variables: &std::collections::BTreeMap<String, String>, depth: u8) -> Option<String> {
    let value = value.trim();
    if depth > 0 && value.starts_with("var(") {
        let inner = value.strip_prefix("var(")?.split_once(')')?.0;
        let (key, fallback) = inner.split_once(',').unwrap_or((inner, ""));
        return variables.get(key.trim())
            .and_then(|value| css_url(value, variables, depth - 1))
            .or_else(|| css_url(fallback, variables, depth - 1));
    }
    let lower = value.to_ascii_lowercase();
    let start = lower.find("url(")? + 4;
    let tail = value.get(start..)?.trim_start();
    let raw = if let Some(quote @ ('\'' | '"')) = tail.chars().next() {
        let rest = &tail[quote.len_utf8()..];
        rest.split_once(quote)?.0
    } else {
        tail.split_once(')')?.0.trim()
    };
    let raw = raw.trim();
    (!raw.is_empty() && !raw.starts_with("data:")).then(|| raw.to_owned())
}

/// CSS background images that can be represented as native surface art.
pub fn background_images(bytes: &[u8]) -> Vec<(String, String)> {
    let Ok(css) = std::str::from_utf8(bytes) else { return Vec::new() };
    let clean = comments_removed(css);
    let mut variables = std::collections::BTreeMap::new();
    for declaration in clean.split([';', '{', '}']) {
        if let Some((key, value)) = declaration.trim().split_once(':') {
            let key = key.trim();
            if key.starts_with("--") { variables.insert(key.to_owned(), value.trim().to_owned()); }
        }
    }
    let surface = |name: &str| -> &'static str {
        let name = name.to_ascii_lowercase();
        if name.contains("guild") || name.contains("server-list") || name.contains("rail") { "rail" }
        else if name.contains("sidebar") || name.contains("channel-list") { "sidebar" }
        else if name.contains("member") { "members" }
        else if name.contains("composer") || name.contains("textarea") { "composer" }
        else if name.contains("setting") { "settings" }
        else if name.contains("account") { "account" }
        else if name.contains("modal") || name.contains("dialog") { "dialog" }
        else if name.contains("menu") || name.contains("popout") { "menu" }
        else if name.contains("profile") || name.contains("card") { "card" }
        else if name.contains("header") { "header" }
        else if name.contains("embed") { "embed" }
        else if name.contains("call") || name.contains("voice") { "call" }
        else if name.contains("chat") || name.contains("message") { "chat" }
        else if name.starts_with("--") || name.contains("window") || name.contains("app") || name.contains("root") || name.contains("body") { "window" }
        else { "chat" }
    };
    let mut found: Vec<(String, String)> = Vec::new();
    let mut add = |where_: &'static str, value: &str| {
        if let Some(url) = css_url(value, &variables, 8) {
            if found.len() < 12 && !found.iter().any(|(slot, existing)| slot == where_ && existing == &url) {
                found.push((where_.to_owned(), url));
            }
        }
    };
    for (key, value) in &variables {
        let lower = key.to_ascii_lowercase();
        if lower.contains("background") && (lower.contains("image") || value.contains("url(") || value.contains("var(")) {
            add(surface(&lower), value);
        }
    }
    for block in clean.split('}') {
        let Some((selector, declarations)) = block.split_once('{') else { continue };
        let selector = selector.to_ascii_lowercase();
        let target = if selector.contains("guild") || selector.contains("server-list") || selector.contains("rail") { Some("rail") }
            else if selector.contains("sidebar") || selector.contains("channel-list") { Some("sidebar") }
            else if selector.contains("member") { Some("members") }
            else if selector.contains("composer") || selector.contains("textarea") { Some("composer") }
            else if selector.contains("setting") { Some("settings") }
            else if selector.contains("account") { Some("account") }
            else if selector.contains("modal") || selector.contains("dialog") { Some("dialog") }
            else if selector.contains("menu") || selector.contains("popout") { Some("menu") }
            else if selector.contains("profile") || selector.contains("card") { Some("card") }
            else if selector.contains("header") { Some("header") }
            else if selector.contains("embed") { Some("embed") }
            else if selector.contains("call") || selector.contains("voice") { Some("call") }
            else if selector.contains("chat") || selector.contains("message") { Some("chat") }
            else if selector.contains(":root") || selector.contains("body") || selector.contains("appmount") { Some("window") }
            else { None };
        let Some(target) = target else { continue };
        for declaration in declarations.split(';') {
            if let Some((property, value)) = declaration.trim().split_once(':') {
                let property = property.trim().to_ascii_lowercase();
                if property == "background" || property == "background-image" {
                    add(target, value);
                }
            }
        }
    }
    found
}

fn css_radius(value: &str) -> Option<f64> {
    let numbers = value.split(|c: char| !(c.is_ascii_digit() || c == '.'))
        .filter(|part| !part.is_empty())
        .filter_map(|part| part.parse::<f64>().ok());
    let amount = numbers.reduce(f64::max)?;
    if value.contains('%') { Some(if amount >= 50.0 { 999.0 } else { (amount * 2.0).clamp(0.0, 999.0) }) }
    else { Some(amount.clamp(0.0, 999.0)) }
}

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
    for (surface, raw) in images.into_iter().take(12) {
        if !matches!(surface.as_str(), "window" | "rail" | "sidebar" | "chat" | "members" | "account" | "card" | "dialog" | "composer" | "menu" | "actions" | "profile-pane" | "settings" | "embed" | "code" | "row-selected" | "card_over" | "header" | "label" | "footer" | "call" | "toast" | "tooltip" | "picker") { continue; }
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
mod imported_design_tests {
    use super::*;
    #[test]
    fn imports_backgrounds_across_native_fastcord_surfaces_and_style_values() {
        let css = br##":root { --background-image: url('https://i.imgur.com/test.jpg'); }
            .sidebar { background-image: var(--background-image); }
            .guilds { background-image: url('https://i.imgur.com/rail.jpg'); }
            .settings { background-image: url('https://i.imgur.com/settings.jpg'); }
            .profile-card { background-image: url('https://i.imgur.com/card.jpg'); }
            .button { border-radius: 12px; }
            body { font-size: 16px; }"##;
        let images = background_images(css);
        for surface in ["window", "sidebar", "rail", "settings", "card"] {
            assert!(images.iter().any(|(found, url)| found == surface && url.contains("imgur.com")), "missing {surface}");
        }
        let mut manifest = serde_json::json!({});
        apply_native_css_styles(css, &mut manifest);
        assert_eq!(manifest["shape"]["button"]["radius"], 12.0);
        assert_eq!(manifest["type"]["body"]["size"], 16.0);
    }
}
"""
import_marker = "use sha2::{Digest, Sha256};"
parser_marker = "#[cfg(test)]\nmod tests {"
split = extra.index("fn set_shape_radius(")
parser_extra, design_extra = extra[:split], extra[split:]
parser_extra += r"""
#[cfg(test)]
mod imported_background_tests {
    use super::*;
    #[test]
    fn reads_background_images_from_variables_and_surface_rules() {
        let css = br##":root { --background-image: url('https://i.imgur.com/test.jpg'); }
            .sidebar { background-image: var(--background-image); }"##;
        let images = background_images(css);
        assert!(images.iter().any(|(surface, url)| surface == "window" && url.contains("imgur.com")));
        assert!(images.iter().any(|(surface, url)| surface == "sidebar" && url.contains("imgur.com")));
    }
}
"""
assert css.count(parser_marker) == 1
assert css.count(import_marker) == 1
css = css.replace(parser_marker, parser_extra + "\n" + parser_marker)
css = css.replace(import_marker, import_marker + "\n" + design_extra)
css_path.write_text(css)

# Fetch and install only image URLs from known public theme/CDN hosts.
remote_path = ui / "theme_remote.rs"
remote = remote_path.read_text()
helper = r"""
fn css_image_host(url: &reqwest::Url) -> bool {
    url.scheme() == "https" && url.username().is_empty() && url.password().is_none()
        && url.port().is_none() && url.host_str().is_some_and(|host|
            matches!(host, "raw.githubusercontent.com" | "cdn.discordapp.com" | "media.discordapp.net"
                | "i.imgur.com" | "images.unsplash.com" | "cdn.jsdelivr.net" | "i.redd.it" | "pbs.twimg.com")
            || host.ends_with(".github.io"))
}

async fn fetch_css_backgrounds(
    client: &reqwest::Client,
    css: &[u8],
    base: Option<reqwest::Url>,
) -> Vec<(String, Vec<u8>)> {
    let mut images = Vec::new();
    let mut seen = std::collections::BTreeSet::new();
    for (surface, raw) in yapfast_core::themes::css_import::background_images(css) {
        if images.len() >= 12 { break; }
        let Ok(mut url) = reqwest::Url::options().base_url(base.as_ref()).parse(raw.trim()) else { continue };
        url.set_fragment(None);
        if !css_image_host(&url) { continue; }
        let url = url.to_string();
        if !seen.insert(url.clone()) { continue; }
        if let Ok(bytes) = get(client, &url, 2 * 1024 * 1024, None, "No se pudo leer una imagen del tema").await {
            images.push((surface, bytes));
        }
    }
    images
}
"""
anchor = "pub async fn fetch_css(runtime: Arc<BackgroundRuntime>, source: CssSource)"
assert remote.count(anchor) == 1
remote = remote.replace(anchor, helper + "\n" + anchor)
old_redirect = "!css_host(attempt.url())"
assert remote.count(old_redirect) == 1
remote = remote.replace(old_redirect, "!(css_host(attempt.url()) || css_image_host(attempt.url()))")
remote = remote.replace("let (bytes, name) = runtime.spawn(async move {", "let (bytes, name, images) = runtime.spawn(async move {")
old_pair = "let bytes = expanded_css(&client,bytes,reqwest::Url::parse(&url).ok()).await?;\n        Ok::<_, String>((bytes,name))"
new_pair = "let bytes = expanded_css(&client,bytes,reqwest::Url::parse(&url).ok()).await?;\n        let images = fetch_css_backgrounds(&client, &bytes, reqwest::Url::parse(&url).ok()).await;\n        Ok::<_, String>((bytes,name,images))"
assert remote.count(old_pair) == 1
remote = remote.replace(old_pair, new_pair)
remote = remote.replace("css_import::convert_css(&bytes,&name).map(|f| (f, Vec::new()))", "css_import::convert_css_with_images(&bytes,&name,images).map(|f| (f, Vec::new()))")
old_local = "let bytes = runtime.spawn(async move { expanded_css(&css_client()?,bytes,None).await }).await.map_err(|_| STOPPED.to_owned())??;\n        return runtime.spawn_blocking(move || css_import::convert_css(&bytes,&name).map(|f| (f,Vec::new()))).await.map_err(|_| STOPPED.to_owned())?;"
new_local = "let (bytes, images) = runtime.spawn(async move {\n            let client = css_client()?;\n            let bytes = expanded_css(&client, bytes, None).await?;\n            let images = fetch_css_backgrounds(&client, &bytes, None).await;\n            Ok::<_,String>((bytes,images))\n        }).await.map_err(|_| STOPPED.to_owned())??;\n        return runtime.spawn_blocking(move || css_import::convert_css_with_images(&bytes,&name,images).map(|f| (f,Vec::new()))).await.map_err(|_| STOPPED.to_owned())?;"
assert remote.count(old_local) == 1
remote = remote.replace(old_local, new_local)
remote_path.write_text(remote)
