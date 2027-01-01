# SPDX-License-Identifier: MIT
"""Test that tools/check.py's `main` runs every check, on a small planted repository: it finds
no problem there, runs each `check_…` function, whatever a new one checks, and finds each
fault planted in a file, at that file. What each check accepts and refuses is planted beside it,
in check.py.

    python -m unittest discover tools

Needs what check.py needs, and git.
"""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

import check


def sends(**kinds: str) -> dict[str, Any]:
    """The definition of a sender, whose messages of each type `kind` are `kinds[kind]`'s."""
    return {"type": "object", "required": ["type"], "allOf": [
        {"if": {"type": "object", "required": ["type"], "properties": {"type": {"const": kind}}},
         "then": {"$ref": f"#/$defs/{own}"}} for kind, own in kinds.items()]}


def readme(version: str, tables: str = "") -> str:
    return (f"Version **{version}**:\n- It adds.\n\n**Version notes:**\n- **{version}** adds.\n"
            + tables)


def spoken(entry: dict[str, Any], protocol: str, **fields: Any) -> dict[str, Any]:
    """A planted entry whose message names the version `protocol`, with `fields`."""
    return {**entry, "message": {**entry["message"], "protocol": protocol, **fields}}


# The planted repository: a cloud link whose `hello`s and numbered `event`s the README lists,
# set-up, whose `hello`s and `event`s it numbers too, the app API, and the update channels,
# which the check of the vectors reads, each with one example; the vectors, one whose result is
# the check's own reading, and one whose result is a schema's; and the catalogs. The cloud
# link's example sends a number twice, a duplicate that its receiver ignores; its device and
# the app API's failed an install, with its progress, as the cloud link 3.9 has it (FAILED), and
# the app API's gives the fields of its first hello, at the endpoint that its README specifies.
TEXT, NUMBER = {"type": "string"}, {"type": "integer"}
FAILED = check.installs("failed", progress=1)
OPENING = check.planted_hellos("2026-12-19T04:00:00.100Z", "2026-12-19T04:00:00.200Z")
NAME = {"type": "string", "allOf": [
    {"pattern": f"^[^{chr(0x2069)}]+$"}, {"pattern": f"^[ {chr(0x200B)}]*[^ {chr(0x200B)}]"}]}
