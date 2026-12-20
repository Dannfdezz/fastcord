from pathlib import Path
base = Path('crates')
ui = base/'yapfast-iced/src/profile/editor'
core = base/'yapfast-core/src'
mod = ui/'mod.rs'
def edit(p,old,new):
    s=p.read_text()
    assert s.count(old)==1,(p,old,s.count(old))
    p.write_text(s.replace(old,new))

# Discord serves animated profile assets with several extensions.
edit(core/'chat.rs', '''    let (start, end) = url.split_once(".png?")?;
    let hash = start.rsplit('/').next()?;
    hash.starts_with("a_").then(|| format!("{start}.gif?{end}"))''','''    let (path, suffix) = url.split_at(url.find('?').unwrap_or(url.len()));
    let (start, ext) = path.rsplit_once('.')?;
    let hash = start.rsplit('/').next()?;
    (hash.starts_with("a_") && matches!(ext, "webp" | "png" | "gif" | "jpg" | "jpeg"))
        .then(|| format!("{start}.gif{suffix}"))''')
gifs=core/'application/gifs.rs'
edit(gifs,'pub struct GifPicker {','''pub struct GifPicker {
    pub recent_avatars: Vec<(String, crate::chat::PickedPicture)>,''')
edit(gifs,'    pub(super) fn open_gifs(&mut self) -> Vec<Effect> {\n        if !self.state.can_pick_gifs() {','''    pub(super) fn open_gifs(&mut self) -> Vec<Effect> {
        if !self.state.can_pick_gifs()
            && !(self.state.profile_editor.is_some() && self.state.discord_online && !self.state.preview) {''')
p=core/'application/profile_editor.rs'
edit(p,'        // The save dropped the profile the service kept. The main profile\'s','''        // Only confirmed, global avatar saves. Stay in memory, scoped to this login.
        if sent.saved && server.is_none() && sent.picture_edits == editor.picture_edits
            && let PictureEdit::New(avatar) = &editor.avatar
        {
            let item = avatar.clone();
            if let Some(user) = self.state.discord_user.clone() {
                let recent = &mut self.state.gifs.recent_avatars;
                recent.retain(|(owner, pic)| owner == &user && pic.data != item.data);
                recent.insert(0,(user,item));
                recent.truncate(6);
            }
        }
        // The save dropped the profile the service kept. The main profile's''')
edit(mod,'    Pick(ProfilePicture),','''    Pick(ProfilePicture),
    Media(media::Input),
    Local(ProfilePicture),''')
edit(mod,'pub struct Editor {','''pub struct Editor {
    media: media::Picker,''')
edit(mod,'            made: (0, 0),','''            media: media::Picker::default(),
            made: (0, 0),''')
edit(mod,'            Event::Pick(kind) => {','''            Event::Pick(kind) => {
                editor.pop = None;
                editor.colour_open = false;
                editor.editing = None;
                return editor.media.update(media::Input::Open(kind), cx);
            }
            Event::Media(input) => return editor.media.update(input,cx),
            Event::Local(kind) => {
                editor.media.finish(cx);''')
edit(mod,'        if crate::profile::name_style::escape(self) {','''        if self.media.kind.is_some() {
            return self.media.update(media::Input::Close,cx);
        }
        if crate::profile::name_style::escape(self) {''')
edit(mod,"        // Settings' page leaves the keys with Settings.",'''        self.media.finish(cx);
        // Settings' page leaves the keys with Settings.''')
edit(mod,'        editor.sync(state, core, link);','''        editor.sync(state, core, link);
        editor.media.sync(cx);''')
edit(mod,"    let card_width = editor_card_width(ctx, reveal, main);",'''    if let Some(panel) = editor.media.panel(ctx, core) {
        return Some(opaque(container(panel).center(Length::Fill)).into());
    }
    let card_width = editor_card_width(ctx, reveal, main);''')
edit(ui/'page.rs','    let ready = page.ready;','''    if let Some(panel) = editor.media.panel(ctx, core) { return Some(panel); }
    let ready = page.ready;''')
mod.write_text(mod.read_text().rstrip()+'\n\n'+Path(__file__).with_name('profile_media.rs').read_text())

