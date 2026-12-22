# 0024 — Changing how one signs in: a fresh sign-in first, and the other sessions ended in one call

- **Status:** Accepted, 2026-12-22, by the coordinator after the review of #77, under the owner's delegation of technical choices. The review found decision 4 as Google, Apple, Microsoft, GitHub and Facebook have it; decision 8 is the coordinator's, after that review.
- **Date:** 2026-12-22
- **Amends:** [ADR-0008](0008-sign-in.md), decision 3: linking or removing an identity takes a fresh sign-in, with an identity that stays to remove one, and the phone's own lock, and one call ends every session but the one that asks, with no fresh sign-in, and at once. It weighs, for decision 4, a delay before an account is deleted, which it does not take.
- **Amended by:** [ADR-0025](0025-phone-lock-before-deleting-or-handing-over.md), in decision 8: the app asks the phone's own lock right before it deletes the account or a home, or hands a home over, too, which the Consequences had left to the fresh sign-in alone.

## Context

- **The app API 1.15** ([README](../../protocols/app/README.md)) asks a fresh sign-in, an ID token at most `recent_sign_in` old (300 s), only to delete the account or a home and to hand a home over. Linking an identity takes the new identity's own sign-in alone; removing one is a `DELETE`; ending a session asks nothing; and sessions end one at a time. No app has been released, and ai-app has no code for these calls.
- **OWASP's ASVS 5.0,** chapter V7, read 2026-12-22, at level 2 but the first, at level 1:
  - 7.4.1: once a session ends, "the application disallows any further use of the session"; with self-contained tokens, by "maintaining a list of terminated tokens" or the like;
  - 7.5.1: the application "requires full reauthentication before allowing modifications to sensitive account attributes", such as the ways to sign in and to recover the account;
  - 7.4.3: it gives "the option to terminate all other active sessions" after a way to sign in changes or goes;
  - 7.5.2: people view their sessions, and terminate any or all of them "having authenticated again with at least one factor".
