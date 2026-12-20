from pathlib import Path

def edit(path, old, new):
    p = Path("crates") / path
    s = p.read_text()
    assert s.count(old) == 1, (path, old)
    p.write_text(s.replace(old, new))

service = "yapfast-discord/src/service/"
edit(service+"session.rs", "        // A server on screen, back from an outage or joined again, says", """        // Re-evaluate the active channel after the tracker has applied overwrites.
        if *event == Event::ChannelUpdate
            && let (Some(guild), Some(channel)) = (data["guild_id"].as_str(), data["id"].as_str())
        {
            self.shared.lists.permissions_changed(&self.tracker, &mut self.gateway, guild, channel).await?;
        }
        // A server on screen, back from an outage or joined again, says""")
edit(service+"member_lists.rs", "    /// Whether the list on screen is one Discord doesn't send, so it goes", """    pub(super) async fn permissions_changed(
        &mut self, tracker: &Tracker, gateway: &mut Gateway, guild: &str, channel: &str,
    ) -> Result<()> {
        if self.on_screen.as_deref() != Some(guild)
            || !self.listing.as_ref().is_some_and(|(g,c)| g == guild && c == channel)
        {
            return Ok(());
        }
        let readers = tracker.readers(guild, channel);
        if self.shown.as_ref().is_some_and(|l| l.guild() == guild && l.readers() == readers) {
            return Ok(());
        }
        // A different audience needs a new SYNC, even with a warm cache.
        self.kept.retain(|l| l.guild() != guild || l.readers() != readers);
        self.shown = Some(MemberList::new(guild.to_owned(), channel.to_owned(), readers));
        self.subscribed.remove(guild);
        self.refresh(gateway).await
    }

    /// Whether the list on screen is one Discord doesn't send, so it goes""")
call = "yapfast-iced/src/call/"
edit(call+"mod.rs", "            stage::select_view(app, mode);", """            app.call.full = false;
            if let Some(room) = app.client.state().voice.room.clone() {
                app.call.members_hidden.remove(&room);
            }
            stage::select_view(app, mode);""")
edit(call+"stage/mod.rs", "let next = if mode == CallView::Compact {", "let next = if !mode.follows_stream() {")
h = call+"stage/hybrid.rs"
edit(h, "self != Self::Compact", "matches!(self, Self::Cinema | Self::Fusion)")
edit(h, "view != CallView::Compact", "matches!(view, CallView::Cinema | CallView::Fusion)")
edit(h, "    let mut featured =", """    // Cinema dedicates the right edge to a scrollable cast, keeping the
    // stream at its native aspect. Narrow windows use the strip below.
    if cinema && width >= 720.0 && n > 0 && let Some(main) = focus {
        let side = (span * 0.145).clamp(128.0, 198.0).round();
        let card = (side * 0.58).max(86.0).round();
        let left = span - side - gap;
        let video = left.min(room.max(96.0) * 16.0 / 9.0);
        let vh = (video * 9.0 / 16.0).round();
        let stack = (card + gap) * n as f32 - gap;
        let top = inset.max(((height - stack) * 0.5).round());
        let positions = (0..count).map(|i| {
            if i == main {
                rect((inset + (left-video)*0.5).round(), inset.max(((height-vh)*0.5).round()), video.round(), vh)
            } else {
                let row = i - usize::from(i > main);
                rect((width-inset-side).round(), top + row as f32 * (card+gap), side, card)
            }
        }).collect();
        return (positions, height.max(top + stack + inset).max(inset*2.0 + vh));
    }
    let mut featured =""")
edit(h,"CallView::Compact => (136.0, 230.0, 0.61)", "CallView::Compact => (124.0, 168.0, 0.56)")
edit(h,"        for c in 1..=last {","        for c in (if compact { last } else { 1 })..=last {")
edit(h,"    fn partial_rows_centred_and_large_calls_scroll() {","""    fn cinema_has_a_right_rail_and_compact_has_one_row() {
        let t = boxes(CallView::Cinema,7,Some(2),1497.0,850.0).0;
        assert!(t[0][0] >= t[2][0]+t[2][2] && t[1][1] > t[0][1]);
        let c = boxes(CallView::Compact,7,None,1497.0,850.0).0;
        assert_eq!(c[0][1],c[6][1]);
        let g = boxes(CallView::Glass,7,None,1497.0,850.0).0;
        assert!(g[0][1] < g[6][1]);
    }

    #[test]
    fn partial_rows_centred_and_large_calls_scroll() {""")

# The preview is relative to the list. Keep the actual pointer in window
# coordinates for drop targeting and edge scrolling.
arrange = "yapfast-iced/src/arrange.rs"
edit(arrange, "        let ghost = container(face)\n            .width(sidebar::width(self.cx.layout, self.cx.look.theme) - 48.0)\n            .height(30)",
    """        const PREVIEW_HEIGHT: f32 = 30.0;
        let ghost = container(face)
            .width(sidebar::width(self.cx.layout, self.cx.look.theme) - 48.0)
            .height(PREVIEW_HEIGHT)""")
edit(arrange, "moving.at.y - top + 12.0", "moving.at.y - top - PREVIEW_HEIGHT * 0.5")
edit(arrange, "    /// Who is dragged, just below the pointer so the channel they'd drop\n    /// on stays readable, and how far down the list.",
    "    /// Voice member preview centred vertically on the pointer.")
