# 0016 — A device's updates: what it reports, and what the app sees

- **Status:** Accepted, 2026-12-01: a technical decision, delegated to the assistant (2026-11-27). The owner had what the app may do about updates settled from large products' prior art (decision 9).
- **Date:** 2026-12-01
- **Amended by:**
  - [ADR-0017](0017-update-channels.md):
    - in decision 6: a required update installs by itself, whatever the automatic switch, and a refused device waits a random time between half of `reconnect_max` and `reconnect_max` before each attempt;
    - in decision 9, its "verified update": the app offers what the device's channel offers, and the device verifies the bundle, its version included, before it installs it;
  - [ADR-0023](0023-a-device-that-lost-its-data.md), in decision 2: `rolled_back` also reports a fallback, a version that stopped starting after the device had committed it, and that the device left for the one before.
- **Revised:** 2026-12-22, for [the cloud link 3.13](../../protocols/cloud/README.md#updates) and ai-robot's [ADR-0029](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0029-download-then-install.md), under which the robot downloads its bundle whole, then installs it. In decision 2, the robot no longer streams its bundle, nor goes straight to `installing`, which a device that streams still does; `progress` counts each state from 0 to 100, at most 101 times each time the install enters a state, where it counted the install, at most 101 times an install, since a device that downloads first cannot weigh its download against its write; and an install goes back to `waiting` when the device pauses it: from `downloading` when it leaves its safe state, and from `installing`, once, when a restart stops its write. The Consequences' 101 messages are now those of each time the install enters a state. Among the alternatives, progress in bytes is still refused, but not because a streamed install has no download of its own, which no longer holds of the robot: one percentage serves every state, the write's too, which RAUC gives in percent, and the app labels it by the state. 2026-12-23, for [the cloud link 3.14](../../protocols/cloud/README.md#update-required), whose device sends `progress` in its `hello` only with `installing`, and only if it does not download first: the Consequences' "A refused device's progress reaches the app only at each `reconnect_max`" now holds of such a device. One that downloads first, as the robot does, reports its progress once it has read the cloud's `hello`, which a refused device never reads: the app sees the state of its install at most `reconnect_max` late, and no percentage, until its software has changed.

## Context

- **What is settled:**
  - The robot keeps two image slots and installs whole signed images with RAUC. Channel files (`stable`, `beta`) name the newest version, the bundle's address, its size and its SHA-256, in a format that this repository is to define. An update installs only when told: the cloud announces it (IO-13), or the owner asks, on the robot or by allowing automatic updates, which are on as shipped. It installs only in a safe state (SEC-8), refuses an older version (SEC-11), and reports its progress on its screen and to the cloud (IO-8, OPS-1) (ai-robot [ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), decisions 6 and 7).
  - The cloud refuses a device below the lowest version it allows: `410` for a major of the cloud link it no longer speaks, `bye` `update_required` for a version or software below its lowest. The cloud link 3.7 says that "the app learns it from the cloud", but the app API 1.9 carries nothing for it.
  - The device's `hello` carries its kind, its model, its software version (IO-1) and the link's version: enough to answer `update_required`, but `software` has no order, so no two clouds need compare it alike. Nothing on the link reports an update's state, which IO-8 and OPS-1 ask for.
  - The robot names its software after its Python package, `0.1.0` today, and sends `(not installed)` when it runs from source (ai-robot 184c804, `software_version()`).
- **What others do,** read 2026-11-27:

| Product | The versions | An update under way | Required or optional | Who starts it |
|---|---|---|---|---|
| Home Assistant's `update` entity | `installed_version`, `latest_version` | `in_progress`, `update_percentage` from 0 to 100 | No such notion. `auto_update`: "The device or service updates itself. Users cannot skip versions." | Home Assistant, when the entity has the `INSTALL` feature |
| Mender | The device asks for its next deployment with its `artifact_name` and `device_type` | `downloading`, `pause_before_installing`, `installing`, `pause_before_rebooting`, `rebooting`, `pause_before_committing`, then `success`, `failure` or `already-installed`, with a free `substate` | Deployments that the server targets | The server's deployment |
| AWS IoT Jobs | In the job's document | `QUEUED`, `IN_PROGRESS`, then `SUCCEEDED`, `FAILED`, `TIMED_OUT`, `REJECTED`, `REMOVED` or `CANCELED`, with free `statusDetails` | Jobs that the server targets | The server's job |
| Android's in-app updates | The installed and the available version | `bytesDownloaded` of `totalBytesToDownload`, then `DOWNLOADED` | Immediate, "critical to the core functionality", full screen until the app is updated; flexible, in the background while the app is used | The app, which asks the person |
| Sonos | The app shows "Up-to-date" | In the app | Updates automatically by default, in a two-hour window, "postponed until the next available update window" while audio plays or an alarm is set | The person, with the app's Update button, when automatic updates are off |
| Google Nest | The firmware versions page lists each model's | Not in the app | "Nest products with a stable internet connection automatically update their software. Updates are rolled out gradually." | Nobody: for cameras and doorbells, "Manual updates aren't available" |
| RAUC, on the robot | The bundle's | `Progress`: a percentage, a message, a depth; `Operation`: `idle` or `installing`; `LastError` | | Its caller |

- **Where they agree:** the device's state is what people see, as Home Assistant mirrors it: the installed version, the newest one, an install under way with its percentage, and its outcome. Mender and AWS add a job that the server creates and tracks, for the updates that the server rolls out. Android and Sonos tell a required update from an optional one. Whether people start an install in the app is where they differ.

## Decision

1. **The device reports its updates,** in an `update` object: in its `hello`, and whenever it changes, in `device.changed` (the cloud link 3.8). The cloud keeps the latest, as Home Assistant's entity holds a device's state (OPS-1), with only the fields of `update` and `install` that it knows, so that what it keeps and serves of a device stays bounded.
   - **`channel`**, the channel the device follows, such as `stable`;
   - **`automatic`**, whether it installs updates by itself, as Home Assistant's `auto_update`;
   - **`available`**, the newest version that its channel offers, when newer than the one it runs;
   - **`install`**, an install under way or failed: its `version`, its `state`, its `progress` and, once failed, its `error`.
   - `update` stands beside `device`, not in it: a resume keeps the session's `device` ([the cloud link 3.7](../../protocols/cloud/README.md#hello)), and the update changes within a session.
   - **After a resume,** the device corrects what changed while its connection was lost. The messages that it sends again are older than its resuming `hello`, and the cloud applies them after it, so the device then sends a `device.changed` with each field whose value they left behind its current one. AWS IoT's devices publish their current state when they connect again, after MQTT has sent again, in order, what was not acknowledged. This holds for the fields of 3.7 too: `time_zone`, `languages` and `allowed_classes`.
2. **An install's states:**
   - `waiting`: told to install, it waits for a safe state (SEC-8), as Mender's `pause_before_installing`, AWS's `QUEUED` and Sonos's postponed update;
   - `downloading` and `installing`, as Mender's. The robot streams its bundle with RAUC, so it goes straight to `installing`;
   - `restarting`, into the new version on trial, as Mender's `rebooting`;
   - `failed`, with an `error`: `download_failed`, `invalid_update` (a signature, a digest, or an older version: SEC-11), `install_failed` or `rolled_back`, when the new version did not start and the device went back to the old one.
   - **No success state:** the install leaves `update`, and `software` names the new version, as Home Assistant's `installed_version`. A failure stays until the device starts another install, across restarts, so that the cloud sees the last error (OPS-1).
   - **A state that a side does not know** is one under way, and an `error` it does not know is a failure (REL-5).
   - **`progress`** is in whole percent, from 0 to 100, as Home Assistant's `update_percentage` and RAUC's `Progress`. The device sends it when it changes, at most 101 times an install. An update carries codes, versions and numbers only (PRIV-5).
3. **Versions are SemVer 2.0.0,** ordered by its precedence (§11): `software`, `available` and an install's `version`. The cloud compares a device's `software` with the lowest it allows for the device's kind and model. A `software` that SemVer cannot read is below every lowest. The schema does not narrow `software`: a minor version cannot (ADR-0003), and the robot's `(not installed)` comes from a developer's machine. `available` and an install's `version`, new in 3.8, take SemVer's grammar in the schema, and a device leaves out a version that SemVer cannot read, which it cannot order. Numbers compare as integers of any size, and [`vectors/versions.json`](../../vectors/versions.json) holds the cases on which libraries differ: leading zeros, a `v`, numeric pre-release identifiers, build metadata, numbers past 2^53 and 2^64.
4. **The cloud says whether an update is required,** in the app API 1.10: the device's `update.required` is true when the cloud would refuse the device's latest `hello` now. Its major is no longer spoken (`410`), or its link version or its software is below the lowest. The cloud keeps the `device` and the `update` of a `hello` that it answers with `update_required`, so that the app sees what a refused device runs and how its update goes. `required` is Android's immediate update, and an `available` version alone its flexible one.
   - **A raised lowest** ends, with `bye` `update_required`, the sessions that the cloud would no longer open, so that a device whose `required` is true does not work with the cloud.
   - **The lowest stops honest devices** on old software. It is no control against a device that lies about its software, its kind or its model: the token proves which device connects, not what it runs, and nothing attests its software.
5. **The app reads, and does not act:** the device's `update` carries the device's report and the cloud's `required`, each absent until its source gives it. It does not change the device's `etag`, as its connections do not, so an etag validates no stored answer: the app API sends no `ETag` header field, and answers no `GET` with `304` (RFC 9110, §8.8.1, §13.1.2). Starting an install from the app, or changing its channel or automatic updates, is not in this version: decision 9 settles them for the next.
6. **Told `update_required`, the device looks for an update at once,** on its own channel, rather than at its next check. It installs it as it installs any: by itself if automatic, or when its owner asks. Its `hello`s, refused until it has updated, carry the install's state to the cloud at each `reconnect_max`.
7. **Versions** ([ADR-0003](0003-compatibility.md)):
   - the cloud link 3.8, a minor version. A cloud of 3.7 ignores `update` in a `hello` (REL-5). The device sends `device.changed` with `update` only in a session of 3.8 or later, since 3.7's schema refuses one without languages, a time zone or allowed classes;
   - the app API 1.10, a minor version. An app of 1.9 ignores `update`.
8. **The protocols change whole, and the sides in steps,** each part of this design: the cloud's `required` first, with the updates module that holds each kind's and model's lowest; then the robot's reports, with its updates node; then the app's screens. Until a device reports, the app sees `required` alone.
9. **What the owner may do from the app,** settled from 13 large products that a researcher read on 2026-12-01 (References). [S] marks what only a secondary source says.
   - **Start an install,** as Sonos, the Home app for HomePod, Home Assistant, aibo and DJI Fly let one, and Tesla's app [S]. iRobot, Astro and Google's Nest cameras document none. The app offers it only while a verified update waits. The robot queues it until it is in a safe state (SEC-8), and the app shows why it waits: every product surveyed installs only when the device is idle or safe, aibo while it charges, iRobot on its base and not cleaning. Once installing, it cannot be cancelled, as Tesla's install cannot [S].
   - **Automatic updates have a switch, on by default,** as Sonos's and the Home app's for each HomePod. The switch does not hold back an update that the cloud requires, below the lowest: Google installs its critical updates regardless [S].
   - **The channel is `stable` by default.** `beta` is a deliberate opt-in, with a warning, as Home Assistant's "Join beta channel" in its menu and Sonos's beta program. Leaving it never downgrades, as neither does (SEC-11).
   - **Built in the next protocol step,** with the channel files' format and the announcement (IO-13): a request in the app API, and an announcement on the link. Whether the owner may set an install window is settled then, against ai-robot ADR-0014's safe-state rule. The products split: Sonos lets the owner choose among four windows, and Tesla schedules one [S]; the others wait until the device is idle or charging.

## Alternatives considered

| Alternative | Why not |
|---|---|
| No install from the app, as iRobot, Astro and Nest's cameras | People who see an update waiting could not act on it, where Sonos, HomePod, Home Assistant, aibo and DJI Fly let them. |
| A channel picker beside the version | No consumer robot surveyed offers one. Home Assistant puts `beta` in a menu, and Sonos behind a sign-up, each with a way out. |
| A job for each install, which the cloud creates and tracks, as Mender's deployments and AWS IoT Jobs | The robot also installs by itself, or when its owner asks on it (ai-robot ADR-0014), so no job would exist for those. A state that the device reports covers every install, and an announcement by the cloud (IO-13) can carry a job's identifier when the cloud rolls updates out. |
| A message of its own for the update's state | It would need a place in `hello` too. `device.changed` already carries the state of a device that replaces the session's, as `time_zone` and `languages`. |
| An event of the device's, such as `update.progress` | Events are each device's own, declared with a schema; the cloud subscribes to those it knows. A state that every device reports alike, and that OPS-1 asks the cloud to read for each, belongs to the protocol. |
| `update` in `device` | A resume that changes `device` gets a new session, and an update changes within one. |
| An integer beside the version, which orders it, as Android's `versionCode` | One more field to keep in step with the version. SemVer orders the version itself, which the robot's already is. |
| Progress in bytes, as Android's | A streamed install has no download of its own; a percentage is what Home Assistant shows and RAUC gives. |
| After a resume, each change made without a connection numbered and kept, to go after the messages sent again, as MQTT's queued messages | A message for each change, each percent of progress included, kept without a connection against `replay`. One `device.changed` after the messages sent again carries the net change. |
| The cloud applying a resuming `hello`'s fields after the messages sent again | The cloud cannot tell where those messages end without a new field. |
| The cloud keeping `update` as it comes | Unknown fields pass the schema: up to 1 MiB a device, kept, and served to everyone who reads the home's devices. |
| `available` and an install's `version` as open as `software` | They are new, so a minor version can narrow them now, and later only a major one could. A side orders only what SemVer reads. |
| A raised lowest that waits for each device's next connection | `required` would read true of a device that still works, and the app could not say what holds. |
| The etag as HTTP's `ETag` too, answering `If-None-Match` with `304` | The etag follows neither `connected` nor `update`, so a `304` would hide their changes (RFC 9110, §13.1.2). |
| `software` narrowed to SemVer in the schema | A major version (ADR-0003). A device that sends another form is below every lowest instead. |
| Each step in a version of its own: `required` in 1.10, the device's reports in 1.11 | Two rounds of versions and tags for one design whose parts are all known now. |

## Consequences

- Positive:
  - the app can show what Home Assistant and Sonos show: the version, whether it is up to date, an install's progress or failure, and whether the device must update before it works again;
  - the cloud sees each device's update state and last error (OPS-1);
  - every cloud orders versions alike.
- Negative / accepted trade-offs:
  - **A refused device's progress** reaches the app only at each `reconnect_max`, 60 s to start with.
  - **Up to 101 messages an install** for its progress.
  - **The lowest does not stop a device that lies** about its software, its kind or its model.
  - **A device whose software SemVer cannot read** gets `update_required` from a cloud that sets a lowest for its kind and model, as a robot run from source would. A developer's cloud sets none.
- Follow-up:
  - **ai-cloud:** its updates module: each kind's and model's lowest, SemVer's order, which runs `vectors/versions.json`, `410` and `update_required`, and the sessions that a raised lowest ends; keep `device` and `update` from every `hello`, refused ones included, and from `device.changed`, with only the fields that it knows, still applying a resuming `hello` and then what the device sends again, in order; the device's `update` in the app API 1.10, with `required`; no `ETag` header field in the app API, and no `304`.
  - **ai-robot:** `update` in its `hello` and `device.changed`, once its updates node exists, with a failure kept across restarts; on `update_required`, look at its channel at once; versions that SemVer reads, and none that it cannot in `update`; after a resume, a `device.changed` with what differs from the state that its messages sent again leave, where it now compares with its `hello`'s.
  - **ai-app:** its simulated cloud without the `ETag` header field; show `required` as Android shows an immediate update, saying what to do on the device; `available` as a flexible one; an install's progress and its failure.
  - **ai-platform:** the channel files' format (ai-robot ADR-0014), whose versions are SemVer's; the announcement (IO-13), once the cloud serves the channels.
  - **What the owner may do from the app** is decision 9, built in the next protocol step with the ai-platform item above. ai-robot's ADR-0014, where the owner asks on the robot, gains the app's request then.

## References

- Read 2026-11-27:
  - Home Assistant: [update entity](https://developers.home-assistant.io/docs/core/entity/update/);
  - Mender: [`devices_api.yml`](https://github.com/mendersoftware/deployments/blob/master/docs/devices_api.yml) in mendersoftware/deployments, `DeploymentStatus`;
  - AWS: [jobs and job execution states](https://docs.aws.amazon.com/iot/latest/developerguide/iot-jobs-lifecycle.html), AWS IoT Core;
  - Android: [in-app updates](https://developer.android.com/guide/playcore/in-app-updates), and [with Kotlin or Java](https://developer.android.com/guide/playcore/in-app-updates/kotlin-java);
  - Sonos: [update your Sonos speakers](https://support.sonos.com/en-us/article/update-your-sonos-speakers);
  - Google: [firmware versions of speakers and displays](https://support.google.com/googlenest/answer/7365257), and [update Nest products and apps](https://support.google.com/googlehome/answer/9335964);
  - RAUC: [reference](https://rauc.readthedocs.io/en/latest/reference.html), the D-Bus `Progress`, `Operation` and `LastError` properties;
  - [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html), §11.
- Read 2026-12-01 by a researcher, for decision 9: the pages themselves, below; what the text marks [S], from secondary sources, is not listed.
  - Sonos: [update your speakers](https://support.sonos.com/en-us/article/update-your-sonos-speakers), [beta programs](https://support.sonos.com/en-us/article/sonos-beta-programs);
  - Apple: [update HomePod](https://support.apple.com/en-us/105005);
  - Home Assistant: [update](https://home-assistant.io/integrations/update), [the operating system](https://home-assistant.io/common-tasks/os), [first contribution](https://contributors.home-assistant.io/releases/first-contribution) (its beta channel);
  - Sony: aibo ERS-1000's help guide, [TP0001970127](https://helpguide.sony.net/aibo/ers1000/v1/en-us/contents/TP0001970127.html) and TP0001970128;
  - DJI Support, article 01700007272 (DJI Fly's firmware update);
  - iRobot: [article 550](https://homesupport.irobot.com/articles/en_US/Knowledge/550);
  - Amazon: Astro's help page G6UTPZZBDP8XXNV6, through a mirror;
  - Google: [Nest software updates](https://support.google.com/googlehome/answer/9335964).
- Read 2026-12-01, for the review of the first draft:
  - [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html), §2, §9, §10, §11, and its FAQ's regular expression;
  - AWS IoT Core: [using shadows in devices](https://docs.aws.amazon.com/iot/latest/developerguide/device-shadow-comms-device.html), when the device connects again;
  - [MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html), §4.6, message ordering;
  - [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §8.8.1 and §13.1.2, weak entity tags and `If-None-Match`;
  - Google's [AIP-154](https://google.aip.dev/154), which defines the etag for writes and says nothing of caching.
- ai-robot [ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), decisions 6 and 7, at 184c804.
