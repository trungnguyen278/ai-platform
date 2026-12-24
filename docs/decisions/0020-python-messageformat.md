# 0020 — MessageFormat 2 in Python: the published library, set alike on every side

- **Status:** Accepted, 2026-12-15, by the coordinator after the review of #62: a technical decision, delegated to the assistant. Decision 1 follows the owner's answer of 2026-12-11 (Context).
- **Date:** 2026-12-11
- **Amends:** [ADR-0007](0007-catalogs.md)'s decisions 3 and 4 and its trade-off on Python's library: Python reads MF2 with `messageformat2` as published, which passes the working group's suite, and a gap a side needs is ours to fix first; each side sets bidi isolation by its output, and CI compares the sides' bytes.
- **Amended by:**
  - [ADR-0021](0021-values-people-write.md), in decision 2: before its output isolates a string value, a catalog module shows it as ADR-0021 has it, each line break a space, without the characters that no name holds.
  - [ADR-0031](0031-a-date-with-a-time.md), in its `Revised:` items of 2026-12-18 and 2026-12-23: the rule that they set for the examples and the check, a date with a time as two placeholders, `:date` and `:time`, and never `:datetime`, binds every catalog of every side, the phone's included, as a decision of its own.
- **Revised:** 2026-12-18, for the examples' first date: the difference that the trade-offs foresee between Babel's data and Node's showed in a date with a time, which `:datetime` joins with "at" in JavaScript, where ICU takes CLDR's `atTime` pattern, and with a comma in Python, where Babel has only the plain one. So a message gives a date with a time as two placeholders, `:date` and `:time`, which its own words join, and the examples hold one ([catalogs](../../catalogs/README.md#messages)); each alone gives the same bytes on both sides. 2026-12-19, after the review of #71, for an instant, which each library formats in a time zone of its own, JavaScript's in the host's and Python's in the value's offset: the catalog module gives each instant with its zone, the reader's as far as its side knows it, as a date/time override option of the value, and no message sets `timeZone`, which Fluent keeps for developers; a floating value is given so that it shows as written. The examples' instant is in a zone that moves its date ([catalogs](../../catalogs/README.md#messages)). 2026-12-21, after the review of #75, for a zone's name: a text whose reader may be in another zone, as the cloud's e-mails, notifications and join page, names its zone with `timeZoneStyle` `long`, and no other text does ([catalogs](../../catalogs/README.md#messages)). The two libraries write a zone's name apart, so no example holds one, and ai-cloud's own tests, instead of decision 3's shared strings, hold what its messages that name a zone give. 2026-12-23, before a Python side's first message with a date: the difference has the libraries' documented reasons, not only a measured one. CLDR has an API join a date and a time by default with its `atTime` pattern, which ICU's pattern generator, and so `Intl.DateTimeFormat`, takes, while Babel holds only the standard one; and on a phone the pattern is the operating system's. So no message uses `:datetime`, which check 2 refuses on every side, as `tools/check.py` does in the examples ([catalogs](../../catalogs/README.md#messages)). 2026-12-23, after the review of #88, for the item of 2026-12-18's "each alone gives the same bytes on both sides": it holds for most options, not all. `:date` with `length=short`, and `fields` `year-month-day`, its default, writes the year in four digits in JavaScript and in two in Python; with `length=long`, a day with its weekday and no year has the weekday whole in JavaScript and short in Python, where a weekday alone is whole in both; and `:time` with `hour12=true` puts a narrow no-break space before Vietnamese's "SA" in Python, where JavaScript puts a space. So a message that uses an option takes an example first, whose strings show whether the two agree, and the catalogs name the options measured ([catalogs](../../catalogs/README.md#the-examples-expected-strings)).

## Context

- **ADR-0007 found Python's library behind the specification** on 2026-10-30, and had it brought up to it, upstream or in a fork, before a Python side used catalogs.
- **Its maintainer has since released versions that pass the working group's suite,** though not the whole specification by his own account:
  - `messageformat2` 1.0.0 and 1.1.0 were released on 2026-11-04, an hour apart, and 1.1.0 is still the newest on 2026-12-15 (PyPI);
  - 1.1.0 is MIT, pure Python (`py3-none-any`), for Python 3.12 or later, with CLDR's data from Babel;
  - its README says it implements the specification of LDML 49 and passes the official test suite;
  - its issue 42, "Update the implementation to the published Unicode MessageFormat specification", is still open. Its maintainer wrote there on 2026-11-14: "I did update parts of these but I'm sure there is stuff that I missed."
- **Measured on 2026-12-11,** with a runner that follows [the catalogs' rules](../../catalogs/README.md#the-working-groups-tests), on the suite in `catalogs/mf2-tests/` (the working group's commit of 2026-08-31, still its newest under `test/`):
  - 1.1.0 passes all 434 tests that apply, on strings and error types, when locales are written `en_US`. This decision rests on that measure, not on the library meeting the whole specification;
  - with BCP 47's `en-US`, every test fails with a `ValueError`. The library's main branch reads BCP 47 tags since 2026-11-05, in no release yet;
  - it formats [the examples](../../catalogs/examples/): English plurals, and the Vietnamese forms of address chosen by `.match $relation`.
- **Isolation came with 1.1.0, off unless asked:** 1.0.0 had no isolation, and no option for it. 1.1.0, an hour later, added `bidi_isolation`, a boolean, `False` unless set ("Make bidi isolation opt-in", f74dc2b3, which replaced a `"default"` or `"none"` form that no release had). 1.1.0 tests it for truth without checking its type: a side that passes `"none"`, as the suite and JavaScript spell it, gets isolation on.
- **Bidi isolation differs by default:**
  - the specification: the Default Bidi Strategy "is primarily intended for use in plain-text strings, where markup or other mechanisms are not available", and "MUST be the default bidirectional isolation strategy when formatting a message as a single string". "Implementations MAY supply a bidirectional isolation strategy that performs no processing". A value of unknown direction is wrapped in U+2068 FSI and U+2069 PDI;
  - JavaScript's `messageformat` 4.1.0 and ICU 79.1's C++ isolate by default;
  - `messageformat2` 1.1.0 does not, unless asked with `bidi_isolation=True`: "Off by default, since the controls are invisible but change the string". That default departs from the specification's MUST;
  - so the same message and values give different bytes in the robot's renderer and in its software, unless each side sets the option;
  - ai-app's catalog module already sets it: `text()` isolates, for the screen, and `plainText()` does not, "for text that becomes data" (ai-app 399243a).
- **Where the bytes are made:** a Python side runs CPython with Babel's data. ai-app's runner, `tests/shared/mf2-suite.test.ts`, runs in Jest on Node, and the app runs on Hermes on a phone (ai-app c08b8cd):
  - ai-app installs FormatJS's `Intl.getCanonicalLocales`, `Intl.Locale` and `Intl.PluralRules`, at pinned versions and with the catalogs' plural data, on Node and on the phone alike (`src/shared/catalog/intl.ts`);
  - `messageformat` 4.1.0 formats numbers and dates with `Intl.NumberFormat` and `Intl.DateTimeFormat`, which stay Hermes's on a phone. Hermes takes them from the operating system, "at the cost of some variance in behaviours across Android and iOS platforms", including "between different versions of Android" (Hermes, `doc/IntlAPIs.md`);
  - ai-app runs no test on a phone. Its review checklist has a change that touches `Intl` tried on a phone.
- **The robot's renderer** formats in JavaScript too (ADR-0007), in Chromium, which an Ubuntu Frame kiosk shows on the Pi (ai-robot ADR-0006 and ADR-0017, at bc5c51c). Nothing formats there yet:
  - Chromium formats numbers and dates with its own ICU. V8's `Intl` "adds a dependency on ICU" (V8's i18n documentation), and Ubuntu's Chromium snap keeps the ICU that Chromium bundles, shipping its data, `icudtl.dat` (the snap's `args.gn` and `snapcraft.yaml`, branch `stable`). That data changes with Chromium's version;
  - the robot's image holds the snap from refreshing, so its Chromium changes only with the image (ai-robot ADR-0014, decision 1);
  - ai-robot's CI runs the renderer's tests in headless Google Chrome on GitHub's runner (ai-robot `.github/workflows/ui.yml`), at the runner's version, not the image's.
