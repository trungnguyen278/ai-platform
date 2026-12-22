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


# The planted repository: a cloud link whose `hello`s and numbered `event`s the README lists,
# the app API, and the update channels, which the check of the vectors reads, each with one
# example; the vectors, one whose result is the check's own reading, and one whose result is a
# schema's; and the catalogs.
TEXT = {"type": "string"}
FILES: dict[str, Any] = {
    "README.md": "| Protocol | Between | Version |\n|---|---|---|\n"
                 "| [Cloud link](protocols/cloud/README.md) | A device and ai-cloud | 3.9 |\n"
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
"""),
    "protocols/cloud/schema.json": {"title": "The cloud link, version 3.9", "$defs": {
        "device_hello": {"type": "object", "properties": {
            "time": TEXT, "resume": {"type": "object"}}},
        "cloud_hello": {"type": "object", "properties": {
            "session": TEXT, "resumed": {"type": "boolean"}, "time": TEXT}},
        "event": {"type": "object", "properties": {"seq": {"type": "integer"}}},
        "from_device": sends(hello="device_hello", event="event"),
        "from_cloud": sends(hello="cloud_hello")}},
    "protocols/cloud/examples/hello.json": {
        "description": "A session opens, and the device sends two events.", "messages": [
            *check.planted_hellos("2026-12-19T04:00:00.100Z",
                                  "2026-12-19T04:00:00.200Z")["messages"],
            check.said("device", seq=1), check.said("device", seq=2)]},
    "protocols/app/README.md": readme("1.2"),
    "protocols/app/schema.json": {"title": "The app API, version 1.2", "$defs": {
        "name": {"type": "string", "allOf": [
            {"pattern": f"^[^{chr(0x2069)}]+$"},
            {"pattern": f"^[ {chr(0x200B)}]*[^ {chr(0x200B)}]"}]},
        "from_app": {"type": "object"}, "from_cloud": {"type": "object"}}},
    "protocols/app/examples/device.json": {
        "description": "The app reads a device.", "cloud_link": {"d": "3.9"}, "messages": [
            {"from": "app", "request": "GET /app/v1/homes/h/devices/d"},
            {"from": "cloud", "status": 200,
             "message": {"id": "d", "update": check.PLANTED_ACTIONS}}]},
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
CLOUD, APP = "protocols/cloud", "protocols/app"
FAULTS: dict[str, tuple[dict[str, tuple[str, str] | None], str]] = {
    "a session made after its hello": (
        {f"{CLOUD}/examples/hello.json": ("04:00:00.200Z", "04:00:00.110Z")},
        "cloud/examples/hello.json: messages[2] gives a session made after its time"),
    "a version above its protocol's": (
        {f"{CLOUD}/examples/hello.json": ('"type": "hello", "time"',
                                          '"type": "hello", "protocol": "3.10", "time"')},
        "cloud/examples/hello.json: messages[0] names 3.10, above its protocol's 3.9"),
    "a number used twice": (
        {f"{CLOUD}/examples/hello.json": ('"seq": 2', '"seq": 1')},
        "cloud/examples/hello.json: messages[4] has `seq` 1, not above 1"),
    "an update without its cloud link": (
        {f"{APP}/examples/device.json": ('"3.9"', '"3.8"')},
        "app/examples/device.json: d has `actions`, which the cloud link 3.8"),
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
