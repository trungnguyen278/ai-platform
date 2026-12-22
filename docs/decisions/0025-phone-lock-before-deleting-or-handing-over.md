# 0025 — The phone's own lock before deleting the account or a home, and handing a home over

- **Status:** Accepted, 2026-12-22, by the coordinator, under the owner's delegation of technical choices.
- **Date:** 2026-12-22
- **Amends:**
  - [ADR-0024](0024-changing-how-one-signs-in.md), decision 8: the app asks the phone's own lock right before it deletes the account or a home, or hands a home over, too, which its Consequences had left to the fresh sign-in alone;
  - [ADR-0008](0008-sign-in.md), decision 4: deleting the account in the app takes the phone's own lock, besides the fresh sign-in;
  - [ADR-0009](0009-people-in-a-home.md), decisions 6 and 7: handing a home over, and deleting it, take the phone's own lock in the app, besides the fresh sign-in.

## Context

- **ADR-0024, decision 8:** the app asks the phone's own lock, its biometrics or its passcode, with the system's own prompt, right before it links or removes an identity. A phone with no lock asks nothing more, and nothing changes on the wire. Its Consequences accepted that "deleting the account or a home, and handing a home over, still rest on the fresh sign-in alone", and the dev log of 2026-12-22 left open whether the lock should guard them too.
- **The app API 1.16** ([README](../../protocols/app/README.md)) asks a fresh sign-in, an ID token at most `recent_sign_in` old (300 s), for these three: `POST /app/v1/account:delete`, `POST /app/v1/homes/{home_id}:delete` and `POST /app/v1/homes/{home_id}:transfer`. ADR-0009 gave the reason: "A phone left unlocked must not be enough to destroy or give away a home".
- **What a fresh sign-in proves on a phone:** on Android, Credential Manager's sheet "supports Automatic Sign-In", so whoever holds an unlocked phone gets a fresh ID token with one tap or none (ADR-0024's Context, from [Google](https://developer.android.com/identity/sign-in/credential-manager-siwg), read 2026-12-22).
- **What the phones guard with their own lock,** besides changes to the account, read 2026-12-22:
  - Apple's Stolen Device Protection asks Face ID or Touch ID, away from familiar locations and with no passcode fallback, to "Erase all content and settings" and to "Set up or transfer an eSIM" ([Apple](https://support.apple.com/en-us/120340), published 2026-12-01).
  - Android's Identity Check asks biometrics, outside the places that the person trusts, to "Run a factory reset" and to "Add or remove a Google Account" ([Google](https://support.google.com/android/answer/15146908)).
  - So both guard the erasing of what the phone holds, as deleting an account or a home erases what the cloud holds for it. An app asks the same lock with the calls that ADR-0024's Context names: Apple's `LAPolicy.deviceOwnerAuthentication`, and Android's `BiometricPrompt` allowing `BIOMETRIC_STRONG` and `DEVICE_CREDENTIAL`.
- **No app has been released.** ai-app's client already makes the three calls (`src/shared/cloud/client.ts`, at da87ac9).

## Decision

The app asks the phone's own lock, its biometrics or its passcode, right before it deletes the account, deletes a home, or hands a home over, as it does before it links or removes an identity (ADR-0024, decision 8): with the system's own prompt, and no further unless the person passes it. A phone with no lock asks nothing more, and the fresh sign-in still stands. Nothing changes on the wire: the cloud cannot check the lock, so it is the app's duty, which the app API 1.16 states.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The fresh sign-in alone, as ADR-0024 left them | On Android, an unlocked phone gives a fresh ID token with one tap or none: whoever holds it deletes the owner's account or home, or gives the home to another person in it, the very case of ADR-0024's decision 8. |
| A delay before deleting, with a way back, as Tuya's 7 days | ADR-0024 weighed it, and did not take it: eero, Ring and ChatGPT delete with no way back, and a delay needs a state of its own. It would not guard a handover either, which takes effect at once (ADR-0009, decision 6). |
| Biometrics alone, with no passcode | As in ADR-0024: they guard against a thief who has seen the passcode, ours against a phone left unlocked. A phone without biometrics could never delete its account in the app, which the stores ask (ADR-0008, decision 4). |
| The lock before every change, leaving a home and removing a person or a device too | Each takes away what one person or one device holds in the home, which no invitation or set-up brings back. But none asks a fresh sign-in, and the app warns before a person goes: the lock goes where the fresh sign-in already goes. |

## Consequences

- Positive:
  - whoever holds an unlocked phone can no longer delete the account or a home, or hand a home over, without its lock;
  - in the app, every call that takes a fresh sign-in takes the phone's own lock too: one rule, not two.
- Negative / accepted trade-offs:
  - one prompt more before each of the three;
  - on a phone with no lock, they still rest on the fresh sign-in alone;
  - whoever holds the owner's or an admin's unlocked phone can still remove the home's people and devices, and with them what they hold there, with neither a fresh sign-in nor the lock, as before;
  - the lock is the app's alone: an app changed to skip it, the cloud's page on the web to delete an account, and calls made outside the app pass with the fresh sign-in, which the cloud still checks.
- Follow-up:
  - **ai-platform:** the app API's README says it where it describes the three calls, in 1.16.
  - **ai-app:** the phone's own lock right before deleting the account or a home, and handing a home over, as before a link or a removal, and nothing more on a phone with no lock.
  - **ai-cloud:** nothing.

## References

- [ADR-0024](0024-changing-how-one-signs-in.md), decision 8, its Context and its Consequences; [ADR-0008](0008-sign-in.md), decision 4; [ADR-0009](0009-people-in-a-home.md), decisions 6 and 7.
- Apple: [Stolen Device Protection](https://support.apple.com/en-us/120340), published 2026-12-01, read 2026-12-22.
- Google: [Identity Check](https://support.google.com/android/answer/15146908), read 2026-12-22.