FILES: dict[str, Any] = {
    "README.md": "| Protocol | Between | Version |\n|---|---|---|\n"
                 "| [Cloud link](protocols/cloud/README.md) | A device and ai-cloud | 3.9 |\n"
                 "| [Set-up](protocols/setup/README.md) | The app and a device | 2.2 |\n"
                 "| [App API](protocols/app/README.md) | The app and ai-cloud | 1.2 |\n"
                 "| [Updates](protocols/updates/README.md) | A publisher and a device | 1.0 |\n",
    "protocols/cloud/README.md": readme("3.9", """
## Messages

| Type | From | Purpose |
|---|---|---|
| `hello` | Device, cloud | The first message |
| `event` | Device | Something that happened |

Its fields (`$defs/device_hello`):

| Field | Meaning |
|---|---|
| `time` | The device's clock |
| `resume` | The session to resume |
| `protocol` | The version it speaks |
"""),
    "protocols/cloud/schema.json": {"title": "The cloud link, version 3.9", "$defs": {
        "device_hello": {"type": "object", "properties": {
            "time": TEXT, "resume": {"type": "object"}, "protocol": TEXT}},
        "cloud_hello": {"type": "object", "properties": {
            "session": TEXT, "resumed": {"type": "boolean"}, "time": TEXT, "protocol": TEXT}},
        "event": {"type": "object", "properties": {"seq": NUMBER}},
        "person_name": {**NAME, "description": "A name of the app API"},
        "from_device": sends(hello="device_hello", event="event"),
        "from_cloud": sends(hello="cloud_hello")}},
    "protocols/cloud/examples/hello.json": {
        "description": "A session opens, and the device sends two events, the second twice.",
        "messages": [
            {"note": "The device connects."},
            *(spoken(entry, "3.9", **(FAILED if entry["from"] == "device" else {}))
              if "message" in entry else entry for entry in OPENING["messages"]),
            check.said("device", seq=1), check.said("device", seq=2),
            check.said("device", seq=2)]},
    "protocols/setup/README.md": readme("2.2", """
## Messages

| Type | From | Purpose |
|---|---|---|
| `hello` | App, device | The first message |
| `event` | App | Something that happened |
"""),
    "protocols/setup/schema.json": {"title": "Set-up, version 2.2", "$defs": {
        "hello": {"type": "object", "properties": {"seq": NUMBER, "reply_to": NUMBER}},
        "event": {"type": "object", "properties": {"seq": NUMBER}},
        "from_app": sends(hello="hello", event="event"),
        "from_device": sends(hello="hello")}},
    "protocols/setup/examples/session.json": {
        "description": "The device answers the app's hello, and the app sends an event.",
        "messages": [check.said("app", "hello", seq=1),
                     check.said("device", "hello", seq=1, reply_to=1),
                     check.said("app", seq=2)]},
    "protocols/app/README.md": readme(
        "1.2", "\nA device: `GET /app/v1/homes/{home_id}/devices/{device_id}`.\n"),
    "protocols/app/schema.json": {"title": "The app API, version 1.2", "$defs": {
        "name": NAME,
        "from_app": {"type": "object"}, "from_cloud": {"type": "object"}}},
    "protocols/app/examples/device.json": {
        "description": "The app reads a device.", "cloud_link": {"d": "3.9"}, "messages": [
            {"from": "app", "request": "GET /app/v1/homes/h/devices/d"},
            {"from": "cloud", "status": 200,
             "message": {"id": "d", "kind": "robot", "model": "m", "software": "0.1.0",
                         "connected": True,
                         "update": {**check.PLANTED_ACTIONS, **FAILED["update"]}}}]},
    "protocols/updates/README.md": readme("1.0"),
    "protocols/updates/schema.json": {"title": "Update channels, version 1.0", "$defs": {
        "from_publisher": {"type": "object", "properties": {"releases": {
            "type": "array", "items": {"type": "object", "properties": {
                "sha256": {"type": "string", "minLength": 64}}}}}}}},
    "protocols/updates/examples/stable.json": {
        "description": "A channel without a release.",
        "messages": [{"from": "publisher", "message": {"channel": "stable", "releases": []}}]},
    "vectors/schema.json": {"$defs": {name: {"type": "object"} for name in check.VECTOR_FILES}},
    **{f"vectors/{name}.json": {"vectors": []} for name in check.VECTOR_FILES},
    "vectors/versions.json": {"protocols": [], "vectors": []},
    "vectors/reading.json": {"vectors": [{"id": "read", "text": "{}", "result": "read"}]},
    "vectors/validating.json": {"vectors": [{
        "id": "validated", "protocol": "cloud", "definition": "device_hello",
        "text": '{"time": 5}', "result": "invalid"}]},
    "catalogs/schema.json": {"type": "object", "propertyNames": {"pattern": "^[a-z.]+$"}},
    **{f"catalogs/examples/{tag}.json": catalog
       for tag, catalog in check.PLANTED_CATALOGS.items()},
    "catalogs/example-tests.json": {"tests": check.PLANTED_TESTS},
    "catalogs/mf2-tests/schemas/v0/tests.schema.json": {"type": "object"},
    "catalogs/mf2-tests/tests/syntax.json": {"tests": []},
}