- **Parts:** an implementation "MAY represent the result of formatting using the most appropriate data type or structure", a string or a sequence of parts (the specification's formatting output). `messageformat` 4.1.0 has `formatToParts`. `messageformat2` 1.1.0 returns strings only, so the parts that 18 of the tests that apply expect (`expParts`) are not checked in Python.
- **The other Python routes,** read 2026-12-11:
  - PyICU 2.17 does not wrap ICU's MF2, and PyPI has its source only;
  - icu4py 1.2.0 has wheels but no MF2 yet (its issue 17);
  - ICU 79.1's MF2 is still partly a technology preview;
  - ICU4X has no MF2 yet, and no Python package was found.
- **The Python sides:** ai-cloud needs Python 3.14 or later (ai-cloud ee44521, `pyproject.toml`). ai-robot's software declares 3.11 or later (ai-robot fc459a5, `software/pyproject.toml`), and the robot's Ubuntu 26.04 has Python 3.14.3 (Launchpad's `python3-defaults`).
- **The owner's answer, 2026-12-11:** asked whether to wait for upstream, the owner chose our own fix first, since a fix sent upstream would not come back soon. A fix may go upstream too, under the owner's account, if its review can be followed through.

## Decision

1. **Python reads MF2 with `messageformat2` 1.1.0 or later, as published on PyPI.**
   - Each side pins its exact version, as it pins every dependency.
   - **A gap a side needs, we fix first,** as the owner chose, and no side waits on a release for it:
     - in the side's catalog module, where the fix fits around the library, as for BCP 47 tags (decision 2);
     - otherwise, the side vendors its pinned release with each patch recorded, as pip vendors. At each update of the pin, each patch is checked again, and dropped once the release has it.
   - A fix goes upstream as well only with the owner's approval, under the owner's account.
2. **Each Python side's catalog module (ADR-0007, decision 3) adds two things to the library:**
   - **BCP 47 tags:** the catalogs keep BCP 47's tags (`pt-BR`). The module gives the library the form that its pinned release reads: `pt_BR` for 1.1.0, the tag itself for a release that reads BCP 47.
   - **Bidi isolation, set by the output, never left to a library's default:**
     - on for text that a person reads: on a screen (the robot's renderer, the app, a web page), and in e-mail, often read as plain text, the case the specification names;
     - off for text that becomes data, logs and speech.
   - The JavaScript modules set `bidiIsolation` the same way (`'default'` or `'none'`).
3. **CI on each side, in addition to ADR-0007's decision 4:**
   - the working group's suite runs against the exact version of the library the side pins, with `bidi.json`'s isolation on;
   - **the examples' expected strings:** ai-platform keeps, beside `catalogs/examples/`, the strings that the example messages give with isolation on and off, in the suite's own test format, made with JavaScript's reference implementation;
   - each side's runner checks them byte for byte, as it checks the suite. Python's output and JavaScript's are thus compared, and a Python side needs no JavaScript to do it;
   - **what that shows:** the same bytes on CPython with the pinned `messageformat2` and Babel, on Node with `messageformat` and ai-app's pinned plural rules, and, once the robot's renderer has its catalog module, in headless Chrome at the version of ai-robot's CI runner. Numbers and dates on a phone come from its operating system, which CI does not run: they are checked where ai-app's review tries a change on a phone. On the robot they come from the ICU of the Chromium that its image holds, which CI does not run either: they are checked on the Pi, in that Chromium, when the renderer takes its catalog module and when an image changes Chromium's version.
4. **Messages are formatted to strings only.** No side formats to parts. A side that needs parts, such as to style part of a message, needs a decision first, since Python's library has none.

## Alternatives considered

| Alternative | Why not |
|---|---|
| ADR-0007's own fix: patches upstream before use, or a fork | The published library passes the working group's suite, so there is nothing to wait for. A gap found later is ours to fix first (decision 1). A fork is a repository, releases and a name to keep; Chromium checks a snapshot in only when "effectively taking on maintenance of an unmaintained project". |
| Waiting for an upstream release for each gap | The owner chose our own fix first, on 2026-12-11, since a fix sent upstream would not come back soon. |
| 1.1.0 vendored now, with a patch for BCP 47 tags, as pip vendors | pip's patches "sometimes no longer apply cleanly" at an update. A few lines in our module do the same, with no copy to keep. Vendoring stays for a gap that a module cannot fix around the library (decision 1). |
| Each library's default for isolation | Python and JavaScript would give different bytes for one message. |
| Isolation everywhere, the specification's default | The controls are invisible and change the string: in logs, searching and comparing miss them; in speech, a synthesizer has nothing to say for them; in text that becomes data, such as a name the person keeps, they go with it. |
| No isolation anywhere | A value written right to left could reorder the text around it on a screen, which isolation prevents. |
| PyICU or icu4py | Neither formats MF2, and ICU's MF2 is partly a technology preview. |
| An MF2 of our own in Python | A parser, the data model, selection, nine functions, bidi and CLDR's data, to keep up with each CLDR release. No large project was found that wrote its own in Python. |

## Consequences

- Positive:
  - a Python side may use catalogs now: the published library passes the working group's suite, the measure ADR-0007 set for it;
  - CI shows that one message gives the same bytes in Python and in JavaScript on Node, with isolation on and off;
  - an update of the library is a change of pin, checked by the suite and the examples. The exact pins and the byte check catch a release that changes a default or an option, and an option given in a form that the library does not read, such as `"none"` for 1.1.0's `bidi_isolation`.
- Negative / accepted trade-offs:
  - one maintainer, and the library may still miss parts of the specification (its issue 42). A gap a side needs is ours to fix (decision 1). If releases stop altogether, a decision chooses between going on with recorded patches and a fork, both allowed by the MIT license;
  - no parts in Python;
  - ai-robot's software raises its floor from Python 3.11 to 3.12 when it takes the library;
  - Babel's CLDR data and Node's may format a number or a date differently. The examples' check shows it, and the side pins its data or the example changes;
  - on a phone, Hermes formats numbers and dates with the operating system's data, which varies with its version and which no side can pin. CI does not see it;
  - on the robot, Chromium formats them with its own ICU, which changes with each Chromium that an image brings. CI's headless Chrome is the runner's, not the image's, so a check on the Pi follows each such image.
- Follow-up:
  - the examples' expected strings in ai-platform, made with `messageformat` and confirmed with `messageformat2`;
  - ai-cloud's catalog module and runner, before `/join`; then ai-robot's software's;
  - ai-robot's renderer: a catalog module that sets `bidiIsolation` by its output, as ai-app's does; its runner in ai-robot's CI; and, in ai-robot's review checklist, the check on the Pi in the image's Chromium (decision 3).

## References

Read 2026-12-11:

- `messageformat2`: [PyPI](https://pypi.org/project/messageformat2/) (releases, license, `requires-python`, README), [its repository](https://github.com/tomasr8/messageformat2) (`bidi_isolation` in `message.py`, BCP 47 tags on its main branch, [issue 42](https://github.com/tomasr8/messageformat2/issues/42)).
- The specification: [Unicode MessageFormat, LDML 49](https://www.unicode.org/reports/tr35/tr35-messageFormat.html); [`spec/formatting.md`](https://github.com/unicode-org/message-format-wg/blob/main/spec/formatting.md) ("Formatting Output", "Handling Bidirectional Text").
- JavaScript: [messageformat](https://github.com/messageformat/messageformat) 4.1.0 (`bidiIsolation`, `formatToParts`). ICU: [79.1's release](https://github.com/unicode-org/icu/releases/tag/release-79.1) and `messageformat2.h` (`U_MF_BIDI_AUTO`).
- Python's other routes: [PyICU](https://pypi.org/project/PyICU/), [icu4py](https://pypi.org/project/icu4py/), [ICU4X](https://github.com/unicode-org/icu4x).
- [Ubuntu 26.04's `python3`](https://launchpad.net/ubuntu/resolute/+package/python3) (`python3-defaults` 3.14.3-0ubuntu2).
- Dependencies that lag: [pip's vendoring policy](https://pip.pypa.io/en/stable/development/vendoring-policy/), [Chromium's third-party code](https://chromium.googlesource.com/chromium/src/+/main/docs/adding_to_third_party.md).
- ai-app's catalog module: `src/shared/catalog/catalog.ts` at [399243a](https://github.com/trungnguyen278/ai-app/blob/399243a/src/shared/catalog/catalog.ts).

Read 2026-12-15:

- `messageformat2`: PyPI's upload times of 1.0.0 and 1.1.0; [issue 42](https://github.com/tomasr8/messageformat2/issues/42)'s comment of 2026-11-14; `message.py` at [v1.0.0](https://github.com/tomasr8/messageformat2/tree/v1.0.0) (no `bidi_isolation`), [dfac903](https://github.com/tomasr8/messageformat2/commit/dfac9037f839d444d06407bfcdf943039e9a1e0c) (its string form, after v1.0.0), [f74dc2b3](https://github.com/tomasr8/messageformat2/commit/f74dc2b3cd52d6ffcdb5fad3971d42ecda1138a7), and `runtime.py` at [v1.1.0](https://github.com/tomasr8/messageformat2/tree/v1.1.0) (`if not ctx.bidi_isolation`).
- The specification: `spec/formatting.md`, the Default Bidi Strategy.
- Hermes: [`doc/IntlAPIs.md`](https://github.com/facebook/hermes/blob/main/doc/IntlAPIs.md).
- Chromium: [V8's i18n documentation](https://v8.dev/docs/i18n); [Ubuntu's Chromium snap](https://code.launchpad.net/~chromium-team/chromium-browser/+git/snap-from-source/+ref/stable), branch `stable` (`args.gn`, `snapcraft.yaml`).
- ai-robot at [bc5c51c](https://github.com/trungnguyen278/ai-robot/tree/bc5c51c): ADR-0006 (the renderer), ADR-0014 (the image holds its snaps), ADR-0017 (Ubuntu Frame and Chromium), and `.github/workflows/ui.yml` (headless Chrome).
- ai-app at [c08b8cd](https://github.com/trungnguyen278/ai-app/tree/c08b8cd): `src/shared/catalog/intl.ts`, `tests/shared/mf2-suite.test.ts`, its review checklist (`.claude/skills/review/SKILL.md`), and `messageformat` 4.1.0's `lib/functions/` (`Intl.NumberFormat`, `Intl.DateTimeFormat`).
