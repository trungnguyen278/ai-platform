# 0021 — Values that people write: the characters they never hold, and how every side shows them

- **Status:** Accepted, 2026-12-16, by the coordinator after the review of #67, which settled decisions 2 to 4 and 8 and the fallback of decision 3. The rest is technical, delegated to the assistant.
- **Date:** 2026-12-16
- **Amends:** [ADR-0020](0020-python-messageformat.md)'s decision 2: before its output isolates a value, a catalog module shows it as decision 3 here has it; and [ADR-0013](0013-setting-devices-up.md)'s decision 3: a device's name follows the rules of decision 1, as every name does, and the app offers its own name in place of a set-up name that breaks them.

## Context

- **A name can break out of the isolation that keeps it apart from the text around it.** ai-app#55's review found it: the app API's `name` pattern refuses control characters only, and lets a home's name hold U+2069 (POP DIRECTIONAL ISOLATE) and then U+202E (RIGHT-TO-LEFT OVERRIDE). MF2's default bidi strategy wraps each value in an isolate, and passes the value through as it is ([LDML 49](https://www.unicode.org/reports/tr35/tr35-79/tr35-messageFormat.html), 2026-10-21). Measured on 2026-12-16:
  - `messageformat2` 1.1.0, with isolation on, formats "Welcome to {$home}, Linh." with such a name, `Nha` then the two characters then `x`, as "Welcome to ", U+2068 that opens the isolate, `Nha`, the name's U+2069 and U+202E, `x`, the U+2069 that closes the isolate, and ", Linh.": the name passes through unchanged;
  - `python-bidi` 0.6.12, an implementation of UAX #9, displays "Welcome to {$home}, Linh. Code 123" with that name as `Welcome to Nha321 edoC .hniL ,x`: the rest of the message reversed.
