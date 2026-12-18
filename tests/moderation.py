"""Compile the production voice moderation policy and routing in isolation."""
from pathlib import Path
import sys

def source():
    members = Path("crates/yapfast-core/src/application/members.rs").read_text()
    menu = Path("crates/yapfast-iced/src/call/popups/person.rs").read_text()
    a = members.index("    fn server_member_moderation(")
    b = members.index('    #[cfg(feature = "discord")]\n    fn voice_mutes(', a)
    c = menu.index("fn voice_member_action(")
    d = menu.index("/// A row of someone's voice menu", c)
    assert "self.server_member_moderation(room, user, &mut choices);" in members
    assert "voice_member_action(&room, &user, choice)" in menu
    assert "self.state.discord_online" in members
    return """
mod voice_moderation_checks {
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum MenuChoice { Timeout, RemoveTimeout, Kick, Ban, LocalMute }
#[derive(Clone, Copy)]
enum Permission { Moderate, Kick, Ban }
#[derive(Debug, PartialEq, Eq)]
enum PersonAsk { Timeout, Kick, Ban }
#[derive(Debug, PartialEq, Eq)]
enum MemberChange { Timeout { until_ms: Option<u64>, reason: String } }
#[derive(Debug, PartialEq, Eq)]
enum Action {
    AskMember { place: String, user: String, ask: PersonAsk },
    ChangeMember { place: String, user: String, change: MemberChange },
}
struct Application { allowed: u8, admin: bool, timed_out: bool, outranks: bool }
impl Application {
    fn may_moderate(&self, place: &str, user: &str, p: Permission) -> bool {
        assert_eq!(place, "voice-server:room");
        assert_eq!(user, "target");
        self.outranks && self.allowed & (1 << p as u8) != 0
    }
    fn is_admin(&self, _: &str, _: &str) -> bool { self.admin }
    fn timed_out(&self, _: &str, _: &str) -> bool { self.timed_out }
""" + members[a:b] + """
}
""" + menu[c:d] + """
#[test]
fn voice_actions_obey_permissions() {
    use MenuChoice::*;
    let choices = |allowed, admin, timed_out, outranks| {
        let app = Application { allowed, admin, timed_out, outranks };
        let mut rows = vec![];
        app.server_member_moderation("voice-server:room", "target", &mut rows);
        rows
    };
    assert_eq!(choices(7, false, false, true), [Timeout, Kick, Ban]);
    assert_eq!(choices(7, false, true, true), [RemoveTimeout, Kick, Ban]);
    assert_eq!(choices(7, true, false, true), [Kick, Ban]);
    assert!(choices(7, false, false, false).is_empty());
    assert!(choices(0, false, false, true).is_empty());
    assert_eq!(choices(1, false, false, true), [Timeout]);
    assert_eq!(choices(2, false, false, true), [Kick]);
    assert_eq!(choices(4, false, false, true), [Ban]);
}
#[test]
fn voice_actions_keep_clicked_server_and_confirm_destructive_choices() {
    use MenuChoice::*;
    let room = "voice-server:room";
    let user = "target";
    for (choice, ask) in [(Timeout, PersonAsk::Timeout), (Kick, PersonAsk::Kick), (Ban, PersonAsk::Ban)] {
        assert_eq!(voice_member_action(room, user, choice), Some(Action::AskMember {
            place: room.into(), user: user.into(), ask
        }));
    }
    assert_eq!(voice_member_action(room, user, RemoveTimeout), Some(Action::ChangeMember {
        place: room.into(), user: user.into(),
        change: MemberChange::Timeout { until_ms: None, reason: String::new() },
    }));
    assert_eq!(voice_member_action(room, user, LocalMute), None);
}
}
"""

if __name__ == "__main__":
    Path(sys.argv[1]).write_text(source())
