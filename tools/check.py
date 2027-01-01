# SPDX-License-Identifier: MIT
"""Check the protocols: every schema is valid JSON Schema, its patterns keep to ADR-0010,
each keyword of one type has its type declared as Ajv's strictTypes asks, and each
uniqueItems has its bounds beside it, and the definitions that two schemas share are alike;
every example has its protocol's shape (each entry a
note, a message, audio, or an HTTP request and its answer), follows its schema, whose patterns
are read as ECMA-262 reads them, holds only JSON that every side can hold (ADR-0014), and
gives an install's `progress` only as its cloud link reads it, and Drop In only from the
cloud link 3.15; each
protocol's README names the version of its schema's title, as the root README's table does,
each message of its tables has a definition of its own in its sender's, and its tables of
fields list those of the schema; each session of the cloud link's examples was made when its
`hello`s say, and its cloud's `hello` names the major of the device's and no minor above its;
no `hello` names a minor above its protocol's; each side numbers its messages upwards in a
session, but on the cloud link, whose receiver ignores a duplicate; an app example's devices
report their `update` as the cloud link that it names for each carries it; and a new minor
version still accepts the examples of the version before it.
Check the test vectors, against the check's own reading of ADR-0014, SemVer, the choice of a
release, a phase's bucket and what a side shows of a value (ADR-0021), and against the
schemas; and the catalogs: their schema, their examples, whose translations hold English's
messages, none setting the `timeZone` option nor using `:datetime`, each with the strings that
it gives, and the copy of MF2's test suite.

    python tools/check.py

`python -m unittest discover tools` runs it on a planted tree (tools/test_check.py), so that
no check is left out of `main` unseen.

Needs `jsonschema` (pip install jsonschema) and, for the compatibility check, the
repository's tags (in CI: fetch-depth 0).
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import sys
import unicodedata
import warnings
from collections import Counter
from collections.abc import Iterator
from datetime import datetime, timezone
from itertools import takewhile
from pathlib import Path
from typing import Any, NamedTuple, NoReturn

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r"version (\d+)\.(\d+)")  # in each schema's title (CONTRIBUTING.md, rule 3)
TAG = re.compile(r"^(?P<name>[a-z]+)/v(?P<major>\d+)\.(?P<minor>\d+)$")


def ecma_end(pattern: str) -> str:
    r"""`pattern` for Python's `re`, whose `$` also matches before a last newline: JSON
    Schema's patterns are ECMA-262's, whose `$` matches at the very end only, as Python's `\Z`
    does. Only a final `$`, unescaped, is an anchor here: ADR-0010 allows no other. ai-cloud
    and ai-robot read patterns with the same function."""
    body = pattern.removesuffix("$")
    if body == pattern:
        return pattern
    backslashes = len(body) - len(body.rstrip("\\"))
    return pattern if backslashes % 2 else body + r"\Z"


def with_ecma_ends(node: Any) -> Any:
    """A copy of `node`, a schema, whose regular expressions end where ECMA-262 ends them:
    its patterns, and the keys of its patternProperties, found as `schema_patterns` finds
    them. jsonschema reads them with Python's `re`, in `pattern` and `patternProperties` and
    in the lookups of `additionalProperties` and `unevaluatedProperties`, and takes no other
    engine (python-jsonschema#1142): only a copy of the schema reaches all four."""
    if isinstance(node, list):
        return [with_ecma_ends(value) for value in node]
    if not isinstance(node, dict):
        return node
    copy: dict[str, Any] = {}
    for key, value in node.items():
        if key == "pattern" and isinstance(value, str):
            copy[key] = ecma_end(value)
        elif key == "patternProperties" and isinstance(value, dict):
            copy[key] = {
                ecma_end(expression): with_ecma_ends(subschema)
                for expression, subschema in value.items()
            }
        else:
            copy[key] = with_ecma_ends(value)
    return copy


def senders_of(schema: dict[str, Any]) -> list[str]:
    """The senders of the schema's messages, by its `from_<sender>` definitions."""
    return [name.removeprefix("from_") for name in schema.get("$defs", {})
            if name.startswith("from_")]


def validators(schema: dict[str, Any]) -> dict[str, Draft202012Validator]:
    """One validator per sender, for the `from_<sender>` definitions of the schema, each
    reading its patterns as ECMA-262 does."""
    ecma = with_ecma_ends(schema)
    return {
        sender: Draft202012Validator({**ecma, "$ref": f"#/$defs/from_{sender}"})
        for sender in senders_of(schema)
    }


def check_examples(where: str, examples: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    """Problems with the messages of `examples`, against `schema`."""
    by_sender = validators(schema)
    problems = []
    for step in examples.get("messages", []):
        if "message" not in step:
            continue  # a note, audio, or a request or an answer without content
        sender = step.get("from")
        if sender not in by_sender:
            problems.append(f"{where}: no `from_{sender}` in the schema")
            continue
        for error in by_sender[sender].iter_errors(step["message"]):
            problems.append(f"{where}: {error.message} (at {list(error.absolute_path)})")
    return problems


# Values that the examples' check must accept, and must refuse, against the schema beside
# each: ECMA-262's `$` matches at the very end only (ECMA-262, §22.2.2.4), where Python's also
# matches before a last newline. The JSON Schema Test Suite has the second case, in
# optional/ecmascript-regex.json.
PLANTED_VALUES: tuple[tuple[dict[str, Any], Any, bool], ...] = (
    ({"pattern": "^[a-z]+$"}, "vi", True),
    ({"pattern": "^[a-z]+$"}, "vi\n", False),
    ({"pattern": "^cost\\$"}, "cost$", True),  # an escaped dollar is a dollar
    ({"pattern": "^a\\\\$"}, "a\\\n", False),  # an escaped backslash, then the end
    ({"anyOf": [{"pattern": "^[a-z]+$"}]}, "vi\n", False),
    # Properties named `pattern` and `patternProperties`, whose values are subschemas.
    (
        {"properties": {"pattern": {"pattern": "^[a-z]+$"}, "patternProperties": True}},
        {"pattern": "vi\n"},
        False,
    ),
    ({"patternProperties": {"^[a-z]+$": {}}, "additionalProperties": False}, {"vi\n": 1}, False),
    ({"patternProperties": {"^x": {"pattern": "^[a-z]+$"}}}, {"x": "vi\n"}, False),
)


def check_reading() -> list[str]:
    """Problems with how the examples' check reads a schema's patterns: it must accept and
    refuse the planted values."""
    problems = []
    for schema, value, valid in PLANTED_VALUES:
        exchange = {"messages": [{"from": "planted", "message": value}]}
        refused = check_examples("planted", exchange, {"$defs": {"from_planted": schema}})
        if bool(refused) == valid:
            verb = "refuses" if valid else "accepts"
            problems.append(f"tools/check.py: {verb} {value!r} against {schema}")
    return problems


# The cloud's fields of a device's `update` in the app API; the others are the device's, as it
# reports them on the cloud link. From the cloud link 3.9, the cloud gives `actions` to a device
# whose latest hello carries `update`, and a device reports `channels` and an install's
# `waiting_for`; before, none of them (protocols/app/README.md, Reading a home's devices).
CLOUD_UPDATE_FIELDS = {"required", "actions", "notes"}
LINK_FIELDS = ("actions", "channels", "waiting_for")
ACTIONS_FROM_LINK = (3, 9)


def devices_in(value: Any) -> Iterator[dict[str, Any]]:
    """The devices anywhere in a message of the app API: each object with `connected`, which
    `$defs/device` requires, as `$defs/from_cloud` dispatches it. Every check of a device finds
    it so."""
    if isinstance(value, dict):
        if "connected" in value:
            yield value
        value = list(value.values())
    for item in value if isinstance(value, list) else []:
        yield from devices_in(item)


def app_devices(examples: dict[str, Any]) -> Iterator[tuple[int, dict[str, Any]]]:
    """The devices in an app example's messages, each with the index of its message."""
    for index, step in enumerate(examples.get("messages", [])):
        for device in devices_in(step.get("message")):
            yield index, device


def cloud_link_of(examples: dict[str, Any], device: dict[str, Any]) -> Any:
    """The cloud link by which an app example's `cloud_link` says the cloud gives `device`'s
    fields, by its `id`, or None when it names none."""
    links, name = examples.get("cloud_link"), device.get("id")
    return links.get(name) if isinstance(links, dict) and isinstance(name, str) else None


def link_problems(where: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the devices' `update` in an app example's messages, against the
    cloud link by which its `cloud_link` says the cloud gives each device's fields, by its `id`,
    which it must name for
    each device that reports its updates."""
    problems = []
    for _, record in app_devices(examples):
        if not isinstance(record.get("update"), dict):
            continue
        update, device, link = record["update"], record.get("id"), cloud_link_of(examples, record)
        install = update.get("install") if isinstance(update.get("install"), dict) else {}
        if not set(update) - CLOUD_UPDATE_FIELDS:
            problems += [f"{where}: {device} has `actions`, but reports no updates of its own"
                         for field in ["actions"] if field in update]
        elif not isinstance(link, str) or not re.fullmatch(r"[0-9]+\.[0-9]+", link):
            problems.append(f"{where}: {device} reports its updates, but `cloud_link` names no "
                            f"version for it")
        elif tuple(int(part) for part in link.split(".")) >= ACTIONS_FROM_LINK:
            problems += [f"{where}: {device} reports its updates on the cloud link {link}, but has "
                         f"no `actions`" for field in ["actions"] if field not in update]
        else:
            problems += [f"{where}: {device} has `{field}`, which the cloud link {link} does not "
                         f"carry" for field in LINK_FIELDS if field in update or field in install]
    return problems


def app_device(links: Any, **fields: Any) -> dict[str, Any]:
    """A planted app example: the cloud gives the device `d`, with `fields`, in a page, and
    `links` as its `cloud_link`."""
    return {"cloud_link": links, "messages": [{"from": "cloud", "message": {
        "devices": [{"id": "d", "connected": True, **fields}], "next_page_token": ""}}]}


# App examples that the check of their devices' cloud link must refuse, on each side of 3.9: one
# of 3.9 without `actions`, as updates.json was; one of 3.8 with `actions`, one with `channels`,
# whose install is null, which the schema refuses, and one with an install's `waiting_for`; one
# that names no cloud link, one that names it as one version for all, as it was, one for
# another device, and one in another form; and one that gives `actions` to a device that
# reports no updates of its own.
PLANTED_DEVICE_UPDATE = {"required": False, "channel": "stable", "automatic": False}
PLANTED_ACTIONS = {**PLANTED_DEVICE_UPDATE, "actions": ["install"]}
PLANTED_LINKS: tuple[dict[str, Any], ...] = (
    app_device({"d": "3.9"}, update=PLANTED_DEVICE_UPDATE),
    app_device({"d": "3.8"}, update=PLANTED_ACTIONS),
    app_device({"d": "3.8"}, update={**PLANTED_DEVICE_UPDATE, "channels": ["stable"],
                                     "install": None}),
    app_device({"d": "3.8"}, update={**PLANTED_DEVICE_UPDATE,
                                     "install": {"state": "waiting", "waiting_for": "idle"}}),
    {"messages": app_device({}, update=PLANTED_ACTIONS)["messages"]},
    app_device("3.9", update=PLANTED_ACTIONS),
    app_device({"e": "3.9"}, update=PLANTED_ACTIONS),
    app_device({"d": "3.9.0"}, update=PLANTED_ACTIONS),
    app_device({"d": "3.9"}, update={"required": True, "actions": ["install"]}),
)


def check_linking() -> list[str]:
    """Problems with how the check reads the cloud link of an app example's devices: it must
    refuse the planted examples."""
    return [f"tools/check.py: accepts the planted example {example}"
            for example in PLANTED_LINKS if not link_problems("planted", example)]


class Feature(NamedTuple):
    """A feature that a minor of the cloud link brings: whose its fields are, as its problems
    name them; the version that brings it; the field of a device that carries it, in its `hello`
    and its `device.changed`, in the `choices` of the cloud's `hello`, and in a device of the app
    API; and the cloud's request of it."""
    owner: str
    since: tuple[int, int]
    field: str
    request: str


# The features that come with a minor of the cloud link after 3.14, each in all of its messages
# and fields, which LATER_FEATURES lists. Drop In comes with 3.15 (protocols/cloud/README.md,
# Drop In): a device's `drop_in`, in its `hello` and its `device.changed`, the cloud's
# `drop_in.configure`, the `drop_in` of its `conversation.start` and of its `hello`'s `choices`.
# Set-up on request comes with 3.16 (Opening set-up): a device's `setup`, in its `hello` and its
# `device.changed`, and the cloud's `setup.open`. In the app API, a device has each field only
# from a device whose `cloud_link` is the feature's version or later.
LATER_FEATURES = (
    Feature("the Drop In's", (3, 15), "drop_in", "drop_in.configure"),
    Feature("set-up's", (3, 16), "setup", "setup.open"),
)


# A device's `kind`, `model` and `software`, which its `hello` on the cloud link requires, and
# its `update`, whose `required` the cloud knows from that `hello`, are absent until its first
# `hello`, and given from it (protocols/app/README.md, Reading a home's devices). So is the field
# of each later feature, such as `drop_in`, which only the device's `hello` or its later
# messages bring (LATER_FEATURES, below): a device that has it has had its first `hello`.
FIRST_HELLO_FIELDS = ("kind", "model", "software", "update")


def listed(fields: list[str]) -> str:
    """`fields` as a sentence lists them: `a`, `b` and `c`."""
    names = [f"`{field}`" for field in fields]
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def first_hello_problems(where: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the fields of a device's first `hello` in an app example's messages: a
    device that gives one of FIRST_HELLO_FIELDS, or the field of a later feature, gives all of
    FIRST_HELLO_FIELDS."""
    problems = []
    brought = (*FIRST_HELLO_FIELDS, *(feature.field for feature in LATER_FEATURES))
    for index, device in app_devices(examples):
        given = [field for field in brought if field in device]
        missing = [field for field in FIRST_HELLO_FIELDS if field not in device]
        if given and missing:
            problems.append(f"{where}: messages[{index}] gives {device.get('id')} "
                            f"{listed(given)} of its first `hello`, but not {listed(missing)}")
    return problems


# App examples whose devices' fields of their first `hello` the check must accept, and refuse.
# It accepts a device that gives all four, alone or in a page; one that gives none, as a device
# just registered does; and a member, whose `kind` is not a device's. It refuses a device that
# lacks any one of them, as drop-in.json's lacked `update`, in a page too; one that gives its
# `update` alone; and one that gives none of them but the field of a later feature, such as
# `drop_in`, which it accepts beside all four.
GREETED = {"id": "d", "kind": "robot", "model": "m", "software": "0.1.0", "connected": True,
           "create_time": "2026-12-24T00:00:00Z", "update": {"required": False}}
PLANTED_FIRST_HELLOS: tuple[tuple[dict[str, Any], bool], ...] = tuple(
    ({"messages": [{"from": "cloud", "message": message}]}, valid)
    for message, valid in (
        (GREETED, True),
        ({"devices": [GREETED, GREETED], "next_page_token": ""}, True),
        ({field: value for field, value in GREETED.items() if field not in FIRST_HELLO_FIELDS},
         True),
        ({"id": "m", "kind": "account", "display_name": "Linh"}, True),
        ({**GREETED, **{feature.field: {} for feature in LATER_FEATURES}}, True),
        *(({field: value for field, value in GREETED.items() if field != left}, False)
          for left in FIRST_HELLO_FIELDS),
        ({"devices": [GREETED, {field: value for field, value in GREETED.items()
                                if field != "update"}], "next_page_token": ""}, False),
        ({field: value for field, value in GREETED.items()
          if field not in FIRST_HELLO_FIELDS[:3]}, False),
        *(({**{field: value for field, value in GREETED.items()
                if field not in FIRST_HELLO_FIELDS}, feature.field: {}}, False)
          for feature in LATER_FEATURES),
    ))


def check_first_hellos() -> list[str]:
    """Problems with the check of a device's fields of its first `hello`: it must accept and
    refuse the planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example {example}"
        for example, valid in PLANTED_FIRST_HELLOS
        if bool(first_hello_problems("planted", example)) == valid
    ]


# A session's ID is a UUID of version 7 (protocols/cloud/README.md, Conventions), which begins
# with the instant it was made, in milliseconds of Unix time (RFC 9562, §5.7).
UUID_V7 = re.compile(r"([0-9a-f]{8})-([0-9a-f]{4})-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                     re.IGNORECASE)


def made_at(value: Any) -> datetime | None:
    """The instant that a UUID of version 7 was made, or None for any other value."""
    match = UUID_V7.fullmatch(value) if isinstance(value, str) else None
    return (datetime.fromtimestamp(int(match[1] + match[2], 16) / 1000, timezone.utc)
            if match else None)


def sent_at(value: Any) -> datetime | None:
    """An instant of the cloud link, in UTC, or None for any other value, which its schema
    refuses."""
    try:
        sent = datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return sent if sent is not None and sent.tzinfo is not None else None


def session_problems(where: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the sessions of a cloud example, against the times of its `hello`s, in
    which the sides' clocks agree: the cloud makes a new session when it answers a device's
    `hello`, so its ID holds an instant between that `hello`'s `time` and the cloud's own; and a
    session that a `hello` resumes, or asks to resume, was made before it. Each session's ID is
    of version 7, which holds that instant."""
    problems: list[str] = []
    asked: datetime | None = None
    for index, step in enumerate(examples.get("messages", [])):
        message = step.get("message") if isinstance(step, dict) else None
        if not isinstance(message, dict) or message.get("type") != "hello":
            continue
        entry, sent = f"{where}: messages[{index}]", sent_at(message.get("time"))
        if step.get("from") == "device":
            asked, resume = sent, message.get("resume")
            if isinstance(resume, dict):
                made = made_at(resume.get("session"))
                problems += ([f"{entry} resumes a session whose ID is not of version 7"]
                             if made is None else
                             [f"{entry} resumes a session made after its time"]
                             if sent is not None and made > sent else [])
            continue
        made = made_at(message.get("session"))
        if made is None:
            problems.append(f"{entry} gives a session whose ID is not of version 7")
        elif sent is not None and made > sent:
            problems.append(f"{entry} gives a session made after its time")
        elif not message.get("resumed") and asked is not None and made < asked:
            problems.append(f"{entry} opens a session made before the device's hello")
    return problems


# Cloud examples that the check of their sessions must accept, and refuse. It accepts a new
# session made between the two `hello`s, or at the time of either, a session resumed after its
# device's `hello`, and times that the schema refuses, which it leaves to the schema; and it
# refuses a session made after the cloud's `hello`, a new one made before the device's, one
# resumed after the cloud's `hello`, a device's `hello` that asks for a session made after it,
# and IDs of version 4.
PLANTED_SESSION = "01a28c74-e2a0-7c58-9d2e-6f1a3b5c8e40"  # made at 2026-12-19T04:00:00.160Z


def planted_hellos(device: str, cloud: str, resumed: bool = False, asked: str | None = None,
                   session: str = PLANTED_SESSION) -> dict[str, Any]:
    """A planted cloud example: a device's `hello` at `device`, which asks to resume the
    session `asked` if one is given, and the cloud's at `cloud`, which gives `session`."""
    resume = {"resume": {"session": asked, "received": 0}} if asked else {}
    return {"messages": [
        {"from": "device", "message": {"type": "hello", "time": device, **resume}},
        {"note": "The cloud answers."},
        {"from": "cloud", "message": {"type": "hello", "session": session, "resumed": resumed,
                                      "time": cloud}}]}


PLANTED_SESSIONS: tuple[tuple[dict[str, Any], bool], ...] = (
    (planted_hellos("2026-12-19T04:00:00.100Z", "2026-12-19T04:00:00.200Z"), True),
    (planted_hellos("2026-12-19T04:00:00.160Z", "2026-12-19T04:00:00.160Z"), True),
    (planted_hellos("2026-12-19T05:00:00.100Z", "2026-12-19T05:00:00.160Z", True,
                    PLANTED_SESSION), True),
    (planted_hellos("2026-12-19T04:00:00.200", "soon"), True),
    (planted_hellos("2026-12-19T04:00:00.100Z", "2026-12-19T04:00:00.159Z"), False),
    (planted_hellos("2026-12-19T04:00:00.161Z", "2026-12-19T04:00:00.200Z"), False),
    (planted_hellos("2026-12-19T03:00:00.100Z", "2026-12-19T04:00:00.159Z", True,
                    PLANTED_SESSION), False),
    (planted_hellos("2026-12-19T04:00:00.159Z", "2026-12-19T05:00:00.160Z", True,
                    PLANTED_SESSION), False),
    (planted_hellos("2026-12-19T04:00:00.100Z", "2026-12-19T04:00:00.200Z",
                    session="01a28c74-e2a0-4c58-9d2e-6f1a3b5c8e40"), False),
    (planted_hellos("2026-12-19T05:00:00.100Z", "2026-12-19T05:00:00.160Z", True,
                    "01a28c74-e2a0-4c58-9d2e-6f1a3b5c8e40"), False),
)


def check_sessioning() -> list[str]:
    """Problems with the check of the cloud examples' sessions: it must accept and refuse the
    planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example {example}"
        for example, valid in PLANTED_SESSIONS
        if bool(session_problems("planted", example)) == valid
    ]


# A version that a `hello` names, `major.minor` (the cloud link's and set-up's `$defs/version`).
SPOKEN = re.compile(r"([0-9]+)\.([0-9]+)")


def messages_of(examples: dict[str, Any]) -> Iterator[tuple[int, str, dict[str, Any]]]:
    """Each message of an example, with its place in `messages` and its sender: the entries of
    a message's form, which a request or an answer of the app API is not."""
    for index, step in enumerate(examples.get("messages", [])):
        if entry_form(step, ("message",)) and isinstance(step["message"], dict):
            yield index, step["from"], step["message"]


def spoken_problems(where: str, examples: dict[str, Any], major: int, minor: int) -> list[str]:
    """Problems with the versions that an example's `hello`s name: a minor above its
    protocol's, `major`.`minor`, which no side speaks, since no text says what it adds. Minors
    compare as numbers. Another major is one that the other side refuses, the cloud link's
    `unsupported_protocol` and set-up's `version`, which an example may show; a version of
    another form is the schema's to refuse."""
    problems: list[str] = []
    for index, _, message in messages_of(examples):
        spoken = message.get("protocol") if message.get("type") == "hello" else None
        named = SPOKEN.fullmatch(spoken) if isinstance(spoken, str) else None
        if named and int(named[1]) == major and int(named[2]) > minor:
            problems.append(f"{where}: messages[{index}] names {spoken}, above its protocol's "
                            f"{major}.{minor}")
    return problems


def agreed_problems(where: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the versions that a cloud example's sessions agree on: the cloud's `hello`
    names the session's version, the major and the lower of the two minors (the cloud link's
    `$defs/cloud_hello`), so the major of the device's `hello` before it, and no minor above
    its. A resumed session keeps the version of its first `hello`s, which a device that resumes
    names again, or gets a new session ("A resuming `hello`"); and a `hello` of another major
    gets `bye` `unsupported_protocol`, and no `hello`. A version of another form is the
    schema's to refuse."""
    problems: list[str] = []
    asked: tuple[int, int, int] | None = None  # the device's `hello`: its place, major, minor
    for index, sender, message in messages_of(examples):
        spoken = message.get("protocol") if message.get("type") == "hello" else None
        named = SPOKEN.fullmatch(spoken) if isinstance(spoken, str) else None
        if sender == "device" and message.get("type") == "hello":
            asked = (index, int(named[1]), int(named[2])) if named else None
        elif sender == "cloud" and named and asked and (
                int(named[1]) != asked[1] or int(named[2]) > asked[2]):
            beyond = "another major than" if int(named[1]) != asked[1] else "a minor above"
            problems.append(f"{where}: messages[{index}] names {spoken}, {beyond} the "
                            f"{asked[1]}.{asked[2]} of the device's hello, messages[{asked[0]}]")
    return problems


# The protocols whose receivers ignore a message numbered again, as a duplicate: the cloud
# link's (its README's "Duplicates", SES-6). An example may show one there, as it may show a
# version that the other side refuses. Set-up names no such case.
DUPLICATES_IGNORED = frozenset({"cloud"})


def numbering_problems(where: str, protocol: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the numbers of an example's messages, `seq`, which each side gives its
    own, from 1, in a session (set-up's "Before the exchange, in the clear"): each side's grow,
    and may skip what the example leaves out. A `hello` opens a new numbering, but for one that
    answers another, with `reply_to`, as set-up's device does. A protocol whose receiver
    ignores a duplicate (DUPLICATES_IGNORED) leaves the check nothing to refuse: a number that
    does not grow is a duplicate, and one that skips is the example's choice."""
    if protocol in DUPLICATES_IGNORED:
        return []
    problems: list[str] = []
    reached: dict[str, int] = {}  # each side's last number in the session
    for index, sender, message in messages_of(examples):
        if message.get("type") == "hello" and "reply_to" not in message:
            reached = {}
        seq, last = message.get("seq"), reached.get(sender)
        if isinstance(seq, int):
            if last is not None and seq <= last:
                problems.append(f"{where}: messages[{index}] has `seq` {seq}, not above {last}, "
                                f"which the {sender}'s numbers in its session have reached")
            reached[sender] = seq
    return problems


def said(sender: str, kind: str = "event", **fields: Any) -> dict[str, Any]:
    """A planted entry: a message of `sender`, of type `kind`, with `fields`."""
    return {"from": sender, "message": {"type": kind, **fields}}


def hello(sender: str, protocol: str, **fields: Any) -> dict[str, Any]:
    """A planted `hello` of `sender` that names `protocol`, with `fields`."""
    return said(sender, "hello", protocol=protocol, **fields)


# Examples of a protocol of version 3.9 whose `hello`s the check must accept, and refuse. It
# accepts 3.9 and below, a minor above in another major, versions of another form or type,
# and a version outside a `hello`; it refuses a minor above 3.9, compared as a number, in any
# `hello`, the second as well as the first.
PLANTED_SPOKEN: tuple[tuple[list[dict[str, Any]], bool], ...] = (
    ([said("device", "hello", protocol="3.9"), said("cloud", "hello", protocol="3.9")], True),
    ([said("device", "hello", protocol="3.8")], True),
    ([said("app", "hello", seq=1, protocol="4.10")], True),
    ([said("device", "hello", protocol="2.10")], True),
    ([said("device", "hello", protocol="3.x")], True),
    ([said("device", "hello", protocol=310)], True),
    ([said("device", protocol="3.10")], True),
    ([said("device", "hello", protocol="3.10")], False),
    ([said("cloud", "hello", protocol="3.10")], False),
    ([said("device", "hello", protocol="3.9"), said("cloud", "hello", protocol="3.10")], False),
)
# Cloud examples whose agreed versions the check must accept, and refuse. It accepts the
# device's version, or a lower minor, compared as numbers; a cloud's `hello` without a device's
# before it, or after one of another form; and versions outside a `hello`. It refuses a minor
# above the device's, at the bound too; another major, below or above; and a `hello` above the
# device's latest, or after the first, or after another of the device's messages, or before a
# session that agrees.
PLANTED_AGREED: tuple[tuple[list[dict[str, Any]], bool], ...] = (
    ([hello("device", "3.9"), hello("cloud", "3.9")], True),
    ([hello("device", "3.10"), hello("cloud", "3.9")], True),
    ([hello("cloud", "3.9")], True),
    ([hello("device", "3.9.0"), hello("cloud", "3.10")], True),
    ([hello("device", "3.9"), hello("cloud", "3.9"), hello("device", "3.x"),
      hello("cloud", "3.10")], True),
    ([hello("device", "3.10"), hello("cloud", "3.10"), hello("device", "3.9"),
      hello("cloud", "3.9")], True),
    ([said("device", protocol="3.8"), hello("cloud", "3.9")], True),
    ([hello("device", "3.9"), said("cloud", protocol="3.10")], True),
    ([hello("device", "3.8"), said("device", seq=1), hello("cloud", "3.9")], False),
    ([hello("device", "3.9"), hello("cloud", "3.10")], False),
    ([hello("device", "3.8"), hello("cloud", "3.9")], False),
    ([hello("device", "4.1"), hello("cloud", "3.1")], False),
    ([hello("device", "3.9"), hello("cloud", "4.9")], False),
    ([hello("device", "3.10"), hello("cloud", "3.10"), hello("device", "3.8"),
      hello("cloud", "3.10")], False),
    ([hello("device", "3.9"), hello("cloud", "3.9"), hello("device", "3.9", resume={}),
      hello("cloud", "3.10", resumed=True)], False),
    ([hello("device", "3.8"), hello("cloud", "3.9"), hello("device", "3.9"),
      hello("cloud", "3.9")], False),
)
# Examples of each protocol whose numbers the check must accept, and refuse. In set-up, it
# accepts numbers that grow, with gaps, before any `hello` too, each side's its own; the
# device's `hello`, which answers the app's; a new session, from 1; and in the app API, an
# answer's body. It refuses a number used twice, or below the one before; one used again
# after set-up's device's `hello`; and one used twice in the update channels, which name no
# duplicates. On the cloud link, which ignores them, it accepts both, after a resume too.
OPENED = (said("device", "hello"), said("cloud", "hello", resumed=False))
ANSWER = {"from": "cloud", "status": 200, "message": {"type": "event", "seq": 1}}
SETUP_OPENED = (said("app", "hello", seq=1), said("device", "hello", seq=1, reply_to=1))
PLANTED_NUMBERS: tuple[tuple[str, list[dict[str, Any]], bool], ...] = (
    ("setup", [*SETUP_OPENED, said("app", seq=2), said("device", seq=2)], True),
    ("setup", [*SETUP_OPENED, said("app", seq=2), said("app", seq=5)], True),
    ("setup", [said("app", seq=1), said("app", seq=2)], True),
    ("setup", [*SETUP_OPENED, said("app", seq=2), *SETUP_OPENED], True),
    ("app", [said("app", seq=1), ANSWER, ANSWER], True),
    ("setup", [*SETUP_OPENED, said("app", seq=2), said("app", seq=2)], False),
    ("setup", [*SETUP_OPENED, said("app", seq=3), said("app", seq=2)], False),
    ("setup", [said("app", seq=1), said("app", seq=1)], False),
    ("setup", [*SETUP_OPENED, said("app", seq=1)], False),
    ("updates", [said("publisher", seq=1), said("publisher", seq=1)], False),
    ("cloud", [*OPENED, said("device", seq=1), said("device", seq=1)], True),
    ("cloud", [*OPENED, said("device", seq=2), said("device", seq=1)], True),
    ("cloud", [*OPENED, said("device", seq=1), said("device", seq=2),
               said("device", "hello", resume={"received": 0}),
               said("cloud", "hello", resumed=True, received=2), said("device", seq=2)], True),
)


def check_speaking() -> list[str]:
    """Problems with the check of the versions that `hello`s name: it must accept and refuse
    the planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example {messages}"
        for messages, valid in PLANTED_SPOKEN
        if bool(spoken_problems("planted", {"messages": messages}, 3, 9)) == valid
    ]


def check_agreeing() -> list[str]:
    """Problems with the check of the versions that the cloud's `hello`s agree on: it must
    accept and refuse the planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example {messages}"
        for messages, valid in PLANTED_AGREED
        if bool(agreed_problems("planted", {"messages": messages})) == valid
    ]


def check_numbering() -> list[str]:
    """Problems with the check of the messages' numbers: it must accept and refuse the planted
    examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted {protocol} example "
        f"{messages}"
        for protocol, messages, valid in PLANTED_NUMBERS
        if bool(numbering_problems("planted", protocol, {"messages": messages})) == valid
    ]


# What an install's `progress` measures (protocols/cloud/README.md, Updates): from the cloud
# link 3.13, how far the install's present state is, so that it comes with MEASURED_STATES only,
# as 3.14 writes of 3.13's text; before, how far the install is, with any state. From 3.14, a
# device's `hello`, which a cloud of 3.12 or before reads by its own version, carries it only as
# each version since 3.8 reads it: with `installing`, from a device that does not download its
# update first, as one that reports `downloading` does. The app API shows it as the device
# reports it on the cloud link (protocols/app/README.md, Reading a home's devices).
MEASURED_STATES = frozenset({"downloading", "installing"})
MEASURED_FROM, HELLO_PROGRESS_FROM = (3, 13), (3, 14)


def version_of(spoken: Any) -> tuple[int, int] | None:
    """A version of the form `major.minor`, as numbers, or None for any other value."""
    named = SPOKEN.fullmatch(spoken) if isinstance(spoken, str) else None
    return (int(named[1]), int(named[2])) if named else None


def install_of(update: Any) -> dict[str, Any]:
    """The install of a device's `update`, or nothing."""
    install = update.get("install") if isinstance(update, dict) else None
    return install if isinstance(install, dict) else {}


def progress_problems(where: str, protocol: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the `progress` of the installs in an example's messages. On the cloud link,
    progress with a state that MEASURED_STATES does not hold, in a device's `hello` of 3.13 or
    later, or after a cloud's `hello` that names it; and in a device's `hello` of 3.14 or later,
    progress from a device that the example shows downloading. In the app API, progress with a
    state that MEASURED_STATES does not hold, of a device whose `cloud_link` is 3.13 or later. A
    version of another form is the other checks' to refuse."""
    problems: list[str] = []
    if protocol == "app":
        for _, record in app_devices(examples):
            install, device = install_of(record.get("update")), record.get("id")
            spoken = cloud_link_of(examples, record)
            link, state = version_of(spoken), install.get("state")
            if "progress" in install and link and link >= MEASURED_FROM and (
                    state not in MEASURED_STATES):
                problems.append(f"{where}: {device} has `progress` with `{state}`, which the "
                                f"cloud link {spoken} does not measure")
        return problems
    if protocol != "cloud":
        return problems
    downloads = any(install_of(message.get("update")).get("state") == "downloading"
                    for _, _, message in messages_of(examples))
    # The version of the latest `hello`: the device's, by which a cloud reads it, and then the
    # cloud's, the session's.
    version: tuple[int, int] | None = None
    for index, _, message in messages_of(examples):
        opens = message.get("type") == "hello"
        version = version_of(message.get("protocol")) if opens else version
        install = install_of(message.get("update"))
        state = install.get("state")
        if "progress" not in install or version is None:  # only a device reports one
            continue
        if opens and version >= HELLO_PROGRESS_FROM and downloads:
            problems.append(f"{where}: messages[{index}] has `progress` with `{state}`, which a "
                            f"device's hello of {message['protocol']} leaves out, from a device "
                            f"that downloads first")
        elif version >= MEASURED_FROM and state not in MEASURED_STATES:
            problems.append(f"{where}: messages[{index}] has `progress` with `{state}`, which "
                            f"the cloud link {version[0]}.{version[1]} does not measure")
    return problems


def installs(state: str, **fields: Any) -> dict[str, Any]:
    """A planted device's `update`, whose install is in `state`, with `fields`."""
    return {"update": {"install": {"version": "1.0.0", "state": state, **fields}}}


def reported(state: str, **fields: Any) -> dict[str, Any]:
    """A planted `device.changed`, whose install is in `state`, with `fields`."""
    return said("device", "device.changed", seq=1, **installs(state, **fields))


def app_reading(links: Any, state: str, **fields: Any) -> dict[str, Any]:
    """A planted app example: the cloud gives the device `d`, whose install is in `state`, with
    `fields`, and `links` as its `cloud_link`."""
    return {"cloud_link": links, "messages": [
        {"from": "cloud", "message": {"id": "d", "connected": True, **installs(state, **fields)}}]}


# Examples whose installs' `progress` the check must accept, and refuse. On the cloud link, it
# accepts progress with `downloading` and `installing` in a session of 3.13; with any state in
# one of 3.12, as the cloud's latest `hello` names it, compared as numbers, or in one of another
# form; in a device's `hello` of 3.13, with `downloading`; in one of 3.14, with `installing`, and
# none with `downloading`; and `failed` without progress. It refuses progress with each state
# that it does not measure, `failed`, `waiting` and `restarting`, in a session of 3.13, and with
# `failed` in a device's `hello` of 3.13 or 3.14; and in a device's `hello` of 3.14, from a
# device that reports `downloading`, in that `hello` or another message. In the app API, it
# refuses progress with each of them of a device on the cloud link 3.13, and accepts progress
# with `failed` on 3.12, and with `downloading` on 3.13, `failed` without progress, and the
# progress of a device that `cloud_link` does not name; another protocol leaves it nothing to
# refuse.
SESSION_OF_13 = (hello("device", "3.13"), hello("cloud", "3.13"))
PLANTED_PROGRESS: tuple[tuple[str, dict[str, Any], bool], ...] = (
    ("cloud", {"messages": [*SESSION_OF_13, reported("downloading", progress=40),
                            reported("installing", progress=1), reported("failed")]}, True),
    ("cloud", {"messages": [hello("device", "3.13"), hello("cloud", "3.12"),
                            reported("failed", progress=40)]}, True),
    ("cloud", {"messages": [*SESSION_OF_13, hello("device", "3.13"), hello("cloud", "3.12"),
                            reported("waiting", progress=40)]}, True),
    ("cloud", {"messages": [hello("device", "3.2"), hello("cloud", "3.2"),
                            reported("failed", progress=40)]}, True),
    ("cloud", {"messages": [hello("device", "3.13"), hello("cloud", "3.13.0"),
                            reported("failed", progress=40)]}, True),
    ("cloud", {"messages": [hello("device", "3.13", **installs("downloading", progress=40))]},
     True),
    ("cloud", {"messages": [hello("device", "3.14", **installs("installing", progress=5))]},
     True),
    ("cloud", {"messages": [hello("device", "3.14", **installs("downloading"))]}, True),
    ("cloud", {"messages": [hello("device", "3.14.0", **installs("downloading", progress=5))]},
     True),
    ("updates", {"messages": [hello("device", "3.14", **installs("failed", progress=5))]}, True),
    ("app", app_reading({"d": "3.12"}, "failed", progress=1), True),
    ("app", app_reading({"d": "3.13"}, "downloading", progress=1), True),
    ("app", app_reading({"d": "3.13"}, "failed"), True),
    ("app", app_reading({"e": "3.13"}, "failed", progress=1), True),
    ("cloud", {"messages": [*SESSION_OF_13, reported("failed", progress=40)]}, False),
    ("cloud", {"messages": [*SESSION_OF_13, reported("waiting", progress=40)]}, False),
    ("cloud", {"messages": [*SESSION_OF_13, reported("restarting", progress=100)]}, False),
    ("cloud", {"messages": [hello("device", "3.13", **installs("failed", progress=40))]}, False),
    ("cloud", {"messages": [hello("device", "3.14", **installs("failed", progress=5))]}, False),
    ("cloud", {"messages": [hello("device", "3.14", **installs("downloading", progress=5))]},
     False),
    ("cloud", {"messages": [hello("device", "3.14"), hello("cloud", "3.14"),
                            reported("downloading", progress=100),
                            hello("device", "3.14", **installs("installing", progress=5))]},
     False),
    *(("app", app_reading({"d": "3.13"}, state, progress=1), False)
      for state in ("failed", "waiting", "restarting")),
)


def check_progressing() -> list[str]:
    """Problems with the check of the installs' `progress`: it must accept and refuse the
    planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted {protocol} example "
        f"{example}"
        for protocol, example, valid in PLANTED_PROGRESS
        if bool(progress_problems("planted", protocol, example)) == valid
    ]


def carried_of(message: dict[str, Any], feature: Feature) -> str | None:
    """What of `feature` a message of the cloud link carries, or None."""
    choices = message.get("choices")
    if message.get("type") == feature.request:
        return feature.request
    if feature.field in message:
        return feature.field
    return (f"choices.{feature.field}"
            if isinstance(choices, dict) and feature.field in choices else None)


def feature_problems(where: str, protocol: str, examples: dict[str, Any]) -> list[str]:
    """Problems with the later features in an example's messages (LATER_FEATURES). On the cloud
    link, a feature in a device's `hello` of a version below the feature's, or after a cloud's
    `hello` that names one; a version of another form is the other checks' to refuse. In the app
    API, a device's field of a feature without a `cloud_link` of the feature's version or later
    for it, in its form."""
    problems: list[str] = []
    if protocol == "app":
        for _, device in app_devices(examples):
            spoken = cloud_link_of(examples, device)
            link = version_of(spoken)
            for feature in [feature for feature in LATER_FEATURES if feature.field in device]:
                if link is None:
                    problems.append(f"{where}: {device.get('id')} has `{feature.field}`, but "
                                    f"`cloud_link` names no version for it")
                elif link < feature.since:
                    problems.append(f"{where}: {device.get('id')} has `{feature.field}`, which "
                                    f"the cloud link {spoken} does not carry")
        return problems
    if protocol != "cloud":
        return problems
    # The version of the latest `hello`: the device's, by which a cloud reads it, and then the
    # cloud's, the session's.
    version: tuple[int, int] | None = None
    for index, _, message in messages_of(examples):
        if message.get("type") == "hello":
            version = version_of(message.get("protocol"))
        for feature in LATER_FEATURES:
            carried = carried_of(message, feature)
            if carried and version is not None and version < feature.since:
                problems.append(f"{where}: messages[{index}] has {feature.owner} `{carried}`, "
                                f"which the cloud link {version[0]}.{version[1]} does not carry")
    return problems


# Examples whose later features the check must accept, and refuse. On the cloud link, it accepts
# each of Drop In's messages and fields in a session of 3.15, and each of set-up's in one of
# 3.16; a device's `hello` with a feature, of its version, that a cloud of the version before
# answers; and a device's `hello` with `drop_in` of another form. It refuses a device's `hello`
# of the version before with the feature; a cloud's `hello` of 3.14 with `drop_in` in its
# `choices`; and in a session of the version before, or of 3.2, which a comparison of texts puts
# after 3.15 and 3.16, a `device.changed` with the feature and the cloud's request, and a
# `conversation.start` with `drop_in`. In the app API, it accepts a device's field on the
# feature's version, and refuses it on the version before and on 3.2, on one of another form,
# one that `cloud_link` names for another device only, and one that it names as one version for
# all; another protocol leaves it nothing to refuse.
DROP_IN = {"drop_in": {"on": False}}
PERSON = {"drop_in": {"identity": "person", "name": "Linh"}}
SETUP = {"setup": {"open": False}}
PLANTED_FEATURES: tuple[tuple[str, dict[str, Any], bool], ...] = (
    ("cloud", {"messages": [hello("device", "3.15", **DROP_IN),
                            hello("cloud", "3.15", choices={"drop_in": {"on": True}}),
                            said("cloud", "drop_in.configure", seq=1, on=True),
                            said("device", "device.changed", seq=1, **DROP_IN),
                            said("cloud", "conversation.start", seq=2, **PERSON)]}, True),
    ("cloud", {"messages": [hello("device", "3.16", **SETUP), hello("cloud", "3.16"),
                            said("cloud", "setup.open", seq=1),
                            said("device", "device.changed", seq=1, reply_to=1,
                                 setup={"open": True})]}, True),
    ("cloud", {"messages": [hello("device", "3.15", **DROP_IN), hello("cloud", "3.14")]}, True),
    ("cloud", {"messages": [hello("device", "3.16", **SETUP), hello("cloud", "3.15")]}, True),
    ("cloud", {"messages": [hello("device", "3.14.0", **DROP_IN)]}, True),
    ("updates", {"messages": [hello("device", "3.14", **DROP_IN, **SETUP)]}, True),
    ("app", app_device({"d": "3.15"}, drop_in={"on": False, "allowed": True}), True),
    ("app", app_device({"d": "3.16"}, **SETUP), True),
    ("cloud", {"messages": [hello("device", "3.14", **DROP_IN)]}, False),
    ("cloud", {"messages": [hello("device", "3.15", **SETUP)]}, False),
    ("cloud", {"messages": [hello("device", "3.15"),
                            hello("cloud", "3.14", choices={"drop_in": {"on": True}})]}, False),
    *(("cloud", {"messages": [hello("device", version), hello("cloud", version), message]},
       False)
      for version in ("3.14", "3.2")
      for message in (said("device", "device.changed", seq=1, **DROP_IN),
                      said("cloud", "drop_in.configure", seq=1, on=True),
                      said("cloud", "conversation.start", seq=1, **PERSON))),
    *(("cloud", {"messages": [hello("device", version), hello("cloud", version), message]},
       False)
      for version in ("3.15", "3.2")
      for message in (said("device", "device.changed", seq=1, **SETUP),
                      said("cloud", "setup.open", seq=1))),
    *(("app", app_device(links, **fields), False)
      for fields, links in (
          *((DROP_IN, links) for links in ({"d": "3.14"}, {"d": "3.2"}, {"d": "3.15.0"},
                                           {"e": "3.15"}, "3.15")),
          *((SETUP, links) for links in ({"d": "3.15"}, {"d": "3.2"}, {"d": "3.16.0"},
                                         {"e": "3.16"}, "3.16")))),
)


def check_later_features() -> list[str]:
    """Problems with the check of the later features' versions: it must accept and refuse the
    planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted {protocol} example "
        f"{example}"
        for protocol, example, valid in PLANTED_FEATURES
        if bool(feature_problems("planted", protocol, example)) == valid
    ]


# The entries of an example's `messages`, each a form of fields that it must hold and may hold:
# a note; a message from a sender of the schema; on the cloud link, what plays on a track; and
# in the app API, a request, which its answer follows at once (shape_problems), each with the
# header fields that it shows.
ENTRY_FORMS: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "note": (frozenset({"note"}), frozenset()),
    "message": (frozenset({"from", "message"}), frozenset()),
    "audio": (frozenset({"from", "audio"}), frozenset()),
    "request": (frozenset({"from", "request"}), frozenset({"message", "headers"})),
    "answer": (frozenset({"from", "status"}), frozenset({"message", "headers"})),
}
# Each protocol's examples: the fields that they hold beside `description` and `messages`, and
# the forms of their entries. A protocol that is not here fails the check.
EXAMPLE_FORMS: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {
    "app": (frozenset({"cloud_link"}), ("note", "request", "answer")),
    "cloud": (frozenset(), ("note", "message", "audio")),
    "setup": (frozenset({"exchange"}), ("note", "message")),
    "updates": (frozenset(), ("note", "message")),
}
# An HTTP request and its answer, read 2026-12-05: RFC 9110's methods (section 9.1) and PATCH
# (RFC 5789), then a target in origin-form (RFC 9112, section 3.2.1); its fields' names are
# tokens (RFC 9110, sections 5.1 and 5.6.2); a GET, HEAD or DELETE has no content (sections
# 9.3.1, 9.3.2 and 9.3.5). An answer is final, 200 to 599 (section 15: 1xx are interim,
# section 15.2), and a 204 or 304 has no content (sections 15.3.5 and 15.4.5). A problem's
# `status` is the answer's (RFC 9457, section 3.1.2). The app API's `429` says when to ask again,
# in `Retry-After`, whose name is compared without case (RFC 9110, section 5.1), in the whole
# seconds of its delay-seconds (section 10.2.3; the README's Errors, since 1.22).
REQUEST_LINE = re.compile(r"(GET|HEAD|POST|PUT|DELETE|CONNECT|OPTIONS|TRACE|PATCH) /[!-~]*")
FIELD_NAME = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")
NO_REQUEST_CONTENT = frozenset({"GET", "HEAD", "DELETE"})
NO_ANSWER_CONTENT = frozenset({204, 304})
DELAY_SECONDS = re.compile(r"[0-9]+")


def entry_form(entry: Any, forms: tuple[str, ...]) -> str | None:
    """The form among `forms` whose fields `entry` holds, or None."""
    if isinstance(entry, dict):
        for form in forms:
            must, may = ENTRY_FORMS[form]
            if must <= entry.keys() <= must | may:
                return form
    return None


def entry_problem(form: str, entry: dict[str, Any], senders: list[str]) -> str | None:
    """What is wrong with the values of an entry of `form`, or None."""
    if form in ("note", "audio") and (not isinstance(entry[form], str) or not entry[form]):
        return f"its `{form}` is not a text"
    if form in ("message", "audio") and entry["from"] not in senders:
        return f"its {form} is from no sender of the schema"
    if form == "request":
        line = entry["request"]
        if entry["from"] != "app":
            return "a request that is not from the app"
        if not isinstance(line, str) or not REQUEST_LINE.fullmatch(line):
            return "its `request` is not an HTTP method and a path"
        if line.split(" ")[0] in NO_REQUEST_CONTENT and "message" in entry:
            return f"a {line.split(' ')[0]} with content"
    if form in ("request", "answer"):
        headers = entry.get("headers", {})
        if not isinstance(headers, dict) or not all(
                FIELD_NAME.fullmatch(name) and isinstance(value, str)
                for name, value in headers.items()):
            return "its `headers` are not HTTP fields"
    if form == "answer":
        status, body = entry["status"], entry.get("message")
        retry_after = [value for name, value in headers.items() if name.lower() == "retry-after"]
        if entry["from"] != "cloud":
            return "an answer that is not from the cloud"
        if not isinstance(status, int) or not 200 <= status <= 599:
            return "its `status` is not a final HTTP status code"
        if status in NO_ANSWER_CONTENT and "message" in entry:
            return f"a {status} with content"
        if isinstance(body, dict) and "type" in body and body.get("status", status) != status:
            return "its problem's `status` is not the answer's"
        if status == 429 and not any(DELAY_SECONDS.fullmatch(value) for value in retry_after):
            return "a 429 without `Retry-After` in whole seconds"
    return None


def shape_problems(where: str, protocol: str, examples: Any, senders: list[str]) -> list[str]:
    """Problems with the shape of an example of `protocol`: its fields, and the form of each
    entry of its `messages` (EXAMPLE_FORMS), whose messages check_examples then reads."""
    if protocol not in EXAMPLE_FORMS:
        return [f"{where}: the check knows no forms for the examples of {protocol}"]
    fields, forms = EXAMPLE_FORMS[protocol]
    if not isinstance(examples, dict):
        return [f"{where}: not a JSON object"]
    problems = [f"{where}: `{field}`, which the {protocol} examples do not hold"
                for field in sorted(examples.keys() - {"description", "messages"} - fields)]
    if not isinstance(examples.get("description"), str) or not examples["description"]:
        problems.append(f"{where}: no `description`")
    messages = examples.get("messages")
    if not isinstance(messages, list) or not messages:
        return [*problems, f"{where}: no `messages`"]
    asking = False  # the entry before is a request, whose answer comes next
    for index, entry in enumerate(messages):
        form = entry_form(entry, forms)
        if form is None:
            keys = sorted(entry) if isinstance(entry, dict) else type(entry).__name__
            problems.append(f"{where}: messages[{index}] holds {keys}, which is no entry of "
                            f"the {protocol} examples ({', '.join(forms)})")
        elif asking != (form == "answer"):
            problems.append(f"{where}: messages[{index}] " + (
                "follows a request, whose answer comes first" if asking else
                "is an answer to no request"))
        elif problem := entry_problem(form, entry, senders):
            problems.append(f"{where}: messages[{index}]: {problem}")
        asking = form == "request"
    if asking:
        problems.append(f"{where}: messages[{len(messages) - 1}] is a request with no answer")
    return problems


# Examples whose shape the check must accept, and refuse: one of each protocol's forms, then
# each with one thing wrong, such as an answer whose `status` is a text.
PLANTED_SENDERS = ["app", "cloud", "device"]
PLANTED_GET = {"from": "app", "request": "GET /app/v1/homes"}
PLANTED_OK = {"from": "cloud", "status": 200, "message": {}}
PLANTED_PROBLEM = {"type": "about:blank", "title": "Conflict", "status": 409}
PLANTED_BUSY = {"type": "about:blank", "title": "Too Many Requests", "status": 429}
PLANTED_429 = {"from": "cloud", "status": 429, "message": PLANTED_BUSY}


def planted(*messages: Any, **fields: Any) -> dict[str, Any]:
    return {"description": "planted", "messages": list(messages), **fields}


PLANTED_SHAPES: tuple[tuple[str, Any, bool], ...] = (
    ("app", planted(
        {"note": "n"}, PLANTED_GET, PLANTED_OK,
        {"from": "app", "request": "POST /a:b?c=d", "message": {},
         "headers": {"Idempotency-Key": "k"}},
        {"from": "cloud", "status": 204},
        {"from": "app", "request": "DELETE /a"},
        {"from": "cloud", "status": 409, "message": PLANTED_PROBLEM},
        {"from": "app", "request": "PATCH /a", "message": {}},
        {"from": "cloud", "status": 599, "message": {}},
        {"from": "app", "request": "POST /a"}, {"from": "cloud", "status": 200},
        {"from": "app", "request": "POST /a", "message": {}},
        {"from": "cloud", "status": 400, "message": {"type": "about:blank", "title": "t"}},
        {"from": "app", "request": "POST /a", "message": {}},
        {"from": "cloud", "status": 200, "message": {"status": "active"}},
        {"from": "app", "request": "POST /a"},
        {"from": "cloud", "status": 429, "headers": {"Retry-After": "6"}, "message": PLANTED_BUSY},
        {"from": "app", "request": "POST /a"},
        {"from": "cloud", "status": 429, "headers": {"retry-after": "0"}},
        {"from": "app", "request": "POST /a"},
        {"from": "cloud", "status": 503, "headers": {"Retry-After": "Wed, 23 Dec 2026 10:00:00 GMT"}},
        {"from": "app", "request": "POST /a"},
        {"from": "cloud", "status": 200, "headers": {"Retry-After": "6"}},
        cloud_link={}), True),
    ("cloud", planted({"note": "n"}, {"from": "device", "message": {}},
                      {"from": "device", "audio": "a"}), True),
    ("setup", planted({"from": "app", "message": {}}, exchange={}), True),
    ("updates", planted({"note": "n"}, {"from": "device", "message": None}), True),
    # The file.
    ("planted", planted({"note": "n"}), False),
    ("cloud", [{"note": "n"}], False),
    ("cloud", planted({"note": "n"}, exchange={}), False),
    ("app", planted({"note": "n"}, exchange={}), False),
    ("cloud", {"messages": [{"note": "n"}]}, False),
    ("cloud", {**planted({"note": "n"}), "description": ""}, False),
    ("cloud", {**planted({"note": "n"}), "description": ["planted"]}, False),
    ("cloud", planted(), False),
    ("cloud", {"description": "planted", "messages": 1}, False),
    # Notes, messages and audio.
    ("cloud", planted({"note": ""}), False),
    ("cloud", planted({"note": ["n"]}), False),
    ("cloud", planted({"note": "n", "from": "device"}), False),
    ("cloud", planted("n"), False),
    ("cloud", planted({"from": "device", "message": {}, "status": 200}), False),
    ("cloud", planted({"from": "device"}), False),
    ("cloud", planted({"from": "planted", "message": {}}), False),
    ("cloud", planted({"from": "planted", "audio": "a"}), False),
    ("cloud", planted({"from": "device", "audio": ""}), False),
    ("setup", planted({"from": "device", "audio": "a"}), False),
    ("cloud", planted(PLANTED_GET, PLANTED_OK), False),
    ("app", planted({"from": "cloud", "message": {}}), False),
    # Requests.
    ("app", planted({"from": "cloud", "request": "GET /a"}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": "FETCH /a"}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": "get /a"}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": "GET a"}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": "GET /a b"}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": " GET /a"}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": ["GET", "/a"]}, PLANTED_OK), False),
    ("app", planted({**PLANTED_GET, "message": {}}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": "HEAD /a", "message": {}}, PLANTED_OK), False),
    ("app", planted({"from": "app", "request": "DELETE /a", "message": {}}, PLANTED_OK), False),
    ("app", planted({**PLANTED_GET, "headers": [["Idempotency-Key", "k"]]}, PLANTED_OK), False),
    ("app", planted({**PLANTED_GET, "headers": {"Idempotency Key": "k"}}, PLANTED_OK), False),
    ("app", planted({**PLANTED_GET, "headers": {"Idempotency-Key": 1}}, PLANTED_OK), False),
    # Answers.
    ("app", planted(PLANTED_GET, {"from": "cloud", "message": {}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "from": "app"}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": "200"}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": True}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": 200.0}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": 199}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": 600}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": 204}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": 304}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "status": 404, "message": PLANTED_PROBLEM}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "headers": [["Retry-After", "6"]]}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "headers": {"Retry After": "6"}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_OK, "headers": {"Retry-After": 6}}), False),
    ("app", planted(PLANTED_GET, PLANTED_429), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {"Retry-After": ""}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {"Retry-After": "6.5"}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {"Retry-After": "-6"}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {"Retry-After": "6 "}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {"Retry-After": "\u0666"}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {
        "Retry-After": "Wed, 23 Dec 2026 10:00:00 GMT"}}), False),
    ("app", planted(PLANTED_GET, {**PLANTED_429, "headers": {"Retry-Later": "6"}}), False),
    # Their order.
    ("app", planted(PLANTED_OK, PLANTED_GET, PLANTED_OK), False),
    ("app", planted(PLANTED_GET, {"note": "n"}, PLANTED_OK), False),
    ("app", planted(PLANTED_GET, PLANTED_GET, PLANTED_OK), False),
    ("app", planted(PLANTED_GET, PLANTED_OK, PLANTED_OK), False),
    ("app", planted(PLANTED_GET, PLANTED_OK, PLANTED_GET), False),
)


def check_shapes() -> list[str]:
    """Problems with how the check reads an example's shape: it must accept and refuse the
    planted examples."""
    return [f"tools/check.py: {'refuses' if valid else 'accepts'} the planted {protocol} "
            f"example {example}" for protocol, example, valid in PLANTED_SHAPES
            if bool(shape_problems("planted", protocol, example, PLANTED_SENDERS)) == valid]


# The endpoints that the app API's README specifies, which its examples' requests ask for: a
# method and a path in code in its text, as `POST /app/v1/homes/{home_id}/drop-ins:deleteEnded`,
# but not one struck through, ~~`DELETE …`~~, which the version no longer serves; and the request
# line of an HTTP request that it shows, `POST /app/token HTTP/1.1`. A name in braces is one
# segment's value, without `/`, `:` or `?`, and a request may add a query. A request with no
# body, as `:deleteEnded`, has nothing else for the check to hold to the README.
SPECIFIED = re.compile(r"(?<!~~)`(GET|HEAD|POST|PUT|DELETE|PATCH) (/[^`\s?]*)[^`\s]*`"
                       r"|^(GET|HEAD|POST|PUT|DELETE|PATCH) (/[^\s?]*)\S* HTTP/1\.1$", re.MULTILINE)
SEGMENT_NAME = re.compile(r"\{[a-z_]+\}")


def specified(readme: str) -> dict[str, list[re.Pattern[str]]]:
    """The paths that `readme` specifies, by method, each as a pattern of the paths it takes."""
    paths: dict[str, list[re.Pattern[str]]] = {}
    for found in SPECIFIED.finditer(readme):
        method, path = (found[1], found[2]) if found[1] else (found[3], found[4])
        literals = [re.escape(literal) for literal in SEGMENT_NAME.split(path)]
        paths.setdefault(method, []).append(re.compile("[^/:?]+".join(literals)))
    return paths


def endpoint_problems(where: str, examples: dict[str, Any], readme: str) -> list[str]:
    """Problems with the endpoints of an app example's requests: one that `readme` does not
    specify, with its method, for the request's path without its query."""
    paths = specified(readme)
    problems = []
    for index, entry in enumerate(examples["messages"]):
        if isinstance(entry, dict) and isinstance(entry.get("request"), str):
            method, _, target = entry["request"].partition(" ")
            path = target.partition("?")[0]
            if not any(pattern.fullmatch(path) for pattern in paths.get(method, [])):
                problems.append(f"{where}: messages[{index}] asks for an endpoint that the "
                                f"README does not specify")
    return problems


# A README, and the requests whose endpoints the check must find there, and not find: another
# custom verb, another method, a name in braces for two segments, for none and for a custom
# verb too, a dot that stands for itself alone, a path that the README gives only in its prose,
# struck through, or in a line that is no request line, and one longer than the README's.
PLANTED_README = ("`GET /app/v1/homes/{home_id}`, in pages: `GET /app/v1/homes?page_size=20`.\n"
                  "`POST /app/v1/homes/{home_id}/drop-ins:deleteEnded`, with no body, and\n"
                  "`GET /.well-known/assetlinks.json`; but GET /app/v1/account in prose,\n"
                  "`GET …/devices`, and ~~`DELETE /app/v1/homes/{home_id}/old`~~.\n"
                  "A proxy logs GET /app/v1/logged HTTP/1.1\n"
                  "POST /app/v1/later HTTP/1.1 or later\n\n"
                  "```http\nPOST /app/token HTTP/1.1\nHost: cloud.example\n\n"
                  "GET /app/v1/listed?page_size=2 HTTP/1.1\n```\n")
PLANTED_ENDPOINTS: tuple[tuple[str, bool], ...] = (
    ("GET /app/v1/homes/h", True),
    ("GET /app/v1/homes/h?page_size=20", True),
    ("GET /app/v1/homes", True),
    ("POST /app/v1/homes/h/drop-ins:deleteEnded", True),
    ("GET /.well-known/assetlinks.json", True),
    ("POST /app/token", True),
    ("GET /app/v1/listed?page_size=5", True),
    ("POST /app/v1/homes/h/drop-ins:deleteAll", False),
    ("GET /app/v1/homes/h/drop-ins:deleteEnded", False),
    ("POST /app/v1/homes/h/i/drop-ins:deleteEnded", False),
    ("GET /app/v1/homes/", False),
    ("GET /app/v1/homes/h:delete", False),
    ("GET /.well-known/assetlinksXjson", False),
    ("GET /app/v1/account", False),
    ("DELETE /app/v1/homes/h/old", False),
    ("GET /app/v1/logged", False),
    ("POST /app/v1/later", False),
    ("GET /app/v1/homes/h/devices", False),
    ("POST /app/token/x", False),
)


def check_endpoints() -> list[str]:
    """Problems with how the check finds a request's endpoint in the README: it must accept
    and refuse the planted requests."""
    return [f"tools/check.py: {'refuses' if valid else 'accepts'} the planted request {line!r}"
            for line, valid in PLANTED_ENDPOINTS
            if bool(endpoint_problems("planted", planted({"from": "app", "request": line},
                                                         PLANTED_OK), PLANTED_README)) == valid]


# What every side can hold (ADR-0014): I-JSON (RFC 7493, §2), without U+0000, at most 64 deep.
MAX_DEPTH = 64
# The integers that a double holds exactly, which are all that an I-JSON receiver must take as
# exact (RFC 7493, §2.2).
EXACT_INTEGERS = 2**53 - 1


def number_problem(token: str, integral: bool) -> str | None:
    """What puts the JSON number `token`, an integer if `integral`, past a double (RFC 7493,
    §2.2), if anything: a magnitude that no double reaches, either way, or an integer that no
    double holds exactly."""
    if integral and len(token) < len(str(EXACT_INTEGERS)):  # fewer digits: exact
        return None
    number = float(token)  # it reads any number of digits, where int() takes at most 4,300
    if not math.isfinite(number):
        return "a number past a double's range"
    if integral and abs(int(token)) > EXACT_INTEGERS:
        return "an integer that no double holds exactly"
    if number == 0 and any(digit in "123456789" for digit in token.lower().partition("e")[0]):
        return "a number nearer zero than any double but zero"
    return None


def survey(text: str) -> tuple[Any, list[str], list[str]]:
    """`text` read as JSON, then what ADR-0014 makes a receiver refuse in it, and what it lets
    a receiver refuse, but for its depth: found in every name, string and number, those of a
    value that a repeated name drops included. ValueError if `text` is not JSON, NaN and
    Infinity included."""
    must: list[str] = []
    may: list[str] = []

    def characters(string: str) -> None:
        for character in set(string):
            code = ord(character)
            if code == 0:
                must.append("U+0000 in a string")
            elif 0xD800 <= code <= 0xDFFF:  # a pair is one character once read: this one is alone
                must.append(f"a lone surrogate, U+{code:04X}")
            elif 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
                may.append(f"a noncharacter, U+{code:04X}")

    def strings(value: Any) -> None:
        pending = [value]
        while pending:
            item = pending.pop()
            if isinstance(item, str):
                characters(item)
            elif isinstance(item, dict):
                pending.extend(item)
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        value = dict(items)
        if len(value) < len(items):
            counts = Counter(name for name, _ in items)
            may.extend(f"`{name}` twice in an object" for name, count in counts.items()
                       if count > 1)
            for name, item in items:
                if value[name] is not item:  # dropped: the kept value is checked with the rest
                    strings(item)
        return value

    def number(token: str, integral: bool) -> Any:
        if problem := number_problem(token, integral):
            may.append(problem)
            return 0
        return int(token) if integral else float(token)

    def constant(name: str) -> NoReturn:
        raise ValueError(f"{name} is not JSON")

    value = json.loads(text, object_pairs_hook=pairs, parse_constant=constant,
                       parse_float=lambda token: number(token, False),
                       parse_int=lambda token: number(token, True))
    strings(value)
    return value, sorted(set(must)), sorted(set(may))


def deepest(value: Any) -> int:
    """How deep the arrays and objects of `value` nest, the outermost counted."""
    most = 0
    pending = [(value, 1)]
    while pending:
        item, depth = pending.pop()
        if isinstance(item, (dict, list)):
            most = max(most, depth)
            pending.extend((each, depth + 1)
                           for each in (item.values() if isinstance(item, dict) else item))
    return most


def held(text: str) -> list[str]:
    """Problems with the JSON `text` of a file of the repository, against ADR-0014: anything
    that I-JSON forbids, a U+0000, or a message, in `messages`, that nests deeper than
    MAX_DEPTH."""
    try:
        data, must, may = survey(text)
    except ValueError as error:
        return [f"not JSON: {error}"]
    problems = must + may
    for step in data.get("messages", []) if isinstance(data, dict) else []:
        if isinstance(step, dict) and deepest(step.get("message")) > MAX_DEPTH:
            problems.append(f"a message nests deeper than {MAX_DEPTH}")
    return sorted(set(problems))


# Example files that the check of ADR-0014 must accept (True) and refuse (False). The escapes
# are made by json.dumps, which writes a lone surrogate and a noncharacter as \u escapes too.
PLANTED_TEXTS: tuple[tuple[str, bool], ...] = (
    (json.dumps({"messages": [{"message": {"a": "x"}}]}), True),
    (json.dumps({"messages": [{"message": {"a": chr(0x1F600)}}]}), True),  # a surrogate pair
    (json.dumps({"messages": [{"message": {"a": chr(0)}}]}), False),
    (json.dumps({"messages": [{"message": {chr(0): 1}}]}), False),
    (json.dumps({"messages": [{"message": {"a": chr(0xDEAD)}}]}), False),
    (json.dumps({"messages": [{"message": {"a": chr(0xFDD0)}}]}), False),
    (json.dumps({"messages": [{"message": {"a": chr(0x10FFFF)}}]}), False),
    ('{"messages": [{"message": {"a": 1, "a": 1}}]}', False),
    ('{"messages": [{"message": {"a": [1.7976931348623157e308, 5e-324, 0.0e9]}}]}', True),
    ('{"messages": [{"message": {"a": [9007199254740991, -9007199254740991]}}]}', True),
    ('{"messages": [{"message": {"a": 1e400}}]}', False),
    ('{"messages": [{"message": {"a": -1' + "0" * 400 + "}}]}", False),
    ('{"messages": [{"message": {"a": 9007199254740992}}]}', False),
    ('{"messages": [{"message": {"a": 1e-400}}]}', False),
    ('{"messages": [{"message": {"a": NaN}}]}', False),
    ("[", False),
    # ADR-0014's figure, written out so that a change to MAX_DEPTH alone fails the check.
    ('{"messages": [{"message": ' + "[" * 64 + "]" * 64 + "}]}", True),
    ('{"messages": [{"message": ' + "[" * 65 + "]" * 65 + "}]}", False),
)


def check_holding() -> list[str]:
    """Problems with the check of ADR-0014: it must accept and refuse the planted texts."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} {text[:80]!r}"
        for text, valid in PLANTED_TEXTS
        if bool(held(text)) == valid
    ]


# The test vectors (vectors/README.md): each file holds the vectors of one definition of
# vectors/schema.json, its name.
VECTOR_FILES = ("reading", "validating", "versions", "choosing", "phasing", "showing")
# The longest vector: the cloud link's largest message, the largest of the protocols' messages (its
# README, Sizes). A channel file may reach 4 MiB, but a quadratic reader already takes hours at 1 MiB.
MAX_VECTOR = 1 << 20
# Strings, and the brackets outside them, as the sides' readers find them. A string that never
# closes runs to the end of the text, so that each character is read once.
NESTING = re.compile(r'"[^"\\]*(?:\\.[^"\\]*)*"?|[\[\]{}]')
BYTE_ORDER_MARK = chr(0xFEFF)


def nesting(text: str) -> int:
    """How deep the arrays and objects of `text` nest, counted on the text."""
    depth = most = 0
    for token in NESTING.finditer(text):
        if token[0] in ("[", "{"):
            depth += 1
            most = max(most, depth)
        elif token[0] in ("]", "}"):
            depth -= 1
    return most


def reference(data: bytes) -> tuple[str, int, Any]:
    """How a side that reads MAX_DEPTH deep answers the text `data`, as ADR-0014 rules: "read",
    "refused", or "either", where a receiver may refuse it; how deep the text nests; and the
    value read, or None."""
    try:
        text = data.decode()
    except UnicodeDecodeError:
        return "refused", nesting(data.decode(errors="replace")), None
    if text.startswith(BYTE_ORDER_MARK):  # a reader may ignore it (RFC 8259, §8.1)
        result, depth, value = reference(data[3:])
        return "refused" if result == "refused" else "either", depth, value
    depth = nesting(text)
    if depth > MAX_DEPTH:
        return "refused", depth, None
    try:
        value, must, may = survey(text)
    except ValueError:
        return "refused", depth, None
    return "refused" if must else "either" if may else "read", depth, value


# SemVer 2.0.0 (https://semver.org/spec/v2.0.0.html, read 2026-12-01): a normal version of three
# numbers without leading zeros (§2), a pre-release (§9) and build metadata (§10) of identifiers in
# ASCII's letters, digits and hyphen, and an order (§11) in which numbers have any size.
SEMVER_DIGITS = frozenset("0123456789")
SEMVER_CHARACTERS = SEMVER_DIGITS | frozenset(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-")
# A pre-release identifier, as it orders: a number below any text (§11).
Identifier = tuple[int, int, str]


def semver_number(text: str) -> int | None:
    """A number of SemVer's: digits in ASCII, without a leading zero (§2, §9)."""
    if not text or not set(text) <= SEMVER_DIGITS or (len(text) > 1 and text[0] == "0"):
        return None
    return int(text)


def semver(version: str) -> tuple[list[int], list[Identifier]] | None:
    """What orders a version: its three numbers and its pre-release's identifiers, its build
    metadata left out (§10). None when SemVer cannot read it."""
    rest, plus, build = version.partition("+")
    if plus and not all(part and set(part) <= SEMVER_CHARACTERS for part in build.split(".")):
        return None
    normal, dash, pre_release = rest.partition("-")
    numbers: list[int] = []
    for part in normal.split("."):
        number = semver_number(part)
        if number is None:
            return None
        numbers.append(number)
    if len(numbers) != 3:
        return None
    identifiers: list[Identifier] = []
    for part in pre_release.split(".") if dash else []:
        if not part or not set(part) <= SEMVER_CHARACTERS:
            return None
        if set(part) <= SEMVER_DIGITS:
            number = semver_number(part)
            if number is None:
                return None
            identifiers.append((0, number, ""))
        else:
            identifiers.append((1, 0, part))
    return numbers, identifiers


def semver_order(a: tuple[list[int], list[Identifier]],
                 b: tuple[list[int], list[Identifier]]) -> int:
    """-1, 0 or 1 as a is below, equal to or above b by SemVer's precedence (§11): numbers first,
    then a pre-release below its normal version, then identifiers one by one, a longer set above
    a shorter one that it starts with."""
    (numbers_a, pre_a), (numbers_b, pre_b) = a, b
    if numbers_a != numbers_b:
        return -1 if numbers_a < numbers_b else 1
    if pre_a == pre_b:
        return 0
    if not pre_a or not pre_b:
        return -1 if pre_a else 1
    return -1 if pre_a < pre_b else 1


def semver_readers(schemas: dict[str, Any]) -> dict[str, Draft202012Validator]:
    """The `$defs/semver` of each protocol that has one, which versions.json checks."""
    return {
        where: Draft202012Validator({**with_ecma_ends(schema), "$ref": "#/$defs/semver"})
        for where, schema in schemas.items()
        if where.startswith("protocols/") and "semver" in schema.get("$defs", {})
    }


def version_problems(vector: dict[str, Any], readers: dict[str, Draft202012Validator]) -> list[str]:
    """Problems with a vector of versions.json: its result, against the check's own reading of
    SemVer; and each version, which each protocol's `semver` must take only if SemVer reads it."""
    versions: list[str] = vector["versions"]
    read = [semver(version) for version in versions]
    problems = [
        f"{where}'s semver {'takes' if valid else 'refuses'} its version {index + 1}"
        for index, version in enumerate(versions)
        for where, reader in readers.items()
        if (valid := reader.is_valid(version)) != (read[index] is not None)
    ]
    if vector["result"] == "unreadable":
        if read[0] is not None:
            problems.append("SemVer reads it")
        return problems
    parts = [part for part in read if part is not None]
    if len(parts) < len(read):
        return [*problems, "SemVer cannot read all of its versions"]
    wanted = -1 if vector["result"] == "ascending" else 0
    problems += [
        f"its versions {index + 1} and {index + 2} are not {vector['result']}"
        for index in range(len(parts) - 1)
        if semver_order(parts[index], parts[index + 1]) != wanted
    ]
    return problems


def bucket(device_id: str, version: str) -> tuple[str, int]:
    """A device's bucket for a release (protocols/updates/README.md, Phased releases): the first 4
    bytes of the SHA-256 of `<identifier in lower case>:<version as written>` in UTF-8, read as an
    unsigned big-endian integer, modulo 100; with those 4 bytes in hexadecimal."""
    prefix = hashlib.sha256(f"{device_id.lower()}:{version}".encode()).digest()[:4]
    return prefix.hex(), int.from_bytes(prefix, "big") % 100


def offered(file: dict[str, Any], device: dict[str, str], phased: bool = False) -> str | None:
    """The version that a channel file offers a device (protocols/updates/README.md, Choosing a
    release): of its releases for the device's kind and model, above its software by SemVer's
    precedence, and whose `from` its software meets, the highest, the first listed of the same
    precedence; None for none, or for a file of another channel. A software that SemVer cannot
    read is below every version. The file has passed its schema, whose versions SemVer reads.
    Phased, the version that the device installs by itself: of the releases whose phase it is in."""
    if file["channel"] != device["channel"]:
        return None
    running = semver(device["software"])
    best: tuple[tuple[list[int], list[Identifier]], str] | None = None
    for release in file["releases"]:
        version = semver(release["version"])
        lowest = semver(release.get("from", "0.0.0"))
        assert version is not None and lowest is not None, "the schema's semver is SemVer's"
        if (release["kind"] != device["kind"] or release["model"] != device["model"]
                or (running is not None and semver_order(version, running) <= 0)
                or ("from" in release and (running is None or semver_order(running, lowest) < 0))):
            continue
        phase = release.get("rollout_percent", 100)
        if phased and bucket(device["id"], release["version"])[1] >= phase:
            continue
        if best is None or semver_order(version, best[0]) > 0:
            best = (version, release["version"])
    return None if best is None else best[1]


def choosing_problems(vector: dict[str, Any], publisher: Draft202012Validator) -> list[str]:
    """Problems with a vector of choosing.json: its file, against the channel file's schema; and
    the version that it offers, and the one that the device installs by itself, against the
    check's own choice."""
    problems = [f"its file: {error.message} (at {list(error.absolute_path)})"
                for error in publisher.iter_errors(vector["file"])]
    if problems:
        return problems
    for field, phased in (("offers", False), ("installs", True)):
        choice = offered(vector["file"], vector["device"], phased)
        if choice != vector[field]:
            problems.append(f"{field} {choice} by the check's choice, not {vector[field]}")
    return problems


def phasing_problems(vector: dict[str, Any]) -> list[str]:
    """Problems with a vector of phasing.json: its prefix and bucket, against the check's own."""
    prefix, value = bucket(vector["device_id"], vector["version"])
    return [] if (prefix, value) == (vector["prefix"], vector["bucket"]) else [
        f"prefix {prefix} and bucket {value} by the check's hash, not {vector['prefix']} and "
        f"{vector['bucket']}"]


# The app API's `$defs/name`, which says what every side shows of a value (ADR-0021): among the
# patterns of its `allOf`, one class of the characters that a name refuses, `^[^…]+$`, and one
# prefix, `^[…]*[^…]`, whose class holds the characters that show nothing.
REFUSED_CLASS = re.compile(r"\^\[\^([^\]]+)\]\+\$")
SHOWING_PREFIX = re.compile(r"\^\[([^\]]+)\]\*\[\^([^\]]+)\]")
# The characters that break or separate text, besides those of the bidi classes B and S, which a
# side shows as a space (ADR-0021): the form feed and the line separator.
BREAKS = frozenset((chr(0x0C), chr(0x2028)))
# A carriage return then a line feed, which is one line break, one newline function (the Unicode
# Standard, 5.8.1, Table 5-2), and shows as one space.
CR_LF = chr(0x0D) + chr(0x0A)


class NameCharacters(NamedTuple):
    """What the app API's `$defs/name` says of single characters: those that a name refuses,
    and those that show nothing, each as a class that matches one."""
    refused: re.Pattern[str]
    blank: re.Pattern[str]


def name_characters(schemas: dict[str, Any]) -> NameCharacters | None:
    """The classes of the app API's `$defs/name`, if its `allOf` holds exactly one pattern of
    each form; else None."""
    name = schemas.get("protocols/app/schema.json", {}).get("$defs", {}).get("name", {})
    patterns = [entry.get("pattern") for entry in name.get("allOf", []) if isinstance(entry, dict)]
    patterns = [pattern for pattern in patterns if isinstance(pattern, str)]
    refused = [match[1] for match in map(REFUSED_CLASS.fullmatch, patterns) if match]
    blank = [match[1] for match in map(SHOWING_PREFIX.fullmatch, patterns)
             if match and match[1] == match[2]]
    if len(refused) != 1 or len(blank) != 1:
        return None
    return NameCharacters(re.compile(f"[{refused[0]}]"), re.compile(f"[{blank[0]}]"))


def breaks(character: str) -> bool:
    """Whether `character` breaks or separates text, as a side shows a space in its place:
    of the bidi class B or S (UAX #9), or one of BREAKS."""
    return unicodedata.bidirectional(character) in ("B", "S") or character in BREAKS


def shown(text: str, characters: NameCharacters) -> str | None:
    """`text` as every side shows a value from outside its catalogs (ADR-0021): each character
    that breaks or separates text as a space, CR LF as one, without the others that a name
    refuses, and None when what is left shows nothing, for which a side shows what it shows for
    a missing value."""
    shows = "".join(" " if breaks(character) else character
                    for character in text.replace(CR_LF, chr(0x0A))
                    if breaks(character) or not characters.refused.fullmatch(character))
    return None if all(characters.blank.fullmatch(character) for character in shows) else shows


def showing_problems(vector: dict[str, Any], characters: NameCharacters | None) -> list[str]:
    """Problems with a vector of showing.json: what it shows, against the check's own."""
    if characters is None:
        return ["the app API's $defs/name has no class of the characters that a name refuses, "
                "or none of those that show nothing"]
    shows = shown(vector["text"], characters)
    return [] if shows == vector["shows"] else [
        f"{legible(vector['text'], characters)} shows {legible(shows, characters)} by the app "
        f"API's $defs/name, not {legible(vector['shows'], characters)}"]


def legible(value: str | None, characters: NameCharacters) -> str:
    """`value` as a problem names it: as Python writes a string, which escapes the characters
    that a name refuses, and with each character that shows nothing escaped too, but the space,
    so that a blank in the message is a space. Python leaves U+3164 and U+2800 as they are, which
    look like the two spaces that a carriage return, U+200E and a line feed show as."""
    return "".join(
        (f"\\u{ord(character):04x}" if ord(character) <= 0xFFFF else f"\\U{ord(character):08x}")
        if character != " " and characters.blank.fullmatch(character) else character
        for character in repr(value))


# The patterns of a name's `allOf`, each list with whether the check finds its two classes there.
PLANTED_NAMES: tuple[tuple[list[Any], bool], ...] = (
    (["^[^a]+$", "^[ b]*[^ b]", "^(c)*$"], True),
    (["^[^a]+$"], False),
    (["^[ b]*[^ b]"], False),
    (["^[^a]+$", "^[ b]*[^ c]"], False),
    (["^[^a]+$", "^[^c]+$", "^[ b]*[^ b]"], False),
    (["^[^a]+b$", "^[ b]*[^ b]"], False),
    (["^[^a]+$", "^[ b]*[^ b]$"], False),
    (["^[^a]+$", "^[ b]*[^ b]", "^[ c]*[^ c]"], False),
    ([None, "^[^a]+$", "^[ b]*[^ b]"], True),
)


def check_showing() -> list[str]:
    """Problems with the check of showing.json: it must read the planted names as written, find
    a problem in every showing vector when the app API has no such classes, and name a value
    with what shows nothing escaped, the space and the letters as they are."""
    problems = [
        f"tools/check.py: {'misses' if valid else 'finds'} the classes of a name in {patterns!r}"
        for patterns, valid in PLANTED_NAMES
        if (name_characters({"protocols/app/schema.json": {"$defs": {"name": {
            "allOf": [{"pattern": pattern} for pattern in patterns]}}}}) is not None) != valid
    ]
    if not showing_problems({"text": "a", "shows": "a"}, None):
        problems.append("tools/check.py: checks showing.json without the app API's name classes")
    # U+034F before a hex letter, which a shorter escape would join; a blank in what the vector
    # says; and a letter that Python's ascii() would escape.
    filler, selector, joiner, escape = chr(0x3164), chr(0xE0100), chr(0x034F), chr(92)
    planted = NameCharacters(re.compile("[b]"), re.compile(f"[ {filler}{selector}{joiner}]"))
    named = f"'Nh\u00e0{escape}u034fa{escape}u3164 {escape}U000e0100"
    if showing_problems({"text": f"Nh\u00e0{joiner}a{filler} {selector}b",
                         "shows": f"Nh\u00e0{filler}"}, planted) != [
            f"{named}b' shows {named}' by the app API's $defs/name, not 'Nh\u00e0{escape}u3164'"]:
        problems.append("tools/check.py: names a value with a character that shows nothing as it "
                        "is, or a space or a letter escaped")
    return problems


def unnamed_vector_files(names: list[str]) -> list[str]:
    """The files of vectors/ that VECTOR_FILES does not name, which nothing would check."""
    return [name for name in names if name.removesuffix(".json") not in (*VECTOR_FILES, "schema")]


def vector_bytes(vector: dict[str, Any]) -> bytes:
    """A vector's text: its `text` or its `parts` in UTF-8, or its `hex`."""
    if "hex" in vector:
        return bytes.fromhex(vector["hex"])
    if "text" in vector:
        return vector["text"].encode()
    return "".join(
        part["text"] * part.get("times", 1) if "text" in part
        else "".join(f"{part['before']}{index}{part['after']}" for index in range(part["times"]))
        for part in vector["parts"]
    ).encode()


def keyword_problem(validator: Draft202012Validator, value: Any, keyword: str) -> str | None:
    """None if `value` breaks `keyword` and nothing else, else what it breaks. A keyword counts
    where it is broken, through `$ref`, `allOf` and `if`; `anyOf`, `oneOf` and `not` count
    themselves, as jsonschema reports them."""
    kinds = sorted({error.validator for error in validator.iter_errors(value)})
    if kinds == [keyword]:
        return None
    return f"breaks {', '.join(kinds) or 'nothing'}, not {keyword} alone"


# Values, each with a schema, a keyword, and whether the value breaks that keyword alone.
PLANTED_KEYWORDS: tuple[tuple[dict[str, Any], Any, str, bool], ...] = (
    ({"maxItems": 2, "uniqueItems": True}, [1, 1], "uniqueItems", True),
    ({"maxItems": 2, "uniqueItems": True}, [1, 1, 1], "uniqueItems", False),
    ({"maxItems": 2, "uniqueItems": True}, [1, 1, 1], "maxItems", False),
    ({"maxItems": 2, "uniqueItems": True}, [1, 2], "uniqueItems", False),
    ({"$ref": "#/$defs/a", "$defs": {"a": {"allOf": [{"if": {"type": "array"},
                                                   "then": {"uniqueItems": True}}]}}},
     [1, 1], "uniqueItems", True),
    ({"anyOf": [{"maxItems": 1}, {"uniqueItems": True}]}, [1, 1], "uniqueItems", False),
)
# Vectors of choosing.json that the check must refuse: one whose file the schema refuses, though
# its choices are right; one whose file offers another version than it says; and one whose device
# installs another by itself. And vectors of phasing.json whose bucket, or whose prefix, is
# another: the planted device's are e18b4340 and 20 for 1.0.1.
PLANTED_DEVICE = {"id": "00000000-0000-4000-8000-000000000000", "channel": "stable",
                  "kind": "robot", "model": "m", "software": "1.0.0"}
PLANTED_RELEASE = {"kind": "robot", "model": "m", "version": "1.0.1",
                   "url": "https://example.com/b", "size": 1, "sha256": "0" * 64}
PLANTED_CHOICES: tuple[dict[str, Any], ...] = (
    {"device": PLANTED_DEVICE, "offers": "1.0.1", "installs": "1.0.1",
     "file": {"channel": "stable", "releases": [{**PLANTED_RELEASE, "sha256": "0"}]}},
    {"device": PLANTED_DEVICE, "offers": None, "installs": "1.0.1",
     "file": {"channel": "stable", "releases": [PLANTED_RELEASE]}},
    {"device": PLANTED_DEVICE, "offers": "1.0.1", "installs": "1.0.1",
     "file": {"channel": "stable", "releases": [{**PLANTED_RELEASE, "rollout_percent": 0}]}},
)
PLANTED_BUCKETS: tuple[dict[str, Any], ...] = (
    {"device_id": PLANTED_DEVICE["id"], "version": "1.0.1", "prefix": "e18b4340", "bucket": 21},
    {"device_id": PLANTED_DEVICE["id"], "version": "1.0.1", "prefix": "00000000", "bucket": 20},
)
# A vector of versions.json that a `semver` which takes all, the planted reader, must fail.
PLANTED_VERSIONS: tuple[dict[str, Any], ...] = ({"versions": ["v1.0.0"], "result": "unreadable"},)
PLANTED_READERS = {"planted": Draft202012Validator({"type": "string"})}
# Vectors of showing.json that the check must refuse: one that shows a U+2069, which a name
# refuses; one that loses a U+200D, which a name keeps; one that loses a line feed, which shows as
# a space; and one that shows a U+200B alone, which shows nothing.
PLANTED_SHOWS: tuple[dict[str, Any], ...] = (
    {"text": f"a{chr(0x2069)}b", "shows": f"a{chr(0x2069)}b"},
    {"text": f"a{chr(0x200D)}b", "shows": "ab"},
    {"text": f"a{chr(0x0A)}b", "shows": "ab"},
    {"text": chr(0x200B), "shows": chr(0x200B)},
)
# The planted vectors of each file whose results the check computes itself. Each runs through the
# loop of its file's vectors, under an id of its own, so that a loop that stops comparing, or that
# drops what it finds, fails it; what it finds is then taken out of the problems.
PLANTED_VECTORS: dict[str, tuple[dict[str, Any], ...]] = {
    "versions": PLANTED_VERSIONS, "choosing": PLANTED_CHOICES, "phasing": PLANTED_BUCKETS,
    "showing": PLANTED_SHOWS}


def computed_problems(name: str, vector: dict[str, Any], readers: dict[str, Draft202012Validator],
                      publisher: Draft202012Validator,
                      characters: NameCharacters | None) -> list[str]:
    """Problems with a vector of a file whose results the check computes itself, by the file's
    name, one of PLANTED_VECTORS: SemVer's order, the choice of a release, a bucket, or what a
    side shows of a value, by `characters`, the classes of the app API's name."""
    if name == "versions":
        return version_problems(vector, readers)
    if name == "choosing":
        return choosing_problems(vector, publisher)
    if name == "phasing":
        return phasing_problems(vector)
    if name == "showing":
        return showing_problems(vector, characters)
    raise ValueError(f"no computed results for vectors/{name}.json")


def check_vectors(folder: Path, schemas: dict[str, Any]) -> list[str]:
    """Problems with the test vectors of `folder`: their files, against its schema.json and
    ADR-0014; and each vector, which must be unique, at most MAX_VECTOR long, and get its result
    from the check's own reader and from the protocols' schemas, and break its `keyword` alone; or,
    for versions, get it from the check's own reading of SemVer, which the `semver` of each
    protocol that versions.json names must agree with; for showing, from the check's own
    reading of what the app API's name refuses and of what shows nothing. The check of a keyword
    must answer the planted values as written, and the check of versions must refuse a `semver`
    that takes all."""
    form = json.loads((folder / "schema.json").read_text(encoding="utf-8"))
    problems = [
        f"tools/check.py: {'refuses' if alone else 'accepts'} {value} as breaking {keyword} alone"
        for schema, value, keyword, alone in PLANTED_KEYWORDS
        if (keyword_problem(Draft202012Validator(schema), value, keyword) is None) != alone
    ]
    ids: set[str] = set()
    validating: dict[tuple[str, str], Draft202012Validator] = {}
    readers: dict[str, Draft202012Validator] = {}
    publisher = Draft202012Validator(with_ecma_ends({
        **schemas.get("protocols/updates/schema.json", {}), "$ref": "#/$defs/from_publisher"}))
    characters = name_characters(schemas)
    if unnamed_vector_files(["planted.json", "schema.json"]) != ["planted.json"]:
        problems.append("tools/check.py: misses a file of vectors that VECTOR_FILES does not name")
    names = sorted(path.name for path in folder.glob("*.json"))
    problems += [f"vectors/{name}: VECTOR_FILES does not name it, so nothing checks it"
                 for name in unnamed_vector_files(names)]
    for name in VECTOR_FILES:
        where = f"vectors/{name}.json"
        text = (folder / f"{name}.json").read_text(encoding="utf-8")
        found = [f"{where}: {problem} (ADR-0014)" for problem in held(text)]
        if not found:
            validator = Draft202012Validator(with_ecma_ends({**form, "$ref": f"#/$defs/{name}"}))
            found = [f"{where}: {error.message} (at {list(error.absolute_path)})"
                     for error in validator.iter_errors(json.loads(text))]
        problems += found
        if name == "versions" and not found:
            readers = semver_readers(schemas)
            named = [f"protocols/{protocol}/schema.json"
                     for protocol in json.loads(text)["protocols"]]
            problems += [f"{where}: {protocol} has no $defs/semver, which `protocols` names"
                         for protocol in named if protocol not in readers]
            problems += [f"{where}: `protocols` leaves out {protocol}, which has a $defs/semver"
                         for protocol in readers if protocol not in named]
        planted = [] if found else [{**vector, "id": f"planted-{name}-{index}"}
                                    for index, vector in enumerate(PLANTED_VECTORS.get(name, ()))]
        for vector in [] if found else [*json.loads(text)["vectors"], *planted]:
            label = f"{where}: {vector['id']}"
            if vector["id"] in ids:
                problems.append(f"{label}: its id is another vector's")
            ids.add(vector["id"])
            if name in PLANTED_VECTORS:
                problems += [f"{label}: {problem}" for problem in computed_problems(
                    name, vector, PLANTED_READERS if vector in planted else readers, publisher,
                    characters)]
                continue
            data = vector_bytes(vector)
            if len(data) > MAX_VECTOR:
                problems.append(f"{label}: {len(data)} bytes, more than {MAX_VECTOR}")
            result, depth, value = reference(data)
            if name == "reading":
                if vector.get("depth") != (depth if depth > MAX_DEPTH else None):
                    problems.append(f"{label}: nests {depth} deep, which `depth` must say past "
                                    f"{MAX_DEPTH} only")
                if result != vector["result"]:
                    problems.append(f"{label}: {result} as ADR-0014 rules, not {vector['result']}")
                continue
            if result != "read":
                problems.append(f"{label}: {result} as ADR-0014 rules, where a message is read")
                continue
            key = (vector["protocol"], vector["definition"])
            schema = schemas.get(f"protocols/{key[0]}/schema.json", {})
            if key[1] not in schema.get("$defs", {}):
                problems.append(f"{label}: no {key[1]} in protocols/{key[0]}/schema.json")
                continue
            if key not in validating:
                validating[key] = Draft202012Validator(
                    {**with_ecma_ends(schema), "$ref": f"#/$defs/{key[1]}"})
            valid = validating[key].is_valid(value)
            if valid != (vector["result"] == "valid"):
                problems.append(
                    f"{label}: {'valid' if valid else 'invalid'}, not {vector['result']}")
            elif "keyword" in vector:
                problem = keyword_problem(validating[key], value, vector["keyword"])
                if problem:
                    problems.append(f"{label}: {problem}")
        labels = [f"{where}: {vector['id']}: " for vector in planted]
        problems = [problem for problem in problems if not problem.startswith(tuple(labels))] + [
            f"tools/check.py: accepts {label[:-2]}, a planted vector that it must refuse"
            for label in labels if not any(problem.startswith(label) for problem in problems)]
    return problems


# The tables of a protocol's README that list its messages: a column of their types, one of who
# sends them, and maybe `Fields`, whose cells name each field in backticks. A table headed
# `Field` lists the fields of one definition, which the text right before it names as
# `$defs/<name>`, a row for each or for a few.
TYPE_COLUMNS = ("Type", "Message")
DEFINITION = re.compile(r"\$defs/(\w+)")
FIELD = re.compile(r"`([a-z][a-z0-9_]*)`")


class Table(NamedTuple):
    """A table of a README: the definitions that its section names up to its header, the text
    right before it, and the cells of its header and of its rows."""
    named: frozenset[str]
    lead: str
    header: list[str]
    rows: list[list[str]]


def tables(readme: str) -> Iterator[Table]:
    """The tables of a README."""
    lines = readme.splitlines()
    named: set[str] = set()
    lead = ""
    for index, line in enumerate(lines):
        if line.startswith("#"):
            named = set()
        named.update(DEFINITION.findall(line))
        if not line.startswith("|"):
            lead = line or lead
        elif index == 0 or not lines[index - 1].startswith("|"):
            header, _, *rows = [
                [cell.strip() for cell in row.strip()[1:].removesuffix("|").split("|")]
                for row in takewhile(lambda row: row.startswith("|"), lines[index:])]
            yield Table(frozenset(named), lead, header, rows)


def dispatched(schema: dict[str, Any], definition: str, kind: str) -> str | None:
    """The definition of its own to which `definition` of `schema` sends a message of type
    `kind`, or None: the `then` of an entry of its `allOf` whose `if` takes the bare
    `{"type": kind}`."""
    definitions = schema.get("$defs", {})
    for entry in definitions.get(definition, {}).get("allOf", []):
        condition, then = entry.get("if"), entry.get("then")
        if (isinstance(condition, dict) and isinstance(then, dict)
                and (own := then.get("$ref", "").removeprefix("#/$defs/")) in definitions
                and Draft202012Validator({"$defs": definitions, **condition})
                .is_valid({"type": kind})):
            return own
    return None


def misfielded(listed: list[str], definition: str, schema: dict[str, Any]) -> list[str]:
    """Problems with the fields that a README lists for `definition` of `schema`, which must be
    its own `properties`, each once. The fields of every message, such as `seq`, are the
    envelope's, and those in an entry of its `allOf` only bound its own."""
    own = schema["$defs"][definition].get("properties", {}).keys()
    return ([f"no `{field}`, which $defs/{definition} holds" for field in sorted(own - set(listed))]
            + [f"`{field}`, which $defs/{definition} does not hold"
               for field in sorted(set(listed) - own)]
            + [f"`{field}` of $defs/{definition} twice"
               for field, times in sorted(Counter(listed).items()) if times > 1])


class Listed(NamedTuple):
    """A message that a README lists: its sender, the definition that this sender's messages are
    of, its type, and its cell of the column `Fields`, or None without one."""
    sender: str
    definition: str
    kind: str
    fields: str | None


def listed_messages(readme: str) -> list[Listed]:
    """The messages that the tables of a protocol's README list, once for each sender, whose
    definition the table's section names as `$defs/from_<sender>…`, or else is `from_<sender>`.
    `both` stands for each other sender of its table."""
    found = []
    for table in tables(readme):
        header = table.header
        columns = [header.index(column) for column in TYPE_COLUMNS if column in header]
        if "From" not in header or not columns:
            continue
        sent = [[sender.strip().lower() for sender in row[header.index("From")].split(",")]
                for row in table.rows]
        others = sorted({sender for senders in sent for sender in senders} - {"both"})
        for row, senders in zip(table.rows, sent, strict=True):
            fields = row[header.index("Fields")] if "Fields" in header else None
            for sender in others if "both" in senders else senders:
                named = [name for name in table.named
                         if name == f"from_{sender}" or name.startswith(f"from_{sender}_")]
                definition = named[0] if len(named) == 1 else f"from_{sender}"
                found += [Listed(sender, definition, kind, fields)
                          for kind in re.findall(r"`([^`]+)`", row[columns[0]])]
    return found


def undispatched(readme: str, schema: dict[str, Any]) -> list[str]:
    """Problems with the messages that a protocol's README lists, against its schema: their
    sender's definition must dispatch each to one of its own, whose fields a `Fields` cell must
    name; a message whose cell is empty, such as set-up's `finish`, may do without one."""
    problems = []
    for sender, definition, kind, fields in listed_messages(readme):
        own = dispatched(schema, definition, kind)
        if own is None and fields != "":
            problems.append(f"`{kind}`, from {sender}, has no definition of its own "
                            f"in {definition}")
        elif own is not None and fields is not None:
            problems += [f"`{kind}`, from {sender}, lists {problem}"
                         for problem in misfielded(FIELD.findall(fields), own, schema)]
    return problems


def kinds(node: Any) -> set[str]:
    """The types of message that a schema names, where it gives the values of a `type`."""
    if isinstance(node, list):
        return set().union(*map(kinds, node))
    if not isinstance(node, dict):
        return set()
    properties = node.get("properties")
    kind = properties.get("type") if isinstance(properties, dict) else None
    own = [kind.get("const"), *kind.get("enum", [])] if isinstance(kind, dict) else []
    return set().union({name for name in own if isinstance(name, str)},
                       *map(kinds, node.values()))


def unlisted(readme: str, schema: dict[str, Any]) -> list[str]:
    """Problems with the messages that a protocol's schema dispatches from a sender: its README
    must list each."""
    listed = {(message.definition, message.kind) for message in listed_messages(readme)}
    return [f"no table lists `{kind}`, which $defs/{definition} dispatches"
            for definition in sorted(schema.get("$defs", {})) if definition.startswith("from_")
            for kind in sorted(kinds(schema))
            if (definition, kind) not in listed and dispatched(schema, definition, kind)]


def untabled(where: str, examples: dict[str, Any], readme: str,
             schema: dict[str, Any]) -> list[str]:
    """Problems with the types of an example's messages: a table of its protocol's README must
    list each, from its sender. The schema takes a type that it does not know, since a later
    minor may add it, so a misspelled one would pass with any fields. A README with no table of
    messages, such as the app API's, whose bodies are told apart by their fields, has no types
    to hold them to. A type that no table lists, but that the schema dispatches, is the README's
    to add, which `unlisted` says; one that is no text is the schema's to refuse."""
    listed = {(message.definition, message.kind) for message in listed_messages(readme)}
    return [f"{where}: messages[{index}] is of the type {message.get('type')!r}, which no table "
            f"lists from {sender}"
            for index, sender, message in messages_of(examples)
            if listed and isinstance(message.get("type"), str | None)
            and (f"from_{sender}", message.get("type")) not in listed
            and dispatched(schema, f"from_{sender}", message.get("type")) is None]


def unmatched(readme: str, schema: dict[str, Any]) -> list[str]:
    """Problems with the tables of fields of a protocol's README, against its schema: the text
    right before each must name one definition, whose fields its rows must list."""
    problems = []
    for table in tables(readme):
        if table.header[0] != "Field":
            continue
        named = DEFINITION.findall(table.lead)
        if len(named) != 1 or named[0] not in schema.get("$defs", {}):
            problems.append("the text before a table of fields names no one definition of the "
                            f"schema, as `$defs/<name>`: {table.lead!r}")
            continue
        listed = [field for row in table.rows for field in FIELD.findall(row[0])]
        problems += [f"its table lists {problem}"
                     for problem in misfielded(listed, named[0], schema)]
    return problems


# A schema, and READMEs that the check of their tables must accept (True) and refuse (False)
# against it.
PLANTED_SCHEMA: dict[str, Any] = {"$defs": {
    "is_a": {"type": "object", "required": ["type"], "properties": {"type": {"const": "a"}}},
    "is_b": {"type": "object", "required": ["type"], "properties": {"type": {"const": "b"}}},
    "a": {"type": "object"},
    "f": {"type": "object", "allOf": [{"properties": {"seq": {}}}],
          "properties": {"g": {}, "h": {}}},
    "is_f": {"type": "object", "required": ["type"], "properties": {"type": {"const": "f"}}},
    "from_v": {"allOf": [{"if": {"$ref": "#/$defs/is_f"}, "then": {"$ref": "#/$defs/f"}}]},
    "from_x": {"allOf": [{"if": {"$ref": "#/$defs/is_a"}, "then": {"$ref": "#/$defs/a"}}]},
    "from_y": {"allOf": [{"if": {"$ref": "#/$defs/is_a"}, "then": {"$ref": "#/$defs/a"}},
                         {"if": {"$ref": "#/$defs/is_b"}, "then": {"$ref": "#/$defs/a"}}]},
    "from_w": {"allOf": [{"if": {"$ref": "#/$defs/is_a"}, "then": {"type": "object"}}]},
    "from_y_in_room": {"allOf": [{"if": {"$ref": "#/$defs/is_b"}, "then": {"$ref": "#/$defs/a"}}]},
    "from_y_in_hall": {"allOf": [{"if": {"$ref": "#/$defs/is_b"}, "then": {"$ref": "#/$defs/a"}}]},
}}
TABLE = "## Messages\n\n| Type | From | Purpose |\n|---|---|---|\n"
FIELDS = "## Session\n\n| From | Message | Fields |\n|---|---|---|\n"
ROOM = "## The room\n\nAgainst `$defs/from_y_in_room`.\n\n" + TABLE.removeprefix("## Messages\n\n")
PLANTED_TABLES: tuple[tuple[str, bool], ...] = (
    (TABLE + "| `a` | x | A |\n| `a` | y | A |\n", True),
    (TABLE + "| `a` | both | A |\n| `a` | x | A |\n| `a` | y | A |\n\nText.\n", True),
    (TABLE + "| `a` | X, Y | A |\n", True),
    (FIELDS + "| X | `a` | f |\n", True),
    (FIELDS + "| V | `f` | `g`: its first, `\"2.1\"`; `h` |\n", True),
    (FIELDS + "| X | `c` | |\n", True),  # it has no field, nor a definition
    (ROOM + "| `b` | y | B |\n", True),
    (ROOM + "| `b` | y | B |\n\n" + TABLE + "| `a` | y | A |\n", True),
    (TABLE + "| `b` | y | B |\n", True),
    ("And `$defs/from_y_in_hall`.\n\n" + ROOM.removeprefix("## The room\n\n") + "| `a` | y | A |\n",
     True),  # it names two of y's, so that from_y holds its table
    (TABLE + "| `b` | x | B |\n", False),  # from_x has no `b`
    (TABLE + "| `a` | w | A |\n", False),  # its `then` is no definition
    (TABLE + "| `a`, `b` | x | A, B |\n", False),
    (TABLE + "| `b` | both | B |\n| `a` | x | A |\n| `a` | y | A |\n", False),
    (TABLE + "| `a` | z | A |\n", False),  # no from_z
    (ROOM + "| `a` | y | A |\n", False),  # from_y_in_room has no `a`
    (FIELDS + "| X | `c` | f |\n", False),
    (FIELDS + "| V | `f` | `g` |\n", False),  # no `h`
    (FIELDS + "| V | `f` | |\n", False),
    (FIELDS + "| V | `f` | `g`; `h`; `i` |\n", False),
    (FIELDS + "| V | `f` | `g`; `h`; `g` |\n", False),
    (FIELDS + "| X | `a` | `g` |\n", False),
    (FIELDS + "| V, X | `f` | `g`; `h` |\n", False),  # from_x has no `f`
)
# READMEs, with what the check must find that their tables leave out of PLANTED_KINDS.
PLANTED_KINDS: dict[str, Any] = {"$defs": {
    "a": {"type": "object"},
    "of_x": {"allOf": [
        {"if": {"type": "object", "required": ["type"], "properties": {"type": {"const": "c"}}},
         "then": {"$ref": "#/$defs/a"}}]},
    "message": {"type": "object", "properties": {"type": {"enum": ["a", "b", "c"]}}},
    "from_x": {"$ref": "#/$defs/message", "allOf": [
        {"if": {"type": "object", "required": ["type"], "properties": {"type": {"const": kind}}},
         "then": {"$ref": "#/$defs/a"}} for kind in ("a", "b")]},
    "from_y_in_room": {"allOf": [
        {"if": {"type": "object", "required": ["type"], "properties": {"type": {"enum": ["d"]}}},
         "then": {"$ref": "#/$defs/a"}}]},
}}
NO_A, NO_B = (f"no table lists `{kind}`, which $defs/from_x dispatches" for kind in "ab")
NO_D = "no table lists `d`, which $defs/from_y_in_room dispatches"
PLANTED_LISTS: tuple[tuple[str, list[str]], ...] = (
    (TABLE + "| `a`, `b` | x | A |\n\n" + ROOM + "| `d` | y | D |\n", []),
    (TABLE + "| `a` | x | A |\n\n" + ROOM + "| `d` | y | D |\n", [NO_B]),
    (TABLE + "| `a` | y | A |\n| `b` | x | B |\n\n" + ROOM + "| `d` | y | D |\n", [NO_A]),
    (TABLE + "| `a`, `b` | x | A |\n| `d` | y | D |\n", [NO_D]),  # not from_y_in_room's
    ("`a`, `b` and `d`, in no table.\n", [NO_A, NO_B, NO_D]),
)
# Examples whose types of messages the check must accept, and refuse, against a README's tables
# and PLANTED_KINDS.
TYPED = TABLE + "| `a` | x | A |\n| `c` | y | C |\n\n" + ROOM + "| `d` | y | D |\n"
PLANTED_TYPES: tuple[tuple[str, list[dict[str, Any]], bool], ...] = (
    (TYPED, [said("x", "a"), said("y", "c"), said("y_in_room", "d")], True),
    (TYPED, [said("x", "a"), said("x", "aa")], False),  # each message is read
    (TYPED, [said("x", "A")], False),  # as it is written
    (TYPED, [said("x", "b")], True),  # dispatched: its README lacks it, not the example
    (TYPED, [said("x", "c")], False),  # the other sender's
    (TYPED, [said("y", "d")], False),  # only in the room
    (TYPED, [said("y_in_room", "c")], False),  # never in the room
    (TYPED, [{"from": "x", "message": {"text": "a"}}], False),  # of no type
    (TYPED, [{"from": "x", "message": {"type": ["aa"]}}], True),  # no text: the schema's
    (TYPED, [{"from": "x", "message": {"type": {"a": 1}}}], True),
    ("`a`, in no table.\n", [said("x", "aa")], True),
)
# READMEs whose tables of fields the check must accept, and refuse, against PLANTED_SCHEMA.
OF_F = "Its fields (`$defs/f`):\n\n| Field | Meaning |\n|---|---|\n"
PLANTED_FIELDS: tuple[tuple[str, bool], ...] = (
    (OF_F + "| `g` | G, not `i` |\n| `h` | H |\n", True),
    (OF_F + "| `g`, `h` | Both |\n\nText.\n\n| `i` | Of no field |\n|---|---|\n| `i` | I |\n",
     True),
    (OF_F + "| `g`, `h` | Both |\n\n" + OF_F + "| `g` | G |\n", False),  # each table is read
    (OF_F + "| `g` | G |\n", False),  # no `h`
    (OF_F + "| `g` | G |\n| `h` | H |\n| `i` | I |\n", False),
    (OF_F + "| `g` | G |\n| `h` | H |\n| `seq` | The envelope's |\n", False),
    (OF_F + "| `g`, `h` | Both |\n| `h` | H |\n", False),
    (OF_F + "| g | G |\n| `h` | H |\n", False),
    (OF_F.replace("$defs/f", "$defs/b") + "| `g`, `h` | Both |\n", False),  # no such definition
    (OF_F.replace("$defs/f", "$defs/f` or `$defs/a") + "| `g`, `h` | Both |\n", False),
    (OF_F.replace(":\n", ":\n\nText.\n") + "| `g`, `h` | Both |\n", False),  # not right before
)


def check_dispatch() -> list[str]:
    """Problems with the check of a README's tables: it must accept and refuse the planted
    READMEs."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted README {readme!r}"
        for readme, valid in PLANTED_TABLES
        if bool(undispatched(readme, PLANTED_SCHEMA)) == valid
    ]


def check_unlisted() -> list[str]:
    """Problems with the check of what a README leaves out of its tables: it must find each
    planted message that they do not list, and no other."""
    return [
        f"tools/check.py: finds {found} unlisted in the planted README {readme!r}"
        for readme, missing in PLANTED_LISTS
        if (found := unlisted(readme, PLANTED_KINDS)) != missing
    ]


def check_typing() -> list[str]:
    """Problems with the check of the types of an example's messages: it must accept and refuse
    the planted examples."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example {messages}"
        for readme, messages, valid in PLANTED_TYPES
        if bool(untabled("planted", {"messages": messages}, readme, PLANTED_KINDS)) == valid
    ]


