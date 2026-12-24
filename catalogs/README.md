# Catalogs

How every component writes the texts that people see, in every language ([ADR-0002](../docs/decisions/0002-languages.md), [ADR-0007](../docs/decisions/0007-catalogs.md)).

## Files

- **Each component keeps its catalogs** in its own `locales/` folder: one file per language, named by its BCP 47 tag, as short as it can be (`en.json`, `vi.json`, `pt-BR.json`).
- **`en.json` is the source.** Every other language is a translation of it, Vietnamese included.
- **A file is one flat JSON object**, from message IDs to messages. [`schema.json`](schema.json) checks it.

## Message IDs

- **An ID says where its message appears**, in dotted, lowercase English: `<module>.<place>.<what>`, such as `setup.code.title`. It has two parts at least.
- **An ID names one meaning.** When a message's meaning changes, its ID changes too, so that no translation of the old meaning lives on under the new one.

## Messages

- **Messages are Unicode MessageFormat 2** ([the specification](https://www.unicode.org/reports/tr35/tr35-messageFormat.html)).
- **Variables have English names**, such as `$count` and `$relation`.
- **The English source names every variable the code passes**, in a declaration (`.input`) if its own text does not use it. Another language may then use it.
- **A translation uses only the variables its English source names.** It may add variants (`.match`) on any of them.
- **Numbers and dates are formatted by MF2's functions** (`:number`, `:integer`, `:date`…), from the runtime's CLDR data, never by hand.
- **A date with a time is two placeholders,** `:date` and `:time`, which the message's own words join, as the example's "at" and "lúc" do, and no message uses `:datetime` (check 2; [ADR-0031](../docs/decisions/0031-a-date-with-a-time.md)). `:datetime` joins them by one of two patterns of CLDR's, which the sides' libraries choose apart:
  - **CLDR has a standard pattern and an `atTime` one,** for "an event at a specific time", and has an API use the `atTime` one "by default" for "a single date with a single time", while offering the standard one too ([version 49](https://www.unicode.org/reports/tr35/tr35-79/tr35-dates.html#dateTimeFormat), Part 4, Element dateTimeFormat). For a long date, English's are "{1}, {0}" and "{1} 'at' {0}", and Vietnamese's "{0} {1}" and "'lúc' {0} {1}" (CLDR 48's [`ca-gregorian.json`](https://github.com/unicode-org/cldr-json/blob/48.0.0/cldr-json/cldr-dates-full/main/vi/ca-gregorian.json), English's [likewise](https://github.com/unicode-org/cldr-json/blob/48.0.0/cldr-json/cldr-dates-full/main/en/ca-gregorian.json)); for a medium or a short date, each language's two are one.
  - **JavaScript's `messageformat` 4.1.0** gives `Intl.DateTimeFormat` the fields that its options name (`lib/functions/datetime.js`), and V8 takes their pattern from ICU's pattern generator ([`js-date-time-format.cc`](https://github.com/nodejs/node/blob/v24.19.0/deps/v8/src/objects/js-date-time-format.cc#L1856), in Node 24.19.0), which, "for compatibility with pre-CLDR-42 data", defaults to the `atTime` patterns ([`dtptngen.cpp`](https://github.com/unicode-org/icu/blob/release-78.3/icu4c/source/i18n/dtptngen.cpp#L1443-L1445), in ICU 78.3, with CLDR 48).
  - **Python's `messageformat2` 1.1.0** joins them with Babel's `Locale.datetime_formats` (`builtins.py`, `datetime_formatter`), the standard patterns, whose English one for a full date Babel 2.19.0's own docstring gives as "{1}, {0}". Neither library's code names `atTime` (read on 2026-12-23).
  - **So the two differ,** "December 18, 2026 at 4:35 PM" in JavaScript and "December 18, 2026, 4:35 PM" in Python, where `:date` and `:time` alone give the same bytes with most of their options, though not all, as [measured](#the-examples-expected-strings) (on 2026-12-18 with the versions below, and each option on 2026-12-23); and on a phone, whose `Intl` takes the operating system's data ([check 5](#checks-in-each-components-ci)), the pattern is the system's. Two placeholders leave the words between them, and their order, to the translation.
  - **A date with no function is no way around the rule:** `messageformat2` formats it as `:datetime` (`runtime.py`, `apply_default_function`), and `messageformat` as `String(date)` (`lib/resolve/resolve-variable.js`, `lib/functions/unknown.js`; read on 2026-12-24). A date's expression names its function, or its `.input` does.
  - **The date and time functions are Draft** in the specification ([version 49](https://www.unicode.org/reports/tr35/tr35-79/tr35-messageFormat.html#Date_and_Time_Value_Formatting), Date and Time Value Formatting), and JavaScript's `messageformat` formats them only with its `DraftFunctions`, which a catalog module passes.
- **An instant is formatted in a time zone that the code gives with it,** never in a library's own: JavaScript's `messageformat` formats a `Date` in the host's zone, and Python's `messageformat2` an aware `datetime` in its own offset. So "2026-12-17T20:35:00Z" gives "December 17, 2026 at 8:35 PM" in Python, wherever it runs, and in JavaScript the time of the host's zone, "December 18, 2026 at 3:35 AM" on a phone in Vietnam (measured on 2026-12-19 with the versions [below](#the-examples-expected-strings)). The catalog module gives an instant as a value that carries its zone, which MF2 takes into each expression's options, as a date/time override option of the operand ([version 49](https://www.unicode.org/reports/tr35/tr35-79/tr35-messageFormat.html#Date_and_Time_Override_Options), Date and Time Override Options): in JavaScript, an object whose `valueOf()` gives the instant and whose `options.timeZone` names the zone; in Python, the `datetime` in that zone, `astimezone(ZoneInfo(zone))`.
- **No message sets the `timeZone` option:** an instant's zone is the code's, as Fluent keeps `timeZone` among its `DATETIME`'s "Developer parameters", which a translation cannot set ([Fluent's functions](https://projectfluent.org/fluent/guide/functions.html); fluent.js ignores it, [`builtins.ts`](https://github.com/projectfluent/fluent.js/blob/9a925d2a38b893be735ff4429be8ad62132a204d/fluent-bundle/src/builtins.ts#L99-L114), read on 2026-12-19). A message's own would also split the sides: JavaScript refuses one that differs from the value's ("Time zone conversion is not supported") and shows `{$expiry}` in its place, where Python converts the value to it.
- **The zone is the reader's, as far as the side knows it:** the app's is the phone's, as Home Assistant's frontend shows times by default, where a user's profile offers "Use your local time zone" or "Use server time zone" ([`connection-mixin.ts`](https://github.com/home-assistant/frontend/blob/61bdfbe66f6b3bc6263e5da88f422354ba646211/src/state/connection-mixin.ts#L120), [`en.json`](https://github.com/home-assistant/frontend/blob/61bdfbe66f6b3bc6263e5da88f422354ba646211/src/translations/en.json#L15176-L15184), read on 2026-12-19); a device's is its own `time_zone`, which the cloud link carries; the cloud's, which knows no reader's, is the `time_zone` of the home that its text is about.
- **A text whose reader may be in another zone names its zone, and no other text does.** The cloud's e-mails, its notifications and the join page name it, since they may be read away from the home that they are about, as Google Calendar's invitation e-mails name the zone of the time they give ("When: Tue 22 Dec 2015 12:30pm - 1:30pm Moscow+00 - Moscow", in an e-mail quoted in [Mozilla's bug 1234477](https://bugzilla.mozilla.org/show_bug.cgi?id=1234477), comment 4, read on 2026-12-20; "Pacific Time - Los Angeles", in [one of 2022-01-03](https://lists.w3.org/Archives/Public/public-colorweb/2022Jan/0002.html), read on 2026-12-21; Google's help describes no e-mail's layout). What the cloud has a device say or show, such as a reminder, names none, since who hears or reads it is beside the device, in its zone; nor do a device's own texts, for the same reason, nor the app's, whose reader is in the phone's zone, as Home Assistant's frontend shows the viewer's by default and names zones only in the profile's choice between them (above). A message names the zone with the `timeZoneStyle` option of its `:time`, `long`, which gives its name in the reader's language, such as "Indochina Time" and "Giờ Đông Dương", where `short` gives Babel's offset, "+0700"; without the option, the result "will not include a timezone indicator" ([version 49](https://www.unicode.org/reports/tr35/tr35-79/tr35-messageFormat.html#Date_and_Time_Value_Formatting), Date and Time Value Formatting).
- **A floating date or time,** one without an offset, such as a time of day that a person sets, shows as it is written. Python's module gives a `datetime` or a `date` without a zone, and JavaScript's gives that wall time read as UTC, with `options.timeZone` `UTC`: `new Date` reads a date alone as UTC's midnight, which is the day before west of UTC, and a date with a time in the host's zone: "When the UTC offset representation is absent, date-only forms are interpreted as a UTC time and date-time forms are interpreted as a local time" ([ECMA-262](https://tc39.es/ecma262/multipage/numbers-and-dates.html#sec-date.parse), `Date.parse`, the draft of 2027 read on 2026-12-20).

[`examples/`](examples/) has an English source and its Vietnamese translation. They show plurals in English, numbers formatted in Vietnamese, a name, which isolation surrounds, a date with a time, of an instant in a zone that moves its date, which each language joins in its own words, a day with its weekday, as the robot's clock writes it, a day without its year, as the app writes an invitation's, and Vietnamese forms of address, which English does not need:

```
.input {$relation :string}
.match $relation
elder_male {{Chào anh!}}
elder_female {{Chào chị!}}
younger {{Chào em!}}
* {{Chào bạn!}}
```

## Formatting

As [ADR-0020](../docs/decisions/0020-python-messageformat.md) decides:

- **Each component formats through a catalog module of its own** (ADR-0007), which holds the library: `messageformat` in JavaScript, `messageformat2` as published in Python.
- **Values are isolated by the output, on every side alike:** on for text that a person reads, on a screen or in an e-mail; off for text that becomes data, logs and speech. No module leaves it to its library's default: Python's is off, JavaScript's on.
- **A string value is shown first as every side shows one,** isolated or not: each line break and separator becomes a space, and the other characters that no name holds are removed, the control characters and the characters that set the direction of text, which could end its isolation or turn the message around. A value that then shows nothing takes what the component shows for a missing one ([ADR-0021](../docs/decisions/0021-values-people-write.md); [`vectors/showing.json`](../vectors/showing.json)).
- **Tags stay BCP 47's** in files and code. A module gives its library the form that the library reads.
- **Messages are formatted to strings,** not to parts.

## Fallbacks

- **A message is looked up along the owner's languages, in order, then in English** (ADR-0002).
- **A message that fails to format falls back the same way.** The failure is logged without the message's arguments, which may be personal.

## Checks, in each component's CI

1. Every file follows [`schema.json`](schema.json), and every message parses as MF2.
2. A translation uses only the variables its English source names, no message sets the `timeZone` option, and none uses `:datetime`. A catalog gives no argument's type, so a date with no function is found by the tests that format its message with a date, and by review; in the examples, whose tests give each argument's type, `tools/check.py` refuses one.
3. An ID missing from English is an error, and one missing from another language a warning.
4. The component's MF2 library, at the version it pins, passes [the working group's tests](mf2-tests/), for the syntax and the functions the component uses.
5. The example messages give [their expected strings](#the-examples-expected-strings), byte for byte, with isolation on and off, in each component's runner (ADR-0020). CI runs them on CPython, on Node, and for the robot's renderer in headless Chrome at the CI runner's version. Numbers and dates come, on a phone, from its operating system, and on the robot from the ICU of the Chromium that its image holds, which CI runs neither: they are checked on a phone, and on the Pi, in its image's Chromium, when the renderer takes its catalog module and when an image changes Chromium.

## The examples' expected strings

[`example-tests.json`](example-tests.json) holds the strings that the messages of `examples/` give, in the working group's test format, so that a component's runner checks them as it checks [that suite](#the-working-groups-tests). Each test's `description` is its message's ID, and its `locale` its catalog's language.

- **Each message has strings with isolation on and off.** A left-to-right name and a right-to-left one show what isolation adds; no other example changes with it.
- **A date or a time is a parameter of `type` `datetime`,** in [RFC 9557](https://www.rfc-editor.org/rfc/rfc9557)'s form: an instant, then its zone in brackets, such as `2026-12-17T20:35:00Z[Asia/Ho_Chi_Minh]` (§3.4), which a runner gives its library as its catalog module gives an instant in that zone. With neither an offset nor a zone, it is a floating value, given as the module gives one.
- **A translation of the examples holds every message of English's,** with its strings: the examples are every side's fixtures, so `tools/check.py` refuses one that lacks a message, where a component's check only warns (check 3).
- **An example and its strings change together.** The strings are made with JavaScript's `messageformat`, at the version that ai-app pins, and confirmed with Python's `messageformat2`, at ai-cloud's: if the two differ, the difference is settled first. `tools/check.py` refuses a message without strings, strings whose message changed, and a message that sets the `timeZone` option or uses `:datetime`; it does not format.
- **`:date` and `:time` alone give the same bytes with most options, not all.** `:date` with each `fields` and none, each with each `length` and none, and `:time` with each `precision` and none, and with `hour12` true and false, were formatted in English and Vietnamese, with isolation on and off, at the instants 2026-12-17T20:35:00Z and 2026-03-05T14:05:07Z in Asia/Ho_Chi_Minh: 34 messages, of which 29 give the same bytes in every case, and the other five differ in three ways. `length=short`, with `fields` `year-month-day`, its default, writes the year in four digits in JavaScript and in two in Python, "12/18/2026" and "12/18/26". `length=long`, with a day and its weekday and no year, `fields` `day-weekday` or `month-day-weekday`, writes the weekday whole in JavaScript and short in Python, where a weekday alone is whole in both, "Friday, December 18" and "Fri, December 18", "Thứ Sáu, 18 tháng 12" and "Thứ 6, 18 tháng 12". And `hour12=true` puts a space before Vietnamese's "SA" in JavaScript, and a narrow no-break space, U+202F, in Python. No catalog used them on 2026-12-23; a message that would takes an example first, whose strings show the difference, which is settled first (above). Isolation changed none of these strings.
- **No example names a zone,** since the two libraries name it apart. With `timeZoneStyle` `short`, JavaScript writes "3:35 AM GMT+7" and Python "3:35 AM +0700". With `long`, English agrees in each case tried, but in Vietnamese Python drops the hour's leading zero, as in "03:35 Giờ Đông Dương" and "3:35 Giờ Đông Dương", and names two zones apart, "Giờ Chuẩn Nhật Bản" and "Giờ chuẩn Nhật Bản", "Giờ Mùa Hè Anh" and "Giờ mùa hè Vương quốc Anh" (the instants 2026-12-17T20:35:00Z and 2026-07-17T20:35:00Z, in Asia/Ho_Chi_Minh, Asia/Tokyo, America/Los_Angeles, Europe/Paris, Europe/London and UTC). Without the option, the two give the same bytes in each of these cases. Only the cloud names a zone, in Python alone, so the difference reaches no reader; an example that named one would differ in one runner. So no shared string holds what the cloud writes there, and ai-cloud's own tests do, for each of its messages that names a zone.

Made on 2026-12-15 with `messageformat` 4.1.0 on Node 24.19.0 (ICU 78.3), and the same with `messageformat2` 1.1.0 and Babel 2.19.0; the date's on 2026-12-18, with the same versions; its instant's on 2026-12-19, with the same versions, on Node in UTC, and in Python with tzdata 2026.6; the zones' names on 2026-12-20, with the same versions; and the weekday's, the day's without its year, and each option's on 2026-12-23, with the same versions.

## The working group's tests

[`mf2-tests/`](mf2-tests/) holds Unicode MessageFormat's test suite, as its working group publishes it. A component's runner:

- **skips the tests whose message calls a `:test:` function.** Those functions exist only for the suite, and each implementation would have to provide them;
- **formats each test's `src`** in its `locale`, with its `params`. The defaults come from the file's `defaultTestProperties`, and `bidiIsolation` is `none` unless the test says otherwise. `default` turns the library's isolation on: `bidiIsolation: 'default'` in JavaScript, `bidi_isolation=True` in Python;
- **expects** the errors of `expErrors` when it is not empty, none otherwise, and the text of `exp` when there is one.

Measured on the tests that apply:
- `messageformat` 4.1.0, in JavaScript, passes all 434 (2026-10-30, ADR-0007);
- `messageformat2` 1.1.0, in Python, passes all 434 on strings and error types, with locales written `en_US`. It does not format to parts, so the 18 of them that expect parts (`expParts`) are not checked on parts (2026-12-11, ADR-0020).
