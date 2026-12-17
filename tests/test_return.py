"""Verify project identity and the last passing build through the SDK CLI."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import UUID

from tools.emulation import ROOT, cores

REQUIRED = [ROOT / "toolchains/cc65/bin" / name for name in ("ca65", "ld65")]
REQUIRED.extend([ROOT / "build/core.dylib", ROOT / "toolchains" / cores["bsnes"]])


@unittest.skipUnless(all(p.is_file() for p in REQUIRED), "Run tools/setup.sh for return tests")
class ReturnTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)
        self.game = self.cwd / "first game"
        self.cli("new", self.game)
        self.pointer = self.game / "build/last-tested.json"

    def cli(self, command, project, ok=True):
        run = subprocess.run([sys.executable, ROOT / "tools/sdk.py", command, project],
                             cwd=self.cwd, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0 if ok else 1, run.stderr + run.stdout)
        result = json.loads(run.stdout)
        self.assertIs(result["ok"], ok)
        return result

    def test_identity_and_source_drift_without_execution(self):
        first = self.cli("status", self.game)
        identity = first["project"]["id"]
        self.assertEqual(str(UUID(identity)), identity)
        self.assertIsNone(first["last_tested"])
        self.assertFalse(self.pointer.exists())
        self.assertNotIn("url", self.cli("reopen", self.game, ok=False))
        built = self.cli("test", self.game)

        renamed = self.game.rename(self.cwd / "new name")
        metadata = renamed / "snes.json"
        info = json.loads(metadata.read_text())
        info["title"] = "New title"
        metadata.write_text(json.dumps(info))
        result = self.cli("status", renamed)
        self.assertEqual(result["project"]["id"], identity)
        self.assertEqual(result["project"]["title"], "New title")
        self.assertEqual(result["last_tested"]["sha256"], built["sha256"])
        self.assertIs(result["sources_match"], True)
        self.assertIs(result["default_script_matches"], True)

        (renamed / "art.py").write_text("raise RuntimeError('status must not run the generator')")
        result = self.cli("status", renamed)
        self.assertIs(result["sources_match"], False)
        self.assertEqual(result["last_tested"]["sha256"], built["sha256"])

    def test_failed_test_and_plain_build_preserve_last_pass(self):
        first = self.cli("test", self.game)
        previous = self.pointer.read_bytes()
        source = self.game / "game.s"
        source.write_text(source.read_text().replace("REEF RUN", "STAR RUN"))
        other = self.cli("build", self.game)
        self.assertNotEqual(first["sha256"], other["sha256"])
        self.assertEqual(self.pointer.read_bytes(), previous)
        script = self.game / "playtest.json"
        script.write_text(script.read_text().replace("same_as", "different_from"))
        failure = self.cli("test", self.game, ok=False)
        self.assertIs(failure["replay"]["ok"], False)
        self.assertEqual(self.pointer.read_bytes(), previous)
        result = self.cli("status", self.game)
        self.assertIs(result["default_script_matches"], False)
        self.assertEqual(result["last_tested"]["sha256"], first["sha256"])

    def test_promotion_preserves_nonregular_path(self):
        self.pointer.parent.mkdir()
        os.mkfifo(self.pointer)
        self.cli("test", self.game, ok=False)
        self.assertTrue(self.pointer.is_fifo())

    def test_foreign_pointer_and_modified_rom_rejected(self):
        built = self.cli("test", self.game)
        other = self.cwd / "other"
        self.cli("new", other)
        self.assertEqual(self.cli("build", other)["sha256"], built["sha256"])
        (other / "build/last-tested.json").write_bytes(self.pointer.read_bytes())
        self.cli("status", other, ok=False)

        original = self.pointer.read_text()
        self.pointer.write_text('{"sha256":"discarded",' + original[1:])
        self.cli("status", self.game, ok=False)
        self.pointer.write_text(original)
        saved = self.pointer.rename(self.cwd / "moved.json")
        self.pointer.symlink_to(saved)
        self.cli("status", self.game, ok=False)
        self.pointer.unlink()
        saved.rename(self.pointer)

        rom = Path(built["artifact"])
        data = bytearray(rom.read_bytes())
        data[0] ^= 1
        rom.unlink()
        rom.write_bytes(data)
        self.cli("status", self.game, ok=False)
        self.assertNotIn("url", self.cli("reopen", self.game, ok=False))
