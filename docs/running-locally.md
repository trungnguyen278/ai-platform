# Running the whole system on one machine

This guide runs the cloud, a simulated robot and the app together on one computer, for a demo or to try a change from end to end. Each step links to the repository that owns it, whose README stays the reference. Checked on 2026-12-05 against ai-cloud 0bb03dc, ai-robot dfccc0c and ai-app d762e23, and the app's address and the robot's version of the cloud link on 2026-12-22, against ai-cloud 2841230 and ai-robot 40bc237, with the app's platforms against ai-app da87ac9; and the robot's simulated update on 2026-12-27, against ai-robot 2547d25.

| What | Where it listens | From |
|---|---|---|
| The cloud's `api` | `http://127.0.0.1:8000`, and this machine's network address too for a phone over Wi-Fi ([3. The app](#3-the-app)) | ai-cloud |
| Its PostgreSQL and Redis | This machine only, in Docker | ai-cloud's `deploy/compose.development.yaml` |
| The robot's screen | `http://127.0.0.1:8770/` | ai-robot's `software/` |
| The robot's studio, optional | `http://localhost:8771/ui/` | ai-robot's `ui/` |
| The app | An Android emulator, or an Android phone over USB or Wi-Fi | ai-app |

**You need:**
- ai-cloud, ai-robot and ai-app, each cloned with its submodule, `git clone --recurse-submodules`, or `git submodule update --init` after a plain clone, as each README says. The cloud and the robot read the protocols from `platform/`: without it, `ai-robot provision` stops at once, unable to read the app API's schema;
- Docker, running, and [uv](https://docs.astral.sh/uv/), for the cloud;
- Python 3.11 or later, for the robot. Its commands below are `python3`, as on Linux and macOS; on Windows, they are `python` or `py`, which [Python's Windows documentation](https://docs.python.org/3/using/windows.html) recommends, read 2026-12-04, as `python3` there can be the Microsoft Store's alias;
- Node.js, and Android Studio for its SDK, with JDK 17, for the app ([ai-app's README](https://github.com/trungnguyen278/ai-app#readme)). For an emulator, add a virtual device in Android Studio's [Device Manager](https://developer.android.com/studio/run/managing-avds), read 2026-12-04. The guide runs the app on Android only, as ai-app does: it builds the app for iOS in CI alone, for the simulator, and runs it on an iPhone only once an owner needs iOS, with Apple's program ([its ADR-0001](https://github.com/trungnguyen278/ai-app/blob/main/docs/decisions/0001-platforms-and-framework.md), decisions 2 and 3).

## 1. The cloud

In ai-cloud, as [its README](https://github.com/trungnguyen278/ai-cloud#development) says:

```sh
uv sync
docker compose -f deploy/compose.development.yaml up -d    # PostgreSQL and Redis
cp .env.example .env
uv run ai-cloud signing-key                                # a new set of signing keys, for .env
uv run --env-file .env ai-cloud migrate
uv run --env-file .env ai-cloud api                        # http://127.0.0.1:8000/health
uv run --env-file .env ai-cloud worker                     # in a terminal of its own
```

Before `migrate`, set `AI_CLOUD_SIGNING_KEYS` in `.env` to the JWK set that `signing-key` prints, on one line and in single quotes, as `.env.example` says. In its development environment, test people sign in without Google.

**The update channels.** The cloud tells devices of new releases, and gives the app their notes, only from the channel files that `[updates.channels]` names. `config/base.toml` names none, so add them to `config/local.toml`, which git ignores:

```toml
[updates.channels]
stable = "https://<publisher>/v1/stable.json"
```

The cloud takes only `https://` addresses, and reads each file every `[updates] channel_check` seconds. A file must follow [the update channels](../protocols/updates/README.md#the-channel-file). Without one, the rest of the demo works, but the cloud sends the robot no notice of a release, and the app shows no notes.

## 2. The robot, simulated

In ai-robot's `software/`, as [its README](https://github.com/trungnguyen278/ai-robot/blob/main/software/README.md#on-your-own-cloud) says:

1. **Install it:** `python3 -m venv .venv`, activate it (`.venv\Scripts\activate` on Windows), then `pip install -e ".[dev]"`.
2. **Point it at the cloud:** copy the cloud block of `config/local.example.toml` into `config/local.toml`, with `server = "http://127.0.0.1:8000"`. This selects the real link, and keeps the robot's identity and binding in files.
3. **Join it to a home,** once, with `ai-robot provision` ([ADR-0024](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0024-provisioning-for-development.md)). It plays the owner's app, without Bluetooth:

   ```sh
   ai-robot provision --cloud http://127.0.0.1:8000 --email test@example.com --home Home --time-zone Asia/Ho_Chi_Minh --language vi --language en
   ```

4. **Start it:** `ai-robot --profile desktop`, then open its screen at <http://127.0.0.1:8770/>.

To have it offer an update, give its simulated channel a release above its own version, 0.1.0, in `config/local.toml`, before you start it. A release has the fields that a channel file requires of one ([The channel file](../protocols/updates/README.md#the-channel-file)); these are made up:

```toml
[ports.update_channels.sim.releases]
stable = [{kind = "robot", model = "concept-v0", version = "0.2.0", url = "https://example.com/robot-0.2.0.raucb", size = 1000000, sha256 = "0000000000000000000000000000000000000000000000000000000000000000"}]
```

With automatic updates on, as shipped (`[modules.updates] automatic`), the robot queues that release by itself at start, and its install waits for its charger, which the simulated battery is not on (`[ports.power.sim] charging`).

Its updater is simulated too: it downloads for `[ports.updater.sim] download_seconds`, writes for `write_seconds`, shows its progress, and installs nothing ([its `config/base.toml`](https://github.com/trungnguyen278/ai-robot/blob/main/software/config/base.toml)). The robot then reports the install `restarting` until you stop it, as its simulated restart only logs ([`adapters/sim/updates.py`](https://github.com/trungnguyen278/ai-robot/blob/main/software/src/ai_robot/adapters/sim/updates.py)). Started again, it runs 0.1.0, and has forgotten the install and its owner's choices: the desktop profile keeps them in memory, with `config/base.toml`'s `[ports.update_record] adapter = "sim"`.

**The studio,** optional: run `python3 -m http.server 8771 --bind 127.0.0.1` at ai-robot's root, then open <http://127.0.0.1:8771/ui/> ([ui/README.md](https://github.com/trungnguyen278/ai-robot/blob/main/ui/README.md)). It shows every expression and scene, apart from the cloud. `--bind` keeps the checkout to this machine: by default, the server "binds itself to all interfaces" ([`http.server`](https://docs.python.org/3/library/http.server.html), read 2026-12-04).

## 3. The app

In ai-app, run `npm ci`, and copy `.env.example` to `.env`, whose `AI_APP_ENVIRONMENT=development` chooses the environment with the development sign-in: without it, Expo's configuration stops. Then name the cloud for the build, in `config/local.toml` under `[cloud]` as `address`, or in `AI_APP_CLOUD_ADDRESS` ([its README](https://github.com/trungnguyen278/ai-app#readme)). The address depends on where the app runs:

- **On an emulator, or a phone over USB,** `http://127.0.0.1:8000`, after `adb reverse tcp:8000 tcp:8000`, which gives the device a "reverse socket connection" to this computer's port (`adb --help`, Android Debug Bridge 1.0.41). React Native recommends it to reach a server on the computer ([Running On Device](https://reactnative.dev/docs/running-on-device#method-1-using-adb-reverse-recommended), updated 2026-12-09, read 2026-12-22), and Expo's CLI does it for its own server on every device that `adb` lists, emulators too ([`adbReverse.ts`](https://github.com/expo/expo/blob/main/packages/@expo/cli/src/start/platforms/android/adbReverse.ts), read 2026-12-22). The cloud answers only the names that its configuration gives, and its development environment gives this one alone: it refuses the emulator's alias, 10.0.2.2, with `400` (ai-cloud's `config/environments/development.toml`, [ai-cloud#62](https://github.com/trungnguyen278/ai-cloud/pull/62)).
- **On a phone over Wi-Fi,** this computer's address on the network, `http://<address>:8000`. In ai-cloud's `config/local.toml`, give it as `[app_api] address` and `[accounts.join] address`, and set `[api] host = "0.0.0.0"`, so that the cloud listens on the network as well as on this computer, where the robot still reaches it at `http://127.0.0.1:8000`, since plain `http://` goes only to the device itself (the cloud link, SEC-1). uvicorn, which serves it, says: "Use `--host 0.0.0.0` to make the application available on your local network" ([its settings](https://github.com/Kludex/uvicorn/blob/main/docs/settings.md), read 2026-12-22). `ai-robot provision` plays the app, so its `--cloud` takes that address too: `127.0.0.1` then serves only the robot's paths.
  - **This opens the cloud to others,** in two ways. Use a network that you trust, and take `host` out again once you are done:
    - `0.0.0.0` binds the cloud to "all local interfaces" ([ip(7)](https://man7.org/linux/man-pages/man7/ip.7.html), Linux man-pages 6.20; Windows's [`bind`](https://learn.microsoft.com/en-us/windows/win32/api/winsock/nf-winsock-bind) lets it use "any appropriate network address"; both read 2026-12-22): it listens on every network that this computer is on, not only the phone's;
    - its development sign-in takes only an email, which decides the account ([the app API's Development](../protocols/app/README.md#development)): anyone who reaches the cloud signs in as the robot's owner with the email that `provision` used.

Then build and start it with `npx expo run:android`. This makes a debug build, which reaches any host over plain `http://`, as React Native's template has it for its development server; a release build allows plain `http://` only to the address that it was built with ([`app.config.ts`](https://github.com/trungnguyen278/ai-app/blob/main/app.config.ts)). To change the address, stop the app and run `npx expo run:android` again.

Sign in with the development sign-in and the email that `provision` used. The home appears, with the robot in it, connected, with its software and its updates.

**The owner's requests.** The robot has spoken the cloud link 3.11 or later since ai-robot 97fec9b, so the app takes its owner's requests ([Updating a device](../protocols/app/README.md#updating-a-device)). It shows the install that the robot queued by itself, waiting for its charger, with Cancel, beside automatic updates and the channel. Cancel it, or turn automatic updates off, and the app offers Install, which the robot starts once it is idle, with its simulated updater. Each protocol's "Implemented" line says what each side speaks.

## 4. An update that the cloud requires

In ai-cloud, set the lowest software for the robot's kind and model above the robot's:

```sh
uv run --env-file .env ai-cloud lowest set-software robot concept-v0 0.2.0
```

Within `[devices.link] check_interval`, the cloud ends the robot's session, and the app says that the robot needs an update. `ai-cloud lowest clear-software robot concept-v0` lets it back.

## Stopping

Ctrl+C stops the cloud's `api` and `worker`, and the robot. `ai-robot provision` refuses a robot that is already bound, which passes to another owner only through its factory reset, as set-up does ([its README](https://github.com/trungnguyen278/ai-robot/blob/main/software/README.md#on-your-own-cloud)).
