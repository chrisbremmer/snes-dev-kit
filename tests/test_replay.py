"""Exercise replay validation and frame checks without loading an emulator."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, call

from tools.emulation import VIDEO_SIZE
from tools.replay import capture, parse_script


def script(*steps):
    return json.dumps({"schema": 1, "steps": steps}).encode()


class ReplayTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.trace = []
        self.idle = {"label": "idle", "frames": 1}

    def test_document(self):
        good = script(self.idle)
        for data in [b'\xff', b'{', script(), good + b' ' * 65536,
                     good.replace(b'"schema": 1', b'"schema": true'),
                     good.replace(b'"frames": 1', b'"frames": 1,"frames": 2'),
                     script(self.idle, self.idle)]:
            with self.subTest(data=data[:100]), self.assertRaises(ValueError):
                parse_script(data)

    def test_invalid_steps(self):
        for change in [{"frames": True}, {"frames": 0}, {"frames": 601},
                       {"label": "../x"}, {"buttons": ["up", "down"]},
                       {"buttons": ["left", "right"]}, {"buttons": ["b", "b"]},
                       {"buttons": ["unknown"]}, {"same_as": "idle"},
                       {"different_from": "future"}, {"png_sha256": "xyz"},
                       {"command": "unknown"}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_script(script({**self.idle, **change}))

    def test_limits(self):
        for count, duration in [(6, 600), (64, 1)]:
            steps = [dict(label=f"x{i}", frames=duration) for i in range(count)]
            self.assertEqual(parse_script(script(*steps)), steps)
            with self.assertRaises(ValueError):
                parse_script(script(*steps, self.idle))

    def test_inputs_and_checkpoints(self):
        steps = parse_script(script(
            self.idle,
            dict(label="move", frames=2, buttons=["up", "right"], different_from="idle"),
            dict(label="stop", frames=1, same_as="move")))
        machine = Mock()
        black = bytes(VIDEO_SIZE)
        white = b'\xff' * VIDEO_SIZE
        machine.step.side_effect = [black, black, white, white]
        capture(machine, steps, self.folder, self.trace)
        self.assertEqual(machine.step.call_args_list, [call(0), call(144), call(144), call(0)])
        self.assertEqual([r["checks"] for r in self.trace],
                         [{}, {"different_from": True}, {"same_as": True}])
        for row in self.trace:
            data = (self.folder / row["file"]).read_bytes()
            self.assertEqual(row["png_sha256"], hashlib.sha256(data).hexdigest())

    def test_failure_retains_evidence_and_stops(self):
        steps = parse_script(script(dict(self.idle, png_sha256="0"*64),
                                    dict(label="later", frames=1)))
        machine = Mock()
        machine.step.return_value = bytes(VIDEO_SIZE)
        with self.assertRaisesRegex(ValueError, "idle"):
            capture(machine, steps, self.folder, self.trace)
        machine.step.assert_called_once_with(0)
        self.assertEqual(self.trace[0]["checks"], {"png_sha256": False})
        self.assertTrue((self.folder / self.trace[0]["file"]).is_file())

    def test_missing_intermediate_frame(self):
        machine = Mock()
        machine.step.side_effect = [b"", bytes(VIDEO_SIZE)]
        with self.assertRaises(ValueError):
            capture(machine, [dict(self.idle, frames=2)], self.folder, self.trace)
        self.assertEqual(self.trace, [])
