"""Offline fixtures for consecutive command and competing write checks."""
import unittest

from tools import audio_stress as stress


class AudioStressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pcm = bytearray(4 * 533 * 1098)
        stereo = memoryview(cls.pcm).cast('h')
        for i in range(1024):
            pitch = (1024, 2048, 1536, 3072)[i % 4]
            for j in range(533):
                pos = 2 * (1064 + 533*i + j)
                stereo[pos] = stereo[pos+1] = 200 if j*pitch % 65536 < 32768 else -200

    def test_four_wraps(self):
        rows = stress.verify(self.pcm)['measurements']
        self.assertEqual(len(rows), 1024)
        for wrap in range(256, 1025, 256):
            self.assertEqual(rows[wrap-1]['command'], wrap)
            self.assertEqual(rows[wrap-1]['expected'], 3072)

    def test_stale_right_channel_at_wrap(self):
        bad = self.pcm.copy()
        right = memoryview(bad).cast('h')[1::2]
        start = 1064 + 255*533
        right[start:start+533] = right[start-533:start]
        with self.assertRaisesRegex(ValueError, 'command 256'):
            stress.verify(bad)

    def test_bad_audio(self):
        for pcm in (bytes(len(self.pcm)), bytes(5), bytes(100)):
            with self.assertRaises(ValueError):
                stress.verify(pcm)

    def test_staged_pair(self):
        files = stress.sdk.project_sources(stress.sdk.TEMPLATES['orbit'])
        timed = stress.trial.timer(stress.trial.queued(files, 2))
        single, dual = [stress.stage(timed, flag) for flag in (False, True)]
        self.assertEqual(single['game.s'], dual['game.s'])
        self.assertNotIn(b'stressTable', timed['runtime.inc'])
        self.assertIn(b'stx $11', single['runtime.inc'])
        self.assertEqual(single['runtime.inc'].replace(b'stx $11', b'stx $0c'), dual['runtime.inc'])
        with self.assertRaises(ValueError):
            stress.stage(files, True)
