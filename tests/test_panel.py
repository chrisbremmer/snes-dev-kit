"""Offline RGB565 samples for the labeled controller diagnostic."""
import unittest

from tools.pad_check import lamps
from tools.emulation import VIDEO_SIZE


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.frame = bytearray(b'\xc7\x39' * (VIDEO_SIZE // 2))
        self.pixels = memoryview(self.frame).cast('H')

    def test_neutral_and_chord(self):
        self.pixels[204*256+44] = 0x07ff
        self.assertEqual(lamps(self.frame, [])['neutral'], 0x07ff)
        self.pixels[204*256+44] = 0x39c7
        for x, y in [(212, 60), (156, 108), (44, 156), (100, 156)]:
            self.pixels[y*256+x] = 0x07ff
        values = lamps(self.frame, ['right', 'a', 'l', 'r'])
        self.assertEqual(len(values), 13)
        self.assertEqual(sum(v == 0x07ff for v in values.values()), 4)

    def test_swapped_face_buttons_and_stuck_neutral(self):
        self.pixels[108*256+44] = 0x07ff
        with self.assertRaises(ValueError):
            lamps(self.frame, ['a'])
        self.pixels[204*256+44] = 0x07ff
        with self.assertRaisesRegex(ValueError, 'neutral'):
            lamps(self.frame, ['b'])
        with self.assertRaises(ValueError):
            lamps(self.frame[:-1], [])
