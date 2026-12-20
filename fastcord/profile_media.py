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
edit(own,'''    if format == ImageFormat::Gif {
        return Ok(PickedPicture {
            mime: "image/gif",
            data: data.into(),
            preview,
        });
    }''','''    if format == ImageFormat::Gif {
        return Ok(PickedPicture {
            mime: "image/gif",
            data: data.into(),
            preview,
        });
    }
    // As Discord's client does, an animated WebP goes as a GIF: sent as a
    // WebP it would keep only its first frame.
    if format == ImageFormat::WebP
        && let Some(moving) = moving_picture(&data)
    {
        return Ok(PickedPicture {
            mime: "image/gif",
            data: moving.into(),
            preview,
        });
    }''')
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
