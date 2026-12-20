from pathlib import Path
p=Path('crates/yapfast-iced/src/call/dock.rs')
s=p.read_text()
old='''    // The status, as the signal, opens the connection's details.
    let mut words = column![crate::call::details::link_touch(ctx, head)];'''
new='''    // Refresh from the call's actual latency samples, without inventing a ping.
    if matches!(voice.phase, Phase::Connected | Phase::Reconnecting) {
        let link = voice.link.clone();
        let quality = voice.link_quality;
        let ink = super::signal_ink(theme, quality);
        head = head.push(crate::widgets::live_text(Duration::from_secs(1), move || {
            let ping = link.as_ref().and_then(|link| link.read().pings.last().copied());
            ping.map_or_else(|| "— ms".to_owned(), |value| format!("{value} ms"))
        }).size(12).color(ink));
    }
    // The status, as the signal, opens the connection's details.
    let mut words = column![crate::call::details::link_touch(ctx, head)];'''
assert s.count(old)==1,(p,s.count(old))
p.write_text(s.replace(old,new))
