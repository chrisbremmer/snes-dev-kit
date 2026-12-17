import struct
import unittest

from examples import art, graphics
from examples.orbit import art as orbit


class AssetTests(unittest.TestCase):
    def test_color_and_plane_order(self):
        self.assertEqual(graphics.bgr("ff0000"), 31)
        self.assertEqual(graphics.bgr("0000ff"), 31 << 10)
        self.assertEqual(graphics.encode(["12480000"] + ["0"*8]*7),
                         bytes([128, 64]) + bytes(14) + bytes([32, 16]) + bytes(14))

    def test_reject_malformed_or_oversized(self):
        for rows in ([], [""]*8, ["0"*7]*8, ["0"*8]*9, ["0"*8]*264,
                     ["0"*264]*8, ["0"*8]*7 + ["0"*16], ["fggggggg"]*8):
            with self.assertRaises(ValueError):
                graphics.split(rows)
        for entries in (["ffffff"]*15, ["ffffff"]*17, ["fffffx"]*16):
            with self.assertRaises(ValueError):
                graphics.palette_data(entries)

    def test_dedup_at_limit(self):
        tiles = [bytes([i])*32 for i in range(256)]
        self.assertEqual(graphics.tile(tiles, bytes(32)), 0)
        with self.assertRaises(ValueError):
            graphics.tile(tiles, bytes(range(32)))
        self.assertEqual(len(tiles), 256)

    def test_map_checks_indices_and_padding(self):
        tiles = [graphics.blank]
        rows = ["1"*256]*224
        encoded = graphics.background(tiles, rows)
        self.assertEqual(encoded, b"\1\0" * 896 + bytes(256))
        self.assertEqual(len(tiles), 2)
        for bad in (rows[:-1], ["0"*248]*224):
            with self.assertRaises(ValueError):
                graphics.background(tiles, bad)
        for screen in ([0]*1023, [2]*1024, [-1]*1024):
            with self.assertRaises(ValueError):
                graphics.map_data(screen, tiles)
        with self.assertRaises(ValueError):
            graphics.map_data([0]*1024, [b"x"*32])

    def test_object_packing_and_limits(self):
        frame = ["1"*8+"2"*8]*8 + ["3"*8+"4"*8]*8
        sheet = graphics.object_sheet([frame]*8)
        self.assertEqual(len(sheet), 1024)
        for tile_id, shade in ((14, "1"), (15, "2"), (30, "3"), (31, "4")):
            self.assertEqual(sheet[tile_id*32:(tile_id+1)*32], graphics.encode([shade*8]*8))
        for bad in ([], [frame]*9, [frame[:-1]], [["1"*15]*16]):
            with self.assertRaises(ValueError):
                graphics.object_sheet(bad)

    def test_starter_layouts(self):
        for template, count, maps in (
            (art, 173, ("sea", "title", "play", "pause", "win")),
            (orbit, 230, ("space", "title", "play", "pause", "win", "loss")),
        ):
            assets = template.generate()
            self.assertEqual(len(assets["pal"]), 32)
            self.assertEqual(len(assets["obj"]), 1024)
            self.assertEqual(len(assets["bg"]), count * 32)
            self.assertEqual(assets["bg"][:32], graphics.blank)
            for name in maps:
                self.assertLess(max(struct.unpack("<1024H", assets[name])), count)
