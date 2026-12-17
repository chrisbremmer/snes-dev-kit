"""Exercise explicit project selection through the actual stdio bridge."""
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import bridge, last_tested
from tools.catalog import Catalog
from tools.emulation import ROOT, cores
from tools.sdk import new_project

REQUIRED = [ROOT / "toolchains/cc65/bin" / name for name in ("ca65", "ld65")]
REQUIRED.extend([ROOT / "build/core.dylib", ROOT / "toolchains" / cores["bsnes"]])


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name).resolve()
        self.first = self.cwd / "private game"
        self.second = self.cwd / "another game"
        self.a = new_project(self.first)["metadata"]
        self.b = new_project(self.second, "orbit")["metadata"]

    def exchange(self, paths, *calls, invalid=False, pins=()):
        args = [sys.executable, "-B", ROOT / "tools/bridge.py"]
        for path in paths:
            args.extend(["--project", path])
        for identity in pins:
            args.extend(["--project-id", identity])
        messages = [
            {"id": 1, "method": "initialize", "params": {
                "protocolVersion": bridge.VERSION, "capabilities": {},
                "clientInfo": {"name": "catalog-test", "version": "1"}}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/list"},
        ]
        messages.extend({"id": n, "method": "tools/call",
                         "params": {"name": name, "arguments": args}}
                        for n, (name, args) in enumerate(calls, 3))
        payload = "".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in messages)
        run = subprocess.run(args, input=payload, cwd=self.cwd, capture_output=True,
                             text=True, timeout=10)
        self.assertNotIn(str(self.cwd), run.stdout + run.stderr)
        if invalid:
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, "")
            for identity in pins:
                if identity:
                    self.assertNotIn(identity, run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        replies = [json.loads(line) for line in run.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], list(range(1, len(calls) + 3)))
        return replies[1]["result"]["tools"], replies[2:]

    def content(self, reply):
        result = reply["result"]
        data = result["structuredContent"]
        self.assertEqual(json.loads(result["content"][0]["text"]), data)
        return data

    def test_unbuilt_and_selected(self):
        tools, _ = self.exchange([])
        self.assertFalse({"list_projects", "inspect_project"} & {t["name"] for t in tools})
        tools, (listed, selected) = self.exchange(
            [self.first, self.second], ("list_projects", {}),
            ("inspect_project", {"id": self.b["id"]}))
        self.assertTrue({"list_projects", "inspect_project"} <= {t["name"] for t in tools})
        for tool in tools:
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
        catalog = self.content(listed)
        self.assertEqual(catalog["schema"], 1)
        self.assertCountEqual(catalog["projects"], [
            {"id": m["id"], "title": m["title"]} for m in (self.a, self.b)])
        self.assertEqual(self.content(selected), {
            "schema": 1, "project": self.b, "last_tested": None,
            "sources_match": None, "default_script_matches": None})
        self.assertFalse((self.second / "build").exists())

    def test_only_explicit_ids(self):
        invalid = [{}, {"id": self.b["id"]}, {"id": "../another game"}, {"id": []},
                   {"id": self.a["id"], "command": "build"}, {"id": None}]
        _, replies = self.exchange([self.first], ("list_projects", {}),
                                   ("list_projects", {"path": "."}),
                                   *(("inspect_project", arg) for arg in invalid))
        self.assertEqual(self.content(replies[0])["projects"],
                         [{"id": self.a["id"], "title": self.a["title"]}])
        for reply in replies[1:]:
            self.assertTrue("error" in reply or reply["result"].get("isError"))

    def test_invalid_roots(self):
        alias = self.cwd / "alias"
        alias.symlink_to(self.first)
        (self.second / "snes.json").write_text(json.dumps(self.a))
        for roots in ([self.first, self.second], [alias], [self.cwd], [""], [self.cwd / "missing"]):
            self.exchange(roots, invalid=True)

    def test_ordered_project_pins(self):
        paths = [self.first, self.second]
        a, b = self.a["id"], self.b["id"]
        _, (listed,) = self.exchange(paths, ("list_projects", {}), pins=[a, b])
        self.assertEqual([p["id"] for p in self.content(listed)["projects"]], [a, b])
        for roots, pins in [([], [a]), (paths, [a]), (paths, [a, b, a]),
                            (paths, [b, a]), (paths, [a, ""]), (paths, [a, "bad-id"])]:
            self.exchange(roots, invalid=True, pins=pins)

    def test_live_identity(self):
        catalog = Catalog([self.first])
        path = self.first / "snes.json"
        path.write_text(json.dumps({**self.a, "title": "New display title"}))
        self.assertEqual(catalog.list_projects()["projects"][0]["title"], "New display title")
        path.write_text(json.dumps(self.b))
        with self.assertRaises(ValueError):
            catalog.list_projects()
        for identity in (self.a["id"], self.b["id"]):
            with self.assertRaises(ValueError):
                catalog.inspect_project(identity)

    def test_live_directory_replacement(self):
        catalog = Catalog([self.first])
        self.first.rename(self.cwd / "original")
        self.first.mkdir()
        (self.first / "snes.json").write_text(json.dumps(self.a))
        with self.assertRaises(ValueError):
            catalog.list_projects()
        with self.assertRaises(ValueError):
            catalog.inspect_project(self.a["id"])

    def test_cli_matches_bridge(self):
        _, (listed, inspected) = self.exchange(
            [self.first], ("list_projects", {}), ("inspect_project", {"id": self.a["id"]}))
        for args, expected in [([], listed), (["--id", self.a["id"]], inspected),
                               (["--id", self.b["id"]], None)]:
            run = subprocess.run([sys.executable, ROOT / "tools/sdk.py", "projects",
                                  self.first.name, *args], cwd=self.cwd,
                                 capture_output=True, text=True, timeout=10)
            self.assertEqual(run.returncode, 0 if expected else 1, run.stderr)
            self.assertNotIn(str(self.cwd), run.stdout + run.stderr)
            report = json.loads(run.stdout)
            self.assertIs(report.pop("ok"), bool(expected))
            if expected:
                self.assertEqual(report, self.content(expected))

    def test_root_limit(self):
        roots = [self.first, self.second]
        for i in range(15):
            roots.append(self.cwd / str(i))
            new_project(roots[-1])
        self.exchange(roots[:16])
        self.exchange(roots, invalid=True)

    @unittest.skipUnless(all(p.is_file() for p in REQUIRED), "Run tools/setup.sh for replay")
    def test_verified_build_and_changed_source(self):
        run = subprocess.run([sys.executable, ROOT / "tools/sdk.py", "test", self.first],
                             cwd=self.cwd, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        tested = json.loads(run.stdout)
        digest = hashlib.sha256((self.first / "playtest.json").read_bytes()).hexdigest()
        for changed in (False, True):
            if changed:
                (self.first / "art.py").write_text("raise RuntimeError('must not execute')")
            _, (reply,) = self.exchange([self.first], ("inspect_project", {"id": self.a["id"]}))
            self.assertEqual(self.content(reply), {
                "schema": 1, "project": self.a, "sources_match": not changed,
                "default_script_matches": True, "last_tested": {
                    "sha256": tested["sha256"], "title": tested["inspection"]["title"],
                    "assertions": 3, "script_sha256": digest}})

        # Even an updated trace digest must not hide an altered controller step.
        original = Path(tested["replay"]["evidence"])
        copied = self.cwd / original.relative_to(ROOT)
        shutil.copytree(original, copied)
        trace = copied / "trace.json"
        record = json.loads(trace.read_text())
        record["trace"][-1]["pad"] = 0
        trace.write_text(json.dumps(record))
        marker = self.first / "build/last-tested.json"
        pointer = json.loads(marker.read_text())
        pointer["trace_sha256"] = hashlib.sha256(trace.read_bytes()).hexdigest()
        marker.write_text(json.dumps(pointer))
        with patch.object(last_tested, "KIT", self.cwd):
            with self.assertRaisesRegex(ValueError, "checkpoint"):
                Catalog([self.first]).inspect_project(self.a["id"])
