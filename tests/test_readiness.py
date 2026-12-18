"""Static preview checks run against a disposable kit without loading libraries."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import readiness


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.core = self.root / "toolchains" / readiness.cores["bsnes"]
        self.host = self.root / "build/core.dylib"
        self.page = self.root / "tools/play.html"
        for path in (self.core, self.host, self.page):
            path.parent.mkdir(parents=True)
            path.write_bytes(b"GAME_TITLE GAME_MOVEMENT DIGEST RATE")
        (self.core.parent / ".git").mkdir()
        for mock in [patch.object(readiness, "ROOT", self.root),
                     patch.object(readiness.platform, "system", return_value="Darwin"),
                     patch.object(readiness.platform, "machine", return_value="arm64"),
                     patch.object(readiness, "run", side_effect=self.command)]:
            mock.start()
            self.addCleanup(mock.stop)
        self.revision = readiness.PIN
        self.dirty = False
        self.exports = readiness.CORE_API | {"boot", "step"}

    def command(self, args, directory):
        if args[0] == "git":
            if args[1] == "rev-parse":
                return self.revision
            if self.dirty:
                raise ValueError("private detail")
            return ""
        self.assertEqual(args[:4], ["/usr/bin/nm", "-arch", "arm64", "-gU"])
        return "\n".join("00000000 T _" + name for name in self.exports)

    def test_ready(self):
        report = readiness.check()
        self.assertTrue(report["ready"])
        self.assertEqual(report["checks"]["host"]["sha256"], hashlib.sha256(self.host.read_bytes()).hexdigest())

    def test_wrong_or_modified_checkout(self):
        self.revision = "0" * 40
        self.assertFalse(readiness.check()["checks"]["bsnes_source"]["ok"])
        self.revision = readiness.PIN
        self.dirty = True
        report = readiness.check()
        self.assertFalse(report["ready"])
        self.assertNotIn("private detail", json.dumps(report))

    def test_reports_multiple_problems(self):
        self.host.unlink()
        self.core.unlink()
        self.page.write_bytes(b"truncated")
        report = readiness.check()
        self.assertFalse(report["ready"])
        self.assertEqual(report["setup"], "tools/setup.sh")
        for name in ("bsnes", "host", "preview"):
            self.assertTrue(report["checks"][name]["error"])

    def test_rejects_redirects_and_missing_symbols(self):
        self.host.unlink()
        self.host.symlink_to(self.core)
        self.exports.remove("retro_run")
        checks = readiness.check()["checks"]
        self.assertFalse(checks["host"]["ok"])
        self.assertFalse(checks["bsnes"]["ok"])

    def test_optional_core_requires_its_own_clean_checkout(self):
        core = self.root / "toolchains" / readiness.cores["snes9x"]
        core.parent.mkdir(parents=True)
        (core.parent.parent / ".git").mkdir()
        core.touch()
        with self.assertRaises(ValueError):
            readiness.native_paths("snes9x")
        self.revision = readiness.PINS["snes9x"]
        self.assertEqual(readiness.native_paths("snes9x"), (core, self.host))
        self.dirty = True
        with self.assertRaises(ValueError):
            readiness.native_paths("snes9x")

    def test_redirected_native_host(self):
        self.host.unlink()
        self.host.symlink_to(self.core)
        with self.assertRaises(ValueError):
            readiness.native_paths("bsnes")

    def test_identity_uses_regular_bounded_libraries(self):
        self.assertEqual(readiness.native_hashes('bsnes')[self.host.name],
                         hashlib.sha256(self.host.read_bytes()).hexdigest())
        with self.host.open('wb') as file:
            file.truncate(32*1024*1024 + 1)
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            readiness.native_hashes('bsnes')
