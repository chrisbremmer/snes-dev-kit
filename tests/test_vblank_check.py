import unittest
from unittest.mock import patch

from tools import vblank_check as probe


class ScanlineTests(unittest.TestCase):
    def setUp(self):
        count = sum(n for _, _, n in probe.loop.route())
        self.rows = [[(i+1) % 256, 229] for i in range(count)]

    def test_wrap_and_partial_line(self):
        self.rows[255][1] = 230
        report = probe.summary(self.rows)
        self.assertEqual(report['remaining_whole_lines'], 31)
        self.assertEqual(report['histogram'][230], 1)
        self.rows[255][1] = 261
        self.assertEqual(probe.summary([None] + self.rows[:-1])['remaining_whole_lines'], 0)

    def test_reject_unreviewed_rom_before_boot(self):
        with patch.object(probe.sdk, 'read_file', return_value=bytes(32768)), patch.object(probe, 'Probe') as machine:
            with self.assertRaisesRegex(ValueError, 'Unexpected timing probe ROM'):
                probe.capture('bsnes', None, None)
            machine.assert_not_called()

    def test_invalid_reading(self):
        for row in [None, [1, 229], [2, 224], [2, 262]]:
            self.rows[1] = row
            with self.subTest(row=row), self.assertRaises(ValueError):
                probe.summary(self.rows)

    def test_missing_start_and_truncation(self):
        for rows in ([None, None] + self.rows[:-2], self.rows[:-1]):
            with self.assertRaises(ValueError):
                probe.summary(rows)

    def test_instrument_only_the_staged_copy(self):
        files = probe.sdk.project_sources(probe.sdk.TEMPLATES['orbit'])
        updated = probe.instrument(files)
        self.assertNotIn(probe.PROBE, files['runtime.inc'])
        self.assertEqual(updated['runtime.inc'].count(probe.PROBE), 1)
        for hook in (b'    jsr draw\n', b'    jsr init\nframe:\n'):
            with self.assertRaises(ValueError):
                probe.instrument({'runtime.inc': files['runtime.inc'] + hook})
