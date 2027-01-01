# ai-platform

What the project's AI products share: the protocols between them, the decisions that span them ([ADR-0001](docs/decisions/0001-repositories.md)), and the tooling that runs them together ([ADR-0018](docs/decisions/0018-development-tooling.md)). Every repository of the project pins this one, so that each of them reads the same definitions.

| Repository | What it is |
|---|---|
| [ai-robot](https://github.com/trungnguyen278/ai-robot) | The robot: a mobile robot with an expressive face, the first device |
| [ai-cloud](https://github.com/trungnguyen278/ai-cloud) | The cloud side: the devices' AI, their tokens, set-up's registration, updates |
| [ai-app](https://github.com/trungnguyen278/ai-app) | The owner's app: set-up, settings, remote control |
| ai-platform | This repository |

## Protocols

| Protocol | Between | Version | Decided in |
|---|---|---|---|
| [Cloud link](protocols/cloud/README.md) | A device and ai-cloud | 3.19 | [ADR-0006](docs/decisions/0006-two-channels.md), [ADR-0014](docs/decisions/0014-json-every-side-can-hold.md), [ADR-0015](docs/decisions/0015-factory-reset.md), [ADR-0016](docs/decisions/0016-device-updates.md), [ADR-0017](docs/decisions/0017-update-channels.md), [ADR-0023](docs/decisions/0023-a-device-that-lost-its-data.md), [ADR-0026](docs/decisions/0026-voice-conversations-across-the-sides.md), [ADR-0027](docs/decisions/0027-drop-in.md), [ADR-0029](docs/decisions/0029-opening-set-up-again.md), [ADR-0032](docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md), [ADR-0035](docs/decisions/0035-fields-a-resumed-session-cannot-carry.md), [ADR-0036](docs/decisions/0036-a-turn-that-waits-and-a-room-that-closes.md); ai-robot ADR-0008, ADR-0009, ADR-0010, ADR-0012, ADR-0033 |
| [Set-up](protocols/setup/README.md) | The owner's app, a device and ai-cloud | 2.5 | [ADR-0005](docs/decisions/0005-homes.md), [ADR-0012](docs/decisions/0012-registering-devices.md), [ADR-0013](docs/decisions/0013-setting-devices-up.md), [ADR-0014](docs/decisions/0014-json-every-side-can-hold.md), [ADR-0029](docs/decisions/0029-opening-set-up-again.md), [ADR-0034](docs/decisions/0034-limits-on-relayed-requests.md); ai-robot ADR-0015, ADR-0033 |
| [App API](protocols/app/README.md) | The owner's app and ai-cloud | 1.25 | [ADR-0008](docs/decisions/0008-sign-in.md), [ADR-0004](docs/decisions/0004-conventions.md), [ADR-0005](docs/decisions/0005-homes.md), [ADR-0009](docs/decisions/0009-people-in-a-home.md), [ADR-0010](docs/decisions/0010-patterns.md), [ADR-0011](docs/decisions/0011-refreshing-again.md), [ADR-0012](docs/decisions/0012-registering-devices.md), [ADR-0013](docs/decisions/0013-setting-devices-up.md), [ADR-0014](docs/decisions/0014-json-every-side-can-hold.md), [ADR-0016](docs/decisions/0016-device-updates.md), [ADR-0017](docs/decisions/0017-update-channels.md), [ADR-0021](docs/decisions/0021-values-people-write.md), [ADR-0022](docs/decisions/0022-hostnames.md), [ADR-0024](docs/decisions/0024-changing-how-one-signs-in.md), [ADR-0025](docs/decisions/0025-phone-lock-before-deleting-or-handing-over.md), [ADR-0026](docs/decisions/0026-voice-conversations-across-the-sides.md), [ADR-0027](docs/decisions/0027-drop-in.md), [ADR-0028](docs/decisions/0028-a-home-without-admins.md), [ADR-0029](docs/decisions/0029-opening-set-up-again.md), [ADR-0030](docs/decisions/0030-deleting-drop-in-records-at-once.md), [ADR-0032](docs/decisions/0032-a-device-that-lost-its-data-set-up-again.md), [ADR-0034](docs/decisions/0034-limits-on-relayed-requests.md), [ADR-0035](docs/decisions/0035-fields-a-resumed-session-cannot-carry.md), [ADR-0037](docs/decisions/0037-a-homes-place.md) |
| [Update channels](protocols/updates/README.md) | A device, its channel's publisher and ai-cloud | 1.0 | [ADR-0016](docs/decisions/0016-device-updates.md), [ADR-0017](docs/decisions/0017-update-channels.md); ai-robot ADR-0014 |

Each protocol folder holds:
- `README.md`, the specification: messages, sequences, errors, limits, security;
- `schema.json`, every message as JSON Schema (draft 2020-12);
- `examples/`, whole exchanges, which every side tests against. Each holds a `description` and its `messages`, each entry of which is a `note`, a `message` `from` a sender of the schema, `audio` on a track of the cloud link, or, in the app API, a `request` from the app, with any `headers` and content in `message`, and right after it the cloud's answer: its `status`, and any content in `message`. `tools/check.py` holds every example to this;
- `requirements.md`, where the protocol has requirements of its own.

The cloud link and set-up came from ai-robot's `protocol/`, with their history, on 2026-10-28. The protocols inside one product stay with it, such as the robot's screen and body protocols. Both speak of devices, the cloud link from its version 3.0 and set-up from its version 2.0 ([ADR-0001](docs/decisions/0001-repositories.md), decision 5).

## Catalogs

[`catalogs/`](catalogs/README.md) says how every component writes the texts people see, in every language ([ADR-0007](docs/decisions/0007-catalogs.md)):
- the files, the message IDs, and the rules for messages, in Unicode MessageFormat 2;
- the checks that each component's CI runs;
- an example in English and Vietnamese, with the strings it gives;
- MF2's test suite, which each component's library runs.

## Test vectors

[`vectors/`](vectors/README.md) holds texts and messages with the answer that every side must give, which each repository's tests run: what [ADR-0014](docs/decisions/0014-json-every-side-can-hold.md) rules on JSON, what the protocols' schemas accept, and what a side shows of a value that people write, each within a bounded time.

## Decisions

[`docs/decisions/`](docs/decisions/README.md) holds every decision that spans repositories. A repository's own decisions stay in it. The decisions made before this repository existed are ai-robot's ADR-0001 to ADR-0017, which the index links.

## How the repositories use it

Each repository pins this one as a git submodule at `platform/`. A pin moves in the pull request that implements a change, never on its own. Clone with `git clone --recurse-submodules`, or run `git submodule update --init` after a plain clone.

## Versions

- Each protocol has its own version, *major.minor*, in its README, its first version note and its schema's title, which `tools/check.py` holds to one, with the table above.
  - A minor version adds what the other side may ignore.
  - A major version changes or removes something.
- The two sides of a link say their versions when they meet, and keep to what both support, so that a device and the cloud need not move together.
- The commit that publishes a version is tagged `<protocol>/v<major>.<minor>`, such as `cloud/v2.2`.
- How long the cloud keeps speaking each version, and why the update path never breaks: [ADR-0003](docs/decisions/0003-compatibility.md).

## Documentation

- [docs/architecture.md](docs/architecture.md) — the system as a whole, for a review of its architecture
- [docs/running-locally.md](docs/running-locally.md) — running the cloud, a simulated robot and the app on one machine
- [docs/](docs/README.md) — the decisions that span the repositories, and the dev log
- [CONTRIBUTING.md](CONTRIBUTING.md) — rules for protocols, branches, commits, licensing

## License

Released under the [MIT License](LICENSE).
