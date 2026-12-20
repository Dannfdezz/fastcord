from pathlib import Path
voice = Path('crates/yapfast-core/src/voice.rs')
discord_voice = Path('crates/yapfast-core/src/discord_voice.rs')
def change(path, old, new):
    s = path.read_text()
    assert s.count(old) == 1, (str(path), old[:100], s.count(old))
    path.write_text(s.replace(old, new))
change(voice, 'async fn worker(\n', '''#[cfg(feature = "discord")]
#[derive(Debug)]
pub(crate) struct RetryDiscordVoice;
#[cfg(feature = "discord")]
impl std::fmt::Display for RetryDiscordVoice {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result { f.write_str("Discord connection interrupted") }
}
#[cfg(feature = "discord")]
impl std::error::Error for RetryDiscordVoice {}

async fn worker(
''')
old='''                let result = join(
                    &calls,
                    id,
                    &mut state,
                    &mut commands,
                    &snapshots,
                    remembered.as_deref(),
                )
                .await;'''
new='''                let mut target = id;
                let result = 'attempt: loop {
                    let result = join(
                        &calls,
                        target.clone(),
                        &mut state,
                        &mut commands,
                        &snapshots,
                        remembered.as_deref(),
                    ).await;
                    #[cfg(feature = "discord")]
                    if result.as_ref().err().is_some_and(|error| error.is::<RetryDiscordVoice>()) {
                        use yapfast_discord::service::Status;
                        let Some(discord) = calls.discord.borrow().clone() else { break result; };
                        let mut connection = discord.snapshots();
                        state.phase = Phase::Reconnecting;
                        state.error = None;
                        state.sharing = None;
                        state.watching.clear();
                        state.camera_phase = CameraPhase::Off;
                        snapshots.send_replace(state.clone());
                        loop {
                            let status = connection.borrow().status.clone();
                            match status {
                                Status::Online => break,
                                Status::Stopped { .. } => break 'attempt result,
                                _ => {}
                            }
                            tokio::select! {
                                changed = connection.changed() => if changed.is_err() { break 'attempt result; },
                                command = commands.recv() => match command {
                                    None => return,
                                    Some(Command::Leave) => break 'attempt Ok(()),
                                    Some(Command::Join(next)) => { target = next.clone(); state.room = Some(next); },
                                    Some(Command::Mute(value)) => {
                                        state.muted = value;
                                        state.unmute_on_undeafen = false;
                                        if !value { state.deafened = false; }
                                    },
                                    Some(Command::Deafen(value)) => {
                                        if value {
                                            state.unmute_on_undeafen |= !state.muted;
                                            state.muted = true;
                                            state.deafened = true;
                                        } else {
                                            state.deafened = false;
                                            if std::mem::take(&mut state.unmute_on_undeafen) { state.muted = false; }
                                        }
                                    },
                                    Some(Command::DeafenUnmuted) => { state.unmute_on_undeafen = true; state.muted = true; state.deafened = true; },
                                    Some(Command::Microphone(id)) => state.microphone = Some(id),
                                    Some(Command::Speaker(id)) => state.speaker = Some(id),
                                    _ => {}
                                },
                            }
                            snapshots.send_replace(state.clone());
                        }
                        state.phase = Phase::Joining;
                        snapshots.send_replace(state.clone());
                        continue;
                    }
                    break result;
                };'''
change(voice,old,new)
change(discord_voice, '''                Some(reason) = endings.recv() => {
                    removed_by_server = true;
                        let mut closed = state.clone();
                        closed.disconnected();
                        snapshots.send_replace(closed);
                        sending_sounds.clear();
                    tracing::warn!(%reason, "Discord voice disconnected");
                    bail!("Discord voice disconnected. Join again to reconnect.");
                }''','''                Some(reason) = endings.recv() => {
                    tracing::warn!(%reason, "Discord voice disconnected");
                    let lost = !matches!(discord_states.borrow().status, Status::Online)
                        || matches!(tokio::time::timeout(Duration::from_secs(3), discord_states.wait_for(|snapshot| !matches!(snapshot.status, Status::Online))).await, Ok(Ok(_)));
                    if lost { bail!(crate::voice::RetryDiscordVoice); }
                    removed_by_server = true;
                    let mut closed = state.clone();
                    closed.disconnected();
                    snapshots.send_replace(closed);
                    sending_sounds.clear();
                    bail!("Discord voice disconnected. Join again to reconnect.");
                }''')
change(discord_voice, '''                    if changed.is_err() || discord_states.borrow().status != Status::Online {
                        bail!("Lost the connection to Discord. Join again when it's back.");
                    }''','''                    if changed.is_err() { bail!("Discord connection closed."); }
                    match &discord_states.borrow().status {
                        Status::Online => {},
                        Status::Connecting | Status::Offline(_) => bail!(crate::voice::RetryDiscordVoice),
                        Status::Stopped { .. } => bail!("Lost the connection to Discord. Join again when it's back."),
                    }''')
change(discord_voice, '''    let mut capture: Option<Capture> = None;
    let microphone_thread = discord_audio::MicrophoneThread::default();''','''    let mut capture: Option<Capture> = None;
    let microphone_thread = discord_audio::MicrophoneThread::default();
    hearing.set_deafened(state.deafened);
    if !state.muted && !state.deafened {
        match open_discord_microphone(state, &reverse, &microphone, &track, &microphone_thread) {
            Ok(opened) => capture = Some(opened),
            Err(error) => { state.muted = true; state.error = Some(format!("Could not restore microphone: {error}")); }
        }
    }
    discord.set_self(guild, &channel, state.muted, state.deafened, false);''')
