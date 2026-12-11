# 0020 — MessageFormat 2 in Python: the published library, set alike on every side

- **Status:** Proposed
- **Date:** 2026-12-11
- **Amends:** [ADR-0007](0007-catalogs.md): its Python library (decision 3), its checks (decision 4), and its trade-off on that library.

## Context

- **ADR-0007 found Python's library behind the specification** on 2026-10-30, and had it brought up to it, upstream or in a fork, before a Python side used catalogs.
- **Its maintainer has done it since.** `messageformat2` 1.0.0 and 1.1.0 were released on 2026-11-04 (PyPI).
  - 1.1.0 is MIT, pure Python (`py3-none-any`), for Python 3.12 or later, with CLDR's data from Babel.
  - Its README says it implements the specification of LDML 49 and passes the official test suite.
- **Measured on 2026-12-11,** with a runner that follows [the catalogs' rules](../../catalogs/README.md#the-working-groups-tests), on the suite in `catalogs/mf2-tests/` (the working group's commit of 2026-08-31, still its newest under `test/`):
  - 1.1.0 passes all 434 tests that apply, on strings and error types, when locales are written `en_US`;
  - with BCP 47's `en-US`, every test fails with a `ValueError`. The library's main branch reads BCP 47 tags since 2026-11-05, in no release yet;
  - it formats [the examples](../../catalogs/examples/): English plurals, and the Vietnamese forms of address chosen by `.match $relation`.
- **Bidi isolation differs by default:**
  - the specification: the Default Bidi Strategy "MUST be the default bidirectional isolation strategy when formatting a message as a single string", and "Implementations MAY supply a bidirectional isolation strategy that performs no processing". A value of unknown direction is wrapped in U+2068 FSI and U+2069 PDI;
  - JavaScript's `messageformat` 4.1.0 and ICU 79.1's C++ isolate by default;
  - `messageformat2` 1.1.0 does not, unless asked with `bidi_isolation=True`: "Off by default, since the controls are invisible but change the string";
  - so the same message and values give different bytes in the robot's renderer and in its software, unless each side sets the option;
  - ai-app's catalog module already sets it: `text()` isolates, for the screen, and `plainText()` does not, "for text that becomes data" (ai-app 399243a).