# Discord keeps an avatar or a banner moving only as a GIF: an animated WebP
# it stores as its first frame. Turn one into a GIF so the motion survives.
own = core/'discord_text/own_profile.rs'
edit(own,'''    }
    drop(data);
    // A picture with transparency stays a PNG; a photo goes as a JPEG,''','''    }
    // As Discord's client does, an animated WebP goes as a GIF: sent as a
    // WebP it would keep only its first frame.
    if format == ImageFormat::WebP
        && let Some(moving) = moving_picture(&data)
    {
        let preview = crate::chat::decode_picture(&moving, preview.width, preview.height)
            .map(Arc::new).unwrap_or(preview);
        return Ok(PickedPicture {
            mime: "image/gif",
            data: moving.into(),
            preview,
        });
    }
    drop(data);
    // A picture with transparency stays a PNG; a photo goes as a JPEG,''')
own.write_text(own.read_text().rstrip()+'\n\n'+r'''/// `data` as an animated GIF when it's an animated WebP: Discord keeps an
/// avatar or a banner moving only as a GIF, and stores an animated WebP as
/// its first frame. `None` when it's still, too long or too large.
fn moving_picture(data: &[u8]) -> Option<Vec<u8>> {
    use image::{AnimationDecoder, ImageDecoder};
    const MAX_FRAMES: u32 = 300;
    const MAX_SIDE: u32 = 4096;
    const MAX_BYTES: usize = 8 * 1024 * 1024;
    let mut webp = image::codecs::webp::WebPDecoder::new(std::io::Cursor::new(data)).ok()?;
    if !webp.has_animation() {
        return None;
    }
    let (width, height) = webp.dimensions();
    if width > MAX_SIDE || height > MAX_SIDE {
        return None;
    }
    let mut limits = image::Limits::default();
    limits.max_image_width = Some(MAX_SIDE);
    limits.max_image_height = Some(MAX_SIDE);
    limits.max_alloc = Some(256 * 1024 * 1024);
    webp.set_limits(limits).ok()?;
    let mut gif = Vec::new();
    let mut frames = 0;
    {
        use image::codecs::gif::{GifEncoder, Repeat};
        let mut encoder = GifEncoder::new(&mut gif);
        encoder.set_repeat(Repeat::Infinite).ok()?;
        for frame in webp.into_frames() {
            frames += 1;
            // A tiny file can claim a huge or endless animation.
            if frames > MAX_FRAMES
                || u64::from(frames) * u64::from(width) * u64::from(height) > 32_000_000
            {
                return None;
            }
            encoder.encode_frame(frame.ok()?).ok()?;
        }
    }
    (frames > 1 && gif.len() <= MAX_BYTES).then_some(gif)
}
''')

# Discord asks for an animated avatar as WebP with `animated=true`: a GIF is
# not there for every animated upload, and the ones that are can come without
# their frames. Avatars and their large view ask for the WebP; icons and
# banners keep their GIF.
iced = base/'yapfast-iced/src'
looks = iced/'looks.rs'
edit(looks, '''/// The address of a Nitro avatar's GIF: Discord serves an avatar whose hash
/// starts with `a_` as a GIF beside its PNG, a person's own or one they set
/// for a server. None for any other picture, a still avatar's included.
pub fn moving_avatar(url: &str) -> Option<String> {
    url.contains("/avatars/")
        .then(|| yapfast_core::chat::moving_banner(url))
        .flatten()
}''','''/// The address of a Nitro avatar's animated picture: Discord serves an avatar
/// whose hash starts with `a_` as an animated WebP beside its PNG, a person's
/// own or one they set for a server, and asks for it with `animated=true`
/// because a GIF isn't there for every one of them. None for any other
/// picture, a still avatar's included.
pub fn moving_avatar(url: &str) -> Option<String> {
    if !url.contains("/avatars/") {
        return None;
    }
    let (path, suffix) = url.split_at(url.find('?').unwrap_or(url.len()));
    let (start, extension) = path.rsplit_once('.')?;
    let hash = start.rsplit('/').next()?;
    if !hash.starts_with("a_") {
        return None;
    }
    if !matches!(
        extension.to_ascii_lowercase().as_str(),
        "png" | "jpg" | "jpeg" | "webp" | "gif"
    ) {
        return None;
    }
    let mut animated = format!("{start}.webp{suffix}");
    animated.push(if suffix.is_empty() { '?' } else { '&' });
    animated.push_str("animated=true");
    Some(animated)
}''')
edit(looks, '''    /// A Nitro avatar's GIF is at its PNG's address, for a person's own
    /// avatar or a server's; a still avatar, a banner or a server icon has
    /// none.''','''    /// A Nitro avatar's animated WebP sits beside its PNG, asked for with
    /// `animated=true`, for a person's own avatar or a server's; a still
    /// avatar, a banner or a server icon has none.''')
