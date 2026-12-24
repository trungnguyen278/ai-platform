# 0029 — Opening set-up again on a device already bound: a lost network, and a request from the app

- **Status:** Accepted, 2026-12-24, delegated: the coordinator's brief of 2026-12-24 asks the protocols for the two ways into set-up that ai-robot's [ADR-0033](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0033-set-up-from-the-power-button.md) (Accepted, 2026-12-24) decided, its decisions 1 and 4, and leaves their details to prior art.
- **Date:** 2026-12-24
- **Amends:** [ADR-0013](0013-setting-devices-up.md), decision 4: a device already bound opens set-up when someone asks on it, and also when the home's owner or one of its members asks from the app, and by itself while it has lost its network.

## Context

- **ADR-0013, decision 4** (Accepted): a device already bound opens set-up only when someone asks on it; its session lets the person at the other end do only what being at the device lets them do, change its network and its settings, and nothing in it changes the device's home, key or server ([set-up](../../protocols/setup/README.md), 2.2).
- **SEC-16** ([requirements](../../protocols/cloud/requirements.md)) opened Bluetooth set-up only on request and for a limited time, with the code on the device's screen for each session (ETSI EN 303 645, 5.6; OWASP I2, I9).
- **ai-robot's ADR-0033** (Accepted, 2026-12-24): the robot's touch screen, its only way to ask, fails often, so the owner opens set-up with two presses of its power button (ai-robot#91), and a bound robot that has lost its network opens set-up by itself after a time, a setting, ESPHome's 90 s, and keeps trying its network; set-up closes once the network is back, and a session that runs goes on (decision 1). Its paired app asks it to open set-up, as Apple's, Google's and Sonos's apps change their devices' networks (decision 4). Both wait for this change.
- **ESPHome** (source at [b986bb5682](https://github.com/esphome/esphome/tree/b986bb5682), read 2026-12-24): `improv_ble` starts Improv over Bluetooth LE once Wi-Fi has not connected for `wifi_timeout`, 90 s by default (`DEFAULT_WIFI_TIMEOUT`), stops it once Wi-Fi connects, and sets it no time limit of its own ([docs](https://esphome.io/components/esp32_improv/)). Its configuration must name an `authorizer`, a binary sensor such as a button, or none ([`__init__.py`](https://github.com/esphome/esphome/blob/b986bb5682/esphome/components/improv_ble/__init__.py#L92), line 92).
- **Matter** (connectedhomeip at [425a2d0](https://github.com/project-chip/connectedhomeip/tree/425a2d0242410b48608e2922b341e965511b0878), read 2026-12-24): an administrator opens a commissioning window on a device already commissioned. `OpenBasicCommissioningWindow` has the device use its own passcode; `OpenCommissioningWindow`, the enhanced window, takes a verifier from the administrator. `WindowStatus` reports whether a window is open, and a request while one is open is answered `Busy`. The device closes a window after `kMaxFailedCommissioningAttempts`, 20, failed attempts.
- **Google's Nest help** ([10165378](https://support.google.com/googlenest/answer/10165378), read 2026-12-24) changes a device's Wi-Fi by setting the device up again from the Google Home app.

## Decision

1. **A device already bound opens set-up by itself once it has reached none of its networks for `network_lost`,** a setting of the device's, counted from when it started or lost them, and keeps trying them meanwhile, as ESPHome's Improv starts after `wifi_timeout`. The robot's is ESPHome's 90 s, as ADR-0033 chose it.
   - **It stays open while the loss lasts:** `window` does not close it, as Improv sets no time limit, since the device can do nothing else until it has a network.
   - **It closes once the device is on one of its networks again,** unless a request's `window` still runs. A session that runs then goes on, and set-up closes once it ends, since its person may be giving the device another network (ADR-0033, decision 1).
   - **After `attempts` failed attempts in the windows that it opened by itself,** it closes set-up and does not open it by itself again until someone asks, on the device or from the app, or a session ends in `finish`, as Matter opens no new window after its limit of failed attempts until one is opened on purpose ([`CommissioningWindowManager.cpp`](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/server/CommissioningWindowManager.cpp#L48), lines 48 and 184). The failures count across every window that it opened by itself, however many losses there were, and the device keeps the count across restarts; asking for set-up and `finish` set it back to zero. Counted for each loss, a loss caused on purpose would give `attempts` guesses a cycle for ever: about 10^4 guesses a day against the code's 10^8 values, some 3% a year (Context). Counted in all, it gives 20 guesses, 2 in 10^7, until someone asks.
   - **After a cancel on the device,** it does not open by itself again until the device has been on one of its networks and lost them again (ADR-0013, decision 6). After `finish`, it counts `network_lost` again.
2. **The home's owner or one of its members asks a device from the app to open set-up,** so that it can be given another network: the app API's `:openSetup`, which the cloud relays on the cloud link as `setup.open`, as it relays an update request ([ADR-0017](0017-update-channels.md)).
   - **The device opens it as when someone asks on it,** with a new code on its screen and its own `window`: Matter's basic window. Nothing of the session passes through the cloud, and the person reads the code at the device, by which Bluetooth LE needs them anyway.
   - **Already open,** the device keeps its code and its window, and answers the same, so that a request repeated after a lost answer finds what the first one did, as every request that the cloud relays does. Matter answers `Busy` there.
   - **Requests are not limited in number,** as Matter limits none: an administrator opens a window again once the last one has closed, refused only while one is open or a fail-safe is armed (`Busy`, `AdministratorCommissioningLogic.cpp`, lines 93 and 94), and each window counts its failures from zero (`CommissioningWindowManager.cpp`, line 391). Each request needs the session of a person of the home, under the app API's rate limits, and someone in radio range, and each window takes `attempts` codes at most, each against a new code: 20 in 10^8, 2 in 10^7 a window, so a 1% chance takes some 50,000 requests, each of which puts a new code on the device's screen.
   - **The device reports it** in `setup`, `open` or not, as Matter's `WindowStatus`, in its `hello` and, whenever set-up opens or closes, in a `device.changed`. The app shows it while the device is connected: one that is not may have lost its network, and opened set-up with no session to report it in.
   - **The owner and the members ask it,** as they add, rename and remove devices ([ADR-0028](0028-a-home-without-admins.md), decision 2), with no fresh sign-in and no phone lock: the request alone lets nobody in.
3. **SEC-16 reads so:** set-up is open only on request, on the device or from the app, and for a limited time, or while a bound device has lost its network and can do nothing else; each session still needs the code on the device's screen. A device that has lost its network keeps its Bluetooth LE open to set-up only while it needs it, and closes it once its network is back, as ETSI EN 303 645 asks unused interfaces disabled ([V3.1.3](https://www.etsi.org/deliver/etsi_en/303600_303699/303645/03.01.03_60/en_303645v030103p.pdf), provision 5.6-1, read 2026-12-24).
4. **The versions:** set-up 2.3, whose messages do not change, so that an app of 2.2 runs a 2.3 device's session as it is; the cloud link 3.16, with `setup.open` and `setup`; and the app API 1.19, with `:openSetup` and a device's `setup`.

## Alternatives considered

- **Opening set-up at once on a lost network:** a router that restarts would put a code on every device's screen each time. ESPHome waits 90 s.
- **Closing after `window` while the loss lasts, and opening again after a limit of its own:** the device can do nothing else meanwhile, so a closed set-up only sends the owner to the device to ask on it, and the attempts' bound already holds a session to `attempts` tries per loss. ESPHome keeps Improv available.
- **Matter's enhanced window, a verifier from the app:** the secret would pass through the cloud, and a cloud that is compromised could open a session without the device's screen. The person is at the device anyway.
- **`attempts` for each loss, counted again at each one:** someone in radio range but out of sight of the screen causes the loss, by deauthentication on a network that does not protect its management frames, or by jamming, takes 20 guesses once set-up opens, lets the network come back, and starts again. At some 3 minutes a cycle, that is about 10^4 guesses a day against 10^8 codes, some 3% a year, for the device's network and settings (ai-platform#92's review). Matter stops at its limit.
- **A limit on how often the app opens set-up:** Matter sets none, each window is held to `attempts` codes, and each request needs a person of the home.
- **Setting the device up again, or resetting it,** as Google's speakers have it: "You might also need to factory reset your device and set it up again to reconnect to the network" ([Google](https://support.google.com/googlenest/answer/7170507)). A reset loses the device's home, and the person goes to the device anyway. Of the three products read, ESPHome opens set-up by itself on a lost network, Matter opens it at an administrator's request, and Google sets the device up again: one each. This ADR takes the first two, as ADR-0033 asks.
- **`Busy` when set-up is already open:** a retry after a lost answer would fail, where every request that the cloud relays succeeds again.
- **No report of set-up's state:** the app could not tell the person to go on with set-up, nor that it has closed.

## Consequences

- Positive:
  - a robot whose network has changed can be given the new one without a touch screen, by the device or from the app, with the code on its screen as before;
  - nothing new passes through the cloud but a request, and the session is set-up's as it was.
- Negative / accepted trade-offs:
  - a device that has lost its network shows a code for as long as the loss lasts, and anyone in its radio range may try `attempts` codes in all, across every loss, until someone asks for set-up or a session ends in `finish`: 2 in 10^7, where `attempts` for each loss gave some 3% a year;
  - after those `attempts`, a device whose network is gone for good waits for someone to ask on it, since a request from the app reaches only a device that is connected;
  - a person of the home may ask again and again from the app, each window held to `attempts` codes, as Matter allows: some 50,000 requests for a 1% chance;
  - a cloud that is compromised can open set-up on every device it reaches, which only shows a code there;
  - the app does not see that a device that is not connected has opened set-up by itself, and says that it may have.
- Follow-up:
  - **here:** set-up 2.3, the cloud link 3.16 and the app API 1.19, with this ADR;
  - **ai-robot:** `network_lost` in `[modules.setup]`, the opening and closing above, `setup` in its `hello` and `device.changed`, and `setup.open` (ADR-0033, decisions 1 and 4);
  - **ai-cloud:** `setup.open` relayed from `:openSetup`, and a device's `setup` kept and given;
  - **ai-app:** the request on a device's page, which goes on to set-up for a device already bound, and the app API 1.19.

## References

Read 2026-12-24:

- ESPHome: [Improv via BLE](https://esphome.io/components/esp32_improv/), and its source at [b986bb5682](https://github.com/esphome/esphome/tree/b986bb5682) (`improv_ble`, `wifi`).
- Matter: connectedhomeip at [425a2d0](https://github.com/project-chip/connectedhomeip/tree/425a2d0242410b48608e2922b341e965511b0878): [the Administrator Commissioning cluster](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/zap-templates/zcl/data-model/chip/administrator-commissioning-cluster.xml), [`AdministratorCommissioningLogic.cpp`](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/clusters/administrator-commissioning-server/AdministratorCommissioningLogic.cpp), and [`CommissioningWindowManager.cpp`](https://github.com/project-chip/connectedhomeip/blob/425a2d0242410b48608e2922b341e965511b0878/src/app/server/CommissioningWindowManager.cpp#L48) (`kMaxFailedCommissioningAttempts`, 20, line 48; no new window after it, line 184; the count from zero at each opening, line 391).
- Google: [How to connect your Nest or Home devices to a new Wi-Fi network](https://support.google.com/googlenest/answer/7170507), read 2026-12-24.
- Google: [changing a Nest device's Wi-Fi](https://support.google.com/googlenest/answer/10165378).
- ETSI: [EN 303 645 V3.1.3](https://www.etsi.org/deliver/etsi_en/303600_303699/303645/03.01.03_60/en_303645v030103p.pdf), provisions 5.6-1 and 5.6-2.
- The project: [ADR-0013](0013-setting-devices-up.md), [ADR-0028](0028-a-home-without-admins.md), [ADR-0017](0017-update-channels.md), ai-robot's [ADR-0033](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0033-set-up-from-the-power-button.md), [set-up](../../protocols/setup/README.md), [the cloud link](../../protocols/cloud/README.md#opening-set-up) and [the app API](../../protocols/app/README.md#opening-set-up).
