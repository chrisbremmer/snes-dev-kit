"""Run a generated project from a working directory outside the kit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools.emulation import ROOT, cores
from tools.sdk import preview_bytes

REQUIRED = [ROOT / "toolchains/cc65/bin" / tool for tool in ("ca65", "ld65")]
REQUIRED.extend([ROOT / "build/core.dylib", ROOT / "toolchains" / cores["bsnes"]])


class PreviewIdentityTests(unittest.TestCase):
    def test_replaced_artifact_cannot_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "candidate.sfc"
            data = bytes(32768)
            report = {"artifact": str(path), "sha256": hashlib.sha256(data).hexdigest()}
            path.write_bytes(data)
            self.assertEqual(preview_bytes(report), data)
            path.write_bytes(b"x" + data[1:])
            with self.assertRaisesRegex(ValueError, "changed"):
                preview_bytes(report)


@unittest.skipUnless(all(p.is_file() for p in REQUIRED), "Run tools/setup.sh for workflow tests")
class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)
        self.game = self.cwd / "edited game"
        self.cli("new", self.game.name)
        self.script = self.game / "playtest.json"

    def cli(self, *args, ok=True):
        run = subprocess.run([sys.executable, ROOT / "tools/sdk.py", *args], cwd=self.cwd,
                             text=True, capture_output=True, timeout=60)
        self.assertEqual(run.returncode, 0 if ok else 1, run.stderr + run.stdout)
        report = json.loads(run.stdout)
        self.assertIs(report["ok"], ok)
        return report

    def test_generated_script_tracks_current_build(self):
        self.assertEqual(self.script.read_bytes(), (ROOT / "examples/pause.json").read_bytes())
        first = self.cli("build", self.game.name)
        game = self.game / "game.s"
        game.write_text(game.read_text().replace("REEF RUN", "STAR RUN"))
        report = self.cli("test", self.game.name)
        self.assertNotEqual(first["sha256"], report["sha256"])
        replay = report["replay"]
        self.assertIs(replay["ok"], True)
        self.assertEqual(replay["assertions"], 3)
        self.assertEqual(replay["rom_sha256"], report["sha256"])
        folder = Path(replay["evidence"])
        trace = json.loads((folder / "trace.json").read_text())
        self.assertEqual(trace["build"]["sha256"], report["sha256"])
        self.assertEqual(trace["build"]["sources"], report["sources"])
        self.assertEqual(trace["build"]["artifact"], "game.sfc")
        data = Path(report["artifact"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), report["sha256"])
        self.assertEqual((folder / "game.sfc").read_bytes(), data)
        self.assertEqual((folder / "script.json").read_bytes(), self.script.read_bytes())

    def test_failed_assertion_keeps_capture(self):
        self.script.write_text(self.script.read_text().replace("same_as", "different_from"))
        report = self.cli("test", self.game.name, ok=False)
        replay = report["replay"]
        self.assertIs(replay["ok"], False)
        folder = Path(replay["evidence"])
        trace = json.loads((folder / "trace.json").read_text())
        self.assertIs(trace["passed"], False)
        last = trace["trace"][-1]
        self.assertEqual(last["checks"], {"different_from": False})
        self.assertEqual(hashlib.sha256((folder / last["file"]).read_bytes()).hexdigest(),
                         last["png_sha256"])

    def test_older_project_can_supply_external_script(self):
        self.script.rename(self.cwd / "external.json")
        result = self.cli("test", self.game.name, "--script", "external.json")
        self.assertEqual(result["replay"]["assertions"], 3)
        self.assertFalse(self.script.exists())

    def test_capture_only_script_cannot_pass(self):
        self.script.write_text('{"schema":1,"steps":[{"label":"title","frames":100}]}')
        result = self.cli("test", self.game.name, ok=False)
        self.assertIn("assertion", result["error"])

    def test_preview_stops_on_failed_override(self):
        override = self.cwd / "bad.json"
        override.write_text(self.script.read_text().replace("same_as", "different_from"))
        result = self.cli("play", self.game.name, "--script", override.name, ok=False)
        self.assertIn("held", result["error"])
        self.assertNotIn("url", result)
