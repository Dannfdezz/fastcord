#!/usr/bin/env python3
"""A chosen GIF keeps its animation in the preview the card draws.

Discord takes an animated avatar or banner as a GIF file, and the editor
shows the choice by a still preview decoded once from that file. The card
looked the figure up in `Shown::picked` and asked for its animation, which
a still preview never had, so a GIF chosen in the picker only ever showed
one frame.

The preview is decoded again with the animation kept, at the editor's own
size, so every surface that plays a picked picture has frames to play.
"""

import pathlib

SRC = pathlib.Path("crates/yapfast-core/src/discord_text/own_profile.rs")
s = SRC.read_text(encoding="utf-8")

old = '''    read_shaped(path, largest, preview, "a profile picture")
}
'''
new = '''    let mut picked = read_shaped(path, largest, preview, "a profile picture")?;
    // The preview keeps the GIF's animation, at the editor's size, so the
    // card that shows the choice plays it instead of one of its frames.
    let animated = if picked.mime == "image/gif" {
        crate::chat::decode_picture(&picked.data[..], preview.0, preview.1)
    } else {
        None
    };
    if let Some(animated) = animated {
        picked.preview = Arc::new(animated);
    }
    Ok(picked)
}
'''

assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
SRC.write_text(s, encoding="utf-8")

print("picked gif preview keeps its animation")