# Faults that `main` must find in the planted repository: the files that each changes, with the
# text that it takes from each and the text that it puts there, or None for no file; and the
# start of each problem that `main` must then print, and no other.
CLOUD, SETUP, APP = "protocols/cloud", "protocols/setup", "protocols/app"
FAULTS: dict[str, tuple[dict[str, tuple[str, str] | None], str]] = {
    "a session made after its hello": (
        {f"{CLOUD}/examples/hello.json": ("04:00:00.200Z", "04:00:00.110Z")},
        "cloud/examples/hello.json: messages[3] gives a session made after its time"),
    "a version above its protocol's": (
        {f"{CLOUD}/examples/hello.json": ('"protocol": "3.9"', '"protocol": "3.10"')},
        "cloud/examples/hello.json: messages[1] names 3.10, above its protocol's 3.9"),
    "a cloud's version above the device's": (
        {f"{CLOUD}/examples/hello.json": ('"protocol": "3.9"', '"protocol": "3.8"')},
        "cloud/examples/hello.json: messages[3] names 3.9, a minor above the 3.8 of the "
        "device's hello, messages[1]"),
    "a message of a misspelled type": (
        {f"{SETUP}/examples/session.json": ('"type": "event"', '"type": "evnet"')},
        "setup/examples/session.json: messages[2] is of the type 'evnet', which no table lists "
        "from app"),
    "a number used twice": (
        {f"{SETUP}/examples/session.json": ('"seq": 2', '"seq": 1')},
        "setup/examples/session.json: messages[2] has `seq` 1, not above 1"),
    "an update without its cloud link": (
        {f"{APP}/examples/device.json": ('"3.9"', '"3.8"')},
        "app/examples/device.json: d has `actions`, which the cloud link 3.8"),
    "a device's first hello without its update": (
        {f"{APP}/examples/device.json": ('"update": {', '"updates": {')},
        "app/examples/device.json: messages[1] gives d `kind`, `model` and `software` of its "
        "first `hello`, but not `update`"),
    "a progress that the cloud link does not measure, in a device's hello": (
        {"README.md": ("| 3.9 |", "| 3.13 |"),
         f"{CLOUD}/README.md": (readme("3.9"), readme("3.13")),
         f"{CLOUD}/schema.json": ("version 3.9", "version 3.13"),
         f"{CLOUD}/examples/hello.json": ('"protocol": "3.9"', '"protocol": "3.13"')},
        "cloud/examples/hello.json: messages[1] has `progress` with `failed`, which the cloud "
        "link 3.13"),
    "a progress that the cloud link does not measure, in the app API": (
        {f"{APP}/examples/device.json": ('"3.9"', '"3.13"')},
        "app/examples/device.json: d has `progress` with `failed`, which the cloud link 3.13"),
    "a request to an endpoint that the README does not specify": (
        {f"{APP}/examples/device.json": ('"GET /app/v1/homes/h/devices/d"',
                                         '"GET /app/v1/homes/h/device/d"')},
        "app/examples/device.json: messages[0] asks for an endpoint that the README does not "
        "specify"),
    "a Drop In that the cloud link does not carry, in a device's hello": (
        {f"{CLOUD}/examples/hello.json": ('"protocol": "3.9"',
                                          '"protocol": "3.9", "drop_in": {"on": false}')},
        "cloud/examples/hello.json: messages[1] has the Drop In's `drop_in`, which the cloud "
        "link 3.9"),
    "a Drop In that the cloud link does not carry, in the app API": (
        {f"{APP}/examples/device.json": ('"message": {"id": "d"',
                                         '"message": {"id": "d", "drop_in": {"on": false}')},
        "app/examples/device.json: d has `drop_in`, which the cloud link 3.9"),
    "a set-up that the cloud link does not carry, in a device's hello": (
        {f"{CLOUD}/examples/hello.json": ('"protocol": "3.9"',
                                          '"protocol": "3.9", "setup": {"open": false}')},
        "cloud/examples/hello.json: messages[1] has set-up's `setup`, which the cloud link 3.9"),
    "a set-up that the cloud link does not carry, in the app API": (
        {f"{APP}/examples/device.json": ('"message": {"id": "d"',
                                         '"message": {"id": "d", "setup": {"open": false}')},
        "app/examples/device.json: d has `setup`, which the cloud link 3.9"),
    "a person's name unlike the app's": (
        {f"{CLOUD}/schema.json": ('"person_name": {"type": "string"',
                                  '"person_name": {"type": "string", "maxLength": 1')},
        "protocols/cloud/schema.json#/$defs/person_name: not "),
    "a person's name that the cloud link lacks": (
        {f"{CLOUD}/schema.json": ('"person_name": {', '"person_named": {')},
        "protocols/cloud/schema.json#/$defs/person_name: it or "),
    "a message that its schema refuses": (
        {f"{CLOUD}/examples/hello.json": ('"resumed": false', '"resumed": "no"')},
        "cloud/examples/hello.json: 'no' is not of type 'boolean'"),
    "an example in another shape": (
        {f"{CLOUD}/examples/hello.json": ('"description"', '"summary"')},
        "cloud/examples/hello.json: "),
    "a text that no side can hold": (
        {f"{CLOUD}/examples/hello.json": ("The cloud answers.", "\\u0000")},
        "cloud/examples/hello.json: "),
    "an example of the version before, refused": (
        {f"{CLOUD}/schema.json": ('"resumed": {"type": "boolean"}', '"resumed": {"const": 0}'),
         f"{CLOUD}/examples/hello.json": ('"resumed": false', '"resumed": 0')},
        "cloud/v3.8 hello.json, against 3.9: "),
    "no example": (
        {f"{CLOUD}/examples/hello.json": None}, "cloud: no examples"),
    "a title without a version": (
        {"protocols/updates/schema.json": (", version 1.0", ""),
         "README.md": ("| [Updates](protocols/updates/README.md) | A publisher and a device "
                       "| 1.0 |\n", "")},
        "updates: the schema's title gives no version"),
    "another version in a README": (
        {f"{CLOUD}/README.md": ("Version **3.9**", "Version **3.8**")},
        "cloud/README.md: the README names 3.8 as its version"),
    "another version in the root README": (
        {"README.md": ("| 3.9 |", "| 3.8 |")}, "README.md: the table gives cloud 3.8"),
    "a message that the schema does not define": (
        {f"{CLOUD}/README.md": ("| `hello` |", "| `hello`, `hallo` |")},
        "cloud/README.md: `hallo`, from "),
    "a message missing from a README": (
        {f"{CLOUD}/README.md": ("| `hello` | Device, cloud |", "| `hello` | Device |")},
        "cloud/README.md: no table lists `hello`, which $defs/from_cloud dispatches"),
    "a field missing from a README": (
        {f"{CLOUD}/README.md": ("| `resume` | The session to resume |\n", "")},
        "cloud/README.md: its table lists no `resume`, which $defs/device_hello holds"),
    "a field that the schema does not hold": (
        {f"{CLOUD}/README.md": ("| `time` | The device's clock |\n",
                                "| `time` | The device's clock |\n| `zone` | Its zone |\n")},
        "cloud/README.md: its table lists `zone`, which $defs/device_hello does not hold"),
    **{f"a pattern that engines read apart, in {file}": (
        {file: ('"$defs": {', '"$defs": {"digits": {"type": "string", "pattern": "\\\\d"}, ')},
        f"{file}#/$defs/digits/pattern: ")
       for file in ("protocols/updates/schema.json", "vectors/schema.json")},
    "a keyword without its type": (
        {f"{CLOUD}/schema.json": ('"resume": {"type": "object"}', '"resume": {"required": []}')},
        "protocols/cloud/schema.json#/$defs/device_hello/properties/resume: "),
    "unique items without a bound": (
        {f"{CLOUD}/schema.json": ('"resume": {"type": "object"}',
                                  '"resume": {"type": ["array", "object"], "uniqueItems": true}')},
        "protocols/cloud/schema.json#/$defs/device_hello/properties/resume: "),
    "another reading of a text": (
        {"vectors/reading.json": ('"text": "{}"', '"text": "{"')}, "vectors/reading.json: read: "),
    "another answer of a schema": (
        {"vectors/validating.json": ('"result": "invalid"', '"result": "valid"')},
        "vectors/validating.json: validated: "),
    "a translation without a message": (
        {"catalogs/examples/vi.json": ('"devices.empty"', '"devices.none"')},
        "catalogs/example"),
    "a date shown with no function": (
        {"catalogs/example-tests.json": (
            '"locale": "en", "src": "{$name}\'s home"',
            '"locale": "en", "params": [{"name": "name", "type": "datetime", '
            '"value": "2026-12-18T09:35:00Z"}], "src": "{$name}\'s home"')},
        "catalogs/examples/"),
    "a suite that is no JSON": (
        {"catalogs/mf2-tests/tests/syntax.json": ("}", "")},
        "catalogs/mf2-tests/tests/syntax.json: "),
}