- **How a value reaches outside, by [UAX #9](https://www.unicode.org/reports/tr9/tr9-52.html)** (revision 52, Unicode 18.0.0, 2026-09-01):
  - a U+2069 in the value matches the isolate's opening character, which is found by counting (BD9), and ends the isolate, with the embeddings and overrides opened inside it (X6a): what follows is outside;
  - an isolate opened in the value and left open takes the U+2069 meant for the outer one, which then stays open over the rest of the text;
  - a paragraph separator, of the bidi class B (U+2029, the line feed, the carriage return, U+001C to U+001E and U+0085), ends every isolate (X8), and splits the text into paragraphs (P1);
  - inside its isolate, an embedding or an override reorders the value itself, and the marks U+200E, U+200F and U+061C "act exactly like right-to-left or left-to-right characters" (§2.6): unseen, they reorder the digits and the punctuation beside them, so that one name can look like another. Inside an isolate, they reorder the name itself, never the text around it;
  - a value shown alone, or formatted with isolation off, for logs and speech ([ADR-0020](0020-python-messageformat.md)), has no isolate at all.
- **Characters that show nothing, and characters that hide text:**
  - Unicode's Default_Ignorable_Code_Point characters show nothing, such as U+200B, U+2060, U+FEFF and U+00AD, and so do the fillers U+3164 and U+FFA0 among them ([DerivedCoreProperties.txt](https://www.unicode.org/Public/18.0.0/ucd/DerivedCoreProperties.txt), 18.0.0, 2026-08-07); U+2800, the blank Braille pattern, shows nothing either. A name of them alone, or of spaces alone, looks like no name;
  - the tag characters, U+E0020 to U+E007E, show nothing, and each stands for a letter of ASCII: text written in them is "not rendered in the UI" and "remains unnoticable to users", while language models read it ([Rehberger](https://embracethered.com/blog/posts/2024/hiding-and-finding-text-with-unicode-tags/), 2024-01-14, after Riley Goodside). Names can reach the AI of a conversation: its agent opens each session with what the cloud holds for the home and the person (ai-cloud [ADR-0003](https://github.com/trungnguyen278/ai-cloud/blob/main/docs/decisions/0003-conversation-pipeline.md), decision 4). The only tag sequences that [UTS #51](https://www.unicode.org/reports/tr51/tr51-31.html#valid-emoji-tag-sequences) (revision 31, 2026-08-28) makes valid are flags: U+1F3F4, then, in tags of digits and small letters, a CLDR subdivision code, such as `gbwls` for Wales, or a region of three digits, 3 to 7 tags in all, then U+E007F (Annex C.1; [UTS #35](https://www.unicode.org/reports/tr35/tr35-79/tr35.html), CLDR 49, `unicode_subdivision_id`);
  - the variation selectors choose a glyph for the character before them: one, such as U+FE0F for an emoji's presentation, is all that a character takes ([PropList.txt](https://www.unicode.org/Public/18.0.0/ucd/PropList.txt), 18.0.0, Variation_Selector).
- **The values that people write, and others see:**
  - in the app API: a home's name, which its members see, and those invited, in `invitation_preview`; a person's and a profile's name in a home; the account's name, which starts each home's name for the person and is an invitation's `invited_by`; a device's name. A session's label is seen by its own person only;
  - in set-up: the names of the networks in reach, which whoever runs a network writes, and a device's own name;
  - the robot will show names in its messages ([the example catalogs](../../catalogs/examples/en.json)' `home.title`). The cloud link carries none.
- **What an app of 1.13 does,** read in ai-app on 2026-12-16: it refuses control characters before it sends a name, on five screens (`CreateHomeScreen.tsx`, line 39, among them), and lets the marks and the isolates through, so that a cloud's `400` would reach a person as a failure without its cause. It also forwards names that nobody typed in it: a device's own name from set-up (`flow.ts`, lines 651 and 652), and the phone's model as the session's label (`label.ts`, lines 12 to 16). No app of 1.13 has been released.
- **Prior art** (read 2026-12-16):
  - **PRECIS** ([RFC 8264](https://www.rfc-editor.org/rfc/rfc8264), §4.3.3, §9.12, §9.13) refuses, in free-form text, the control characters and every Default_Ignorable_Code_Point: the bidi formatting characters and the marks among them, the variation selectors and the tags, and the joiners U+200C and U+200D outside the contexts that allow them: U+200C after a virama or between letters that join, as Persian writes it, and U+200D after a virama ([RFC 5892](https://www.rfc-editor.org/rfc/rfc5892), Appendix A.1 and A.2). Its profile for nicknames, names that people show each other, has "no directionality rule", maps every space to U+0020, removes the spaces at either end, and refuses a nickname left with nothing ([RFC 8266](https://www.rfc-editor.org/rfc/rfc8266), §2.1, rules 2 and 5, and §2.3). It maps case and NFKC to compare names.
  - **[Discourse](https://github.com/discourse/discourse)** (commit 299a18a, 2026-12-15) removes U+061C, U+200E, U+200F, U+202A to U+202E and U+2066 to U+2069 from the name that an app gives itself, since they "can reorder how a name reads, which could make it look like another app's", and then puts the name on one line, each run of spaces and line breaks one space (`app/controllers/mcp_oauth_authorizations_controller.rb`, line 94, with Rails' `squish`). It shows the embeddings, overrides and isolates in posts as visible markers (`lib/pretty_text.rb`).
  - **[matrix-js-sdk](https://github.com/matrix-org/matrix-js-sdk)** (commit e1bd599) removes the overrides, U+202D and U+202E, from a member's name, "so it can safely be inserted into blocks of text without breaking the text direction". A name that is nothing "after stripping it of zero width characters and padding spaces" gets what a missing name gets, the member's identifier (`src/models/room-member.ts`, line 472; `removeHiddenChars` in `src/utils.ts`, line 374, which removes U+2800 too).
  - **[Signal Desktop](https://github.com/signalapp/Signal-Desktop)** balances a value: it drops a closing character that closes nothing, closes what stays open, then isolates it (`ts/util/unicodeBidi.std.ts`, commit 9c439b3, 2026-08-12). It shows a message on one line in its list of conversations, each line break a space (`ts/util/stripNewlinesForLeftPane.std.ts`, commit 44076ec, 2025-10-17). [UTS #55](https://www.unicode.org/reports/tr55/tr55-5.html) (revision 5, 2024-01-29) balances too, for source code, whose characters must stay (§5.2), and asks tools not to prohibit them there (§5.1.6).
  - **HTML's text field** removes line breaks from its value: "Strip newlines from the value" ([HTML](https://html.spec.whatwg.org/multipage/input.html#text-(type=text)-state-and-search-state-(type=search)), the value sanitization algorithm).

## Decision

1. **Four rules for every name,** and for a session's label that is not empty, which `$defs/name` in the app API's `schema.json` writes, once, as four patterns. Every other name and label points there, and the check derives from them what a side shows.
   1. **No name holds these characters:**
      - the control characters, U+0000 to U+001F and U+007F to U+009F, which names already refused;
      - the line and paragraph separators, U+2028 and U+2029;
      - the characters that set the direction of text: the marks U+061C, U+200E and U+200F; the embeddings and overrides, U+202A to U+202E; the isolates, U+2066 to U+2069.
   2. **A name shows something:** not spaces alone, nor characters that show nothing alone: the White_Space and Default_Ignorable_Code_Point characters of Unicode 18.0, and U+2800, as matrix-js-sdk removes it. Beside a character that shows, they stay.
   3. **A variation selector follows a character,** one at most.
   4. **Tag characters come only in a flag:** U+1F3F4, then 3 to 7 tags of digits and small letters, then U+E007F, as UTS #51 makes valid. The tags then name a place, and hide no other text.
2. **The app API 1.14 refuses a name that breaks them,** in every name and label that a request sets, with `400`, as it refuses control characters, and gives none in an answer. The cloud cleans the names that it did not check: the name that it starts an account with, the provider's or else the e-mail's before the @, and, once, the names and labels that it kept before 1.14. It cuts each to 100 characters, shows it as decision 3 has it, and removes the tags outside a flag and the selectors that follow no character. A name that then shows nothing takes what a missing name takes, as matrix-js-sdk does:
   - an account's, the e-mail's before the @, as at sign-in, where a sign-in that gives neither fails;
   - a person's in a home, their account's, which it started as;
   - a device's, none, so that the app shows its name for the device's kind, as the app API has it for a device registered without a name;
   - a session's label, none;
   - a home's and a profile's, which only requests set, and an account's without an e-mail, the cloud's word for a home or a person, in the first of the home's or the account's languages that its catalogs have, or else in English, until someone renames them. No identifier: the app API shows none in a list.
3. **Every side shows each string value from outside its catalogs so:** in its catalog module, with isolation on or off, and wherever it shows a value alone. The isolation of ADR-0020 then holds. This also covers what no schema of ours limits: the networks' names and a device's own name at set-up, and a value of an older version.
   - each line break and separator, U+0009 to U+000D, U+001C to U+001F, U+0085, U+2028 and U+2029, becomes one space, as Discourse and Signal put a name or a message on one line, rather than vanishing and joining the words beside it;
   - the other characters of rule 1 are removed;
   - a value that then shows nothing, of spaces or characters that show nothing, gets what the side shows for a missing value, as matrix-js-sdk does: for a device, the app's name for its kind;
   - the rest stays: a stray tag or an extra selector moves no text, and only the cloud removes them, from what it keeps.
4. **The app removes the characters of rule 1 as a person types,** as HTML's text field removes line breaks, and its own checks, generated from the schema, refuse the rest before it sends, so that a person never meets the `400`.
5. **Everything else stays as written,** against PRECIS: emoji sequences need U+200D, which PRECIS allows after a virama only, U+FE0F and, in a flag, the tags; U+200C, which PRECIS allows between letters that join, needs each letter's joining type to check, which no side's schema holds, so every name may hold it; names repeat by design ([ADR-0013](0013-setting-devices-up.md)), so nothing maps them for comparison.
6. **The marks U+061C, U+200E and U+200F stay refused, and removed in showing,** as Discourse removes them. Inside an isolate they reorder only the name itself, never the text around it, but that is enough to make one name look like another: U+200F, then "12 AB", shows as "AB 12" (`python-bidi` 0.6.12, measured 2026-12-16). The isolate already gives each name its direction from its first strong letter.
7. **Test vectors:** [`vectors/showing.json`](../../vectors/showing.json) gives values and what every side shows of them, `null` where it shows what it shows for a missing value; [`vectors/validating.json`](../../vectors/validating.json), names that the app API refuses and takes, by each rule.
8. **Versions** ([ADR-0003](0003-compatibility.md)): the app API 1.14 is a minor version, because no app of 1.13 has been released. Refusing names that 1.13 took would break one: it lets the marks and the isolates through, and would show the cloud's `400` without its cause, and it forwards names that nobody typed in it. Once an app is released, refusing what an earlier version took is a major version, by ADR-0003's decision 5. Set-up and the cloud link do not change: the app already takes its own name in place of a set-up name that the app API refuses, and the cloud link carries no names.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Refusing U+2069 alone, or the isolates alone | An override and the marks still reorder the name inside its isolate, so that it reads as another, which is Discourse's reason. A paragraph separator still ends the isolate. |
| Taking the marks, since an isolate keeps them in the name | They still make one name look like another inside it (decision 6), and a value shown alone has no isolate. |
| Balancing, as Signal and UTS #55 do | Each side would need the same algorithm, with BD9's counting and its depth limit, which is harder to keep alike on three sides than one removal. A balanced override still reverses the name itself. UTS #55 balances source code because its characters must stay; a name's need not. |
| Removing them only where values are shown, as matrix-js-sdk does | The cloud would keep and relay characters that no side shows, and a person would not learn that the name they typed is not the name others see. |
| Refusing them only in requests | Values from outside the app API stay: a network's name, a device's own name, an answer of an older version. |
| Removing line breaks in showing, as HTML's text field does as one types | "Linh" and "An" on two lines would show as one word, "LinhAn". |
| U+FFFD, or any one character, for a name that shows nothing | It shows a fault to people who did nothing wrong, and is the same for every name. What a missing name gets says what the thing is. |
| PRECIS's free-form class, or its profile for nicknames, whole | It refuses U+200D in emoji sequences, U+FE0F and the tags of flags, and checks U+200C by joining types that no schema holds. Its mapping is for comparing names, and names here are never compared. |
| Every tag sequence of UTS #51's grammar, or tags anywhere | Only flags are valid, and a longer run of tags is text that people do not see and an AI reads. |
| Showing them as visible markers, as Discourse does in posts | Fit for code and posts, read by those who look for them. A name is read at a glance, in a list or in a sentence. |
| Isolating with markup, such as HTML's `<bdi>` | Messages are formatted to strings ([ADR-0020](0020-python-messageformat.md), decision 4), and the robot's screen, e-mail and logs have no markup. Markup isolates a value as the characters do, and stops neither a U+2069 nor a paragraph separator inside it. |

## Consequences

- Positive:
  - one set of rules for every name, written once, and run by every side as vectors;
  - a value no longer reaches outside its isolate, on any side, whatever its source;
  - no name looks like no name, and no name hides text from the people who see it;
  - a person who types such a character sees it vanish as they type, and the app's own checks explain the rest before anything is sent.
- Negative / accepted trade-offs:
  - a person cannot use a mark to set the order of a name that mixes scripts and digits. The isolate around each value already gives the name its direction from its first strong letter;
  - a tag sequence that UTS #51 may make valid later, other than a flag, waits for a new version of the app API;
  - an app of 1.14 refuses a cloud's answer that holds such a name, as it refuses any answer that breaks the schema: the cloud moves to 1.14, and cleans what it keeps, before the app's pin does.
- Follow-up, once each repository's pin moves:
  - **ai-cloud:** refuse names that break the rules, through the schema, and the exchange's `session_label` with `invalid_request`; clean the name that it starts an account with, after cutting it to 100 characters, and, once, the names and labels that it keeps, with the fallbacks of decision 2 and catalog words for a home and a person; show values as decision 3 has it in its catalog module; run `showing.json` and the new vectors of `validating.json`;
  - **ai-app:** show values as decision 3 has it in its catalog module, in `text()` and `plainText()`, and in each value that it shows alone, the networks' names and a device's own name at set-up among them, with its name for the device's kind when nothing shows; remove the characters of rule 1 as a person types a name; check `sessionLabel` against `$defs/label` before it sends it; give the simulated cloud the same checks as the schema, in place of its control characters alone (`src/shared/cloud/adapters/simulated/accounts.ts`, lines 58, 246, 274 and 408); run `showing.json`. Its generated checks follow the rules once its pin moves, so that it offers its own name in place of a device's that breaks them;
  - **ai-robot:** show values as decision 3 has it in its catalog modules and its screen's renderer; run `showing.json`.

## References

- [UAX #9: Unicode Bidirectional Algorithm](https://www.unicode.org/reports/tr9/tr9-52.html), revision 52, 2026-09-01: §2.6, BD9, X6a, X8, P1.
- [UTS #51: Unicode Emoji](https://www.unicode.org/reports/tr51/tr51-31.html), revision 31, 2026-08-28: ED-14a, valid emoji tag sequences, Annex C.1.
- [UTS #35: LDML](https://www.unicode.org/reports/tr35/tr35-79/tr35.html), CLDR 49, 2026-10-21: `unicode_subdivision_id`.
- [UTS #55: Unicode Source Code Handling](https://www.unicode.org/reports/tr55/tr55-5.html), revision 5, 2024-01-29: §5.1.6, §5.2.
- Unicode 18.0.0's [UnicodeData.txt](https://www.unicode.org/Public/18.0.0/ucd/UnicodeData.txt), the bidi classes; [DerivedCoreProperties.txt](https://www.unicode.org/Public/18.0.0/ucd/DerivedCoreProperties.txt), Default_Ignorable_Code_Point; [PropList.txt](https://www.unicode.org/Public/18.0.0/ucd/PropList.txt), White_Space and Variation_Selector.
- [RFC 8264](https://www.rfc-editor.org/rfc/rfc8264), PRECIS: §4.3.3, §9.12, §9.13. [RFC 8266](https://www.rfc-editor.org/rfc/rfc8266), nicknames: §2.1, §2.3. [RFC 5892](https://www.rfc-editor.org/rfc/rfc5892), Appendix A.1 and A.2.
- [LDML 49, Message Formatting](https://www.unicode.org/reports/tr35/tr35-79/tr35-messageFormat.html), 2026-10-21: the default bidi strategy.
- [HTML Living Standard](https://html.spec.whatwg.org/multipage/input.html#text-(type=text)-state-and-search-state-(type=search)), the text field's value sanitization algorithm, read 2026-12-16.
- Johann Rehberger, [ASCII Smuggler Tool: Crafting Invisible Text and Decoding Hidden Codes](https://embracethered.com/blog/posts/2024/hiding-and-finding-text-with-unicode-tags/), 2024-01-14.
- Discourse, matrix-js-sdk and Signal Desktop, at the commits above, read 2026-12-16.
