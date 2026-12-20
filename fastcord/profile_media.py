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

# Animated WebP goes as it is, like a GIF, so it keeps moving.
edit(core/'discord_text/own_profile.rs','''    if format == ImageFormat::Gif {
        return Ok(PickedPicture {
            mime: "image/gif",
            data: data.into(),
            preview,
        });
    }''','''    let animated_webp = format == ImageFormat::WebP
        && data.get(8..16) == Some(&b"WEBPVP8X"[..])
        && data.get(20).is_some_and(|flags| flags & 0x02 != 0);
    if format == ImageFormat::Gif || animated_webp {
        return Ok(PickedPicture {
            mime: if animated_webp { "image/webp" } else { "image/gif" },
            data: data.into(),
            preview,
        });
    }''')