def written(content: Any) -> str:
    return content if isinstance(content, str) else json.dumps(content)


class MainTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name)
        for file, content in FILES.items():
            cls.write(file, written(content))
        check.git(cls.root, "init", "--quiet")
        check.git(cls.root, "add", ".")
        check.git(cls.root, "-c", "user.name=planted", "-c", "user.email=planted@example.com",
                  "-c", "commit.gpgsign=false", "commit", "--quiet", "--message", "planted")
        check.git(cls.root, "-c", "tag.gpgsign=false", "tag", "cloud/v3.8")

    @classmethod
    def write(cls, file: str, text: str) -> None:
        path = cls.root / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def problems(self) -> list[str]:
        """The problems that `main` prints for the planted repository, whose status it returns."""
        with redirect_stdout(io.StringIO()) as printed:
            status = check.main(self.root)
        found = [line.removeprefix("PROBLEM: ") for line in printed.getvalue().splitlines()
                 if line.startswith("PROBLEM: ")]
        self.assertEqual(status, 1 if found else 0)
        return found

    def test_finds_no_problem(self) -> None:
        self.assertEqual(self.problems(), [])

    def test_runs_each_check(self) -> None:
        names = [name for name in vars(check) if name.startswith("check_")]
        self.assertIn("check_sessioning", names)
        planted = {name: mock.Mock(return_value=[f"found by {name}"]) for name in names}
        with mock.patch.multiple(check, **planted):
            found = self.problems()
        self.assertEqual({f"found by {name}" for name in names} - set(found), set())

    def test_finds_each_fault(self) -> None:
        for fault, (changes, expected) in FAULTS.items():
            with self.subTest(fault):
                try:
                    for file, change in changes.items():
                        text = written(FILES[file])
                        if change is None:
                            (self.root / file).unlink()
                            continue
                        self.assertIn(change[0], text)
                        self.write(file, text.replace(*change, 1))
                    found = self.problems()
                finally:
                    for file in changes:
                        self.write(file, written(FILES[file]))
                self.assertNotEqual(found, [])
                self.assertEqual([line for line in found if not line.startswith(expected)], [])


if __name__ == "__main__":
    unittest.main()
