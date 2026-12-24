# 0028 — A home without admins: one owner, and members who manage its devices

- **Status:** Accepted, 2026-12-24. Decision 1 is the owner's, of 2026-12-24. The coordinator accepted the rest, after the review of #91, under the owner's delegation of technical choices, and settled decision 2 as SmartThings and Alexa have it.
- **Date:** 2026-12-24
- **Supersedes:** [ADR-0005](0005-homes.md)'s admins, in decisions 1 and 2, and [ADR-0009](0009-people-in-a-home.md)'s, in decisions 2, 3, 4 and 6: a home's people are one owner, members and profiles; the members manage the home's devices; and handing a home over makes the old owner a member. The rest of both stays.
- **Amends:** [ADR-0012](0012-registering-devices.md), decisions 1, 5 and 6; [ADR-0013](0013-setting-devices-up.md), decisions 1, 3 and 8; [ADR-0017](0017-update-channels.md), decision 5; [ADR-0026](0026-voice-conversations-across-the-sides.md), decision 5; and [ADR-0027](0027-drop-in.md), decisions 1.2, 1.3, 2 and 7.2: what each gives the owner, or the owner and the admins, over a device is the owner's and the members', and the records of other people's Drop Ins stay the owner's alone. In the other repositories, which mark their own: [ai-cloud ADR-0020](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0020-drop-in.md), decision 7, and [ai-cloud ADR-0022](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0022-drop-in-records.md), decision 2, on who turns Drop In on and off and reads its records; and [ai-app ADR-0010](https://github.com/trungnguyen278/ai-app/blob/main/docs/decisions/0010-drop-in-setting-and-the-phone-lock.md), decision 2, on who changes a device's Drop In setting.
- **Revised:** 2026-12-25, after the review of #99: the Amends line also names [ai-cloud ADR-0010](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0010-device-registrations.md), decision 1, and [ai-cloud ADR-0015](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0015-update-notices-and-requests.md), decision 6, on who gets a challenge to register a device and who asks a device for its updates, which ai-cloud#80 marked as amended by this ADR.

## Context

- **What is built:** [ADR-0005](0005-homes.md) gave a home one owner, any number of admins and members, and profiles, and [ADR-0009](0009-people-in-a-home.md) said what each may do, from Tuya's table. An admin changes the home, adds, renames and removes devices, invites people, adds profiles, and renames or removes members and profiles. The app API 1.11 and 1.17 added a device's updates, turning its Drop In off, and reading and ending anyone's Drop Ins. ai-cloud and ai-app build the roles (the app API's Implemented line, at ca8ac50).
- **The owner's decision, of 2026-12-24,** taken while reviewing a preview of the platform's web pages: the people of a home need no administration. An admin is the project's operator, on the admin page ([ADR-0022](0022-hostnames.md)), and not a person of a home.
- **No app has been released,** so removing a role breaks no app in anyone's hands, and may stay a minor version of the app API ([ADR-0003](0003-compatibility.md), decision 5, revised on 2026-12-22; [the app API](../../protocols/app/README.md#changing-the-protocol)).
- **Smart home products,** read 2026-12-24, beside those that ADR-0009 read on 2026-11-03. The actions compared are adding and removing devices, changing their settings, installing their updates, turning a call or Drop In off, inviting and removing people, and handing a home over or deleting it:

| Product | What a person of the home who is not its owner does | What the owner keeps, or gives a person |
|---|---|---|
| SmartThings | Members "can control and manage any of the connected devices in that location". | "Only the owner of the location can remove members." No level for each member. |
| Alexa | A member added in the Alexa app can "Manage your Echo device, smart home devices, and shared Alexa features". | Not found in the pages read. |
| Apple Home | Residents add and remove accessories only with "Add and Edit Accessories", which the owner turns on for a person, "to allow users to add and remove accessories, scenes, automations, and other users". | The permission. Some devices: "You can only add these devices if you're the owner of the home". |
| Google Home | A member "Can't add, remove, or share devices" and "Can't add, manage, or remove people". | No owner: every admin manages, and may turn on a member's "Settings" to "manage all device controls ... and all device settings". |
| Ring | A shared user has the level that the owner gives them, Limited, Standard or Advanced, on the devices chosen in the invitation. | The account and its subscriptions, deleting recordings, and deleting the location. |
| Tuya, Smart Life | A common member: "Restrictions: Can't add/remove devices or edit smart scenes." An administrator "Can manage devices, smart scenes, rooms, and common members within the home." | The owner "can set up administrators and custom members". |
| Philips Hue | One of four levels: Lighting, Security basic, Security advanced, and Admin. | The levels. |
| eero | An admin, up to 10, can "Add or remove eero devices from the network (except the gateway eero)". | Inviting and removing admins, transferring the network, and deleting it. |
| Xiaomi Home | No roles in a home: a device is shared one at a time, with "viewing permissions and permissions to control basic functions". | "You remain the sole device owner". |

