# Architecture decision records (ADRs)

Each significant decision is a short file: context, decision, alternatives considered and consequences — so that years from now we still know **why**.

- Template: [0000-template.md](0000-template.md). How to write one: the `adr` checklist (`.claude/skills/adr/SKILL.md`).
- Never rewrite an accepted ADR's text. A later change supersedes it, wholly or in part, through a new ADR; amends it through a new ADR, the two naming each other in `Amends:` and `Amended by:` lines; or revises its details, in a dated `Revised:` item that says what changes and why. Each is recorded in the ADR's header and named in its row below. A repository marks only its own ADRs. How: the `adr` checklist, step 6.
- These are the decisions that span repositories or bind every product. A repository's own decisions stay in it.

| # | Decision | Status | Date |
|---|---|---|---|
| [0001](0001-repositories.md) | Repositories: a family of AI products, sharing one platform | Accepted; amended by 0018 | 2026-10-28 |
| [0002](0002-languages.md) | Languages: Vietnamese first, any language added as data | Accepted | 2026-10-28 |
| [0003](0003-compatibility.md) | Compatibility: every device in the field keeps working | Accepted; revised for the app API 1.16: a break may stay minor until an app is released | 2026-10-28 |
| [0004](0004-conventions.md) | Conventions: one way to write identifiers, time, errors and APIs | Accepted; revised for the app API 1.7: its ETags in a change's body | 2026-10-28 |
| [0005](0005-homes.md) | Homes: a device belongs to a home, and people are its members | Accepted | 2026-10-28 |
| [0006](0006-two-channels.md) | The cloud link in two channels: control always on, media only to talk | Accepted; amended by 0026: the app's own room, a Drop In's room with a person and no agent, and no silence ending a Drop In or a conversation in the app | 2026-10-28 |
| [0007](0007-catalogs.md) | Catalogs: Unicode MessageFormat 2, one JSON file per language | Accepted; decisions 3 and 4 amended by 0020: Python's library as published, and isolation set by the output | 2026-10-30 |
| [0008](0008-sign-in.md) | Signing in: the cloud's own accounts, reached with Google or Apple | Accepted; amended by 0011, by 0024: a fresh sign-in and the phone's own lock to link or remove an identity, and the other sessions ended in one call, at once, and by 0025: the phone's own lock to delete the account in the app | 2026-10-31 |
| [0009](0009-people-in-a-home.md) | People in a home: what roles allow, how people join, how a home changes hands | Accepted; revised for the page at `/join`: it opens the app with the app's own link; amended by 0022: the link that the cloud gives, on the house domain, and the app's scheme, by 0025: the phone's own lock in the app to hand a home over or delete it, and by 0026: the owner alone turns a device's Drop In on, with the phone's own lock | 2026-11-03 |
| [0010](0010-patterns.md) | Patterns: regular expressions that every engine reads alike | Accepted | 2026-11-03 |
| [0011](0011-refreshing-again.md) | Refreshing again, after an answer was lost | Accepted | 2026-11-04 |
| [0012](0012-registering-devices.md) | Registering a device into a home: the cloud's challenge, signed by the device, relayed by the app | Accepted; amended by 0013, which settles its open question on names, and by 0015: a device's own leaving | 2026-11-05 |
| [0013](0013-setting-devices-up.md) | Setting a device up: the steps, its name in its home, and a new network | Accepted; revised for the app API 1.7: a renaming's etag in its body; amended by 0021: a device's name follows the rules of every name | 2026-11-12 |
| [0014](0014-json-every-side-can-hold.md) | JSON that every side can hold: I-JSON, no NUL, at most 64 deep | Accepted | 2026-11-12 |
| [0015](0015-factory-reset.md) | A device's factory reset: it leaves its home, then erases itself | Accepted | 2026-11-18 |
| [0016](0016-device-updates.md) | A device's updates: what it reports, and what the app sees | Accepted; decisions 6 and 9 amended by 0017, decision 2 by 0023: `rolled_back` also reports a fallback; revised for the cloud link 3.13: `progress` counted in each state, and a pause back to `waiting`; and for 3.14: no percentage from a refused device that downloads first | 2026-12-01 |
| [0017](0017-update-channels.md) | Update channels: their files, the cloud's notices, and the owner's requests | Accepted; revised for the app API 1.13: its `device_answer_timeout` a limit, and any `5xx` an unknown outcome; and for the cloud link 3.14: no percentage from a refused device that downloads first; amended by 0023: the cloud keeps its owner's choices apart from the device's defaults, and gives them back | 2026-12-02 |
| [0018](0018-development-tooling.md) | Where the whole system's development tooling lives: ai-platform | Accepted | 2026-12-04 |
| [0020](0020-python-messageformat.md) | MessageFormat 2 in Python: the published library, set alike on every side | Accepted; amended by 0021: a module shows a string value without the characters that no name holds; revised for the examples' first date: a date with a time is two placeholders; for an instant: the code gives its time zone, never a message; for a zone's name: a text read in another zone gives it, and ai-cloud's tests hold its strings; and before a Python message with a date: every side's check refuses `:datetime` | 2026-12-11 |
| [0021](0021-values-people-write.md) | Values that people write: the characters they never hold, and how every side shows them | Accepted; revised after #67's second review: CR LF one line break, and the order of the cloud's cleaning; and for the app API 1.15: names trimmed, and a sign-in without a name never fails | 2026-12-16 |
| [0022](0022-hostnames.md) | The house domain's names: a host for each kind of client, the join link and the app's scheme | Accepted; amends 0009: the link that the cloud gives, and the app's scheme; revised after #70's second review: a quotation, and the admin page's OAuth client | 2026-12-17 |
| [0023](0023-a-device-that-lost-its-data.md) | A device that lost its data: its owner's choices back from the cloud, and a fallback reported | Accepted; amends 0016: `rolled_back` also reports a fallback, and 0017: the cloud keeps the owner's choices apart from the device's defaults, and gives them back | 2026-12-18 |
| [0024](0024-changing-how-one-signs-in.md) | Changing how one signs in: a fresh sign-in first, and the other sessions ended in one call | Accepted; amends 0008: a fresh sign-in and the phone's own lock to link or remove an identity, and every other session ended in one call, at once; amended by 0025: the phone's own lock to delete the account or a home, or hand a home over, too | 2026-12-22 |
| [0025](0025-phone-lock-before-deleting-or-handing-over.md) | The phone's own lock before deleting the account or a home, and handing a home over | Accepted; amends 0024, 0008 and 0009: the phone's own lock in the app right before each of the three, as before an identity is linked or removed | 2026-12-22 |
| [0026](0026-voice-conversations-across-the-sides.md) | Voice conversations across the sides: the turns the cloud drops, who judges what is meant for the device, talking from the app, and how a conversation ends | Accepted; amends 0006, 0009, ai-robot's 0018 and ai-cloud's 0003: `turn.speech_end` once the cloud takes a turn, a first turn not meant for the device ends the conversation, the cloud keeps nothing of a dropped turn, and the app talks in a room of its own, and drops in on a device whose own `privacy` class and Drop In setting, which the owner alone turns on, allow it; amended by 0027: a record of each Drop In without anything heard, a muted device refuses one, no `physical` or `privacy` call during one, and `no_person` | 2026-12-22 |
| [0027](0027-drop-in.md) | Drop In: who drops in, what the device plays and shows, what it keeps private, the service's switch and the records | Accepted, delegated; amends 0026. Proposed, and in no protocol: an allow list of people, video, and Do Not Disturb as part of a quiet mode | 2026-12-23 |

