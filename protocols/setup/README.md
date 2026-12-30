# Set-up — the app ⇄ a device, over Bluetooth LE

How the owner's app sets up a device: its Wi-Fi network, its first settings, and its registration into a home on `ai-cloud`. A robot is the first kind of device ([ADR-0001](../../docs/decisions/0001-repositories.md), decision 5).
- On the robot (ai-robot's `software/`), it is the `setup` module, with its `setup_link` and `network` ports.
- In the app, [ai-app](https://github.com/trungnguyen278/ai-app), it is a client of the device's Bluetooth service, and the screens that add a device to a home.

Version **2.5**:
- It follows ai-robot's [ADR-0015](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0015-set-up.md), accepted, and registers the key of [ADR-0010](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0010-device-identity.md) into a home ([ADR-0005](../../docs/decisions/0005-homes.md)).
- The app gets the challenge from the cloud, and relays the registration to it, through [the app API](../app/README.md#devices), from its version 1.4 ([ADR-0012](../../docs/decisions/0012-registering-devices.md)).
- It meets the [requirements](../cloud/requirements.md) on set-up and ownership (PROV-1 to PROV-4), and SEC-3, SEC-5 and SEC-16.
- The app runs it in the steps of [ADR-0013](../../docs/decisions/0013-setting-devices-up.md), which also give a device already bound another network, without registering it again ([How the app runs it](#how-the-app-runs-it)).
- A device already bound opens set-up again by itself once it has lost its network, and when the home's owner or one of its members asks from the app, through the cloud link 3.16 ([ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)). Its `attempts` is a limit, 20 at most, on which the app API's bound on those requests counts ([ADR-0034](../../docs/decisions/0034-limits-on-relayed-requests.md)).
- Its messages are JSON that every side can hold ([ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md)).
- [`schema.json`](schema.json) defines every message, in JSON Schema 2020-12.
- [`examples/`](examples/) holds a whole session, in the clear, with what an app needs to replay its exchange byte for byte: the code, the salt, both sides' random scalars, the intermediate values and the session keys. It also holds a device already bound being given another network, from the end of its exchange, and the errors that end a session before it starts.

**Version notes:**
- **2.5** makes `attempts`, the failed attempts after which set-up closes, a limit of the protocol, 20 at most, as Matter's nodes leave commissioning mode after 20 failed attempts, so that the app API's bound on the codes that its requests to open set-up let in holds for every device ([Limits](#limits), [ADR-0034](../../docs/decisions/0034-limits-on-relayed-requests.md)). Nothing on the wire changes: the robot's is 20.
- **2.4** makes `join_timeout`, which the `network` error named and nothing defined, a limit of the protocol, 60 s at most, from the device's reading `join` to its answer, and holds every other answer within it, so that the app knows how long to wait for each answer before it ends the session ([Limits](#limits)). Nothing on the wire changes: the robot gives up a join after 60 s, and the app waits 90 s for each answer.
- **2.3** opens set-up again on a device already bound in two more ways ([When set-up is open](#when-set-up-is-open), [ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)): by itself, once it has reached none of its networks for `network_lost`, as ESPHome's Improv starts once Wi-Fi has been lost for a while, and for as long as that lasts, with `attempts` failed attempts in all until someone asks or a session succeeds; and when the home's owner or one of its members asks from the app, as Matter's administrator opens a commissioning window, which the cloud relays on the cloud link 3.16. No message changes: a 2.2 app runs a 2.3 device's session as it is, and a 2.2 device opens set-up again only when someone asks on it.
- **2.2** says what a device and an app found on Bluetooth and Wi-Fi, which applies to 2.0 and 2.1 sides too: a fragment holds 512 bytes at most, whatever the ATT MTU; a network's name that holds a NUL byte goes as `ssid_hex`; a device leaves out of `networks` each network that hides its name; and a `join` may name a network that `networks` did not list. A 2.1 side reads every 2.2 message.
- 2.1 holds messages to [ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md), and says plainly what 2.0 left open, which applies to 2.0 sides too: a fragment that carries no bytes, how much a receiver holds, and each fragment that does not fit; `reply_to` on the errors of the exchange; `busy`, which answers a second app's `hello`, and reaches that app only; and an app that connects once set-up has closed. A 2.0 side reads every 2.1 message.
- 2.0 speaks of devices: `device` in `info`, `device-registration+jwt`, and the labels `ai-platform/setup/2`. The challenge registers the device into a home ([ADR-0005](../../docs/decisions/0005-homes.md)). `configure` gives the device its first languages and time zone ([ADR-0002](../../docs/decisions/0002-languages.md)). Messages are numbered, `seq`, as in the cloud link 3.0 ([ADR-0004](../../docs/decisions/0004-conventions.md)).
- 1.0 was the robot's, as ai-robot's ADR-0015 decided.

> **Implemented:** version 2.5 by the robot: 2.1 ([ai-robot#44](https://github.com/trungnguyen278/ai-robot/pull/44)), whose `busy` it indicates to its app only, through `AcquireNotify` ([ai-robot#45](https://github.com/trungnguyen278/ai-robot/pull/45)), 2.2 ([ai-robot#47](https://github.com/trungnguyen278/ai-robot/pull/47)), 2.3, which opens set-up again by itself once it has lost its network, and when the cloud asks ([ai-robot#93](https://github.com/trungnguyen278/ai-robot/pull/93)), and 2.4 and 2.5, which answers each request within `join_timeout` of reading it, a join undone included, and refuses a `join_timeout` or an `attempts` above their limits ([ai-robot#96](https://github.com/trungnguyen278/ai-robot/pull/96)). Version 2.5 by the app: its client ([ai-app#23](https://github.com/trungnguyen278/ai-app/pull/23)), 2.2 ([ai-app#24](https://github.com/trungnguyen278/ai-app/pull/24)), its screens, which add a device to a home ([ai-app#27](https://github.com/trungnguyen278/ai-app/pull/27)), and the phone's Bluetooth LE ([ai-app#30](https://github.com/trungnguyen278/ai-app/pull/30)), tried on an Android 17 phone against the robot, but not yet on an iPhone, nor on Android 11 or earlier; 2.3, which asks for set-up from a device's page, and goes on only with that device's session, and 2.4, which waits 90 s for each answer, and refuses a setting of that wait of 60 s or less, `join_timeout`'s limit ([ai-app#69](https://github.com/trungnguyen278/ai-app/pull/69)); and 2.5, whose simulated device closes set-up after 20 failed attempts, as the robot does ([ai-app#70](https://github.com/trungnguyen278/ai-app/pull/70)). The cloud's side: the registration, through the app API 1.4 ([ai-cloud#25](https://github.com/trungnguyen278/ai-cloud/pull/25)), and 2.3's request that a device open set-up, from the app API's `:openSetup` ([ai-cloud#81](https://github.com/trungnguyen278/ai-cloud/pull/81)). The robot keeps with its binding the `jti` of the registration that it signed last, which its assertions name from the cloud link 3.17, and its hold after `authorization_pending`, also across its restarts ([ai-robot#97](https://github.com/trungnguyen278/ai-robot/pull/97), [ai-robot#98](https://github.com/trungnguyen278/ai-robot/pull/98)); the cloud keeps the `jti` of the registration that bound each device into its home ([ai-cloud#85](https://github.com/trungnguyen278/ai-cloud/pull/85)); and the app's simulated devices name the registration that they signed last, and ask again while held, as the robot does, and lose their data on request in its studio, so that the app shows a held device ([ai-app#73](https://github.com/trungnguyen278/ai-app/pull/73), [ai-app#74](https://github.com/trungnguyen278/ai-app/pull/74)).

## How it goes

```
device                                                  app
shows a code and a QR code;
advertises the set-up service
                                                        the owner scans the QR code,
                                                        or types the code
          <────────────── connects ────────────────────
          <────────────── hello ───────────────────────
          ─────────────── hello: discriminator, salt ──>
          <────────────── share (SPAKE2+) ─────────────
          ─────────────── share, confirm ──────────────>
          <────────────── confirm ─────────────────────
                     from here on, everything is encrypted
          <────────────── info, networks, join ────────
          <────────────── configure: languages, zone ──
          <────────────── register: challenge, server ─    from ai-cloud, for a home
          ─────────────── registration (signed) ───────>   to ai-cloud
          <────────────── finish ──────────────────────
closes set-up, asks the server for a
token: once one comes, it is bound
```

## When set-up is open

The device is open to set-up only on request and for a limited time, or while a device already bound has lost its network and can do nothing else (SEC-16).

| | |
|---|---|
| **Opens** | From start, while the device is not bound (PROV-3), and when the owner asks on the device. A device already bound also opens it when the home's owner or one of its members asks from the app, which the cloud relays ([Opening set-up](../cloud/README.md#opening-set-up) on the cloud link), and by itself once it has reached none of its networks for `network_lost` (90 s on the robot), counted from when it started or lost them, while it keeps trying them. Each time, the device draws a new discriminator, code and salt. The app's request and a lost network since 2.3. |
| **Closes** | After `window` (15 minutes on the robot), on `finish`, when the owner cancels on the device, or after `attempts` failed attempts (20, the most that [Limits](#limits) allow). While a device already bound has lost its networks, `window` does not close set-up, however it opened: set-up stays open for as long as the loss lasts, and closes once the device is on one of its networks again, unless a request's `window` still runs. A session that runs then goes on, and set-up closes once it ends, since its person may be giving the device another network. An app that connects once set-up has closed gets no message: the device ends the connection, and the app meets an interruption ([How the app runs it](#how-the-app-runs-it)). |
| **Opening again by itself** | After `attempts` failed attempts in the windows that a device opened by itself, counted across all of them and kept across restarts, it does not open set-up by itself again until someone asks, on the device or from the app, or a session ends in `finish`, which set the count back to zero, as Matter opens no new window after its limit until one is opened on purpose ([ADR-0029](../../docs/decisions/0029-opening-set-up-again.md)). After a cancel on the device, a device that has lost its networks does not open set-up by itself again until it has been on one of them and lost them again. After `finish`, it counts `network_lost` again from then. Since 2.3. |
| **Advertising** | Only while set-up is open and no session runs. One session at a time: a second app gets the error `busy` ([Errors](#errors)). |
| **A failed attempt** | A session that sent a `share` but did not confirm. The device then shows a new code, with a new salt. |
| **An idle session** | The device ends a session that has sent no whole message for `idle` seconds (120): fragments alone do not keep it open. |

These durations and counts are the device's settings, with `attempts` held to its [limit](#limits); the values above are the robot's, in `[modules.setup]` of ai-robot's `software/config/base.toml`, but for `network_lost`, which is ESPHome's `wifi_timeout`, 90 s, as ai-robot's [ADR-0033](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0033-set-up-from-the-power-button.md) chose it (decision 1).

## Finding the device

- **The service.** While set-up is open, the device advertises the set-up service's UUID (below), and its display name if there is room.
- **The discriminator.** 4 hexadecimal digits, drawn each time set-up opens. The device shows it beside the code, the QR code carries it, and the device's `hello` gives it. When several devices are in set-up, the app connects to each one, and keeps the one whose discriminator matches.
- **A typed code** carries no discriminator. With one device in set-up, the app connects to it. With several, it also asks for the discriminator that the device shows beside the code, as Matter's manual code carries part of its own. It never tries the code on a device it has not matched: each failed attempt changes that device's code.

## The code

- **8 decimal digits**, drawn uniformly, shown as two groups of four (`1234 5678`). The PAKE's password is the 8 digits in ASCII, without the space.
- **The QR code** holds the set-up string: `setup:2:<discriminator>:<code>`, for example `setup:2:3F7A:12345678`.
  - The `2` is this protocol's major version.
  - The device's setting `link` can wrap it in an address, so that a phone's camera opens the app. `{setup}` in `link` stands for the string, and `"{setup}"`, the robot's, is the string alone.
- The code is a secret for as long as it lives: a window's few minutes, or as long as a loss of the network lasts. The device shows it only on its screen, never in its logs (SEC-5).

## The Bluetooth service

| | UUID | Properties |
|---|---|---|
| Service | `eaf35dcb-e774-4881-b0c6-4990127a1289` | Primary |
| Request | `eaf35dcc-e774-4881-b0c6-4990127a1289` | Write, with a response: from the app |
| Answer | `eaf35dcd-e774-4881-b0c6-4990127a1289` | Indicate: from the device |

- **No Bluetooth pairing.** The characteristics ask nothing of Bluetooth's own security: the session protects the messages, as Matter's does.
- **First, indications.** The app enables Answer's indications, then writes its first fragment: the device counts it as connected from that write.
- **Fragments.** A message is split into fragments, one per write or indication, each at most the ATT MTU minus 3 bytes, and never more than **512**, in both directions. The smallest MTU, 23, leaves 20 bytes.
  - **Why 512:** an attribute's value holds 512 bytes at most (Bluetooth Core 6.0, Vol 3, Part F, 3.2.9), and an MTU can leave more: Android 14 asks for 517 once an app requests an MTU, whatever it requests, which leaves 514. BlueZ 5.85 refuses a longer write (`check_length` in `src/shared/gatt-server.c`, against `BT_ATT_MAX_VALUE_LEN`, 512), and reads at most 512 bytes for each indication from an acquired channel (`sock_io_read` in `src/gatt-database.c`): a longer fragment would not arrive whole.
  - Byte 0 holds flags: `0x80` on a message's first fragment, `0x40` on its last; the other bits are 0.
  - The first fragment then holds the message's length in bytes, on 2 bytes, big-endian, then the message's first bytes.
  - A message has 1 to **8192** bytes.
  - A fragment may carry none of the message's bytes, after its flags and, on a first fragment, the length: it adds nothing.
  - **What a receiver holds:** the announced length at most, however many fragments come. Fragments without bytes cost it nothing to hold.
- **Order.** The app makes one write at a time, and the device sends one indication at a time, each confirmed before the next: no other flow control is needed.
- **To whom.** The device indicates a message only to the app it answers: a second app's `busy` never reaches the app whose session runs.
- **Errors.** Either side ends the session on a fragment that does not fit, without a message, since none could be read:
  - a fragment without its flags byte, or with a flag other than `0x80` and `0x40`;
  - a first fragment too short to hold the length, or that announces a length outside 1 to 8192;
  - a continuation with no first fragment, or a first fragment within a message;
  - more bytes than announced, or fewer once the last fragment has come.

## The session

### Before the exchange, in the clear

Messages are JSON objects, in UTF-8, that every side can hold ([ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md)): a side refuses one that it cannot hold as one that it cannot read, however far its reader got ([Errors](#errors)). Each has a `type`, and a `seq`: each side numbers its messages from 1, its `hello` included. An answer also has `reply_to`, the `seq` of the message it answers.

| From | Message | Fields |
|---|---|---|
| App | `hello` | `protocol`: the version it speaks, such as `"2.1"` |
| Device | `hello` | `protocol`; `discriminator`; `salt`: 16 random bytes, in base64url |
| App | `share` | `share`: SPAKE2+'s shareP |
| Device | `share` | `share`: shareV; `confirm`: confirmV |
| App | `confirm` | `confirm`: confirmP |

- **Versions.** If the app's major version is not the device's, the device answers the error `version`, with `reply_to` 1, and ends the session. A newer minor version only adds optional fields and messages.
- **Points and tags** are in base64url, without padding: a point in SEC1's uncompressed form, 65 bytes, and a tag of 32 bytes.
- **A wrong code.** If confirmP is wrong, the device answers the error `code`, with `reply_to` 3, and ends the session. The app sees a wrong confirmV first, and ends it itself. Either way, the device then shows a new code.
- Then the device accepts nothing in the clear any more.

### SPAKE2+

[RFC 9383](https://www.rfc-editor.org/rfc/rfc9383), with:

| | |
|---|---|
| Ciphersuite | P256-SHA256-HKDF-SHA256-HMAC-SHA256, with M and N from RFC 9383, §4 |
| Roles | The app is the Prover; the device is the Verifier |
| w0 and w1 | scrypt ([RFC 7914](https://www.rfc-editor.org/rfc/rfc7914)), with N = 32768, r = 8, p = 1, as RFC 9383 recommends. Its password is `len(pw) ‖ pw ‖ len(idProver) ‖ idProver ‖ len(idVerifier) ‖ idVerifier`, its salt the device's `salt`, and its output 80 bytes. w0 is the first 40 bytes, and w1 the last 40, each as a big-endian integer modulo the order of P-256. |
| Identities | Both empty, as in Matter: the context names the session |
| Context | SHA-256 of `ai-platform/setup/2` ‖ the app's `hello` ‖ the device's `hello`, the hellos as the exact bytes sent |
| `len()` | 8 bytes, little-endian, as in RFC 9383 |

- The transcript, the confirmation keys and K_shared are those of RFC 9383, §3.3 and §3.4.
- Each side checks that the other's share is a point of P-256, other than the point at infinity.
- **Session keys.** HKDF-SHA256 ([RFC 5869](https://www.rfc-editor.org/rfc/rfc5869)) of K_shared, with an empty salt and the info `ai-platform/setup/2 keys`, gives 32 bytes. The first 16 are the app's key, and the last 16 the device's.

### After the exchange, encrypted

- Each message is the JSON message's UTF-8 bytes, encrypted with AES-128-GCM under its sender's key: the ciphertext, then the 16-byte tag. It is split into fragments as above.
- The nonce is 4 zero bytes, then the sender's message counter on 8 bytes, big-endian. The counter starts at 0 for the first encrypted message, and counts each one. There is no associated data.
- The receiver keeps the same count. A message that does not decrypt ends the session.

## Requests and answers

The app sends one request at a time, and waits for its answer, which follows it here, or for an error:

| From | Message | Fields |
|---|---|---|
| App | `info` | |
| Device | `info` | `device`, `bound`, `network` |
| App | `networks` | |
| Device | `networks` | `networks`: the networks the device sees, after a scan, the strongest first, at most 50 |
| App | `join` | `ssid` or `ssid_hex`; `password`, for a protected network; `hidden` and `security`, for a network that does not announce itself |
| Device | `joined` | `network`, once connected |
| App | `configure` | `languages`, `time_zone`, either or both |
| Device | `configured` | `languages`, `time_zone`: those the device keeps |
| App | `register` | `challenge`; `server` |
| Device | `registration` | `registration`: the device's signed registration |
| App | `finish` | |
| Device | `finished` | None. The device then ends the session and closes set-up. |
| Both | `error` | `code`; `message`: for people ([Errors](#errors)) |

- **The device**, in `info`:
  - `id`, the identifier it made itself, a UUID ([ADR-0004](../../docs/decisions/0004-conventions.md));
  - `name`, the name it shows;
  - `kind`, such as `robot`, and `model`, as its maker names it, as in the cloud link's `hello`;
  - `software`, its version;
  - `languages` and `time_zone`, its settings now.
- **A network**, in `networks`:
  - `ssid`, its name; or `ssid_hex`, its name's bytes in hexadecimal, if they are not UTF-8 or hold a NUL byte, which no text may hold ([ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md)). The same holds wherever a name goes: in `join`, and for the network the device is on;
  - `security`: `open` (no password, encrypted or not), `wpa2` (WPA2 Personal, or WPA2 and WPA3 mixed), `wpa3` (WPA3 Personal only), or `other` (a security the device does not join, such as WPA Enterprise);
  - `signal`, from 0 to 100;
  - `saved`: whether the device already has the network's password.
  - **What the app shows of a name,** a network's or the device's, is the name as every side shows a value: each line break and separator a space, and without the other characters that no name holds, which could end the isolation that keeps it apart from the text around it, or turn that text around; in place of a name that then shows nothing, what it shows for a missing one ([the app API's Names](../app/README.md#names), [ADR-0021](../../docs/decisions/0021-values-people-write.md)). It sends the name back as it came, in `join`.
  - **Hidden networks are left out:** a network that hides its name sends one of no bytes, of NUL bytes alone (hostapd's `ignore_broadcast_ssid` 1 and 2), or of a single space, as some access points do; NetworkManager reads all three as hidden (`_nm_utils_is_empty_ssid_arr`). The device lists none of them: none shows the name to join it by.
- **The network the device is on**, in `info` and `joined`:
  - `state`: `connected`, `connecting` or `disconnected`;
  - when connected, also `ssid` or `ssid_hex`, `address` (its IP address), and `internet` (whether it reaches the Internet, or `null` if not known yet).
- **Joining** adds the network to those the device knows and keeps the others, so that a wrong password does not lose a network that worked. A saved network needs no `password`.
  - **How long** (since 2.4): the device answers `join` within `join_timeout` of reading it, 60 s at most ([Limits](#limits)). A join that has not succeeded by then stops, and the device answers `network`; a device that must undo the attempt first, such as forget a network just added, does so within that time too.
- **A network that `networks` did not list** may be joined too: the list is what the device saw at its scan.
  - Without `hidden`, the device joins the network of that name in reach, which tells it its security, or answers `not_found`.
  - With `hidden` true, it probes for the network by its name, and keeps it as hidden, to find it again: NetworkManager's `802-11-wireless.hidden` and wpa_supplicant's `scan_ssid` 1 do so. `security` then says what no beacon does. `not_found` means that no network answered.
  - Only `hidden` makes the device probe: a probe sends the name on the air, where anyone can read it, which NetworkManager calls a privacy issue, and wpa_supplicant's documentation enables it only when needed, as it adds latency to scanning.
- **Configuring.** The app offers the languages and the time zone of the home it registers the device into, or the phone's ([ADR-0002](../../docs/decisions/0002-languages.md), [ADR-0005](../../docs/decisions/0005-homes.md)):
  - `languages` are BCP 47 tags, in the owner's order. The device keeps, in that order, those it supports; if it supports none, it keeps its own;
  - `time_zone` is an IANA name. One the device does not know gets the error `time_zone`, and nothing changes;
  - the device answers with what it keeps. The owner may change both later, on the device or through the cloud.
- **`register`** is refused with the error `bound` by a device that is already bound: a new owner needs a reset (PROV-4). The device uses `server` from then on, as the server it was registered with.
  - The app gets `challenge` and `server` from the cloud, for the home the device is to join, as a person allowed to add devices: the home's owner or one of its members ([ADR-0028](../../docs/decisions/0028-a-home-without-admins.md); [the app API](../app/README.md#adding-a-device)).
  - The device never learns the home: the challenge carries it.
  - The app relays the registration to the cloud, and sends `finish` once the cloud has answered. After a refusal, such as for a challenge that expired, it may send `register` again in the same session, with a new challenge: the device, not bound yet, signs again.
- **`finish`** on a device that is not registered leaves it unbound: it then offers set-up again.

### Errors

An error is a message of type `error`, with a `code`, and a `message` for people. It has `reply_to`, the `seq` of the message it answers, whenever that `seq` can be read: in the exchange too, as `version` and `code` do. Only an error about a message that cannot be read has none: one that is not JSON, not an object or without a `seq`, or JSON that a side cannot hold, however far its reader got (ADR-0014). That error ends the session.

| `code` | When |
|---|---|
| `version` | No common major version |
| `busy` | Another session runs. The device answers a second app's `hello` with it, once the `hello`'s last fragment has come: its `seq` 1, `reply_to` 1. It then ends that connection, and the session that runs goes on ([`errors.json`](examples/errors.json)). |
| `code` | The confirmation is wrong: a wrong code, or someone in between |
| `protocol` | A message out of place, or one that breaks the schema |
| `unknown` | A request the device does not know, of a newer minor version |
| `wrong_password` | The network refused the password |
| `not_found` | The network is out of reach |
| `no_address` | Joined, but no IP address came |
| `network` | Joining failed otherwise, or took more than `join_timeout` ([Limits](#limits)) |
| `time_zone` | `configure` named a time zone the device does not know |
| `bound` | `register` on a device already bound |
| `server` | `server` is not an address the device accepts |
| `identity` | The device could not sign |

## How the app runs it

The steps that a person lives are [ADR-0013's](../../docs/decisions/0013-setting-devices-up.md): "Add device" in a home, the code, a network, the home's settings, the device's name, and "Ready" once the device has connected to the cloud.

- **The requests, in order:** `info`; `networks` and `join`, unless the device is on a network already; `configure`, with the home's languages and time zone; `register`, with the cloud's challenge; and `finish`, once the cloud has answered the registration.
- **How long the app waits** for each answer (since 2.4): longer than `join_timeout`'s limit, within which every answer comes ([Limits](#limits)), so that an answer that comes in time reaches it; past that, it ends the session, an interruption to the person. Matter's commissioner waits alike, for the time that the device says that a join takes, plus the round trip (connectedhomeip's `AutoCommissioner::GetCommandTimeout`).
- **The network is skipped** when `info` shows the device `connected` to a network that reaches the Internet, with `internet` `true`. While `internet` is `null`, the app asks for `info` again. Otherwise it offers the networks.
- **The name** in `info` is the one that the device gives itself. The app sends it with the registration, and shows it, pre-filled, while the device connects ([the app API](../app/README.md#naming-a-device)).
- **A device already bound,** `bound` in `info`, has opened set-up to be given another network: because someone asked on it or from the app, or by itself, once it lost its network ([When set-up is open](#when-set-up-is-open)). The app asks the cloud for no challenge, and sends neither `configure` nor `register`: it offers the networks, then sends `finish`. The device refuses `register` with `bound`, and serves the rest.
  - **Who is at the other end:** anyone who reads the code on the device's screen. The session lets them do only what standing at the device lets them do: change its network and its settings, as its screen does. Nothing in it changes the device's home, its key or its server, and the device reaches its server over TLS, so that a network that someone else chose cannot pass for it (SEC-1).
  - **From the app** (since 2.3): the owner or a member asks the device to open set-up from its page ([the app API](../app/README.md#opening-set-up)), and then reads the code on its screen. The app goes on only with a session whose `info` gives that device's `id`, so that the network goes to the device that the person chose.
  - **A new network does not register the device again:** its registration does not depend on its network. Once the device reaches its server over the new one, the app sees it `connected` in its home ([`wifi-change.json`](examples/wifi-change.json)).
  - **A device bound to another home** shows `bound` too. The app tells it apart by `info`'s `id`, which none of the person's homes holds: that home removes the device, or it is reset (PROV-4).
- **What the person meets,** each told apart:

  | The person meets | The app sees |
  |---|---|
  | A wrong Wi-Fi password | `wrong_password`, in answer to `join` |
  | A device in another home | `bound` in `info`, for a device in none of the person's homes; or the cloud's `device_taken`, in answer to the registration |
  | An expired code | No device in set-up gives the code's discriminator in its `hello`; or `code`, once the device has drawn another code |
  | A busy device | `busy` |
  | An interruption | The session ends, before `finished` |

- **After an interruption,** the app first looks for the device in the home, by the `id` that `info` gave, if it kept it. Otherwise the person opens set-up again, on the device or, for a device already bound, from the app, if it has closed, and the app starts a new session with the code shown then. `info` and the home's devices say where things stood:
  - **joined, not registered:** the device is on its network, so the network is skipped, and its registration is a new one;
  - **registered, without `finish`:** the device may have reached its server since. It is then bound and in the home, and the app goes on to its name. Otherwise it is not bound yet, or held, if it asked before its registration reached the cloud ([Held for its home](../cloud/README.md#held-for-its-home)), and its registration again gets `200`, with the device that the cloud holds, which ends the hold. A `bound` error to `register` means that it was bound meanwhile;
  - **registered, its name not confirmed:** the device has, in the home, the name that its registration brought, which its page lets the people of the home change.

## The registration

A JWT ([RFC 7519](https://www.rfc-editor.org/rfc/rfc7519)), signed with ES256 by the device's key, which its TPM holds on the robot ([ADR-0010](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0010-device-identity.md)).

| Part | Content |
|---|---|
| Header | `alg`: `ES256`. `typ`: `device-registration+jwt`, so that it cannot pass for another JWT ([RFC 8725](https://www.rfc-editor.org/rfc/rfc8725), §3.11). `jwk`: the device's public key ([RFC 7517](https://www.rfc-editor.org/rfc/rfc7517)): `kty` `EC`, `crv` `P-256`, `x`, `y`. |
| `iss`, `sub` | The device's identifier |
| `aud` | The server's address, as `register` gave it |
| `nonce` | The challenge |
| `jti` | A random identifier, which nobody can guess, of at least 128 bits from a cryptographically secure generator, since a held device's way back rests on it; no side writes it to its logs. The device keeps it: its assertions name it, as `registration`, from the cloud link 3.17 ([Held for its home](../cloud/README.md#held-for-its-home)) |

- **No `iat` or `exp`.** Before it first connects, the device's clock may not be set. The challenge makes the registration fresh: the server issues it for one registration, and lets it expire.
- **What the server checks**, before it binds:
  1. `alg` is `ES256`, `typ` is `device-registration+jwt`, `jwk` is a P-256 key, and the signature verifies with it;
  2. `nonce` is a challenge it issued, unexpired and unused, to the member who sends the registration, which it then forgets;
  3. `aud` is its own address;
  4. `iss` equals `sub`, and no device has this key yet, unless it is already in the challenge's home: a device that lost its state registers again, and so learns its server again.

  How the cloud answers the app, and what else it refuses, such as a key or an identifier that another device holds, is [the app API's](../app/README.md#adding-a-device).
- **What it binds** into the home it issued the challenge for (SEC-3, SEC-6): the device's identifier, and its key with the key's thumbprint ([RFC 7638](https://www.rfc-editor.org/rfc/rfc7638)), which the device's assertions name as `kid` ([the cloud link](../cloud/README.md#tokens-from-the-server)).
- **The device learns that it is bound** when the token endpoint of `server` first accepts its assertion (`/device/token`, the cloud link 3.0). It keeps that, to work offline. An answer of `invalid_client` makes it unbound again: it then offers set-up (PROV-3). An answer of `authorization_pending` holds it, from the cloud link 3.17: its home did not bind this registration, so it serves no one, and says that it belongs to a home, until a person of that home sets it up again or confirms it ([Held for its home](../cloud/README.md#held-for-its-home)).

## Limits

The values below are part of the protocol, unlike the device's settings ([When set-up is open](#when-set-up-is-open)): the code of each side that depends on one names it and points to this section.

| What | Limit |
|---|---|
| A message | 8192 bytes |
| A fragment | The ATT MTU minus 3 bytes, and at most 512 |
| `ssid` | 1 to 32 bytes in UTF-8, without U+0000; `ssid_hex`, 2 to 64 hexadecimal digits (IEEE 802.11) |
| `password` | 1 to 128 characters. WPA2 Personal takes 8 to 63 characters, or 64 hexadecimal digits; WPA3 Personal, any length (NetworkManager's `psk`) |
| `languages` | 1 to 16 BCP 47 tags, each up to 35 characters |
| `time_zone` | Up to 64 characters |
| `challenge` | 16 to 128 base64url characters |
| `server` | Up to 2048 characters: `https://`, or `http://` to the device itself only, for development, as in the cloud link |
| `seq`, `reply_to` | 1 to 2<sup>53</sup> − 1 |
| An error's `message` | Up to 256 characters |
| `join_timeout` | 60 s at most: how long the device takes to answer `join`, from reading it, before it answers `network` ([Joining](#requests-and-answers)); it may take less, and it answers every other message of the app within this time too. The app waits longer than this for each answer ([How the app runs it](#how-the-app-runs-it)). Since 2.4; 2.0 to 2.3 named it without bounding it, and the robot's is 60 s, in `[modules.setup]` of ai-robot's `software/config/base.toml`. |
| `attempts` | 20 at most: the failed attempts after which set-up closes, counted in each window opened on request, and across all the windows that a device opened by itself until someone asks or a session ends in `finish` ([When set-up is open](#when-set-up-is-open)); a device may allow fewer. As Matter's nodes, which "SHALL exit commissioning mode after 20 failed commission attempts" ([connectedhomeip](https://github.com/project-chip/connectedhomeip/blob/5a205d1eaf707772f440f8c8019725aa6948360f/src/app/server/CommissioningWindowManager.cpp#L47-L48), read 2026-12-25). The app API's bound on the codes that its requests to open set-up let in counts on it ([Security and privacy](../app/README.md#security-and-privacy)). Since 2.5; 2.0 to 2.4 left it to the device, and the robot's is 20, in `[modules.setup]` of ai-robot's `software/config/base.toml`. |
