# App API — ai-app ⇄ ai-cloud

How the owner's app talks to `ai-cloud`: signing in, the account and its sessions, homes and the people in them, and a home's devices, which set-up registers.

Version **1.25**:
- It builds on:
  - [ADR-0008](../../docs/decisions/0008-sign-in.md): the cloud's own accounts, reached with Google or Apple, and sessions of its own tokens, which [ADR-0011](../../docs/decisions/0011-refreshing-again.md) lets an app refresh again after a lost answer;
  - [ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md): a fresh sign-in and the phone's own lock to link or remove an identity, and every other session ended in one call, at once, and [ADR-0025](../../docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md): the phone's own lock to delete the account or a home, or to hand a home over, too;
  - [ADR-0005](../../docs/decisions/0005-homes.md) and [ADR-0009](../../docs/decisions/0009-people-in-a-home.md): homes, the people who are their members, what each may do, and how they join, and [ADR-0028](../../docs/decisions/0028-a-home-without-admins.md): one owner, and members who manage the devices, without admins;
  - [ADR-0037](../../docs/decisions/0037-a-homes-place.md): a home's place, a ward or a town that its owner picks from the cloud's search;
  - [ADR-0022](../../docs/decisions/0022-hostnames.md): the link to join a home, which the cloud gives at its public pages' address, and the app's scheme;
  - [ADR-0012](../../docs/decisions/0012-registering-devices.md): a device registered into a home at set-up, with the cloud's challenge, which the device signs and the app relays;
  - [ADR-0013](../../docs/decisions/0013-setting-devices-up.md): the steps that set a device up, which name it in its home;
  - [ADR-0029](../../docs/decisions/0029-opening-set-up-again.md): set-up that the owner or a member asks a device already in the home to open again, from the app, to give it another network;
  - [ADR-0032](../../docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md): a device that lost its data, which the cloud holds until a person of its home sets it up again or confirms it;
  - [ADR-0016](../../docs/decisions/0016-device-updates.md): a device's updates, which it reports, and whether the cloud requires one;
  - [ADR-0017](../../docs/decisions/0017-update-channels.md): the update requests that the cloud relays to a device;
  - [ADR-0034](../../docs/decisions/0034-limits-on-relayed-requests.md): how often the cloud relays a request to a device, for each account and for each device;
  - [ADR-0003](../../docs/decisions/0003-compatibility.md) and [ADR-0004](../../docs/decisions/0004-conventions.md): compatibility and conventions;
  - [ADR-0010](../../docs/decisions/0010-patterns.md): patterns that every engine reads alike;
  - [ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md): JSON that every side can hold;
  - [ADR-0021](../../docs/decisions/0021-values-people-write.md): the characters that no name holds, and that no side shows;
  - [ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), decision 5, and [ADR-0027](../../docs/decisions/0027-drop-in.md): Drop In, which a person of the home starts on a device from the app, and its records, which the owner deletes one at a time, and, by [ADR-0030](../../docs/decisions/0030-deleting-drop-in-records-at-once.md), all those of the Drop Ins that have ended at once.