## Earlier decisions, in ai-robot

Made before this repository existed, while the robot was the only product. They stay where they were written.

| ai-robot ADR | Decision |
|---|---|
| [0003](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0003-neutral-repo-naming.md) | Repository names; superseded by 0001 here, but for its rule against product names |
| [0007](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0007-cloud-link-transport.md) | The cloud link over a WebSocket; superseded by 0009 |
| [0008](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0008-cloud-link-messages.md) | The cloud link's messages: MCP-shaped capabilities and events; point 3 superseded by 0009; amended by 0001 here: defined here, by 0003 here: the majors that the cloud speaks, and by 0006 here: numbered messages on the control channel |
| [0009](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0009-cloud-link-webrtc.md) | The cloud link over WebRTC, through LiveKit; amended by 0006 here: a room only to talk |
| [0010](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0010-device-identity.md) | A device's identity: a key in a TPM, short-lived tokens |
| [0012](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0012-end-of-speech.md) | The end of the user's speech: the cloud decides; its fallback amended by 0006 here: the device ends a conversation after a silence |
| [0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md) | Updates: whole signed images, announced by the cloud; amended by 0001 here: the channel file's format defined here, and by 0017 here: the publisher holds a release back with its phase |
| [0015](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0015-set-up.md) | Set-up: the app over Bluetooth LE, secured by a code on the screen; amended by 0001 here: defined here, and by 0005 here: a registration into a home |
