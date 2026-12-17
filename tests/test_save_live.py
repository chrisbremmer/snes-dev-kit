"""Deterministic interleavings for live synthetic backup inspection."""
import os
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import save_archive as archive
from tools import save_recovery as recovery


ROM = 'a' * 64
DATA = b'\x53\x01\x01\xfe' + bytes(2044)
OP = 'b' * 32


class LiveInventoryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.db = self.folder / 'archive.sqlite'
        archive.backup(self.db, ROM, DATA)

    def test_request_invisible_until_publication(self):
        link = os.link

        def publish(*args, **kwargs):
            self.assertEqual(recovery.inventory(self.folder), {})
            return link(*args, **kwargs)

        with patch.object(recovery.os, 'link', side_effect=publish) as mocked:
            recovery.record(self.folder, OP, ROM, DATA)
            mocked.assert_called_once()
        self.assertEqual(recovery.inventory(self.folder), {OP: 'unconfirmed'})

    def test_failed_publication_allows_clean_retry(self):
        with patch.object(recovery.os, 'link', side_effect=OSError('publication failed')):
            with self.assertRaises(OSError):
                recovery.record(self.folder, OP, ROM, DATA)
        self.assertEqual(recovery.inventory(self.folder), {})
        recovery.record(self.folder, OP, ROM, DATA)
        self.assertEqual(recovery.inventory(self.folder), {OP: 'unconfirmed'})

    def test_commit_between_scan_and_snapshot_is_not_orphaned(self):
        scan = recovery._intent_names

        def publish_after_scan(folder):
            names = scan(folder)
            if OP not in names:
                recovery.record(folder, OP, ROM, DATA)
                archive.backup(self.db, ROM, DATA, operation=OP)
            return names

        with patch.object(recovery, '_intent_names', side_effect=publish_after_scan):
            self.assertEqual(recovery.inventory(self.folder), {OP: 'verified'})

    def test_continuous_publication_has_a_retry_limit(self):
        connect = archive._open
        operations = []

        def publish(path, mode):
            self.assertEqual(mode, 'ro')
            self.assertLess(len(operations), 3)
            operation = f'{len(operations):032x}'
            operations.append(operation)
            recovery.record(self.folder, operation, ROM, DATA)
            return connect(path, mode)

        with patch.object(archive, '_open', side_effect=publish):
            with self.assertRaises(recovery.InventoryBusy):
                recovery.inventory(self.folder)
        self.assertEqual(len(operations), 3)
        self.assertEqual(recovery.inventory(self.folder), dict.fromkeys(operations, 'unconfirmed'))

    def test_failed_flush_never_publishes_request(self):
        with patch.object(recovery.os, 'fsync', side_effect=OSError('flush failed')):
            with self.assertRaises(OSError):
                recovery.record(self.folder, OP, ROM, DATA)
        self.assertFalse(recovery.intent_path(self.folder, OP).exists())
        self.assertEqual(recovery.inventory(self.folder), {})

    def test_second_scan_uses_already_pinned_database_snapshot(self):
        # WAL lets the fixture commit while the read transaction stays open.
        db = sqlite3.connect(self.db)
        self.addCleanup(db.close)
        self.assertEqual(db.execute('PRAGMA journal_mode=WAL').fetchone(), ('wal',))
        db.execute('SELECT operation FROM operations').fetchall()
        recovery.record(self.folder, OP, ROM, DATA)
        scan = recovery._intent_names
        count = 0

        def commit_on_second_scan(folder):
            nonlocal count
            count += 1
            if count == 2:
                archive.backup(self.db, ROM, DATA, operation=OP)
            return scan(folder)

        with patch.object(recovery, '_intent_names', side_effect=commit_on_second_scan):
            self.assertEqual(recovery.inventory(self.folder), {OP: 'unconfirmed'})
        self.assertEqual(recovery.inventory(self.folder), {OP: 'verified'})