def check_matching() -> list[str]:
    """Problems with the check of a README's tables of fields: it must accept and refuse the
    planted READMEs."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted README {readme!r}"
        for readme, valid in PLANTED_FIELDS
        if bool(unmatched(readme, PLANTED_SCHEMA)) == valid
    ]


# Where a protocol's README names its version, which must be its schema's title's: the line
# "Version **M.m**:", and the first of its version notes, "- **M.m** adds…".
README_VERSIONS = (
    ("its version", re.compile(r"^Version \*\*(\d+)\.(\d+)\*\*:", re.MULTILINE)),
    (
        "its first version note",
        re.compile(r"^\*\*Version notes:\*\*\n- \*\*(\d+)\.(\d+)\*\*", re.MULTILINE),
    ),
)


def named_versions(readme: str, major: int, minor: int) -> list[str]:
    """Problems with the versions that a protocol's README names, against `major.minor`."""
    problems = []
    for what, pattern in README_VERSIONS:
        found = [".".join(pair) for pair in pattern.findall(readme)]
        if found != [f"{major}.{minor}"]:
            named = ", ".join(found) or "no version"
            problems.append(
                f"the README names {named} as {what}, the schema's title {major}.{minor}"
            )
    return problems


# READMEs that the check of their versions must accept, and refuse, against a version.
PLANTED_READMES: tuple[tuple[str, int, int, bool], ...] = (
    ("Version **2.2**:\n\n**Version notes:**\n- **2.2** adds.\n- 2.1 adds.\n", 2, 2, True),
    ("Version **12.10**:\n\n**Version notes:**\n- **12.10** adds.\n", 12, 10, True),
    ("Version **2.2**:\n\n**Version notes:**\n- **2.2** adds.\nVersion **2.1** came first.\n", 2, 2,
     True),
    ("Version **2.1**:\n\n**Version notes:**\n- **2.2** adds.\n", 2, 2, False),
    ("Version **2.2**:\n\n**Version notes:**\n- **2.1** adds.\n", 2, 2, False),
    ("Version **2.2**:\n\n**Version notes:**\n- 2.1 adds.\n- **2.2** adds.\n", 2, 2, False),
    ("Version **2.20**:\n\n**Version notes:**\n- **2.2** adds.\n", 2, 2, False),
    ("Version **12.2**:\n\n**Version notes:**\n- **2.2** adds.\n", 2, 2, False),
    ("Version **2.2**:\nVersion **2.1**:\n\n**Version notes:**\n- **2.2** adds.\n", 2, 2, False),
    ("**Version notes:**\n- **2.2** adds.\n", 2, 2, False),
    ("Version **2.2**:\n", 2, 2, False),
)


