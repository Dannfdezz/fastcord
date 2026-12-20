"""FastCord: the account's own animated avatar moves in the user menu and in
the account card, not only in a profile card under the pointer."""
from pathlib import Path

UI = Path('crates/yapfast-iced/src')


def edit(path, old, new):
    p = Path(path)
    s = p.read_text()
    assert s.count(old) == 1, (str(p), old[:80], s.count(old))
    p.write_text(s.replace(old, new))


# The account card's avatar and the status popover's header ask for the moving
# picture instead of only the still one.
edit(UI / 'account.rs', """        Face::new(account.avatar.as_deref(), &account.name, AVATAR)
            .decoration(decoration, pointed)
""", """        Face::new(account.avatar.as_deref(), &account.name, AVATAR)
            .decoration(decoration, pointed)
            .animate(true)
""")

edit(UI / 'status.rs', """                    crate::pictures::Face::new(account.avatar.as_deref(), &account.name, 80.0)
                        .decoration(state.account_decoration.as_deref(), true)
""", """                    crate::pictures::Face::new(account.avatar.as_deref(), &account.name, 80.0)
                        .decoration(state.account_decoration.as_deref(), true)
                        .animate(true)
""")

# Ask Discord for the moving twin of every profile picture on screen (the
# account's profile included), and for the account avatar itself, so those
# surfaces have the GIF to draw instead of waiting for a pointed row.
edit(UI / 'sync.rs', """        for url in crate::profile::profile_pictures(self.ctx()) {
            want(Some(&url));
        }
""", """        for url in crate::profile::profile_pictures(self.ctx()) {
            want(moving_avatar(Some(url.as_str())).as_deref());
            want(Some(&url));
        }
        want(moving_avatar(self.ctx().account.avatar.as_deref()).as_deref());
""")