- **Parts:** an implementation "MAY represent the result of formatting using the most appropriate data type or structure", a string or a sequence of parts (the specification's formatting output). `messageformat` 4.1.0 has `formatToParts`. `messageformat2` 1.1.0 returns strings only, so the parts that 17 of the tests that apply expect (`expParts`) are not checked in Python.
- **The other Python routes,** read 2026-12-11:
  - PyICU 2.17 does not wrap ICU's MF2, and PyPI has its source only;
  - icu4py 1.2.0 has wheels but no MF2 yet (its issue 17);
  - ICU 79.1's MF2 is still partly a technology preview;
  - ICU4X has no MF2 yet, and no Python package was found.
- **The Python sides:** ai-cloud needs Python 3.14 or later (ai-cloud ee44521, `pyproject.toml`). ai-robot's software declares 3.11 or later (ai-robot fc459a5, `software/pyproject.toml`), and the robot's Ubuntu 26.04 has Python 3.14.3 (Launchpad's `python3-defaults`).

## Decision

1. **Python reads MF2 with `messageformat2` 1.1.0 or later, as published on PyPI.**
   - Each side pins its exact version, as it pins every dependency.
   - No fork, and no patch of ours: what the library lacks is asked of it upstream, and a side takes it in a release.
2. **Each Python side's catalog module (ADR-0007, decision 3) adds two things to the library:**
   - **BCP 47 tags:** the catalogs keep BCP 47's tags (`pt-BR`). The module gives the library the form its pinned release reads (`pt_BR` for 1.1.0), and passes them unchanged once a release reads BCP 47.
   - **Bidi isolation, set by the output, never left to a library's default:**
     - on for text shown on a screen: the robot's renderer, the app, a web page;
     - off for text that becomes data, logs, e-mail and speech.
   - The JavaScript modules set `bidiIsolation` the same way (`'default'` or `'none'`), so a message and its values give the same bytes on every side.
3. **CI on each side, in addition to ADR-0007's decision 4:**
   - the working group's suite runs against the exact version of the library the side pins, with `bidi.json`'s isolation on;
   - **the examples' expected strings:** ai-platform keeps, beside `catalogs/examples/`, the strings that the example messages give with isolation on and off, in the suite's own test format, made with JavaScript's reference implementation;
   - each side's runner checks them byte for byte, as it checks the suite. Python's output and JavaScript's are thus compared, and a Python side needs no JavaScript to do it.
4. **Messages are formatted to strings only.** No side formats to parts. A side that needs parts, such as to style part of a message, needs a decision first, since Python's library has none.

## Alternatives considered

| Alternative | Why not |
|---|---|
| ADR-0007's own fix: patches upstream, or a fork | Upstream now meets the specification. A fork is a repository, releases and a name to keep; Chromium checks a snapshot in only when "effectively taking on maintenance of an unmaintained project". |
| 1.1.0 vendored, with a patch for BCP 47 tags, as pip vendors | pip records each patch, and its patches "sometimes no longer apply cleanly" at an update. A few lines in our module do the same, with no copy to keep. |
| Each library's default for isolation | Python and JavaScript would give different bytes for one message. |
| Isolation everywhere, the specification's default | The controls are invisible and change the string: in logs, searching and comparing miss them; in speech, a synthesizer has nothing to say for them; in text that becomes data, such as a name the person keeps, they go with it. |
| No isolation anywhere | A value written right to left could reorder the text around it on a screen, which isolation prevents. |
| PyICU or icu4py | Neither formats MF2, and ICU's MF2 is partly a technology preview. |
| An MF2 of our own in Python | A parser, the data model, selection, nine functions, bidi and CLDR's data, to keep up with each CLDR release. No large project was found that wrote its own in Python. |

## Consequences

- Positive:
  - a Python side may use catalogs now: ADR-0007's follow-up on Python's library is done upstream;
  - one message gives the same bytes on every side, and CI shows it;
  - an update of the library is a change of pin, checked by the suite and the examples.
- Negative / accepted trade-offs:
  - one maintainer. If releases stop while a side needs a fix, a decision then chooses between vendoring with recorded patches and a fork, both allowed by the MIT license;
  - no parts in Python;
  - ai-robot's software raises its floor from Python 3.11 to 3.12 when it takes the library;
  - Babel's CLDR data and the JavaScript runtime's may format a number or a date differently. The examples' check shows it, and a side then pins its data or the example changes.
- Follow-up:
  - the examples' expected strings in ai-platform, made with `messageformat` and confirmed with `messageformat2`;
  - ai-cloud's catalog module and runner, before `/join`; then ai-robot's software's;
  - ai-robot's renderer sets `bidiIsolation` by its output, as ai-app does.

## References

Read 2026-12-11:

- `messageformat2`: [PyPI](https://pypi.org/project/messageformat2/) (releases, license, `requires-python`, README), [its repository](https://github.com/tomasr8/messageformat2) (`bidi_isolation` in `message.py`, BCP 47 tags on its main branch, [issue 42](https://github.com/tomasr8/messageformat2/issues/42)).
- The specification: [Unicode MessageFormat, LDML 49](https://www.unicode.org/reports/tr35/tr35-messageFormat.html); [`spec/formatting.md`](https://github.com/unicode-org/message-format-wg/blob/main/spec/formatting.md) ("Formatting Output", "Handling Bidirectional Text").
- JavaScript: [messageformat](https://github.com/messageformat/messageformat) 4.1.0 (`bidiIsolation`, `formatToParts`). ICU: [79.1's release](https://github.com/unicode-org/icu/releases/tag/release-79.1) and `messageformat2.h` (`U_MF_BIDI_AUTO`).
- Python's other routes: [PyICU](https://pypi.org/project/PyICU/), [icu4py](https://pypi.org/project/icu4py/), [ICU4X](https://github.com/unicode-org/icu4x).
- [Ubuntu 26.04's `python3`](https://launchpad.net/ubuntu/resolute/+package/python3) (`python3-defaults` 3.14.3-0ubuntu2).
- Dependencies that lag: [pip's vendoring policy](https://pip.pypa.io/en/stable/development/vendoring-policy/), [Chromium's third-party code](https://chromium.googlesource.com/chromium/src/+/main/docs/adding_to_third_party.md).
- ai-app's catalog module: `src/shared/catalog/catalog.ts` at [399243a](https://github.com/trungnguyen278/ai-app/blob/399243a/src/shared/catalog/catalog.ts).
