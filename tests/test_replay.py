"""Exercise replay validation and frame checks without loading an emulator."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, call, patch

from tools.emulation import VIDEO_SIZE
from tools.replay import capture, parse_script, replay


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

    def test_pcm_covers_intermediate_frames(self):
        machine = Mock(rate=32041)
        frame = bytes(VIDEO_SIZE)
        pcm = bytes.fromhex("0080ff7f04000300")
        machine.step.side_effect = [frame + pcm[:4], frame + pcm[4:]]
        result = capture(machine, [dict(self.idle, frames=2)], self.folder, self.trace)
        self.assertEqual(result, dict(rate=32041, stereo_frames=2, peak=32768,
                                      sha256=hashlib.sha256(pcm).hexdigest()))

    def test_video_only_and_partial_stereo(self):
        machine = Mock()
        machine.step.side_effect = [bytes(VIDEO_SIZE), bytes(VIDEO_SIZE + 2)]
        self.assertIsNone(capture(machine, [self.idle], self.folder, []))
        with self.assertRaisesRegex(ValueError, "stereo"):
            capture(machine, [self.idle], self.folder, [])

    def test_missing_intermediate_frame(self):
        machine = Mock()
        machine.step.side_effect = [b"", bytes(VIDEO_SIZE)]
        with self.assertRaises(ValueError):
            capture(machine, [dict(self.idle, frames=2)], self.folder, self.trace)
        self.assertEqual(self.trace, [])

    @patch("tools.replay.Emulator")
    @patch("tools.replay.inspect_rom", return_value={"sha256": "a" * 64})
    def test_sdk_rejections_precede_emulation(self, inspect, emulator):
        rom = self.folder / "game.sfc"
        rom.write_bytes(bytes(32768))
        path = self.folder / "playtest.json"
        path.write_bytes(script(self.idle))
        with self.assertRaisesRegex(ValueError, "assertion"):
            replay(rom, path, require_checks=True)
        inspect.assert_not_called()
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            replay(rom, path, expected_sha256="b" * 64)
        with self.assertRaisesRegex(ValueError, "Build report"):
            replay(rom, path, build_report={"sha256": "b" * 64})
        emulator.assert_not_called()
        self.assertCountEqual(self.folder.iterdir(), [rom, path])