- **Three models, then:**
  1. **The members manage the devices, and the owner keeps the people and the home:** SmartThings, and Alexa as far as its pages show (2 of 9).
  2. **A member manages nothing, unless the owner, or an admin, gives them a tier or a permission that does:** Google Home, Apple Home, Ring, Tuya, Philips Hue and eero (6 of 9).
  3. **Devices shared one at a time, with no roles:** Xiaomi Home (1 of 9).
  - **None has the owner alone managing devices, with no way to hand that on.** Which of these lets a member install an update was found in none of the nine.

## Decision

1. **A home's people are one owner and members** (the owner's): no admins. Profiles stay, as people without an account and without a role ([ADR-0009](0009-people-in-a-home.md), decision 4).
2. **The members manage the home's devices, and the owner alone keeps its people and the home itself** (model 1, as SmartThings and Alexa have it):
   1. **The owner and the members** add devices, rename and remove them, ask them for their updates and change their automatic updates and their channel, and turn their Drop In on and off. Each also uses the devices, drops in on one whose Drop In is on, reads and ends their own Drop Ins, and renames themself, and a member leaves, as ADR-0009 had it.
   2. **The owner alone** changes the home, its name, time zone and languages; invites people and sees and revokes the open invitations; adds profiles; renames and removes the other people and the profiles; and hands the home over and deletes it.
   3. **Drop In's rights, by one rule: a right over a device goes to the members, and a right over other people's data stays with the owner** ([ADR-0027](0027-drop-in.md)). Turning a device's Drop In on and off is a right over the device, and goes to the members. Reading other people's records, and deleting any record, stay with the owner: they are other people's data, and the home's audit trail (ADR-0027, decision 7.2). Ending someone else's Drop In by its id stays with the owner as well: the id is found only in the records, and the answer to `:end` is the record, which a member reads only of their own Drop Ins (SEC-6). A member still ends any Drop In into a device, by turning that device's Drop In off, which ends the one under way (ADR-0027, decision 1.3), as anyone at the device does with a touch.
   4. **The phone's own lock stays where it is:** before a home is handed over or deleted, the owner's ([ADR-0025](0025-phone-lock-before-deleting-or-handing-over.md)), and right before a device's Drop In is turned on, by whoever turns it on (ADR-0027, decision 1.2).