- It meets the [requirements](../cloud/requirements.md) that apply to the app and the cloud, whose identifiers (SEC-6, PRIV-4…) it cites.
- [`schema.json`](schema.json) defines every request and response body, in JSON Schema 2020-12, and [`examples/`](examples/) holds whole exchanges. An exchange whose devices report their updates names in `cloud_link`, for each of them by its `id`, the version of the cloud link by which the cloud gives its fields, that of its latest session or, while it is `required`, of its latest `hello`, which says what the cloud's answers carry ([Reading a home's devices](#reading-a-homes-devices)), and the check holds it to that. It holds each device to its first `hello` too: from that `hello` on, a device gives `kind`, `model`, `software` and `update`, and before it none of them, which the schema leaves to the check, since it takes a device both before and after.

**Version notes:**
- **1.25** gives a home a place: the ward or town that its owner picks from the cloud's own search, so that the cloud knows where the home is when someone there asks for the weather, as Google Home uses a home's address ([A home's place](#a-homes-place), [ADR-0037](../../docs/decisions/0037-a-homes-place.md)). It adds `POST /app/v1/places:search`, `place_id` in the request that creates a home or changes one, a home's `place`, and the problem `unknown_place`. A home without a place works as before, and nothing of a place reaches a device.
- **1.24** has the app send a revocation again after no answer, a `429` or a `5xx`, since the session may still be open then, as RFC 7009 has a client assume after a `503` (§2.2.1), so that, on a phone that keeps the app's data, no session outlives a sign-out for good ([Signing out](#signing-out)). The phone is still signed out at once, and sets the refresh token apart before its first revocation, for that alone, which it sends again with a capped backoff, `revoke_first` and `revoke_max`. 1.23 had the app delete its tokens whatever the answer, and a session so left lasted until `refresh_idle`, or until it was ended from another phone. 1.24 also names the `503` that any request may get while a store of the cloud or a sign-in provider cannot serve it, which the cloud already answered, once the request's change was made too, and what the app does with it: it sends a change again with the `Idempotency-Key` that it first sent, also when the person tries again, which 1.23 left unsaid, and sends a refresh again at once ([Errors](#errors)). Nothing on the wire changes, and a cloud of 1.23 needs no change: it answers a token revoked already with `200`, and keeps no `5xx` as a change's first answer.
- **1.23** gives a device's `drop_in`, `setup`, update fields and `actions` by the version of its latest session on the cloud link, rather than of its latest `hello`: a `hello` that resumes a session of an older version, which a cloud of before began, may carry a field that nothing in that session could correct, until the cloud ends the session, once quiet, for one of the newer version ([Reading a home's devices](#reading-a-homes-devices), [ADR-0035](../../docs/decisions/0035-fields-a-resumed-session-cannot-carry.md)). While the device is `required`, and so has no session, its update fields and `actions` still go by its latest `hello`. An app of 1.22 shows a device without them as one that lacks them: no Drop In, no set-up and no update requests until the new session. One that reads a non-empty `actions` as a device of 3.9 or later, which installs a required update by itself, finds it so while the device is `required`, as before, and not for a device of 3.9 or later in an older session, until its new one. ai-app reads it so twice: for how a required update installs, which counts only while the device is `required`, and for the words of the automatic switch, whatever `required`, which then leave out that an update that the device needs installs either way, and say nothing untrue. With a cloud of 3.18, a device that lost its data reports Drop In off, and a person of the home turns it on again.
- **1.22** limits how often the cloud relays a request to a device, as Google's Device Access limits the commands sent to a device for each person and for each device ([How often a device is asked](#how-often-a-device-is-asked), [ADR-0034](../../docs/decisions/0034-limits-on-relayed-requests.md)): the update requests, turning Drop In on, starting a Drop In and opening set-up count against `relay_rate`, for each account, and `device_relay_rate`, for each device, whose most the protocol sets ([Limits](#limits)). Past either, the cloud answers `429`, with `Retry-After` in whole seconds, and asks the device nothing; it never refuses so to turn Drop In off. An app of 1.21 already reads a `429` as a request that reached nothing ([Updating a device](#updating-a-device)), so nothing breaks; an app of 1.22 also says when to ask again, naming no one, and reads the device once.
- **1.21** shows the people of a home a device that the cloud holds, and lets the owner or a member confirm it, as Ring keeps a device that someone else sets up on its owner's account until they answer ([Confirming a held device](#confirming-a-held-device), [ADR-0032](../../docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md)): a device's `held`, true while the cloud holds it, from the cloud link 3.17, and `POST …/devices/{device_id}:confirm`, with no body, which answers `200` with the device. An app of 1.20 reads no `held`, and shows such a device as not connected, which it is, so nothing breaks.
- **1.20** lets the home's owner delete at once the records of all its Drop Ins that have ended, as Alexa's "Remove all" of its Calling and Drop In history ([Dropping in](#dropping-in), [ADR-0030](../../docs/decisions/0030-deleting-drop-in-records-at-once.md)): `POST …/drop-ins:deleteEnded`, with no body, which answers `204`. A Drop In under way goes on, and keeps its record. An app of 1.19 sends no such request, so nothing breaks.
- **1.19** lets the home's owner or one of its members ask a device to open set-up, so that it can be given another network, as Matter's administrator opens a commissioning window ([Opening set-up](#opening-set-up), [ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)): `:openSetup`, which the cloud relays on the cloud link 3.16, and a device's `setup`, whether set-up is open on it. The person then reads the code on the device's screen, and the app runs set-up over Bluetooth LE as on any device already bound. An app of 1.18 ignores `setup` and sends no such request, so nothing breaks.
- **1.18** gives a home one owner and members, without admins, by the owner's decision, and the members manage its devices, as on SmartThings and Alexa ([What each role may do](#what-each-role-may-do), [ADR-0028](../../docs/decisions/0028-a-home-without-admins.md)). The owner and the members add, rename and remove devices, ask them for their updates and change their update choices, and turn their Drop In on and off. The owner alone changes the home, invites people, adds profiles, renames or removes the others, reads and ends anyone's Drop Ins, and deletes their records. `role` is `owner` or `member`, and a person's change takes no `role`: only handing the home over changes a role, and it makes the old owner a member, and revokes the home's open invitations, which only the old owner made ([Handing a home over](#handing-a-home-over)). The cloud makes each admin a member, and revokes the invitations they made, as demoting an admin did. An app of 1.18 that meets `admin`, from a cloud of 1.17, reads it as `member`, as any role that it does not know; on such a cloud, it offers a member the devices' requests, which get `403` `role_required`.
  - **1.18 breaks an app of 1.17,** and stays a minor version only because no app of 1.17 has been released. Such an app would offer to make a person an admin, which a cloud of 1.18 ignores, as a field that it does not know, and answers with the person as they were; it would offer an admin the owner's requests on the home and its people, which then get `403` `role_required`; and it would offer a member none of the devices' requests, which a cloud of 1.18 allows. Once an app is released, removing a role is a major version ([ADR-0003](../../docs/decisions/0003-compatibility.md), decision 5).
- **1.17** lets a person of the home drop in on a device, as on Alexa, while the service allows it ([Dropping in](#dropping-in), [ADR-0027](../../docs/decisions/0027-drop-in.md)). A device gains `drop_in`, its setting and whether its owner allows its `privacy` class; the owner turns the setting on, behind the phone's own lock, and the owner or an admin turns it off, as the device's own settings do, with `:configureDropIn`, which the cloud relays on the cloud link 3.15; `POST …/drop-ins` starts one, and answers with the person's own token for the room once the device has joined it; `:end` ends it; and the home's records of who dropped in, and when, are read and deleted, with nothing heard or said. New problems: `drop_in_unavailable`, `drop_in_not_allowed` and `device_busy`. An app of 1.16 ignores `drop_in` and sends none of these requests, so nothing breaks.
- **1.16** gives, with each invitation that the cloud makes, the link that the app shares, `join_url`, at the cloud's public pages' address, whose page opens the app with the app's identifier as its scheme ([Invitations](#invitations), [ADR-0022](../../docs/decisions/0022-hostnames.md), decisions 3 and 4). It asks a fresh sign-in to link an identity, with one that is already the account's, `account_id_token`, and to remove one, with one that stays, which `POST /app/v1/account/identities/{identity_id}:delete` carries, since a `DELETE` carries no body ([Identities](#identities)). The app asks the phone's own lock right before either, and right before it deletes the account or a home, or hands a home over ([ADR-0025](../../docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md)), which nothing on the wire carries. And `POST /app/v1/account/sessions:deleteOthers` ends every session but the one that asks, which the app offers after an identity changes, with no fresh sign-in, as ending one needs none; an ended session's access tokens stop working at once, where 1.15 let them work until they expired ([Sessions](#sessions), [ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md)).
  - **1.16 breaks an app of 1.15,** and stays a minor version only because no app of 1.15 has been released. Such an app would share links at the address that it calls, where the cloud no longer serves `/join`; link an identity without `account_id_token`, which gets `400`; and remove one with `DELETE`, which the cloud no longer serves. Once an app is released, such a change is a major version ([ADR-0003](../../docs/decisions/0003-compatibility.md), decision 5).
  - The cloud gives `join_url`, and serves the page and its files at its public pages' address, before an app of 1.16 is released.
- **1.15** has the cloud trim every name and label that it keeps, from a request or from its cleaning, as Mastodon and GitLab trim a display name ([Names](#names)): a space at a name's end shows in every sentence that holds it. And an account whose first sign-in gives no name, and no e-mail that shows something before the @, starts with the cloud's word for a person, as an account without an e-mail does, where 1.14 failed that sign-in with `invalid_grant`: RFC 6749 keeps that error for a grant that fails ([§5.2](https://www.rfc-editor.org/rfc/rfc6749#section-5.2)), and the app, which signs in again after it, would meet the same failure each time. An app of 1.14 needs no change: it shows the names that the cloud gives.
- **1.14** gives every name, and a session's label, four rules ([Names](#names), [ADR-0021](../../docs/decisions/0021-values-people-write.md)). A name holds no line or paragraph separator and no character that sets the direction of text, as it held no control character: one of them could end the isolation that keeps the name apart from the text around it, and turn that text around. It shows something. A variation selector follows a character, one at most. Tag characters come only in a flag, since hidden tags can carry text that an AI reads. Every side shows a value as [`vectors/showing.json`](../../vectors/showing.json) has it. The account's name, a person's name in a home and an invitation's `invited_by`, which 1.13 left free in the cloud's answers and in `PATCH /app/v1/account`, follow the rules of a name too, as the account's text already had it.
  - **1.14 refuses names that 1.13 took,** and stays a minor version only because no app of 1.13 has been released. One would break: it refuses control characters before it sends a name, but lets the marks and the isolates through, so that the cloud's `400` would reach a person as a failure without its cause; and it forwards names that nobody typed in it, a device's own name from set-up and the phone's model as the session's label. Once an app is released, refusing what an earlier version took is a major version ([ADR-0003](../../docs/decisions/0003-compatibility.md), decision 5).
  - The cloud cleans the names that it keeps before it answers as 1.14 does.
- **1.13** says what each answer to an update request tells of its outcome. A `5xx` of any kind, not only the `504`, and no answer at all leave it unknown, since the request may have reached the device, so the app reads the device again for a while, as 1.12 has it after a `504`; a `4xx` other than the device's three refusals means that nothing reached the device, or that the device is no longer the home's. Once the cloud has sent a request, it answers with the device's answer or a `5xx`, also when the device's connection is lost meanwhile, or `404` if the device has left the home, and never `device_not_connected`. `device_answer_timeout` becomes a limit of the protocol, 10 s at most, rather than a starting point of the cloud's, so that the app knows how long to follow ([Updating a device](#updating-a-device), [Limits](#limits)). Nothing on the wire changes: an app of 1.12 meets the answers that it did, and the cloud already waits 10 s.
- **1.12** has the app read a device again for a while, rather than once, after a request whose outcome may come later: a channel change that the device answered, whose new channel's file it reads next, and a request that it did not answer in time, which may still reach it ([Updating a device](#updating-a-device)). It changes only what the app does.
- **1.11** lets the owner and admins ask a device to install the update that it reports, with `:installUpdate`, cancel that install while it waits, with `:cancelUpdate`, and turn its automatic updates on or off, or move it to another of its channels, with `:configureUpdates`. The cloud relays each request to the device on the cloud link 3.9, and answers with the device once the device has answered ([Updating a device](#updating-a-device), [ADR-0017](../../docs/decisions/0017-update-channels.md)). `update` gains `actions`, the requests that the device takes, `channels`, those that it can follow, `notes`, the address of the release notes of `available`, and an install's `waiting_for`, why it waits. An app of 1.10 ignores them and sends no request, so nothing breaks. 1.11 also says that a device of the cloud link 3.9 installs a required update by itself, whether or not its automatic updates are on, and that a device reports a release as `available` before the release's phase takes it in.
- **1.10** adds a device's `update`: whether the device must update before it works with the cloud again, which the cloud says, and what the device reports of its updates from the cloud link 3.8: its channel, whether it installs updates by itself, the newest version that its channel offers, and an install under way or failed, with its progress ([Reading a home's devices](#reading-a-homes-devices), [ADR-0016](../../docs/decisions/0016-device-updates.md)). An app of 1.9 ignores it, and the device's `etag` does not change with it. 1.10 also says that the cloud gives only the fields of `update` that it knows, and that an etag validates no stored answer: the API sends no `ETag` header field, and answers no `GET` with `304` ([Requests](#requests)).
- 1.9 takes any `token_type_hint` when signing out, as RFC 7009 has it: the cloud reads `access_token` and `refresh_token`, and ignores any other hint, which changes nothing in its answer ([Signing out](#signing-out)). 1.8 took only those two, and refused any other with `400` `invalid_request`. A hint is printable ASCII, of up to 128 characters, as OAuth writes its values; past that, the form is malformed, as 1.8 has it for the other fields. The app sends `refresh_token` only, and the cloud already looks for both kinds of token whatever the hint, so neither meets a change but its schema.
- 1.8 gives the tokens, the app's identifier and Apple's code the characters that JWTs and OAuth write them in, so that `schema.json` bounds the forms in bytes, as the cloud's 64 KiB limit counts them ([The cloud's address](#the-clouds-address)). Tokens are written in base64url and dots, as every JWT is ([RFC 7519](https://www.rfc-editor.org/rfc/rfc7519), §1), and as the cloud writes its refresh tokens; the identifier and the code in printable ASCII, as OAuth's grammar has them ([RFC 6749](https://www.rfc-editor.org/rfc/rfc6749), Appendix A). Providers' ID tokens and the cloud's own already have those characters, so nothing breaks, as with 1.2.
- 1.7 moves a change's `etag` from `If-Match` into its body, as Google's AIP-154 has it, since the etags are weak, which `If-Match` never matches by RFC 9110. An etag that is no longer the thing's gets `409` `etag_mismatch` ([Requests](#requests)). The cloud still takes `If-Match` as 1.6 has it, for apps of 1.6. It also names the largest body that the cloud reads, 64 KiB, and the `413` that a larger one gets, as the cloud already answers ([The cloud's address](#the-clouds-address)). An app of 1.6 meets no change.
- **1.6** holds every JSON body to [ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md): I-JSON, without U+0000, at most 64 levels deep. The cloud answers a body that it cannot hold with `400`, as it answers one that breaks `schema.json`, which the text now says. Names already refused U+0000, so an app of 1.5 that sends no lone surrogate and nothing nested past 64 meets no change.
- 1.5 names a home's devices: the app sends a device's own name with its registration, and the owner or an admin renames it, with `If-Match` ([ADR-0013](../../docs/decisions/0013-setting-devices-up.md)). It also says how far an `Idempotency-Key` is unique. An app of 1.4 sends no name and reads no new field, so nothing breaks.
- **1.4** adds a home's devices: a challenge to register one at set-up, the registration that the app relays, reading them, and removing one ([ADR-0012](../../docs/decisions/0012-registering-devices.md)). An app of 1.3 calls none of it, so nothing breaks.
- **1.3** lets a refresh token refresh again just after its first use, while the token that replaced it is unused, so that an answer lost on the way does not end the session ([ADR-0011](../../docs/decisions/0011-refreshing-again.md)). An app of 1.2 never presents a token again, so nothing breaks.
- **1.2** writes the email's and the name's patterns so that every engine reads them alike ([ADR-0010](../../docs/decisions/0010-patterns.md)). The email's now refuses control characters too. No app exists yet, and the cloud keeps only the emails that providers have verified, so nothing breaks.
- **1.1** adds homes: creating and changing them, the people in them and their roles, profiles, invitations, handing a home over, and deleting it. It also says what a refused ID token gets when it links an identity, what a name may hold, and what "other members" means when an account is deleted.
- **1.0** signs people in, and lets them see and change their account, its identities and its sessions, and delete it.

> **Implemented:** version 1.24 by the cloud, but for Apple: a home's devices, their registration ([ai-cloud#25](https://github.com/trungnguyen278/ai-cloud/pull/25)), whether they are `connected`, their kind, model and software ([ai-cloud#27](https://github.com/trungnguyen278/ai-cloud/pull/27)), their names ([ai-cloud#28](https://github.com/trungnguyen278/ai-cloud/pull/28)), and JSON that every side can hold, with `400` for a body that the cloud cannot read ([ai-cloud#29](https://github.com/trungnguyen278/ai-cloud/pull/29)), a change's `etag` in its body ([ai-cloud#33](https://github.com/trungnguyen278/ai-cloud/pull/33)), the forms' characters ([ai-cloud#34](https://github.com/trungnguyen278/ai-cloud/pull/34)), any revocation hint ([ai-cloud#35](https://github.com/trungnguyen278/ai-cloud/pull/35)), a device's `update` ([ai-cloud#38](https://github.com/trungnguyen278/ai-cloud/pull/38)), the update requests ([ai-cloud#39](https://github.com/trungnguyen278/ai-cloud/pull/39)), `device_answer_timeout` held to its [limit](#limits) ([ai-cloud#46](https://github.com/trungnguyen278/ai-cloud/pull/46)), the page at `/join`, which opens the app with its own link ([ai-cloud#56](https://github.com/trungnguyen278/ai-cloud/pull/56)), and every name by the rules of [Names](#names), which it refuses in a request, cleans in what it did not check, and shows as every side does ([ai-cloud#57](https://github.com/trungnguyen278/ai-cloud/pull/57)), all trimmed as it keeps them, with its word for a person for a first sign-in without a name ([ai-cloud#58](https://github.com/trungnguyen278/ai-cloud/pull/58)), and 1.16's: an invitation's `join_url`, at the address of its public pages, which serve `/join` and the two files that let a phone open the app there, an identity linked with `account_id_token` and removed with `:delete`, and `sessions:deleteOthers` ([ai-cloud#62](https://github.com/trungnguyen278/ai-cloud/pull/62)); 1.17's: a device's `drop_in` and `:configureDropIn`, which it relays on the cloud link 3.15, while the service's switch, off at first, allows Drop In ([ai-cloud#73](https://github.com/trungnguyen278/ai-cloud/pull/73)), the Drop Ins, which it opens in their rooms and ends ([ai-cloud#74](https://github.com/trungnguyen278/ai-cloud/pull/74)), also as their people go, and their records, which it keeps for `drop_in_retention` ([ai-cloud#75](https://github.com/trungnguyen278/ai-cloud/pull/75)); 1.18's: a home of one owner, and members who manage its devices, into which it turned the admins of before ([ai-cloud#80](https://github.com/trungnguyen278/ai-cloud/pull/80)); and 1.19's: a device's `setup`, as the device last reported it, and `:openSetup`, which it relays on the cloud link 3.16 ([ai-cloud#81](https://github.com/trungnguyen278/ai-cloud/pull/81)); and 1.20's `:deleteEnded` ([ai-cloud#82](https://github.com/trungnguyen278/ai-cloud/pull/82)); 1.21's: a device's `held`, while the cloud holds it, and `:confirm`, which lifts the hold, both as the cloud link 3.17 has them ([ai-cloud#85](https://github.com/trungnguyen278/ai-cloud/pull/85)); 1.22's rates on the requests that it relays to a device, past either of which it answers `429` with `Retry-After`, and while it cannot count them `503`, before it asks the device, and toward which a request that the device was not asked does not count, unless the store of its rates was lost after it counted the request, which errs toward the rates ([ai-cloud#83](https://github.com/trungnguyen278/ai-cloud/pull/83)); and 1.23's `drop_in`, `setup`, update fields and `actions` by the version of the device's latest session, and its update fields and `actions` by its latest `hello` while it is `required` ([ai-cloud#84](https://github.com/trungnguyen278/ai-cloud/pull/84)), with `channels` and `waiting_for` from the cloud link 3.9, which added them, and `409` `device_not_connected` to an update request for a `required` device, as its `actions` offer one ([ai-cloud#85](https://github.com/trungnguyen278/ai-cloud/pull/85)); and 1.24, which asks nothing new of it, and whose `sign-out.json` it replays ([ai-cloud#88](https://github.com/trungnguyen278/ai-cloud/pull/88), 42a9216). It answers the `503` of a cloud that cannot serve ([Errors](#errors)), `temporarily_unavailable` at its OAuth endpoints and `about:blank` on the API, with no `Retry-After`: while a sign-in provider cannot be reached, for a fresh sign-in ([ai-cloud#18](https://github.com/trungnguyen278/ai-cloud/pull/18)), or its store of nonces ([ai-cloud#83](https://github.com/trungnguyen278/ai-cloud/pull/83)), and, at every endpoint, while Redis or PostgreSQL cannot serve the request, a statement with no answer in time ([ai-cloud#87](https://github.com/trungnguyen278/ai-cloud/pull/87), 04bb506) and a Redis whose memory is full included; a store set up wrong, which refuses the cloud's credentials or whose certificate does not verify, gets `500`, which no wait mends ([ai-cloud#88](https://github.com/trungnguyen278/ai-cloud/pull/88)). Version 1.24 by the app, but for signing in with Google and Apple: all of 1.16 in its client ([ai-app#24](https://github.com/trungnguyen278/ai-app/pull/24), [ai-app#25](https://github.com/trungnguyen278/ai-app/pull/25), [ai-app#33](https://github.com/trungnguyen278/ai-app/pull/33), [ai-app#34](https://github.com/trungnguyen278/ai-app/pull/34), [ai-app#35](https://github.com/trungnguyen278/ai-app/pull/35), [ai-app#38](https://github.com/trungnguyen278/ai-app/pull/38), [ai-app#44](https://github.com/trungnguyen278/ai-app/pull/44), [ai-app#58](https://github.com/trungnguyen278/ai-app/pull/58), [ai-app#60](https://github.com/trungnguyen278/ai-app/pull/60)), of 1.17, a device's `drop_in` and `:configureDropIn` ([ai-app#61](https://github.com/trungnguyen278/ai-app/pull/61)), and Drop Ins, sound only, with the home's records on a page of their own ([ai-app#62](https://github.com/trungnguyen278/ai-app/pull/62)), of 1.18, a home of one owner and members, who manage its devices, also on its screens, whose person page has no role to choose ([ai-app#68](https://github.com/trungnguyen278/ai-app/pull/68)), of 1.19, a device's `setup` and `:openSetup` ([ai-app#69](https://github.com/trungnguyen278/ai-app/pull/69)), of 1.20 to 1.22, `:deleteEnded`, a device's `held` and `:confirm`, and the wait that a `429` past a rate gives ([ai-app#70](https://github.com/trungnguyen278/ai-app/pull/70), [ai-app#71](https://github.com/trungnguyen278/ai-app/pull/71)), of 1.23, a device's fields by the version of its latest session, as it read them already ([ai-app#71](https://github.com/trungnguyen278/ai-app/pull/71)), and of 1.24, a sign-out's revocation, sent again after no answer, a `429` or a `5xx`, also once the app starts again, with the refresh token set apart for that alone, a change sent again with the `Idempotency-Key` that it first sent, also when the person tries again, and a refresh sent again at once after a `5xx` ([ai-app#75](https://github.com/trungnguyen278/ai-app/pull/75), a291e8b); on its screens, every name as every side shows it, and fields that drop what no name holds as it is typed ([ai-app#58](https://github.com/trungnguyen278/ai-app/pull/58)), signing in with the development provider, the session, the account, homes with their people, profiles, invitations and joining, also from the app's own link ([ai-app#55](https://github.com/trungnguyen278/ai-app/pull/55)), with the cloud's `join_url` ([ai-app#60](https://github.com/trungnguyen278/ai-app/pull/60)), a home's devices, which the owner and the members rename and remove ([ai-app#26](https://github.com/trungnguyen278/ai-app/pull/26), [ai-app#68](https://github.com/trungnguyen278/ai-app/pull/68)), adding a device, through set-up's screens ([ai-app#27](https://github.com/trungnguyen278/ai-app/pull/27)), a device's updates, which the owner and the members install, cancel and configure ([ai-app#38](https://github.com/trungnguyen278/ai-app/pull/38), [ai-app#68](https://github.com/trungnguyen278/ai-app/pull/68)), and follow for a while after a request whose outcome may come later ([ai-app#39](https://github.com/trungnguyen278/ai-app/pull/39), [ai-app#44](https://github.com/trungnguyen278/ai-app/pull/44)), a device's Drop In setting, which the owner and the members turn on, behind the phone's lock, and off ([ai-app#61](https://github.com/trungnguyen278/ai-app/pull/61), [ai-app#68](https://github.com/trungnguyen278/ai-app/pull/68)), a device's Wi-Fi network, which they change from its page by asking the device to open set-up ([ai-app#69](https://github.com/trungnguyen278/ai-app/pull/69)), and the home's ended Drop Ins, whose records the owner deletes at once, a held device, which the owner and the members confirm, once the phone has asked whether it is with them, or remove, and a request refused past a rate, which says when to ask again, and is offered again only then ([ai-app#70](https://github.com/trungnguyen278/ai-app/pull/70), [ai-app#71](https://github.com/trungnguyen278/ai-app/pull/71), [ai-app#72](https://github.com/trungnguyen278/ai-app/pull/72)).

## The cloud's address

The app's configuration names the cloud, as `https://`; `http://` only to a developer's own machine (SEC-1). The app drops a trailing slash from it, and appends:
- `/app/token` and `/app/revoke`: OAuth 2.0's token and revocation endpoints, without a version, as devices' `/device/token`;
- `/app/v1/…`: the API, whose major version is in its path ([ADR-0004](../../docs/decisions/0004-conventions.md)).

Devices may reach the cloud at another address, which the cloud gives with each challenge to register one ([Adding a device](#adding-a-device)). An invitation's link opens a page at a third, the cloud's public pages', which the cloud gives in the link ([Invitations](#invitations)). Since 1.16; 1.15 served that page at the address that the app calls.

Bodies are JSON (`application/json`) that every side can hold ([ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md)), except at the OAuth endpoints, which take form fields (`application/x-www-form-urlencoded`) as OAuth does. The schema and the examples write those fields as a JSON object. A body that the cloud cannot read or hold, or that breaks `schema.json`, gets `400`, `about:blank`.

**A request's body holds up to 64 KiB,** 65,536 bytes as sent. The cloud reads every body up to that size, one of exactly 64 KiB included, and answers a larger one with `413`, `about:blank`, at every endpoint, OAuth's included, without reading the rest ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §15.5.14). It answers at once when `Content-Length` says so, and otherwise once the body passes the size. Every body of this API fits within it, each field at the longest that `schema.json` allows. A link's body, two ID tokens with Apple's code, holds 20,541 bytes even with each of the code's characters escaped, as the app writes it, with `JSON.stringify`, which escapes only `"`, `\`, control characters and lone surrogates ([ECMA-262](https://tc39.es/ecma262/#sec-quotejsonstring), QuoteJSONString). Written with every character as a six-byte escape, which JSON allows ([RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), §7), it would hold 110,863, and get `413`. Every other JSON body fits even so: the largest, an ID token with Apple's code, holds 61,609 bytes with every character, names included, written as a six-byte escape. The largest form, the exchange of that ID token with that code, holds 16,120, under 16 KiB, even with every character that a form may percent-encode so encoded: a form leaves the characters of tokens as they are, ASCII letters, digits, `-`, `.` and `_` ([WHATWG URL](https://url.spec.whatwg.org/#application-x-www-form-urlencoded-percent-encode-set), read 2026-11-23), takes 3 bytes for any other printable ASCII character of the app's identifier or the code, and 12 at most for one of the session's label, 4 bytes of UTF-8 each percent-encoded.

## Signing in

```mermaid
sequenceDiagram
    participant A as App
    participant P as Google or Apple, on the phone
    participant C as ai-cloud
    A->>C: POST /app/v1/nonces
    C->>A: a nonce
    A->>P: sign in, with the nonce
    P->>A: an ID token, carrying the nonce
    A->>C: POST /app/token: the ID token, to exchange
    C->>A: an access token, and a refresh token
    A->>C: GET /app/v1/account, with the access token
    Note over A,C: later
    A->>C: POST /app/token: the refresh token
    C->>A: a new access token, and a new refresh token
```

### The nonce

```http
POST /app/v1/nonces HTTP/1.1
Host: cloud.example
```

```json
{"nonce": "2r-tHb7O8xo1FwnwZIpA8aUlvSLV_mOprWQ3d70JXq0", "expires_in": 300}
```

- **What it is:** 32 random bytes, base64url without padding. It is valid for one ID token, used once, within `expires_in` seconds.
- **The app gives it to the provider as it is:** `setNonce` for Google's Credential Manager, and the request's `nonce` for Sign in with Apple. The provider puts it in its ID token's `nonce` claim.
- **The cloud forgets a nonce** once it is used, or expired (SEC-12).
- **No sign-in is needed to ask for one,** so the cloud limits how many each address gets (SEC-15): past that, it answers `429`, and `503` while it cannot count them or reach its store of nonces ([Errors](#errors)).

### The exchange

The app gives the provider's ID token to the token endpoint ([RFC 8693](https://www.rfc-editor.org/rfc/rfc8693), Token Exchange):

```http
POST /app/token HTTP/1.1
Host: cloud.example
Content-Type: application/x-www-form-urlencoded

grant_type=urn%3Aietf%3Aparams%3Aoauth%3Agrant-type%3Atoken-exchange
&subject_token=eyJhbGciOiJSUzI1NiIsImtpZCI6...
&subject_token_type=urn%3Aietf%3Aparams%3Aoauth%3Atoken-type%3Aid_token
&client_id=ai-app
&session_label=Pixel%208
```

Its fields (`$defs/token_exchange_request`):

| Field | Content |
|---|---|
| `grant_type`, `subject_token_type` | As above |
| `subject_token` | The provider's ID token, as the provider gave it |
| `client_id` | The app's identifier, from its configuration (OAuth 2.0, for a public client) |
| `session_label` | Optional. What the person will see in the list of their sessions, such as the phone's model. Up to 100 characters, empty or following the rules of a [name](#names). |
| `authorization_code` | With Apple's ID token only: the authorization code that Sign in with Apple gave with it. |

**The cloud verifies the ID token itself** ([ADR-0008](../../docs/decisions/0008-sign-in.md), decision 2), and never trusts the app's reading of it:

1. **Its issuer** is a provider the cloud's configuration lists, and **its signature** verifies with that provider's published keys.

   | Provider | `iss` | `aud` |
   |---|---|---|
   | Google | `https://accounts.google.com` (or `accounts.google.com`) | One of the project's Google client IDs |
   | Apple | `https://appleid.apple.com` | The app's bundle identifier |

2. **Its audience** is one of the project's client identifiers, and **it has not expired.**
3. **Its `nonce`** is one the cloud issued, unexpired and unused, which it then forgets.
4. **Its `sub`** names the identity. An identity linked to an account signs in to that account. An identity linked to none creates an account, with the name and email the token gives ([ADR-0008](../../docs/decisions/0008-sign-in.md), decision 1). Accounts are never matched by email.
5. **With Apple's,** the cloud exchanges `authorization_code` with Apple for Apple's refresh token. It keeps that token, encrypted, for the identity, so that it can revoke it when the identity is removed or the account deleted, as Apple asks. A code Apple refuses fails the exchange.

The cloud answers as RFC 8693 does ([`schema.json`](schema.json), `$defs/token_response`):

```json
{"access_token": "Bq2lMIy1Dm5i3UuDFQ7iJw...", "issued_token_type": "urn:ietf:params:oauth:token-type:access_token",
 "token_type": "Bearer", "expires_in": 600, "refresh_token": "rT1n9v0wq8cT2zrQyD6qG8..."}
```

- **The access token** goes with every request to `/app/v1/…`, as `Authorization: Bearer` ([RFC 6750](https://www.rfc-editor.org/rfc/rfc6750)). It is opaque to the app.
- **Every token** of this API, ID, access or refresh, is written in base64url and dots, as JWTs are ([RFC 7515](https://www.rfc-editor.org/rfc/rfc7515), §2 and §7.1; [RFC 7516](https://www.rfc-editor.org/rfc/rfc7516), §7.1), and a form carries it as it is. The cloud makes its access tokens as JWTs, and its refresh tokens as random bytes in base64url ([ai-cloud](https://github.com/trungnguyen278/ai-cloud) 1b2ff2c, `accounts/service/accounts.py` and `accounts/domain/model.py`); a provider's ID token is a JWT ([OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html), §2).
- **The refresh token** starts a session: one app, on one phone. The app keeps it in the phone's secure storage, the Keystore or the Keychain, and nowhere else.

### Refreshing

Before its access token expires, or when a request is refused with `401`, the app refreshes:

```http
POST /app/token HTTP/1.1
Host: cloud.example
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token&refresh_token=rT1n9v0wq8cT2zrQyD6qG8...&client_id=ai-app
```

- **The answer is the same as the exchange's,** with a new refresh token. The app replaces the old one at once.
- **Rotation:** a refresh token works once ([RFC 9700](https://www.rfc-editor.org/rfc/rfc9700), §4.14.2), but for a retry ([ADR-0011](../../docs/decisions/0011-refreshing-again.md)).
  - **A retry:** for `refresh_reuse` after its first use, while the token that replaced it has not been used, a refresh token refreshes again. The cloud answers with new tokens, and the ones it gave before stop working.
  - **The app sends a refresh again** at once, with the same refresh token, when no answer came, and since 1.24 after a `5xx` too, since the cloud may have made the refresh and lost its answer ([Errors](#errors)). A refresh so made is picked up within `refresh_reuse`. If the cloud made it, but cannot serve again until `refresh_reuse` has passed, the next refresh gets `invalid_grant`, and the person signs in again.
  - **Any other token presented again** was stolen or replayed: the cloud refuses it with `invalid_grant`, and ends its session, so that no copy works.
- **A session left unused** for `refresh_idle` ends.
- **After `invalid_grant`,** the app signs in again.

### Signing out

```http
POST /app/revoke HTTP/1.1
Host: cloud.example
Content-Type: application/x-www-form-urlencoded

token=rT1n9v0wq8cT2zrQyD6qG8...&token_type_hint=refresh_token&client_id=ai-app
```

The cloud ends the session, and answers `200`, even when the token is invalid: unknown, expired or revoked already. Such a token needs no error, since the app could do nothing with one, and its revocation's purpose is met ([RFC 7009](https://www.rfc-editor.org/rfc/rfc7009), §2.2). A form that breaks [`schema.json`](schema.json) is a malformed request instead, and gets `400` `invalid_request` (§2.2.1; [RFC 6749](https://www.rfc-editor.org/rfc/rfc6749), §5.2), such as one without a `token`, or whose token holds a character that no token has had since 1.8; a `client_id` that is not the app's gets `401` `invalid_client` ([Errors](#errors)).

The app signs the phone out at once, whatever the answer, and when none comes: it deletes its access token, and shows the sign-in screen. Before it sends the revocation, it sets the refresh token apart, in the phone's secure storage, for its revocation alone, so that an app stopped while the request runs still holds it: it never refreshes with it, nor signs the person in with it. It deletes it after the first `200`, which ends the session, or another `4xx`, which sending it again would not change. Since 1.24, so, on a phone that keeps the app's data, the session never outlives the sign-out for good ([`sign-out.json`](examples/sign-out.json)):
- **After no answer, a `429` or a `5xx`,** the session may still be open, as RFC 7009 has a client "assume the token still exists" after a `503`, and lets it "retry after a reasonable delay" (§2.2.1). The app sends the revocation again after a random wait, from 0 to `min(revoke_max, revoke_first × 2ⁿ)`, where n counts the waits before this one in a row: the first wait is up to `revoke_first`, and each later one up to twice as long as the one before could be. This is exponential backoff with full jitter, as a device's reconnection ([the cloud link](../cloud/README.md#staying-connected)), and no sooner than `Retry-After` if an answer has one. When the app starts, it sends a revocation that waits at once, and n starts again at 0: if that one fails too, the wait after it is up to `revoke_first`.
- **A phone that loses the app's data** before its revocation goes through, as when the app is removed, its data cleared or the phone reset, holds the refresh token no more, and nor does anyone: the session ends `refresh_idle` after its last use, as any session left unused ([Refreshing](#refreshing)), or once it is ended from another phone ([Sessions](#sessions)), as in 1.23.
- **Each token so kept waits on its own:** a person who signs in again meanwhile, into this account or another, has a new session beside it.
- **The person sees** the phone signed out, as after any sign-out, and nothing of the revocation that waits, as Amplify tells an app whose revocation failed that the "User is signed out of the device", and gives it the refresh token to revoke later, since "the token is still valid when revoking it failed" ([Amplify's sign-out](https://docs.amplify.aws/swift/build-a-backend/auth/connect-your-frontend/sign-out/); [`AWSCognitoSignOutResult.swift`](https://github.com/aws-amplify/amplify-swift/blob/2437f4f651780e1083c8160fb58672f714cc141b/AmplifyPlugins/Auth/Sources/AWSCognitoAuthPlugin/Models/AWSCognitoSignOutResult.swift); read 2026-12-26). Until the session ends, the person's other phones list it in [Sessions](#sessions), where it is ended with no fresh sign-in.
- **Not Auth0's way,** whose credentials manager clears a phone's credentials only once the revocation succeeds: "Otherwise, the credentials will not be cleared" ([`CredentialsManager.swift`](https://github.com/auth0/Auth0.swift/blob/67675757a58e6640f5275922953c1dc6e16a9701/Auth0/CredentialsManager.swift), `revoke`, read 2026-12-26). A phone offline, or a cloud that cannot serve, would keep the person signed in on a phone that they may be giving away.
- 1.23 had the app delete its tokens whatever the answer, so that a session whose revocation failed lasted until `refresh_idle`, or until it was ended from another phone.

The hint, `token_type_hint`, says which kind of token the cloud looks for first: `refresh_token` or `access_token`. The cloud looks for the other kind too, and ignores a hint that it does not know, which changes nothing in its answer ([RFC 7009](https://www.rfc-editor.org/rfc/rfc7009), §2.1, §2.2). Since 1.9. Other servers do the same, or take no hint at all (read 2026-11-23):
- Keycloak never reads the hint, and tells a token's kind from the token itself (`TokenRevocationEndpoint.java`); node-oidc-provider looks for every kind when it does not know the hint (`lib/helpers/token_find.js`); Ory's fosite reads it only to choose which kind to look for first (`handler/oauth2/revocation.go`).
- Google's revocation takes the `token` alone ([Google](https://developers.google.com/identity/protocols/oauth2/web-server)), and Auth0's takes no hint ([Auth0](https://auth0.com/docs/api/authentication/revoke-refresh-token/revoke-refresh-token)). Okta lists three hints, `device_secret` among them, and documents no answer to another ([Okta](https://developer.okta.com/docs/api/openapi/okta-oauth/oauth/customas/revokecustomas)).
- RFC 7009 keeps `unsupported_token_type` for a token whose kind the server does not revoke, not for a hint (§2.2.1), and IANA registers three hints, `pct` of UMA 2.0 among them ([OAuth Token Type Hints](https://www.iana.org/assignments/oauth-parameters/oauth-parameters.xhtml#token-type-hint)).

### Requests

- **Every request to `/app/v1/…` carries the access token,** except asking for a nonce, and the development endpoint.
- **A missing, expired or revoked token** gets `401`, with `WWW-Authenticate: Bearer error="invalid_token"` (RFC 6750).
- **The cloud confines every request** to the account the token names, and to that account's homes (SEC-6).
- **`Idempotency-Key`** ([ADR-0004](../../docs/decisions/0004-conventions.md)) goes on the requests this specification names, so that a retry does not create a thing twice. Its value is a UUID that the app makes, as a quoted string: `Idempotency-Key: "01a1a06c-1400-75e6-a77f-f2149dbe59d5"`.
  - **A retry** is the same request with the same key: the same method, path and body. It gets the first answer, for `idempotency_retention`.
  - **A key's uniqueness is its kind of request's,** within its account, as [the IETF's draft](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/), version 08, leaves it to the server (§2.2). Within a kind, such as creating a home or registering a device, a key that comes with another path or body gets `422`. On another kind of request, the same key is no retry: the cloud may answer `422`, or take it as a new request. So the app makes a new key for each new request.
  - **No key** gets `400`, and **a retry while the first request still runs** gets `409`, which the app tries again (§2.7). These and `422` are `about:blank`.
- **`etag`** ([ADR-0004](../../docs/decisions/0004-conventions.md), Google's [AIP-154](https://google.aip.dev/154)): the account, a home, a person in it and a device each have one, which changes when what people may change of it does. A `PATCH` that brings it in its body, beside the fields to change, makes the change only if the thing still has that etag, compared as written. Otherwise the cloud changes nothing and answers `409` `etag_mismatch`, and the app reads the thing again. A retry whose first try made the change gets it too, and the app, reading again, finds its change made. A `PATCH` without an etag makes the change whatever the thing's etag, and one with an etag alone, nothing to change, gets `400`.
  - **The etags are weak,** `W/"…"`: they do not change with what the cloud learns, such as a device's `connected`, nor with what each person sees, such as `current`, so that a change does not race them. RFC 9110 has a tag that does not change with every change of what `GET` answers marked weak (§8.8.3).
  - **Not for caching:** the API gives an etag in the body only: it sends no `ETag` header field, and answers no `GET` with `304`. A weak etag stays while what the cloud learns changes, such as a device's `connected` and `update`, and RFC 9110 lets a weak tag validate a stored answer through such changes (§8.8.1, §13.1.2): a `304` to an `If-None-Match` that named it would hide them. Since 1.10.
  - **Not in `If-Match`:** RFC 9110 compares `If-Match` strongly, and a weak tag never matches there (§13.1.1, §8.8.3.2). Apps of 1.1 to 1.6 sent the etag as `If-Match`, so the cloud still takes it there for them, as long as it speaks this major version ([ADR-0003](../../docs/decisions/0003-compatibility.md)): compared as written, `*` matching any, with `412` when it does not match. An app of 1.7 sends no `If-Match`. When a request brings both, the cloud checks each.
  - **Prior art,** read 2026-11-22: AIP-154 sends an update's etag in the resource itself, lets an etag be weak, and refuses one that no longer matches with `ABORTED`, which Google's APIs answer as `409` (`google/rpc/code.proto`). GitHub supports no conditional request on a write ([best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)), and replaces a file only with its `sha` in the body ([contents](https://docs.github.com/en/rest/repos/contents)). Azure's [guidelines](https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md#conditional-requests) take `If-Match` with a hash of the whole resource, and weak tags where only some changes matter. Stripe has neither, and locks an object that two requests change at once ([rate limits](https://docs.stripe.com/rate-limits#object-lock-timeouts)).

## Names

A name that a request sets is shown to other people, often inside other text: in the app, on a device's screen, in an e-mail, and to the AI of a conversation. Every side isolates a value from the text around it ([ADR-0020](../../docs/decisions/0020-python-messageformat.md)), but some characters reach outside an isolate, or reorder the name inside it unseen, so that one name looks like another ([UAX #9](https://www.unicode.org/reports/tr9/tr9-52.html), BD9, X6a, X8, §2.6); others show nothing, or carry text that people do not see and an AI reads. So a name follows four rules ([ADR-0021](../../docs/decisions/0021-values-people-write.md)):
1. **It holds none of these:**
   - control characters, U+0000 to U+001F and U+007F to U+009F, the line breaks among them;
   - the line and paragraph separators, U+2028 and U+2029;
   - the characters that set the direction of text: the marks U+061C, U+200E and U+200F; the embeddings and overrides, U+202A to U+202E; and the isolates, U+2066 to U+2069.
2. **It shows something:** not spaces alone, nor characters that show nothing alone, such as U+200B, U+2060, U+FEFF, U+00AD, U+3164, U+FFA0 or U+2800. These are Unicode 18.0's White_Space and Default_Ignorable_Code_Point characters, and U+2800, the blank Braille pattern. Beside a character that shows, they stay.
3. **A variation selector follows a character,** one at most.
4. **Tag characters, U+E0000 to U+E007F, come only in a flag** ([UTS #51](https://www.unicode.org/reports/tr51/tr51-31.html#flag-emoji-tag-sequences), Annex C.1): U+1F3F4, then 3 to 7 tags of digits and small letters, which name a subdivision, such as `gbwls` for Wales, or a region of three digits, then U+E007F.

`$defs/name` in `schema.json` writes the four rules as four patterns, and every name and label of the API points there.
- **The cloud refuses a name that breaks them** in every request, with `400`, and a `session_label` that does, with `invalid_request`. It gives none in an answer.
- **The cloud trims every name and label that it keeps,** as Mastodon and GitLab trim a display name before they keep it ([Mastodon's `Account`](https://github.com/mastodon/mastodon/blob/cd39106e962d44659214b427837355aeca0c96ba/app/models/account.rb#L535), `prepare_contents`; [GitLab's `User`](https://gitlab.com/gitlab-org/gitlab/-/blob/a79cb85abe8fae2f50de53741aec86ded5ba71c3/app/models/user.rb#L889), `strip_attributes!`; read on 2026-12-18), since a space at a name's end shows in every sentence that holds it: it removes from the start the white space and the variation selectors before the first other character, and from the end the white space that ends it. White space is Unicode 18.0's White_Space. A request's name is trimmed after its check, so that what is left still meets `$defs/name`, and the answer gives it trimmed, as [`examples/names.json`](examples/names.json) shows.
- **The cloud cleans the names that it did not check:** the name that it starts an account with, the provider's or else the e-mail's before the @, and every name and label that it kept before 1.15, in its records and in the first answers that it keeps for retries. It cuts each to 100 characters, cleans it as every side shows a value, below, removes the tags outside a flag, trims it, and then removes each selector that follows another selector, so that what is left meets `$defs/name`. A name that then shows nothing takes what a missing name of its kind takes:
  - an account's, the e-mail's before the @, as at sign-in. An e-mail that shows nothing before the @ counts as none;
  - a person's in a home, their account's, which it started as;
  - a device's, none: the app shows its name for the device's kind ([Naming a device](#naming-a-device));
  - a session's label, none;
  - a home's and a profile's, which only requests set, and an account's without an e-mail, also at sign-in, the cloud's word for a home or a person, in the first of the home's or the account's languages that its catalogs have, or else in English, until someone renames them. A sign-in never fails for want of a name.
- **The app removes the characters of rule 1 as a person types,** as a browser's text field removes line breaks ([HTML](https://html.spec.whatwg.org/multipage/input.html#text-(type=text)-state-and-search-state-(type=search)), the value sanitization algorithm), and its own checks, which it generates from `schema.json`, refuse the rest before it sends, so that nobody meets the `400`.
- **Every side shows a value so,** whatever its source, such as a network's name at set-up, which no schema of ours limits: in its catalog module, isolated or not, and wherever it shows a value alone. [`vectors/showing.json`](../../vectors/showing.json) says what each side shows.
  - **Each line break or separator becomes a space:** U+0009 to U+000D, U+001C to U+001F, U+0085, U+2028 and U+2029, as Discourse and Signal put a name or a message on one line. A carriage return then a line feed is one line break, one newline function by the Unicode Standard ([§5.8.1](https://www.unicode.org/versions/Unicode18.0.0/core-spec/chapter-5/#G21019), Table 5-2), and becomes one space. With any character between them, even one that the next step removes, they are two line breaks, as Python's `str.splitlines` reads them.
  - **The other characters of rule 1 are removed.**
  - **A value that then shows nothing** gets what the side shows for a missing one, as matrix-js-sdk does for a member's name: for a device, the app's name for its kind.
  - **Everything else stays as written:** letters of every script, emoji with their joiners, selectors and tags, and U+200C, which Persian writes between letters. A tag or a selector moves no text, so showing keeps them.

## The account

### Reading it

`GET /app/v1/account`:

```json
{"id": "01a190f9-0000-7a1c-9b2e-4d7f6a1b2c3d", "display_name": "Linh", "email": "linh@example.com",
 "languages": ["vi", "en"], "create_time": "2026-10-31T08:00:00Z", "etag": "W/\"2\"",
 "identities": [{"id": "01a190f9-000a-7b2d-8c3f-5e8a7b2c3d4e", "provider": "google",
                 "email": "linh@example.com", "create_time": "2026-10-31T08:00:00Z"}]}
```

- **`display_name` and `email`** start as the provider gave them, the name cleaned as [Names](#names) has it. An email may be missing: Apple gives one at the first sign-in only, and may give a relay.
- **`languages`** are the person's, most preferred first ([ADR-0002](../../docs/decisions/0002-languages.md)). They start empty: the app sets them.
- **`identities`** are the ways to sign in. The account outlives any one of them.

### Changing it

`PATCH /app/v1/account`, with the fields to change: `display_name`, `languages`, or both. The cloud answers with the account.

- **`etag`,** the account's, makes the change only if nobody changed the account since it was read ([Requests](#requests)). Otherwise the cloud answers `409` `etag_mismatch`.
- **`display_name`** is 1 to 100 characters, and **`languages`** 0 to 10 BCP 47 tags. A name that breaks the rules of a [name](#names) gets `400`.

### Deleting it

Deleting is for good, and a phone left unlocked must not be enough for it. So the person signs in again first: the app gets a nonce, and an ID token of one of the account's identities, as for signing in.

`POST /app/v1/account:delete`, with `{"id_token": "…"}`, deletes the account and everything that is the person's ([ADR-0005](../../docs/decisions/0005-homes.md), PRIV-4). It then answers `204`.

- **The ID token** must verify as for the exchange, name one of the account's identities, and be at most `recent_sign_in` old. Otherwise the cloud answers `403` `recent_sign_in_required`. With Apple's, `authorization_code` comes too.
- **The phone's own lock, too:** right before the app sends the request, it asks the phone's lock, its biometrics or its passcode, with the system's own prompt, and goes no further unless the person passes it. A fresh sign-in alone would not stop a person who holds the phone unlocked: on Android, Google's sheet "supports Automatic Sign-In, which removes manual steps for returning users who have already authorized the app" ([Google](https://developer.android.com/identity/sign-in/credential-manager-siwg)), so a fresh ID token may come with one tap or none. A phone with no lock asks nothing more. Nothing of it goes to the cloud, which cannot check it ([ADR-0025](../../docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md)).
- **It ends every session,** and revokes Apple's tokens with the refresh tokens the cloud keeps.
- **The owner of a home with other members** gets `409` `owns_home_with_members`, until they hand the home over or delete it. Other members means other people with accounts: a home whose other people are all profiles goes with the account, since a profile cannot take a home over ([ADR-0009](../../docs/decisions/0009-people-in-a-home.md), decision 7).
- **In a home the account does not own,** its person is removed, as if they had left.
- **The cloud serves a page on the web** to request the same, as Google Play requires ([ADR-0008](../../docs/decisions/0008-sign-in.md), decision 4). The page is not part of this API.

### Identities

Linking or removing an identity changes who can get into the account, so it takes a fresh sign-in first, as deleting the account does ([ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md), decisions 1 and 2). Since 1.16.

- **The phone's own lock, too:** right before the app links or removes an identity, it asks the phone's lock, as to delete the account ([ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md), decision 8).

- **Linking another provider:** the person signs in again with an identity that is already the account's, then with the new provider, each with a nonce of its own, as for signing in. The app then sends `POST /app/v1/account/identities` with `{"id_token": "…", "account_id_token": "…"}`: `id_token` is the new provider's, with `authorization_code` beside Apple's, and `account_id_token` the account's own. The cloud verifies both as for the exchange, and answers `201` with the new identity.
  - **`account_id_token`** must verify as for the exchange, name one of the account's identities, and be at most `recent_sign_in` old. Otherwise the cloud answers `403` `recent_sign_in_required`, before it reads the new identity. It needs no `authorization_code`: the cloud keeps Apple's refresh token for that identity already.
  - An identity already linked to another account gets `409` `identity_taken`.
  - One already linked to this account gets `409` `identity_linked`.
  - An `id_token` that fails gets `403`.
- **Removing one:** the person signs in again with an identity that stays, then `POST /app/v1/account/identities/{identity_id}:delete`, with `{"id_token": "…"}`, which answers `204`. Signing in with one that stays also proves that the person can still get in. The call is a custom method, as deleting the account is, since a `DELETE` carries no body: its content "has no generally defined semantics" ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110#section-9.3.5), §9.3.5). 1.15 removed one with ~~`DELETE /app/v1/account/identities/{id}`~~.
  - **The last identity** gets `409` `last_identity`, before the cloud reads the ID token, which could name no identity that stays: the person deletes the account instead. The app, which reads the account's identities, offers no way to remove it.
  - **The ID token** must verify as for the exchange, name one of the account's identities but the one removed, and be at most `recent_sign_in` old. Otherwise the cloud answers `403` `recent_sign_in_required`.
  - **Both checks are made against the account as the cloud removes the identity,** with no other change to the account in between, so that two removals at once never leave it without one.
  - **Removing Apple's** revokes its tokens, with the refresh token that the cloud keeps.
- **Then the other sessions:** after either change, the app offers to sign out of the account's other phones, with `:deleteOthers` ([Sessions](#sessions)), as [ASVS 5.0](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x16-V7-Session-Management.md)'s 7.4.3 asks after a way to sign in changes.

### Sessions

`GET /app/v1/account/sessions` lists the account's sessions, in pages ([ADR-0004](../../docs/decisions/0004-conventions.md)):

```json
{"sessions": [{"id": "01a190f9-0014-7c3e-ad4a-6f9b8c3d4e5f", "label": "Pixel 8",
               "create_time": "2026-10-31T08:00:00Z", "last_use_time": "2026-10-31T09:12:00Z",
               "current": true}],
 "next_page_token": ""}
```

- **Paging:** `page_size`, from 1 to 50, 20 when absent; `page_token`, from the previous page. An empty `next_page_token` means there are no more.
- **`current`** marks the session of the token that asks.
- **Ending a session:** `DELETE /app/v1/account/sessions/{id}`, which answers `204`.
- **Ending every other session:** `POST /app/v1/account/sessions:deleteOthers`, with no body, ends every session of the account but the one that asks, and answers `204`, also when there is none. The app offers it beside the list, and after an identity is linked or removed ([Identities](#identities)). Since 1.16.
- **Neither asks a fresh sign-in:** ending a session only takes access away, and the person who needs it most has just lost a phone, to which a provider may send the code that a fresh sign-in asks ([ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md), decision 4).
- **Another phone keeps nothing:** an ended session's refresh token and its access tokens stop working at once, as [ASVS 5.0](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x16-V7-Session-Management.md)'s 7.4.1 asks: "the application disallows any further use of the session". The cloud reads each access token's session at every request. The app tells the person that the other phones are signed out, with no time ([ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md), decision 5).

## Homes

A home owns devices, and people are its members ([ADR-0005](../../docs/decisions/0005-homes.md), [ADR-0009](../../docs/decisions/0009-people-in-a-home.md)).

### What each role may do

| | Owner | Member |
|---|---|---|
| See the home, who is in it, and its devices | ✓ | ✓ |
| Change the home's name, time zone, languages and place | ✓ | |
| Add, rename and remove devices | ✓ | ✓ |
| Ask a device to install an update, and change its automatic updates and its channel | ✓ | ✓ |
| Ask a device to open set-up, to give it another network | ✓ | ✓ |
| Confirm a held device, so that it connects again | ✓ | ✓ |
| Turn a device's Drop In on and off | ✓ | ✓ |
| Drop in on a device whose Drop In is on, and read and end their own Drop Ins | ✓ | ✓ |
| Read and end anyone's Drop Ins, and delete their records | ✓ | |
| Invite people, and add profiles | ✓ | |
| Rename or remove the other people, and profiles | ✓ | |
| Hand the home over, and delete it | ✓ | |
| Rename themself | ✓ | ✓ |
| Leave the home | | ✓ |

- **A home has one owner, and its other people with an account are members,** since 1.18: the members manage the home's devices, and the owner alone its people, the home itself, and other people's Drop Ins, as on SmartThings. 1.17 also had admins, whom the cloud has made members ([ADR-0028](../../docs/decisions/0028-a-home-without-admins.md)).
- **A home the account is not in** answers `404`, as if it did not exist, and so does anything in it (SEC-6). So does an identifier that the home does not hold.
- **A role that does not allow a request** gets `403` `role_required`.
- **A role the app does not know,** from a later version, counts as `member`, and **a kind it does not know** as `profile`. The app offers nothing more for them.

### Creating a home

`POST /app/v1/homes`, with an `Idempotency-Key`:

```json
{"name": "Nhà Linh", "time_zone": "Asia/Ho_Chi_Minh", "languages": ["vi", "en"]}
```

The cloud answers `201`, with the home. The person who asks is its owner.

```json
{"id": "01a1a06c-1400-7ffd-b448-26955bb4d510", "name": "Nhà Linh", "time_zone": "Asia/Ho_Chi_Minh",
 "languages": ["vi", "en"], "member_id": "01a1a06c-1400-7375-973f-8d9c68138cc8", "role": "owner",
 "create_time": "2026-11-03T08:00:00Z", "etag": "W/\"1\""}
```

- **Nobody gets a home by signing in.** For an account with none, the app offers to create one, with the phone's time zone and languages to start from.
- **`member_id` and `role`** are those of the person who asks.
- **`name`** is 1 to 100 characters, following the rules of a [name](#names).
- **`time_zone`** is an IANA name. The cloud answers `400` to one it does not know.
- **`languages`** are 1 to 10 BCP 47 tags, most preferred first: what the home's devices speak, until their own settings say otherwise ([ADR-0002](../../docs/decisions/0002-languages.md)).
- **`place_id`,** which may be left out, is the home's [place](#a-homes-place), from a search. Since 1.25.
- **An account already in `homes_per_account` homes** gets `409` `home_limit_reached`.

### Reading and changing a home

- **Listing:** `GET /app/v1/homes` lists the homes the account is in, in pages, as sessions are: `{"homes": […], "next_page_token": ""}`.
- **Reading one:** `GET /app/v1/homes/{home_id}`.
- **Changing it:** `PATCH /app/v1/homes/{home_id}`, for the owner, with the fields to change: `name`, `time_zone`, `languages`, and, since 1.25, `place_id`. The cloud answers with the home. Its `etag` works as the account's.

### A home's place

A home may have a place: the ward, commune or town that it is in. The cloud uses it when someone in the home asks for something that depends on where the home is, such as the weather, and names no other place ([ADR-0037](../../docs/decisions/0037-a-homes-place.md)). It is optional: the app offers it when a home is created, and in the home's settings, and nothing else waits for it.

**Searching:** `POST /app/v1/places:search`, for anyone signed in, with what the person typed:

```json
{"query": "ba dinh"}
```

The cloud answers `200`, with the places that match, the likeliest first, here three of them:

```json
{"places": [{"id": "vn:00004", "name": "Phường Ba Đình", "region": "Thành phố Hà Nội", "country": "VN"},
            {"id": "vn:16171", "name": "Xã Ba Đình", "region": "Tỉnh Thanh Hoá", "country": "VN"},
            {"id": "vn:00008", "name": "Phường Ngọc Hà", "region": "Thành phố Hà Nội", "country": "VN",
             "former_name": "Quận Ba Đình"}]}
```

- **`query`** is 1 to 100 characters, as typed. The cloud finds places by their present names, and by the former names of what they were made from, wards and districts alike. Either may come with the names of what the place is in, or was: its region, its former district, its former province. `phuong 1 quan 3` finds Phường Bàn Cờ, and `my tho tien giang` finds Phường Mỹ Tho, in Tỉnh Đồng Tháp now:
  - with or without accents, in any case, and with `d` for `đ`: `truc bach` finds the ward that Phường Trúc Bạch is now part of. When the query has accents, the names that have the same ones come first;
  - with or without the word for the kind of place, such as "phường";
  - before its last word is finished, so that the app can search as the person types.
- **`id`** names the place. The `id` of a place that was divided never names one of its parts: the part that takes the official code gets another `id`. The app sends it back as the cloud gave it, and reads nothing from it.
- **`name`** is the place's present name, with its kind where people say it, and **`region`**, the province or city that it is in, tells apart two places of one name. A place without one, such as a city that is a state, gives no `region`. Both are in the first of the account's languages that the cloud has them in, or else as people there write them.
- **`country`** is an [ISO 3166-1](https://www.iso.org/iso-3166-country-codes.html) alpha-2 code, which the app shows as the country's name in the person's language.
- **`former_name`** comes only when the query met a former name rather than the present one: the app shows it beside the place, as "formerly Quận Ba Đình". A former ward's comes with its district's, as "Phường 1, Quận 3", since dozens of today's wards are made from a former Phường 1. A former district gives each of the wards that any of it went to.
- **At most `places_per_search` places** ([Limits](#limits)), in no pages: the person types more to narrow them. **No match** is an empty list, not an error. So is a query with nothing to find in it, such as a space, the word "phường" alone, or the name of a region alone, such as `ha noi`, which is no place's: the app then asks for the name of the ward, commune or town.
- **The query goes in the body,** and not in the URL, which servers and proxies log (RFC 9110, §17.9), since it says where somebody lives. The request changes nothing and takes no `Idempotency-Key`. Google's own search of places is a `POST` too ([Autocomplete](https://developers.google.com/maps/documentation/places/web-service/place-autocomplete)).
- **The app searches when the person pauses in typing,** and shows only the answer to what the field holds now. An account over `place_search_rate` gets `429`.

**Setting it:** the owner sends the `id` as `place_id`, when [creating the home](#creating-a-home) or [changing it](#reading-and-changing-a-home). In a change, `null` removes the place, as in a JSON merge patch ([RFC 7396](https://www.rfc-editor.org/rfc/rfc7396)), and a change without `place_id` leaves it. An `id` that the cloud does not know, or whose place was divided or is gone with nothing in its stead, gets `409` `unknown_place`, and nothing is created or changed: the app has the person search again. The `id` that the home already has is always taken.

**Reading it:** the home gives its `place`, with `id`, `name`, `region` and `country`, to everyone in it, and no `place` when it has none.

```json
{"id": "vn:00004", "name": "Phường Ba Đình", "region": "Thành phố Hà Nội", "country": "VN"}
```

- **It is the place as it is now.** When a place is renamed, or its region is, the cloud gives the present name, and nobody sets the home again. When it is merged into another, the home's place is that other, with its `id`, and the former `id` still sets it. When it is divided, or goes with nothing in its stead, the home keeps the place as it last was until the owner picks another: the home has not moved. The API does not tell the app so; a later minor can.
- **Such a change does not change the home's `etag`,** since it is the cloud that learns it ([Requests](#requests)).
- **The time zone stays apart:** setting a place does not change the home's `time_zone`, by which its civil times go, such as a reminder's ([ADR-0004](../../docs/decisions/0004-conventions.md)), and the cloud takes neither from the other.
- **Without a place, the cloud guesses none,** neither from the time zone nor from an address on the internet: the assistant says that it does not know where the home is, and answers for a place that the person names.

### The people in a home

`GET /app/v1/homes/{home_id}/members` lists them, in pages, for anyone in the home:

```json
{"members": [{"id": "01a1a06c-1400-7375-973f-8d9c68138cc8", "kind": "account", "display_name": "Linh", "role": "owner",
              "current": true, "create_time": "2026-11-03T08:00:00Z", "etag": "W/\"1\""},
             {"id": "01a1a070-a7e0-7f57-8a14-d9e82cf62633", "kind": "profile", "display_name": "Bà",
              "current": false, "create_time": "2026-11-03T08:05:00Z", "etag": "W/\"1\""}],
 "next_page_token": ""}
```

- **`id`** names this person in this home. What the cloud keeps of a person refers to it.
- **`kind`** is `account`, for a person who signs in, or `profile`, for one who never does.
- **`role`** is `owner` or `member`; 1.17 also had `admin`. A profile has none.
- **`display_name`** is this home's name for the person. It starts as their account's name, and does not follow it afterwards.
- **`current`** marks the person who asks.
- **Nothing else about a person is shown:** no email, and nothing that ties them to their other homes.

**Adding a profile:** `POST /app/v1/homes/{home_id}/members`, for the owner, with an `Idempotency-Key` and `{"display_name": "Bà"}`, answers `201` with the member. People with accounts come by invitation. A home with `members_per_home` people gets `409` `member_limit_reached`.

**Changing a person:** `PATCH /app/v1/homes/{home_id}/members/{member_id}`, with the person's `etag` as for the account, answers with the member.
- **`display_name`,** 1 to 100 characters following the rules of a [name](#names), is for the owner to change on anyone, and for anyone on themself.
- **No role changes here:** only handing the home over changes one ([Handing a home over](#handing-a-home-over)). 1.17 took `role`, `admin` or `member`, which the cloud now ignores, as a field that it does not know.

**Removing a person:** `DELETE /app/v1/homes/{home_id}/members/{member_id}`, which answers `204`.
- **The owner** removes anyone else.
- **Anyone may remove themself:** that is leaving. The owner cannot, and gets `409` `owner_cannot_leave`: they hand the home over or delete it.
- **It deletes what belongs to that person in that home** ([ADR-0005](../../docs/decisions/0005-homes.md), decision 4; PRIV-4). What belongs to the home stays, and so do their account and their other homes. The app warns first.

### Invitations

People with accounts join with a code that works once.

**Making one:** `POST /app/v1/homes/{home_id}/invitations`, for the owner, with no body, answers `201`:

```json
{"id": "01a1a075-3bc0-7f24-afff-ec2f264278ac", "code": "_qkVmTR2PblWSSdl5dzV2U5KeCbtmjs4Pd7HS-vBAx4",
 "join_url": "https://pages.cloud.example/join#_qkVmTR2PblWSSdl5dzV2U5KeCbtmjs4Pd7HS-vBAx4",
 "invited_by": "Linh", "create_time": "2026-11-03T08:10:00Z", "expire_time": "2026-11-06T08:10:00Z"}
```

- **`code`** is 32 random bytes, base64url without padding. This answer is the only place it appears: the cloud keeps its hash.
- **No `Idempotency-Key`,** since the cloud could not repeat a code it does not keep. A retry makes another invitation, and the first expires unused.
- **A home with `invitations_per_home` open invitations** gets `409` `invitation_limit_reached`.

**Sharing it:** the answer's `join_url` is the link that the app shares, as it comes, as text or as a QR code: the cloud's public pages' address, then `/join#`, then the code ([ADR-0022](../../docs/decisions/0022-hostnames.md), decision 3). The cloud builds it from its configuration, as it gives devices `server`, so that the app holds no address of the pages. Since 1.16; 1.15 had the app build the link on the address that it calls.
- **The fragment stays out of every log.** A browser dereferences a link without it ([RFC 3986](https://www.rfc-editor.org/rfc/rfc3986), §3.5), so no server or tunnel sees the code.
- **The cloud serves `/join` at its public pages' address:** a page that says how to get the app. It serves there too, and there alone, what lets a phone open the release app for that path: [Android's App Links](https://developer.android.com/training/app-links), `/.well-known/assetlinks.json`, and [Apple's universal links](https://developer.apple.com/documentation/xcode/supporting-associated-domains), `/.well-known/apple-app-site-association`, with the component `/join`. The address that the app calls serves neither. The app gets the whole link, fragment included.
- **The page opens the app with the app's own link** when the person presses its button: the app's scheme, then `://join#`, then the code. The scheme is the app's identifier, which the cloud's configuration names: `vn.io.orbitai.app` for the release, and `vn.io.orbitai.app.dev` for the development app, so that a developer's cloud opens the development app ([ADR-0022](../../docs/decisions/0022-hostnames.md), decision 4). 1.15 had `aiapp`. The page's script copies the code there from its own fragment, in the browser, and only a code that `$defs/invitation_code` accepts. The app takes the code from that fragment, as from the cloud's link, and only in that form, as Apple asks of a link in an app's own scheme. The code then goes only into the bodies of the requests below that look and join: into no address, and no log.
- **Any app can claim the app's scheme,** as any other. Apple: "If multiple apps register the same scheme, the app the system targets is undefined"; on Android such a link is "subject to the system disambiguation dialog". An app that took the code could join the home with it, as a forwarded code can ([ADR-0009](../../docs/decisions/0009-people-in-a-home.md), Consequences). App Links and universal links close that: bound to the domain of the cloud's public pages and to the app's signing key, they open the app from the cloud's own link, without the page. The page's button stays, for a phone that opens the page all the same.
- **The app also takes the link** pasted, or from a QR code through its own scanner.

**Seeing and revoking them:**
- `GET /app/v1/homes/{home_id}/invitations`, for the owner, lists the open ones, in pages, without their codes.
- `DELETE /app/v1/homes/{home_id}/invitations/{invitation_id}` revokes one, and answers `204`.

**Joining:** the person signs in first, if they have not. The code goes in the body, never in a URL, so that it stays out of logs.
- **Looking:** `POST /app/v1/invitations:lookup`, with `{"code": "…"}`, answers `200` with what the person sees before they agree:

  ```json
  {"home_name": "Nhà Linh", "invited_by": "Linh", "expire_time": "2026-11-06T08:10:00Z"}
  ```

- **Accepting:** `POST /app/v1/invitations:accept`, with the same body, answers `201` with the home. The person joins as a `member`, with their account's name.
- **A person already in the home** gets `200` with the home, and a code not yet used stays unused. A retry after a lost answer thus ends in the same place.
- **A code that is unknown, expired, revoked, or used by someone else** gets `404` `invitation_invalid`. The cloud does not say which.
- **The limits** are `home_limit_reached` and `member_limit_reached`, as above. The cloud also limits how many codes an account tries, with `invitation_rate` (SEC-15).

### Handing a home over

The owner signs in again, and the app asks the phone's own lock, as to delete the account ([ADR-0025](../../docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md)). `POST /app/v1/homes/{home_id}:transfer`, with `{"to_member_id": "…", "id_token": "…"}`, answers `200` with the home, as the old owner now sees it. The person named is the owner at once, and the old owner a member, who can then leave ([ADR-0028](../../docs/decisions/0028-a-home-without-admins.md), decision 3), where 1.17 made them an admin. The home's open invitations, which only the old owner made, are revoked.

- **`to_member_id`** is another person in the home with an account. Anyone else gets `409`.
- **The ID token** must verify as for deleting the account. Otherwise the cloud answers `403` `recent_sign_in_required`.
- **The app warns the owner first:** the change takes effect at once, they become a member, and the new owner can then remove them.
- **The new owner can hand the home back** the same way, if they did not want it.

### Deleting a home

Deleting is for good, so the owner signs in again first, and the app asks the phone's own lock, as to delete the account ([ADR-0025](../../docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md)). `POST /app/v1/homes/{home_id}:delete`, with `{"id_token": "…"}`, answers `204`.

- **The owner must be the home's last person with an account.** Otherwise the cloud answers `409` `owns_home_with_members`: the others leave, or the owner removes them or hands the home over, first.
- **It deletes** the home, its place, its profiles, its invitations, and everything the cloud keeps there for it and its people ([ADR-0005](../../docs/decisions/0005-homes.md), PRIV-4). The owner's account stays.
- **It revokes its devices' registrations** (SEC-3). A connected device gets `bye` `revoked` on [the cloud link](../cloud/README.md), and every one of them then offers set-up (PROV-3), as when [a device is removed](#removing-a-device).
- **The ID token** must verify as for deleting the account. Otherwise the cloud answers `403` `recent_sign_in_required`.

## Devices

A home owns its devices ([ADR-0005](../../docs/decisions/0005-homes.md)). Set-up registers one into a home: the cloud gives the app a challenge, the device signs its registration with it, and the app relays the registration ([ADR-0012](../../docs/decisions/0012-registering-devices.md)).

Each device has a name in its home, which people see. It starts as the name the device gives itself at set-up, and the owner or a member changes it ([ADR-0013](../../docs/decisions/0013-setting-devices-up.md)). A device belongs to its home and to nothing finer: there are no rooms.

```mermaid
sequenceDiagram
    participant D as Device
    participant A as App
    participant C as ai-cloud
    Note over D,A: set-up's session, which the code on the device's screen secures
    A->>C: POST /app/v1/homes/{home_id}/device-challenges
    C->>A: a challenge, and the address devices use
    A->>D: register: the challenge, the address
    D->>A: registration: signed by its key
    A->>C: POST /app/v1/homes/{home_id}/devices: the registration
    C->>A: the device, in the home
    A->>D: finish
    A->>C: PATCH /app/v1/homes/{home_id}/devices/{device_id}: the name, if the person changed it
    D->>C: POST /device/token, with an assertion (the cloud link)
    C->>D: an access token: the device is bound
    A->>C: GET /app/v1/homes/{home_id}/devices/{device_id}, until it is connected
```

### Adding a device

**The challenge:** `POST /app/v1/homes/{home_id}/device-challenges`, for the owner and the members, with no body, answers `201`:

```json
{"challenge": "_78Ey8sWPuFZRoui3_Hd6FOKfv6icQkNhNBoYoR_uRw", "server": "https://cloud.example", "expires_in": 300}
```

- **`challenge`** is 32 random bytes, base64url without padding, for this home and the account that asks. It registers one device, within `expires_in` seconds.
- **`server`** is the address that devices use, as the cloud's configuration names it. It may not be the app's, as on a developer's network. The app passes it on as it is.
- **The app asks for one just before set-up's `register`** ([the set-up protocol](../setup/README.md#requests-and-answers)): once the device has joined a network that reaches the Internet, and taken the home's languages and time zone.
- **No `Idempotency-Key`:** a retry makes another challenge, and the first expires unused, as for invitations.

**The registration:** the app sends the device `register`, with `challenge` and `server`. The device signs its registration ([set-up](../setup/README.md#the-registration)), and the app relays it: `POST /app/v1/homes/{home_id}/devices`, for the owner and the members, with an `Idempotency-Key`:

```json
{"registration": "eyJhbGciOiJFUzI1NiIsImp3ayI6eyJjcnYiOiJQLTI1NiIs...", "name": "Robot"}
```

The cloud answers `201` with the device, now in the home:

```json
{"id": "4a4ce4bd-2853-43d8-98dc-3dc06daec6e5", "name": "Robot", "connected": false,
 "create_time": "2026-11-05T09:00:03Z", "etag": "W/\"1\""}
```

- **`name`** is the name the device gives itself in set-up's `info`, which the device keeps in the home ([Naming a device](#naming-a-device)). Set-up lets that name break the rules of a [name](#names): the app then sends its own name for the device's kind.
- **The cloud checks the registration** as set-up says ([The registration](../setup/README.md#the-registration)):
  - its signature, with the key it carries, a public P-256 key: a `jwk` with a private part, `d`, fails;
  - its `aud`, which is the `server` that the challenge gave;
  - its `iss` and `sub`, the same UUID. The cloud compares identifiers as UUIDs, whatever the case of their letters ([RFC 9562](https://www.rfc-editor.org/rfc/rfc9562), §4);
  - its `nonce`, which is a challenge that the cloud issued for this home, to this account, unexpired and unused;
  - and the account, which must still be allowed to add devices to the home.
- **A challenge works once:** the first registration that presents it uses it, whether or not the cloud then registers the device. A retry with the same `Idempotency-Key` gets the first answer.
- **A registration that fails** gets `400` `registration_invalid`. The cloud does not say which check failed; `detail` may, for logs. The app gets a new challenge, has the device sign again in the same session, and tries once more.
- **What binds the device to the home** is the cloud's record of its identifier and its key, with the key's thumbprint ([RFC 7638](https://www.rfc-editor.org/rfc/rfc7638)), which the device's assertions name as `kid` ([the cloud link](../cloud/README.md#tokens-from-the-server)). The device belongs to the home, and stays when the person who added it leaves.
- **The same device, already in this home** with this identifier and this key, gets `200` with the device. One that lost its state registers again, and so learns its server again. It keeps the name it has in the home, and takes the registration's only if it has none. The registration also ends a hold on the device, from 1.21 ([Confirming a held device](#confirming-a-held-device)).
- **Any other key or identifier that the cloud already holds** gets `409` `device_taken`: the device is in another home, or its key or its identifier is another device's. A person of that home removes the device, or the device is reset: a reset gives it a new key and a new identifier ([ai-robot ADR-0010](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0010-device-identity.md)). A device of another home that then asks for a token is held there, and serves no one, until a person of its home sets it up again or confirms it ([the cloud link](../cloud/README.md#held-for-its-home), from 3.17).
- **A new device, in a home with `devices_per_home` devices,** gets `409` `device_limit_reached`.

**Then the device connects.** The app sends set-up's `finish` once the cloud has answered. The device asks the cloud for a token ([the cloud link](../cloud/README.md#tokens-from-the-server)), and is bound once one comes.
- **The app reads the device until `connected` is true.** It waits at least the cloud link's `reconnect_max`, the longest that a device waits between two requests for a token: one that asked before the cloud held its key may wait that long before it asks again.
- **A device that never connects** stays in the home, not connected, until it is removed.

### Naming a device

**At set-up,** the device has the name that its registration brought. The app shows it, pre-filled, while the device connects: a person who keeps it sends nothing, so that one tap accepts it.

**Renaming:** `PATCH /app/v1/homes/{home_id}/devices/{device_id}`, for the owner and the members, with `{"name": "Bi", "etag": "W/\"1\""}`, answers with the device. Its `etag` works as the account's.
- **`name`** is 1 to 100 characters, following the rules of a [name](#names), as a home's. Two devices of a home may share one, as two homes or two people may.
- **A device registered without a name,** by an app of 1.4, has none until someone gives it one. The app shows its own name for the device's kind meanwhile, so that no list shows an identifier.

### Reading a home's devices

- **Listing:** `GET /app/v1/homes/{home_id}/devices`, for anyone in the home, in pages, as sessions are: `{"devices": […], "next_page_token": ""}`.
- **Reading one:** `GET /app/v1/homes/{home_id}/devices/{device_id}`:

  ```json
  {"id": "4a4ce4bd-2853-43d8-98dc-3dc06daec6e5", "name": "Bi", "kind": "robot", "model": "concept-v0",
   "software": "0.4.0", "connected": true, "create_time": "2026-11-05T09:00:03Z",
   "update": {"required": false, "channel": "stable", "automatic": true, "available": "0.5.0",
              "install": {"version": "0.5.0", "state": "installing", "progress": 42}},
   "etag": "W/\"2\""}
  ```

- **`id`** is the identifier that the device made itself ([ADR-0004](../../docs/decisions/0004-conventions.md)).
- **`name`** is the device's name in the home, which everyone in it sees.
- **`kind`, `model` and `software`** are those of the device's latest `hello` on [the cloud link](../cloud/README.md#hello), and are absent until its first. A kind the app does not know, it shows as a device.
- **`connected`** says whether the device's control channel is open now.
- **`update`** is the device's updates, from 1.10, and is absent until its first `hello` ([ADR-0016](../../docs/decisions/0016-device-updates.md)):
  - **`required`** is the cloud's: true when it would refuse the device's latest `hello` now, because it no longer speaks that `hello`'s major version of the cloud link, or because that version, or the device's software, is below the lowest that the cloud allows, the software's for the device's kind and model ([Update required](../cloud/README.md#update-required)). The device does not work with the cloud until it has updated: the cloud ends its session once it would refuse it, as when it raises a lowest. The app says so, and what to do on the device, as Android shows an update that is "critical to the core functionality" of an app. A device of the cloud link 3.9 or later installs it by itself, whether or not its automatic updates are on ([Update required](../cloud/README.md#update-required)).
  - **`channel`, `automatic`, `available` and `install`** are the device's, as its latest `hello` or `device.changed` gave them on the cloud link, in a session of 3.8 or later, or, while the device is `required`, in its latest `hello`, of 3.8 or later, which the cloud keeps when it refuses it ([Update required](../cloud/README.md#update-required)), and are absent while it gives none ([Updates](../cloud/README.md#updates)): the channel that it follows, whether it installs updates by itself, the newest version that its channel offers, and an install under way, or the last one, if it failed, with its `state`, its `progress` in percent and its `error`. While `required` is false, an `available` version is one that the device installs by itself, once the release's phase takes it in, or when its owner asks, whatever the phase, as Android's flexible update ([Phased releases](../updates/README.md#phased-releases)).
  - **`channels`** and an install's **`waiting_for`** are the device's too, given as those above, from the cloud link 3.9: the channels that it can follow, and why an install waits, `idle` until the device has finished what it does, or `charger` until it is on its charger. Since 1.11.
  - **`actions`** is the cloud's: the requests that the device takes, `install`, `cancel` and `configure`, from a device whose latest session is of the cloud link 3.9 or later, or, while it is `required`, whose latest `hello` is, and whose latest `hello` carries `update`, which only a device that updates itself sends ([Updating a device](#updating-a-device)): the session's version says what the device can be asked, and `update` that it updates itself; a `required` device has no session, and `actions` tells the app that it installs a required update by itself ([Update required](../cloud/README.md#update-required)). The app offers only those, as Home Assistant offers to install an update only from an entity that supports it (`INSTALL`, [Home Assistant](https://contributors.home-assistant.io/core/entities/update/), read 2026-12-02). Since 1.11.
  - **`notes`** is the cloud's: the address of the release notes of `available`, from the channel's file ([the update channels](../updates/README.md#the-channel-file)), absent when the file gives none. The app opens it in the browser, as Home Assistant links an update's `release_url`, "a link to the full release notes": the system's, never a view of its own, which would lack "the usual address bar" that lets a person know which site it is ([RFC 8252](https://www.rfc-editor.org/rfc/rfc8252#section-8.12), §8.12, read 2026-12-03). The file that gives it is not signed ([Trusting an update](../updates/README.md#trusting-an-update)). Since 1.11.
  - **Only what the cloud knows:** the cloud gives the fields of `update` and `install` that it knows, and drops any other that the device sent.
  - **A `state` that the app does not know** it shows as an install under way, an `error` that it does not know as a failure, a `waiting_for` that it does not know as a wait, a `channel` that it does not know by its code, and an action that it does not know not at all.
  - **The app starts an install,** cancels one that waits, and changes the device's automatic updates and its channel, from 1.11 ([Updating a device](#updating-a-device)).
- **`drop_in`** is the device's Drop In, from 1.17, from a device whose latest session is of the cloud link 3.15 or later and whose latest `hello` carries `drop_in`, while the service allows Drop In ([Dropping in](#dropping-in)): `on`, its setting, and `allowed`, whether its owner allows its `privacy` class ([Capabilities](../cloud/README.md#capabilities-mcp)), as it last reported them.
- **`setup`** is the device's set-up, from 1.19, from a device whose latest session is of the cloud link 3.16 or later and whose latest `hello` carries `setup`, which only a device that opens set-up on request sends ([Opening set-up](#opening-set-up)): `open`, whether set-up is open on it, as it last reported it. The app shows it only while the device is `connected`: one that is not may have lost its network, and opened set-up by itself, with no session to report it in ([When set-up is open](../setup/README.md#when-set-up-is-open)).
- **`held`** is the cloud's, from 1.21: true while the cloud holds the device, which asked for a token without naming the registration that bound it into the home, and absent otherwise ([Confirming a held device](#confirming-a-held-device)). A held device is not `connected`.
- **`create_time`** is when the device was registered into the home.
- **`etag`** changes when the name does. The device's connections, its `hello`s, its `update`, its `drop_in`, its `setup` and its `held` do not change it, so that a rename does not race the device. It validates no stored answer ([Requests](#requests)).

### Updating a device

The owner and the members ask a device to install the update that it reports, cancel that install while it waits, and turn its automatic updates on or off, or move it to another of its channels ([ADR-0016](../../docs/decisions/0016-device-updates.md), decision 9; [ADR-0017](../../docs/decisions/0017-update-channels.md)). The cloud relays each request to the device, on the cloud link 3.9 ([Update requests](../cloud/README.md#update-requests)), and answers `200` with the device, as its answer leaves it. The device decides: it installs only an update that it verifies, in a state that it judges safe.

- **Installing:** `POST /app/v1/homes/{home_id}/devices/{device_id}:installUpdate`, with `{"version": "0.8.0"}`, the device's `available`, which the app shows with its `notes`. The app offers it while the device reports one, and its `actions` names `install`: also while another install waits, which this one replaces, or after one failed, which this one retries ([Update requests](../cloud/README.md#update-requests)).
  - **What it offers is the file's:** the device has not verified `available` or `notes`, which come from its channel's file. It verifies the bundle, its version included, before it installs it, and refuses one that fails with `invalid_update` ([Trusting an update](../updates/README.md#trusting-an-update); [ADR-0017](../../docs/decisions/0017-update-channels.md), decision 3).
  - **The device queues it** until it is in a safe state, so that the answer's `install` waits, with its `waiting_for`, or is under way. The app says why it waits, as every product that ADR-0016 surveyed installs only when the device is idle or safe.
  - **Its phase does not hold it back:** the device installs `available` whatever the release's phase, which holds back only the installs that the device starts by itself ([Phased releases](../updates/README.md#phased-releases)).
  - **Once started,** it can no longer be cancelled, and the app says so before it asks.
- **Cancelling:** `POST /app/v1/homes/{home_id}/devices/{device_id}:cancelUpdate`, with `{"version": "0.8.0"}`, the install's. The app offers it while the install's `state` is `waiting`, `required` is false, and the device's `actions` names `cancel`. The answer's device has no `install`, and `available` still names the version. The device's own installs then take only a version above it, until someone asks for one, or the cloud requires one ([Update requests](../cloud/README.md#update-requests)), as Home Assistant hides a skipped update "until a newer version comes out".
  - **Waiting, with Cancel; installing, with no button:** an install that has started can no longer be cancelled, and the device answers `update_in_progress`, as hawkBit's devices reject a cancellation once their action has started, and Mender's devices finish a deployment that they have started. The app shows the install under way, with no button.
  - **A required update** cannot be cancelled: the cloud would refuse the device's software anyway, so the app offers no Cancel while `required` is true.
- **Configuring:** `POST /app/v1/homes/{home_id}/devices/{device_id}:configureUpdates`, with `automatic`, `channel` or both, such as `{"channel": "beta"}`. The app offers it while the device's `actions` names `configure`.
  - **`automatic`** is on unless someone turned it off, on the device or here. Off, the device installs an update only when someone asks, and one that the cloud requires by itself, which the app says beside the switch. Turning it off drops an install that the device chose by itself and that waits.
  - **`channel`** is one of the device's `channels`, and `stable` unless someone chose another. The app warns before any other, whose software is tested less, as Home Assistant's "Join beta channel" and Sonos's beta program do. Leaving a channel never downgrades the device: it keeps its version until the new channel offers a newer one ([Changing channel](../updates/README.md#changing-channel)), and the app says so.
- **No `Idempotency-Key`:** the three requests are idempotent. A retry finds the install already asked or already cancelled, or the setting already made, and gets the device as it is.
- **The outcome:** the app follows the install by reading the device while it shows it ([Reading a home's devices](#reading-a-homes-devices)): `install` under way, then gone, with the new version in `software`, when it succeeded, or `failed`, with its `error`. An install gone with the software unchanged was cancelled, by another person of the home, on another phone or on the device, or dropped by the device, as when its release leaves the file or its channel changes ([Update requests](../cloud/README.md#update-requests)): the device does not report which, and `available` then says what its channel offers.
- **An outcome that comes later** (since 1.12; 1.11 asked for one read): after a request, the device's `update` can still change ([Update requests](../cloud/README.md#update-requests)). A device that answered a channel change then reads the new channel's file, which may offer it a version; and a request that it did not answer in time may still reach it, whose late answer sets its `update` all the same. One read can come before either, as the cloud link's [example](../cloud/examples/update-requests.json) shows the channel first, then `available`. So the app reads the device again, as it does to follow an install, for at least `device_answer_timeout` (the most that the cloud waits for a device's answer, [Limits](#limits)) after the cloud's answer, or after the app stopped waiting for one, and another such request starts that time again. A refusal changes nothing that comes later: one read follows it (below).
- **What the answer says of the outcome** (since 1.13; 1.12 named the `504` only): the app reads the device again for a while whenever the request may have reached the device without the app learning what it did.
  - **`200`:** the device took the request, and the answer's device is as the request left it. A channel change still has its later outcome (above).
  - **`409` `update_unavailable`, `update_in_progress` or `unknown_channel`:** the device refused the request, and changed nothing. One read follows (below).
  - **Any other `4xx`,** such as `409` `device_not_connected` or `device_unsupported`, `403` `role_required` or `429`: nothing reached the device, or the device takes no such request, so nothing changed and nothing comes later. Once the cloud has sent the request to the device, it answers with the device's answer, or with a `5xx`, but for one `404`: the device left the home, or was removed from it, before the cloud read it back. The request may have reached it then, but a read of a device that is no longer the home's answers `404` too, so there is nothing to follow.
  - **Any `5xx`, and no answer at all,** when the connection fails or the app stops waiting: the outcome is unknown. The request may have reached the device, or may still, and the device's answer may have been lost on the way, so the app reads the device again for a while (above), as RFC 9110 has a client recover from a connection that failed before the answer, "by checking the target resource" (§9.2.2). gRPC's `DEADLINE_EXCEEDED` "may be returned even if the operation has completed successfully", and AWS IoT keeps a command that timed out open, so that the device's later report still ends it ([gRPC](https://grpc.io/docs/guides/status-codes/), [AWS IoT](https://docs.aws.amazon.com/iot/latest/developerguide/iot-remote-command-concepts.html), read 2026-12-06).
- **The cloud's wait** (since 1.13): the cloud waits for the device's answer at most `device_answer_timeout` ([Limits](#limits)), and answers `504` if none came by then. A connection that the device loses after the cloud sent the request does not end the wait, since a resumed session sends the request again, and a new session reports the device's `update` as it is ([Update requests](../cloud/README.md#update-requests)): the cloud answers `device_not_connected` only for a request that it did not send. The app waits for the cloud's answer longer than `device_answer_timeout`, so that an answer that comes in time reaches it. Azure IoT Hub answers its direct methods alike: `404` for a device that was not online, and `504` for one that did not answer in the time that the caller sets, 300 s at most ([Microsoft](https://learn.microsoft.com/en-us/azure/iot-hub/iot-hub-devguide-direct-methods), read 2026-12-06).
- **Problems,** besides the roles' ([What each role may do](#what-each-role-may-do)):
  - `409` `device_not_connected`: the device's control channel is not open, so it cannot take the request now. A device that the cloud requires to update installs that update by itself, and someone can ask on the device.
  - `409` `device_unsupported`: the device takes no such request, and its `actions` names none: its session is of the cloud link 3.8 or earlier, or it does not update itself. The cloud answers so without asking the device, and so too when a device answers `not_supported` ([Update requests](../cloud/README.md#update-requests)).
  - `429`, `about:blank`, past a rate of [How often a device is asked](#how-often-a-device-is-asked): nothing reached the device. The cloud answers it after the roles' problems, `device_unsupported` and `device_not_connected`, and before it asks the device. Since 1.22.
  - `409` `update_unavailable`, `update_in_progress` and `unknown_channel`: the device refused the request ([Errors](#errors)). The app reads the device again, and shows what it now reports.
  - `504`, `about:blank`: the device did not answer within `device_answer_timeout`. The request may have reached it, or may still, so the app reads the device again for a while (above).
  - `502`, `about:blank`: the device answered with an error that this API does not name, or the cloud could not keep its answer ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §15.6.3). The outcome is unknown, as after any `5xx` (above).
- **Prior art:** Google's smart home devices answer a command that they cannot carry out with errors such as `deviceOffline`, `softwareUpdateNotAvailable` and `inSoftwareUpdate` ([Google](https://developers.home.google.com/cloud-to-cloud/intents/errors-exceptions), read 2026-12-02). Their `alreadyInState` is an error; here an install already asked answers as the first request did, so that a retry after a lost answer succeeds.

### How often a device is asked

The cloud limits how often it relays a request to a device, for each account and for each device, as Google's Device Access limits the commands sent to a device for each person and, across every app, for each device ([ADR-0034](../../docs/decisions/0034-limits-on-relayed-requests.md)). [`relay-rates.json`](examples/relay-rates.json) shows it. Since 1.22.

- **What counts:** each request that the cloud sends to a device and whose answer it waits for: `:installUpdate`, `:cancelUpdate` and `:configureUpdates` ([Updating a device](#updating-a-device)), `:openSetup` ([Opening set-up](#opening-set-up)), and `:configureDropIn` with `{"on": true}` and starting a Drop In ([Dropping in](#dropping-in)). It counts once the cloud sends it: a request that the cloud answers without asking the device, with the roles' problems, `device_unsupported`, `device_not_connected` or another of its own, does not count, nor does a retry with its `Idempotency-Key` that gets the answer that the cloud keeps.
- **Two rates:** `relay_rate`, for each account, whichever devices it asks, and `device_relay_rate`, for each device, whoever asks it ([Settings](#settings)). The protocol sets the most of `device_relay_rate` ([Limits](#limits)): each request to open set-up lets someone in the device's radio range try codes, so this rate bounds how many a device takes ([Security and privacy](#security-and-privacy), SEC-16). A request takes from both rates, and only when both take it: one that either refuses counts for neither, so that a person refused for their own rate leaves the device's to the others.
- **Past either,** the cloud answers `429`, `about:blank`, with `Retry-After`: the whole seconds until both rates would take the request, rounded up ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §10.2.3). It answers so after the request's other problems, and before it asks the device, so that nothing reached the device ([Updating a device](#updating-a-device)). A `429` is kept for no `Idempotency-Key`, as Stripe keeps the answer of a request only once its endpoint has begun it: the same request with the same key, once `Retry-After` has passed, is taken as a new one ([Stripe](https://docs.stripe.com/api/idempotent_requests), read 2026-12-25).
- **While the cloud cannot count them,** as when the store of its rates cannot be reached, it answers `503`, `about:blank`, before it asks the device, and the request counts toward neither rate. It gives no `Retry-After`, as no `503` of a cloud that cannot serve does ([Errors](#errors)). The app reads it as any `5xx` ([Updating a device](#updating-a-device)).
- **The app says** that too many requests have been made, without naming whose, since one `429` serves both rates, and when to ask again, from `Retry-After`. It does not send the request again by itself, and offers it again once that time has passed, as RFC 6585 has a `429` say "how long to wait before making a new request" (§4), and Google has a call refused for its quota sent again "once the quota has expired". It reads the device once, as after a refusal, since another person or another phone may have asked what it asked.
- **A retry after a lost answer** is a request like any other, since these requests are idempotent and have no `Idempotency-Key`, but for starting a Drop In, so past a rate it gets `429`. Nothing of the first is lost: the app learns its outcome by reading the device ([Updating a device](#updating-a-device)), which these rates do not limit.
- **A request like one that still waits** for its device is relayed too, and counts, as each request does; the device answers it as it answered the first. The app sends none while its own waits.
- **Turning Drop In off is never refused for a rate,** and does not count, so that a person of the home can stop at once anyone who hears the room (PRIV-1, [ADR-0027](../../docs/decisions/0027-drop-in.md)). Ending a Drop In does not wait for the device, and does not count either.
- **Prior art,** read 2026-12-25: Google's Device Access limits, in its Sandbox, `devices.executeCommand` to 10 a minute for each project's user, and each device, "across projects and commands", "for device battery protection", to 5 a minute or 100 an hour for a thermostat, and 30 a minute or 100 an hour for a camera or a doorbell; a call past them gets `RESOURCE_EXHAUSTED` ([Google](https://developers.google.com/nest/device-access/project/limits)), which Google's APIs answer as `429` ([`code.proto`](https://github.com/googleapis/googleapis/blob/172e6463a2/google/rpc/code.proto)). AWS IoT's Device Shadow takes 20 requests a second for each thing, and answers `429` while 10 are in flight ([AWS](https://docs.aws.amazon.com/general/latest/gr/iot-core.html)), and its commands run at most 100 at once on a device, each on its own ([AWS](https://docs.aws.amazon.com/general/latest/gr/iot_device_management.html)). Azure IoT Hub throttles each hub's direct methods, and no device's of its own ([Microsoft](https://learn.microsoft.com/en-us/azure/iot-hub/iot-hub-devguide-quotas-throttling)). None of them merges a request with a like one that waits.

### Opening set-up

The home's owner or one of its members asks a device already in the home to open set-up, so that it can be given another network, as Matter's administrator opens a commissioning window on a device ([ADR-0029](../../docs/decisions/0029-opening-set-up-again.md), [ADR-0028](../../docs/decisions/0028-a-home-without-admins.md)). The cloud relays the request on the cloud link 3.16 ([Opening set-up](../cloud/README.md#opening-set-up)). [`setup-open.json`](examples/setup-open.json) shows it. Since 1.19.

`POST /app/v1/homes/{home_id}/devices/{device_id}:openSetup`, with no body, answers `200` with the device, whose `setup` says that set-up is open.

- **Nothing more without the code:** the device opens set-up as when someone asks on it, with a new code on its screen, for its own `window`. The person reads it there, and the app runs set-up over Bluetooth LE as on any device already bound, with nothing more from the cloud, and goes on only with a session whose `info` gives that device's `id` ([How the app runs it](../setup/README.md#how-the-app-runs-it)). The request itself changes nothing on the device but what it offers, so an account gives nobody far from the device a way into it (SEC-16).
- **The app offers it** on the device's page while the device is `connected` and reports `setup`, and says that the rest is done by the device, whose screen shows the code. While `setup` says that set-up is open, it offers to go on with set-up instead.
- **Already open,** the device keeps its code and its window, and the cloud answers `200` all the same, so that a request repeated after a lost answer finds what the first one did. It is idempotent, with no `Idempotency-Key`.
- **The cloud relays it as an update request** ([Updating a device](#updating-a-device)): it sends it on the cloud link, waits at most `device_answer_timeout`, and answers with the device as its answer leaves it. After a `5xx`, or no answer, the outcome is unknown, and the app reads the device again for a while.
- **A device that is not connected** may have lost its network, and opens set-up by itself once it has been lost for a while, for as long as the loss lasts ([When set-up is open](../setup/README.md#when-set-up-is-open)). After `device_not_connected`, the app says so: set-up then opens on the device by itself, or the person opens it there, and the app runs it by the device.
- **Problems,** besides the roles': `409` `device_unsupported`, when the device does not open set-up on request, which the cloud answers without asking the device, and also when the device answers `not_supported`; `409` `device_not_connected`; and `504` and `502`, as for an update request. The cloud answers the first that holds, in this order: the roles', `device_unsupported`, `device_not_connected`, `429` past a rate of [How often a device is asked](#how-often-a-device-is-asked) (since 1.22), and then the device's answer.
- **Prior art:** Matter's `OpenBasicCommissioningWindow`, which an administrator sends to a device, which then takes a commissioner with its own code for the time given ([the cluster](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/zap-templates/zcl/data-model/chip/administrator-commissioning-cluster.xml), read 2026-12-24); and Google's help, which has a Nest device given another Wi-Fi network by setting it up again ([Google](https://support.google.com/googlenest/answer/10165378), read 2026-12-24).

### Confirming a held device

A device that lost its data keeps its key, and its home still holds it, so that anyone who gave it a network could connect it there. The cloud holds such a device, and gives it no token, until a person of its home sets it up again, with a registration into the home, or confirms it, as the phones serve no one but their owner, and Ring keeps a device on its owner's account until they answer ([ADR-0032](../../docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md); [the cloud link](../cloud/README.md#held-for-its-home), from 3.17). The device is then `held`. [`held.json`](examples/held.json) shows it. Since 1.21.

`POST /app/v1/homes/{home_id}/devices/{device_id}:confirm`, for the owner and the members, with no body, answers `200` with the device, which is no longer `held`.

- **What it confirms:** what the device's latest held request for a token named, so that its next request gets a token. The device asks within the cloud link's `reconnect_max`, and the app reads it until it is `connected`, as after a registration ([Adding a device](#adding-a-device)). A request that the device sends after the confirmation, with another registration, is held again.
- **The app offers it** on the device's page while the device is `held`, beside its removal, and shows the hold in the home's devices too. Before it confirms, it asks whether the device is with the person: a person of the home who confirms a device that someone else holds lets that person in.
- **Already not held,** the device is as the confirmation left it, and the cloud answers `200` all the same, so that a request repeated after a lost answer finds what the first one did. It confirms nothing ahead: a device that is not held gets nothing from it. It is idempotent, with no `Idempotency-Key`.
- **Removing a held device** frees it, as any removal does: its next request gets `invalid_client`, and it offers set-up, as a new device for any home ([Removing a device](#removing-a-device)).
- **Problems:** the roles', and the `503` of a cloud that cannot serve, which may come once the hold is lifted ([Errors](#errors)): the app reads the device again, as after a lost answer, and a confirmation sent again answers `200`.
- **Prior art:** Ring keeps a device that someone else sets up on its owner's account "while they are notified of the request and are given the option to respond", and Ring Alarm and some other devices move only once "the owner must approve the transfer" ([Ring](https://ring.com/support/articles/h4t3a/take-over-account), modified 2026-08-13, read 2026-12-24). Activation Lock asks for the owner's password "before anyone can turn off Find My, erase your device, or reactivate and use your device" ([Apple](https://support.apple.com/en-us/108794), read 2026-12-24).

### Dropping in

A person of the home drops in on a device whose Drop In is on: the device chimes, shows who listens, and then each hears the other, with no one to accept, as on Alexa ([ADR-0027](../../docs/decisions/0027-drop-in.md); [ADR-0026](../../docs/decisions/0026-voice-conversations-across-the-sides.md), decision 5). The cloud opens it on the device as a conversation of the cloud link 3.15 with no agent, and keeps nothing heard or said ([Drop In](../cloud/README.md#drop-in)). [`drop-in.json`](examples/drop-in.json) shows one. Since 1.17.

- **The service's switch,** on the cloud's admin page, starts off. While it is off, no device has `drop_in`, every request below but the records' gets `409` `drop_in_unavailable`, and the app offers no Drop In. Turning it off ends each Drop In under way. The records stay, and the devices keep their settings.
- **A device's `drop_in`** ([Reading a home's devices](#reading-a-homes-devices)) says what the cloud knows: `on`, its setting, and `allowed`, whether its owner allows its `privacy` class. The app offers a Drop In on a device whose `on` and `allowed` are both true, and otherwise says which is off. It does not know whether the device is muted: a muted device refuses.

**Its setting:** `POST /app/v1/homes/{home_id}/devices/{device_id}:configureDropIn`, with `{"on": true}` or `{"on": false}`, answers `200` with the device.
- **On and off, for the owner and the members** ([What each role may do](#what-each-role-may-do)), as the device's updates: on lets everyone of the home hear the room that the device is in, and 1.17 let only the owner turn it on. Right before the app turns it on, it asks the phone's own lock of whoever turns it on, as to delete the account, and goes no further unless the person passes it.
- **It starts off,** and it is turned off on the device too, among its own settings, but never on there, since anyone at the device can open them ([ADR-0027](../../docs/decisions/0027-drop-in.md), decision 1.2). It is the device's: a device set up again starts with it off ([Removing a device](#removing-a-device)), and so does one that lost its data, since 1.23, with a cloud of the cloud link 3.18 ([A device that lost its data](../cloud/README.md#a-device-that-lost-its-data)): a person of the home turns it on again. A cloud of before gave the setting back to such a device.
- **Turning it off** ends a Drop In under way on the device.
- **The cloud relays it as an update request** ([Updating a device](#updating-a-device)): it sends it on the cloud link, waits at most `device_answer_timeout`, and answers with the device as its answer leaves it. It is idempotent, with no `Idempotency-Key`. After a `5xx`, or no answer, the outcome is unknown, and the app reads the device again for a while.
- **Problems,** besides the roles': `409` `drop_in_unavailable`, when the service's switch is off or the device takes no Drop In, which the cloud answers without asking the device, and also when the device answers `not_supported`; `409` `device_not_connected`; and `504` and `502`, as for an update request. The cloud answers the first that holds, in this order: the roles', `drop_in_unavailable`, `device_not_connected`, `429` past a rate of [How often a device is asked](#how-often-a-device-is-asked) when it turns Drop In on (since 1.22), and then the device's answer.

**Starting one:** `POST /app/v1/homes/{home_id}/drop-ins`, for anyone in the home, with an `Idempotency-Key` and `{"device_id": "…"}`, answers `201` with the Drop In:

```json
{"id": "01a2a25c-7ce0-7dcf-a230-f1a073f8a5f7", "device_id": "4a4ce4bd-2853-43d8-98dc-3dc06daec6e5", "device_name": "Bi",
 "member_id": "01a1a592-7000-7a3e-9b51-4c7d2e8f6a13", "display_name": "Linh", "start_time": "2026-12-23T10:05:00.400Z",
 "media": {"livekit": {"url": "wss://media.cloud.example", "token": "eyJhbGciOiJIUzI1NiIs..."}}}
```

- **The cloud opens it** on the device with a `conversation.start` that names the person ([Drop In](../cloud/README.md#drop-in)), and answers once the device has joined the room, within `device_answer_timeout`. The Drop In's `id` is that conversation's.
- **`media`** is the person's own way into the room: a token for that room alone, under the identity that the device lets alone hear it. The app joins the room with it at once, publishes the phone's microphone, and plays the device's. No side logs the token, and the cloud keeps none ([Security and privacy](#security-and-privacy)).
- **A retry** with the same key gets the same Drop In: while it lasts, with a token made again, since the cloud keeps none; once it has ended, without `media`.
- **The device decides:** it refuses a Drop In while its `privacy` class or its setting is off, or while it is muted, and the cloud then answers `409` `drop_in_not_allowed`, which does not tell them apart ([ADR-0027](../../docs/decisions/0027-drop-in.md), decision 5.2). The cloud answers so without asking the device when what it knows already says so.
- **It lasts** until the person hangs up, someone at the device touches it, mutes it or turns its setting off, its `longest` passes, its owner disallows its `privacy` class, or the person leaves the home, is removed from it, or the session of their app ends. The cloud then closes the room, and the app reads the Drop In for why it ended.
- **While the cloud waits** for the device to join, what allowed the Drop In can go: the service's switch is turned off, the person leaves the home, is removed from it or the session of their app ends, or the device is removed. The cloud then ends it on the cloud link, `not_allowed`, and answers the request as it would answer it then: `409` `drop_in_unavailable`, `404` (SEC-6) or `401`, with no record, since the device took none. What the cloud sees first decides: once the device has joined, the cloud answers `201`, and the Drop In ends as one under way.
- **Problems:** `409` `drop_in_unavailable`, when the service's switch is off or the device takes none; `409` `drop_in_not_allowed`; `409` `device_busy`, when the device is in another conversation, a Drop In included; `409` `device_not_connected`; `504`, `about:blank`, when the device neither joined nor refused within `device_answer_timeout`, and the cloud ended the Drop In; and `502`, `about:blank`, when the device answered with an error that this API does not name. None of them leaves a record. The cloud answers the first that holds, in this order: the roles', `drop_in_unavailable`, `drop_in_not_allowed` from what it knows, `device_busy` from the conversations it knows, `device_not_connected`, `429` past a rate of [How often a device is asked](#how-often-a-device-is-asked) (since 1.22), and then the device's answer.

**Ending one:** `POST /app/v1/homes/{home_id}/drop-ins/{drop_in_id}:end`, with no body, for the person who dropped in and for the owner, answers `200` with the Drop In as it ended. The cloud ends it on the cloud link, `user`. It is idempotent: one that has ended answers as it is. A member ends someone else's Drop In into a device by turning that device's Drop In off, which ends it: its id is found only in the records, which a member reads only of their own ([ADR-0028](../../docs/decisions/0028-a-home-without-admins.md)).

**The records** are what the cloud keeps of each Drop In that a device took: the device, with its name then; the person, with their name in the home then; when it began, when it ended, and why, in `end_reason`, a reason of the cloud link's [`conversation.end`](../cloud/README.md#ending). Nothing heard or said, as Google keeps of a call only such facts as its duration ([ADR-0027](../../docs/decisions/0027-drop-in.md), decision 7).
- **Reading:** `GET /app/v1/homes/{home_id}/drop-ins`, in pages, the newest first, as `{"drop_ins": […], "next_page_token": ""}`, and `GET /app/v1/homes/{home_id}/drop-ins/{drop_in_id}`. The owner reads all of the home's, and a member only their own: another's answers `404`, as if it did not exist (SEC-6).
- **A Drop In under way** has no `end_time` and no `end_reason`. A reason that the app does not know, it shows as an end.
- **Deleting:** `DELETE /app/v1/homes/{home_id}/drop-ins/{drop_in_id}`, for the owner alone, answers `204` (PRIV-4). It ends a Drop In under way first, `user`, as `:end` does, and then deletes its record.
- **Deleting all at once:** `POST /app/v1/homes/{home_id}/drop-ins:deleteEnded`, with no body, for the owner alone, deletes the records of all the home's Drop Ins that have ended, and answers `204`, also when there is none ([ADR-0030](../../docs/decisions/0030-deleting-drop-in-records-at-once.md)). [`drop-in-records.json`](examples/drop-in-records.json) shows it. Since 1.20.
  - **Those that have ended** when the cloud deletes them, as Google Cloud Tasks' purge deletes the tasks "created before this method is called". The cloud answers once they are deleted, so that a list read after the answer holds none of them.
  - **A Drop In under way goes on,** and keeps its record, which the list still shows, and which stays once it ends: a history holds what has ended, as a phone's holds a call. Ending one is `:end`'s, or deleting its record alone. A Drop In that waits for its device has no record, and stays as it is too.
  - **It is idempotent,** with no `Idempotency-Key`, as `sessions:deleteOthers`: a retry after a lost answer gets `204`, and deletes only what has ended since.
  - **A member** gets `403` `role_required`, also with records of their own only. The service's switch does not stop it, as it stops none of the records' requests.
  - **The app offers it** to the owner beside the records, as Alexa's "Remove all Calling and Drop In history" in the menu of its Recents page ([Alexa](https://digprjsurvey.amazon.com/csad/help/node/TTg9ffDTvljsyKR1Tj), read 2026-12-24). It asks first, as Android's Dialer asks "Clear call history?" before it clears the call log ([`ClearCallLogDialog.java`](https://android.googlesource.com/platform/packages/apps/Dialer/+/refs/heads/main/java/com/android/dialer/app/calllog/ClearCallLogDialog.java), read 2026-12-24), and says that a Drop In under way goes on; it reads the list again after the answer.
- **They are the home's audit trail:** a member cannot delete their own, as one can in Alexa's history, since the records protect the people at the device, who had no time to decline: the owner sees who listened, and a person who dropped in cannot remove the trace of it ([ADR-0027](../../docs/decisions/0027-drop-in.md), decision 7.2).
- **They belong to the home,** as its devices do: they stay when the person leaves the home or is removed from it, and when the device is removed, so that the home still sees who listened. A Drop In under way when its device is removed ends `not_allowed`, before the device's session ends ([Removing a device](#removing-a-device)), and its record keeps that reason. Each goes after `drop_in_retention` ([Settings](#settings)), and all go with the home.

### Removing a device

`DELETE /app/v1/homes/{home_id}/devices/{device_id}`, for the owner and the members, answers `204`. It revokes the device's registration (SEC-3):
- **The cloud** ends a Drop In under way on the device, `not_allowed`, and then the device's session, with `bye` `revoked`. It refuses its tokens and its assertions from then on, and forgets its key. It deletes what it keeps of the device. What belongs to the home and its people stays ([ADR-0005](../../docs/decisions/0005-homes.md), decision 4).
- **The device** offers set-up (PROV-3): at once if it is connected, otherwise when the token endpoint next answers it `invalid_client`. Set up again, it is a new device to the cloud, in any home, and its updates start from its defaults: it forgets its channel, its automatic switch, a cancelled version and an install asked that waits ([Update requests](../cloud/README.md#update-requests)), and its Drop In is off ([Drop In](../cloud/README.md#drop-in)). The home's records of Drop Ins on it stay ([Dropping in](#dropping-in)).
- **Removing does not erase the device.** To give it to someone else, its owner resets it (PROV-4).
- **A device also leaves by itself,** before its factory reset, when it reaches the cloud: the cloud removes it the same way, and the home's devices no longer list it ([the cloud link](../cloud/README.md#leave), from 3.2; [ADR-0015](../../docs/decisions/0015-factory-reset.md)). A device reset offline stays in the list, not connected, until someone removes it.
- **Deleting the home,** or the account that takes it along, removes each of its devices the same way.

## Errors

- **The OAuth endpoints** answer as OAuth does ([RFC 6749](https://www.rfc-editor.org/rfc/rfc6749), §5.2): `400` or `401`, or `503` while the cloud cannot serve the request now, with `error` and `error_description`.

  | `error` | Meaning |
  |---|---|
  | `invalid_request` | A field is missing, repeated or malformed |
  | `invalid_client` | `client_id` is not the app's |
  | `invalid_grant` | The ID token, its nonce or the refresh token failed. The app signs in again. |
  | `unsupported_grant_type` | A grant this version does not have |
  | `temporarily_unavailable` | With `503`: the cloud cannot serve the request now, as while a sign-in provider or a store of its own cannot be reached (RFC 6749, §4.1.2.1; [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §15.6.4). At `/app/token`, nothing ends: the app keeps the session that it has, if any, and asks again later. A refresh so answered may have been made all the same, as any change ([Errors](#errors)): the app sends it again at once, with the same refresh token, which picks up such a refresh within `refresh_reuse` ([Refreshing](#refreshing)). At `/app/revoke`, the app signs the phone out all the same, and sends the revocation again later, since the session may still be open ([Signing out](#signing-out); [RFC 7009](https://www.rfc-editor.org/rfc/rfc7009), §2.2.1). |

- **The API** answers with Problem Details ([RFC 9457](https://www.rfc-editor.org/rfc/rfc9457)).
  - A problem the app acts on has a `type` of its own: `/app/v1/problems/` followed by its code. The app compares `type` as written.
  - Any other problem is `about:blank`, and its status says it all.

  ```json
  {"type": "/app/v1/problems/last_identity", "title": "Last identity", "status": 409,
   "detail": "This is the account's only way to sign in."}
  ```

  | Code | Status | Meaning |
  |---|---|---|
  | `owns_home_with_members` | 409 | The account owns a home with other people with accounts, so it cannot delete itself or that home yet |
  | `identity_taken` | 409 | The identity belongs to another account |
  | `identity_linked` | 409 | The identity is already this account's |
  | `last_identity` | 409 | The identity is the account's last |
  | `recent_sign_in_required` | 403 | Deleting the account or a home, handing a home over, or linking or removing an identity needs a fresh sign-in with one of the account's identities: to remove one, with one that stays. Identities since 1.16. |
  | `role_required` | 403 | The person's role in the home does not allow this |
  | `owner_cannot_leave` | 409 | The owner leaves only by handing the home over or deleting it |
  | `invitation_invalid` | 404 | The code is unknown, expired, revoked, or used by someone else |
  | `home_limit_reached` | 409 | The account is in as many homes as it may be |
  | `member_limit_reached` | 409 | The home has as many people as it may have |
  | `invitation_limit_reached` | 409 | The home has as many open invitations as it may have |
  | `registration_invalid` | 400 | The device's registration does not verify, or its challenge is unknown, expired, used, or another account's or home's |
  | `device_taken` | 409 | The device is in another home, or its key or its identifier is another device's |
  | `device_limit_reached` | 409 | The home has as many devices as it may have |
  | `etag_mismatch` | 409 | The thing changed since the `etag` that the change brought: the app reads it again. Since 1.7. |
  | `device_not_connected` | 409 | The device's control channel is not open, so it cannot take an update request now, nor a Drop In or its setting, nor a request to open set-up. Since 1.11; Drop In since 1.17; set-up since 1.19. |
  | `device_unsupported` | 409 | The device takes no update request: its session is of the cloud link 3.8 or earlier, or it does not update itself. Or it does not open set-up on request: its session is of the cloud link 3.15 or earlier, or it sends no `setup`. Since 1.11; set-up since 1.19. |
  | `update_unavailable` | 409 | The device's channel does not offer it the version asked, now. Since 1.11. |
  | `update_in_progress` | 409 | The device has started an install: of another version, for `:installUpdate`; of that version, which can no longer be cancelled, for `:cancelUpdate`. Since 1.11. |
  | `unknown_place` | 409 | The cloud knows no place of this `place_id`, or none any more: the person searches again ([A home's place](#a-homes-place)). Since 1.25. |
  | `unknown_channel` | 409 | The device cannot follow the channel asked. Since 1.11. |
  | `drop_in_unavailable` | 409 | The service does not allow Drop In now, or the device takes none. Since 1.17. |
  | `drop_in_not_allowed` | 409 | The device takes no Drop In now: its setting or its `privacy` class is off, or it is muted, which the problem does not tell apart. Since 1.17. |
  | `device_busy` | 409 | The device is in another conversation, a Drop In included. Since 1.17. |

- **A cloud that cannot serve:** any request may get `503` while a store of the cloud's that it needs cannot serve it now, out of reach or with no answer in time, or, for a fresh sign-in, while the sign-in provider cannot be reached ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §15.6.4). It is `temporarily_unavailable` at the OAuth endpoints, and `about:blank` on the API, where no endpoint's problems list it. The cloud gives no `Retry-After` with it, since it cannot tell how long that lasts. Since 1.24, which names what the cloud already answered.
  - **It comes whenever the request meets what cannot serve,** before an endpoint's own problems or after them, and after the request's change too: when the answer to the store's commit is lost, as while the database fails over, or when `:confirm` reads the device once it has lifted the hold ([Confirming a held device](#confirming-a-held-device)). So a change so answered may have been made, a refresh at `/app/token` included.
  - **The app reads it as any `5xx`:** the session stays, but after a sign-out, whose revocation the app sends again ([Signing out](#signing-out)). A read is tried again, as after no answer. A refresh is sent again at once ([Refreshing](#refreshing)). Another change is not sent again by itself: the app says that the cloud cannot serve it now, and the person sends it again, which [Requests](#requests) makes safe, with its `Idempotency-Key`, below, or its `etag`, or as the request is idempotent. After an update request, a Drop In's setting or a request to open set-up, the outcome is unknown, and the app reads the device again for a while ([Updating a device](#updating-a-device)).
  - **The app sends a change again with the `Idempotency-Key` that it first sent it with,** whenever it sends the same change again: after no answer, a busy `409` or a `5xx`, and when the person tries again. Stripe has a client treat the outcome of a `500` "as indeterminate": "Don't retry with a new idempotency key until you've resolved the original outcome" ([Stripe](https://docs.stripe.com/error-low-level), Server errors, read 2026-12-26). A change that the person alters meanwhile is a new request, with a new key.
  - **The cloud keeps no `5xx` as a change's first answer:** a change sent again with its key gets the first answer if it was made, and is made if not, within `idempotency_retention`. Stripe's API v1 keeps a `500` as one (the same page).
- **Limits:** a request over a limit gets `429`, `about:blank`, with `Retry-After` in whole seconds ([RFC 6585](https://www.rfc-editor.org/rfc/rfc6585), §4), as a request that the cloud would relay to a device past its rates ([How often a device is asked](#how-often-a-device-is-asked)). One that the cloud cannot count against its limit now, as while the store of its counts cannot be reached, gets the `503` of a cloud that cannot serve, above. A body over 64 KiB gets `413` ([The cloud's address](#the-clouds-address)).
- **Text:** `detail` and `error_description` are for logs, in English. The app shows people texts of its own catalogs, chosen by status and type.

## Development

The cloud's development environment signs in test people without Google or Apple ([ADR-0008](../../docs/decisions/0008-sign-in.md), decision 5):

`POST /app/v1/development/id-tokens`, with `{"nonce": "…", "display_name": "Test", "email": "test@example.com"}`, answers `{"id_token": "…"}`.

- **The token** is made as a provider's is: signed by a key of the development cloud, with an issuer of its own, the app's `client_id` as its audience, the nonce, and a `sub` that the email decides.
- **The app exchanges it** as any ID token, so that sign-in runs the same path end to end.
- **Production** has no such endpoint, which answers `404`, and refuses that issuer.

## Security and privacy

How this version meets the [requirements](../cloud/requirements.md#9-security):
- **SEC-1:** TLS to the cloud. Plain HTTP only to a developer's own machine.
- **SEC-3:** a device is registered only at set-up, by a person allowed to add devices to the home, with a challenge for that home and that person. Removing the device, or deleting its home, revokes it.
- **SEC-6:** every request is confined to the account its token names, and to that account's homes. A home the account is not in answers `404`.
- **PROV-2:** the cloud trusts a device's key because the owner's app relays it from a session that the code on the device's screen secures, and the device signs the cloud's challenge with it. There is no attestation: the cloud cannot tell a key in a TPM from one in a file ([ADR-0012](../../docs/decisions/0012-registering-devices.md)).
- **SEC-12:**
  - nonces are single-use and expire;
  - so are challenges, and each belongs to one home and one account: a registration cannot be replayed, or used elsewhere;
  - access tokens expire within `access_lifetime`, and stop working at once when their session ends ([ASVS 5.0](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x16-V7-Session-Management.md), 7.4.1);
  - refresh tokens rotate, and one presented again ends its session, but for a retry just after its first use, while its replacement is unused. A retry continues the same session, whose replacement then stops working, so that it never has two refresh tokens that work;
  - an invitation's code works once, expires, and is kept only as a hash. Handing the home over revokes the home's open invitations, which only its owner makes, so that the old owner keeps no way to let someone in.
- **A fresh sign-in comes before each change of who can get in, or of what is the person's:** linking or removing an identity, deleting the account or a home, and handing a home over. The app also asks the phone's own lock right before each ([ADR-0025](../../docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md)). Ending sessions asks none, since it only takes access away, and the app offers it after each change of the account's identities ([ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md)).
- **SEC-14, SEC-15:** the cloud validates every body against `schema.json` and [ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md), refuses a body over 64 KiB, and limits rates, the nonces', the invitation codes', the challenges' and those of the requests that it relays to a device above all ([How often a device is asked](#how-often-a-device-is-asked)).
- **PRIV-4:** the person deletes the account, and with it everything that is theirs, from the app or the web. A fresh sign-in comes first, and in the app the phone's own lock, so that a phone left unlocked cannot do it. Leaving a home, or being removed from it, deletes what belongs to the person there, and deleting a home deletes all it holds.
- **PRIV-7:** accounts are for adults. The cloud keeps no birth date and has no child accounts. What the cloud may keep for a profile is settled with the law on personal data (ai-cloud ADR-0006), before the first real users.
- **People in a home see each other's names, and nothing else.**
- **A home's place** ([ADR-0037](../../docs/decisions/0037-a-homes-place.md)) is a ward or a town, which the owner picks by name. Neither the app nor a device asks for or sends its position, and no street or house is asked. The cloud keeps the place's `id`, its name, its region, its country, and its centre to 2 decimals of a degree, about 1 km, which is that of the ward and not of the home. It asks a service such as a weather forecast's with that centre alone, and names neither the home nor anyone in it. An AI model gets the place's name and region, only in the answer of a weather call, and nothing else of it. The place goes when the owner removes it, and with the home (PRIV-4). The first answer to the home's creation, kept for a retry, holds it for `idempotency_retention` at most. Everyone in the home sees it; someone with only an invitation's code does not ([Invitations](#invitations)). Neither side logs a search's `query` or its answer, a `place_id`, or a home's place, no error repeats one, and the cloud keeps no `query`.
- **A name cannot change the text around it, nor hide text:** no name holds a character that breaks a line or sets the direction of text, or tags outside a flag, and every side removes the first two from each value that it shows ([Names](#names)).
- **PROV-4:** removing a device does not erase what the device keeps. A new owner gets it after a reset.
- **Drop In** ([ADR-0027](../../docs/decisions/0027-drop-in.md), [ADR-0028](../../docs/decisions/0028-a-home-without-admins.md)): a person of the home turns a device's Drop In on only behind the phone's own lock, and the device's own class, setting and mute each refuse one, whatever the cloud says. The device chimes, and shows who listens, before anything that it hears leaves it (PRIV-1). The person's token lets them alone hear the device. The cloud keeps who dropped in, on which device, and when, and nothing heard or said; the records belong to the home, so they stay when the person leaves it, until `drop_in_retention` (PRIV-4).
- **Opening set-up from the app** ([ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)): the owner and the members ask it, as they add and remove devices ([ADR-0028](../../docs/decisions/0028-a-home-without-admins.md)), and the request lets nobody in: a session still needs the code on the device's screen, as when someone asks on the device, and gives the device only a network and its settings (SEC-16). Each request lets someone in the device's radio range try twice `attempts` codes at most, against a new code each time: `attempts` in the window that it opens, and as many again in the windows that the device opens by itself, if that someone also makes it lose its network, since the request sets their count back to zero ([When set-up is open](../setup/README.md#when-set-up-is-open)). With `attempts` at most 20 ([set-up's limits](../setup/README.md#limits)), `device_relay_rate` bounds what the requests let in on any device: 1,200 codes at once, and 4,000 more for each hour at most, so that a 1% chance takes more than ten days of requests, each of which puts a new code on the device's screen ([ADR-0034](../../docs/decisions/0034-limits-on-relayed-requests.md)).
- **Tokens are never logged.** Neither side logs an ID token, an access token, a refresh token, an authorization code, a nonce, an invitation's code or its `join_url`, which holds it, a challenge, a registration, or a Drop In's token for its room. The cloud keeps no Drop In's token either. The cloud keeps Apple's refresh tokens encrypted.

## Limits

The values below are part of the protocol, unlike the settings that follow, as the set-up protocol's [limits](../setup/README.md#limits) are: the code of each side that depends on one names it and points to this section, and the cloud's configuration keeps within them.

| Limit | Value | Meaning |
|---|---|---|
| A request's body | 64 KiB, 65,536 bytes as sent | The largest body that the cloud reads; a larger one gets `413` ([The cloud's address](#the-clouds-address)) |
| `device_answer_timeout` | 10 s at most | How long the cloud waits for a device's answer to an update request that it relays, or to a Drop In's setting, or for a device to join or refuse a Drop In (since 1.17), or to a request to open set-up (since 1.19), before it answers `504`; it may wait less. The app follows a request whose outcome may come later for at least this long, and waits longer than this for the cloud's answer ([Updating a device](#updating-a-device)). Since 1.13; 1.11 and 1.12 gave 10 s as a starting point of the cloud's settings. |
| `device_relay_rate` | 30 at once, then 100 an hour, at most: in any span of time, no more than 30 requests, and 100 more for each hour of the span | How many requests the cloud relays to a device, whoever asks ([How often a device is asked](#how-often-a-device-is-asked)); it may relay fewer. Each request to open set-up lets someone in radio range try twice `attempts` codes at most, so this bounds how many a device takes ([Security and privacy](#security-and-privacy)). Since 1.22. |
| `places_per_search` | 20 at most | How many places a search gives ([A home's place](#a-homes-place)); the cloud may give fewer, as Google's gives five. Since 1.25. |

## Settings

The values below are starting points, not part of the protocol: the cloud sets its own in its configuration, and the app its own, `revoke_first` and `revoke_max`.

| Setting | Starting point | Meaning |
|---|---|---|
| `nonce_lifetime` | 300 s | How long a nonce is valid |
| `access_lifetime` | 600 s | How long an access token is valid |
| `refresh_idle` | 90 days | How long a session lasts unused |
| `refresh_reuse` | 60 s, Okta's most (ADR-0011) | How long after its first use a refresh token refreshes again, while its replacement is unused |
| `revoke_first`, `revoke_max` | 30 s, the first backoff of Android's [WorkManager](https://developer.android.com/reference/androidx/work/WorkRequest) (read 2026-12-26); 1 hour, so that a session ends within the hour once the cloud serves again | The app's backoff, to send a revocation again ([Signing out](#signing-out)) |
| `recent_sign_in` | 300 s | How old an ID token may be, to delete the account or a home, to hand a home over, or to link or remove an identity |
| `nonce_rate` | 10 a minute, for each address | How many nonces an address gets |
| `idempotency_retention` | 24 hours | How long the cloud answers a retry with its first answer |
| `homes_per_account` | 5, as Google Home | How many homes an account may be in |
| `members_per_home` | 30 | How many people a home may have, profiles included |
| `invitation_lifetime` | 3 days | How long an invitation's code is valid |
| `invitations_per_home` | 10 | How many open invitations a home may have |
| `invitation_rate` | 10 a minute, for each account | How many codes an account may try |
| `place_search_rate` | 60 a minute, for each account: one a second, for someone who types without a stop | How many searches for a place an account may make ([A home's place](#a-homes-place)) |
| `challenge_lifetime` | 300 s, as AWS IoT's claim certificates | How long a challenge to register a device is valid |
| `challenge_rate` | 10 a minute, for each account | How many challenges an account gets |
| `devices_per_home` | 300, as SmartThings | How many devices a home may have |
| `device_answer_timeout` | 10 s, the most that its limit allows ([Limits](#limits)) | How long the cloud waits for a device's answer to an update request that it relays, to a Drop In's setting, to a Drop In, or to a request to open set-up |
| `relay_rate` | 10 a minute, for each account, as Google's Device Access for each person | How many requests an account has the cloud relay to devices ([How often a device is asked](#how-often-a-device-is-asked)) |
| `device_relay_rate` | 30 at once, then 100 an hour, for each device, after Google's Device Access numbers for a camera: the most that its limit allows ([Limits](#limits)) | How many requests the cloud relays to a device, whoever asks |
| `drop_in_retention` | 90 days | How long the cloud keeps the record of a Drop In ([Dropping in](#dropping-in); [ADR-0027](../../docs/decisions/0027-drop-in.md), decision 7) |

## Changing the protocol

- **Minor version.** A new endpoint, or a new optional field, raises the minor version. The specification, the schema and the examples change together (CONTRIBUTING.md, rule 2). The cloud speaks a minor version before an app of it is released: the app learns no version from the cloud, and a cloud of an earlier minor ignores the fields that it does not know, such as 1.7's `etag` in a change's body.
- **Major version.** Changing or removing anything the app relies on raises the major version, with a path of its own (`/app/v2/`). The cloud serves both majors side by side ([ADR-0003](../../docs/decisions/0003-compatibility.md)).
- **Before an app is released.** Until an app is released, a change that breaks an app of the previous minor may stay minor: its version note says what breaks, and that no app holds it, as 1.14's and 1.16's do. No app in anyone's hands breaks, which is what a major version protects ([ADR-0003](../../docs/decisions/0003-compatibility.md), revised on 2026-12-22).
- **An endpoint removed** is struck through where the text still names it, as 1.15's ~~`DELETE /app/v1/account/identities/{id}`~~, as Swagger UI strikes through the path of an operation that is deprecated ([`_layout.scss`](https://github.com/swagger-api/swagger-ui/blob/acef15d194213cf3be83c5f0dbed5036b6544eda/src/style/_layout.scss), `opblock-summary-path__deprecated`, read 2026-12-24). The check holds each request of the examples to an endpoint that the text names in code or in an HTTP request line, but not to one struck through.

## References

- IETF: [RFC 6749](https://www.rfc-editor.org/rfc/rfc6749) (OAuth 2.0), [RFC 6750](https://www.rfc-editor.org/rfc/rfc6750) (bearer tokens), [RFC 7009](https://www.rfc-editor.org/rfc/rfc7009) (revocation), [RFC 8693](https://www.rfc-editor.org/rfc/rfc8693) (token exchange), [RFC 9700](https://www.rfc-editor.org/rfc/rfc9700) (OAuth 2.0 security), [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) (Problem Details), [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110) (HTTP semantics), [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562) (UUIDv7), [RFC 3339](https://www.rfc-editor.org/rfc/rfc3339), [RFC 3986](https://www.rfc-editor.org/rfc/rfc3986) (URIs), [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519) and [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638) (JWTs, and keys' thumbprints), and [the Idempotency-Key header](https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/) (draft 08, read 2026-11-03).
- Registering a device, read 2026-11-05 ([ADR-0012](../../docs/decisions/0012-registering-devices.md) compares more):
  - W3C: [Web Authentication, Level 3](https://www.w3.org/TR/webauthn-3/#sctn-registering-a-new-credential), §7.1: the challenge, and a credential already known;
  - AWS IoT: [provisioning by trusted user](https://docs.aws.amazon.com/iot/latest/developerguide/provision-wo-cert.html#trusted-user), whose claim certificate "expires after five minutes";
  - Samsung: [SmartThings](https://www.samsung.com/ca/apps/smartthings), "300 per location".
- [OpenID Connect Core 1.0](https://openid.net/specs/openid-connect-core-1_0.html): ID tokens and their nonce.
- Google: [Sign in with Google with Credential Manager](https://developer.android.com/identity/sign-in/credential-manager-siwg-implementation). Apple: [Sign in with Apple](https://developer.apple.com/documentation/sign_in_with_apple).
- Google's [API Improvement Proposals](https://google.aip.dev/): resources, paging (AIP-158), updates and ETags (AIP-134, AIP-154), custom methods such as `:accept` (AIP-136), and a field that only holds a URL named `url` ([AIP-140](https://google.aip.dev/140), read 2026-12-22).
- Changing how one signs in, read 2026-12-22 ([ADR-0024](../../docs/decisions/0024-changing-how-one-signs-in.md) compares more): OWASP's [ASVS 5.0, V7](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x16-V7-Session-Management.md), 7.4.3, 7.5.1 and 7.5.2; Supabase's [`signOut`](https://supabase.com/docs/reference/javascript/auth-signout), whose scope `others` keeps "the current local session"; OpenAI's [active sessions](https://help.openai.com/en/articles/20001257); Apple's [two-factor authentication](https://support.apple.com/en-us/102660), whose code is "displayed on your trusted devices or sent to your trusted phone number".
- A home's place, read 2027-01-01 ([ADR-0037](../../docs/decisions/0037-a-homes-place.md) compares more): Google Home's [home address](https://support.google.com/googlehome/answer/7551002?hl=en); Google's [Autocomplete](https://developers.google.com/maps/documentation/places/web-service/place-autocomplete) and [place IDs](https://developers.google.com/maps/documentation/places/web-service/place-id), one of which "may change over time"; Vietnam's [34 provinces and 3,321 wards and communes](https://xaydungchinhsach.chinhphu.vn/bang-danh-muc-va-ma-so-cua-34-tinh-thanh-moi-cac-don-vi-hanh-chinh-cap-xa-moi-11925070418263625.htm) since 1 July 2025; [RFC 7396](https://www.rfc-editor.org/rfc/rfc7396) (`null` removes a member); [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §17.9 (sensitive information in URIs).
- JSON's escapes, read 2026-12-22: [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259), §7, "Any character may be escaped"; [ECMA-262](https://tc39.es/ecma262/#sec-quotejsonstring), QuoteJSONString.
- Drop In, read 2026-12-23 ([ADR-0027](../../docs/decisions/0027-drop-in.md) compares more): Amazon's [how Drop In works](https://digprjsurvey.amazon.com/csad/help/node/GS3WRTSRKD2U6MCK) and [for a device](https://digprjsurvey.amazon.com/csad/help/node/GXEKQNFSP9QEWKAD), Google's [calls](https://support.google.com/googlenest/answer/14114319) on Nest devices, Apple's [Intercom](https://support.apple.com/en-us/101606), and LiveKit's [publishing tracks](https://docs.livekit.io/transport/media/publish/).
- Links that open the app, read 2026-11-03:
  - Android: [App Links](https://developer.android.com/training/app-links), and [`Uri`](https://developer.android.com/reference/android/net/Uri), which holds the fragment;
  - Apple: [`applinks` components](https://developer.apple.com/documentation/bundleresources/applinks/details-swift.dictionary/components-swift.dictionary), which match "the URL fragment component";
  - React Native hands the app the whole link on both: [Android](https://github.com/facebook/react-native/blob/main/packages/react-native/ReactAndroid/src/main/java/com/facebook/react/modules/intent/IntentModule.kt) and [iOS](https://github.com/facebook/react-native/blob/main/packages/react-native/Libraries/LinkingIOS/RCTLinkingManager.mm).
- A link in an app's own scheme, read 2026-12-16: Apple's [Defining a custom URL scheme for your app](https://developer.apple.com/documentation/xcode/defining-a-custom-url-scheme-for-your-app), "it doesn't prevent other apps from registering the same scheme", and "validate all URL parameters and discard any malformed URLs"; Android's [deep links](https://developer.android.com/training/app-links), "subject to the system disambiguation dialog", and [App Links](https://developer.android.com/training/app-links/about), "preventing other apps from intercepting your links"; Expo Router keeps such a link's fragment since 58.0.35 ([expo/expo#54880](https://github.com/expo/expo/pull/54880), merged 2026-12-08).
- Updating a device, read 2026-12-02 ([ADR-0017](../../docs/decisions/0017-update-channels.md) compares more): Home Assistant's [update entity](https://contributors.home-assistant.io/core/entities/update/) (`INSTALL`, `release_url`) and [updating](https://www.home-assistant.io/common-tasks/general/updating/) (skip), hawkBit's [cancelAction](https://github.com/eclipse-hawkbit/hawkbit/blob/master/docs/direct-device-integration-api.md), Mender's [abort](https://docs.mender.io/api/abort-deployment/), and Google's smart home [errors and exceptions](https://developers.home.google.com/cloud-to-cloud/intents/errors-exceptions).
- What an answer says of a request's outcome, read 2026-12-06: [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §9.2.2 (a connection that fails before the answer) and §15.6 (5xx); gRPC's [status codes](https://grpc.io/docs/guides/status-codes/) (`DEADLINE_EXCEEDED`, `UNAVAILABLE`); AWS IoT's [commands](https://docs.aws.amazon.com/iot/latest/developerguide/iot-remote-command-concepts.html) (`TIMED_OUT`, not terminal); Azure IoT Hub's [direct methods](https://learn.microsoft.com/en-us/azure/iot-hub/iot-hub-devguide-direct-methods) (`404`, `504`, `responseTimeoutInSeconds`).
