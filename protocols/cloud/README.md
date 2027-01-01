# Cloud link — device ⇄ ai-cloud

The link between a device of the project and `ai-cloud`. A robot is the first kind of device. Each device declares what it can do, and the cloud drives only that ([ADR-0001](../../docs/decisions/0001-repositories.md), decision 5).

The device's core AI runs in the cloud. The device listens, plays, shows and acts, and keeps everything safe. This link carries:
- the session: what the device is and can do, the cloud's calls, and the device's events;
- conversations: opened on the session, with their audio in a LiveKit room of their own.

Version **3.19**:
- It builds on:
  - [ADR-0006](../../docs/decisions/0006-two-channels.md): a control channel always on, and media only to talk;
  - [ADR-0015](../../docs/decisions/0015-factory-reset.md): a device that leaves its home before its factory reset;
  - [ADR-0016](../../docs/decisions/0016-device-updates.md): a device's updates, which it reports, and the versions that the cloud requires;
  - [ADR-0017](../../docs/decisions/0017-update-channels.md): the update channels, the cloud's notices of their releases, and the owner's requests;
  - [ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), decision 1, and [ADR-0036](../../docs/decisions/0036-a-turn-that-waits-and-a-room-that-closes.md): how a turn closes, what counts as silence, and a room that the cloud closes;
  - ADR-0026, decision 5, and [ADR-0027](../../docs/decisions/0027-drop-in.md): a person of the home who drops in on a device, as on Alexa;
  - [ADR-0029](../../docs/decisions/0029-opening-set-up-again.md): set-up that the home's owner or a member asks a device to open, from the app, so that it can be given another network;
  - [ADR-0023](../../docs/decisions/0023-a-device-that-lost-its-data.md): a device that lost its data, which gets its owner's choices back from the cloud, and a fallback, which it reports;
  - [ADR-0032](../../docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md): a device that lost its data, held until a person of its home sets it up again or confirms it, as the phones serve no one but their owner;
  - [ADR-0002](../../docs/decisions/0002-languages.md), [ADR-0003](../../docs/decisions/0003-compatibility.md) and [ADR-0004](../../docs/decisions/0004-conventions.md): languages, compatibility and conventions;
  - [ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md): JSON that every side can hold;
  - ai-robot's [ADR-0008](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0008-cloud-link-messages.md) (typed JSON messages, and MCP for capabilities), [ADR-0009](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0009-cloud-link-webrtc.md) (WebRTC through LiveKit, now for conversations only), [ADR-0010](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0010-device-identity.md) (the device's identity) and [ADR-0012](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0012-end-of-speech.md) (the cloud ends the user's speech).
- It meets the [requirements](requirements.md), whose identifiers (SES-2, PRIV-1…) it cites.
- [`schema.json`](schema.json) defines every message, in JSON Schema 2020-12, and [`examples/`](examples/) holds whole exchanges.

**Version notes:**
- **3.19** writes down how the turns of a conversation close, by [ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), and settles what that ADR left open ([Turns and responses](#turns-and-responses), [ADR-0036](../../docs/decisions/0036-a-turn-that-waits-and-a-room-that-closes.md)): a turn in which the cloud waits for the user to go on is dropped after `input_wait`, `unfinished`, so that none stays open with nobody speaking; and what counts as silence for `idle` ([Ending](#ending)). It also has a device take a room that the cloud closed for an end whose reason is on its way, not for a loss ([The room](#the-room)): it waits `end_timeout` for the `conversation.end`. And the first wait of the backoff is up to `reconnect_first`, whatever came before it ([Staying connected](#staying-connected)). No message changes shape. A 3.18 device reads every 3.19 message: `unfinished` is one more `reason` of `turn.cancel`, whose reasons change nothing that a device does.
- **3.18** says what the cloud takes from a `hello` that resumes a session of an older version: none of a field that a `device.changed` of the session cannot carry, `update` before 3.8, `drop_in` before 3.15 and `setup` before 3.16, since nothing in the session could correct it; and it ends such a session once quiet, with `bye` `newer_version`, so that the device opens one of the newer version, counting from the device's first `ping` on the resumed connection, which now follows all that the device sends again and its `device.changed` ([`hello`](#hello), [Resuming a session](#resuming-a-session), [ADR-0035](../../docs/decisions/0035-fields-a-resumed-session-cannot-carry.md)). The cloud also gives back no Drop In setting, in a session of any version: a device that loses its data starts from off, since a turn-off on the device, made offline or in a session of before 3.15, may never have reached the cloud (PRIV-1, [Drop In](#drop-in)). One new reason of `bye`, which a device of 3.17 handles as any other, connecting again for a new session; a device of 3.17 that sends again before it pings, as ai-robot does, and pings before its `device.changed`, loses only that correction to the `bye`, which its new session's `hello` restates, while one whose pings run beside what it sends again can lose some of that too; and a device of 3.17 gets no `drop_in` in `choices` from a cloud of 3.18.
- **3.17** holds a device that no longer keeps what the set-up that bound it gave it, as the phones serve no one until their owner lets them ([Held for its home](#held-for-its-home), [ADR-0032](../../docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md)). Each assertion names, in `registration`, the registration that the device signed last. The token endpoint gives a token only to a device that names the one that bound it into its home, or that a person of that home has set up again or confirmed since, and otherwise answers `400` `authorization_pending`, as RFC 8628's token endpoint answers a device whose person has not acted yet: the device then asks again in a band, and serves no one meanwhile. A cloud of 3.16 ignores the claim, as JWT has it for a claim not understood ([RFC 7519](https://www.rfc-editor.org/rfc/rfc7519), §4). A device of 3.16 names none, and the cloud takes its assertions as before, as long as it has never named one. A binding that a cloud of 3.16 made has no registration recorded, and is never held.
- **3.16** lets the home's owner or one of its members ask a device, from the app, to open set-up, so that it can be given another network, as Matter's administrator opens a commissioning window ([Opening set-up](#opening-set-up), [ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)): the cloud's `setup.open`, and the device's `setup`, whether set-up is open on it, in its `hello` and its `device.changed`. A 3.15 side reads every 3.16 message: a cloud of 3.15 ignores `setup` in a `hello`, and a device of 3.16 sends it in no `device.changed` of a session of 3.15.
- **3.15** lets a person of the home drop in on a device, as on Alexa ([Drop In](#drop-in), [ADR-0027](../../docs/decisions/0027-drop-in.md)): the cloud opens a conversation whose `drop_in` names the person, in a room where the device hears and is heard by that person alone, with no agent, behind its `privacy` class, its own Drop In setting and its mute. The device reports that setting in `drop_in`, which its own settings turn off and never on, the cloud relays a change made in the app with `drop_in.configure`, and gives it back after a loss of data in `choices`, as it does the update choices. A Drop In ends with two new reasons, `not_allowed` and `no_person`, and the device refuses the `physical` and `privacy` calls while one lasts. Only a device that sends `drop_in` takes one, and only in a session of 3.15 or later, so a side of 3.14 meets no change.
- **3.14** keeps a device's `hello` as every cloud of its major reads it, as a minor version must: the `hello` comes before the session's version is agreed, and a cloud of an earlier minor reads it by its own, so a field whose meaning a later minor changed keeps there the meaning of the minors before ([`hello`](#hello)). `progress` is the one such field. A device's `hello` carries it only as every version since 3.8 reads it, with `installing`, from a device that does not download its update first. One that downloads first sends none there, and, in a session of 3.13 or later, reports its progress in a `device.changed` once it has read the cloud's `hello` ([Updates](#updates)). A device of 3.13 sends it in its `hello` as 3.13 counts it, from 0 in each state, which a cloud of 3.12 reads as how far the install is until the device next reports its `update`. 3.14 also says that `progress` comes with `downloading` and `installing` only, the states that it measures, in a session of 3.13 or later, and when a device's `bye` says `updating`: as it restarts for an update, once its `update` has said so, as [`update.json`](examples/update.json) has shown since 3.8 ([`bye`](#bye)). A cloud of 3.13 meets a device of 3.14 as one of 3.13 whose `hello` leaves `progress` out.
- **3.13** fits a device that downloads its update whole before it installs it, as the robot now does ([ai-robot ADR-0029](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0029-download-then-install.md)), where 3.12 had the robot stream it and go straight to `installing`. `progress` counts each state from 0 to 100, where it counted the install, since such a device cannot weigh a download against a write, and it comes at most 101 times each time the install enters a state. An install goes back to `waiting`, with its `waiting_for`, when the device pauses it: from `downloading`, when the device leaves the state that it judges safe, and from `installing`, once, when a restart stops a write that it cannot pause. Back there, it is an install that waits, which its owner can cancel or replace ([Updates](#updates)). Nothing new goes on the wire. In a session below 3.13, a device follows 3.12's text: `progress` is how far the install is, at most 101 times an install, pauses included, and a device that cannot tell, such as one that downloads first, sends none. A pause there is a wait as 3.12 has it, and a cloud of 3.12 keeps it as the latest `update`, whatever its state.
- **3.12** gives a device that lost its data its owner's update choices back. Each report of `update` names in `defaults` the choices that the device holds only as its defaults, and the cloud keeps, for each choice, what the device last reported without naming it, which its `hello` gives back, in `choices`, to a device whose `hello` names it ([A device that lost its data](#a-device-that-lost-its-data), [ADR-0023](../../docs/decisions/0023-a-device-that-lost-its-data.md)). Until it has read a cloud's `hello`, or a time that its own configuration sets has passed, a device that holds a default chooses no install by itself. A report of a session below 3.12 names nothing, so each of its choices is the owner's, as in 3.11, but for a device's `hello` of 3.12, which comes before the session's version is agreed. `rolled_back` also reports a fallback: a version that stopped starting after the device had committed it ([Updates](#updates)). A device of 3.11 gets no `choices`, a cloud of 3.11 keeps none and ends a device's wait with its `hello`, and a cloud or an app of before shows a fallback as a failure, as it shows any `rolled_back`.
- **3.11** has only the device send WebSocket's Pings: the cloud sends neither Pings nor unsolicited Pongs, and answers the device's, as only an MQTT client sends PINGREQ ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.12), so that no device counts them. The cloud lets a device's through at once up to what two `ping_interval`s hold back, each rounded up, and one more, 41 at the starting point, or more ([Frames](#messages)). 3.4 to 3.10 had each side let twice `ping_interval` through, 40. That was one short of what a device's stall holds back at the starting point, and two at an interval whose fraction is above 0 and at most a half, such as 3.25 s, and a device that counted the cloud's Pings could meet more after a stall that its connection survived, since the cloud times no round trip, and close with 1008, which ends the session. A device sends its Pings only from when it reads the cloud's `hello`, and only while it times its `ping`s. The device times its `ping`s, and the cloud the silence, from the `hello`s, and the cloud waits its `hello_timeout` longer for the first message after them ([Staying connected](#staying-connected)). 3.11 narrows only what each side sends, and widens what the cloud lets through and waits for, so a side of 3.10 meets it as before; a cloud of 3.10 or before still lets 40 through.
- **3.10** settles what a connection that stops carrying anything does to a session, which 3.9 left open ([Resuming a session](#resuming-a-session)). The device sees such a loss first: the cloud waits three intervals of silence, not two, and the device, which sees it within two intervals of the last message that reached the cloud, has one more to connect again ([Staying connected](#staying-connected)). A side that gives a connection up waits for nothing on it, WebSocket's closing handshake included, and of a device's closes, the cloud reads only 1002, 1007, 1008 and 1009 as the end of its session, as before, 1000 and 1001 not. While a device knows that its connection is down, until it sends its next `hello`, it sends no `conversation.end`: a conversation that ends then, as when `idle` passes, ends on the device only, its next `hello` names none, and the cloud then ends the conversation that it still holds, without a message ([`hello`](#hello)). One that ends after that `hello` named it gets its `conversation.end` once the `hello` exchange is complete. The cloud sends no `lost` for a conversation that a `hello` names when its own `conversation.end` of it is among what it sends again. A `conversation.start` that answers a request that the device gave up so gets `conversation.end` `no_answer` ([Opening one](#opening-one)). The device does both in a session of 3.10 or later only, since a cloud of 3.9 would hold such a conversation. A cloud of 3.10 does the rest in every session: a device of 3.9 names only a conversation that it holds, and its `conversation.end`, which it sends after its `hello`, the cloud then takes as a crossing. A cloud of 3.9 waits two intervals, and a device of 3.9 may wait for the closing handshake: either way the session still resumes, later.
- **3.9** lets the cloud tell a device of a release on its channel, with `update.notice`, so that the device reads its channel's file at once rather than at its next check ([Update notices](#update-notices)). It also relays its owner's requests from the app: install an update now, with `update.install`, cancel it while it waits, with `update.cancel`, and turn automatic updates on or off, or follow another channel, with `update.configure`. The device answers each with a `device.changed` that carries the request's `seq` in `reply_to`, or with an `error` ([Update requests](#update-requests), [ADR-0017](../../docs/decisions/0017-update-channels.md)). `update` gains `channels`, those that the device can follow, and an install that waits, its `waiting_for`. The cloud sends the new messages only in a session of 3.9 or later, so a device of 3.8 meets none, and a cloud of 3.8 ignores the new fields. 3.9 also says that a required update installs by itself, whether or not its owner allows automatic updates, and how long a refused device waits before each attempt to connect again: a random time between half of `reconnect_max` and `reconnect_max`, which 3.8 called the longest backoff ([Update required](#update-required)).
- **3.8** lets a device report its updates in `update`: its channel, whether it installs updates by itself, the newest version that its channel offers, and an install under way or failed, with its state, its progress and its error ([Updates](#updates), [ADR-0016](../../docs/decisions/0016-device-updates.md)). The `hello` carries it, and `device.changed` when it changes, in a session of 3.8 or later. 3.8 also says how the cloud orders `software`, by SemVer 2.0.0's precedence, against a lowest for each kind and model of device, what a device told `update_required` does, and that the cloud keeps what a refused `hello` reports, so that the app sees it ([Update required](#update-required)). A cloud of 3.7 ignores `update` in a `hello`, and gets no `device.changed` that carries it. 3.8 also says that a device that resumes its session corrects, after what it sends again, what changed while its connection was lost ([Resuming a session](#resuming-a-session)); that the cloud keeps only the fields of `update` that it knows; that `available` and an install's `version` are SemVer's, which [`vectors/versions.json`](../../vectors/versions.json) orders as every side must; that the cloud ends the sessions that a raised lowest no longer allows; and that the lowest stops honest devices, not lying ones.
- 3.7 says what ends the older connection when a device resumes its session on a newer one, as it does while the cloud still holds the older: the cloud closes it with 4000, "taken over", and no `bye`, which would end the session being resumed. The device ends that connection only, and does not connect again because of it. A `hello` that gets a new session still ends the older connection with `bye` `replaced` ([Resuming a session](#resuming-a-session)). 3.7 also says what a resuming `hello` sets: the session keeps the terms its first `hello`s set, and a resume that changes them gets a new session ([`hello`](#hello)). A device of 3.6 reads 4000 as a loss, and resumes. It reads the code only on a connection it has not closed, and the robot closes its connection before it connects again, so the robot reads it only when two copies of its software share its credentials.
- 3.6 says how a session ends after a frame that breaks WebSocket's own rules, which its receiver fails with 1002, "protocol error" (RFC 6455, §7.4.1), before any `bye` can be sent: both sides end it, as after a 1007, a 1008 or a 1009, and the device connects again after the backoff, for a new session ([Validation](#messages)). Any other close, or a connection lost without one, leaves the session to resume, as before ([Resuming a session](#resuming-a-session)). A device of 3.5 that resumes instead gets a new session, and a cloud of 3.5 holds the ended session until `resume_window` passes, as after any loss, so nothing breaks.
- 3.5 says how a session ends after text that is not UTF-8, which RFC 6455 has the receiver refuse with 1007, before any `bye` can be sent: both sides end it, as after a 1009, and the device connects again after the backoff, for a new session ([Validation](#messages)). The cloud already does so. A device of 3.4 that resumes instead gets a new session ([Resuming a session](#resuming-a-session)), so nothing breaks.
- 3.4 bounds the frames below the messages, which RFC 6455 leaves to each sender, and 3.3 left open with its "one message per text frame": a message comes in one frame, or in fragments of at least 1 KiB but its last, and WebSocket's Pings and unsolicited Pongs come at most once a second. Past them, a side may close the connection with 1008 ([Frames](#messages)). The rules hold below the hellos, whatever their version. The robot and the cloud send each message in one frame, and no Ping, so neither meets a change; a side that fragments more finely, or pings more often, may be closed by a side of 3.4.
- 3.3 says what a first message that is not a `hello` gets: the session ends at once, with `bye` `no_hello`, as the cloud and the robot already do ([`hello`](#hello)). The rule applies before the hellos name a version, so a side that follows 3.3 keeps it whatever the other side's version. A side of 3.2 may still wait `hello_timeout`, and a side that sends its `hello` first meets no change.
- 3.2 lets a device leave its home before its factory reset, with `leave`: the cloud removes it as the app's removal does, then answers `bye` `left` ([`leave`](#leave)). A device sends `leave` only in a session of 3.2, and only a device that sent it gets `left`, so a 3.1 side meets no change.
- 3.1 says what JSON a side holds, and ends a session with `bye` `invalid_message` on a frame that it cannot answer, such as a `ping` that it cannot read or a message without its number, and on a message too large, with WebSocket's 1009 ([Messages](#messages)). It also names the token endpoint's refusals, `429` among them. A 3.0 side takes the new reason as `error`, and any refusal but `invalid_client` as one to retry.
- 3.0 splits the link in two: the session on a WebSocket to `ai-cloud`, always open, and a LiveKit room for each conversation, with its audio, its turns and its answers. A conversation lasts many turns, which the cloud takes. The link speaks of devices: `/device/token`, and the device's kind and model in its `hello`. Identifiers are UUIDs, instants RFC 3339 and durations seconds. Messages are numbered, so that a session survives a short loss of its connection. A version the cloud no longer speaks gets "update required".
- 2.2 had the cloud end the user's speech; 2.1 added the token endpoint; 2.0 carried everything in a LiveKit room; 1.0 carried everything over one WebSocket ([ai-robot ADR-0007](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0007-cloud-link-transport.md), superseded).
- No cloud ever spoke 1.x or 2.x, and no device left the workshop with them. The cloud speaks major version 3 only, and ADR-0003's periods start with it.

> **Implemented:** version 3.18 by the robot: 3.0 ([ai-robot#36](https://github.com/trungnguyen278/ai-robot/pull/36), [ai-robot#38](https://github.com/trungnguyen278/ai-robot/pull/38)), 3.1 ([ai-robot#50](https://github.com/trungnguyen278/ai-robot/pull/50)), `leave`, with its factory reset ([ai-robot#51](https://github.com/trungnguyen278/ai-robot/pull/51)), 3.3 ([ai-robot#53](https://github.com/trungnguyen278/ai-robot/pull/53)), 3.5 ([ai-robot#55](https://github.com/trungnguyen278/ai-robot/pull/55)), 3.6 ([ai-robot#56](https://github.com/trungnguyen278/ai-robot/pull/56)), 3.7 ([ai-robot#57](https://github.com/trungnguyen278/ai-robot/pull/57)), 3.8 ([ai-robot#58](https://github.com/trungnguyen278/ai-robot/pull/58)), 3.9 ([ai-robot#60](https://github.com/trungnguyen278/ai-robot/pull/60)), 3.10 ([ai-robot#64](https://github.com/trungnguyen278/ai-robot/pull/64)), 3.11 ([ai-robot#65](https://github.com/trungnguyen278/ai-robot/pull/65)), 3.12, which names its defaults and takes its owner's choices back from the cloud's `hello` ([ai-robot#84](https://github.com/trungnguyen278/ai-robot/pull/84)), 3.13, which downloads its update whole before it installs it, and says `updating` in the `bye` before it restarts into it, as no version of the robot did before ([ai-robot#85](https://github.com/trungnguyen278/ai-robot/pull/85)), 3.14, whose `hello` carries no `progress`, since the robot downloads first, and which reports its progress in a `device.changed` once it has read the cloud's `hello`, in a session of 3.13 or later ([ai-robot#86](https://github.com/trungnguyen278/ai-robot/pull/86), 0e078e0), 3.15, which takes a Drop In: it reports its setting, which it keeps with its registration, and which nothing on the robot turns on, refuses a Drop In with one message, whichever guard refused it, chimes and shows a sign that nothing on its screen covers before its microphone opens to that person alone, and ends one on each of the link's reasons ([ai-robot#88](https://github.com/trungnguyen278/ai-robot/pull/88), cd170bc), 3.16, which reports its `setup` and opens set-up when the cloud asks, as a request on the robot does ([ai-robot#93](https://github.com/trungnguyen278/ai-robot/pull/93), 73fa2e7), 3.17, which names in each assertion the registration that it signed last, kept with its binding, and which, held for its home, serves no one, asks again in `update_required`'s band, and says so on its screen ([ai-robot#97](https://github.com/trungnguyen278/ai-robot/pull/97), 0cd8388), also after it restarts, since its binding keeps the hold ([ai-robot#98](https://github.com/trungnguyen278/ai-robot/pull/98), 5847b02), and 3.18, which sends its first `ping` on a resumed connection after what it sends again and the `device.changed` that corrects its `hello` ([ai-robot#96](https://github.com/trungnguyen278/ai-robot/pull/96), f86607b), and gives way to a new session after `bye` `newer_version` ([ai-robot#97](https://github.com/trungnguyen278/ai-robot/pull/97)). Version 3.18 by the cloud, but for calls to a device's [capabilities](#capabilities-mcp), its [events](#events), and [conversations of the cloud's own](#opening-one), such as for a reminder, other than Drop Ins: the token endpoint ([ai-cloud#26](https://github.com/trungnguyen278/ai-cloud/pull/26)), the session on the control channel ([ai-cloud#27](https://github.com/trungnguyen278/ai-cloud/pull/27)), 3.1 ([ai-cloud#29](https://github.com/trungnguyen278/ai-cloud/pull/29)), `leave` ([ai-cloud#30](https://github.com/trungnguyen278/ai-cloud/pull/30)), 3.3 ([ai-cloud#31](https://github.com/trungnguyen278/ai-cloud/pull/31)), 3.4 ([ai-cloud#32](https://github.com/trungnguyen278/ai-cloud/pull/32)), 3.5 ([ai-cloud#34](https://github.com/trungnguyen278/ai-cloud/pull/34)), 3.6 ([ai-cloud#35](https://github.com/trungnguyen278/ai-cloud/pull/35)), 3.7, with resuming a session ([ai-cloud#37](https://github.com/trungnguyen278/ai-cloud/pull/37)), 3.8 ([ai-cloud#38](https://github.com/trungnguyen278/ai-cloud/pull/38)), 3.9, with its update notices and the owner's update requests ([ai-cloud#39](https://github.com/trungnguyen278/ai-cloud/pull/39)), 3.10, which closes a connection after three silent intervals and waits for nothing on one that it gives up ([ai-cloud#48](https://github.com/trungnguyen278/ai-cloud/pull/48)), 3.11, which sends no Pings and lets 2 × ⌈`ping_interval`⌉ + 1 of the device's through at once ([ai-cloud#50](https://github.com/trungnguyen278/ai-cloud/pull/50)), and times the silence from when it reads the device's `hello` ([ai-cloud#52](https://github.com/trungnguyen278/ai-cloud/pull/52)), 3.12, which keeps each of the owner's update choices apart from the device's reports, and gives them back in its `hello` to a device that names them as its defaults ([ai-cloud#59](https://github.com/trungnguyen278/ai-cloud/pull/59)), 3.13, which takes a device's reports of its download and its install as they come, and counts none of their progress ([ai-cloud#62](https://github.com/trungnguyen278/ai-cloud/pull/62)), 3.14, which asks nothing of it but the version that it names ([ai-cloud#71](https://github.com/trungnguyen278/ai-cloud/pull/71)), and 3.15's Drop In setting, which it keeps apart from the device's reports, gives back in its `hello`'s `choices`, and relays from the app with `drop_in.configure`, while the service's switch, off at first, allows Drop In ([ai-cloud#73](https://github.com/trungnguyen278/ai-cloud/pull/73)), and its Drop Ins, which it opens in LiveKit rooms and ends on each of the link's reasons ([ai-cloud#74](https://github.com/trungnguyen278/ai-cloud/pull/74)), also once the person leaves the home or the session of their app ends ([ai-cloud#75](https://github.com/trungnguyen278/ai-cloud/pull/75)), and 3.16's `setup`, which it keeps as the device last reported it, and `setup.open`, which it relays from the app API's `:openSetup` ([ai-cloud#81](https://github.com/trungnguyen278/ai-cloud/pull/81)), 3.17, which keeps the `jti` of the registration that bound each device into its home, holds with `400` `authorization_pending` a device whose assertion names another, or none once the device has named its own, never holds one whose binding, made before, has none recorded, and lifts the hold once a person of that home sets the device up again or confirms it ([ai-cloud#85](https://github.com/trungnguyen278/ai-cloud/pull/85), 739f0fa), and 3.18's rules for a `hello` that resumes a session of an older version: it holds none of a field that the session cannot carry, `update` before 3.8, `drop_in` before 3.15 and `setup` before 3.16 ([ai-cloud#82](https://github.com/trungnguyen278/ai-cloud/pull/82), [ai-cloud#84](https://github.com/trungnguyen278/ai-cloud/pull/84)), gives back no Drop In setting, and ends a session older than both sides with `bye` `newer_version` at its first quiet moment, counted from the device's first `ping` ([ai-cloud#84](https://github.com/trungnguyen278/ai-cloud/pull/84)). It opens the conversations that a device asks for, once a deployment names a LiveKit server, each in a room of its own with its agent ([ai-cloud#89](https://github.com/trungnguyen278/ai-cloud/pull/89), 313b32f), which speaks [Turns and responses](#turns-and-responses) there, ([ai-cloud#90](https://github.com/trungnguyen278/ai-cloud/pull/90), cdafc9c), with Gemini Live once the deployment has a key of the Gemini API, and until then with an engine that only says back what it hears ([ai-cloud#91](https://github.com/trungnguyen278/ai-cloud/pull/91), 75642af): it has had no key yet, and no real robot has tried it. It keeps the models' cost to a daily budget for the whole cloud: past it, a device that asks for a conversation is told `limit_reached`, and one under way hears its answer to the end, then ends `limit_reached` ([ai-cloud#93](https://github.com/trungnguyen278/ai-cloud/pull/93), 69a7b9e). Its token endpoint answers `503` `temporarily_unavailable` while it cannot count its rates or reach its store of the assertions that it has seen ([ai-cloud#83](https://github.com/trungnguyen278/ai-cloud/pull/83)), or while Redis or PostgreSQL cannot serve the request, a statement with no answer in time included, and the control channel's handshake answers `503` then too, with no `Retry-After` in either ([ai-cloud#87](https://github.com/trungnguyen278/ai-cloud/pull/87), 04bb506), as while Redis's memory is full; a store set up wrong, which refuses the cloud's credentials or whose certificate does not verify, gets `500` at both ([ai-cloud#88](https://github.com/trungnguyen278/ai-cloud/pull/88), 42a9216). The robot keeps 3.4's frames in what it sends: each message in one frame, with aiohttp's `send_str`, and no Ping, since its `ws_connect` sets no `heartbeat`; aiohttp would answer a Ping and ignore a Pong, but the cloud sends it neither since 3.11. Both end the session after a 1002, a 1007, a 1008 or a 1009, whichever side closed (ai-robot baa4fba, `adapters/websocket/connection.py`; ai-cloud e138af0, `devices/service/links.py`). The cloud keeps a session to resume in one record a device in Redis, which only the connection that holds it writes (ai-cloud's ADR-0013, bbf3271). The robot reads a 4000 as a `bye` `replaced`, since it holds one connection at a time, and its resuming `hello` repeats the session's first terms (ai-robot c373091).

## Two channels

| Channel | What it carries | When it is open |
|---|---|---|
| **Control:** a WebSocket to `ai-cloud` | What concerns the device: its capabilities and every call to them, its events, and conversations opened and ended | Always, while the device runs |
| **Media:** a LiveKit room for each conversation | What concerns the conversation, between the device and the cloud's agent: the audio both ways, the turns and the answers | During the conversation |

Each message travels where its owner is ([ADR-0006](../../docs/decisions/0006-two-channels.md)). A conversation's turns and answers are the agent's, and go with its audio. A call to the device goes on the control channel, whoever in the cloud makes it.

```mermaid
sequenceDiagram
    participant D as Device
    participant C as ai-cloud
    participant R as LiveKit room, with the agent
    D->>C: POST /device/token, with a signed assertion
    C->>D: an access token
    D->>C: WebSocket /device/v3/link, then hello
    C->>D: hello
    Note over D: a wake word: the device listens, and keeps what it hears
    D->>C: conversation.request
    C->>D: conversation.start: the room, and a token for it
    D->>R: joins, and publishes its microphone
    Note over R: the agent joins
    D->>R: what it heard so far, then its microphone live
    R->>D: turn.speech_end, response.start, response.text, and the voice
    D->>C: conversation.end, after a silence
    D->>R: leaves
```

## Connecting

### The cloud's address

Set-up registers the device with a cloud, whose address the device then keeps: `server`, in [the registration](../setup/README.md#the-registration). It is `https://`, or `http://` to the device itself, for development (SEC-1). The device drops a trailing slash from it, and appends:
- `/device/token`, for the token endpoint;
- `/device/v3/link`, for the control channel, with `wss://` in place of `https://` (`ws://` for `http://`).

### Tokens from the server

Before each connection, the device asks the token endpoint for an access token. It proves who it is with an assertion signed by its key ([ai-robot ADR-0010](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0010-device-identity.md)): OAuth 2.0 client authentication with a JWT ([RFC 7523](https://www.rfc-editor.org/rfc/rfc7523), §2.2).

```http
POST /device/token HTTP/1.1
Host: cloud.example
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials
&client_assertion_type=urn%3Aietf%3Aparams%3Aoauth%3Aclient-assertion-type%3Ajwt-bearer
&client_assertion=eyJhbGciOiJFUzI1NiIsImtpZCI6...
```

The assertion is a JWT signed with ES256, ECDSA on P-256 with SHA-256 ([RFC 7518](https://www.rfc-editor.org/rfc/rfc7518), §3.4):

| Part | Content |
|---|---|
| Header | `alg`: `ES256`; `typ`: `JWT`; `kid`: the key's JWK thumbprint ([RFC 7638](https://www.rfc-editor.org/rfc/rfc7638)), so that the server finds the key, and can know two of a device's keys while it changes them |
| `iss`, `sub` | The device's identifier: a UUID it made itself ([ADR-0004](../../docs/decisions/0004-conventions.md)) |
| `aud` | The token endpoint's URL |
| `iat`, `exp` | When it was made, and when it expires: at most 5 minutes later |
| `jti` | A random identifier. The server refuses one it has already seen while it is valid, so that a replayed assertion is worthless (SEC-12). |
| `registration` | The `jti` of the registration that the device signed last ([set-up](../setup/README.md#the-registration)), which it keeps across its restarts, and loses with its data ([Held for its home](#held-for-its-home)). Since 3.17; a device that keeps none sends none. |

The server answers with JSON ([`schema.json`](schema.json), `$defs/token_response`), as OAuth 2.0 does:

```json
{"access_token": "eyJhbGciOiJFUzI1NiIs...", "token_type": "Bearer", "expires_in": 600}
```

- **Refusals** follow OAuth 2.0 ([RFC 6749](https://www.rfc-editor.org/rfc/rfc6749), §5.2): a status, and JSON with `error` and `error_description`.

  | Status | `error` | Meaning |
  |---|---|---|
  | 401 | `invalid_client` | A key the server does not know, or one that was revoked: the device is not set up |
  | 400 | `invalid_grant` | The assertion of a key the server knows fails: its signature, its times, its audience, its issuer, or a `jti` already seen |
  | 400 | `invalid_request` | The request or the assertion is malformed: a parameter missing or repeated, or no JWT |
  | 400 | `authorization_pending` | The assertion of a key that a home holds, which passes every other check, names another registration than the one that bound the device, or none from a device that has named its registration: the device is held until a person of its home sets it up again or confirms it ([Held for its home](#held-for-its-home)). Since 3.17. |
  | 429 | `temporarily_unavailable` | The device asks too often. `Retry-After` says when to ask again ([RFC 6585](https://www.rfc-editor.org/rfc/rfc6585), §4). |
  | 503 | `temporarily_unavailable` | The server cannot serve the request now, as while a store that it needs cannot serve it, out of reach or with no answer in time ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §15.6.4). It gives no `Retry-After`, since it cannot tell how long that lasts. |

  - **After `invalid_client`,** the device forgets its owner's update choices and offers set-up ([the set-up protocol](../setup/README.md), PROV-3; [Update requests](#update-requests)). A device that is resetting erases itself instead ([`leave`](#leave)).
  - **After `authorization_pending`,** the device is held: it asks again in a band of its own, not after the backoff, and serves no one meanwhile ([Held for its home](#held-for-its-home)).
  - **After any other refusal,** a `503` or a status that this table does not name included, the device tries again after the backoff ([Staying connected](#staying-connected)), and no sooner than `Retry-After` if the answer has one, in seconds or as a date ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §10.2.3).
  - **Not `invalid_client` for a failing assertion.** RFC 7523 gives `invalid_client` to any client JWT that fails (§3.2). Here that code alone makes a device offer set-up, so a clock far off would unbind it. A failing assertion gets `invalid_grant` instead: RFC 6749's code for a grant that is invalid or expired (§5.2), and what RFC 7523 answers for the same checks when the JWT is the grant (§3.1). With `client_credentials`, the client's credentials are the grant (RFC 6749, §1.3.4).
  - **`temporarily_unavailable`** is the code that RFC 6749 gives a server that "is currently unable to handle the request due to a temporary overloading or maintenance of the server" (§4.1.2.1), here with a `429` or a `503`. The device acts on the status.
- **No redirects.** The endpoint answers itself. The device does not follow a redirect, which would carry its assertion to an address it never chose: it takes one as a refusal.
- **The clock.** The device keeps its clock right (NTP); the server refuses assertions from a clock far off.

### Held for its home

A device keeps its key when it loses its data, as the robot keeps it in its TPM whatever happens to its card, and its home still holds that key ([A device that lost its data](#a-device-that-lost-its-data)). Anyone who gave it a network could then connect it into that home, where it would serve them as the home's device. So the token endpoint gives a token only to a device that keeps what the set-up that bound it gave it, or that a person of its home has set up again or confirmed since, as the phones serve no one but their owner: Activation Lock is "designed to prevent anyone else from using your iPhone or iPad if it's ever lost or stolen" ([ADR-0032](../../docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md)). Since 3.17.

- **What the cloud keeps,** for each device: the `jti` of the registration that bound it into its home, with a `200` or a `201` to a person of that home ([the app API](../app/README.md#adding-a-device)), and whether the device has named its registration in an assertion that the cloud accepted. A binding made before 3.17 has no `jti` recorded.
- **What it accepts:** an assertion whose `registration` is that `jti`; and one without `registration` from a device that has never named its registration in an assertion that the cloud accepted, as a device of 3.16 or before never does; and any assertion of a device whose binding has no `jti` recorded, as a cloud of 3.16 or before made it. Such a binding is never held: the protection covers the bindings made at 3.17 or later, and one made before gains it with the device's next set-up by a person of its home, never from what an assertion names, since trust on first use would let in a device that lost its data meanwhile.
- **What it holds:** any other assertion of a key that a home holds, which passes every other check, gets `400` `authorization_pending`. The cloud then marks the device held, as the home's people read it ([the app API](../app/README.md#confirming-a-held-device)), and keeps what the assertion named: a `jti`, or none.
- **What lifts the hold,** for the device's next request:
  - **a set-up by a person of its home:** a registration of the device into that home, which gets `200`, and whose `jti` the cloud then keeps;
  - **a confirmation,** with the app API's `:confirm`, by the home's owner or one of its members: the cloud then keeps the `jti` that the device's latest held assertion named, as the one that bound it. For an assertion that named none, it keeps the `jti` that bound the device, and takes it as a device that has never named its registration: an assertion without `registration` and one that names that `jti` both pass, so that a device that fell back to older software is held only once.

  A registration that another home relays gets `409` `device_taken`, and changes nothing.
- **The device, held:**
  - **asks again** after a random time between half of `reconnect_max` and `reconnect_max`, drawn anew each time, as a device refused with `update_required` does ([Update required](#update-required)), and not after the backoff: asking sooner cannot lift the hold. That is longer than the 5 seconds that RFC 8628's client waits at least when it is given no `interval` (§3.5);
  - **serves no one:** with no token, it opens no session, so nothing of its home reaches the person at it, not its name in the home, the names of the home's people, what the cloud remembers of them, its owner's choices or a Drop In, and nothing that the person says reaches the home. Not bound, it refuses everything but set-up (PROV-3);
  - **says so on its screen,** once its set-up session has ended: that it belongs to a home, that a person of that home brings it back or removes it in their app, and that a factory reset makes it a new device. It names no home, since it never learns one ([set-up](../setup/README.md#requests-and-answers));
  - **keeps** its `server` and its `registration` across its restarts, and still opens set-up on request, so that a person of its home at hand can set it up again ([When set-up is open](../setup/README.md#when-set-up-is-open));
  - **after `invalid_client`,** has been removed by its home: it offers set-up, as any device that is not bound, and any home adds it as a new device ([the app API](../app/README.md#removing-a-device)).
- **Why at the token endpoint:** the device uses the `server` of its registration whatever the cloud answers the app, and an app that never relays the registration, because it stopped or because someone changed it, leaves the cloud nothing to refuse ([set-up](../setup/README.md#requests-and-answers)). The device's request for a token is its own, and comes before any session.
- **Why the `jti`:** the device draws it at random for its registration, and keeps it only with what that set-up gave it. A device that lost its data has lost it, and so has older software flashed on its card, or software changed to leave the claim out, while the key outlives them all. The claim is part of the assertion, which neither side logs (SEC-5).
- **A set-up by a person of the home** may have the device ask before the app relays its registration, as set-up allows: the device is held until the relay, and asks again within `reconnect_max`, which the app waits for already ([the app API](../app/README.md#adding-a-device)).
- **A device of 3.16 or before** that is held, because it names no `registration` after it had named one, as it would after falling back to software of 3.16, tries again after the backoff, as after any other refusal, until its home confirms it.
- **The code is RFC 8628's:** `authorization_pending` says that "The authorization request is still pending as the end user hasn't yet completed the user-interaction steps", after which "The client SHOULD repeat the access token request to the token endpoint (a process known as polling)" (§3.5), and IANA's OAuth Extensions Error Registry lists it for token endpoint responses. RFC 8628 specifies it "for use with the device authorization grant in token endpoint responses"; here it answers `client_credentials`, the one deviation, since here too the token waits for a person to act. It is an error response of RFC 6749's §5.2, as RFC 8628 has it.

### The control channel

The device opens a WebSocket ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455)) with its access token as a bearer token ([RFC 6750](https://www.rfc-editor.org/rfc/rfc6750), §2.1):

```http
GET /device/v3/link HTTP/1.1
Host: cloud.example
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13
Authorization: Bearer eyJhbGciOiJFUzI1NiIs...
```

- **The path carries the major version** ([ADR-0004](../../docs/decisions/0004-conventions.md), decision 5). The cloud can then run two majors side by side, and answer one it has retired ([Update required](#update-required)).
- **One message per WebSocket text message:** a JSON object, in UTF-8, in one frame or in fragments ([Frames](#messages)). Elsewhere in this document, a frame is the whole of such a message.
- **The token opens the connection,** and need not stay valid while the connection lasts. When the device's registration is revoked, the cloud ends its session with `bye` `revoked` (SEC-3); when the device leaves its home, with `bye` `left` ([`leave`](#leave)).
- **Refusals.** The cloud may answer the handshake with an error instead. Its body is Problem Details ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)), for people and logs; the device acts on the status:

  | Status | Meaning | The device |
  |---|---|---|
  | 401 | The access token is not valid | Gets a new token, and connects again after the backoff |
  | 410 | The cloud no longer speaks this major version | Updates ([Update required](#update-required)) |
  | 429, 503 or any other | The device connects too often ([RFC 6585](https://www.rfc-editor.org/rfc/rfc6585), §4), or the cloud is busy or down | Connects again after the backoff, and no sooner than `Retry-After` if the answer has one, in seconds or as a date ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §10.2.3) |

- **One connection per device.** A new connection replaces the device's older one. When the cloud resumes the older one's session on the new one, it closes the older with 4000, "taken over", and no `bye` ([Resuming a session](#resuming-a-session)). Otherwise it ends the older one's session with `bye` `replaced`.

### Staying connected

- **Pings** (SES-3). The cloud's `hello` gives `ping_interval`, in seconds. The device sends a `ping` that often from when it reads that `hello`, the first after a random fraction of the interval, so that devices that connect together spread their pings, and on a resumed connection not before what it sends again and its `device.changed` ([Resuming a session](#resuming-a-session)). The cloud answers each with a `pong`. Both say the last message number their sender has received ([Resuming a session](#resuming-a-session)):
  ```json
  {"type": "ping", "received": 41}
  {"type": "pong", "received": 37}
  ```
  - If no `pong` has come by the time the next `ping` is due, the device gives the connection up, and connects again to resume its session. It sees so a connection that carries nothing within two intervals of the last message that reached the cloud, or of its reading the cloud's `hello` if that came later: the first `ping` after both falls due within an interval, and has no `pong` when the next falls due. Before it reads that `hello`, its `hello_timeout` applies ([`hello`](#hello)).
  - The cloud closes a connection from which nothing has come for three intervals, timed from when it reads the device's `hello`, before which its `hello_timeout` applies. It waits its `hello_timeout` longer for the first message after that `hello`, since the device pings only once it reads the cloud's, which may take that long to reach it. So the device sees such a loss first, when its `hello_timeout` is not above the cloud's, as at the starting points, and has an interval or more to connect again before the cloud sees it: its backoff, which a completed `hello` exchange brings back to `reconnect_first`, a token and its `hello`. MQTT 5 has its server wait one and a half times the Keep Alive in which its client sends something, and its client close first when no answer comes to its ping ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.1.2.10): three intervals are one and a half times the device's two. MQTT 5 starts that clock once a connection is set up too: before the CONNECT, its server waits "a reasonable amount of time" (§3.1.4), and its client keeps the Server Keep Alive that its CONNACK gives (§3.1.2.10, read 2026-12-11). Since 3.10; before it, the cloud waited two intervals, and a device that had sent nothing but its pings saw the loss no sooner than the cloud. The clocks start at the `hello`s since 3.11.
  - **Giving a connection up.** A side that gives a connection up waits for nothing on it: the device when no `pong` came, the cloud after three intervals, or when a newer connection takes the session over ([Resuming a session](#resuming-a-session)). Neither waits for WebSocket's closing handshake, which a connection that carries nothing never completes, nor for what it still had to send: RFC 6455 has a server close the TCP connection at once, and lets a client close it in such an abnormal case ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), §7.1.1). The device starts its backoff at once, and the cloud holds the session to resume. A Close frame that the device still sends carries any code but those that end a session, which the cloud reads as a loss ([Resuming a session](#resuming-a-session)). Libraries wait otherwise: aiohttp's `close()` waits 10 s for the other side's Close unless its `ws_close` says otherwise, and websockets' `close_timeout` is 10 s too ([aiohttp](https://docs.aiohttp.org/en/stable/client_reference.html), [websockets](https://websockets.readthedocs.io/en/stable/reference/asyncio/client.html), read 2026-12-11). Since 3.10.
  - Pings also keep proxies from closing a quiet connection: Cloudflare, for one, closes a WebSocket on which nothing moves for a while ([Cloudflare](https://developers.cloudflare.com/network/websockets/)).
  - They are messages of this protocol, not WebSocket's Ping frames. A proxy that ends the WebSocket answers those itself, and libraries hide them. A device may still send those, within the link's [frames](#messages); the cloud does not, since 3.11. Links that stay open for hours ping on their own too: Alexa's device SDK sends `GET /ping`, and Discord's gateway and LiveKit's signalling send heartbeats at the pace their server sets ([ADR-0006](../../docs/decisions/0006-two-channels.md)).
- **Going away.** Before it closes a connection on purpose, such as to restart, the cloud sends `reconnect`, much as Gemini Live sends `GoAway` ([Google](https://ai.google.dev/gemini-api/docs/live-session)). It sends nothing more on that connection. The device connects again at once, after a random wait of up to `reconnect_first` so that devices spread, and resumes its session.
- **Reconnecting** (SES-4). After a lost connection or a refusal, the device connects again after a random wait, from 0 to `min(reconnect_max, reconnect_first × 2ⁿ)`, where n counts the waits before this one in a row: the first wait is up to `reconnect_first`, and each later one up to twice as long as the one before could be. This is exponential backoff with full jitter. A completed `hello` exchange starts n again at 0. A device refused because it needs an update waits within a band instead, until its software changes ([Update required](#update-required)).
- **Losses are ordinary.** Proxies restart: Cloudflare ends WebSockets when it releases new code to its network ([Cloudflare](https://developers.cloudflare.com/network/websockets/)). The session is built to survive them.

### Resuming a session

A session outlives a short loss of its connection (SES-5), as a session of Discord's gateway does ([Discord](https://docs.discord.com/developers/events/gateway)).

- **Numbers.** Each side numbers the messages it sends in a session, `seq`, from 1. `hello`, `ping`, `pong`, `reconnect` and `bye` have no number: they open, keep and end the numbering. A number is a place in one session, not an identifier: outside the session it means nothing, and the session itself has a UUID ([ADR-0004](../../docs/decisions/0004-conventions.md), decision 1).
- **Keeping what was sent.** Each side keeps the messages it sent until the other has received them, as the other's `received` says, and at most `replay` of them.
- **Resuming.** A device whose connection was lost without a `bye` names its session in its next `hello`, with the last number it received: `"resume": {"session": "01a18085-…", "received": 41}`.
  - If the cloud still holds the session, on an older connection or for `resume_window` seconds after the loss, as a session of the device that the connection's token names, under the same registration, and kept everything the device has not received, it answers with the same session, `"resumed": true`, and the last number it received from the device.
  - Each side then sends again, in order and with their numbers, what it sent after the other's `received`, and goes on from there.
  - **What changed while the connection was lost:** the resuming `hello` gives the device's `time_zone`, `languages`, `allowed_classes`, `update`, `drop_in` and `setup` as they are now, but what the device then sends again is older, and the cloud applies the `hello`, of the fields that the session carries ([`hello`](#hello)), then each message, in the order they come. So, after what it sends again, the device sends a `device.changed` with each of those fields whose value differs from the one that the cloud then holds: that of the last message sent again that carries the field, or else the `hello`'s. It sends `update` so only in a session of 3.8 or later, `drop_in` in one of 3.15 or later, and `setup` in one of 3.16 or later ([`device.changed`](#devicechanged)): a device that joined a new network in set-up has lost its connection, so a `setup` sent again that says set-up is open would otherwise stay. The cloud does nothing new. AWS IoT's devices do the same: when one connects again, it publishes its current state, after MQTT has sent again, in order, what was not acknowledged ([AWS IoT](https://docs.aws.amazon.com/iot/latest/developerguide/device-shadow-comms-device.html), [MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §4.6). Since 3.8.
  - **Its first `ping`** on the resumed connection follows what it sends again and that `device.changed`, even when the random fraction of the interval that it waits ends sooner ([Staying connected](#staying-connected)): a cloud that waits for that `ping`, as to end a session older than both sides ([`hello`](#hello)), then holds all that the resume asked of the device. Since 3.18.
  - A device that no longer holds what the cloud's `received` asks for ends the session with `bye` `resume_failed`, and connects again for a new one.
- **A new session.** Otherwise the cloud answers with a new session and `"resumed": false`. Numbers start again from 1, and what was in flight is lost: a call gets no result, and its caller's time limit applies. The cloud discovers the device's capabilities again.
- **Taken over.** A device resumes before the cloud sees the loss whenever it connects again within an interval of seeing it: it gives its connection up within two intervals of the last message that reached the cloud, and the cloud waits three ([Staying connected](#staying-connected)). Otherwise the cloud holds the session for `resume_window` after it closed the connection, and resumes it the same, without the 4000.
  - **The cloud** that resumes a session held by an older connection closes that one with 4000, "taken over", and no `bye`, which would end the session. It handles nothing more that comes on the older connection, and only then answers the `hello`, so that its `received` counts all it handled. What the older connection carried past it, the device sends again. The `hello` waits for nothing else on the older connection, its closing handshake least of all ([Giving a connection up](#staying-connected)): the device has most often given that connection up already. A cloud whose library waits for the device's Close, so that a copy of the device that still reads the older connection gets the 4000, waits so beside the session, not in it.
  - **A device that reads 4000** ends that connection, and not its session, which goes on on the connection that took it over. It reads the code only on a connection it has not closed, and after a loss it closes its connection before it connects again. It does not connect again because of the close, as it would after a loss:
    - with a newer connection of its own, opened while the older was still open, such as after `reconnect`, it keeps to that one;
    - with none, another copy of its software, with its credentials, took the session over, and the device does what it does after `bye` `replaced`. Resuming at once would take the session back, and the two would take it from each other in turn.
  - **The code** is the link's first of WebSocket's private ones, 4000 to 4999, which applications agree on between them ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), §7.4.2). It is numbered from 4000, as Discord's gateway and Twitch's EventSub number theirs ([Discord](https://docs.discord.com/developers/events/gateway), [Twitch](https://dev.twitch.tv/docs/eventsub/handling-websocket-events/)).
  - MQTT 5 does the same: when a client connects again, its server sends the older connection a DISCONNECT, "Session taken over", 0x8E, and closes it, and a newer connection with Clean Start 0 resumes the session ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.1.4 and §3.1.2.4). Its DISCONNECT ends a connection, where the link's `bye` ends a session, so the link keeps `bye` `replaced` for a newer connection with a new session. Twitch closes with its 4004 an old connection that its client left open beside the new one.
- **Duplicates** (SES-6). A message whose number is not above the last one handled from that side is a duplicate, and is ignored. A message that skips a number ends the session with `bye` `out_of_sequence`.
- **A `bye` ends a session for good:** nothing resumes it.
- **So does a close with 1002, 1007, 1008 or 1009,** on both sides, since what made it would come again on a resumed session ([Validation, Sizes and Frames](#messages)). Any other close, or a connection lost without one, leaves the session to resume, but for 4000, after which it goes on on the connection that took it over.
  - **A device's close** is a loss to the cloud, whatever its code but those four, 1000, "normal closure", and 1001, "going away", included: a device gives a connection up with whatever code its library sends, aiohttp's `close()` with 1000. Discord's gateway ends a session that its client closes with 1000 or 1001 ([Discord](https://docs.discord.com/developers/events/gateway), read 2026-12-11), but here only a `bye` ends one on purpose. 3.6 already read only those four codes as an end; 3.10 names 1000 and 1001.
- **While the connection is down.** From when a device knows that its connection is down, as when it gives it up, or sees it closed or lost, until it sends its next `hello`, it sends no `conversation.end`. A conversation that ends meanwhile, by `idle` or another of its timers, by its user or in its room, ends on the device only: it leaves the room, and stops streaming at once (PRIV-1). Its next `hello` names the conversation that it holds, if one is left, and the cloud ends any other ([`hello`](#hello)).
  - **A conversation that ends within the `hello` exchange,** after the device sent a `hello` that named it and before the cloud's `hello` came, gets its `conversation.end` once the exchange is complete, in whichever session the cloud answers with: the `hello` named it, so the cloud still holds it, and nothing else would end it there.
  - **The state, not its history.** What a resume brings is the device's state as it is then. A `conversation.end` that waited for the connection would come after the `hello`, which says the same already. MQTT 5 settles a session in the same way: the side whose state the other no longer has discards it, as a client told that its server holds no session discards its own ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.2.2).
  - **What the device sent before it knew,** numbered, it sends again as any message, a `conversation.end` among them, which the cloud then takes as a crossing ([Turns and responses](#turns-and-responses)).
  - Since 3.10, in a session of 3.10 or later: a cloud of 3.9 does not end a conversation that a `hello` leaves out.

Six examples follow a session through a loss: [`resume.json`](examples/resume.json), a lost connection, then a `reconnect`; [`takeover.json`](examples/takeover.json), a resume while the cloud still holds the older connection; [`resume-in-conversation.json`](examples/resume-in-conversation.json), a loss in a conversation, step by step, with each timer as it runs; [`resume-after-idle.json`](examples/resume-after-idle.json), a conversation that `idle` ends while the connection is down, and a resume that names none; [`resume-older-version.json`](examples/resume-older-version.json), a device of 3.12 that resumes a session of 3.11; and [`resume-older-drop-in.json`](examples/resume-older-drop-in.json), a device of 3.15 that resumes a session of 3.14, whose `drop_in` the cloud takes none of until it ends the session with `newer_version`, and that later loses its data after Drop In was turned off on it offline.

## Messages

- **Shape.** A JSON object with:
  - `type`, in lower case, with dots (`turn.speech_end`);
  - `seq`, its number, in every message but `hello`, `ping`, `pong`, `reconnect` and `bye`;
  - `reply_to`, in a message that answers another: that message's `seq`.
- **JSON that every side can hold** ([ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md)). A message is I-JSON ([RFC 7493](https://www.rfc-editor.org/rfc/rfc7493)): no surrogate or noncharacter code point, no number past a double, no name twice in an object. No name or string holds U+0000, and arrays and objects nest at most 64 deep, the message's own object included.
  - A side refuses a text that holds a lone surrogate or a U+0000, or that nests deeper than it reads, at least 64, as a frame that it cannot answer ([Validation](#messages)), however far its reader got. It may refuse the rest of what I-JSON forbids, the same way.
- **Sizes.** A message holds up to 1 MiB of UTF-8, and a side receives every message up to that size, one of exactly 1 MiB included. A side that receives a larger one closes the connection with WebSocket's 1009, "message too big" ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), §7.4.1). No `bye` can follow on that connection.
  - The libraries close it at a limit of their own, which they do not count alike (read 2026-11-20). Without compression, uvicorn's `ws_max_size` refuses only a larger message (`frames.py` of websockets 17.3, and uvicorn 0.54's `wsproto_impl.py`), so the cloud sets it to 1 MiB. aiohttp's `max_msg_size` refuses a message of that very size already (aiohttp 3.14.5, `_websocket/reader_py.py`), so a device on aiohttp sets it to 1 MiB + 1.
  - **Compression** ([RFC 7692](https://www.rfc-editor.org/rfc/rfc7692)'s permessage-deflate) changes what they count (read 2026-11-22). websockets compares each frame's length as sent, compressed, with what the message may still hold once decompressed (`frames.py` and `protocol.py`), so it refuses a message that does not compress, of 1 MiB or a little less. aiohttp compares the compressed bytes with its limit, refusing them at the limit itself, and then the decompressed message, refusing it only past the limit, so that at 1 MiB + 1 it takes a message one byte too large. A side that offers or accepts compression therefore checks that its library counts the decompressed message, against the bound itself, or else declines it. The cloud declines it ([ai-cloud#31](https://github.com/trungnguyen278/ai-cloud/pull/31)), and the robot offers none, as aiohttp's client does by default.
  - Both sides then end the session, as `bye` `invalid_message` would: the sender would send the same message again on a resumed one. The device connects again after the backoff, for a new session.
  - MQTT 5 also ends the connection on a packet larger than the receiver takes ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.1.2.11.4).
- **Frames** (SEC-15). RFC 6455 lets a sender cut a message as finely as it likes, and ping as often as it likes ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), §5.4, §5.5.2). The link bounds both, so that a side can limit the frames below the messages without refusing one that Sizes allows. Since 3.4.
  - **Fragments.** A side sends a message in one frame, or in fragments of at least 1 KiB of payload each but the last, which may hold less, or nothing. A message under 1 KiB thus comes in one frame, and one of 1 MiB in at most 1,024 fragments of 1 KiB and an empty last one.
  - **A side receives every message so sent,** at whatever pace it reads: it may read slowly, but no limit of its own closes a connection whose frames keep these rules.
  - **What libraries send** (read 2026-11-22). aiohttp, websockets, OkHttp and Firefox send a message in one frame, and so do the robot and the cloud (aiohttp 3.14.5's `_websocket/writer.py`, uvicorn 0.54's `websockets_sansio_impl.py`). ESP-IDF's `esp_websocket_client` sends a longer text in frames of its `buffer_size`, 1 KiB unless set (1.8.0, `esp_websocket_client.c`), so a device on it keeps `buffer_size` at 1 KiB or more. libwebsockets leaves fragments to the application, and suggests about two MTUs (`lws-write.h`). Chromium sends a message over 64 KiB in pieces of what its data pipe holds, of no smallest size (`services/network/websocket.cc`); no browser is a device of this link.
  - **WebSocket's Pings.** A device may send them, though the link needs none ([Staying connected](#staying-connected)): ESP-IDF's client sends one every 10 s, or every `ping_interval_sec` it is given, in whole seconds, and so never more than once a second; websockets every 20 s; libwebsockets after 40 s of silence; aiohttp and OkHttp none unless asked. A device sends Pings and unsolicited Pongs together at most once a second, and, since 3.11, only while it times its `ping`s, so that a freeze that holds its `ping`s holds its Pings too, and only from when it reads the cloud's `hello`, with one exception: a client that cannot hold its Pings back may send one as the connection opens, which the count lets through, as it starts full. ESP-IDF's client is one: it pings from a task of its own, and no setting stops it, as a `ping_interval_sec` of 0 gives its default. Its clock starts when the client is made and at each Ping, not when it connects, so after a reconnect, which it makes by itself unless told not to, its first Ping can go as the connection opens, before even the device's `hello` (`esp_websocket_client.c` of [esp-protocols](https://github.com/espressif/esp-protocols) at fbfb738, read 2026-12-11). A device on it, which cannot tie its Pings to its `ping`s, sets `ping_interval_sec` instead far above any silence that the cloud lets a connection keep, a day say: the longest is the first, three intervals and the cloud's `hello_timeout`, which the device cannot know, and `schema.json` allows intervals of up to an hour. At most one of its Pings then falls in any such silence.
  - **The cloud sends neither Pings nor unsolicited Pongs,** since 3.11: only the client pings, as an MQTT client sends PINGREQ and its server only answers it, with PINGRESP ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.12, §3.13, read 2026-12-11). ai-cloud turns its server's own Pings off (uvicorn's `ws_ping_interval`, `entry/api.py`). A device, which counts nothing then, would otherwise have to count Pings that a stall of its own holds back for as long as the cloud keeps the connection, which the cloud times between the messages that it receives, not as a round trip: no count that the link could draw held them all.
  - **The cloud answers each Ping** with a Pong, or only the latest of those it has not answered yet (§5.5.2, §5.5.3). Each side ignores an unsolicited Pong, which needs no answer (§5.5.3). A Pong that answers none of a side's Pings is unsolicited.
  - **The cloud counts a device's Pings and unsolicited Pongs** at one a second, and lets through at once at least two `ping_interval`s of them, each rounded up to a whole second, and one more, 2 × ⌈`ping_interval`⌉ + 1: 41 at the starting point, the bound itself included, 9 at an interval of 3.75 s, and 3 at 0.2 s. Frames that a stall holds back come together, and the count refills only as fast as a device may ping:
    - **A device pings only from when it reads the cloud's `hello`, and only while it times its `ping`s,** and gives a connection up when a `ping` falls due, at the latest as it runs again, while the one before has had no `pong` ([Staying connected](#staying-connected)). A Ping that waits on the way holds back each `ping` behind it, the first of which falls due within an interval. So a device sends on a connection that holds its frames back for at most two intervals of running. A freeze can part the two, and what fell due in it goes as the device runs again, so each of them can start with a Ping, and each rounds up on its own. The Pings that a stall holds back, with the next on time after it, are then at most two intervals of them, each rounded up, and one more.
    - **So no stall, and no run of stalls,** closes a connection on which a device keeps to these rules. A count of two intervals only, as 3.4 to 3.10 had, refused the next Ping, on time, after a stall just short of them.
    - **The cloud may let more through,** which no device needs. The count follows `ping_interval` if it changes. Since 3.11: 3.4 to 3.10 let twice `ping_interval` through, 40, one short.
  - **Intermediaries** may split or join frames (§5.4). Over `wss://`, only one that ends TLS sees them, and that is the cloud's own (SEC-1): a side that closes past these rules makes sure that its intermediaries keep them. cloudflared passes a WebSocket on as bytes (`proxy/proxy.go`); Cloudflare's own page on WebSockets says nothing of frames (read 2026-11-22).
  - **Past them,** a side may close the connection with 1008, "policy violation" (§7.4.1): on a fragment under 1 KiB that is not its message's last, or, the cloud, on a device's Pings and unsolicited Pongs past that count. A message past 1 MiB still gets 1009 ([Sizes](#messages)). No `bye` can follow on that connection, and both sides end the session, as after a 1009: the device connects again after the backoff, for a new session.
  - Floods are made of such frames: empty HTTP/2 frames (CVE-2019-9518) and pings (CVE-2019-9512) held servers' CPU or memory ([Netflix](https://github.com/Netflix/security-bulletins/blob/master/advisories/third-party/2019-002.md)). HTTP/2 leaves the line to each implementation, since small frames have legitimate uses ([RFC 9113](https://www.rfc-editor.org/rfc/rfc9113), §10.5): Envoy closes at the second empty frame in a row (`max_consecutive_inbound_frames_with_empty_payload`, [Envoy](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/protocol.proto)), nginx once what it reads passes eight times its payload, plus 8 MiB (`ngx_http_v2.c`), and gRPC's servers past two pings sooner than they allow, with `too_many_pings` ([gRPC](https://github.com/grpc/grpc/blob/master/doc/keepalive.md)). A line that each receiver draws for itself closes some legal senders; the link draws it, for fragments on both sides, and since 3.11 for Pings on the cloud's, which alone receives them.
- **Order.** Messages arrive in the order sent, and each side handles them in that order.
- **Values** ([ADR-0004](../../docs/decisions/0004-conventions.md)): identifiers are UUIDs, made as UUIDv7 ([RFC 9562](https://www.rfc-editor.org/rfc/rfc9562), §5.7); instants are [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339), in UTC; durations are seconds; numbers are finite, since JSON has no NaN; languages are BCP 47 tags ([ADR-0002](../../docs/decisions/0002-languages.md)).
- **Validation.** Each side validates what it receives against [`schema.json`](schema.json) (SEC-14), and tells first whether it can answer it:
  - **A message that it can answer** is a JSON object, which every side can hold, whose `type` is a string, and whose `seq` is a number from 1 to 2<sup>53</sup> − 1, but in `hello`, `ping`, `pong`, `reconnect` and `bye`. One that fails gets an `error` `invalid_message` with that `seq` in `reply_to`, and is otherwise ignored; its number counts as handled, and the session goes on (REL-4).
  - **A frame that it cannot answer** ends the session with `bye` `invalid_message`: a binary frame; text that is not JSON, or not JSON that every side can hold; JSON that is not an object; an object without a `type` that is a string; a message of a numbered type without a `seq` that is a number; and a `hello`, a `ping`, a `pong` or a `reconnect` that fails. Such a frame has no number for an `error` to answer, and may have taken one: ignored, it would end the session later as `out_of_sequence`; counted, it could make the next message look like a duplicate, dropped unseen.
  - **Text that is not UTF-8** is refused below the messages: its receiver fails the connection, with WebSocket's 1007, "invalid frame payload data" ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), §8.1, §7.4.1). aiohttp and websockets do so as they read the message, before the application sees it (aiohttp 3.14.5's `_websocket/reader_py.py` and `client_ws.py`, websockets 17.3's `protocol.py`, read 2026-11-23), and so does the cloud ([ai-cloud#32](https://github.com/trungnguyen278/ai-cloud/pull/32), `entry/websocket.py`). No `bye` can follow on that connection, and both sides end the session, as after a 1009: the sender would send the same text again on a resumed one. The device connects again after the backoff, for a new session. Since 3.5.
  - **A frame that breaks WebSocket's own rules** is refused below the messages too: its receiver fails the connection, with WebSocket's 1002, "protocol error" ([RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), §7.4.1). Such a frame is masked when it should not be, or not when it should (§5.1); sets a reserved bit that no extension negotiated, or has an opcode that RFC 6455 does not define (§5.2); continues no message, or starts one before the last one's final fragment (§5.4); or is a control frame that is fragmented or holds more than 125 bytes (§5.5).
    - aiohttp and websockets close with 1002 on their own, as they read the frame, before the application sees it: websockets on all of these, aiohttp on all but the masking, which it does not check (aiohttp 3.14.5's `_websocket/reader_py.py` and `client_ws.py`, websockets 17.3's `frames.py` and `protocol.py`, read 2026-11-23).
    - Over `wss://`, a frame arrives as its sender's WebSocket, or the cloud's own intermediary, made it ([Frames](#messages)). The sender would make it again for the message that it sends again on a resumed session, and a resumed `hello` resets the backoff ([Reconnecting](#staying-connected)): the device would connect again every `reconnect_first` or sooner, without end.
    - No `bye` can follow on that connection, and both sides end the session, as after a 1007. The device connects again after the backoff, for a new session. Since 3.6.
    - MQTT 5 closes the connection on a Malformed Packet or Protocol Error too, but keeps the session, whose unacknowledged messages both sides send again on the next connection ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §4.13.1, §4.4). The link ends it, as it does after a 1009, for the reason above.
  - HTTP/2 draws the same line: an error tied to a stream resets that stream, and an error it cannot tie to one ends the connection ([RFC 9113](https://www.rfc-editor.org/rfc/rfc9113), §5.4). MQTT 5 ends a connection on a "Malformed Packet" ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §2.4), and Discord's gateway closes with "Decode error" ([Discord](https://docs.discord.com/developers/topics/opcodes-and-status-codes)).
  - A session that ends this way is no failure of REL-4: the device connects again after the backoff, for a new session.
- **Unknown content.** A side ignores message types and fields it does not know, so that a newer minor version can add them (REL-5). A `reason` it does not know, it takes as `error`.
- **Rates** (SEC-15). Each side limits what it takes from the other. The device handles up to `rate` messages a second, in bursts of up to `burst`; up to `backlog` more wait their turn, so a busy answer loses nothing. Past the backlog, it drops what comes, says so with `rate_limited`, and logs it.

| Type | From | Purpose |
|---|---|---|
| `hello` | both | Opens or resumes the session |
| `ping` | device | Keeps the connection alive, and says what the device received |
| `pong` | cloud | Answers a `ping`, and says what the cloud received |
| `reconnect` | cloud | The cloud is about to close this connection: resume on a new one |
| `bye` | both | Ends the session |
| `device.changed` | device | The owner changed the device's languages, time zone or allowed classes, or its updates changed (since 3.8), or its Drop In setting (since 3.15), or its set-up opened or closed (since 3.16); or it answers an update request (since 3.9), `drop_in.configure` (since 3.15) or `setup.open` (since 3.16) |
| `leave` | device | The device leaves its home, before its factory reset. Since 3.2. |
| `update.notice` | cloud | The device's channel offers it a release. Since 3.9. |
| `update.install` | cloud | Its owner asks the device to install an update now. Since 3.9. |
| `update.cancel` | cloud | Its owner cancels an install that waits. Since 3.9. |
| `update.configure` | cloud | Its owner turns the device's automatic updates on or off, or moves it to another channel. Since 3.9. |
| `drop_in.configure` | cloud | A person of its home turns the device's Drop In on or off ([Drop In](#drop-in)). Since 3.15. |
| `setup.open` | cloud | A person of its home asks the device to open set-up, to give it another network ([Opening set-up](#opening-set-up)). Since 3.16. |
| `mcp` | both | One MCP message: the cloud calls the device's capabilities |
| `event` | device | Something happened that the cloud subscribed to |
| `conversation.request` | device | Someone spoke to the device, which asks for a conversation |
| `conversation.start` | cloud | A conversation starts, and where its audio goes |
| `conversation.end` | both | The conversation is over |
| `error` | both | A message could not be handled |

The conversation's own messages travel in its room ([Turns and responses](#turns-and-responses)).

## The session

### `hello`

The device speaks first, as soon as the connection is open, and the cloud sends nothing before it:

```json
{"type": "hello", "protocol": "3.0",
 "device": {"kind": "robot", "model": "concept-v0", "software": "0.4.0"},
 "time": "2026-10-28T03:20:00.250Z", "time_zone": "Asia/Ho_Chi_Minh",
 "languages": ["vi", "en"], "allowed_classes": ["informational", "physical"],
 "conversations": true, "media": ["livekit"],
 "events": [{"name": "screen.touched", "description": "Someone touched the screen",
             "schema": {"type": "object", "properties": {"x": {"type": "number"}, "y": {"type": "number"}}}}]}
```

Its fields (`$defs/device_hello`):

| Field | Meaning |
|---|---|
| `protocol` | The version the device speaks, as `major.minor`. The major is the path's. |
| `device` | What the device is: its `kind`, such as `robot`; its `model`, as its maker names it; its `software` version, which SemVer orders ([Update required](#update-required)) |
| `time` | The device's clock |
| `time_zone` | The device's time zone, an IANA name (IO-1) |
| `languages` | The device's languages, in its owner's order: it shows the first ([ADR-0002](../../docs/decisions/0002-languages.md)) |
| `allowed_classes` | The safety classes its owner allows (SEC-8, SEC-9) |
| `conversations` | Whether it holds conversations: it streams what it hears, and plays the cloud's voice |
| `media` | The media it can use for conversations: `livekit` |
| `events` | The events it can send, each with a JSON Schema of its `data` (EXT-6). Events declared after the `hello` take effect at the next session, not at a resume. |
| `update` | Only from a device that updates itself: its updates ([Updates](#updates)). Since 3.8. |
| `drop_in` | Only from a device that takes Drop Ins: its Drop In setting ([Drop In](#drop-in)). Since 3.15. |
| `setup` | Only from a device that opens set-up on request: whether set-up is open on it ([Opening set-up](#opening-set-up)). Since 3.16. |
| `resume` | Only to resume: the session, and the last number received from the cloud |
| `conversation` | Only while the device is in a conversation: which one |

The cloud answers:

```json
{"type": "hello", "protocol": "3.0", "session": "01a18085-942c-78a0-9282-31c8cede2442",
 "resumed": false, "time": "2026-10-28T03:20:00.310Z", "ping_interval": 20,
 "conversations": true, "events": ["screen.touched"]}
```

Its fields (`$defs/cloud_hello`):

| Field | Meaning |
|---|---|
| `protocol` | The session's version: the major, and the lower of the two minors, which compare as numbers: 3.10 follows 3.9. A resumed session keeps its version. |
| `session` | The session's identifier, so that logs on both sides can be matched (OPS-3) |
| `resumed` | Whether the session goes on from before |
| `received` | Only when resumed: the last number received from the device |
| `time` | The cloud's clock (IO-14) |
| `ping_interval` | How often the device pings, in seconds |
| `conversations` | Whether the cloud holds conversations with the device. The session has conversations only if both sides say so. |
| `events` | The events the cloud subscribes to. The device sends only those, and only declared ones. |
| `choices` | In a session of 3.12 or later: the owner's choices that the cloud keeps, of those that the device's `hello` names in its `update`'s `defaults`, as `update` with a `channel`, an `automatic` or both ([A device that lost its data](#a-device-that-lost-its-data)); and, in a session of 3.15 or later, from a cloud of 3.15 to 3.17, the device's Drop In setting, as `drop_in` with `on`, when its `hello` names it a `default`, which a cloud of 3.18 never gives ([Drop In](#drop-in)). Absent when it keeps none of them. Since 3.12; `drop_in` from 3.15 to 3.17. |

- **A resuming `hello`** keeps the terms that the session's first `hello`s set: its version, the device's `device`, `conversations`, `media` and `events`, and the cloud's `conversations` and `events` ([Resuming a session](#resuming-a-session)).
  - **The device** sends them as it sent them then, but for its `events`, which the cloud does not read from a resuming `hello`: events declared since wait for a new session.
  - **A changed term:** a resuming `hello` whose `protocol`, `device`, `conversations` or `media` differ from those of the device's first `hello` in the session gets a new session. So does a resume on a cloud that no longer speaks the session's version. What each side kept was sent under those terms.
  - **The cloud** gives the session's version, `conversations` and `events` again in its resumed `hello`. It changes its subscription only in a new session: what the device sends again was sent under the old one, and leaving out a message would skip a number. Discord's gateway resumes with a token, the session and its sequence number, and none of the terms that its Identify sets, and Twitch's EventSub keeps a connection's subscriptions on the new one ([Discord](https://docs.discord.com/developers/events/gateway), [Twitch](https://dev.twitch.tv/docs/eventsub/handling-websocket-events/)).
  - **The other fields** apply as in any `hello`: the clocks, the cloud's `ping_interval` and `choices`, the device's `conversation`, and its `time_zone`, `languages`, `allowed_classes`, `update`, `drop_in` and `setup`, which replace the session's as a `device.changed` does, each only in a session whose `device.changed` carries it: `update` in one of 3.8 or later, `drop_in` in one of 3.15 or later, and `setup` in one of 3.16 or later. In a session of before, which a cloud of before began, nothing could correct such a field, since the device reports it in no `device.changed` and the cloud asks nothing of it there, so the cloud holds none of it for the device, as for a device that never sent it, until a session of that version begins; and it drops the update choices that it keeps, in a session of before 3.8 ([A device that lost its data](#a-device-that-lost-its-data)). Since 3.18; until then, the cloud took them all ([ADR-0035](../../docs/decisions/0035-fields-a-resumed-session-cannot-carry.md)). What the device then sends again is older, and it corrects them after it ([Resuming a session](#resuming-a-session)).
  - **A session older than both sides:** the cloud that resumes a session of a version below both its own and the `hello`'s ends it with `bye` `newer_version`, at the first moment, from the device's first `ping` on the resumed connection, when no conversation is open and it waits on the device for no answer, such as an MCP call's result or the answer to a relayed request; the device connects again for a new session of the newer version ([`bye`](#bye)). The device pings only after what it sends again and the `device.changed` that corrects its `hello` ([Resuming a session](#resuming-a-session)), so the `bye` crosses none of it, and the `ping` comes within an interval of the device's reading the cloud's `hello`. What the session cannot carry is so missing only until then, and the resume still kept what each side sent again. Discord's gateway likewise invalidates an active session, "requesting client action", and its client then sends Identify, not Resume ([Discord](https://docs.discord.com/developers/events/gateway-events), [Gateway](https://docs.discord.com/developers/events/gateway), read 2026-12-25). Since 3.18.
- **No answer.** Each side waits `hello_timeout` for the other's `hello`. Past it, it sends `bye` `no_hello` and closes the connection.
- **Between the `hello`s,** the device sends no message but a `bye`: the session's version, whether it resumes, and so its numbers, and its terms come in the cloud's `hello`. Written as a rule since 3.11.
- **Before the session's version is agreed:** a cloud reads the device's `hello` by the version that it names, or by its own, if lower ([A device that lost its data](#a-device-that-lost-its-data)). So the device's `hello` carries each field as every cloud of its major reads it: a field that a later minor added, which a cloud of before ignores ([Unknown content](#messages)), and a field whose meaning a later minor changed, as the minors before read it, which so far `progress` is ([Updates](#updates)). TLS 1.3 does the same: its ClientHello keeps the field that named the version at TLS 1.2's value, and its client SHOULD NOT send early data "absent knowledge that the server supports TLS 1.3" ([RFC 8446](https://www.rfc-editor.org/rfc/rfc8446), §4.1.2 and Appendix D.1, read 2026-12-23). Since 3.14.
- **Another message first.** Each side's first message is its `hello`, or a `bye` that ends the session before it. A first message of another type that a side can answer ([Validation](#messages)) ends the session at once with `bye` `no_hello`, without waiting for `hello_timeout`, and gets no `error`, even when it fails `schema.json`: no session holds it yet, with a version to read it by and numbers to go on from. Since 3.3.
  - MQTT 5 does the same: a client's first packet must be CONNECT, and a server closes the connection on a protocol error ([MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §3.1 and §4.13.1). The GraphQL over WebSocket protocol closes at once on an operation before its connection is acknowledged ([`PROTOCOL.md`](https://github.com/enisdenjo/graphql-ws/blob/master/PROTOCOL.md), `4401`). Both read 2026-11-20.
- **A `hello` that a side cannot read,** or that fails `schema.json`, gets `bye` `invalid_message`, as any frame that it cannot answer does ([Validation](#messages)).
- **Another major version** in a `hello` than in the path is refused with `bye` `unsupported_protocol`.
- **The conversation.** A device's `hello`, resuming or not, names the conversation that the device holds, if it holds one, and the cloud brings its own state in line:
  - **A conversation that the cloud no longer knows,** named by the `hello`, the cloud ends with `conversation.end` `lost`, unless the cloud's own `conversation.end` of it is among what the cloud sends again, which already ends it on the device.
  - **A conversation that the cloud holds with the device,** and that the `hello` does not name, the device has ended, and left its room, while its connection was down, before it sent that `hello` ([Resuming a session](#resuming-a-session)). The cloud ends it too, and sends nothing for it. What either side then sends again about it is a crossing ([Turns and responses](#turns-and-responses)). Since 3.10, in every session: a device of 3.9 names a conversation whenever it holds one.
  - **Unless the device has not yet received its `conversation.start`:** in a resumed session, one whose `seq` is past the device's `received`. The cloud sends it again, and the device takes it, refuses it, or ends it, as when it comes late ([Opening one](#opening-one)). A new session sends nothing again, so the cloud ends every conversation that its `hello` does not name.

### `device.changed`

When the owner changes the device's languages, time zone, allowed classes or Drop In setting, or when its updates change, or its set-up opens or closes, the device says what changed:

```json
{"type": "device.changed", "seq": 8, "languages": ["en", "vi"]}
```

A change to the allowed classes also changes the capabilities' catalogue, which MCP announces ([Capabilities](#capabilities-mcp)).

`update` comes whole, and replaces the one before ([Updates](#updates)). The device sends it only in a session of 3.8 or later: the schema of 3.7 asks a `device.changed` for languages, a time zone or allowed classes. A `device.changed` that answers the cloud's `update.install`, `update.cancel` or `update.configure` carries its `seq` in `reply_to`, and `update`, which `schema.json` requires of a `device.changed` with `reply_to` ([Update requests](#update-requests)). Since 3.9. One that answers `drop_in.configure` carries `drop_in` instead, which `schema.json` takes there too. The device sends `drop_in` in a `device.changed` only in a session of 3.15 or later, since the schema of 3.14 asks a `device.changed` for one of the fields before ([Drop In](#drop-in)). Since 3.15. One that answers `setup.open` carries `setup`, and the device sends `setup` in a `device.changed` only in a session of 3.16 or later, for the same reason ([Opening set-up](#opening-set-up)). Since 3.16.

### `leave`

Before its factory reset erases it, a device leaves its home, so that the app no longer lists it ([ADR-0015](../../docs/decisions/0015-factory-reset.md)). It sends `leave` in a session of 3.2 or later only, since an older cloud would ignore it (REL-5):

```json
{"type": "leave", "seq": 12}
```

- **A conversation** the device is in, it ends first, with `conversation.end` `user`.
- **The cloud removes the device,** as [removing it in the app](../app/README.md#removing-a-device) does: it revokes its registration, refuses its tokens and its assertions from then on, forgets its key, and deletes what it keeps of the device. It ends any conversation the device still has. What belongs to the home and its people stays ([ADR-0005](../../docs/decisions/0005-homes.md), decision 4). The app no longer lists the device.
- **Then it answers `bye` `left`,** once the device is out of its home and only then, and closes the connection. The device goes on with its reset. Should it not erase itself, it holds no registration any more, and offers set-up, as after `revoked` (PROV-3).
- **A cloud that fails to remove the device** answers `error` `internal`, and the session goes on. The device may send `leave` again.
- **An answer lost with the connection.** The device is out of its home once it gets `bye` `left`, or `bye` `revoked` from a removal in the app meanwhile, or `invalid_client` from the token endpoint. Until then, it asks again:
  - a resumed session sends `leave` again if the cloud had not received it, as it does any message ([Resuming a session](#resuming-a-session)), and a new session sends a new `leave`;
  - the first attempt to connect again does not wait for the backoff, but does wait for a `Retry-After` that the device was given. Those that follow keep to the backoff.
  - `invalid_client` here ends the leave, and the device goes on with its reset instead of offering set-up. The cloud keeps no record of the devices that left: as OAuth answers the revocation of a token that is already invalid as a success ([RFC 7009](https://www.rfc-editor.org/rfc/rfc7009), §2.2), the device takes the refusal as the outcome it asked for.
- **A reset cut short,** by a power cut for one, goes on at the next start. The device keeps that it is resetting before it sends `leave`, so that a restart after the cloud removed it leads to the erase, and not to set-up.
- **No outcome within `leave_timeout`,** from the moment the device asks, or no session of 3.2 or later: the device erases itself anyway, as one that is offline does, and its screen first says to remove it in the app ([ADR-0015](../../docs/decisions/0015-factory-reset.md), decision 3).

### `bye`

Before ending a session on purpose, a side sends `bye` (SES-7), then closes the connection:

```json
{"type": "bye", "reason": "stopping"}
```

| Reason | From | Then |
|---|---|---|
| `stopping`, `restarting` | device | The device stops, or restarts |
| `updating` | device | The device restarts for an update: into the version that it installed, once its `update` has said `restarting`, or to install it, once it has said `installing` ([Updates](#updates)). Said so since 3.14, where 3.8 said that the device installs an update, and as [`update.json`](examples/update.json) has shown since 3.8. |
| `replaced` | cloud | A newer connection of the device took over, with a new session. The device keeps to that one. A newer connection that resumes the session closes the older with 4000 instead ([Resuming a session](#resuming-a-session)). |
| `revoked` | cloud | The device is no longer registered. It forgets its session and its owner's update choices, and offers set-up (PROV-3; [Update requests](#update-requests)). |
| `left` | cloud | The device left its home, as its `leave` asked, and is no longer registered ([`leave`](#leave)). Since 3.2. |
| `update_required` | cloud | The device needs an update ([Update required](#update-required)) |
| `newer_version` | cloud | The session, resumed, is of a version below both the cloud's and the device's: the cloud ends it once quiet, for a new session of the newer version ([`hello`](#hello)). Since 3.18. |
| `no_hello` | both | The other side's `hello` did not come in time, or another message came before it ([`hello`](#hello)). Since 3.3 for the second. |
| `unsupported_protocol` | cloud | The `hello` named another major version than the path |
| `resume_failed` | device | The device cannot send again what the cloud asked for |
| `out_of_sequence` | both | A message skipped a number |
| `invalid_message` | both | A frame could not be answered: it could not be read, it had no number, or it was a `hello`, a `ping`, a `pong` or a `reconnect` that failed `schema.json` ([Validation](#messages)). Since 3.1. |

After any other reason, the device connects again after the backoff, for a new session. `bye` may add a `message`, for logs.

## Capabilities: MCP

The cloud drives the device through the device's capabilities (EXT-1…10). Every call comes on the control channel, whoever in the cloud makes it: the agent of a conversation, a reminder or the app. These are MCP tools, revision 2026-07-28, with the device as the MCP server and the cloud as the client. An `mcp` message carries exactly one MCP JSON-RPC message in `payload`:

```json
{"type": "mcp", "seq": 2,
 "payload": {"jsonrpc": "2.0", "id": 1, "method": "tools/list",
             "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                                  "io.modelcontextprotocol/clientCapabilities": {}}}}}
```

The device implements:

| Method | What it does |
|---|---|
| `server/discover` | Returns the supported MCP versions (`2026-07-28`), the server capabilities (`tools.listChanged`), and `serverInfo` in `_meta` |
| `tools/list` | Returns the catalogue in one page, sorted by name |
| `tools/call` | Runs a capability |
| `subscriptions/listen` | With `toolsListChanged`, acknowledges, then sends `notifications/tools/list_changed` whenever the catalogue changes (EXT-4) |
| `notifications/cancelled` | Cancels a call in progress, or ends a subscription |

- **Request metadata.** Every request carries `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities` in `params._meta`, as MCP requires. A request for another MCP version gets `UnsupportedProtocolVersion` (−32022).
- **Errors in the request.** A request whose parameters are malformed gets `InvalidParams` (−32602), and so does a call to a tool that is not in the catalogue.
- **Unknown methods** get `MethodNotFound` (−32601).
- **Results** come back in the `payload` of an `mcp` message whose `reply_to` is the request's `seq`.

Each tool definition carries two keys in `_meta`:

| Key | Meaning |
|---|---|
| `ai-platform/safety` | The capability's safety class: `informational`, `privacy`, `physical` or `system` (SEC-8) |
| `ai-platform/version` | The capability's version, an integer (EXT-7) |

**How the device enforces this:**
- It enforces the safety classes itself. A class its owner has switched off is left out of the catalogue (SEC-9), and a call outside the catalogue is refused like an unknown tool.
- Arguments that do not match the tool's `inputSchema` give a tool error (`isError: true`) whose text says what is wrong. MCP advises this, so that a language model can correct itself.
- A capability that fails, or does not answer within the device's time limit, also gives a tool error.
- **During a Drop In,** the device refuses each call of the `physical` and `privacy` classes with a tool error, as it refuses `physical` while its emergency stop is pressed (SEC-8): nothing moves for a Drop In, and no image leaves during one. Its catalogue does not change ([Drop In](#drop-in)). Since 3.15.
- Results carry `structuredContent` that matches the tool's `outputSchema`, and the same JSON as text.

What a device offers is its own. A robot's, for one, come from its modules, and a new capability needs no change here. Settings and updates are capabilities too (IO-12, IO-13): a device that the cloud may configure, or tell of an update, offers tools for them in the `system` class. It reports its updates in `update` ([Updates](#updates)).

## Events

The device sends an event only if the cloud subscribed to it in its `hello`:

```json
{"type": "event", "seq": 6, "name": "screen.touched", "time": "2026-10-28T03:20:12.800Z", "data": {"x": 0.42, "y": 0.61}}
```

`data` matches the schema the device declared for the event. Events that happen while the control channel is down may wait for it: a bounded number, the oldest dropped first (REL-3).

## Conversations

Only in a session with conversations (see [`hello`](#hello)).

### Opening one

**The device opens one** when someone speaks to it:
1. On the wake word, a touch or a button, it shows at once that it listens (PERF-1), and keeps what it hears from then on.
2. It asks for a conversation, with an identifier it makes:
   ```json
   {"type": "conversation.request", "seq": 7, "conversation": "01a18086-9160-765a-a90f-9dd0604d45f2",
    "trigger": "wake_word", "context": {"battery": 82.0, "charging": false}}
   ```
   - `trigger` is `wake_word`, `touch` or `button`.
   - `context` is a snapshot of the device (IO-4): `battery` (percent) and `charging`, each `null` when unknown. Later minor versions may add fields.
3. The cloud answers with `conversation.start`, or with an `error`: `limit_reached` when a budget or a quota is spent, or `unavailable` when it cannot talk now. Either may give `retry_after`, in seconds.
4. After an error, with no answer within `start_timeout`, or while its control channel is down, the device gives a cue of its own, without words ([ADR-0002](../../docs/decisions/0002-languages.md), decision 5), and drops what it kept. Without an answer, it also sends `conversation.end` `no_answer`, but not while it knows that its control channel is down and has not sent its next `hello`, in a session of 3.10 or later ([Resuming a session](#resuming-a-session)).
   - **A late `conversation.start`** for a request that the device gave up is a crossing when the device sent its `conversation.end`. When it did not, as while its control channel was down, the device sends that end then, `no_answer`, so that the cloud does not hold the conversation: a resumed session sends the request again, and the cloud may open the conversation only after the `hello` that named none. Since 3.10.

**The cloud opens one,** such as for a reminder, with a `conversation.start` of its own:
- It asks the device to listen (`listen: true`) only when it wants an answer, and the device's owner allows the `privacy` class: a conversation the cloud opens is in it (SEC-8). A device refuses one it may not listen to, with the error `not_allowed`, and the cloud may open it again without listening.
- With `listen: false`, the device plays the cloud's voice and sends nothing. A wake word ends that conversation, and opens a new one.
- A device already in a conversation refuses with `busy`. When both sides open one at once, the device's wins: it refuses the cloud's.
- **A Drop In** is one that the cloud opens for a person of the home, with `listen: true` and `drop_in` ([Drop In](#drop-in)). Since 3.15.

```json
{"type": "conversation.start", "seq": 3, "reply_to": 7, "conversation": "01a18086-9160-765a-a90f-9dd0604d45f2",
 "listen": true, "media": {"livekit": {"url": "wss://media.cloud.example", "token": "eyJhbGciOiJIUzI1NiIs..."}}}
```

Its fields (`$defs/conversation_start`):

| Field | Meaning |
|---|---|
| `conversation` | The device's identifier, for one it asked for; the cloud's, for one it opens |
| `listen` | Whether the device streams what it hears |
| `media` | Where the conversation's audio goes: one of the media the device offered in its `hello` |
| `drop_in` | Only in a Drop In: the person who drops in, by their `identity` in the room and their `name` in the home ([Drop In](#drop-in)). Since 3.15. |

### The room

`media.livekit` gives a LiveKit server and a token for the conversation's room. The token names the room and the device's identity, and lets the device publish a microphone and data, and subscribe.

- **Joining.** The device joins at once: the token may expire soon after. The server's address follows SEC-1: `wss://`, or `ws://` to the device itself, for development.
- **Its microphone,** when `listen` is true, is a track of source `microphone`. Only agents may subscribe to it, as the device sets before it publishes the track (PRIV-1); in a Drop In, only the person that it names ([Drop In](#drop-in)).
- **It listens only to agents.** It plays audio, and takes the conversation's messages, only from participants of kind `agent`, which only the cloud's tokens can make (SEC-7). It ignores, and logs, anything else in the room. A Drop In names the one participant that it plays instead, and has no messages.
- **The audio heard before the agent.** The device keeps what it hears until an agent subscribes to its microphone. It then sends that audio to the agent as LiveKit's pre-connect audio: a byte stream on the topic `lk.agent.pre-connect-audio-buffer`, with the attributes `trackId` (its microphone's track), `sampleRate` and `channels`, holding 16-bit PCM. LiveKit's agents put that audio before the track's, so that no word is lost ([LiveKit](https://docs.livekit.io/agents/multimodality/audio/)). The device then feeds the track live. A Drop In sends nothing heard before.
- **No agent.** If no agent subscribes within `agent_timeout`, or the agent leaves and none comes back within it, the device ends the conversation with `no_agent`. A Drop In waits for its person instead, and ends `no_person`.
- **The format** is Opus, negotiated by WebRTC through SDP ([RFC 7874](https://www.rfc-editor.org/rfc/rfc7874)). This settles NEG-1 to NEG-6 of the requirements without a scheme of our own.
- **A lost room.** LiveKit resumes after a short loss. When it cannot, or disconnects the device for any reason but the next one, the device ends the conversation with `media_lost`.
- **A room that the cloud closed,** a Drop In's too, is an end, not a loss. LiveKit then disconnects the device with the reason `ROOM_DELETED`, "RoomService.DeleteRoom was called" ([LiveKit's protocol](https://github.com/livekit/protocol/blob/91582ac/protobufs/livekit_models.proto), `DisconnectReason`, read 2026-12-30), which only the cloud can call: the device's token does not allow it. Since 3.19, in a session of any version:
  - **The device waits for the reason.** It streams nothing more, shows that it no longer listens (PRIV-1), with a Drop In's sign gone too, and tells the person of no loss. It waits up to `end_timeout` for the cloud's `conversation.end`, which may still be on its way on the control channel, and takes it as any other. Meanwhile it still holds the conversation, so a `hello` that it sends names it, and the cloud answers with its end.
  - **With no end within `end_timeout`,** the device ends the conversation itself, `media_lost`, as after a loss. It does so at once, and without telling the person, when someone speaks to it meanwhile, after a Drop In too, and opens the new conversation. What ends a conversation on the device, such as the mute or a factory reset, ends this one too.
  - **The cloud owes the order:** it ends a conversation before it closes its room, never by closing it, and sends the `conversation.end` at once. It closes the room as soon as the device has left it. If the device has not, it closes it `close_delay` after the end, since a device of 3.18 or before takes the closing for a loss. A Drop In's room it closes at once, so that nobody hears the device past the end (PRIV-1).
  - [`room-closed.json`](examples/room-closed.json) shows one.
- **A lost control channel** does not end the conversation: its audio, its turns and its answers go on in the room. Calls to the device wait for the session to resume, and a new session's `hello` names the conversation.

### Turns and responses

The device streams what it hears for the whole conversation. The agent decides where the user's turns begin and end, and says so in the room; the device shows it on its face.

```mermaid
sequenceDiagram
    participant D as Device
    participant A as Agent, in the room
    participant C as Cloud, on the control channel
    D-->>A: what the user says
    A->>D: turn.start
    A->>D: turn.speech_end
    A->>D: response.start, response.text
    A-->>D: its voice
    C->>D: mcp: tools/call screen.show_expression
    D->>C: mcp: result
    A->>D: response.end
    Note over D,A: more turns, until a silence or a goodbye
    D->>C: conversation.end
```

**In the room.** The conversation's messages go between the device and the agent:
- **Shape.** Each is one LiveKit text stream on the topic `conversation`, sent to the other's identity only: a JSON object with a `type`, in UTF-8, up to 1 MiB.
- **No numbers.** The room keeps its messages in order, and they end with the conversation, so they have no `seq`.
- **Validation.** The device validates what the agent sends against `$defs/from_agent` of [`schema.json`](schema.json), and the agent what the device sends against `$defs/from_device_in_room`. A message that fails is ignored and logged: the room has no `error`. The device takes from the agent the same rates as on the control channel (SEC-15).
- **Unknown content** is ignored, as on the control channel.

| Type | From | Purpose |
|---|---|---|
| `turn.start` | agent | The user started speaking |
| `turn.speech_end` | agent | The user has finished speaking, and the cloud answers |
| `turn.cancel` | agent | The turn is dropped: it gets no answer |
| `response.start` | agent | An answer begins; its voice follows on the agent's track |
| `response.text` | agent | The answer's text, piece by piece |
| `response.end` | agent | The answer is complete |
| `response.stop` | agent | Stop playing the answer, now |
| `response.interrupted` | device | The user spoke over the answer |

- **Turns.** The agent announces a turn with `turn.start` when the user starts speaking, with an identifier that it makes. It then closes the turn with exactly one of two messages ([ai-robot ADR-0012](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0012-end-of-speech.md), [ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), decision 1). [`turns.json`](examples/turns.json) shows each case.
  ```json
  {"type": "turn.speech_end", "turn": "01a18086-9854-7225-8534-4e2bfd22bb42"}
  ```
  - **`turn.speech_end`: the cloud takes the turn.** The user has finished speaking, and an answer comes. The cloud sends it once it knows both, not as soon as the user falls silent. The device then shows that it thinks, until the answer.
  - **`turn.cancel`: the cloud drops the turn,** which gets no answer. It comes instead of `turn.speech_end`, so only before the turn's `response.start`: an answer that has begun is stopped with `response.stop`. Unless it plays an answer, the device shows again that it listens, with no sound, no words and no cue for the drop.
  - **Neither comes** for a turn that is still open when the conversation ends or a new `turn.start` comes, which ends it (SES-8).
- **A turn that is taken gets one answer, even one with no voice.** When the model has nothing to say, as after a call to a capability, the agent sends the turn's `response.start` and `response.end` with nothing between, and the device stops thinking. Only the conversation's end or a new turn can come before the answer.
- **Why a turn is dropped** is the `reason` of `turn.cancel`. The device does the same for each, and for one that it does not know: what follows is the cloud's to do.

  | Reason | The turn | The conversation |
  |---|---|---|
  | `noise` | Held no words, such as a cough, or the cloud knew of none by the end of `answer_wait` | Goes on, until `idle` |
  | `not_for_device` | Held words, which the cloud judged not meant for the device | Goes on, until `idle`; but when it is the first turn of a conversation that the device opened, the cloud ends it, `done`, unless a later turn has begun |
  | `unfinished` | The user stopped midway, and did not go on within `input_wait`. Since 3.19. | The cloud does not end it, even after its first turn. It goes on until `idle`, which the turn may have used up ([What counts as silence](#what-counts-as-silence)) |

- **A turn does not stay open while nobody speaks.** One of two waits of the cloud bounds it at a time, each from the end of the user's speech:
  - `answer_wait`, for its model to begin an answer, or to say that it waits for the user to go on;
  - `input_wait`, in its place, once the model says so, such as after "what's the weather in…". When the model says so only after `input_wait` has passed, the cloud drops the turn at once. A model that says again that it waits does not make the wait longer. What the user says within it belongs to the same turn, with no new `turn.start`, and when they stop, `answer_wait` runs again, from the end of what they said.
- **Answers.** The agent answers with a response. Its voice plays on the agent's track, from about `response.start` to about `response.end`:
  ```json
  {"type": "response.start", "response": "01a18086-9e30-…", "turn": "01a18086-9854-…", "language": "en"}
  {"type": "response.text", "response": "01a18086-9e30-…", "delta": "It is sunny in Hanoi, "}
  {"type": "response.end", "response": "01a18086-9e30-…"}
  ```
  - `turn` is `null` for an answer that no turn asked for, such as a reminder in a conversation the cloud opened, or what the model says of a call's result once the turn's answer has ended. Such an answer closes no turn: one that is open stays open.
  - `language` is the answer's language: the one the user spoke, among the device's.
  - `response.text` gives the text of the speech in pieces, `delta`, for the screen and the logs.
  - The agent may call capabilities during an answer, such as an expression while it speaks. Its calls go on the control channel, as every call does ([Capabilities](#capabilities-mcp)).
- **Stopping.** `response.stop` asks the device to stop playing at once, and to drop what it still holds. The agent stops its voice too.
- **Barge-in.** When the user speaks over an answer, the device stops playing at once, on its own (PERF-3), and sends `response.interrupted`. The agent stops its voice and forgets what was not played: it knows what it sent, and when.
- **One turn and one response at a time** in a conversation (SES-8). A new one ends the one before, as if it had ended.
- **Crossings.** A message about a turn, a response or a conversation that has ended is ignored, not refused: it may have crossed the end on its way.

### Ending

Either side ends a conversation with `conversation.end` and a `reason`, on the control channel. Both then leave the room, and the device stops streaming at once (PRIV-1).

```json
{"type": "conversation.end", "seq": 9, "conversation": "01a18086-9160-765a-a90f-9dd0604d45f2", "reason": "idle"}
```

| Reason | From | When |
|---|---|---|
| `done` | cloud | The exchange is over |
| `user` | both | The user ended it: in words, which the cloud understood, or with a touch |
| `idle` | device | Nobody spoke for `idle` seconds, neither the cloud nor the user in a turn that the cloud took ([What counts as silence](#what-counts-as-silence)) |
| `longest` | device | The conversation lasted `longest` seconds |
| `muted` | device | The user muted the microphone |
| `limit_reached` | cloud | A budget or a quota ran out |
| `no_answer` | device | The cloud did not answer the request in time |
| `no_agent`, `media_lost` | device | See [The room](#the-room) |
| `no_person` | device | The person of a Drop In did not come, or left ([Drop In](#drop-in)). Since 3.15. |
| `not_allowed` | both | What allowed a Drop In went: the device's setting or its `privacy` class, or, for the cloud, the service's switch, the person's place in the home, the session of their app or the device's place in the home ([Drop In](#drop-in)). Since 3.15. |
| `lost` | cloud | The cloud no longer knows the conversation |
| `error` | both | Anything else |

The device ends a conversation on its own after `idle` or `longest`, whatever the cloud does, so that audio never leaves it for longer than its settings allow (PRIV-1). It does so while its control channel is down too, and then sends no `conversation.end`: its next `hello` names no conversation, which ends the cloud's. When it ends one after a `hello` that named it, it sends its `conversation.end` once the `hello` exchange is complete ([Resuming a session](#resuming-a-session)). A Drop In ends after `longest`, and not after `idle`.

#### What counts as silence

For `idle`, the device adds up the silence since the end of the last answer, one with no voice included, or since the opening while none has come ([ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), decision 1.5):
- **It ends no conversation for a silence** while it plays an answer, while a turn is open, or while a turn that was taken waits for its answer, however slow a call to a capability is.
- **A turn that was taken** is not silence.
- **A turn that was dropped** is silence, whole, whatever the reason: from its `turn.start`, or from the end of the last answer when that came later. So is one that a new `turn.start` ended while it was still open, since nobody was answered. So a television that the cloud never answers ends the conversation `idle` after the last answer, or, when a turn is open then, as soon as one is dropped, and at `longest` if none ever is. An `unfinished` turn can end it the same way, as it is dropped.
- **What the device itself hears outside the turns,** it judges on its own side (decision 2 there).

### Drop In

A person of the home drops in on a device from the app, as on Alexa: the device plays their voice, and they hear what it hears, with no one to accept, no agent, and nothing of it kept ([ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), decision 5; [ADR-0027](../../docs/decisions/0027-drop-in.md)). Only in a session of 3.15 or later, with a device that sends `drop_in`. [`drop-in.json`](examples/drop-in.json) shows one. Since 3.15.

**Its setting.** A device that takes Drop Ins holds a setting of its own, off until it is turned on, and takes one only while both this setting and its `privacy` class allow it:

```json
{"type": "drop_in.configure", "seq": 40, "on": true}
{"type": "device.changed", "seq": 21, "reply_to": 40, "drop_in": {"on": true}}
```

- **The device reports it** in `drop_in`, with `on`: in its `hello`, which a cloud of before ignores ([Unknown content](#messages)), and, in a session of 3.15 or later, in a `device.changed` whenever it changes. A device that takes no Drop In sends no `drop_in`.
- **`drop_in.configure`**, with `on`, which the cloud relays from the app: on and off, for the home's owner and its members ([the app API](../app/README.md#dropping-in)). The cloud sends it only in a session of 3.15 or later, to a device whose latest `hello` carries `drop_in`. The device sets the setting, keeps it across its restarts and its updates, and answers with a `device.changed` that carries `drop_in`, the same when it already held that value, so that a request repeated after a lost answer finds what the first one did. A device that takes none, should one reach it, answers `error` `not_supported`. The cloud waits for the answer, and a late one or a lost connection does to it what they do to an update request's ([Update requests](#update-requests)).
- **On the device itself,** the setting is turned off among the device's own settings, and never on: anyone at the device can open them, and a person of the home turns it on only in the app, behind the phone's lock ([ADR-0027](../../docs/decisions/0027-drop-in.md), decision 1.2). The device reports it in a `device.changed` without `reply_to`.
- **Turned off,** on the device or by request, it ends a Drop In under way, `not_allowed`.
- **Its default, and its give-back.** `default: true` says that the device holds the setting only as its default, off, because it lost its data or was never given it, as `update`'s `defaults` does ([A device that lost its data](#a-device-that-lost-its-data)). The cloud keeps no Drop In setting to give back, and gives none back: a device that loses its data starts from off, and a person of the home turns Drop In on again in the app, since a turn-off on the device, made offline or in a session of before 3.15, may never have reached the cloud, and the device no longer remembers it (PRIV-1), as an Echo's reset erases its settings ([Amazon](https://digprjsurvey.amazon.com/csad/help/node/GD6UU5LZMGTZ5EF2), read 2026-12-25). Since 3.18. A cloud of 3.15 to 3.17 kept the value that the device last reported without `default`, and gave it back in its `hello`'s `choices`, as `drop_in` with `on`, to a device whose `hello` named its setting a default, in a session of 3.15 or later; the device takes such a value back as it takes its update choices back, unless it was turned off on the device since, and then reports it without `default`.
- **It goes with the registration,** as the owner's update choices do: a device that forgets its session, on `revoked` or on the token endpoint's `invalid_client`, sets it back to its default.

**Opening one.** The cloud opens a Drop In with a `conversation.start` that has `listen: true` and `drop_in`:

```json
{"type": "conversation.start", "seq": 41, "conversation": "01a2a25c-7ce0-7dcf-a230-f1a073f8a5f7",
 "listen": true, "media": {"livekit": {"url": "wss://media.cloud.example", "token": "eyJhbGciOiJIUzI1NiIs..."}},
 "drop_in": {"identity": "person-01a1a592-7000-7a3e-9b51-4c7d2e8f6a13", "name": "Linh"}}
```

- **`drop_in`** names the person: `identity`, the identity in the room that the cloud gives the token of their app, and `name`, their name in the home, which follows the rules of a [name](../app/README.md#names).
- **The cloud opens one** only while the service allows Drop In, for a person of the home with an account, in a session of 3.15 or later, on a device whose latest `drop_in` is on and whose `allowed_classes` holds `privacy` ([the app API](../app/README.md#dropping-in)).
- **The device decides,** whatever the cloud says: it refuses a Drop In with `not_allowed` while its `privacy` class or its setting is off, or while it is muted, and with `busy` while it is in another conversation, a Drop In included. Its `message` does not say which guard refused, so that the person learns no more than that the device takes none now (ADR-0027, decision 5.2). A device that takes none, should one reach it, refuses it with `not_supported`.

**What the device plays and shows.**
- **A chime first:** the device joins the room at once, and plays a chime and shows its sign before it publishes its microphone, so that nothing it hears leaves before the chime.
- **Its sign,** for as long as the Drop In lasts: that a Drop In is live, the person's `name`, and that it listens (PRIV-1), on its face, and on a light if it has one. It shows the name as every side shows one ([Names](../app/README.md#names)).

**Its room** is a conversation's ([The room](#the-room)), but:
- **The person alone:** the device lets only the participant that `identity` names subscribe to its microphone, with LiveKit's subscription permissions by identity ([LiveKit](https://docs.livekit.io/transport/media/publish/)), and plays the audio of that participant only, whatever its kind. It ignores, and logs, anyone else, agents included. Only the cloud's tokens make participants (SEC-7), so the identity that the cloud names is the person's.
- **No agent, and no turns:** the room carries no messages, and no pre-connect audio. What the device hears before the person subscribes it drops, and it then feeds the track live.
- **Sound only:** the device publishes no camera track, and plays no video (ADR-0027, decision 4).
- **No person:** the device waits for the person to subscribe within `agent_timeout`, and ends the Drop In with `no_person` past it, or when they leave and do not come back within it.
- **While it lasts,** the device refuses the `physical` and `privacy` calls ([Capabilities](#capabilities-mcp)), and opens no conversation of its own: one at a time (SES-8).

**Its end,** with `conversation.end` ([Ending](#ending)):
- **the device's:** `user` on a touch, `muted` on the mute, `longest`, `not_allowed` once its setting or its `privacy` class is turned off, `no_person` and `media_lost`; never `idle`, since a call between people has its silences;
- **the cloud's:** `user` when the person hangs up or the home's owner deletes its record, and `not_allowed` once the service's switch is turned off, the person leaves the home or is removed from it, the session of their app ends, or the device is removed from its home, which it sends before the `bye` `revoked`. It ends so too a Drop In that the device has not joined yet ([the app API](../app/README.md#dropping-in)).

**Prior art** (read 2026-12-23): on Alexa, "the light indicator on your Echo pulses green and the audio or video connection to the person calling you begins automatically", and Drop In is turned on or off for each device ([Amazon](https://digprjsurvey.amazon.com/csad/help/node/GS3WRTSRKD2U6MCK)); Amazon said in 2017 that one dropped in on would "first hear a 'chime'". [ADR-0027](../../docs/decisions/0027-drop-in.md) compares Google's and Apple's.

## Errors

```json
{"type": "error", "seq": 4, "reply_to": 9, "code": "not_allowed",
 "message": "the owner does not allow the cloud to listen"}
```

| Code | Meaning |
|---|---|
| `invalid_message` | The message failed `schema.json` ([Validation](#messages)) |
| `unknown_conversation` | The message names a conversation the receiver does not know |
| `not_allowed` | The device's owner does not allow it (SEC-9); for a Drop In, its `privacy` class, its setting or its mute does not, which the error does not tell apart (since 3.15) |
| `busy` | The device is in another conversation |
| `limit_reached` | A budget or a quota is spent. `retry_after` may say when to try again. |
| `unavailable` | The cloud cannot hold a conversation now. `retry_after` may say when to try again. |
| `rate_limited` | The sender sent too many messages; some were dropped |
| `update_unavailable` | The device's channel does not offer it the version asked, now. Since 3.9. |
| `update_in_progress` | The device has started an install: of another version, for `update.install`; of that version, which can no longer be cancelled, for `update.cancel`. Since 3.9. |
| `unknown_channel` | The device cannot follow the channel asked. Since 3.9. |
| `not_supported` | The device does not take this request: an update request, for a device that does not update itself. Since 3.9. Or `drop_in.configure` or a Drop In, for a device that takes no Drop In. Since 3.15. Or `setup.open`, for a device that does not open set-up on request. Since 3.16. |
| `internal` | The receiver failed to handle a valid message |

An error answers a numbered message, whose `seq` it carries in `reply_to`. A frame that has no number to answer ends the session with `bye` `invalid_message` instead, a message too large with WebSocket's 1009, text that is not UTF-8 with its 1007, frames past the link's rules with its 1008, and a frame past WebSocket's own with its 1002 ([Validation, Sizes and Frames](#messages)). A code a side does not know, it takes as `internal`.

## Updates

A device that updates itself reports its updates in `update`: in its `hello`, and whenever they change, in `device.changed` (IO-8, OPS-1; [ADR-0016](../../docs/decisions/0016-device-updates.md)). The cloud keeps the latest, with only the fields of `update` and `install` that it knows: it drops any other, so that what it keeps of a device, and what the app reads of it, stays bounded (SEC-14). Since 3.8.

```json
{"type": "device.changed", "seq": 14,
 "update": {"channel": "stable", "automatic": true, "available": "0.8.0",
            "install": {"version": "0.8.0", "state": "installing", "progress": 42}}}
```

The fields of `update` (`$defs/update`):

| Field | Meaning |
|---|---|
| `channel` | The update channel that the device follows, such as `stable` or `beta` |
| `channels` | The channels that it can follow, which its configuration names, `channel` among them. Since 3.9. |
| `automatic` | Whether it installs updates by itself, as its owner allows. An update that the cloud requires, it installs by itself either way ([Update required](#update-required)). |
| `available` | The newest version that its channel offers, when newer than its `software`. Absent when there is none, or before the device has looked. |
| `install` | An install under way, or the last one, if it failed: its `version`, its `state`, its `waiting_for`, its `progress` and its `error` |
| `defaults` | Its owner's choices, of `channel` and `automatic`, that it holds none of: those that it holds only as its defaults, because it lost its data or was never given them. Absent when it holds each as its owner's. The cloud never takes them as its owner's ([A device that lost its data](#a-device-that-lost-its-data)). Since 3.12. |

An install's `state`:

| State | Meaning |
|---|---|
| `waiting` | Told to install, the device waits for a state that it judges safe (SEC-8): at first, or after a pause (below) |
| `downloading` | It downloads the update, to install it next |
| `installing` | It installs the update. A device that streams its update goes straight to `installing`, and so does one that already holds it whole. |
| `restarting` | It restarts into the new version, on trial |
| `failed` | The install failed, and `error` says why |

- **`waiting_for`**, with `waiting` only, says why the device waits, so that the app can say it ([ADR-0016](../../docs/decisions/0016-device-updates.md), decision 9): `idle`, until it has finished what it does, such as a conversation or a movement; `charger`, until it is on its charger. The device gives the first that holds it. Since 3.9.
- **A pause,** since 3.13: an install goes back to `waiting`, with its `waiting_for`, when the device pauses it, as the robot does ([ai-robot ADR-0029](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0029-download-then-install.md), decisions 3 and 5):
  - **from `downloading`,** when the device leaves the state that it judges safe, as when someone talks to it, or restarts: it keeps what it has downloaded, and goes on from there once back in that state;
  - **from `installing`,** once an install, when a restart, such as a power cut, stopped a write that the device cannot pause: it installs again from the start in its next safe state, and a second such stop fails the install, with `install_failed`.
  - **Back in `waiting`,** it is an install that waits, for each of its owner's requests and each rule that drops one ([Update requests](#update-requests)): `update.cancel` drops it, and `update.install` of another version replaces it. It starts again as any install that waits starts ([Reading the file](../updates/README.md#reading-the-file)), to `downloading`, or straight to `installing` when the device already holds the whole update.
  - **In a session below 3.13** too, a pause is a wait as 3.12 has it.
- **`progress`** is how far the install is in its present state, in whole percent from 0 to 100, when the device knows it: in `downloading`, how much of the update the device holds, so that a download resumed after a pause goes on from there; in `installing`, how far the install itself is. In a session of 3.13 or later, no other state carries it, since it measures none: written since 3.14, of 3.13's text. The device sends it each time it changes, so at most 101 times each time the install enters a state, and again after a `hello` that left it out (below). Since 3.13: in a session below, the device follows 3.12: `progress` is how far the install is, at most 101 times an install, pauses included, and a device that cannot tell, such as one that downloads first, sends none.
  - **In its `hello`,** since 3.14, a device sends `progress` only as every version since 3.8 reads it, since a cloud of 3.12 or before reads the `hello` by its own version ([`hello`](#hello)): with `installing`, from a device that does not download its update first. One that downloads first sends none there. In a session of 3.13 or later, once it has read the cloud's `hello`, it then reports its `update` in a `device.changed` without `reply_to`, with its progress, if it knows it, as it corrects what changed while its connection was lost: after what it sends again of a resumed session ([Resuming a session](#resuming-a-session)), and in the report of the choices that it takes back, if it takes any ([A device that lost its data](#a-device-that-lost-its-data)). [`update-hello.json`](examples/update-hello.json) shows it, with a cloud of 3.12 too.
  - **A device of 3.13** sends `progress` in its `hello` as 3.13 counts it, which a cloud of 3.12 reads as how far the install is, until the device next reports its `update`.
- **`error`**, with `failed` only:
  - `download_failed`: the update could not be downloaded;
  - `invalid_update`: its signature or its digest does not match, it is for another device, it is older than the device's software, or its version is not the release's (SEC-11; [Trusting an update](../updates/README.md#trusting-an-update));
  - `install_failed`: it could not be installed;
  - `rolled_back`: the version did not start, and the device went back to the one before: on trial, after its install, or, since 3.12, once the device had committed it, a fallback (below).
- **`available` and an install's `version`** are SemVer 2.0.0's, as `schema.json`'s pattern reads them ([Update required](#update-required)). A device leaves out of `update` a version that SemVer cannot read, which it cannot order: a message that holds one fails `schema.json`.
- **A success leaves no state:** `install` leaves `update`, and the device's next `hello` names the new version in `software`.
- **A failure stays,** across the device's restarts, until another install takes its place in `install`, so that the cloud sees the last error (OPS-1).
- **A fallback:** a device whose committed version stops starting may go back to the version before, as the robot does when its boots keep failing ([ai-robot ADR-0025](https://github.com/trungnguyen278/ai-robot/blob/9fff19d8957bce76f1fcacdf2f0444093b97cdd0/docs/decisions/0025-power-loss.md), decision 2). It reports the version that it left as its last install, `failed` with `error` `rolled_back`, as after a trial that failed, and keeps it as any failure; its next `hello` names the version that it went back to in `software`. That version does not install again by itself, only a newer one, and its owner may still ask for it ([ai-robot ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), decision 8). A fallback to the same version, as on a device whose two copies of its software hold one version, leaves no version, and reports nothing; one that also loses the device's data loses the failure with it ([A device that lost its data](#a-device-that-lost-its-data)). Since 3.12, in any session that carries `update` ([ADR-0023](../../docs/decisions/0023-a-device-that-lost-its-data.md), decision 2).
- **A `state` that the cloud does not know** is one under way, an `error` that it does not know is a failure, and a `waiting_for` that it does not know is a wait (REL-5).
- **Codes, versions and numbers only:** `update` carries no content (PRIV-5).

### Update notices

The cloud tells a device of a release on its channel once it learns of it, so that the device need not wait for its next check (IO-13; [ADR-0017](../../docs/decisions/0017-update-channels.md)). It reads the channel files that devices read every `channel_check` ([the update channels](../updates/README.md)), from addresses in its configuration, and chooses for each device as the device does ([Choosing a release](../updates/README.md#choosing-a-release)): from the `kind`, `model` and `software` of its `hello`, and the `channel` of its `update`. It chooses what the device reports as `available`, whatever the release's phase ([Phased releases](../updates/README.md#phased-releases)).

```json
{"type": "update.notice", "seq": 21, "channel": "stable", "version": "0.8.0"}
```

Its fields (`$defs/update_notice`):

| Field | Meaning |
|---|---|
| `channel` | The channel whose file offers the release |
| `version` | The version that the file offers the device |

- **When:** in a session of 3.9 or later, when the version chosen is above the device's `available`, or the device reports none: once the cloud learns of the version, and after each `hello`, the resuming ones included. The cloud sends each version at most once a session.
- **The device reads its channel's file at once,** as when its owner asks ([Reading the file](../updates/README.md#reading-the-file)), and acts on what the file offers it, never on the notice, which it does not trust (SEC-11). It ignores a notice of another channel than the one it follows, or of a version that it already knows. It answers none: what the file offers, it reports as `available`, with `device.changed`.
- **IO-13's update notice** is thus in three places: the version in the notice; the bundle's address, size and digest in the channel file; and its signature in the bundle, which the device verifies before it installs it ([Trusting an update](../updates/README.md#trusting-an-update)). A notice that carried them would need trusting as the file does not, and would race the file.
- **Prior art:** Mender's server tells its client to check for an update at once (`check-update`, [Mender](https://github.com/mendersoftware/mender-server/blob/main/backend/docs/api/deviceconnect/management_v1.yaml), read 2026-12-02), and the client then asks for its deployment as it does at each check.

### Update requests

Its owner asks a device, from the app, to install an update now, to cancel it while it waits, to turn its automatic updates on or off, or to follow another channel ([the app API](../app/README.md#updating-a-device); [ADR-0016](../../docs/decisions/0016-device-updates.md), decision 9). The cloud relays each request in the device's session, in a session of 3.9 or later, to a device that updates itself: one whose latest `hello` carries `update`. It answers the app itself for any other ([the app API](../app/README.md#updating-a-device)). The device answers it at once, without waiting for the install: with a `device.changed` that carries the request's `seq` in `reply_to` and its whole `update` as the request leaves it, or with an `error`.

```json
{"type": "update.install", "seq": 22, "version": "0.8.0"}
{"type": "device.changed", "seq": 15, "reply_to": 22,
 "update": {"channel": "stable", "channels": ["stable", "beta"], "automatic": true, "available": "0.8.0",
            "install": {"version": "0.8.0", "state": "waiting", "waiting_for": "charger"}}}
```

- **`update.install`**, with `version`, the one that the device reports as `available`, which the app showed its owner. The device queues the install, in `waiting`, until it is in a state that it judges safe (SEC-8), and then installs it as it installs any update, never while it moves ([Updates](#updates)).
  - **It answers `device.changed`** once the install waits or is under way. By its `install`:
    - **none:** it queues the install;
    - **of that version, waiting or under way:** no error, and the device answers with its `update` as it is, so that a request repeated after a lost answer finds what the first one did. An install that it chose by itself becomes one that its owner asked for;
    - **of another version, waiting:** it drops that install, which waits, even after a pause, and queues this one: the owner's latest request wins, as a new assignment in hawkBit cancels a device's open actions that "can be canceled" ([hawkBit](https://github.com/eclipse-hawkbit/hawkbit/blob/master/hawkbit-repository/hawkbit-repository-jpa/src/main/java/org/eclipse/hawkbit/repository/jpa/management/AbstractDsAssignmentStrategy.java), read 2026-12-03);
    - **failed, of that version or another:** it queues the install, which takes the failure's place in `install`: for that version, a retry;
    - **of another version, started,** in any state but `waiting` and `failed`: `error` `update_in_progress`.
  - **An install that waits stays,** across the device's restarts, as a failure stays, until it starts, is cancelled or replaced, or is dropped: one that the device chose by itself when its switch is turned off, or when the file read before it starts no longer passes its release, its phase included; one that its owner asked for when that file no longer passes its release, whatever its phase, or when the device forgets its owner's choices (below). One that the cloud requires skips that read ([Reading the file](../updates/README.md#reading-the-file)).
  - **`error` `update_unavailable`** when `version` is not its `available`, and no install of it waits or is under way, whose answer wins, so that a repeated request still finds what the first one did: its channel no longer offers it, or now offers a newer one, which its `update` then shows.
  - **The phase does not hold it back:** the owner's install takes `available` whatever its phase ([Phased releases](../updates/README.md#phased-releases)).
- **`update.cancel`**, with `version`, the install's. The device drops an install of that version that is `waiting`, and answers `device.changed`, its `update` without `install` ([ADR-0016](../../docs/decisions/0016-device-updates.md), decision 9; [ADR-0017](../../docs/decisions/0017-update-channels.md)).
  - **Its own installs then take only a version above that one,** across its restarts too, until its owner asks for one, or the cloud requires one ([Update required](#update-required)), as Home Assistant hides a skipped update "until a newer version comes out" ([Home Assistant](https://www.home-assistant.io/common-tasks/general/updating/), read 2026-12-02): neither that version nor one below it. `available` still names it.
  - **`error` `update_in_progress`** once the install of that version has started, in any state but `waiting` and `failed`: it can no longer be cancelled. The device decides, as hawkBit's devices accept a cancellation or reject it, "e.g. the canceled actions have been started already" ([hawkBit](https://github.com/eclipse-hawkbit/hawkbit/blob/master/docs/direct-device-integration-api.md), read 2026-12-02), and as Mender's devices that started a deployment "will finish" it after an abort ([Mender](https://docs.mender.io/api/abort-deployment/), read 2026-12-02).
  - **No install of that version,** none at all, or one that has failed: no error, and the device answers with its `update` as it is, so that a request repeated after a lost answer finds what the first one did.
  - **A required update cannot be cancelled:** the device that needs it has no session ([Update required](#update-required)), and does not cancel its install when its owner asks on it either.
- **`update.configure`**, with `automatic`, `channel` or both, which the device keeps across its restarts and its updates:
  - **`automatic`** turns its automatic updates on or off. Off, the device installs an update only when its owner asks, and one that the cloud requires by itself ([Update required](#update-required)). Turned off, it drops an install that it chose by itself and that waits; one that its owner asked for, or that is downloading or installing, goes on.
  - **`channel`**, one of its `channels`, which it follows from then on: it reads the channel's file at once, and chooses from it as from any, so that leaving a channel never downgrades it ([Changing channel](../updates/README.md#changing-channel)). An install that has started, or that the cloud requires, goes on; one that waits starts only if its release still passes in the new channel's file, its phase included if the device chose it by itself, whatever its phase if its owner asked for it ([Reading the file](../updates/README.md#reading-the-file)).
  - **It answers `device.changed`,** or `error` `unknown_channel` for a channel that it cannot follow, and then changes nothing.
- **What its owner changes on the device itself,** it reports in a `device.changed` without `reply_to`, as any change.
- **Its owner's choices go with its registration:** its channel, its switch, a cancelled version, and an install that its owner asked for and that waits. A device that forgets its session, on `revoked` or on the token endpoint's `invalid_client`, forgets them too, and starts its next registration from its defaults, as removing a HomePod from its home resets it ([Apple](https://support.apple.com/en-us/108389), read 2026-12-03). Its next owner then follows no channel that they did not choose, as [ADR-0016](../../docs/decisions/0016-device-updates.md)'s decision 9 asks of the beta. A device that lost its data, in the home that holds it, gets its channel and its switch back from the cloud ([A device that lost its data](#a-device-that-lost-its-data)). Since 3.12.
- **A device that does not update itself** sends no `update`, and answers each of the three requests, should one reach it, with `error` `not_supported`, so that the cloud need not wait for it, as Google's smart home devices answer `functionNotSupported` ([Google](https://developers.home.google.com/cloud-to-cloud/intents/errors-exceptions), read 2026-12-03).
- **An answer that comes late,** after the cloud has stopped waiting for it (the app API's `device_answer_timeout`), or after a resume that sent the request again, still sets the device's `update`, as every `device.changed` does. The cloud answers the app only once, and the app finds the late answer by reading the device again for a while, from the app API 1.12 ([the app API](../app/README.md#updating-a-device)).
- **A connection lost after the cloud sent a request** does not end the cloud's wait for its answer: a resumed session sends the request again, if the device had not received it, or the device's answer, if the cloud had not, and a new session has lost it, while its `hello` reports the device's `update` as it is ([Resuming a session](#resuming-a-session)). So the cloud tells the app that the device is not connected only for a request that it did not send; for one that it sent, it gives the device's answer, an answer that leaves the outcome unknown, such as `504` once `device_answer_timeout` has passed, or `404` for a device that has left its home meanwhile, from the app API 1.13 ([the app API](../app/README.md#updating-a-device)).
- **The device decides,** as with the cloud's calls (SEC-7 to SEC-9): a request asks, and the device installs only what it verifies, in a state that it judges safe ([Trusting an update](../updates/README.md#trusting-an-update)).
- **Prior art:** Home Assistant's update entities install a version asked, "or `None` for the latest", and say whether they support it (`INSTALL`, [Home Assistant](https://contributors.home-assistant.io/core/entities/update/), read 2026-12-02). Here the version is always given, so that the device installs what its owner saw: it checks that the bundle's own version is that one ([Trusting an update](../updates/README.md#trusting-an-update)).

### A device that lost its data

A device that lost its data, as the robot does when it recreates its data partition, keeps its identifier and its key, and its home still holds it: a person of that home sets it up again, and it registers again into that home, which keeps its name, and connects again; set up by anyone else, it is held ([Held for its home](#held-for-its-home), from 3.17) ([set-up](../setup/README.md#the-registration), check 4; [the app API](../app/README.md#adding-a-device)). Its owner's update choices come back from the cloud, which keeps them apart from the device's defaults, as Azure IoT Hub keeps a device twin's desired properties apart from its reported ones ([ADR-0023](../../docs/decisions/0023-a-device-that-lost-its-data.md)). Since 3.12.

```json
{"type": "hello", "protocol": "3.12", "session": "01a28c74-e2a0-7c58-9d2e-6f1a3b5c8e40",
 "resumed": false, "time": "2026-12-19T04:00:00.170Z", "ping_interval": 20,
 "conversations": true, "events": [], "choices": {"update": {"channel": "beta", "automatic": false}}}
```

- **The device names its defaults:** each report of its `update`, in its `hello` and in each `device.changed` of a session of 3.12 or later, names in `defaults` each of its owner's choices that it holds none of: a `channel` or an `automatic` that it holds only as its default, because it lost its data or was never given it ([Updates](#updates)). A choice that its owner made, on the device or with `update.configure`, and one that it took back from the cloud, it holds as its owner's, and leaves out of `defaults`.
- **What the cloud keeps:** for each choice, the value that the device last reported without naming it in `defaults`, in any session. It never takes a value so named as the owner's choice. A report of a session below 3.12 names nothing, so each of its choices is the owner's, as in 3.11: a device that loses its data while it speaks 3.11 starts from its defaults, which the cloud then keeps, and none of the choices before comes back at its first session of 3.12. A device's `hello` comes before the session's version is agreed, so it counts by the version that it speaks, and a `device.changed` by its session's: a `hello` of 3.12 that resumes a session of 3.11, which a cloud of 3.11 began, names its defaults, which the cloud never takes as its owner's choices, while each `device.changed` of the session names nothing, whether it carries `defaults` or not, so that each choice that it reports is the owner's, and the cloud's `hello` gives no `choices` ([`resume-older-version.json`](examples/resume-older-version.json)). The app reads the device's `update` as the device reports it: its defaults, until it has taken the choices back.
- **When it gives them:** in its `hello`, in a session of 3.12 or later, a resumed one included, as `choices`: for each choice that the device's `hello` names in `defaults`, the value that it keeps, if it keeps one. It gives no `choices` when it keeps none of them. The registration plays no part, so its order with the device's first `hello` does not matter: set-up lets a device reach its server before the app relays its registration ([set-up](../setup/README.md#the-registration)), and an app may die before it relays it at all.
- **When it drops them:** in a session of before 3.8, which cannot report them, so that a choice changed on the device there never comes back over it (since 3.18, [`hello`](#hello)); and with all that it keeps of the device, when its home removes it, as an IoT Hub twin is "implicitly created and deleted when a device identity is created or deleted". A home handed over whole, with the app API's `:transfer`, keeps its devices, which keep their choices, and so does the cloud.
- **The device takes them back** as it reads the `hello`, before it sends anything else, and keeps them as any choice, across its restarts:
  - **each choice that the `hello` gives and that it still holds only as its default,** it sets as `update.configure` sets it, and then holds as its owner's;
  - **a choice that its owner made on the device since its `hello`** stands, so that nothing is merged;
  - **a channel that it cannot follow** leaves its own, still a default, as `update.configure`'s `unknown_channel` changes nothing: its next `hello` names it again, and gets the same channel back, which a later version of its software may follow;
  - **it then reports its `update`,** changed or not, in a `device.changed` without `reply_to`, whose `defaults` no longer names what it took back.
- **Before a cloud's `hello`:** a device that holds a choice only as its default chooses no install by itself, from its first start or the loss of its data, across its restarts too, until it has read a cloud's `hello`: one of 3.12, with `choices` or without, or one of 3.11, which keeps none. So, within the bound below, it never installs under a default that its owner's choice replaces. An update that the cloud requires installs as always ([Update required](#update-required)).
- **The hold is bounded:** a device that has read no cloud's `hello` after a time that its own configuration sets ends the hold, so that a device without a cloud still patches itself. Ended either way, the hold comes back only with another loss of data. The owner's choices stay safe however late that `hello` comes, since the device still names its defaults, which never replace what the cloud keeps. Android's freeze periods suspend updates "for up to 90 days" ([Android](https://developer.android.com/work/dpc/system-updates), updated 2026-10-23, read 2026-12-21), and Windows pauses them "for up to 35 days" ([Microsoft](https://support.microsoft.com/en-us/windows/deployment/updates-lifecycle/pause-updates-in-windows), read 2026-12-21).
- **Per choice:** each choice is named, kept and given back alone, since `update.configure` sets one without the other: one can be the owner's while the other is still a default. An IoT Hub twin keeps "the timestamp of the last update for each JSON object" of its properties, and AWS IoT computes a shadow's delta "by iterating through each field in the `desired` state".
- **The Drop In setting** came back the same way from a cloud of 3.15 to 3.17, in a session of 3.15 or later, as `choices`' `drop_in`. A cloud of 3.18 gives none back ([Drop In](#drop-in)).
- **What does not come back:** a cancelled version and an install that waits, which the device does not report; its networks, which set-up gives it again; and, since 3.18, its Drop In setting, which starts off until a person of the home turns it on again in the app ([Drop In](#drop-in)). A device that changes hands starts from its defaults: removed from its home, it registers as a new device, of which the cloud keeps nothing, and a reset gives it a new key ([ADR-0015](../../docs/decisions/0015-factory-reset.md)).
- **Only to the device:** the cloud gives a device's choices only in that device's session, which only its key opens ([Tokens from the server](#tokens-from-the-server)). The home's owner and members can set the same choices with `update.configure` ([the app API](../app/README.md#updating-a-device)). The device decides, as it does with any request (SEC-7 to SEC-9).
- **Not a shadow:** the cloud gives a choice back only to a device that names it as a default, and applies nothing at each connection, which [ADR-0017](../../docs/decisions/0017-update-channels.md) refused: a choice that the device holds always stands.
- **Prior art:** Azure IoT Hub keeps a twin's desired properties, which "back-end apps can set", apart from its reported properties, which "the device app can set", and a device "that is connecting must retrieve the full desired properties document" ([Microsoft](https://learn.microsoft.com/en-us/azure/iot-hub/iot-hub-devguide-device-twins), updated 2024-12-19, read 2026-12-20). AWS IoT's shadow keeps the `desired` state that apps write apart from the `reported` state that "devices write to ... to report their new state" ([AWS](https://docs.aws.amazon.com/iot/latest/developerguide/device-shadow-document.html), read 2026-12-20).

## Update required

The cloud speaks each major version for at least 24 months after the next one ships, and accepts no version below the lowest it allows, for security ([ADR-0003](../../docs/decisions/0003-compatibility.md)):
- **A major it no longer speaks:** the handshake gets `410 Gone` ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §15.5.11).
  ```http
  HTTP/1.1 410 Gone
  Content-Type: application/problem+json

  {"type": "about:blank", "title": "Gone", "status": 410,
   "detail": "This version of the cloud link is no longer spoken: update the device."}
  ```
- **A version or software below the lowest it allows:** the cloud answers the `hello` with `bye` `update_required`.
  - **The lowest software** is the cloud's, for each kind and model of device, which the `hello`'s `device` names.
  - **Software versions are SemVer 2.0.0's,** ordered by its precedence ([SemVer](https://semver.org/spec/v2.0.0.html), §11), so that every cloud compares them alike. SemVer reads a version as its grammar has it: in ASCII, with no `v` and no leading zero. A `software` that it cannot read is below every lowest. Its numbers compare as integers of any size, past those of a 64-bit integer, and its build metadata does not count. [`vectors/versions.json`](../../vectors/versions.json) has the cases. Since 3.8.
  - **The cloud keeps** the `device` and the `update` of a `hello` that it answers with `update_required`, as of any other, so that the app sees what the device runs and how its update goes. Since 3.8.
- **A raised lowest:** the cloud ends with `bye` `update_required` every session that it would no longer open, once it applies the new lowest, as it ends a revoked device's with `revoked`. A device that the app reads as `required` does not work with the cloud. Since 3.8.
- **What it stops:** an honest device on software older than the cloud allows. It is no control against a device that lies about its software, its kind or its model: the device's token proves which device connects, not what it runs, and nothing attests its software. A kind and model for which the cloud has no lowest are held to none. Since 3.8.

The device then shows that it needs an update, and looks for one on its own update channel at once, rather than at its next check ([Reading the file](../updates/README.md#reading-the-file)). It installs it by itself, in a state that it judges safe, whether or not its owner allows automatic updates, whatever the release's phase ([Phased releases](../updates/README.md#phased-releases)), and even a version whose install its owner cancelled ([Update requests](#update-requests)): the switch does not hold back an update that the cloud requires, as Google installs its critical updates regardless ([ADR-0016](../../docs/decisions/0016-device-updates.md), decision 9, which [ADR-0017](../../docs/decisions/0017-update-channels.md) carries to decision 6). Since 3.9: a device of 3.8 installs it by itself only if its owner allows automatic updates, or else when its owner asks. Its update channel does not depend on this link ([ai-robot ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md)).

**Until its software has changed,** a device that the cloud refused, with `update_required` or with `410 Gone`, waits a random time between half of `reconnect_max` and `reconnect_max`, drawn anew each time, before each attempt to connect again, and so does not use the backoff. The cloud gets at most two attempts from it in each `reconnect_max`. Once its software has changed, it connects at once. Since 3.9, which says what 3.8's "at the longest backoff" meant.
- **What the app learns of its update:** each `hello` of a device refused with `update_required` reports how its update goes, and the cloud keeps it ([Updates](#updates)), so the app learns of its install's state at most `reconnect_max` late. A device refused with `410 Gone` sends no `hello`, since its handshake fails. Of its progress, the app learns only what that `hello` carries, since a refused device reads no `hello` of the cloud's, after which one that downloads first would report it ([Updates](#updates)): since 3.14, a `hello` carries it only with `installing`, from a device that does not download its update first. A device that downloads first, as the robot does, so shows the app the state of its install, with its `waiting_for` or its `error`, and no percentage, until its software has changed. A device of 3.13 sends its progress in each `hello`, as 3.13 counts it.
- **Why a band:** the backoff's full jitter would draw waits near zero, which only add load, since a refused device cannot succeed by trying sooner. A band keeps the waits spread, so that devices refused together do not return together. AWS's study calls it "equal jitter", which "prevents very short sleeps, always keeping some of the slow down", and finds that it takes longer to finish work than full jitter ([Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/), 2015, read 2026-12-02): work that a refused device does not have. gRPC also waits within a band around its backoff, of 20% on each side ([gRPC](https://github.com/grpc/grpc/blob/master/doc/connection-backoff.md), read 2026-12-02).

The app reads that the device needs an update in the device's `update.required`, which the cloud sets from its latest `hello` ([the app API](../app/README.md#reading-a-homes-devices), from 1.10).

## Opening set-up

The home's owner or one of its members asks a device, from the app, to open set-up, so that it can be given another network, as Matter's administrator opens a commissioning window on a device ([the app API](../app/README.md#opening-set-up); [ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)). Only in a session of 3.16 or later, with a device that sends `setup`. [`setup-open.json`](examples/setup-open.json) shows it. Since 3.16.

```json
{"type": "setup.open", "seq": 30}
{"type": "device.changed", "seq": 12, "reply_to": 30, "setup": {"open": true}}
```

- **The device reports it** in `setup`, with `open`, whether set-up is open on it, as Matter's devices report `WindowStatus`: in its `hello`, which a cloud of before ignores ([Unknown content](#messages)), and, in a session of 3.16 or later, in a `device.changed` whenever set-up opens or closes, however it did. A device that does not open set-up on request sends no `setup`. A device that has lost its network opens set-up by itself, with no session to report it in ([When set-up is open](../setup/README.md#when-set-up-is-open)): its next `hello` says where it stands.
- **`setup.open`**, with no field, which the cloud relays from the app, for the home's owner and its members ([the app API](../app/README.md#opening-set-up)). The cloud sends it only in a session of 3.16 or later, to a device whose latest `hello` carries `setup`. The device opens set-up as when someone asks on it, with a new code on its screen and its own `window`, and answers with a `device.changed` that carries `setup`.
  - **Already open,** the device keeps its code and its window, and answers the same, so that a request repeated after a lost answer finds what the first one did, as for every request of the cloud. Matter answers `Busy` there instead ([`AdministratorCommissioningLogic.cpp`](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/clusters/administrator-commissioning-server/AdministratorCommissioningLogic.cpp), read 2026-12-24).
  - **A device that does not open set-up on request,** should one reach it, answers `error` `not_supported`.
  - **The cloud waits for the answer,** and a late one or a lost connection does to it what they do to an update request's ([Update requests](#update-requests)).
- **Nothing of the session passes through the cloud,** only the request: the person reads the code on the device's screen, and the app runs set-up over Bluetooth LE with it, as on any device already bound ([How the app runs it](../setup/README.md#how-the-app-runs-it)). This is Matter's basic window, in which the device uses its own code (`OpenBasicCommissioningWindow`), not its enhanced one, in which the administrator gives the device a verifier ([the cluster](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/zap-templates/zcl/data-model/chip/administrator-commissioning-cluster.xml), read 2026-12-24).

## Security and privacy

How this version meets the [requirements](requirements.md#9-security):
- **SEC-1:** TLS on all three connections: the token endpoint, the control channel and the room. No redirects. Plain HTTP and WebSocket only to the device itself, for development.
- **SEC-2 to SEC-4:** each connection opens with a short-lived token, bought with an assertion that the device's key signs. Revoking a device refuses its assertions (`invalid_client`), and ends its session (`bye` `revoked`). A device also revokes itself, at its owner's request on the device, with `leave`, which only its own session can send (SEC-6).
- **SEC-5:** neither side logs an assertion, the `registration` that it names, an access token or a room's token.
- **SEC-6:** the cloud ties a connection to the device its token names, and confines it to that device's data: it resumes, and takes over from an older connection, only a session of that device, under the same registration.
- **SEC-6, PROV-3, PROV-4:** a device that lost its data, and that someone outside its home set up again, gets no token until a person of its home sets it up again or confirms it: it refuses everything but set-up, and says on its screen that it belongs to a home, which sees it held ([Held for its home](#held-for-its-home)).
- **SEC-7 to SEC-9:** the device checks every call against its catalogue, and enforces the safety classes itself. The cloud learns which classes are allowed, and never sets them. In the room, the device takes messages and audio from agents only, but in a Drop In, where it takes audio only from the participant that the cloud names, and no messages. A Drop In needs the `privacy` class, which the cloud cannot lift, besides the setting that the cloud can change, and during one the device refuses the `physical` and `privacy` calls ([Drop In](#drop-in)).
- **SEC-12, SES-6:** assertions are single-use (`jti`), and messages are numbered within a session, so that a duplicate has no effect. TLS keeps others from replaying them.
- **SEC-14, SEC-15:** both sides validate every message, and bound sizes, depth and rates.
- **SEC-16:** the device only opens connections, and listens on none. `setup.open` opens the device's Bluetooth set-up for its `window`, at the request of its home's owner or one of its members, and carries nothing of a session, each of which still needs the code on the device's screen ([Opening set-up](#opening-set-up)). A device that opened set-up by itself takes `attempts` failed attempts in all, until someone asks or a session succeeds ([When set-up is open](../setup/README.md#when-set-up-is-open)).
- **OPS-1, IO-8:** a device that updates itself reports its update's state, its progress and its last error in `update`, with codes, versions and numbers only (PRIV-5), and the cloud keeps the latest ([Updates](#updates)).
- **IO-13, SEC-11:** the cloud's notice names a version, and the device installs only what its channel's file offers and its own checks verify: the bundle's signature, its compatibility and its version ([Update notices](#update-notices), [Trusting an update](../updates/README.md#trusting-an-update)). The owner's requests reach the device through the app's roles, and the device installs only in a state that it judges safe ([Update requests](#update-requests)).
- **PRIV-1:** audio leaves the device only in a conversation: one its user opens, or one the cloud opens with its owner's leave. The device ends conversations on its own (`idle`, `longest`, `muted`), and only agents may hear its microphone, but in a Drop In, which only the person that it names hears, after a chime, under a sign that shows who, and which a muted device refuses ([Drop In](#drop-in)).
- **PRIV-5:** `ping` and `pong` carry numbers only. Nothing of a Drop In's audio reaches a model or a log, and neither side logs a person's `name`: the cloud keeps only who dropped in, on which device, and when ([ADR-0027](../../docs/decisions/0027-drop-in.md), decision 7).
- **PRIV-6, PROV-4:** a device that its owner resets leaves its home first, when it reaches the cloud, so that its binding goes with its data ([`leave`](#leave)). It erases itself even when it cannot.

## Settings

The names in `code` in this document are settings, of the device or of the cloud. The values below are starting points, not part of the protocol: each side sets its own in its configuration.

| Setting | Side | Starting point | Meaning |
|---|---|---|---|
| `reconnect_first`, `reconnect_max` | device | 1 s, 60 s | The backoff |
| `hello_timeout` | both | 5 s | How long a side waits for the other's `hello` |
| `leave_timeout` | device | 15 s, room for a token, a connection with its `hello`, and the removal | How long the device waits for the outcome of its `leave` |
| `replay` | both | 1,000 messages | How many sent messages a side keeps, to resume |
| `rate`, `burst`, `backlog` | device | 50 a second, 100, 500 | What the device takes from the cloud |
| `start_timeout` | device | 5 s | How long the device waits for `conversation.start` |
| `end_timeout` | device | 5 s, as `start_timeout`, since both wait for one message on the control channel | How long the device waits for `conversation.end` once the cloud has closed the room |
| `agent_timeout` | device | 10 s, as long as LiveKit's web client waits for an agent | How long the device waits for an agent, or for the person of a Drop In |
| `idle` | device | 10 s | The silence that ends a conversation |
| `longest` | device | 900 s | The longest conversation |
| `ping_interval` | cloud | 20 s | How often devices ping; sent in the cloud's `hello` |
| `resume_window` | cloud | 120 s | How long a session can be resumed after its connection was lost |
| `answer_wait` | cloud | Set for each model, from the measured delay of its first output | How long after the user's speech the cloud waits for its model to begin an answer, or to say that it waits for the user, before it drops the turn |
| `input_wait` | cloud | 5 s, the least `idle` that the robot offers, and Deepgram's default for the same wait | How long after the user's speech the cloud waits for them to go on, when its model expects more, before it drops the turn |
| `close_delay` | cloud | 2 s | How long after its end the cloud closes the room of a conversation with an agent that the device has not left |

The update channels' own settings, among them `channel_check`, how often the cloud reads the channel files, are in [their README](../updates/README.md#settings).

## Changing the protocol

- **No version change.** A new capability or event needs no protocol change: the device's catalogue and `hello` carry them.
- **Minor version.** A new message type, or a new optional field, raises the minor version. The specification, the schema and the examples change together (CONTRIBUTING.md, rule 2).
- **The device's `hello` across minors.** A minor that changes what a field means keeps that field in the device's `hello` in the meaning of the minors before, since a cloud of one of them reads the `hello` by its own version, and says where the device gives the new meaning, as 3.14 does for `progress` ([`hello`](#hello)).
- **Major version.** Changing or removing anything a side relies on raises the major version, with a path of its own (`/device/v4/link`). The cloud runs both majors side by side ([ADR-0003](../../docs/decisions/0003-compatibility.md)).
- **MCP.** The MCP revision is pinned and changes deliberately ([ai-robot ADR-0008](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0008-cloud-link-messages.md)). `server/discover` lets a device support two revisions during a change.

## References

- IETF: [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455) (WebSocket), [RFC 6750](https://www.rfc-editor.org/rfc/rfc6750) (bearer tokens), [RFC 6749](https://www.rfc-editor.org/rfc/rfc6749) and [RFC 7523](https://www.rfc-editor.org/rfc/rfc7523) (OAuth 2.0, and JWT client authentication), [RFC 7518](https://www.rfc-editor.org/rfc/rfc7518) and [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638) (ES256, thumbprints), [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110) (HTTP semantics), [RFC 9113](https://www.rfc-editor.org/rfc/rfc9113) (HTTP/2, its errors), [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) (Problem Details), [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562) (UUIDv7), [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339), [RFC 7874](https://www.rfc-editor.org/rfc/rfc7874) (WebRTC audio).
- Retrieved 2026-10-28:
  - [Model Context Protocol, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28), still the current one;
  - Discord: [the gateway](https://docs.discord.com/developers/events/gateway) (heartbeats with the last sequence number, resuming, and replaying missed events) and [voice connections](https://docs.discord.com/developers/topics/voice-connections) (the voice server's address and token, given on the gateway);
  - Cloudflare: [WebSockets](https://developers.cloudflare.com/network/websockets/) (idle connections closed, and connections ended when new code is released);
  - Amazon: the Alexa device SDK's [pings](https://github.com/alexa/avs-device-sdk/blob/master/ACL/src/Transport/PingHandler.cpp), `GET /ping` after five idle minutes ([`HTTP2Transport.cpp`](https://github.com/alexa/avs-device-sdk/blob/master/ACL/src/Transport/HTTP2Transport.cpp));
  - Google: [Gemini Live API, session management](https://ai.google.dev/gemini-api/docs/live-session) (`GoAway`, and resuming);
  - OpenAI: [the Realtime API with WebRTC](https://developers.openai.com/api/docs/guides/realtime-webrtc) (a conversation's events on a data channel of the call);
  - LiveKit: [pre-connect audio](https://docs.livekit.io/agents/multimodality/audio/), and how [its web client sends it](https://github.com/livekit/client-sdk-js/blob/main/src/room/participant/LocalParticipant.ts) and [its agents read it](https://github.com/livekit/agents/blob/main/livekit-agents/livekit/agents/voice/room_io/_pre_connect_audio.py); its signalling's pings ([`livekit_rtc.proto`](https://github.com/livekit/protocol/blob/main/protobufs/livekit_rtc.proto)).
- Retrieved 2026-11-22, for the frames:
  - ESP-IDF's [`esp_websocket_client`](https://github.com/espressif/esp-protocols/blob/master/components/esp_websocket_client/esp_websocket_client.c) 1.8.0 (its `buffer_size`, its fragments and its Pings), [libwebsockets](https://github.com/warmcat/libwebsockets/blob/main/include/libwebsockets/lws-write.h), [OkHttp](https://github.com/square/okhttp/blob/master/okhttp/src/commonJvmAndroid/kotlin/okhttp3/internal/ws/RealWebSocket.kt), [Chromium](https://source.chromium.org/chromium/chromium/src/+/main:services/network/websocket.cc), [Firefox](https://github.com/mozilla-firefox/firefox/blob/main/netwerk/protocol/websocket/WebSocketChannel.cpp) and [cloudflared](https://github.com/cloudflare/cloudflared/blob/master/proxy/proxy.go), in their source;
  - the floods: [Netflix's advisory 2019-002](https://github.com/Netflix/security-bulletins/blob/master/advisories/third-party/2019-002.md), [Envoy's HTTP/2 options](https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/core/v3/protocol.proto), [nginx's HTTP/2](https://github.com/nginx/nginx/blob/master/src/http/v2/ngx_http_v2.c) and [gRPC's keepalive](https://github.com/grpc/grpc/blob/master/doc/keepalive.md).
- Retrieved 2026-11-24, for a session taken over:
  - [MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html) (§3.1.4, "Session taken over" on the older connection, and §3.1.2.4, Clean Start);
  - Twitch: [EventSub over WebSockets](https://dev.twitch.tv/docs/eventsub/handling-websocket-events/) (its close codes from 4000, and its reconnect, which keeps the subscriptions).
- Retrieved 2026-11-27, for updates ([ADR-0016](../../docs/decisions/0016-device-updates.md) compares more):
  - [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html), §11, precedence;
  - Home Assistant: the [update entity](https://developers.home-assistant.io/docs/core/entity/update/) (`installed_version`, `latest_version`, `auto_update`, `update_percentage`);
  - Mender: [`devices_api.yml`](https://github.com/mendersoftware/deployments/blob/master/docs/devices_api.yml) (a deployment's statuses on the device);
  - RAUC: its [D-Bus reference](https://rauc.readthedocs.io/en/latest/reference.html) (`Progress`, in percent).
- Retrieved 2026-12-02, for update notices, requests and the wait ([ADR-0017](../../docs/decisions/0017-update-channels.md) compares more):
  - Mender: [deviceconnect's management API](https://github.com/mendersoftware/mender-server/blob/main/backend/docs/api/deviceconnect/management_v1.yaml) (`check-update`);
  - Home Assistant: the [update entity](https://contributors.home-assistant.io/core/entities/update/), now at this address (`install` with a `version`, and `INSTALL`);
  - Marc Brooker, [Exponential Backoff and Jitter](https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/) (AWS, 2015), and gRPC's [connection backoff](https://github.com/grpc/grpc/blob/master/doc/connection-backoff.md).
- Retrieved 2026-12-23, for Drop In ([ADR-0027](../../docs/decisions/0027-drop-in.md) compares more):
  - Amazon: [how Drop In works](https://digprjsurvey.amazon.com/csad/help/node/GS3WRTSRKD2U6MCK) and [turning it on or off for a device](https://digprjsurvey.amazon.com/csad/help/node/GXEKQNFSP9QEWKAD), its help pages as served there;
  - LiveKit: [publishing tracks](https://docs.livekit.io/transport/media/publish/), and who may subscribe to them, by identity.
