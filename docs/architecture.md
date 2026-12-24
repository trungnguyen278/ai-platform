# The system as a whole

One page that shows how the project's four repositories work together, for a review of the architecture. It links to the specifications and the decisions, which hold the details, and does not repeat them.

## The repositories

| Repository | What it holds | Its own architecture | Its own decisions |
|---|---|---|---|
| [ai-robot](https://github.com/trungnguyen278/ai-robot) | The first device: its software on a Raspberry Pi 5, the page that draws its face, and its hardware | [`docs/architecture.md`](https://github.com/trungnguyen278/ai-robot/blob/main/docs/architecture.md) | [`docs/decisions/`](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/README.md) |
| [ai-cloud](https://github.com/trungnguyen278/ai-cloud) | The cloud: the app API, the devices' sessions and tokens, their conversations, and their updates, over PostgreSQL and Redis | [`docs/architecture.md`](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/architecture.md) | [`docs/decisions/`](https://github.com/trungnguyen278/ai-cloud/tree/main/docs/decisions) |
| [ai-app](https://github.com/trungnguyen278/ai-app) | The owner's app, for Android and iOS: signing in, homes and their people, setting a device up, and its settings | [`docs/architecture.md`](https://github.com/trungnguyen278/ai-app/blob/main/docs/architecture.md) | [`docs/decisions/`](https://github.com/trungnguyen278/ai-app/tree/main/docs/decisions) |
| ai-platform | What they share: the protocols, the catalogs, the test vectors, the decisions that span them, and the tooling that runs them together ([ADR-0001](decisions/0001-repositories.md), [ADR-0018](decisions/0018-development-tooling.md)) | This page | [`docs/decisions/`](decisions/README.md) |

Each code repository pins ai-platform as a git submodule at `platform/`. A change that they share is made here first, and each moves its pin in the pull request that implements it ([README](../README.md)).

## How they connect

```mermaid
flowchart LR
  app["ai-app"]
  robot["ai-robot"]
  cloud["ai-cloud"]
  files[("Update channel files")]
  app -- "App API: HTTPS" --> cloud
  app -- "Set-up: Bluetooth LE" --> robot
  robot -- "Cloud link: a WebSocket, and LiveKit rooms to talk" --> cloud
  robot -- "Update channels: HTTPS" --> files
  cloud -- "Update channels: HTTPS" --> files
```

| Protocol | Between | What it carries |
|---|---|---|
| [Set-up](../protocols/setup/README.md) | The app, a device and the cloud | A device's Wi-Fi, its first settings, and its registration into a home, which the app relays to the cloud |
| [Cloud link](../protocols/cloud/README.md) | A device and the cloud | The device's tokens, a session that stays open for control, and conversations, whose audio goes through a LiveKit room of their own ([ADR-0006](decisions/0006-two-channels.md)) |
| [App API](../protocols/app/README.md) | The app and the cloud | Signing in, the account, homes and their people, a home's devices, and the owner's update requests, which the cloud relays to the device |
| [Update channels](../protocols/updates/README.md) | A device, the cloud, and the publisher of the channel's files | The releases that each channel offers: the device reads its channel's file, and the cloud reads it to tell the device, and to give the app the release's notes ([ADR-0017](decisions/0017-update-channels.md)) |

Each protocol's version, and the decisions behind it, are in the [README](../README.md#protocols). Its "Implemented" line says which side speaks which version.

## What is built

The protocols and this page describe the design; the code repositories build it in steps. Each protocol's "Implemented" line says which version each side speaks, and five parts of the design are not built yet, or not whole, on 2026-12-25:
- **Conversations.** The cloud holds none: its conversation pipeline is decided ([ai-cloud ADR-0003](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0003-conversation-pipeline.md) and [ADR-0017](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0017-voice-models.md)), not built, and its session offers no conversation. A robot connects, but does not talk through the cloud.
- **Drop In.** The cloud link 3.15 and the app API 1.17 carry it ([ADR-0027](decisions/0027-drop-in.md)). The robot takes one (ai-robot cd170bc), and the cloud keeps each device's setting, which the app turns on and off, while the cloud's switch for the whole service, off at first, allows Drop In (ai-cloud 81bb545, ai-app 9e130e8). The cloud opens Drop Ins in rooms of their own, ends them, also as their people go, and keeps their records (ai-cloud a212d04, 9a6863e). The app drops in, sound only, and keeps the home's records on a page of their own (ai-app 03c0f55). The app API 1.20 lets the owner delete the records of all the home's ended Drop Ins at once ([ADR-0030](decisions/0030-deleting-drop-in-records-at-once.md)), which no side builds yet.
- **Opening set-up again.** Set-up 2.3, the cloud link 3.16 and the app API 1.19 let a device already bound open set-up by itself while it has lost its network, and when its owner or one of its members asks from the app ([ADR-0029](decisions/0029-opening-set-up-again.md), [ADR-0028](decisions/0028-a-home-without-admins.md)). The robot builds it (ai-robot 73fa2e7), and the cloud relays the app's request and gives each device's `setup` (ai-cloud 918a92e), but the app asks nowhere yet. The app API 1.22 bounds how often the cloud relays it, and every other request to a device ([ADR-0034](decisions/0034-limits-on-relayed-requests.md)), which the cloud does not build yet.
- **Signing in with Apple.** People sign in with Google, and test people in development; Apple comes next ([ai-cloud's README](https://github.com/trungnguyen278/ai-cloud#readme)).
- **Installing an update.** The robot speaks the cloud link 3.16 (ai-robot 73fa2e7): it takes its owner's install, cancel and channel, and chooses a release from its channel's file as every side does. But it simulates the files and the install: it reads no file over HTTPS, and installs nothing ([ai-robot's `config/base.toml`](https://github.com/trungnguyen278/ai-robot/blob/main/software/config/base.toml), `[ports.update_channels]` and `[ports.updater]`).

Below, a part that is not built yet is marked *(not built yet)*.

## A device, from set-up to update

1. **Set-up.** The app finds the device over Bluetooth LE, and the code that the device shows secures the session. The app gives it a Wi-Fi network, and relays its registration: the cloud's challenge, signed with the device's key ([ADR-0012](decisions/0012-registering-devices.md), [ADR-0013](decisions/0013-setting-devices-up.md)).
2. **Its session.** The device proves who it is with that key for a short-lived token, then opens its session. Its `hello` reports its software and its updates ([the cloud link](../protocols/cloud/README.md)).
3. **Talking** *(not built yet)*. A conversation opens on the session, and its audio goes through a LiveKit room of its own.
4. **The owner's app** shows the home's devices, whether they are connected, and their updates, and lets the owner and the members rename, remove and update them ([ADR-0009](decisions/0009-people-in-a-home.md), [ADR-0028](decisions/0028-a-home-without-admins.md), [ADR-0016](decisions/0016-device-updates.md)).
5. **Updates** *(the robot's files and install are simulated)*. The device follows a channel, and installs a release that its owner allows, or that the cloud requires. It verifies the bundle's signature itself, before it installs it ([ADR-0017](decisions/0017-update-channels.md)).
6. **Leaving.** A factory reset first leaves its home, then erases the device ([ADR-0015](decisions/0015-factory-reset.md)).

## Where each decision lives

- **A decision that spans repositories, or binds every product,** is an ADR in ai-platform's [`docs/decisions/`](decisions/README.md), which also lists ai-robot's older ADRs that span the repositories.
- **A repository's own decision** stays in that repository's `docs/decisions/`, such as ai-cloud's storage or ai-app's framework.
- **A protocol's details** are in its specification and its `schema.json`. Its versions follow [ADR-0003](decisions/0003-compatibility.md): every device in the field keeps working.
- **Where each value belongs,** a setting or a constant, is in each code repository's `AGENTS.md`: [ai-robot's](https://github.com/trungnguyen278/ai-robot/blob/main/AGENTS.md), [ai-cloud's](https://github.com/trungnguyen278/ai-cloud/blob/main/AGENTS.md) and [ai-app's](https://github.com/trungnguyen278/ai-app/blob/main/AGENTS.md), under "No hard-coded values".

## Security, in brief

The cloud link's requirements set the model ([`requirements.md`](../protocols/cloud/requirements.md#9-security), §9). In short:
- **TLS on every connection** (SEC-1). Plain `http://` is allowed only to a developer's own machine.
- **Each device has its own key,** made on the device, which never leaves it (SEC-2): on the Pi, the robot keeps it in its TPM. The owner registers it through the app (SEC-3), and the device proves it at every connection, for short-lived tokens (SEC-4).
- **Set-up** is secured by the code on the device's screen ([set-up](../protocols/setup/README.md)), so that a nearby phone without the code cannot join the session.
- **People** sign in to the cloud's own accounts, reached with Google or Apple, which is not built yet ([ADR-0008](decisions/0008-sign-in.md)). Roles in a home, an owner and members, who manage its devices, say what each person may do ([ADR-0009](decisions/0009-people-in-a-home.md), [ADR-0028](decisions/0028-a-home-without-admins.md)), and the cloud confines each device to its own data (SEC-6).
- **The device has the last word on safety.** It enforces each capability's safety class itself, whatever the cloud asks (SEC-8), and its physical safety never depends on the network (SEC-10). Its own class, its own setting and its mute each refuse a Drop In, which it chimes for and names on its face before anyone hears it ([ADR-0027](decisions/0027-drop-in.md)).
- **Updates are signed,** and verified on the device before they install (SEC-11), once the robot installs them: its updater is simulated today. The channel files are not signed: they can only offer what the signing key allows ([Trusting an update](../protocols/updates/README.md#trusting-an-update)).
- **Every message is validated** against its schema and its limits (SEC-14), as JSON that every side can hold ([ADR-0014](decisions/0014-json-every-side-can-hold.md)). No secret is ever logged (SEC-5).

## Running it

[Running the whole system on one machine](running-locally.md) shows how to run the cloud, a simulated robot and the app together.