- **The cloud holds no factor of its own:** a person gets in only through Google or Apple (ADR-0008, decision 2). A provider may ask its own second factor on a phone where the person signs in again, and Apple's code is "displayed on your trusted devices or sent to your trusted phone number" ([Apple](https://support.apple.com/en-us/102660), published 2026-08-13, read 2026-12-22). A person who has just lost a phone may have lost that phone's number and trusted device with it.
- **What a fresh sign-in proves on a phone:** on Android, Credential Manager's sheet "supports Automatic Sign-In, which removes manual steps for returning users who have already authorized the app", and a Google ID token "can include information about the last time they authenticated" ([Google](https://developer.android.com/identity/sign-in/credential-manager-siwg), read 2026-12-22), which is not the time that it was issued, the only one that `recent_sign_in` reads. Whoever holds an unlocked Android phone gets a fresh ID token with one tap or none.
- **What the phones themselves ask before such changes,** read 2026-12-22:
  - Apple's Stolen Device Protection asks Face ID or Touch ID before changes to the Apple Account's security, such as "adding or removing a trusted device", and asks it for some actions "with no passcode alternative or fallback"; it needs a passcode and Face ID or Touch ID ([Apple](https://support.apple.com/en-us/120340), published 2026-12-01).
  - Android's Identity Check asks biometrics, outside the places that the person trusts, to "Add or remove a Google Account", and needs a screen lock and "Fingerprint or Face Unlock" ([Google](https://support.google.com/android/answer/15146908)), so that the guard holds "even if a thief or bad actor manages to learn your device PIN" ([Google](https://blog.google/security/android-theft-protection-identity-check-expanded-features/), 2025-01-23).
  - An app asks the same lock with Apple's `LAPolicy.deviceOwnerAuthentication`, "biometry, Apple Watch, or the device passcode", which fails with `passcodeNotSet` on a phone without one ([Apple](https://developer.apple.com/documentation/localauthentication/lapolicy/deviceownerauthentication)), and with Android's `BiometricPrompt` allowing `BIOMETRIC_STRONG` and `DEVICE_CREDENTIAL`, a Class 3 biometric or "the user's PIN, pattern, or password" ([Android](https://developer.android.com/identity/sign-in/biometric-auth)).
- **What products do when one signs out of other devices,** from their help pages, read 2026-12-22. None of them names a fresh sign-in before it.
  - The providers': Google signs one device out at a time, with "Sign out" ([Google](https://support.google.com/accounts/answer/3067630)); Apple, with "Remove from Account", then a confirmation ([Apple](https://support.apple.com/en-us/102649), published 2026-09-14); GitHub, with "Revoke session", one at a time ([GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/viewing-and-managing-your-sessions)); Facebook, with "Chọn tất cả" (select all) and "Đăng xuất" (log out), then a confirmation, at once ([Meta](https://www.facebook.com/help/211990645501187), in Vietnamese).
  - Supabase's `signOut` with the scope `others`: "All other sessions are invalidated when the server accepts the request; the current local session remains unchanged", and "There is no way to revoke a user's access token jwt until it expires" ([docs](https://supabase.com/docs/reference/javascript/auth-signout)).
  - ChatGPT ends every session, its own included, and says that "It may take up to 30 minutes" ([OpenAI](https://help.openai.com/en/articles/20001257)); Microsoft's "Sign out everywhere" says that "Signing out may take up to 24 hours" ([Microsoft](https://support.microsoft.com/en-us/accounts-billing/manage/how-to-sign-out-of-your-microsoft-account-everywhere)).
  - GitHub's sudo mode asks to sign in again before "actions that can affect access to accounts", adding SSH keys and changing the e-mail among them, and then has "a two-hour session timeout period before prompting you for authentication again" ([GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/sudo-mode)).
- **`DELETE` carries no body:** its content "has no generally defined semantics, cannot alter the meaning or target of the request, and might lead some implementations to reject the request" ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110#section-9.3.5), §9.3.5). The API's other calls that carry an ID token are custom methods with a body: `POST /app/v1/account:delete`, `POST /app/v1/homes/{home_id}:delete`, `POST /app/v1/homes/{home_id}:transfer`.
- **Deleting at once, or after a delay,** from the makers' help pages, read 2026-12-22:
  - eero: "This process is permanent and can't be undone", and "You'll immediately lose access" ([eero](https://eero.com/support/hc/en-us/articles/5203455768475)); Ring: "This action cannot be undone", and the account goes "within 30 days" ([Ring](https://ring.com/support/articles/55xpp/deleting-a-Ring-account)); ChatGPT: "Deleted accounts cannot be reactivated" ([OpenAI](https://help.openai.com/en/articles/6378407));
  - Reolink: "permanently deleted after 72 hours", which "I Don't Want to Delete" cancels, and then the devices are "unbond and auto-reset" ([Reolink](https://support.reolink.com/hc/en-us/articles/360036958733)); Tuya: "The pre-deletion operation can be canceled within seven days" ([Tuya](https://developer.tuya.com/en/docs/cloud/bbd768f1a4?id=Kawfjirpecmr9));
  - general apps: Spotify, a link "to reactivate it within 7 days" ([Spotify](https://support.spotify.com/us/article/close-account/)); Facebook, 30 days, which "varies by region" ([Meta](https://www.facebook.com/help/224562897555674), in Vietnamese).
- **Handing a home over:** eero's new owner may be anyone, who creates "an eero account" and taps Accept, within 48 hours ([eero](https://eero.com/support/articles/how-do-i-transfer-network-ownership), read 2026-12-22).

## Decision

1. **Linking an identity takes a fresh sign-in with one that is already the account's,** besides the new identity's own: `account_id_token`, at most `recent_sign_in` old, beside `id_token`, which stays the new identity's, as in 1.15. Neither a stolen access token nor a phone left unlocked may be enough to add a way in that lasts: the fresh sign-in stops the first, and the phone's own lock, which the app asks too (decision 8), the second.
2. **Removing an identity takes a fresh sign-in with one that stays:** `POST /app/v1/account/identities/{identity_id}:delete`, with `id_token`, as the API's other calls carry one, where 1.15 had a `DELETE`. Signing in with one that stays also proves that the person can still get in once the other is gone. The last identity still cannot go (`409` `last_identity`).
3. **One call ends every session but the one that asks:** `POST /app/v1/account/sessions:deleteOthers`, as Supabase's scope `others`. The app offers it after an identity is linked or removed, as 7.4.3 asks, and beside the list of sessions.
4. **Ending sessions asks no fresh sign-in,** whether one or all the others. It only takes access away, from a session that already signed in. The person who needs it most has just lost a phone, and may not be able to sign in again: the provider's code may go to that phone. Someone who holds an unlocked phone gains only the ending of the owner's other sessions: the owner signs in again, and ends that phone's, which then loses access at once (decision 5). This departs from 7.5.2, for the constraint that the cloud holds no factor of its own.
5. **Another phone loses access at once** when its session ends: its refresh token and its access tokens stop working, as ASVS 5.0's 7.4.1 asks, at level 1. The cloud reads each access token's session at every request, as ai-cloud does already. The app tells the person that the other phones are signed out, with no time, where ChatGPT and Microsoft give one.
6. **An account is still deleted at once** (ADR-0008, decision 4). A delay would add an account that waits, with its sessions, its homes and its robots meanwhile, and a way to cancel; the fresh sign-in, and the app's page that lists what goes, already guard against a mistake.
7. **A home still changes hands in one step** ([ADR-0009](0009-people-in-a-home.md), decision 6): eero's acceptance, as GitHub's and Google Drive's that ADR-0009 weighed, hands a network to someone from outside, where ours goes to a person already in the home.
8. **The app asks the phone's own lock, its biometrics or its passcode, right before it links or removes an identity,** with the system's own prompt, and goes no further unless the person passes it, as Apple's Stolen Device Protection and Android's Identity Check do before changes to the account. On Android, a fresh ID token can come with one tap or none, so the fresh sign-in of decisions 1 and 2 alone would let whoever holds the unlocked phone link their own account. A phone with no lock asks nothing more: neither guard of Apple's or Google's works without one, and the fresh sign-in still stands. Nothing changes on the wire: the cloud cannot check the lock, so it is the app's duty.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Linking with the new identity's sign-in alone, as 1.15 | Whoever holds the unlocked phone adds their own Google account, and keeps a way in after the phone is back with its owner. |
| The fresh sign-in alone, as for deleting the account | On Android, an unlocked phone gives a fresh ID token with one tap or none: whoever holds it links their own account, the very case of the row above. |
| The cloud reads the time of the last sign-in that Google gives | Google's page says only that the ID token "can include" it, and names no claim. The phone's own lock asks whoever holds the phone, whatever the provider. |
| Biometrics alone, with no passcode, as Stolen Device Protection asks for some actions and Identity Check outside trusted places | They guard against a thief who has seen the passcode; ours, against a phone left unlocked, whose holder does not know it either. A phone without biometrics could never link or remove an identity. |
| A session counts as freshly signed in for a while after a sign-in, as in GitHub's sudo mode | Fewer sign-ins, but a second rule beside the ID token that every guarded call carries now, and a window in which an unlocked phone does all of them. |
| Removing an identity with any of the account's sign-ins, the removed one's too | A person who can sign in only with the identity that they remove would be locked out. |
| A fresh sign-in to end sessions, as ASVS 7.5.2 asks | The person who lost a phone may not be able to sign in again, and would keep the lost phone signed in, for up to `refresh_idle`, until they can. What it prevents is small: the owner's other sessions ended, which a sign-in undoes. |
| Another phone keeps its access token until it expires, and the app tells for how long, as Supabase, ChatGPT and Microsoft | ASVS 7.4.1, at level 1, asks that an ended session be used no more. The cloud reads each token's session at every request already, so the window would buy nothing, and leave a lost phone in for minutes. |
| Ending every session, this one too, as ChatGPT and Microsoft do | The person then signs in again on the phone in hand, which the person who lost a phone may not be able to do. |
| Ending sessions one at a time only, as 1.15 | A person with several phones taps each, after a change of identities above all. ChatGPT and Microsoft end all at once. |
| A field that names the sessions to end, as AIP-235's batch delete | The app would page through the sessions first, to name them all; "all but this one" is the one case that people meet. |
| Deleting an account after 7 days, which signing in cancels, as Tuya; 72 hours, as Reolink | eero, Ring and ChatGPT delete with no way back, as the cloud does. A delay needs a state of its own, and the robot's conduct meanwhile, for a mistake that the fresh sign-in already makes unlikely. |
| The new owner accepts a home, as eero | ADR-0009 weighed acceptance: eero, as GitHub and Google Drive between personal accounts, hands a thing to someone outside it. |

## Consequences

- Positive:
  - nobody adds or removes a way into an account without signing in with it just before, and, in the app, without the phone's own lock;
  - the person who lost a phone ends its session from another phone, without the provider's second factor, and the lost phone loses access at once.
- Negative / accepted trade-offs:
  - linking takes two sign-ins in a row, and removing one more, each with the phone's lock too;
  - someone who holds an unlocked phone can end the owner's other sessions, until the owner signs in again and ends theirs;
  - the phone's lock is the app's alone: an app changed to skip it, or calls made outside the app, pass with the fresh sign-in, which the cloud still checks;
  - deleting the account or a home, and handing a home over, still rest on the fresh sign-in alone, as before 1.16, which an unlocked Android phone can give;
  - 1.16 breaks an app of 1.15, which no release holds.
- Follow-up:
  - **ai-platform:** the app API 1.16.
  - **ai-cloud:** `account_id_token` checked before the new identity; `:delete` for identities, `last_identity` answered before the ID token is read, both checks made under the account's lock, and `DELETE` gone; `:deleteOthers`; an ended session's access tokens refused at once, as they are already.
  - **ai-app:** the phone's own lock right before a link or a removal; the two sign-ins of a link, the sign-in with an identity that stays, and the offer to sign out of other phones after either, which then says that they are signed out.

## References

- OWASP: [ASVS 5.0, V7 Session Management](https://github.com/OWASP/ASVS/blob/master/5.0/en/0x16-V7-Session-Management.md), read 2026-12-22.
- IETF: [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), §9.3.5.
- Google: [AIP-136](https://google.aip.dev/136), custom methods; [AIP-235](https://google.aip.dev/235), batch delete.
- The help pages and the developers' pages in Context, each read 2026-12-22.
- The research of 2026-12-21 and 2026-12-22 on handing a home over, deleting an account and ending sessions, kept outside the repositories.
