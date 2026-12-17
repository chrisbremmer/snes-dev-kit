"""Private, synthetic restart inventory without a surviving operation hint."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from tools.save_archive import backup
from tools.save_recovery import intent_path, inventory, record


ROM = 'a' * 64
DATA = b'\x53\x01\x01\xfe' + bytes(2044)
FIRST, SECOND, THIRD, FOURTH = (digit * 32 for digit in '1234')


class InventoryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.db = self.folder / 'archive.sqlite'

    def snapshot(self):
        return {p.name: (p.lstat().st_mtime_ns, p.read_bytes()) for p in self.folder.iterdir()}

    def test_identical_data_all_operations_reported_without_writes(self):
        for operation in (FIRST, SECOND, THIRD):
            record(self.folder, operation, ROM, DATA)
        for operation in (THIRD, FIRST, FOURTH):
            backup(self.db, ROM, DATA, operation=operation)
        before = self.snapshot()
        for _ in range(2):
            self.assertEqual(inventory(self.folder), {
                FIRST: 'verified', SECOND: 'unconfirmed', THIRD: 'verified', FOURTH: 'orphan'})
            self.assertEqual(self.snapshot(), before)

    def test_missing_archive_is_not_initialized(self):
        record(self.folder, FIRST, ROM, DATA)
        before = self.snapshot()
        with self.assertRaises(ValueError):
            inventory(self.folder)
        self.assertEqual(self.snapshot(), before)

    def test_missing_intent_is_not_recreated(self):
        backup(self.db, ROM, DATA, operation=FIRST)
        before = self.snapshot()
        self.assertEqual(inventory(self.folder), {FIRST: 'orphan'})
        self.assertEqual(self.snapshot(), before)

    def test_corruption_does_not_fall_back_to_another_operation(self):
        for operation in (FIRST, SECOND):
            record(self.folder, operation, ROM, DATA)
            backup(self.db, ROM, DATA, operation=operation)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE operations SET binding='' WHERE operation=?", (FIRST,))
        before = self.snapshot()
        with self.assertRaises(ValueError):
            inventory(self.folder)
        self.assertEqual(self.snapshot(), before)

    def test_damaged_unconfirmed_intent(self):
        backup(self.db, ROM, DATA, operation=FIRST)
        record(self.folder, SECOND, ROM, DATA)
        path = intent_path(self.folder, SECOND)
        path.write_bytes(path.read_bytes()[:-1])
        before = self.snapshot()
        with self.assertRaises(ValueError):
            inventory(self.folder)
        self.assertEqual(self.snapshot(), before)

    def test_symlink_to_matching_intent(self):
        backup(self.db, ROM, DATA, operation=FIRST)
        record(self.folder, FIRST, ROM, DATA)
        path = intent_path(self.folder, FIRST)
        target = path.rename(self.folder / 'original')
        path.symlink_to(target)
        before = self.snapshot()
        with self.assertRaises(ValueError):
            inventory(self.folder)
        self.assertEqual(self.snapshot(), before)
