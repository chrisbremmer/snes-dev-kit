"""Checks for the staged sound experiments. No device or installed emulator needed."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import wave

from tools import audio_trial as trial


class AudioTrialTests(unittest.TestCase):
    def setUp(self):
        self.files = trial.sdk.project_sources(trial.sdk.TEMPLATES['orbit'])

    def test_suppress_preserves_structure(self):
        source = self.files['game.s']
        muted = trial.suppress(source, 2)
        self.assertEqual(len(muted), len(source))
        self.assertEqual(sum(x != y for x, y in zip(source, muted)), 2)
        with self.assertRaises(ValueError):
            trial.suppress(source, 1)

    def test_stages_only_a_copy(self):
        original = self.files.copy()
        deferred = trial.queued(self.files, 2)
        self.assertEqual(self.files, original)
        self.assertEqual(deferred['game.s'].count(b'stx $0c'), 2)
        for immediate in (True, False):
            result = trial.timer(deferred, immediate=immediate)
            code = result['runtime.inc']
            self.assertEqual(code.count(b'    inc $0e'), 1)
            self.assertEqual(code.count(b'    jsr update'), 1)
            self.assertEqual(code.index(b'    jsr update') < code.index(b'    ldx $0c'), immediate)
            self.assertNotIn(b'release:\n', code)
            self.assertEqual(result['sound.inc'], original['sound.inc'])
        self.assertNotIn(b'inc $0e', deferred['runtime.inc'])

    def test_known_period_and_silent_window(self):
        self.assertEqual(trial.pitch([-200, 200] * 64), 32768)
        with self.assertRaises(ValueError):
            trial.pitch([-1, 1] * 32)
        with self.assertRaises(ValueError):
            trial.verify_events(bytes(4 * 585334))
        with self.assertRaises(ValueError):
            trial.verify_events(bytes(5))

    def test_wrong_pitch_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected pitch'):
            trial.verify_events(b'\x00\xff\x00\xff\x00\x01\x00\x01' * 290000)

    def test_wave_round_trip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sound.wav'
            pcm = b'\x01\x02\x03\x04' * 20
            digest = trial.write_wave(path, ({'rate': 32041}, pcm))
            self.assertEqual(digest, trial.loop.sha(path.read_bytes()))
            with wave.open(str(path), 'rb') as reader:
                self.assertEqual(reader.getnframes(), 20)
                self.assertEqual(reader.readframes(20), pcm)

    def test_reject_unexpected_hooks(self):
        with self.assertRaises(ValueError):
            trial.queued(self.files, 1)
        with self.assertRaises(ValueError):
            trial.timer(self.files)

    @unittest.skipUnless(trial.loop.COMPILER.is_file(), 'Optional cc65 required')
    def test_timed_rom_identity(self):
        source = (trial.sdk.KIT / 'experiments/orbit-c/loop.c').read_bytes()
        _, listing = trial.loop.compile_pair(self.files, source)
        builds = dict(trial.variants(self.files, listing))
        self.assertEqual(len(builds), 14)
        for key, expected in trial.TIMED.items():
            data, _ = trial.assemble(builds[key])
            self.assertEqual(trial.sdk.inspect_rom(data)['sha256'], expected)
