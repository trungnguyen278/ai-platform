# Update channels — a device and the files it updates from

How a device learns what its update channel offers: a file for each channel, which names each release, its bundle's address, its size and its SHA-256, and from which version it installs. The robot reads it ([ai-robot ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), decision 7), and so does the cloud, to announce a release ([the cloud link](../cloud/README.md#update-notices)).
- **Its publisher** is the repository that releases the device's software: ai-robot's release workflow writes the robot's files, on GitHub Pages.
- **Its readers** are the device's updates (on the robot, the `updates` node) and ai-cloud.

Version **1.0**:
- It follows [ADR-0017](../../docs/decisions/0017-update-channels.md), and defines the format that ai-robot's ADR-0014 leaves to this repository, with a version of its own ([ADR-0003](../../docs/decisions/0003-compatibility.md)).
- It meets SEC-11 of the [requirements](../cloud/requirements.md): the device trusts the bundle, which RAUC verifies, and not the file ([Trusting an update](#trusting-an-update)).
- A file is JSON that every side can hold ([ADR-0014](../../docs/decisions/0014-json-every-side-can-hold.md)).
- [`schema.json`](schema.json) defines the file, in JSON Schema 2020-12, and [`examples/`](examples/) holds a stable and a beta channel's.
- [`vectors/choosing.json`](../../vectors/choosing.json) has the cases of [Choosing a release](#choosing-a-release), which a device and the cloud compute alike, and [`vectors/phasing.json`](../../vectors/phasing.json) a device's buckets ([Phased releases](#phased-releases)).

**Version notes:**
- **1.0** is the first: one file for each channel, its releases for each kind and model of device, the lowest version that each installs over, and the share of devices that each reaches first.

> **Implemented:** version 1.0 by the cloud, which reads the files to tell each device of its release ([ai-cloud#39](https://github.com/trungnguyen278/ai-cloud/pull/39)). Version 1.0 by the robot, which chooses a release from its channel's file as every side does ([ai-robot#60](https://github.com/trungnguyen278/ai-robot/pull/60)), reads that file over HTTPS ([ai-robot#115](https://github.com/trungnguyen278/ai-robot/pull/115)), downloads the release's bundle whole, checks it as [Trusting an update](#trusting-an-update) asks, and has RAUC install it ([ai-robot#116](https://github.com/trungnguyen278/ai-robot/pull/116), b02cfc2), though no real RAUC has installed a bundle for it yet. As shipped, it uses neither HTTPS nor RAUC: on a computer it simulates the files and the install, and on a Raspberry Pi it leaves updates out, until a publisher has an address and the robot's image brings RAUC.

## How it goes

```
publisher                    channel file               device                    cloud
releases 0.8.0: signs the
bundle, uploads it, and
lists it in stable.json ───> stable.json
                                  <──── reads it, every channel_check ─────────────────
                                                                          finds 0.8.0 for
                                                                          a robot on 0.6.3
                                                          <── update.notice 0.8.0 ──
                                  <──── reads it at once ──
                                        0.8.0 is offered ─>
                                                          reports available 0.8.0,
                                                          installs it as its owner
                                                          allows, in a safe state
```

A device reads its channel's file every `check_period`, and at once when the cloud announces a version that it does not know yet, or when its owner asks. It needs the cloud for none of this: a device that the cloud refuses still finds its update ([Update required](../cloud/README.md#update-required)).

## The channel file

```json
{"channel": "stable",
 "releases": [
   {"kind": "robot", "model": "concept-v0", "version": "0.8.0", "from": "0.6.0",
    "url": "https://github.com/trungnguyen278/ai-robot/releases/download/v0.8.0/robot-concept-v0-0.8.0.raucb",
    "size": 734003200, "sha256": "…64 hexadecimal digits…",
    "notes": "https://github.com/trungnguyen278/ai-robot/releases/tag/v0.8.0"},
   {"kind": "robot", "model": "concept-v0", "version": "0.6.3",
    "url": "https://github.com/trungnguyen278/ai-robot/releases/download/v0.6.3/robot-concept-v0-0.6.3.raucb",
    "size": 712507392, "sha256": "…", "notes": "https://github.com/trungnguyen278/ai-robot/releases/tag/v0.6.3"}]}
```

The file's fields (`$defs/channel_file`):

| Field | Meaning |
|---|---|
| `channel` | The channel that the file is, such as `stable` or `beta` |
| `releases` | Its releases, in any order, up to 128 |

A release's (`$defs/release`):

| Field | Meaning |
|---|---|
| `kind`, `model` | The devices it is for, as the cloud link's `hello` names them ([`hello`](../cloud/README.md#hello)) |
| `version` | Its version, SemVer 2.0.0's, as `software` in the `hello` once installed |
| `from` | The lowest software that it installs over. Absent, it installs over any. |
| `url` | Its bundle's address: `https`, in printable ASCII, up to 2,048 characters |
| `size` | Its bundle's size, in bytes |
| `sha256` | Its bundle's SHA-256, in lower-case hexadecimal |
| `notes` | Its release notes, for people: an `https` address, as Home Assistant's `release_url` |
| `rollout_percent` | Its phase: the share of devices, in percent, that install it by themselves. Absent, 100 ([Phased releases](#phased-releases)). |

- **One file for each channel,** for every kind and model that the publisher releases, as Home Assistant's `stable.json` and `beta.json` give each board's version ([its version file](https://version.home-assistant.io/stable.json), read 2026-12-01).
- **A release for each version that a device may need:** the newest, and each stepping stone that a device below its `from` installs first. A bundle can need a newer installer than an older version has: RAUC's older versions "report an error during installation" of a bundle that uses a new feature ([RAUC](https://rauc.readthedocs.io/en/latest/basic.html), read 2026-12-02). Home Assistant names such stepping stones in `hassos-upgrade`, one for each major version, and its supervisor installs the last of the major version that it runs before the next ([`updater.py`](https://github.com/home-assistant/supervisor/blob/main/supervisor/updater.py), `version_hassos`, read 2026-12-02); `from` says the same of any release.
- **The file is the release's gate:** a release reaches devices once it is listed, and only its phase, in the file too, holds back the installs that devices start by themselves ([Phased releases](#phased-releases)). The publisher lists only releases whose bundles a maintainer approved and signed (ai-robot ADR-0014).
- **Up to 4 MiB,** the bound itself included: the widest file that `schema.json` allows, 128 releases with every string at its longest and each of its characters escaped in 6 bytes, takes 3.33 MiB, which leaves room for the publisher's spaces and line breaks. TUF's reference client bounds the metadata that lists its targets alike, at 5,000,000 bytes (`targets_max_length`, [python-tuf](https://github.com/theupdateframework/python-tuf/blob/develop/tuf/ngclient/config.py), read 2026-12-02).

## Choosing a release

Of the file's releases, a device is offered the one that it would install next:
1. those for its `kind` and its `model`, compared as written;
2. whose `version` is above its software, by SemVer's precedence ([SemVer](https://semver.org/spec/v2.0.0.html), §11), as the cloud orders versions ([Update required](../cloud/README.md#update-required));
3. whose `from`, if any, its software is at or above;
4. the highest of them, and of those of the same precedence, the first listed.

None, when no release passes. A software that SemVer cannot read is below every version, as the cloud takes it, so that only a release without `from` installs over it. A file whose `channel` is not the one that the device asked for offers nothing. The device reports the version offered as `available` on the cloud link ([Updates](../cloud/README.md#updates)), and the cloud chooses alike to announce it ([Update notices](../cloud/README.md#update-notices)). [`vectors/choosing.json`](../../vectors/choosing.json) has the cases. The device installs by itself only a release whose phase takes it in ([Phased releases](#phased-releases)).

Mender's server offers a device a release by its `device_type` and the artifact that it runs ([`devices_v1.yaml`](https://github.com/mendersoftware/mender-server/blob/main/backend/docs/api/deployments/devices_v1.yaml), `deployments/next`, read 2026-12-02), and Omaha's by the version that the client runs ([Omaha](https://github.com/google/omaha/blob/main/doc/ServerProtocolV3.md), `updatecheck`, read 2026-12-02). Here the device chooses from a file that every device of the channel reads, as Home Assistant's do.

## Phased releases

A release can reach a share of the devices first, as Ubuntu phases its updates: each machine draws a number from a seed of "the package source name, the version number, and /etc/machine-id", and holds the version back when the number is above the update's `Phased-Update-Percentage` ([apt_preferences(5)](https://manpages.ubuntu.com/manpages/noble/man5/apt_preferences.5.html), read 2026-12-02). Each device decides alone, and "no identifying information is sent to the server" ([Ubuntu Server](https://ubuntu.com/server/docs/explanation/software/about-apt-upgrade-and-phased-updates/), read 2026-12-02), so a file that every device reads can carry it.

- **`rollout_percent`,** 0 to 100, is the release's phase; absent, it is 100.
- **A device's bucket** for a release is the first 4 bytes of the SHA-256 ([FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final)) of the UTF-8 text `<identifier>:<version>`, read as an unsigned big-endian integer, modulo 100:
  - `<identifier>` is the device's identifier, the UUID that it made itself, as the cloud link's tokens carry it in `sub` ([Tokens from the server](../cloud/README.md#tokens-from-the-server)), in lower case: a UUID's text may write its letters "all uppercase, all lowercase, or mixed case" ([RFC 9562](https://www.rfc-editor.org/rfc/rfc9562#section-4), §4, read 2026-12-02), and the cloud compares identifiers whatever their case ([ADR-0012](../../docs/decisions/0012-registering-devices.md));
  - `<version>` is the release's `version`: the string's value, as JSON reads it, unchanged, build metadata included;
  - `:` is the colon, U+003A.
- **The phase takes the device in** when its bucket is below `rollout_percent`: none at 0, all at 100. The version seeds the bucket, as Ubuntu's, so that each release takes other devices first. [`vectors/phasing.json`](../../vectors/phasing.json) has buckets at the edges: 0, 99, an identifier in upper case, a version with build metadata, and a first byte above `0x7f`, which a signed 32-bit integer would read as negative.
- **What the phase holds back:** only the installs that the device starts by itself. It still reports the version offered as `available`, which its owner can install from the app, as Firefox's update server lets a person's own check skip the die that it rolls for the others ([`AUS.py`](https://github.com/mozilla-releng/balrog/blob/main/src/auslib/AUS.py), read 2026-12-02); the cloud chooses `available` alike, without the phase ([Update notices](../cloud/README.md#update-notices)). An update that the cloud requires installs whatever its phase, and even after its owner cancelled it ([Update required](../cloud/README.md#update-required)), as Ubuntu does not phase its security updates ([Ubuntu Server](https://ubuntu.com/server/docs/explanation/software/about-apt-upgrade-and-phased-updates/)).
- **What the device installs by itself:** of the releases that [Choosing a release](#choosing-a-release) would pass, those whose phase takes it in, the highest. A release whose phase leaves the device out thus leaves it the one below, if that one is above its software, as apt keeps the older candidate of a version that it holds back ([apt_preferences(5)](https://manpages.ubuntu.com/manpages/noble/man5/apt_preferences.5.html)). After its owner cancelled an install, only a version above that one, but for an update that the cloud requires ([Update requests](../cloud/README.md#update-requests)). A device that holds its channel or its automatic switch only as its default installs nothing by itself until it has read a cloud's `hello`, or a time that its own configuration sets has passed ([A device that lost its data](../cloud/README.md#a-device-that-lost-its-data)).
- **Raising `rollout_percent` only adds devices:** a bucket below the old phase is below the new. Ubuntu starts at 10%, and adds 10 points every 6 hours while no regression shows ([phased updates](https://ubuntu.com/project/docs/how-ubuntu-is-made/concepts/phased-updates/), read 2026-12-02); here the publisher raises it, by publishing the file again.
- **A halt is 0,** as Ubuntu sets the phase to zero on a regression ([Archive Admin](https://ubuntu.com/project/docs/maintainers/AA/aa-phasing-sru-updates/), read 2026-12-02). It reaches a device when the device reads the file next: GitHub Pages' answers may be cached for 600 s (`Cache-Control: max-age=600`, seen 2026-12-02), and a device reads the file again just before it starts an install that it chose by itself, so that a halt reaches the devices that wait for their charger ([Reading the file](#reading-the-file)). A halt stops only those installs: the release stays `available`, the cloud's notices still name it, and owners can still install it from the app. To withdraw it from them too, the publisher removes its entry, and the file then offers the release below it, if any. An install that an owner asked for and that still waits then does not start: the device reads the file before it starts it ([Reading the file](#reading-the-file)).
- **A recall is a new release:** a device that has installed a version keeps it, and a release above it reverts the change, as Ubuntu's response to a regression is "to revert instead" ([SRU processes](https://ubuntu.com/project/docs/SRU/explanation/standard-processes/), read 2026-12-02).

## Trusting an update

The device trusts the bundle, not the file (SEC-11; ai-robot ADR-0014). Before it installs a release, it checks:
- **The bundle's signature,** against the keyring on the device. RAUC makes signing a bundle mandatory, and verifies "the signer certificate … against the keyring(s) already stored on the system" before installing ([RAUC](https://rauc.readthedocs.io/en/latest/advanced.html), Security, read 2026-12-02).
- **That the bundle is for the device:** its own compatible string, which "must match the RAUC compatible string of the system" ([RAUC reference](https://rauc.readthedocs.io/en/latest/reference.html), read 2026-12-02), as Mender's `device_types_compatible` and SWUpdate's `hardware-compatibility` ([SWUpdate](https://sbabic.github.io/swupdate/sw-description.html), read 2026-12-02). The file's `kind` and `model` choose a release; the bundle's own name decides.
- **That its version is above the software that it runs,** read from the bundle's signed manifest, not from the file, unless its owner chooses an older one on the device (SEC-11). RAUC "will reject" a bundle older than `min-bundle-version`, and leaves other checks of `version` to the system ([RAUC reference](https://rauc.readthedocs.io/en/latest/reference.html)); SWUpdate's `install-if-higher` does the same.
- **That its version is the release's:** the bundle's version, from its signed manifest, equals the release's `version` by SemVer's precedence, so that the device installs the version that its owner saw, and a release's address that leads to another version's bundle, by mistake or by design, installs nothing. Its model needs no check of its own: the release is for the device's model, and the bundle's compatible string is the device's.
- **Its size and SHA-256,** when it downloads the whole bundle before installing it, as the robot does ([ai-robot ADR-0029](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0029-download-then-install.md), decision 1), and as Omaha's `hash_sha256` and hawkBit's `sha256` let a client ([hawkBit](https://github.com/eclipse-hawkbit/hawkbit/blob/master/hawkbit-ddi/hawkbit-ddi-api/src/main/java/org/eclipse/hawkbit/ddi/json/model/DdiArtifact.java), read 2026-12-02). A device that streams it instead, as RAUC can stream a bundle in the verity format, relies on the signature, which covers its payload; it stops a download that passes `size`.

A bundle that fails a check is not installed, and the device reports `invalid_update` ([Updates](../cloud/README.md#updates)).

**What the file is not trusted for.** It comes over TLS, from the publisher's host, and is not signed, as Home Assistant's version file, hawkBit's deployments, Mender's and Omaha's answers over TLS are not: Omaha's own client signs them with CUP, or relies on TLS ([Omaha](https://github.com/google/omaha/blob/main/doc/ServerProtocolV3.md)). Whoever controls the host, or the address in a device's configuration, can therefore:
- **withhold a release,** by serving an older file, which TUF calls a freeze attack ([TUF](https://theupdateframework.github.io/specification/latest/), §1.5.2, read 2026-12-02). The cloud's lowest bounds it for a device that connects: refused, the device shows that it needs an update ([Update required](../cloud/README.md#update-required));
- **offer any release that passes the checks above:** a signed bundle for the device, newer than it runs, under that bundle's own version, such as a beta one to a device on `stable`. The signing key bounds it: only a release that a maintainer approved can use it (ai-robot ADR-0014).

- **set what every owner sees:** the version that each device reports as `available`, which the app offers to install, and the address of its release notes, which the app opens. Nothing verifies them before the device fetches the bundle: the install of a version that no signed bundle carries ends in `invalid_update`, and the app opens the notes in the browser, whose address bar shows their site ([the app API](../app/README.md#reading-a-homes-devices)). [ADR-0017](../../docs/decisions/0017-update-channels.md), decision 3, amends ADR-0016's "verified update" so.

It cannot make a device install a bundle that is unsigned, for another device, older than it runs, or of another version than the release names. A signed file with an expiry would stop the freeze, but its signer must re-sign it before each expiry: TUF's timestamp key "must be kept online" ([TUF](https://theupdateframework.github.io/specification/latest/), §2.1.4), while ai-robot's signing key is used only by an approved release ([ADR-0017](../../docs/decisions/0017-update-channels.md), Alternatives).

## Reading the file

- **Over HTTPS,** with the host's certificate verified (SEC-1, SEC-11), following redirects to `https` addresses only.
- **The address names the major version,** as the cloud link's path does: `…/v1/stable.json` ([Versions](#versions)). The device's configuration holds its channels' addresses, so that another host can serve them with no change to its software (ai-robot ADR-0014), as Home Assistant's supervisor makes its address from the channel's name.
- **A conditional request:** the device sends the `ETag` of the copy it holds in `If-None-Match`, and keeps that copy on a `304` ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §13.1.2). GitHub Pages sends an `ETag` and `Cache-Control: max-age=600` (seen 2026-12-02).
- **A file that it refuses** — larger than 4 MiB, not JSON that every side can hold, failing `schema.json`, or of another channel — changes nothing: the device keeps what it knew, and reads again at its next check. It ignores fields that it does not know (REL-5), as an Omaha client "MUST be able to tolerate unexpected elements".
- **When the cloud announces a version** that the file it gets does not list yet, a cache may hold an older copy. The device reads once more when that copy goes stale, by its `Cache-Control` and `Age` ([RFC 9111](https://www.rfc-editor.org/rfc/rfc9111), §4.2), and otherwise waits for its next check.
- **Before an install starts,** but one that the cloud requires, the device reads the file of the channel that it follows again, as at a check. An install that it chose by itself starts only if the release still passes, its phase included, so that a halt reaches the devices that wait for their charger ([Phased releases](#phased-releases)); one that its owner asked for, only if the release still passes, whatever its phase, so that a withdrawal, or a `from` raised above the device's software, reaches it too. Otherwise the device drops the install. A read that fails changes nothing, as at a check, and an install that the cloud requires does not wait for the read.
- **Nothing of the device or its owner** goes in the request: a `GET`, with no identifier and no cookie, which tells the host only the device's address.

## Changing channel

The owner moves a device to another channel on the device or from the app ([the cloud link](../cloud/README.md#update-requests)). The device reads the new channel's file at once and chooses from it as above, so it never downgrades (SEC-11): from `beta` back to `stable`, it keeps its beta version until `stable` offers one above it, as a managed Chromebook moved to a more stable channel "will update when your new, more stable software version matches the version that's already installed" ([Chromebook Help](https://support.google.com/chromebook/answer/1086915), read 2026-12-22; on any other Chromebook, the switch itself "will delete everything from your Chromebook"), and as Home Assistant's and Sonos's betas leave ([ADR-0016](../../docs/decisions/0016-device-updates.md), decision 9).

## Versions

- **A minor version** adds only what a reader may ignore, such as a field ([ADR-0003](../../docs/decisions/0003-compatibility.md)), and bounds it, so that its widest file still holds within 4 MiB.
- **A major version** is served at an address of its own, `…/v2/…`, beside the one before, for as long as devices that read it are supported. A reader of `v1` never reads `v2`.

## Settings

The values below are starting points, not part of the protocol: each reader sets its own in its configuration.

| Setting | Side | Starting point | Meaning |
|---|---|---|---|
| `check_period` | device | 1 day, as ai-robot ADR-0014 has it | How often the device reads its channel's file |
| `channel_check` | cloud | 600 s, GitHub Pages' `max-age` | How often the cloud reads the channel files it announces from |

## Changing the protocol

As every protocol here: an ADR first, then this README, `schema.json`, the examples, `vectors/choosing.json` and `vectors/phasing.json` ([CONTRIBUTING.md](../../CONTRIBUTING.md)).

## References

- [ADR-0017](../../docs/decisions/0017-update-channels.md) compares the formats; [ai-robot ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), the robot's updates.
- Read 2026-12-01 and 2026-12-02: Home Assistant's [version file](https://version.home-assistant.io/stable.json) and [supervisor](https://github.com/home-assistant/supervisor/blob/main/supervisor/updater.py); RAUC's [basics](https://rauc.readthedocs.io/en/latest/basic.html), [reference](https://rauc.readthedocs.io/en/latest/reference.html) and [advanced topics](https://rauc.readthedocs.io/en/latest/advanced.html); Mender's [device deployments API](https://github.com/mendersoftware/mender-server/blob/main/backend/docs/api/deployments/devices_v1.yaml); SWUpdate's [sw-description](https://sbabic.github.io/swupdate/sw-description.html); hawkBit's [DDI model](https://github.com/eclipse-hawkbit/hawkbit/tree/master/hawkbit-ddi/hawkbit-ddi-api/src/main/java/org/eclipse/hawkbit/ddi/json/model); [Omaha's protocol, version 3](https://github.com/google/omaha/blob/main/doc/ServerProtocolV3.md); [TUF](https://theupdateframework.github.io/specification/latest/); [Chromebook Help](https://support.google.com/chromebook/answer/1086915).
- Phased releases, read 2026-12-02: Ubuntu's [apt_preferences(5)](https://manpages.ubuntu.com/manpages/noble/man5/apt_preferences.5.html), [phased updates](https://ubuntu.com/project/docs/how-ubuntu-is-made/concepts/phased-updates/), [apt and phased updates](https://ubuntu.com/server/docs/explanation/software/about-apt-upgrade-and-phased-updates/), [SRU processes](https://ubuntu.com/project/docs/SRU/explanation/standard-processes/) and [phasing by Archive Admins](https://ubuntu.com/project/docs/maintainers/AA/aa-phasing-sru-updates/); Firefox's update server, [`AUS.py`](https://github.com/mozilla-releng/balrog/blob/main/src/auslib/AUS.py).
- IETF: [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110) (HTTP), [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111) (HTTP caching), [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562#section-4) (UUIDs); NIST's [FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) (SHA-256); [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html).
