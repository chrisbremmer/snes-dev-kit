"""Synthetic budget failures plus links against the two trusted snapshots."""
import struct
import unittest

from tools import asset_check as check


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.art = dict(palette=bytes(32), tiles=bytes(64),
                        screens={'panel': b'\1\0' + bytes(2046)}, objects=bytes(1024))
        self.sound = dict(program=struct.pack('<HH', 0x205, 0x205)+b'\0\xb3'+bytes(8),
                          wave_offset=5, music=b'\1\0'*32, chime=b'\1\0'*3, tempo=10)

    def test_exact_graphics_capacity(self):
        report = check.graphics(**{**self.art, 'tiles': bytes(8192),
                                   'screens': dict.fromkeys(range(12), bytes(2048))})
        self.assertEqual((report['free_tile_slots'], report['free_map_slots']), (0, 0))

    def test_graphics_bounds(self):
        for part, value in [('palette', bytes(31)), ('palette', bytes(31)+b'\x80'),
                            ('tiles', bytes(8224)), ('tiles', bytes(33)),
                            ('tiles', b'\1'+bytes(63)), ('objects', bytes(1023)),
                            ('screens', dict.fromkeys(range(13), bytes(2048)))]:
            with self.subTest(part=part), self.assertRaises(ValueError):
                check.graphics(**{**self.art, part: value})

    def test_screen_references(self):
        self.assertEqual(check.graphics(**self.art)['referenced_tiles'], 2)
        for data in [bytes(2047), b'\2'+bytes(2047), bytes(2047)+b'\1', b'\0\x80'+bytes(2046)]:
            with self.assertRaisesRegex(ValueError, 'panel'):
                check.graphics(**{**self.art, 'screens': {'panel': data}})

    def test_sound_bounds(self):
        self.assertEqual(check.audio(**self.sound)['upload_remaining'], 239)
        program = self.sound['program']
        for key, value in [('program', bytes(254)), ('program', bytes(4)+program[4:]),
                           ('program', program[:-1]), ('program', program[:5]+b'\xb1'+bytes(8)),
                           ('program', program[:5]+b'\xd3'+bytes(8)), ('wave_offset', 4),
                           ('tempo', 0), ('tempo', 256), ('music', bytes(64)),
                           ('music', b'\0\x40'+bytes(62)), ('music', bytes(63)),
                           ('chime', bytes(6)), ('chime', bytes(7))]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check.audio(**{**self.sound, key: value})

    @unittest.skipUnless(all((check.sdk.CC65/'bin'/tool).is_file() for tool in ('ca65', 'ld65')),
                         'Run tools/setup.sh first')
    def test_linked_starters(self):
        check.sdk.doctor()
        for name, tiles, maps, step in [('reef', 173, 5, 18), ('orbit', 230, 6, 12)]:
            report = check.audit(name)
            self.assertEqual(report['graphics']['background_tiles'], tiles)
            self.assertEqual(report['graphics']['map_count'], maps)
            self.assertEqual(report['audio']['upload_bytes'], 134)
            self.assertEqual(report['audio']['step_frames'], step)
            self.assertEqual(set(report['asset_sha256']), {'bg', 'obj', 'pal', *check.MAPS[name]})
