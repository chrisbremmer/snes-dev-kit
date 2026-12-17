"""Validate the local plugin without installing a client or touching its settings."""
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import stage_plugin as plugin
from tools.sdk import new_project


class StagingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def test_exact_files_and_checkout(self):
        market = plugin.stage(self.root, [])
        self.assertEqual(market.stat().st_mode & 0o077, 0)
        manifest = json.loads((market / ".agents/plugins/marketplace.json").read_text())
        folder = market / manifest["plugins"][0]["source"]["path"]
        self.assertEqual({str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file()},
                         {".codex-plugin/plugin.json", ".mcp.json", "skills/snes-starter/SKILL.md",
                          "skills/snes-starter/kit.json"})
        skill = folder / "skills/snes-starter"
        self.assertNotIn(plugin.DIRECTIVE, (skill / "SKILL.md").read_text())
        self.assertEqual(json.loads((skill / "kit.json").read_text()), {"kit": str(plugin.KIT)})
        server = json.loads((folder / ".mcp.json").read_text())["mcpServers"]["snes"]
        self.assertEqual(server["command"], sys.executable)
        self.assertEqual(server["args"], ["-E", "-s", "-B", str(plugin.KIT / "tools/bridge.py")])
        self.assertNotEqual(market, plugin.stage(self.root, []))

    def test_selection_is_argv_only(self):
        game = self.root / "game `name` $quoted; test"
        identity = new_project(game)["metadata"]["id"]
        root = plugin.stage(self.root, [game]) / "plugins/snes-dev-kit"
        command = json.loads((root / ".mcp.json").read_text())["mcpServers"]["snes"]
        self.assertEqual(command["args"][-4:], ["--project", str(game), "--project-id", identity])
        self.assertNotIn(str(game), (root / "skills/snes-starter/SKILL.md").read_text())
        with self.assertRaises(ValueError):
            plugin.stage(self.root, [game, game])

    def test_restart_rejects_replacement_game(self):
        game = self.root / "selected"
        original = new_project(game)["metadata"]
        folder = plugin.stage(self.root, [game]) / "plugins/snes-dev-kit"
        command = json.loads((folder / ".mcp.json").read_text())["mcpServers"]["snes"]
        argv = [command["command"], *command["args"]]
        subprocess.run(argv, input=b"", capture_output=True, check=True, timeout=5)
        game.rename(self.root / "original")
        replacement = new_project(game)["metadata"]
        rejected = subprocess.run(argv, input=b"", capture_output=True, timeout=5)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertEqual(rejected.stdout, b"")
        for private in (str(game), original["id"], replacement["id"]):
            self.assertNotIn(private.encode(), rejected.stderr)

    def test_redirect_and_stale_skill(self):
        link = self.root / "redirect"
        link.symlink_to(self.root)
        with self.assertRaises(ValueError):
            plugin.stage(link, [])
        with patch.object(plugin, "DIRECTIVE", "absent instruction"):
            with self.assertRaises(ValueError):
                plugin.stage(self.root, [])
        self.assertEqual(list(self.root.iterdir()), [link])
