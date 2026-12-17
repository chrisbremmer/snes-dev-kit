"""Check stable metadata and reject unsafe inputs without running any project code."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.project_info import create, load


class ProjectInfoTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.project = self.root / "trial"
        self.project.mkdir()
        self.path = self.project / "snes.json"

    def test_legacy_and_new(self):
        self.assertIsNone(load(self.project))
        for template in ("reef", "orbit"):
            info = create(template)
            self.assertNotEqual(create(template)["id"], info["id"])
            self.path.write_text(json.dumps(info))
            self.assertEqual(load(self.project), info)
        with self.assertRaises(ValueError):
            create("unknown")

    def test_rename_keeps_id(self):
        info = create("reef")
        self.path.write_text(json.dumps(dict(info, title="星の海"), ensure_ascii=False))
        moved = self.project.rename(self.root / "new name")
        self.assertEqual(load(moved)["id"], info["id"])
        self.assertEqual(load(moved)["title"], "星の海")

    def test_invalid_fields(self):
        info = create("orbit")
        for change in ({"schema": True}, {"schema": 2}, {"id": "not-an-id"},
                       {"id": "00000000-0000-0000-0000-000000000000"},
                       {"id": 12}, {"command": "build.sh"}, {"title": "x" * 81},
                       {"title": "  "}, {"controls": ["A"]}, {"controls": "x" * 257},
                       {"objective": "a\nb"}, {"objective": "a\u202eb"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.path.write_text(json.dumps({**info, **change}))
                load(self.project)

    def test_invalid_documents(self):
        data = json.dumps(create("reef")).encode()
        for raw in (b"{}", b"[]", b"\xff", b"[" * 1500, data + b" " * 4096,
                    b'{"schema":1,' + data[1:]):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                self.path.write_bytes(raw)
                load(self.project)

    def test_redirection(self):
        alias = self.root / "alias"
        alias.symlink_to(self.project)
        with self.assertRaises(ValueError):
            load(alias)
        target = self.root / "external"
        self.path.symlink_to(target)
        with self.assertRaises(ValueError):
            load(self.project)
        target.write_text(json.dumps(create("reef")))
        with self.assertRaises(ValueError):
            load(self.project)
