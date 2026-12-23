# Test vectors

Texts, messages, versions and channel files, each with the answer that every side must give: what [ADR-0014](../docs/decisions/0014-json-every-side-can-hold.md) rules on JSON, what the protocols' schemas accept, how [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html) orders versions, which release a channel file offers a device, which phase of a release takes a device in, and what a side shows of a value that people write. Each side's tests run all of them, so that the cloud, a device and the app take and refuse the same texts, each in a bounded time.

They follow prior art: [JSONTestSuite](https://github.com/nst/JSONTestSuite)'s parsing tests, which a parser must accept, must refuse, or may do either, and [Wycheproof](https://github.com/C2SP/wycheproof)'s test vectors, which are valid, invalid or acceptable, each with an identifier and a comment. Like [MF2's test suite](../catalogs/README.md) here, they are data that every side runs with its own library.

## Files

- [`reading.json`](reading.json): texts for a side's JSON reader. It covers what every side once got wrong:
  - a repeated name whose dropped value hides a U+0000, a lone surrogate or a deeper nesting;
  - strings of escaped quotes, which made a depth count quadratic;
  - numbers past a double, taken in one spelling and refused in another;
  - nesting just past 64, and far past it, which a recursive reader cannot reach;
  - 1 MiB texts, which a reader that takes quadratic time cannot finish.
- [`validating.json`](validating.json): messages for a side's schema validation, with 1 MiB arrays of objects that a quadratic `uniqueItems` cannot finish, and the app API's changes with their `etag`, which only `dependentSchemas` keeps from coming alone, and its OAuth forms, whose tokens, app's identifier, Apple's code and revocation hint keep to the characters that bound a form in bytes, and whose hint the cloud ignores when it does not know it (since 1.9), and the cloud link's hellos that resume a session, each with the last number its side received, which the cloud's must give only when resumed: an `if` and its `then` ask it, and a device's updates (since the cloud link 3.8 and the app API 1.10): an install's whole percent, the error that only a failed one must give, again through an `if`, a `device.changed` that carries its updates alone, the cloud's `required`, which it always gives with them, and their versions, which SemVer must read; the update channels' files (since 1.0), whose digest is in lower case, whose bundle comes over HTTPS, and whose releases give their digest and a size; and the cloud's notices and the owner's requests (since the cloud link 3.9 and the app API 1.11), which name a version that SemVer reads, change something, and name each channel once; and the app API's names (since 1.14), in a request or an answer, which hold no character that ends an isolate, breaks a line or sets the direction of text, show something, take a variation selector only after a character, one at most, and tags only in a flag, while they keep emoji sequences and Persian's U+200C; and Drop In (since the cloud link 3.15 and the app API 1.17): its setting, which a request changes and an answer carries, and which is off while it is the default; a Drop In that listens, and names the person by an identity and a name that keeps a name's rules; and its record, which gives why it ended with when, and no token once it has ended.
- [`versions.json`](versions.json): versions in SemVer 2.0.0's order, as the cloud link compares a device's `software` with the lowest that the cloud allows (since 3.8): numbers past 2^53 and 2^64, which compare as integers of any size; numeric pre-release identifiers, which compare as numbers, and others, in ASCII; build metadata, which does not count; and versions that SemVer cannot read, with a `v`, a leading zero, a character outside ASCII or a final newline.
- [`choosing.json`](choosing.json): channel files of the update channels (since 1.0), each with a device, the release that the file offers it, as [Choosing a release](../protocols/updates/README.md#choosing-a-release) has it, and the one that it installs by itself, of those whose phase takes it in ([Phased releases](../protocols/updates/README.md#phased-releases)): a stepping stone below the newest release's `from`, a pre-release below it, no downgrade, numbers that compare as numbers, build metadata that does not count, models compared as written, a file of another channel, a software that SemVer cannot read, and phases at their edges, halted, for each version, and for an identifier in upper case.
- [`phasing.json`](phasing.json): a device's bucket for a release, as [Phased releases](../protocols/updates/README.md#phased-releases) defines it, with the 4 bytes that it comes from: buckets 0 and 99, a first byte above `0x7f`, which a signed 32-bit integer reads as negative, an identifier in upper case, and a version with build metadata.
- [`showing.json`](showing.json): values from outside the catalogs, each with what every side shows of it ([ADR-0021](../docs/decisions/0021-values-people-write.md)): each line break and separator a space, a carriage return then a line feed one line break, and without the other characters that no name holds, a U+2069 that would end the isolate around the value, an isolate left open, the marks, the embeddings and overrides, the control characters; `null` for a value that then shows nothing, of spaces or characters that show nothing; and what stays: the characters just outside each range, characters that show nothing beside letters, emoji sequences with their joiner, variation selector and tags, stray tags and selectors, and letters written right to left, with Persian's U+200C.
- [`schema.json`](schema.json): the format of the six files, in JSON Schema (draft 2020-12).

`tools/check.py` checks them:
- that every JSON file here but `schema.json` is one of the six, so that none goes unchecked;
- each file against `schema.json`, and against ADR-0014 itself;
- each `id`, unique among all files' vectors;
- each text, at most 1 MiB, the cloud link's largest message, the largest of the protocols' messages: a channel file, which is no message, may reach 4 MiB, but a quadratic reader already takes hours at 1 MiB (Time, below);
- each reading vector's `result` and `depth`, against the check's own reading of ADR-0014;
- each validating vector's `result`, against its protocol's schema, read as ECMA-262 reads patterns;
- each `keyword`, the only one that its message breaks;
- each versions vector's `result`, against the check's own reading of SemVer, and each of its versions, which the `semver` definition of each protocol that the file's `protocols` names takes only if SemVer reads it; and that `protocols` names every protocol with such a definition, and only those;
- each choosing vector's `file`, against the channel file's schema, and its `offers` and `installs`, against the check's own choice of a release, which must also refuse planted vectors, so that a check that compares nothing fails;
- each phasing vector's `prefix` and `bucket`, against the check's own hash, which must also refuse a planted vector;
- each showing vector's `shows`, against the check's own showing, a character at a time, which takes from the patterns of `$defs/name` in the app API's schema the characters that no name holds and those that show nothing, and from Unicode's bidi classes the line breaks and separators, with a carriage return then a line feed as one; it must also refuse planted vectors, and planted patterns.

## A vector

| Field | In | What it is |
|---|---|---|
| `id` | all | Unique among all files' vectors |
| `comment` | all | What the vector tries |
| `text` | reading, validating, showing | The text; in showing, a string value |
| `hex` | reading | The bytes, in hexadecimal: for bytes that are not UTF-8, or a raw U+0000, which no file of this repository holds |
| `parts` | reading, validating | The text, made of parts in order, for a text too long to write out. `{"text", "times"}` is `text`, `times` times over (once without `times`); `{"before", "after", "times"}` is `before`, then n in decimal digits, then `after`, for each n from 0 to `times` − 1 |
| `result` | reading | `read`, `refused`, or `either`, where ADR-0014 lets a receiver refuse the text |
| `group` | reading | Vectors that a side answers alike, whichever answer it gives: a number past a double, for one, is refused in every spelling or in none |
| `depth` | reading | How deep the text nests, when deeper than 64 |
| `device` | choosing | The device that reads the file: its `id`, its `channel`, `kind` and `model`, as its `hello` gives them, and its `software` |
| `offers` | choosing | The version that the file offers the device, as its release gives it, or `null` for none |
| `installs` | choosing | The version that the device installs by itself, of the releases whose phase takes it in, or `null` for none |
| `device_id` | phasing | A device's identifier, a UUID, in either case |
| `version` | phasing | A release's `version`, as the file writes it |
| `prefix` | phasing | The first 4 bytes of the SHA-256, in lower-case hexadecimal |
| `bucket` | phasing | The device's bucket for the release, 0 to 99 |
| `shows` | showing | What every side shows of the value; `null` where it shows what it shows for a missing value, such as its name for a device's kind |
| `file` | choosing | A channel file, valid against `$defs/from_publisher` of [`protocols/updates/schema.json`](../protocols/updates/schema.json) |
| `protocol` | validating | The protocol's folder in `protocols/` |
| `definition` | validating | A definition of the protocol's `schema.json`, in `$defs` |
| `result` | validating | `valid` or `invalid` |
| `versions` | versions | One version or more, each of 1 to 64 characters, as the protocols bound them |
| `result` | versions | `ascending`, each version below the next; `equal`, all of the same precedence; or `unreadable`, a single version that SemVer cannot read |
| `keyword` | validating | With `invalid`: the only keyword of the definition that the message breaks. A validator that stops at its first error reaches it whatever order it checks keywords in, where a message that breaks `maxItems` too, say, never reaches `uniqueItems` |

Each file's `seconds` is the longest that a side may take over one of its vectors. `versions.json`'s `protocols` names the protocols whose `$defs/semver` it checks, by their folders in `protocols/`.

## Running them

Every repository pins this one at `platform/`, so its tests read `platform/vectors/`. For each vector, a side's test:
1. Makes the vector's bytes: `text` or `parts` in UTF-8, or `hex`.
2. **Reading:** gives the bytes to the reader as the transport does. A WebSocket text message and an HTTP body are decoded as UTF-8 first, and bytes that are not UTF-8 fail there: that failure counts as `refused`.
   - `read`: the reader returns the value that the platform's standard parser returns, such as Python's `json.loads` or JavaScript's `JSON.parse`.
   - `refused`: the reader refuses the text, as it refuses any that it cannot hold, without naming a value.
   - `either`: the reader may do either, but answers each vector of a `group` alike.
   - A vector whose `depth` the side reads, if it reads deeper than 64, is `either` for it: ADR-0014 asks every side to read at least 64 deep.
3. **Validating:** reads the text with the side's reader, which must read it, and validates the value against `$defs/<definition>` of `protocols/<protocol>/schema.json`, as the side validates what it receives. The side runs the vectors of each protocol that it validates. A side whose answer names the rule broken checks that it names the vector's `keyword`, where there is one.
4. **Time:** takes at most the file's `seconds` over each vector, read and validation together, on the machine that runs the tests. A reader or a validation that is linear in the text takes well under a second on a desktop PC; a quadratic one takes hours at 1 MiB.

Where each side runs them:
- **ai-cloud:** `read_json` and `protocol_schema(protocol, definition).problem` (`src/ai_cloud/shared/protocols.py`), for the cloud link, set-up and the app API.
- **ai-robot:** `read_json` and its `Schema` (`software/src/ai_robot/core/data.py`), for the cloud link and set-up.
- **ai-app:** `readJson` (`src/shared/protocols/json.ts`) and the generated checks of each definition, for the app API and set-up.

A side that orders versions, as the cloud orders a device's `software` against its lowests, runs `versions.json`, in at most its `seconds` a vector:
- **`ascending`:** it reads each version, and orders each below the next; **`equal`:** it orders them alike; **`unreadable`:** it cannot read the version, and takes it as below every lowest.
- **Each version** is valid against `$defs/semver` of each protocol that `protocols` names exactly when SemVer reads it. A side runs this part for each of those protocols that it validates.

A side that chooses a release from a channel file runs `choosing.json`, in at most its `seconds` a vector: a device, which reports the release as `available` and installs it, and the cloud, which notices it to devices (the cloud link's [Update notices](../protocols/cloud/README.md#update-notices)). It gives the vector's `file` and `device` to its choice, and gets the version that `offers` names, or none for `null`; a device, which installs by itself only within a release's phase, gets `installs` too.

A device runs `phasing.json`, in at most its `seconds` a vector: it gives `device_id` and `version` to its bucket, and gets `bucket`. `prefix` shows where a wrong bucket goes wrong.

Every side that shows text to people runs `showing.json`, in at most its `seconds` a vector: it gives `text` to the function that its catalog module applies to each string value, and that it applies to a value shown alone, and gets `shows`. ai-cloud and ai-robot run it in their catalog modules, ai-robot in its screen's renderer too, and ai-app in its catalog module and wherever it shows a value alone.

## Changing them

A vector is added for each bug class that a side meets in reading or validating, in the pull request that finds it, so that every side runs it. The files are written for review: one field to a line, and a long text as `parts`. An `id` is never reused for another text, since the sides' test reports name it.