def check_naming() -> list[str]:
    """Problems with the check of a README's versions: it must accept and refuse the planted
    READMEs."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} {readme!r} for {major}.{minor}"
        for readme, major, minor, valid in PLANTED_READMES
        if bool(named_versions(readme, major, minor)) == valid
    ]


# A row of the root README's table of protocols: the link to a protocol's README, whose folder
# it captures, then who speaks it, then its version, which must be its schema's title's.
LISTING_ROW = re.compile(
    r"^\| \[[^\]\n]*\]\(protocols/([^/)\n]+)/README\.md\) \|[^|\n]*\|([^|\n]*)\|", re.MULTILINE
)


def listed_versions(readme: str, versions: dict[str, str]) -> list[str]:
    """Problems with the versions that the root README's table gives, against `versions`, each
    protocol's folder with the version of its schema's title."""
    rows: dict[str, list[str]] = {}
    for folder, version in LISTING_ROW.findall(readme):
        rows.setdefault(folder, []).append(version.strip())
    problems = [f"the table lists {folder}, which has no schema" for folder in rows
                if folder not in versions]
    for folder, version in versions.items():
        found = rows.get(folder, [])
        if found != [version]:
            listed = ", ".join(found) or "no version"
            problems.append(f"the table gives {folder} {listed}, its schema's title {version}")
    return problems


# Root READMEs that the check of their table must accept, and refuse, against the versions.
LISTED_CLOUD = "| [Cloud link](protocols/cloud/README.md) | A device and ai-cloud | {} | ADR |\n"
LISTED_APP = "| [App API](protocols/app/README.md) | The app and ai-cloud | 1.8 | ADR |\n"
PLANTED_LISTINGS: tuple[tuple[str, dict[str, str], bool], ...] = (
    ("| Protocol | Between | Version |\n|---|---|---|\n" + LISTED_CLOUD.format("3.5"),
     {"cloud": "3.5"}, True),
    (LISTED_CLOUD.format("3.5") + LISTED_APP, {"cloud": "3.5", "app": "1.8"}, True),
    (LISTED_CLOUD.format(" 12.10 "), {"cloud": "12.10"}, True),
    (LISTED_CLOUD.format("3.4"), {"cloud": "3.5"}, False),
    (LISTED_CLOUD.format("3.50"), {"cloud": "3.5"}, False),
    (LISTED_CLOUD.format("3.5 or 3.4"), {"cloud": "3.5"}, False),
    (LISTED_CLOUD.format("3.5") + LISTED_CLOUD.format("3.5"), {"cloud": "3.5"}, False),
    (LISTED_CLOUD.format("3.5"), {"cloud": "3.5", "app": "1.8"}, False),
    (LISTED_CLOUD.format("3.5") + LISTED_APP, {"cloud": "3.5"}, False),
    ("| [Cloud link](protocols/cloud/README.md) | 3.5 | A device | ADR |\n", {"cloud": "3.5"},
     False),
    ("", {"cloud": "3.5"}, False),
)


def check_listing() -> list[str]:
    """Problems with the check of the root README's table: it must accept and refuse the
    planted tables."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} {readme!r} for {versions}"
        for readme, versions, valid in PLANTED_LISTINGS
        if bool(listed_versions(readme, versions)) == valid
    ]


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