3. **Handing a home over makes the old owner a member,** who can then leave, where ADR-0009's decision 6 made them an admin. It revokes the home's open invitations, which only the old owner could make: ADR-0009 revokes the invitations of a person removed or demoted (decision 3), so that nobody keeps a way to let someone in.
4. **No request changes a role:** a person's change takes their name alone, and only handing the home over makes an owner. The app API's `role` stays a string that the app reads as `member` when it does not know it ([What each role may do](../../protocols/app/README.md#what-each-role-may-do)), so that a later version could add a role, or a permission that the owner gives a person, as Apple Home's, without breaking an app.
5. **Today's admins become members,** who keep the rights over the devices and lose those over people, and the invitations that they made are revoked, as demoting an admin did. The cloud does it once, when it takes the app API 1.18.
6. **Versions:** the app API 1.18, a minor version, whose note says what breaks for an app of 1.17, as 1.14's and 1.16's do. Set-up and the cloud link change nothing on the wire, since who asks is the app API's, and a device never knows it: their text names the owner and the members, with no new version.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Model 2: members who manage nothing, beside a tier or a permission that manages, as Google Home, Apple Home, Ring, Tuya, Philips Hue and eero have it (6 of 9) | A tier that manages is an admin by another name, which decision 1 removes. A permission alone, as Apple's, leaves the owner alone managing a home where they give it to nobody, as in the next alternative. Decision 4 leaves room for a permission that takes a member's rights away, as an optional field that an app which does not know it ignores. |
| The owner alone manages everything, which none of the nine products does | While the owner is away, nobody adds a device, installs an update or turns a Drop In off from the app, and the members of a home lose what model 1 gives them on SmartThings. |
| Model 3: devices shared one at a time, with no roles, as Xiaomi Home has it (1 of 9) | A device belongs to its home ([ADR-0005](0005-homes.md)), and its people come with the home ([ADR-0009](0009-people-in-a-home.md)). |
| Keep the admins, as ADR-0009, Tuya and Home Assistant have them | The owner's decision: the people of a home need no administration. |
| Equal admins with no owner, as Google Home | ADR-0005 chose one owner, which this keeps. |
| The owner alone turns a device's Drop In on, as [ADR-0026](0026-voice-conversations-across-the-sides.md)'s decision 5 has it, and ADR-0027's decision 1.2 after it | It is a right over a device, which model 1 gives the members. ADR-0026 turned down "The owner or an admin turns a device's Drop In on", since "Neither adding nor removing a device lets anyone hear a home; Drop In does": but once it is on, every person of the home with an account may drop in anyway (ADR-0027, decision 1.1), and what guards the room is not who turns it on: the device's own `privacy` class, which the cloud cannot change (SEC-9), the service's switch, the phone's own lock right before it is turned on, the chime and the sign. ADR-0026 also turned down "A safety class of Drop In's own", partly since "the owner alone turning the setting on" kept the people of the home out; that rejection stands on its other grounds, a compromised cloud and SEC-8, and the people at the device keep the `privacy` class, the device's own Drop In setting, turned off there, and the mute (Consequences). |
| A member reads the home's records, or ends anyone's Drop In by its id | The records are other people's data, and the home's audit trail (ADR-0027, decision 7.2): a member reads their own (SEC-6). Turning the device's Drop In off ends a Drop In under way without them. |
| A member changes the home's name, time zone and languages | The home itself stays the owner's, with its people, in model 1. A device's settings are the members' to change. |
| Keep `admin` in the protocol, with no app offering it | Every side would still build, test and migrate a role that nobody can reach. Before an app is released, removing it costs a minor version. |
| The app API 2.0, at `/app/v2/` | Until an app is released, a break may stay minor (ADR-0003, decision 5): the cloud would serve two majors to no app. |
| Keep the home's open invitations at a handover | Only the old owner made them, who may no longer invite, and ADR-0009 revokes a demoted person's. The new owner makes another in one step. |
| Refuse, with `400`, a person's change that names `role` | The cloud ignores a field that it does not know, as the app API has it, and an app of 1.18 sends none. |

## Consequences

- Positive:
  - **The home goes on while its owner is away:** a member adds, updates and removes its devices, and turns a Drop In off from the app, as on SmartThings;
  - **fewer sessions can change who is in a home,** or hand it over or delete it: what [ADR-0025](0025-phone-lock-before-deleting-or-handing-over.md) accepts of an owner's or an admin's unlocked phone holds, for the home's people, of the owner's alone;
  - each side builds and tests one role fewer, and no request that changes roles.
- Negative / accepted trade-offs:
  - **Every member manages the devices:** a member's unlocked phone can remove a device, as an admin's could (ADR-0025), and the owner cannot keep a member to using them, as Apple Home's permission would. Decision 4 leaves room for one.
  - **A member can turn a device's Drop In on,** which ADR-0026's decision 5 kept for the owner, and then every person of the home with an account may drop in on it. The device's `privacy` class, which only someone at the device allows, the service's switch, the phone's own lock, the chime and the sign guard it, and the records show the owner who listened. Someone at the device who turns its Drop In off there may find it turned on again from the app; the mute, while it lasts, and the `privacy` class, which the app cannot lift, keep it off.
  - **The owner alone manages the people:** while they are away, nobody invites someone, adds a profile or removes a person.
  - **Sharing that means handing the home over,** which makes the old owner a member.
  - **Today's admins lose their rights over people** when the cloud takes 1.18. No app has been released, so they are people who test the project.
- Follow-up:
  - the app API 1.18, in the same change;
  - ai-cloud: its roles without `admin`, the change of today's admins, the checks, where the devices' requests take the members and the people's the owner alone, the handover, Drop In's, and its ADR-0020, decision 7, and ADR-0022, decision 2;
  - ai-app: its roles and screens, its catalogs' `homes.role.admin`, `homes.person.role.admin` and `setup.not_allowed`, which no person of a home meets any more, its simulated cloud, its ADR-0010, decision 2, `README.md` line 12, which names the admins, and `docs/architecture.md` line 76, where "the owner or an admin" adds a device;
  - ai-robot: its text for `role_required` at set-up, in `software/src/ai_robot/provision.py`, which names the admins, and which no person of a home meets there any more.

## References

Read 2026-12-24:

- Samsung: [invite members using the SmartThings app](https://www.samsung.com/ph/support/apps-services/invite-members-using-the-smartthings-app/), last updated 2022-01-17, and its US page, [ANS10002634](https://www.samsung.com/us/support/answer/ANS10002634/), last updated 2026-11-02.
- Apple Support: [share control of your home](https://support.apple.com/102386), published 2026-03-31.
- Amazon: [household members in the Alexa app](https://www.amazon.com/gp/help/customer/display.html?nodeId=T48dPgnGzAqBHmXVHB), as a researcher read it on 2026-12-24; it answered `503` to the review's fetch the same day.
- Google: [Google Home roles](https://support.google.com/googlehome/answer/9155535).
- Ring: [managing permissions for users](https://ring.com/support/articles/clv68/managing-permissions-for-users).
- Tuya: [what are the differences between the Custom Role, Common Member, Administrator, and Home Owner among home members?](https://support.tuya.com/en/help/_detail/K9hutpxd9ov32), last updated 2026-06-26.
- Philips Hue: [accounts and access levels](https://www.philips-hue.com/en-us/explore-hue/accounts).
- eero: [what is eero multi-admin](https://eero.com/support/articles/what-is-eero-multi-admin).
- Xiaomi: its [Trust Center's white paper](https://trust.mi.com/) on Xiaomi Home, of 2022.

Tuya, Google Home and Home Assistant, as [ADR-0009](0009-people-in-a-home.md)'s references read them on 2026-11-03.
