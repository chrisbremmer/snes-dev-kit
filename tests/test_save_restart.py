"""Terminate only disposable synthetic backup workers at transaction boundaries."""
from contextlib import closing
import multiprocessing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import save_archive

ROM = 'a' * 64
ONE = b'\x53\x01\x01\xfe' + bytes(2044)
TWO = b'\x53\x01\x02\xfd' + bytes(2044)


def interrupted_writer(path, stage):
    read = save_archive._read

    def verified(db, rom, receipt):
        data = read(db, rom, receipt)
        if stage == 'before_commit' and db.in_transaction and data == TWO:
            os._exit(71)
        return data

    with patch.object(save_archive, '_read', verified):
        save_archive.backup(path, ROM, TWO)
        if stage == 'lost_reply':
            os._exit(72)


class RestartTests(unittest.TestCase):
    def exercise(self, stage, code, revisions):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'backup.sqlite'
            original = save_archive.backup(path, ROM, ONE)
            # Keep the expected receipt outside the worker and its database.
            # This fixture knows the exact bytes and next revision in advance.
            expected = save_archive._receipt(ROM, 2, TWO)
            child = multiprocessing.get_context('spawn').Process(
                target=interrupted_writer, args=(path, stage))
            child.start()
            try:
                child.join(10)
                self.assertEqual(child.exitcode, code)
            finally:
                if child.is_alive():
                    child.kill()
                    child.join()
            for _ in range(2):
                self.assertEqual(save_archive.restore(path, ROM, original), ONE)
                if stage == 'before_commit':
                    with self.assertRaisesRegex(ValueError, 'Missing save revision'):
                        save_archive.restore(path, ROM, expected)
                else:
                    self.assertEqual(save_archive.restore(path, ROM, expected), TWO)
            with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchall(), [('ok',)])
                self.assertEqual(db.execute('SELECT revision FROM backups ORDER BY revision').fetchall(),
                                 revisions)

    def test_exit_after_readback_before_commit(self):
        self.exercise('before_commit', 71, [(1,)])

    def test_exit_after_commit_before_reply(self):
        self.exercise('lost_reply', 72, [(1,), (2,)])