def previous_examples(root: Path, name: str, major: int,
                      minor: int) -> tuple[str, dict[str, Any]] | None:
    """The examples of the newest tagged version of `name`, in the repository at `root`, with
    the same major and a lower minor, by file name; None if there is none."""
    older = []
    for tag in git(root, "tag", "--list", f"{name}/v*").split():
        match = TAG.match(tag)
        if match and int(match["major"]) == major and int(match["minor"]) < minor:
            older.append((int(match["minor"]), tag))
    if not older:
        return None
    tag = max(older)[1]
    files = git(root, "ls-tree", "--name-only", f"{tag}:protocols/{name}/examples").split()
    return tag, {
        file: json.loads(git(root, "show", f"{tag}:protocols/{name}/examples/{file}"))
        for file in files
        if file.endswith(".json")
    }


def expecting_problems(examples: dict[str, dict[str, str]],
                       tests: list[dict[str, Any]]) -> list[str]:
    """Problems with the strings that the example messages give: each test names a message, by
    its ID and its catalog's language, as the catalog has it, and expects a string; and each
    message has tests with bidi isolation on and off (ADR-0020). Whether a string is the right
    one is for each component's runner, which has an MF2 library, to say."""
    problems, expected = [], set()
    for test in tests:
        tag, name = test.get("locale"), test.get("description")
        where = f"{name!r} in {tag}"
        if name not in examples.get(tag, {}):
            problems.append(f"{where} is no example message")
        elif test.get("src") != examples[tag][name]:
            problems.append(f"{where} is not the message of examples/{tag}.json")
        elif "exp" not in test:
            problems.append(f"a test of {where} expects no string")
        else:
            expected.add((tag, name, test.get("bidiIsolation", "none")))
    return problems + [
        f"{name!r} in {tag} has no expected string with bidiIsolation {isolation!r}"
        for tag, catalog in examples.items()
        for name in catalog
        for isolation in ("default", "none")
        if (tag, name, isolation) not in expected
    ]


