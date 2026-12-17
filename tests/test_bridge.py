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
        fixture = bytearray(32768)
        fixture[0x7fc0:0x7fd5] = b"REEF RUN".ljust(21)
        fixture[0x7fd5:0x7fda] = bytes([32, 0, 5, 0, 1])
        fixture[0x7ffd] = 128
        checksum = sum(fixture) + 510
        struct.pack_into("<HH", fixture, 0x7fdc, checksum ^ 65535, checksum)
        self.rom.write_bytes(fixture)

    def exchange(self, payload):
        run = subprocess.run([sys.executable, "tools/bridge.py"], input=payload,
                             cwd=self.root, capture_output=True, check=True, timeout=5)
        self.assertEqual(run.stderr, b"")
        return [json.loads(line) for line in run.stdout.splitlines()]

    def test_success(self):
        init, listed, response = self.exchange(READY + request("tools/list", 2) + CALL)
        self.assertEqual(init["result"]["protocolVersion"], bridge.VERSION)
        self.assertEqual(listed["result"]["tools"], [bridge.TOOL])
        self.assertEqual(response["id"], "check")
        report = response["result"]["structuredContent"]
        self.assertEqual(report, bridge.inspect_rom(self.rom.read_bytes()))
        self.assertEqual(report, json.loads(response["result"]["content"][0]["text"]))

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
