import struct
import unittest

from examples import art


class AssetTests(unittest.TestCase):
    def test_color_and_plane_order(self):
        self.assertEqual(art.bgr("ff0000"), 31)
        self.assertEqual(art.bgr("0000ff"), 31 << 10)
        self.assertEqual(art.encode(["12480000"] + ["0"*8]*7),
                         bytes([128, 64]) + bytes(14) + bytes([32, 16]) + bytes(14))

    def test_reject_malformed_or_oversized(self):
        for rows in ([], [""]*8, ["0"*7]*8, ["0"*8]*9, ["0"*8]*264,
                     ["0"*264]*8, ["0"*8]*7 + ["0"*16], ["fggggggg"]*8):
            with self.assertRaises(ValueError):
                art.split(rows)
        for entries in (["ffffff"]*15, ["ffffff"]*17, ["fffffx"]*16):
            with self.assertRaises(ValueError):
                art.palette_data(entries)

    def test_dedup_at_limit(self):
        tiles = [bytes([i])*32 for i in range(256)]
        self.assertEqual(art.tile(tiles, bytes(32)), 0)
        with self.assertRaises(ValueError):
            art.tile(tiles, bytes(range(32)))
        self.assertEqual(len(tiles), 256)

    def test_reef_run_layout(self):
        assets = art.generate()
        self.assertEqual(len(assets["pal"]), 32)
        self.assertEqual(len(assets["obj"]), 1024)
        self.assertEqual(len(assets["bg"]), 173 * 32)
        for name in ("sea", "title", "play", "pause", "win"):
            self.assertLess(max(struct.unpack("<1024H", assets[name])), 173)
