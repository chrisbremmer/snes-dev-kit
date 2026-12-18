"""Exercise the CLI from an unrelated working directory."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.sdk import read_file


ROOT = Path(__file__).resolve().parents[1]
SDK = ROOT / "tools/sdk.py"
BASELINE = "bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4"
needs_cc65 = unittest.skipUnless((ROOT / "toolchains/cc65/bin/ld65").exists(),
                                 "Run tools/setup.sh for build tests")


class FileTests(unittest.TestCase):
    def test_leaf_changed_between_check_and_open(self):
        real_open = os.open
        for kind in ("link", "fifo", "regular"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "leaf"
                path.write_bytes(b"original")
                self.assertEqual(read_file(path, 8), b"original")

                def swap(leaf, flags):
                    old = path.rename(path.with_name("original"))
                    if kind == "link":
                        path.symlink_to(old)
                    elif kind == "fifo":
                        self.assertTrue(flags & os.O_NONBLOCK)
                        os.mkfifo(path)
                    else:
                        path.write_bytes(b"other")
                    return real_open(leaf, flags)

                with patch("tools.sdk.os.open", side_effect=swap):
                    with self.assertRaises((OSError, ValueError)):
                        read_file(path, 8)


class SDKTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.workspace = Path(temp.name)
        self.project = self.workspace / "a game;echo hi"
        self.cli("new", self.project)

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, SDK, *args], cwd=self.workspace,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr + result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["schema"], 1)
        self.assertIs(report["ok"], ok)
        return report

    def test_does_not_merge_existing_project(self):
        source = self.project / "game.s"
        source.write_text("local changes")
        self.cli("new", self.project, ok=False)
        self.assertEqual(source.read_text(), "local changes")

    def test_template_is_a_fixed_choice(self):
        target = self.workspace / "outside"
        result = subprocess.run([sys.executable, SDK, "new", target, "--template", "../examples"],
                                cwd=self.workspace, capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertFalse(target.exists())

    @needs_cc65
    def test_orbit_template(self):
        space = self.workspace / "space"
        self.assertEqual(self.cli("new", space, "--template", "orbit")["template"], "orbit")
        result = self.cli("build", space)
        self.assertEqual(result["inspection"]["title"], "ORBIT DROP")
        self.assertEqual(sum(result["linker"].values()), 32768)

    @needs_cc65
    def test_map_distinguishes_data_from_fill(self):
        first = self.cli("build", self.project)
        self.assertEqual(first["linker"], {
            "code_bytes": 0x45B6, "remaining_bytes": 0x7FC0 - 0x45B6, "header_bytes": 64,
        })
        with (self.project / "game.s").open("a") as asm:
            asm.write('\n.segment "CODE"\n.byte $ff\n')
        second = self.cli("build", self.project)
        self.assertEqual(first["sha256"], second["sha256"])
        self.assertEqual(second["linker"]["remaining_bytes"], first["linker"]["remaining_bytes"] - 1)

    @needs_cc65
    def test_unsupported_map_rejected(self):
        with (self.project / "game.s").open("a") as asm:
            asm.write('\n.segment "EXTRA"\n.byte 0\n')
        cfg = self.project / "lorom.cfg"
        cfg.write_text(cfg.read_text().replace("    HEADER:", "    EXTRA: load = ROM;\n    HEADER:"))
        self.assertIn("two linked segments", self.cli("build", self.project, ok=False)["error"])

    def test_partial_and_redirected_runtime(self):
        runtime = self.project / "runtime.inc"
        runtime.unlink()
        self.assertIn("runtime.inc", self.cli("build", self.project, ok=False)["error"])
        runtime.symlink_to(self.workspace / "missing")
        self.assertIn("regular file", self.cli("build", self.project, ok=False)["error"])

    @needs_cc65
    def test_shared_files_are_local_snapshots(self):
        for name in ("runtime.inc", "graphics.py"):
            source = self.project / name
            self.assertFalse(source.samefile(ROOT / "examples" / name))
            original = source.read_bytes()
            source.write_bytes(original + b"\ninvalid syntax here\n")
            self.cli("build", self.project, ok=False)
            source.write_bytes(original)
        report = self.cli("build", self.project)
        self.assertEqual(report["sha256"], BASELINE)
        for name in ("runtime.inc", "graphics.py"):
            digest = hashlib.sha256((self.project / name).read_bytes()).hexdigest()
            self.assertEqual(report["sources"][name], digest)

    def test_file_types(self):
        source = self.project / "game.s"
        source.unlink()
        source.symlink_to(ROOT / "examples/game.s")
        self.assertIn("regular file", self.cli("build", self.project, ok=False)["error"])
        self.cli("inspect", source, ok=False)
        self.cli("inspect", self.project, ok=False)

    @needs_cc65
    def test_repeat_build_inspect_edit_fail(self):
        doctor = self.cli("doctor")
        (self.project / "build.sh").write_text("exit 1")
        first = self.cli("build", self.project)
        self.assertEqual(first["toolchain"], {k:v for k,v in doctor.items() if k not in ("ok", "schema")})
        self.assertEqual(first["sha256"], BASELINE)
        rom = Path(first["artifact"])
        self.assertEqual(self.cli("inspect", rom)["sha256"], BASELINE)
        self.assertEqual(first, self.cli("build", self.project))
        source = self.project / "game.s"
        source.write_text(source.read_text().replace("REEF RUN", "STAR RUN"))
        second = self.cli("build", self.project)
        self.assertNotEqual(first["artifact"], second["artifact"])
        source.write_text("broken syntax")
        self.cli("build", self.project, ok=False)
        for record in (first, second):
            data = Path(record["artifact"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), record["sha256"])

    @needs_cc65
    def test_no_clobber_or_redirect(self):
        out = self.project / "build"
        out.symlink_to(self.workspace, target_is_directory=True)
        self.cli("build", self.project, ok=False)
        self.assertEqual(list(self.workspace.glob("*.sfc")), [])
        out.unlink()
        out.mkdir()
        occupied = out / (BASELINE + ".sfc")
        occupied.write_bytes(b"local")
        self.cli("build", self.project, ok=False)
        self.assertEqual(occupied.read_bytes(), b"local")

    @needs_cc65
    def test_different_images_rejected(self):
        with (self.project / "art.py").open("a") as art:
            art.write("\nimport hashlib\n(out/'pal').write_bytes(hashlib.sha256(str(out.resolve()).encode()).digest())\n")
        self.assertIn("builds differ", self.cli("build", self.project, ok=False)["error"])
        self.assertEqual(list((self.project / "build").glob("*.sfc")), [])


if __name__ == "__main__":
    unittest.main()