# Tests that the check of the examples' strings must accept, and refuse, for PLANTED_CATALOGS.
# Two messages in each language, so that a check of one message alone fails.
PLANTED_CATALOGS = {
    "en": {"home.title": "{$name}'s home", "devices.empty": "No device yet."},
    "vi": {"home.title": "Nhà của {$name}", "devices.empty": "Chưa có thiết bị nào."},
}
PLANTED_TESTS = [
    {"description": name, "locale": tag, "src": message, "bidiIsolation": isolation,
     "exp": "a string"}
    for tag, catalog in PLANTED_CATALOGS.items()
    for name, message in catalog.items()
    for isolation in ("default", "none")
]
PLANTED_EXPECTING: tuple[tuple[list[dict[str, Any]], bool], ...] = (
    (PLANTED_TESTS, True),
    # No isolation is the suite's default.
    ([*PLANTED_TESTS[:-1], {k: v for k, v in PLANTED_TESTS[-1].items() if k != "bidiIsolation"}],
     True),
    ([], False),
    *((PLANTED_TESTS[:i] + PLANTED_TESTS[i + 1:], False)  # one is missing
      for i in range(len(PLANTED_TESTS))),
    *(([*PLANTED_TESTS, {**PLANTED_TESTS[0], **wrong}], False) for wrong in (
        {"description": "home.name"},  # no such message
        {"locale": "fr"},  # no such language
        {"src": "{$name}'s house"},  # the message of before a change
    )),
    # The suite's format lets a test leave out any of these.
    *(([*PLANTED_TESTS, {k: v for k, v in PLANTED_TESTS[0].items() if k != left_out}], False)
      for left_out in ("description", "locale", "src", "exp")),
)


