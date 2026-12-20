//! Native first-start theme provisioning and a nonblocking Diamond Glass splash.
use std::{path::Path, collections::BTreeMap, sync::atomic::{AtomicU8, Ordering}};
use yapfast_core::themes::{check::{Files, Strictness}, install::{Fetched, Themes}};
mod assets { include!("aurora_assets.rs"); }
static PROGRESS: AtomicU8 = AtomicU8::new(12);

pub fn progress(value: u8) {
    PROGRESS.store(value, Ordering::Release);
}
fn pack_files(manifest: &str, image: &[u8]) -> Files {
    Files {
        manifest: manifest.to_owned(),
        files: BTreeMap::from([(std::path::PathBuf::from("atmosphere.png"),image.to_vec())]),
        licence: None,
    }
}
pub fn validate() -> anyhow::Result<()> {
    let mut errors = Vec::new();
    for (id, manifest, image, splash) in assets::PACKS {
        let report = yapfast_core::themes::check::check(&pack_files(manifest,image), Strictness::Install);
        if let Some(reason) = report.reason() { errors.push(format!("Aurora {id}: {reason}")); }
        if splash.len() != 275*305*4 { errors.push(format!("Aurora {id}: invalid splash")); }
    }
    // Exercise the same package and persistence path used by the compact editor.
    use yapfast_core::themes::creator::{self, Background, Spec};
    for dark in [true, false] {
        let spec = Spec {
            background: if dark { Background::Dark } else { Background::Light },
            gradient_colours: vec![0xe9b0ef, 0x000000, 0xff00cc],
            gradient_positions: vec![12, 47, 90],
            gradient_angle: 145,
            gradient_intensity: 100,
            ..Spec::default()
        };
        let manifest = creator::manifest(&spec, "Prueba", "gradient-check", &creator::derive(&spec));
        let parsed: serde_json::Value = serde_json::from_str(&manifest)?;
        let stage = parsed.get("variants").and_then(|variants| variants.get(if dark { "dark" } else { "light" })).and_then(|variant| variant.get("colours")).and_then(|colours| colours.get("stage")).and_then(|value| value.as_str()).unwrap_or_default();
        if !stage.starts_with("linear(") || !stage.contains("47%") {
            errors.push("El degradado no llega al fondo de la llamada".into());
        }
        let files = Files { manifest, files: BTreeMap::new(), licence: None };
        let report = yapfast_core::themes::check::check(&files, Strictness::Install);
        if let Some(reason) = report.reason() {
            errors.push(format!("Editor {}: {reason}", if dark { "oscuro" } else { "claro" }));
        }
        let restored = serde_json::to_string(&spec).ok()
            .and_then(|json| serde_json::from_str::<Spec>(&json).ok());
        if !restored.is_some_and(|saved| saved.gradient_colours == spec.gradient_colours
            && saved.gradient_positions == spec.gradient_positions
            && saved.gradient_angle == spec.gradient_angle
            && saved.gradient_intensity == spec.gradient_intensity)
        {
            errors.push("No se pudieron conservar los controles del degradado".into());
        }
    }
    if serde_json::from_str::<Spec>("{}").is_err() {
        errors.push("Los temas personalizados anteriores no se pudieron leer".into());
    }
    if !errors.is_empty() {
        let details = errors.join("\n");
        let _ = std::fs::write(std::env::temp_dir().join("fastcord-theme-validation.txt"), &details);
        anyhow::bail!("{details}");
    }
    Ok(())
}
pub fn install(root: &Path) -> anyhow::Result<()> {
    let marker = root.join(".fastcord-photo-themes-v2");
    if marker.is_file() { return Ok(()); }
    std::fs::create_dir_all(root)?;
    let store = Themes::open(root);
    let entries = store.entries()?;
    for (id, manifest, image, _) in assets::PACKS {
        let key = format!("com.fastcord.aurora.{id}");
        if entries.get(&key).is_some_and(|entry| entry.source != "builtin:fastcord-aurora" || entry.path != *id) { continue; }
        let files = pack_files(manifest,image);
        let report = yapfast_core::themes::check::check(&files,Strictness::Install);
        if let Some(reason) = report.reason() { anyhow::bail!("Aurora {id}: {reason}"); }
        let fetched = Fetched {
            source: "builtin:fastcord-aurora".into(), path: id.to_string(),
            reference: "photo-gradient-v2".into(), rev: String::new(),
            files, report, listed:false
        };
        store.install(&fetched)?;
    }
    // Remove only the ten shipped Aurora themes, preserving user imports.
    let old = ["amethyst","ocean","crimson","diamond","sunset","obsidian",
        "rose-gold","v4-neon-city","v4-frozen-forest","v4-red-eclipse",
        "mint","peach","pastel-sky","lemon","rose-sand","pink-lavender","ice-mint","cream",
        "copper-violet","prism","forest","midnight-violet","terracotta","dusk","evergreen",
        "teal-magenta","ember","aurora-sea","bronze","deep-blue","sunset-promo"];
    let layout_path = root.join("layout.json");
    if let Ok(data) = std::fs::read(&layout_path)
        && let Ok(mut layout) = serde_json::from_slice::<serde_json::Value>(&data)
        && let Some(name) = layout.get("theme").and_then(|v| v.as_str())
        && let Some(id) = name.strip_prefix("installed:com.fastcord.aurora.")
        && old.contains(&id)
        && entries.get(&format!("com.fastcord.aurora.{id}"))
            .is_some_and(|entry| entry.source == "builtin:fastcord-aurora")
    {
        layout["theme"] = serde_json::Value::String("installed:com.fastcord.aurora.neon-nights".into());
        std::fs::write(&layout_path, serde_json::to_vec_pretty(&layout)?)?;
    }
    for id in old {
        let key = format!("com.fastcord.aurora.{id}");
        if entries.get(&key).is_some_and(|entry| entry.source == "builtin:fastcord-aurora") {
            store.uninstall(&key)?;
        }
    }
    // No overwrite of an existing theme choice or any user configuration.
    let layout = root.join("layout.json");
    match std::fs::OpenOptions::new().create_new(true).write(true).open(layout) {
        Ok(mut f) => {
            use std::io::Write;
            f.write_all(br#"{"theme":"installed:com.fastcord.aurora.neon-nights","first_version":"4.0.2","fastcord_auto_install":true,"liquid_ui":1}"#)?;
        }
        Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => {}
        Err(e) => return Err(e.into())
    }
    std::fs::write(marker,b"1")?;
    Ok(())
}

pub struct Splash(std::sync::Arc<std::sync::atomic::AtomicBool>);
impl Drop for Splash {
    fn drop(&mut self) { self.0.store(true,Ordering::Release); }
}
pub fn start(root: &Path, visible: bool) -> Splash {
    let stop = std::sync::Arc::new(std::sync::atomic::AtomicBool::new(false));
    #[cfg(windows)]
    if visible {
        let theme = std::fs::read(root.join("layout.json")).ok()
            .and_then(|d| serde_json::from_slice::<serde_json::Value>(&d).ok())
            .and_then(|d| d["theme"].as_str().map(str::to_owned));
        let image = assets::PACKS.iter().find(|(id,_,_,_)|
            theme.as_deref().is_some_and(|t| t == format!("installed:com.fastcord.aurora.{id}")))
            .unwrap_or(&assets::PACKS[0]).3;
        let quit = stop.clone();
        let _ = std::thread::Builder::new().name("aurora-diamond".into())
            .spawn(move || native::show(quit,image));
    }
    #[cfg(not(windows))]
    let _ = (root, visible);
    Splash(stop)
}

#[cfg(windows)]
mod native {
    use super::*;
    use std::{ffi::c_void, ptr::null_mut, sync::{Arc, atomic::AtomicBool}, time::{Duration,Instant}};
    use windows_sys::Win32::{
        Foundation::{HWND, LPARAM, LRESULT, RECT, WPARAM},
        Graphics::Gdi::*,
        System::LibraryLoader::GetModuleHandleW,
        UI::WindowsAndMessaging::*,
    };
    unsafe extern "system" fn proc(hwnd: HWND,msg: u32,w: WPARAM,l: LPARAM)->LRESULT {
        unsafe { DefWindowProcW(hwnd,msg,w,l) }
    }
    pub fn show(stop: Arc<AtomicBool>, image: &'static [u8]) {
        // SAFETY: all handles are owned by this thread; image bytes are static.
        unsafe {
            let class: Vec<u16>="FastCordAuroraDiamond".encode_utf16().chain([0]).collect();
            let title: Vec<u16>="FastCord Aurora".encode_utf16().chain([0]).collect();
            let instance=GetModuleHandleW(std::ptr::null());
            let mut wc: WNDCLASSW=std::mem::zeroed();
            wc.lpfnWndProc=Some(proc);
            wc.hInstance=instance;
            wc.lpszClassName=class.as_ptr();
            if RegisterClassW(&wc)==0 { return; }
            let w=275; let h=305;
            let x=(GetSystemMetrics(SM_CXSCREEN)-w)/2;
            let y=(GetSystemMetrics(SM_CYSCREEN)-h)/2;
            let hwnd=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_NOACTIVATE|WS_EX_TOPMOST,
                class.as_ptr(),title.as_ptr(),WS_POPUP,x,y,w,h,null_mut(),null_mut(),instance,std::ptr::null());
            if hwnd.is_null() { return; }
            let region=CreateRoundRectRgn(0,0,w+1,h+1,36,36);
            if !region.is_null() && SetWindowRgn(hwnd,region,1)==0 { DeleteObject(region); }
            ShowWindow(hwnd,SW_SHOWNOACTIVATE);
            let mut info:BITMAPINFO=std::mem::zeroed();
            info.bmiHeader.biSize=std::mem::size_of::<BITMAPINFOHEADER>() as u32;
            info.bmiHeader.biWidth=w; info.bmiHeader.biHeight=-h;
            info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;
            info.bmiHeader.biCompression=BI_RGB;
            let mut msg:MSG=std::mem::zeroed();
            let began=Instant::now();
            let mut last=0;
            let mut shown=0_u8;
            while !stop.load(Ordering::Acquire) && (!yapfast_core::startup::aurora_is_open() || began.elapsed()<Duration::from_millis(950)) &&
                began.elapsed()<Duration::from_secs(30) {
                let mut repaint=false;
                while PeekMessageW(&mut msg,null_mut(),0,0,PM_REMOVE)!=0 {
                    repaint |= msg.message==WM_PAINT;
                    TranslateMessage(&msg); DispatchMessageW(&msg);
                }
                let p=if yapfast_core::startup::aurora_is_open() {100} else {PROGRESS.load(Ordering::Acquire)};
                shown=shown.saturating_add(2).min(p);
                let p=shown;
                if repaint || p!=last {
                    last=p;
                    let dc=GetDC(hwnd);
                    if !dc.is_null() {
                        StretchDIBits(dc,0,0,w,h,0,0,w,h,image.as_ptr() as *const c_void,
                            &info,DIB_RGB_COLORS,SRCCOPY);
                        let brush=CreateSolidBrush(0x00f6d5aa);
                        let rect=RECT{left:36,top:248,right:36+(203*i32::from(p)/100),bottom:251};
                        FillRect(dc,&rect,brush);DeleteObject(brush);
                        let glint=CreateSolidBrush(0x00fff7ef);
                        let tip=RECT{left:(rect.right-5).max(36),..rect};
                        FillRect(dc,&tip,glint);DeleteObject(glint);
                        ReleaseDC(hwnd,dc);
                    }
                }
                std::thread::sleep(Duration::from_millis(16));
            }
            DestroyWindow(hwnd);
            UnregisterClassW(class.as_ptr(),instance);
        }
    }
}

