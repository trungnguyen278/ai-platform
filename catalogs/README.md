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
- **Numbers and dates are formatted by MF2's functions** (`:number`, `:integer`, `:datetime`…), from the runtime's CLDR data, never by hand.

[`examples/`](examples/) has an English source and its Vietnamese translation. They show plurals in English, numbers formatted in Vietnamese, and Vietnamese forms of address, which English does not need:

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
- **Tags stay BCP 47's** in files and code. A module gives its library the form that the library reads.
- **Messages are formatted to strings,** not to parts.

## Fallbacks

- **A message is looked up along the owner's languages, in order, then in English** (ADR-0002).
- **A message that fails to format falls back the same way.** The failure is logged without the message's arguments, which may be personal.

## Checks, in each component's CI

1. Every file follows [`schema.json`](schema.json), and every message parses as MF2.
2. A translation uses only the variables its English source names.
3. An ID missing from English is an error, and one missing from another language a warning.
4. The component's MF2 library, at the version it pins, passes [the working group's tests](mf2-tests/), for the syntax and the functions the component uses.
5. The example messages give the same strings, byte for byte, with isolation on and off, in each component's runner (ADR-0020). CI runs them on CPython, on Node, and for the robot's renderer in headless Chrome at the CI runner's version. Numbers and dates come, on a phone, from its operating system, and on the robot from the ICU of the Chromium that its image holds, which CI runs neither: they are checked on a phone, and on the Pi when an image changes Chromium.

## The working group's tests

[`mf2-tests/`](mf2-tests/) holds Unicode MessageFormat's test suite, as its working group publishes it. A component's runner:

- **skips the tests whose message calls a `:test:` function.** Those functions exist only for the suite, and each implementation would have to provide them;
- **formats each test's `src`** in its `locale`, with its `params`. The defaults come from the file's `defaultTestProperties`, and `bidiIsolation` is `none` unless the test says otherwise. `default` turns the library's isolation on: `bidiIsolation: 'default'` in JavaScript, `bidi_isolation=True` in Python;
- **expects** the errors of `expErrors` when it is not empty, none otherwise, and the text of `exp` when there is one.

Measured on the tests that apply:
- `messageformat` 4.1.0, in JavaScript, passes all 434 (2026-10-30, ADR-0007);
- `messageformat2` 1.1.0, in Python, passes all 434 on strings and error types, with locales written `en_US`. It does not format to parts, so the 18 of them that expect parts (`expParts`) are not checked on parts (2026-12-11, ADR-0020).