edit(looks, '            Some(format!("{cdn}/avatars/5/a_abc.gif?size=128"))',
          '            Some(format!("{cdn}/avatars/5/a_abc.webp?size=128&animated=true"))')
edit(looks, '            Some(format!("{cdn}/guilds/1/users/5/avatars/a_abc.gif?size=128"))',
          '            Some(format!(\n                "{cdn}/guilds/1/users/5/avatars/a_abc.webp?size=128&animated=true"\n            ))')
viewer = iced/'image_viewer.rs'
edit(viewer, '    let image = chat::moving_banner(&large).unwrap_or(large);','''    let image = match crate::looks::moving_avatar(&large) {
        Some(animated) => animated,
        None => chat::moving_banner(&large).unwrap_or(large),
    };''')

# An avatar opens small, so it sits inside the window instead of filling it;
# its picture is still fetched at 512 px, so zooming keeps it sharp.
edit(viewer, '''            let natural = if avatar.url.ends_with(chat::VIEW_AVATAR) {
                Size::new(chat::VIEW_AVATAR_SIDE as f32, chat::VIEW_AVATAR_SIDE as f32)''','''            let natural = if avatar.url.ends_with(chat::VIEW_AVATAR) {
                Size::new(256.0, 256.0)''')

# Try the animated WebP used for avatars in the account banner too, then GIF.
status = iced/'status.rs'
edit(status, '''        let animated = profile.and_then(|p| p.banner.as_deref())
            .filter(|_| background)
            .and_then(yapfast_core::chat::moving_banner)
            .and_then(|url| self.cx.moving_profile_gif(&url, size, iced::Rectangle::with_size(size), true));''', '''        let source = profile.and_then(|p| p.banner.as_deref()).filter(|_| background);
        let at = iced::Rectangle::with_size(size);
        let animated = source.and_then(crate::looks::moving_account_banner)
            .and_then(|url| self.cx.moving_profile_gif(&url, size, at, true))
            .or_else(|| source.and_then(yapfast_core::chat::moving_banner)
                .and_then(|url| self.cx.moving_profile_gif(&url, size, at, true)));''')
profile = iced/'profile/mod.rs'
edit(profile, '''        if ctx.plays && !ctx.layout.reduced_motion() {
            urls.extend(cosmetics.background(profile.banner.as_deref()).and_then(chat::moving_banner));''', '''        if ctx.plays && !ctx.layout.reduced_motion() {
            urls.extend(cosmetics.background(profile.banner.as_deref()).and_then(crate::looks::moving_account_banner));
            urls.extend(cosmetics.background(profile.banner.as_deref()).and_then(chat::moving_banner));''')
with looks.open('a') as f:
    f.write(r'''

/// The animated WebP of an account banner, if Discord marks it animated.
pub fn moving_account_banner(url: &str) -> Option<String> {
    if !url.contains("/banners/") { return None; }
    let (path, suffix) = url.split_at(url.find('?').unwrap_or(url.len()));
    let (start, extension) = path.rsplit_once('.')?;
    if !start.rsplit('/').next()?.starts_with("a_") ||
       !matches!(extension, "png" | "webp" | "gif" | "jpg" | "jpeg") { return None; }
    let separator = if suffix.is_empty() { '?' } else { '&' };
    Some(format!("{start}.webp{suffix}{separator}animated=true"))
}
#[cfg(test)]
#[test]
fn account_banner_webp_address() {
    assert_eq!(moving_account_banner("https://cdn.discordapp.com/banners/1/a_hash.png?size=600").as_deref(),
        Some("https://cdn.discordapp.com/banners/1/a_hash.webp?size=600&animated=true"));
    assert_eq!(moving_account_banner("https://cdn.discordapp.com/banners/1/still.png"), None);
}
''')
