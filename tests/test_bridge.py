import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import bridge


def request(method, key, **params):
    msg = {"jsonrpc": "2.0", "method": method, "params": params}
    if key is not None:
        msg["id"] = key
    return json.dumps(msg).encode() + b"\n"


INIT = request("initialize", 1, protocolVersion=bridge.VERSION, capabilities={},
               clientInfo={"name": "test", "version": "1"})
READY = INIT + request("notifications/initialized", None)
CALL = request("tools/call", "check", name="inspect_reef")


class BridgeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for file in ("bridge.py", "cartridge.py"):
            dest = self.root / "tools"
            dest.mkdir(exist_ok=True)
            shutil.copyfile(bridge.ROOT / "tools" / file, dest / file)
        self.rom = self.root / "build" / "reef.sfc"
        self.rom.parent.mkdir()
        self.orbit = self.rom.with_name("orbit.sfc")
        self.fixture(self.rom, b"REEF RUN")
        self.fixture(self.orbit, b"ORBIT DROP")

    def fixture(self, path, title):
        fixture = bytearray(32768)
        fixture[0x7fc0:0x7fd5] = title.ljust(21)
        fixture[0x7fd5:0x7fda] = bytes([32, 0, 5, 0, 1])
        fixture[0x7ffd] = 128
        checksum = sum(fixture) + 510
        struct.pack_into("<HH", fixture, 0x7fdc, checksum ^ 65535, checksum)
        path.write_bytes(fixture)

    def exchange(self, payload):
        run = subprocess.run([sys.executable, "tools/bridge.py"], input=payload,
                             cwd=self.root, capture_output=True, check=True, timeout=5)
        self.assertEqual(run.stderr, b"")
        return [json.loads(line) for line in run.stdout.splitlines()]

    def test_success(self):
        init, listed, response = self.exchange(READY + request("tools/list", 2) + CALL)
        self.assertEqual(init["result"]["protocolVersion"], bridge.VERSION)
        tools = listed["result"]["tools"]
        self.assertEqual([t["name"] for t in tools],
                         ["list_starters", "inspect_reef", "inspect_orbit"])
        for tool in tools:
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
        self.assertEqual(response["id"], "check")
        report = response["result"]["structuredContent"]
        self.assertEqual(report, bridge.inspect_rom(self.rom.read_bytes()))
        self.assertEqual(report, json.loads(response["result"]["content"][0]["text"]))

    def test_catalog_and_orbit(self):
        catalog = request("tools/call", 2, name="list_starters")
        inspect = request("tools/call", 3, name="inspect_orbit", arguments={})
        _, listed, orbit = self.exchange(READY + catalog + inspect)
        self.assertEqual(listed["result"]["structuredContent"], {"schema": 1, "starters": [
            {"id": "reef", "title": "REEF RUN", "inspect": "inspect_reef"},
            {"id": "orbit", "title": "ORBIT DROP", "inspect": "inspect_orbit"},
        ]})
        self.assertEqual(orbit["result"]["structuredContent"],
                         bridge.inspect_rom(self.orbit.read_bytes()))
        self.rom.unlink()
        self.orbit.unlink()
        _, same, missing = self.exchange(READY + catalog + inspect)
        self.assertEqual(listed, same)
        self.assertTrue(missing["result"]["isError"])

    def test_no_cross_game_fallback_or_symlink(self):
        inspect = request("tools/call", 3, name="inspect_orbit")
        self.rom.write_bytes(self.orbit.read_bytes())
        self.fixture(self.orbit, b"REEF RUN")
        _, reef, orbit = self.exchange(READY + CALL + inspect)
        self.assertTrue(reef["result"]["isError"])
        self.assertTrue(orbit["result"]["isError"])
        self.orbit.unlink()
        self.orbit.symlink_to(self.rom)
        self.assertTrue(self.exchange(READY + inspect)[-1]["result"]["isError"])

    def test_reject_paths_and_invalid_tool_names(self):
        calls = [
            {"name": "inspect_orbit", "arguments": {"path": "../demo"}},
            {"name": "list_starters", "arguments": {"command": "build"}},
            {"name": "inspect_orbit", "path": "../demo"},
            {"name": "inspect_../demo"},
            {"name": ["inspect_orbit"]},
        ]
        replies = self.exchange(READY + b"".join(
            request("tools/call", i, **params) for i, params in enumerate(calls, 2)))
        self.assertEqual([reply["error"]["code"] for reply in replies[1:]],
                         [-32602] * len(calls))

    def test_protocol_errors(self):
        replies = self.exchange(CALL + INIT + CALL + request("notifications/initialized", None)
                                + request("run", 3) + request("tools/call", 4, name="write")
                                + request("tools/call", 5, name="inspect_reef",
                                          arguments={"path": "../data"})
                                + b"{\n" + b"x" * 70000 + b"\n" + request("ping", 6))
        self.assertEqual([r["error"]["code"] for r in replies if "error" in r],
                         [-32600, -32600, -32601, -32602, -32602, -32700, -32700])
        self.assertEqual(replies[-1]["result"], {})

    def test_ambiguous_json(self):
        replies = self.exchange(b'{"a":1,"a":2}\n{"a":NaN}\n{"a":Infinity}\n')
        self.assertEqual([r["error"]["code"] for r in replies], [-32700] * 3)

    def test_missing_invalid_and_symlinks(self):
        other = self.root / "other"
        self.rom.rename(other)
        self.assertTrue(self.exchange(READY + CALL)[-1]["result"]["isError"])
        self.rom.write_bytes(b"short")
        self.assertTrue(self.exchange(READY + CALL)[-1]["result"]["isError"])
        self.rom.unlink()
        self.rom.symlink_to(other)
        self.assertTrue(self.exchange(READY + CALL)[-1]["result"]["isError"])
        self.rom.unlink()
        other.rename(self.rom)
        self.rom.parent.rename(other)
        self.rom.parent.symlink_to(other)
        self.assertTrue(self.exchange(READY + CALL)[-1]["result"]["isError"])
