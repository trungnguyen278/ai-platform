# 0023 — A device that lost its data: its owner's choices back from the cloud, and a fallback reported

- **Status:** Accepted, 2026-12-19, by the coordinator after the review of #72, under the owner's delegation of technical choices. The decisions are technical.
- **Date:** 2026-12-18
- **Amends:** [ADR-0017](0017-update-channels.md)'s decision 5, where the owner's choices go with the device's registration: a registration again into the home that holds the device keeps them, and the cloud gives them back.

## Context

- **A robot can lose its data without changing hands.** [ai-robot's ADR-0025](https://github.com/trungnguyen278/ai-robot/blob/9fff19d8957bce76f1fcacdf2f0444093b97cdd0/docs/decisions/0025-power-loss.md) has a robot whose boots keep failing try the other slot, then recreate its data partition (decision 2). Its open question 3 lists what a recreation loses: "Wi-Fi profiles, pairings, the home's binding, the owner's settings, the update record and the logs"; the slots and the identity, its key in the TPM, stay. It leaves to this repository "what the cloud does when a robot bound to a home sets up again, and whether settings are kept in the cloud", and, in its follow-up, "how a fallback is reported in the update state".
- **The protocols take the device back already.** Set-up's registration binds a key that a device already holds when the device is in the challenge's home: "a device that lost its state registers again, and so learns its server again" ([set-up](../../protocols/setup/README.md#the-registration), check 4). The app API answers it `200` with the device, which keeps its name ([Adding a device](../../protocols/app/README.md#adding-a-device); [ADR-0012](0012-registering-devices.md); [ADR-0013](0013-setting-devices-up.md)). Another home gets `device_taken`, until the device's home removes it, or it is reset (PROV-4).
- **The owner's choices do not come back.** The channel and the automatic switch (the cloud link 3.9's `update.configure`), a cancelled version and an install asked that waits are in the robot's update record ([ai-robot ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), decision 8), on the data partition. ADR-0017's decision 5 has them go with the registration: a device that forgets its session, on `revoked` or `invalid_client`, starts its next registration from its defaults, so that its next owner follows no beta that they did not choose. A recreation forgets them too, with no change of hands: an owner who turned automatic updates off finds them on.
- **The cloud already holds what the device reported:** its `update`, from its `hello` and each `device.changed` ([the cloud link](../../protocols/cloud/README.md#updates), since 3.8), which the app reads.
- **A fallback leaves a release that had run.** In ADR-0025's decision 2, a committed release that fails `slot_after` boots in a row gives way to the other slot, on trial: "A fallback that becomes healthy commits itself, and marks the slot that failed bad. The robot records the release that it left as `rolled_back`". The cloud link's `rolled_back` reads "the new version did not start, and the device went back to the one before", written for a trial after an install.

## Decision

1. **The cloud gives the owner's choices back to a device that registers again into its home.**
   - **What:** at a registration that takes again a device that the home holds, with its identifier and its key (set-up's check 4), the cloud keeps the choices that the device last reported, before its new report replaces them: today `update`'s `channel` and `automatic`.
   - **How:** the cloud's `hello` gives them, in each new session, until the device reports its `update` after a `hello` that gave them. The device applies them as an `update.configure`, but for a choice that its owner made on it since the registration, which stands, and reports the outcome in a `device.changed`. A channel that it cannot follow leaves its default, as `update.configure`'s `unknown_channel` changes nothing.
   - **Before it:** a device that has just registered chooses no install by itself until its first session's `hello`, so that it never installs under the defaults that the choices replace. An update that the cloud requires installs as always.
   - **Why the cloud:** a recreation is no change of hands. The device proves, with its key, that it is the one in the home. Azure's Device Provisioning Service keeps a device's state when the device provisions again, by default: "Reprovision and migrate data: This policy is the default for new enrollment entries", where "Reprovision and reset to initial config" "is often used for a factory reset" ([Microsoft](https://learn.microsoft.com/en-us/azure/iot-dps/concepts-device-reprovision#reprovision-policies), updated 2025-11-03, read 2026-12-19). AWS IoT has a device that registers read its shadow first: "the message body contains the shadow document, which the device can use to initialize its state" ([AWS](https://docs.aws.amazon.com/iot/latest/developerguide/device-shadow-comms-device.html), read 2026-12-18).
   - **Not a shadow:** ADR-0017 refused choices that the cloud keeps and applies at each connection, since two places would hold them, with a rule to merge them. The device still holds its choices, and the cloud gives its last report back once, when the device has lost its own; what the owner set on the device since then stands, so nothing is merged.
   - **What does not come back:** a cancelled version and an install that waits, which the device does not report; its networks, which set-up gives it again, and its pairings. A device that changes hands still starts from the defaults: a device removed from its home registers as a new one (ADR-0017, decision 5), and a reset gives it a new key ([ADR-0015](0015-factory-reset.md)). A home handed over whole, with the app API's `:transfer`, keeps its devices and their registrations, and so their choices, as before; a device of that home that registers again gets them back, as in any home.
2. **A fallback is reported as `rolled_back`.** The device reports the release that it left as its last install, `failed` with `error` `rolled_back`, as after a trial that failed, and keeps it across its restarts as any failure; its next `hello` names the release that it went back to in `software`. `rolled_back` thus means that a version did not start, on trial after its install or later, after the device had committed it, and that the device went back to the one before.
   - **The same answer either way:** the release does not install again by itself, only a newer one (ADR-0014, decision 8), and its owner may still ask for it. The app says the same thing, and the cloud sees the failure (OPS-1).
   - **A fallback to a slot of the same version,** as the factory image puts in both, leaves no release, and reports nothing.
   - **After a recreation,** the record that held the failure is gone, and the device reports what it then knows: the cloud's `update` is the device's report, whole.
3. **Versions** ([ADR-0003](0003-compatibility.md)): the cloud link 3.12, a minor version. The cloud gives the choices only in a session of 3.12 or later, and drops them at the `hello` of a session below 3.12: a device that registers again while it speaks 3.11 starts from its defaults, and no choice comes back months later, at its first session of 3.12; `rolled_back`'s wider meaning asks nothing new of a cloud or an app, which show it as before. The app API does not change.

## Alternatives considered

| Alternative | Why not |
|---|---|
| The choices lost with the data, as the protocols have it now | An owner who turned automatic updates off would find them on, after a fault that changed no hands. Azure's default policy and AWS's shadows keep a device's state when it provisions again. |
| The app gives them back in set-up's `configure`, beside the home's languages and time zone | The app would relay what the cloud holds, and would need a version of its own: with an older app, the choices would be lost. The cloud knows the device at its registration, by its key; the app only by `info`'s `id`. |
| The cloud applies them at each connection, as AWS's shadows | ADR-0017's refused alternative: two places would hold them, each changed by someone, with a rule to merge them. |
| The robot keeps them out of its data partition, beside the slots' marks | That partition is written only when an install starts and at a commit, and each boot reads it (ai-robot ADR-0025, decisions 2 and 7): each change of a choice would write it. |
| The cloud sends an `update.configure` after its `hello` | Between the two, the device could choose an install by itself under its defaults. |
| A code of its own for a fallback, such as `fell_back` | The owner and the robot act on it as on `rolled_back`, and a cloud or an app that does not know it shows only a failure (REL-5), without "went back". |
| No report: the lower `software` alone | The owner would see the version go down without a cause, and the cloud would not see the failure (OPS-1). |

## Consequences

- Positive:
  - an owner's choices outlast a fault that the robot recovers from, and reach no other home;
  - only the cloud and the device change; no app needs a new version;
  - an owner and the cloud see a release that stopped starting, as they see one that never started.
- Negative / accepted trade-offs:
  - the cloud keeps, for each device that registered again, the choices to give back, until the device reports them or starts a session below 3.12;
  - a cancelled version comes back as `available`, and may install by itself, since the device does not report it;
  - a device of 3.11 still loses its choices.
- Follow-up, once accepted:
  - ADR-0017's `Amended by:` line, and its row;
  - the cloud link 3.12: the cloud's `hello` with the choices, the rule of its Updates on the owner's choices, `rolled_back`'s meaning, and an example of a device that registers again;
  - ai-cloud: keep the choices at a registration again, and give them in `hello`;
  - ai-robot: apply them, wait for the `hello` before its own installs, and report a fallback as decision 2 has it; its ADR-0025's open question 3 is answered here, which ai-robot marks in its own ADR.

## References

- ai-robot, at [a7d8c0d](https://github.com/trungnguyen278/ai-robot/tree/a7d8c0d), read 2026-12-18: [ADR-0025](https://github.com/trungnguyen278/ai-robot/blob/9fff19d8957bce76f1fcacdf2f0444093b97cdd0/docs/decisions/0025-power-loss.md), decision 2, open question 3 and the follow-up; [ADR-0014](https://github.com/trungnguyen278/ai-robot/blob/main/docs/decisions/0014-updates.md), decision 8.
- Microsoft, [IoT Hub Device reprovisioning concepts](https://learn.microsoft.com/en-us/azure/iot-dps/concepts-device-reprovision#reprovision-policies), Reprovision policies, updated 2025-11-03, read 2026-12-19.
- AWS, [Using shadows in devices](https://docs.aws.amazon.com/iot/latest/developerguide/device-shadow-comms-device.html), "Initializing the device on first connection to AWS IoT", read 2026-12-18.
- This repository: [set-up](../../protocols/setup/README.md#the-registration), [the app API](../../protocols/app/README.md#adding-a-device), [the cloud link](../../protocols/cloud/README.md#updates); ADR-0012, ADR-0013, ADR-0015, ADR-0017.
