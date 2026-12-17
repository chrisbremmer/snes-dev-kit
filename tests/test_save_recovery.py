"""Independent operation selection after the coordinator is gone."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.save_recovery import inspect, intent_path, record

ROM = 'a' * 64
OP = 'b' * 32
DATA = b'\x53\x01\x01\xfe' + bytes(2044)


class IntentTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        record(self.folder, OP, ROM, DATA)
        self.path = intent_path(self.folder, OP)

    def test_swapped_and_duplicate(self):
        with self.assertRaises(FileExistsError):
            record(self.folder, OP, ROM, DATA)
        other = 'c' * 32
        intent_path(self.folder, other).write_bytes(self.path.read_bytes())
        with self.assertRaisesRegex(ValueError, 'Wrong backup intent'):
            inspect(self.folder, other)

    def test_truncated_damaged_and_oversized(self):
        raw = self.path.read_bytes()
        for bad in [raw[:-1], raw.replace(b'a', b'd', 1), bytes(257)]:
            self.path.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, 'Damaged|exceeds'):
                inspect(self.folder, OP)

    def test_no_redirects_or_implicit_archive_creation(self):
        with self.assertRaisesRegex(ValueError, 'Missing'):
            inspect(self.folder, OP)
        self.assertFalse((self.folder/'archive.sqlite').exists())
        for bad in [OP.upper(), '../'+OP, None, OP+'\n']:
            with self.assertRaises(ValueError):
                inspect(self.folder, bad)
        other = 'd' * 32
        intent_path(self.folder, other).symlink_to(self.path)
        with self.assertRaisesRegex(ValueError, 'regular file'):
            inspect(self.folder, other)