def check_expecting() -> list[str]:
    """Problems with the check of the examples' strings: it must accept and refuse the planted
    tests."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example tests {tests}"
        for tests, valid in PLANTED_EXPECTING
        if bool(expecting_problems(PLANTED_CATALOGS, tests)) == valid
    ]


# The marks and isolates that set a text's direction, which MF2 allows between its tokens and
# around a name (MF2's grammar, `bidi`, `s`, `o` and `name`, in CLDR 49).
MF2_BIDI = "\u061c\u200e\u200f\u2066\u2067\u2068\u2069"
# An MF2 option `timeZone`, its name then `=`, with what MF2 allows between them: spaces, and
# the marks. Not `timeZoneStyle`, which names the zone that the value gives (catalogs/README.md,
# Messages).
TIME_ZONE_OPTION = re.compile(rf"\btimeZone[\s{MF2_BIDI}]*=")
# MF2's function `:datetime`, which joins a date and a time by a pattern of CLDR's that the sides'
# libraries choose apart (catalogs/README.md, Messages): its colon after the `{`, a space or a
# mark, then its name, which a mark may open, then the end of the name (MF2's grammar,
# `function`, `identifier` and `name`, in CLDR 49). Neither a namespace's function, such as
# `:x:datetime`, nor the namespace `datetime`, nor another name, such as `:datetimes`.
DATETIME_FUNCTION = re.compile(rf"(?<=[{{\s{MF2_BIDI}]):[{MF2_BIDI}]?datetime(?=[}}\s{MF2_BIDI}])")


def translating_problems(examples: dict[str, dict[str, str]]) -> list[str]:
    """Problems with the example catalogs as a whole: English is the source, and each
    translation holds its messages and no other, since the examples are every side's fixtures,
    and a message that goes takes its tests with it, unseen; no message sets the `timeZone`
    option, since an instant's zone is the code's, which gives it with the value; and no message
    uses `:datetime`, since a date with a time is two placeholders, which the message's own words
    join (catalogs/README.md, Messages)."""
    source = examples.get("en")
    problems = [] if source is not None else ["catalogs/examples: no en.json, the source"]
    for tag, catalog in examples.items():
        where = f"catalogs/examples/{tag}.json"
        if source is not None:
            problems += [f"{where}: {key} is not in en.json"
                         for key in sorted(set(catalog) - set(source))]
            problems += [f"{where}: no {key}, which en.json has"
                         for key in sorted(set(source) - set(catalog))]
        problems += [f"{where}: {key} sets the timeZone option, which the code gives"
                     for key, message in sorted(catalog.items())
                     if TIME_ZONE_OPTION.search(message)]
        problems += [f"{where}: {key} uses :datetime, where a date with a time is :date and :time"
                     for key, message in sorted(catalog.items())
                     if DATETIME_FUNCTION.search(message)]
    return problems


# MF2's marks, written apart from MF2_BIDI, so that a mark that it leaves out fails a case.
PLANTED_MARKS = "\u061c\u200e\u200f\u2066\u2067\u2068\u2069"
# Example catalogs that the check of the examples as a whole must accept, and refuse.
PLANTED_TRANSLATING: tuple[tuple[dict[str, dict[str, str]], bool], ...] = (
    (PLANTED_CATALOGS, True),
    # A translation without one of English's messages, each in turn.
    *(({**PLANTED_CATALOGS, "vi": {k: v for k, v in PLANTED_CATALOGS["vi"].items() if k != name}},
       False) for name in PLANTED_CATALOGS["vi"]),
    ({**PLANTED_CATALOGS, "vi": {**PLANTED_CATALOGS["vi"], "home.name": "Tên nhà"}}, False),
    ({"vi": PLANTED_CATALOGS["vi"]}, False),  # no source
    # A message that sets a time zone, in each language, with spaces and marks before its `=`,
    # each of MF2's spaces, LF, U+3000, tab and CR (MF2's `ws`, in CLDR 49); and messages that
    # name the zone that the value gives, or hold the option's name in their text or at the
    # end of a longer name.
    *(({**PLANTED_CATALOGS, tag: {**PLANTED_CATALOGS[tag], "devices.empty": message}}, valid)
      for tag, message, valid in (
          ("en", "{$time :time timeZone=|UTC|}", False),
          ("vi", "{$time :time timeZone = $zone}", False),
          ("en", "{$time :time timeZone\n=|UTC|}", False),
          ("vi", "{$time :time timeZone\u3000= $zone}", False),
          ("en", "{$time :time timeZone\t=|UTC|}", False),
          ("vi", "{$time :time timeZone\r= $zone}", False),
          *(("en", f"{{$time :time timeZone {mark} =|UTC|}}", False) for mark in PLANTED_MARKS),
          ("en", "At {$time :time timeZoneStyle=long}", True),
          ("vi", "Lúc {$time :time timeZoneStyle = short}", True),
          ("en", "Set timeZone in the code.", True),
          ("vi", "{$time :x:time start_timeZone=|UTC|}", True),
          # A date with a time that `:datetime` joins, in each language, after a value and
          # alone, then options, the `}` or marks after it, MF2's other spaces before and
          # after it, LF, U+3000, tab and CR (MF2's `ws`, in CLDR 49); and the two
          # placeholders, a namespace's function, the namespace `datetime`, another name and
          # a literal.
          ("en", "Expires {$time :datetime}", False),
          ("vi", "Hết hạn {$time :datetime dateLength=long timePrecision=minute}", False),
          ("en", "{:datetime}", False),
          ("en", "Expires {$time\n:datetime}", False),
          ("vi", "Hết hạn {$time\u3000:datetime}", False),
          ("en", "{$time :datetime\u3000dateLength=long}", False),
          ("vi", "{$time :datetime\n}", False),
          ("en", "{$time\t:datetime\r}", False),
          ("vi", "{$time\r:datetime\t}", False),
          *(("en", f"{{$time {mark}:{mark}datetime{mark}}}", False) for mark in PLANTED_MARKS),
          ("en", "Expires on {$time :date length=long} at {$time :time}", True),
          ("en", "{$time :x:datetime}", True),
          ("en", "{$time :datetime:x}", True),
          ("en", "{$time :datetimes}", True),
          ("en", "{|:datetime|}", True))),
)


def check_translating() -> list[str]:
    """Problems with the check of the example catalogs as a whole: it must accept and refuse
    the planted catalogs."""
    return [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted example catalogs "
        f"{catalogs}"
        for catalogs, valid in PLANTED_TRANSLATING
        if bool(translating_problems(catalogs)) == valid
    ]


def bare_expression(name: str) -> re.Pattern[str]:
    """An expression of the variable `name` that names no function: its `{`, spaces or marks,
    the variable, whose name a mark may open, then spaces or marks, and an attribute or the `}`
    (MF2's grammar, `variable-expression`, `variable` and `name`, in CLDR 49). Not a longer
    name."""
    return re.compile(rf"\{{[\s{MF2_BIDI}]*\$[{MF2_BIDI}]?{re.escape(name)}(?=[\s{MF2_BIDI}]*[@}}])")


def declared_input(name: str) -> re.Pattern[str]:
    """A `.input` of the variable `name` that names a function: `.input`, then its expression,
    where a space comes before the function (MF2's grammar, `input-declaration`)."""
    return re.compile(rf"\.input[\s{MF2_BIDI}]*\{{[\s{MF2_BIDI}]*\$[{MF2_BIDI}]?{re.escape(name)}"
                      rf"[\s{MF2_BIDI}]+:")


def dated_problems(examples: dict[str, dict[str, str]],
                   tests: list[dict[str, Any]]) -> list[str]:
    """Problems with the example messages that show a date: an argument that a test of the
    message, in any language, gives as a `datetime` names a function in each expression of it,
    or in its `.input`. `messageformat2` formats a date with none as `:datetime`, and
    `messageformat` as `String(date)` (ADR-0031, decision 2). A catalog gives no argument's
    type: only the tests tell a date."""
    dated: dict[Any, set[str]] = {}
    for test in tests:
        for param in test.get("params", []):
            if param.get("type") == "datetime":
                dated.setdefault(test.get("description"), set()).add(param.get("name"))
    return [
        f"catalogs/examples/{tag}.json: {key} shows ${name} with no function, which "
        "messageformat2 formats as :datetime"
        for tag, catalog in sorted(examples.items())
        for key, message in sorted(catalog.items())
        for name in sorted(dated.get(key, set()))
        if bare_expression(name).search(message) and not declared_input(name).search(message)
    ]


# A test of `devices.empty` in Vietnamese that gives `$time` as a date, so that a check that
# reads only the tests of the message's own language fails a case in English.
PLANTED_DATE = [{"description": "devices.empty", "locale": "vi",
                 "params": [{"name": "time", "type": "datetime", "value": "2026-12-18T09:35:00Z"}]}]
# English messages of `devices.empty` that the check of the dates must accept, and refuse: an
# expression of `$time` with no function, alone, with an attribute, with LF and U+3000 around
# it, and with each mark before and after its name; one after another of `$time` with a
# function; one in a `.input`, also with an attribute, and one in a `.local`, whose later
# function the rule does not follow; and the two placeholders, a `.input` with a function, a
# longer name, a literal, and another argument with no function.
PLANTED_DATED: tuple[tuple[str, bool], ...] = (
    ("Expires {$time}", False),
    ("Expires {$time @translate=no}", False),
    (f"Expires {{\n$time{chr(0x3000)}}}", False),
    *((f"Expires {{{mark}${mark}time{mark}}}", False) for mark in PLANTED_MARKS),
    ("Expires on {$time :date length=long} at {$time}", False),
    (".input {$time}\n{{Expires {$time}}}", False),
    (".input {$time @translate=no}\n{{Expires {$time}}}", False),
    (".local $when = {$time}\n{{Expires {$when :date}}}", False),
    ("Expires on {$time :date length=long} at {$time :time}", True),
    (".input {$time :date length=long}\n{{Expires {$time}}}", True),
    ("Expires {$times}", True),
    ("Expires {|$time|}", True),
    ("Expires {$name}", True),
)


def check_dated() -> list[str]:
    """Problems with the check of the example messages that show a date: it must accept and
    refuse the planted messages, and accept one with no function whose tests give no date."""
    problems = [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted message {message!r}, "
        "whose test gives a date"
        for message, valid in PLANTED_DATED
        if bool(dated_problems(
            {**PLANTED_CATALOGS, "en": {**PLANTED_CATALOGS["en"], "devices.empty": message}},
            PLANTED_DATE)) == valid
    ]
    if dated_problems(
            {**PLANTED_CATALOGS, "en": {**PLANTED_CATALOGS["en"], "devices.empty": "{$time}"}},
            [{**PLANTED_DATE[0], "params": [{"name": "time", "value": "2026-12-18"}]}]):
        problems.append("tools/check.py: refuses a value that no test gives as a date")
    return problems


def check_catalogs(folder: Path) -> list[str]:
    """Problems with the catalogs of `folder`: the example catalogs follow their schema, and each
    translation holds the English source's IDs and no other, the strings they give are whole and
    in the test suite's format, and every file of MF2's test suite is JSON."""
    schema = json.loads((folder / "schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(with_ecma_ends(schema))
    examples = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((folder / "examples").glob("*.json"))
    }
    problems = []
    for tag, catalog in examples.items():
        for error in validator.iter_errors(catalog):
            problems.append(f"catalogs/examples/{tag}.json: {error.message}")
    if validator.is_valid({"setup.code.title\n": "Set-up"}):
        problems.append("tools/check.py: accepts a message ID that ends in a newline")
    problems += translating_problems(examples)
    suite = json.loads((folder / "mf2-tests" / "schemas" / "v0" / "tests.schema.json")
                       .read_text(encoding="utf-8"))
    expecting = json.loads((folder / "example-tests.json").read_text(encoding="utf-8"))
    wrong = [error.message for error in
             Draft202012Validator(with_ecma_ends(suite)).iter_errors(expecting)]
    if not wrong:  # its tests are read in a file of the suite's format only
        defaults = expecting.get("defaultTestProperties", {})
        merged = [{**defaults, **test} for test in expecting["tests"]]
        wrong = expecting_problems(examples, merged)
        problems += dated_problems(examples, merged)
    problems += [f"catalogs/example-tests.json: {problem}" for problem in wrong]
    tests = sorted((folder / "mf2-tests" / "tests").rglob("*.json"))
    for path in tests:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            problems.append(f"catalogs/{path.relative_to(folder).as_posix()}: {error}")
    if not tests:
        problems.append("catalogs/mf2-tests: no tests")
    print(f"catalogs: {len(examples)} examples, {len(tests)} files of MF2's tests")
    return problems


# ADR-0010: what every engine reads alike in a pattern, by RFC 9485's grammar (section 3).
# Outside a class, the characters to which I-Regexp gives a meaning: any other is itself.
SPECIAL = frozenset("()*+.?[\\]{|}")
# What a backslash may escape: I-Regexp's SingleCharEsc, but for "-" outside a class, which
# ECMA-262 refuses with the u flag.
ESCAPES = frozenset("()*+.?[\\]^{|}nrt")
CLASS_ESCAPES = ESCAPES | {"-"}
# Pairs in a class that Python warns may become set operations.
SET_OPERATIONS = ("&&", "||", "~~")
# Patterns that the reader must accept, and must refuse: it proves nothing until it has
# refused one.
PLANTED_GOOD = (
    "^[a-z]+$",
    "^https?://",
    "^(about:blank|/app/v[0-9]+/problems/[a-z][a-z0-9_]{0,63})$",
    "^\\.[a-z]{2,}$",
    "^[A-Za-z0-9_-]{43}$",
    "^[-a]$",
    "^[^\u0000-\u001f\u007f-\u009f]+$",
    "^([0-9a-f]{2}){1,32}$",
)
PLANTED_BAD = (
    "^\\d+$",
    "^[^@\\s]+@[^@\\s]+$",
    "^a.b$",
    "^\\p{L}+$",
    "^a\\-b$",
    "^a^b$",
    "^a$b$",
    "a$",
    "^[a&&b]$",
    "^[^]$",
    "^a**$",
    "^(a$",
    "^a)$",
    "^a{3,1}$",
    "^[z-a]$",
    "^(?:a)$",
    "^a*?$",
    "^a\\$",
    "^[a-z-0]$",
    "^{2}$",
    "^\\u00e9$",
)


class PatternError(ValueError):
    """Where a pattern leaves ADR-0010's rules."""


class PatternReader:
    """Reads the body of a pattern, between its anchors, by RFC 9485's grammar and within
    ADR-0010: no dot, no Unicode property, no anchor inside, no escaped "-" outside a class."""

    def __init__(self, body: str) -> None:
        self.body = body
        self.at = 0

    def fail(self, why: str) -> NoReturn:
        raise PatternError(f"{why}, at {self.at} of its body")

    def peek(self) -> str | None:
        return self.body[self.at] if self.at < len(self.body) else None

    def take(self) -> str:
        char = self.body[self.at]
        if 0xD800 <= ord(char) <= 0xDFFF:
            self.fail("a lone surrogate")
        self.at += 1
        return char

    def read(self) -> None:
        self.regexp()
        if self.at != len(self.body):
            self.fail("a ')' that closes no group")

    def regexp(self) -> None:
        # i-regexp = branch *( "|" branch )
        self.branch()
        while self.peek() == "|":
            self.take()
            self.branch()

    def branch(self) -> None:
        # branch = *piece, and piece = atom [ quantifier ]
        while self.peek() not in (None, "|", ")"):
            self.atom()
            self.quantifier()

    def atom(self) -> None:
        char = self.take()
        if char == "(":
            self.regexp()
            if self.peek() != ")":
                self.fail("a group that is not closed")
            self.take()
        elif char == "[":
            self.char_class()
        elif char == "\\":
            self.escape(ESCAPES)
        elif char == ".":
            self.fail("a dot, which engines read differently")
        elif char in "^$":
            self.fail(f"{char!r}, an anchor, inside the body")
        elif char in SPECIAL:
            self.fail(f"{char!r} where a character belongs")

    def escape(self, allowed: frozenset[str]) -> None:
        if self.peek() is None:
            self.fail("a backslash that escapes nothing")
        char = self.take()
        if char not in allowed:
            self.fail(f"the escape \\{char}")

    def quantifier(self) -> None:
        # quantifier = ( "*" / "+" / "?" ) / "{" QuantExact [ "," [ QuantExact ] ] "}"
        if self.peek() in ("*", "+", "?"):
            self.take()
        elif self.peek() == "{":
            self.take()
            low = high = self.number()
            if self.peek() == ",":
                self.take()
                high = None if self.peek() == "}" else self.number()
            if self.peek() != "}":
                self.fail("a range quantifier that is not closed")
            self.take()
            if high is not None and high < low:
                self.fail("a range quantifier whose bounds are reversed")
        else:
            return
        if self.peek() in ("*", "+", "?", "{"):
            self.fail("a second quantifier")

    def number(self) -> int:
        start = self.at
        while (char := self.peek()) is not None and "0" <= char <= "9":
            self.take()
        if self.at == start:
            self.fail("a range quantifier without its number")
        return int(self.body[start : self.at])

    def char_class(self) -> None:
        # charClassExpr = "[" [ "^" ] ( "-" / CCE1 ) *CCE1 [ "-" ] "]"
        start = self.at
        if self.peek() == "^":
            self.take()
        items = 0
        while True:
            char = self.peek()
            if char is None:
                self.fail("a class that is not closed")
            if char == "]" and items:
                self.take()
                break
            if char == "-":
                self.take()
                if items and self.peek() != "]":
                    self.fail("a '-' in a class that makes no range")
            else:
                self.class_char()
                if self.peek() == "-" and self.body[self.at + 1 : self.at + 2] not in ("]", ""):
                    self.take()
                    self.class_char()
            items += 1
        if any(pair in self.body[start : self.at] for pair in SET_OPERATIONS):
            self.fail("a pair in a class that Python reads as a set operation to come")

    def class_char(self) -> None:
        char = self.take()
        if char == "\\":
            self.escape(CLASS_ESCAPES)
        elif char in "[]":
            self.fail(f"{char!r} in a class, unescaped")


def pattern_problem(pattern: str) -> str | None:
    """Why `pattern` leaves ADR-0010's rules, or None if it keeps to them."""
    if not pattern.startswith("^"):
        return "it does not start with ^"
    body = pattern[1:-1] if pattern.endswith("$") else pattern[1:]
    try:
        PatternReader(body).read()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            re.compile(pattern)
    except (PatternError, re.error, FutureWarning) as error:
        return str(error)
    return None


def schema_patterns(node: Any, where: str = "") -> Iterator[tuple[str, str]]:
    """The regular expressions of a schema, with where they are: its patterns, and the keys
    of its patternProperties."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "pattern" and isinstance(value, str):
                yield f"{where}/pattern", value
            elif key == "patternProperties" and isinstance(value, dict):
                for expression, subschema in value.items():
                    yield f"{where}/patternProperties", expression
                    yield from schema_patterns(subschema, f"{where}/patternProperties")
            else:
                yield from schema_patterns(value, f"{where}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from schema_patterns(value, f"{where}/{index}")


def check_patterns(schemas: dict[str, Any]) -> list[str]:
    """Problems with the patterns of `schemas`, by file, against ADR-0010; and with the
    reader itself, which must accept and refuse the planted ones."""
    problems = [f"tools/check.py: refuses {p!r}" for p in PLANTED_GOOD if pattern_problem(p)]
    problems += [
        f"tools/check.py: accepts {p!r}" for p in PLANTED_BAD if pattern_problem(p) is None
    ]
    count = 0
    for file, schema in schemas.items():
        for where, pattern in schema_patterns(schema):
            count += 1
            if (problem := pattern_problem(pattern)) is not None:
                problems.append(f"{file}#{where}: {problem} (ADR-0010)")
    print(f"patterns: {count}, against ADR-0010")
    return problems


# The keywords that apply to one type of value only (JSON Schema 2020-12, Validation §6 and
# Core §10). Ajv's strict mode asks that a schema using one declare that type, in itself or
# in a schema for the same value, and never through a $ref ("strictTypes"), so that an app
# compiles every schema here strictly.
TYPED_KEYWORDS: dict[str, frozenset[str]] = {
    "object": frozenset({
        "properties", "patternProperties", "additionalProperties", "propertyNames",
        "unevaluatedProperties", "required", "minProperties", "maxProperties",
        "dependentRequired", "dependentSchemas",
    }),
    "array": frozenset({
        "items", "prefixItems", "contains", "minContains", "maxContains", "unevaluatedItems",
        "minItems", "maxItems", "uniqueItems",
    }),
    "string": frozenset({"minLength", "maxLength", "pattern", "format"}),
    "number": frozenset({
        "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
    }),
}
SAME_VALUE = frozenset({"allOf", "anyOf", "oneOf", "if", "then", "else", "not", "dependentSchemas"})
SUBSCHEMA_MAPS = frozenset({"properties", "patternProperties", "dependentSchemas", "$defs"})
SUBSCHEMA_LISTS = frozenset({"allOf", "anyOf", "oneOf", "prefixItems"})
SUBSCHEMAS = frozenset({
    "if", "then", "else", "not", "items", "contains", "additionalProperties",
    "unevaluatedProperties", "unevaluatedItems", "propertyNames",
})


def subschemas(node: dict[str, Any], where: str) -> Iterator[tuple[str, Any, str]]:
    """The keyword, the schema and the place of each schema right inside `node`."""
    for key, value in node.items():
        if key in SUBSCHEMA_MAPS and isinstance(value, dict):
            for name, subschema in value.items():
                yield key, subschema, f"{where}/{key}/{name}"
        elif key in SUBSCHEMA_LISTS and isinstance(value, list):
            for index, subschema in enumerate(value):
                yield key, subschema, f"{where}/{key}/{index}"
        elif key in SUBSCHEMAS:
            yield key, value, f"{where}/{key}"


def untyped(node: Any, declared: frozenset[str] = frozenset(), where: str = "") -> Iterator[str]:
    """The places in a schema that use a keyword of a type which neither they nor a schema for
    the same value above them declare."""
    if not isinstance(node, dict):
        return
    own = node.get("type", ())
    types = declared | frozenset([own] if isinstance(own, str) else own)
    if "integer" in types:
        types |= {"number"}
    for kind, keywords in TYPED_KEYWORDS.items():
        if kind not in types and (used := sorted(keywords & node.keys())):
            yield f"{where or '/'}: {', '.join(used)}, without \"type\": \"{kind}\""
    for key, subschema, place in subschemas(node, where):
        inherited = types if key in SAME_VALUE else frozenset()
        if key == "propertyNames":  # a property's name is a string, as Ajv knows
            inherited = frozenset({"string"})
        yield from untyped(subschema, inherited, place)


# Schemas that the check of declared types must accept (True) and refuse (False).
PLANTED_SCHEMAS: tuple[tuple[dict[str, Any], bool], ...] = (
    ({"type": "object", "properties": {"a": {"type": "string", "pattern": "^a$"}}}, True),
    ({"type": "object", "oneOf": [{"required": ["a"]}, {"not": {"required": ["b"]}}]}, True),
    ({"type": "object", "properties": {"required": {"type": "array"}}}, True),
    ({"type": "integer", "minimum": 1}, True),
    ({"type": ["array", "null"], "items": {"type": "string"}}, True),
    ({"type": "object", "propertyNames": {"pattern": "^a$"}}, True),
    ({"required": ["a"]}, False),
    ({"type": "string", "required": ["a"]}, False),
    ({"type": "object", "properties": {"a": {"pattern": "^a$"}}}, False),
    ({"type": "object", "oneOf": [{"properties": {"a": {"pattern": "^a$"}}}]}, False),
    ({"type": "object", "additionalProperties": {"minimum": 1}}, False),
    ({"type": "object", "properties": {"a": {"required": ["b"]}}}, False),  # not its own type
    ({"type": "array", "items": {"maxLength": 2}}, False),
    ({"$defs": {"a": {"type": "object"}}, "allOf": [{"$ref": "#/$defs/a"}], "required": []}, False),
    ({"type": "object", "then": {"properties": {"a": {"minItems": 1}}}}, False),
)


def check_types(schemas: dict[str, Any]) -> list[str]:
    """Problems with the declared types of `schemas`, by file; and with the check itself, which
    must accept and refuse the planted schemas."""
    problems = [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted schema {schema}"
        for schema, valid in PLANTED_SCHEMAS
        if valid != (next(untyped(schema), None) is None)
    ]
    for file, schema in schemas.items():
        problems += [f"{file}#{place} (Ajv's strictTypes)" for place in untyped(schema)]
    return problems


def unbounded(node: Any, where: str = "") -> Iterator[str]:
    """The places in a schema whose uniqueItems has no maxItems or no items beside it.

    Comparing the items is quadratic when they cannot be sorted: jsonschema 4.26.0 compares
    each with every other (`_utils.uniq`), and so does Ajv 8.20.0 unless `items` declares only
    scalar types (`vocabularies/validation/uniqueItems.js`, `loopN2`). Ajv checks maxItems
    first and stops at the first error; ai-cloud and ai-robot compare the items only when the
    array's own maxItems and items allow them. Both count on those two keywords standing beside
    uniqueItems, in the same schema."""
    if not isinstance(node, dict):
        return
    if node.get("uniqueItems") is True and not {"maxItems", "items"} <= node.keys():
        yield f"{where or '/'}: uniqueItems without maxItems and items beside it"
    for _, subschema, place in subschemas(node, where):
        yield from unbounded(subschema, place)


# Schemas that the check of uniqueItems must accept (True) and refuse (False).
PLANTED_BOUNDS: tuple[tuple[dict[str, Any], bool], ...] = (
    ({"type": "array", "items": {"type": "string"}, "maxItems": 2, "uniqueItems": True}, True),
    ({"type": "array", "uniqueItems": False}, True),
    ({"type": "object", "properties": {"uniqueItems": {"type": "boolean"}}}, True),
    ({"type": "array", "items": {"type": "string"}, "uniqueItems": True}, False),
    ({"type": "array", "maxItems": 2, "uniqueItems": True}, False),
    ({"$defs": {"a": {"type": "array", "uniqueItems": True}}}, False),
    ({"type": "object", "properties": {"a": {"type": "array", "uniqueItems": True}}}, False),
    ({"allOf": [{"maxItems": 2, "items": {}}, {"uniqueItems": True}]}, False),
    ({"type": "array", "items": {"type": "array", "uniqueItems": True}}, False),
)


def check_bounds(schemas: dict[str, Any]) -> list[str]:
    """Problems with the arrays of unique items of `schemas`, by file; and with the check
    itself, which must accept and refuse the planted schemas."""
    problems = [
        f"tools/check.py: {'refuses' if valid else 'accepts'} the planted schema {schema}"
        for schema, valid in PLANTED_BOUNDS
        if valid != (next(unbounded(schema), None) is None)
    ]
    for file, schema in schemas.items():
        problems += [f"{file}#{place}" for place in unbounded(schema)]
    return problems


# Definitions that two schemas hold alike, but for their descriptions: the name of the person
# who drops in, on the cloud link, is a name of the app API (protocols/cloud/README.md, Drop In).
SAME_DEFINITIONS = (
    ("protocols/cloud/schema.json", "person_name", "protocols/app/schema.json", "name"),
)


def undescribed(value: Any) -> Any:
    """A schema without its descriptions: each `description` that is a text, so that a property
    of that name stays."""
    if isinstance(value, dict):
        return {key: undescribed(item) for key, item in value.items()
                if not (key == "description" and isinstance(item, str))}
    return [undescribed(item) for item in value] if isinstance(value, list) else value


def check_same_definitions(schemas: dict[str, Any]) -> list[str]:
    """Problems with the definitions that SAME_DEFINITIONS pairs: both are there, and alike but
    for their descriptions."""
    problems = []
    for file, name, other_file, other in SAME_DEFINITIONS:
        held = schemas.get(file, {}).get("$defs", {}).get(name)
        model = schemas.get(other_file, {}).get("$defs", {}).get(other)
        if held is None or model is None:
            problems.append(f"{file}#/$defs/{name}: it or {other_file}#/$defs/{other}, "
                            f"which it must equal, is missing")
        elif undescribed(held) != undescribed(model):
            problems.append(f"{file}#/$defs/{name}: not {other_file}#/$defs/{other}, but for "
                            f"its descriptions")
    return problems


def main(root: Path = ROOT) -> int:
    """Check the repository at `root`: 1 if it has problems, which this prints, else 0. Each
    check that runs here has its case in tools/test_check.py."""
    problems: list[str] = check_catalogs(root / "catalogs")
    problems += check_expecting()
    problems += check_translating()
    problems += check_dated()
    problems += check_reading()
    problems += check_linking()
    problems += check_first_hellos()
    problems += check_sessioning()
    problems += check_speaking()
    problems += check_agreeing()
    problems += check_numbering()
    problems += check_progressing()
    problems += check_later_features()
    problems += check_shapes()
    problems += check_endpoints()
    problems += check_holding()
    problems += check_showing()
    problems += check_naming()
    problems += check_listing()
    problems += check_dispatch()
    problems += check_unlisted()
    problems += check_typing()
    problems += check_matching()
    schemas = {
        path.relative_to(root).as_posix(): json.loads(path.read_text(encoding="utf-8"))
        for path in [*sorted(root.glob("protocols/*/schema.json")), root / "catalogs/schema.json",
                     root / "vectors/schema.json"]
    }
    Draft202012Validator.check_schema(schemas["vectors/schema.json"])
    problems += check_patterns(schemas)
    problems += check_types(schemas)
    problems += check_same_definitions(schemas)
    problems += check_bounds(schemas)
    problems += check_vectors(root / "vectors", schemas)
    versions: dict[str, str] = {}
    for folder in sorted(path for path in (root / "protocols").iterdir() if path.is_dir()):
        name = folder.name
        schema = json.loads((folder / "schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        version = VERSION.search(schema.get("title", ""))
        if not version:
            problems.append(f"{name}: the schema's title gives no version")
            continue
        major, minor = int(version[1]), int(version[2])
        versions[name] = f"{major}.{minor}"
        readme = (folder / "README.md").read_text(encoding="utf-8")
        problems += [f"{name}/README.md: {problem}" for problem in
                     named_versions(readme, major, minor)]
        for of_tables in (undispatched, unlisted, unmatched):
            problems += [f"{name}/README.md: {problem}" for problem in of_tables(readme, schema)]
        examples = sorted((folder / "examples").glob("*.json"))
        if not examples:
            problems.append(f"{name}: no examples")
        for path in examples:
            text = path.read_text(encoding="utf-8")
            problems += [
                f"{name}/examples/{path.name}: {problem} (ADR-0014)" for problem in held(text)
            ]
            where, data = f"{name}/examples/{path.name}", json.loads(text)
            shapes = shape_problems(where, name, data, senders_of(schema))
            problems += shapes  # its messages are read in a file of the right shape only
            problems += [] if shapes else check_examples(where, data, schema)
            problems += [] if shapes else untabled(where, data, readme, schema)
            problems += [] if shapes else spoken_problems(where, data, major, minor)
            problems += [] if shapes else numbering_problems(where, name, data)
            problems += [] if shapes else progress_problems(where, name, data)
            problems += [] if shapes else feature_problems(where, name, data)
            problems += link_problems(where, data) if name == "app" and not shapes else []
            problems += (endpoint_problems(where, data, readme)
                         if name == "app" and not shapes else [])
            problems += first_hello_problems(where, data) if name == "app" and not shapes else []
            problems += session_problems(where, data) if name == "cloud" and not shapes else []
            problems += agreed_problems(where, data) if name == "cloud" and not shapes else []
        previous = previous_examples(root, name, major, minor)
        if previous:
            tag, old = previous
            for file, data in old.items():
                where = f"{tag} {file}, against {major}.{minor}"
                problems += check_examples(where, data, schema)
                problems += untabled(where, data, readme, schema)
        print(f"{name} {major}.{minor}: {len(listed_messages(readme))} messages in its tables, "
              f"{len(examples)} examples"
              + (f", and those of {previous[0]}" if previous else ""))
    problems += [f"README.md: {problem}" for problem in
                 listed_versions((root / "README.md").read_text(encoding="utf-8"), versions)]
    for problem in problems:
        print("PROBLEM:", problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
