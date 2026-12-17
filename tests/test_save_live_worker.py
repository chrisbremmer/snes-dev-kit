"""Read inventory across an actual synthetic backup transaction in another process."""
from contextlib import closing
import multiprocessing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import save_archive as archive
from tools.save_recovery import inventory, record

ROM = 'a' * 64
OLD = '1' * 32
NEW = '2' * 32
DATA = b'\x53\x01\x01\xfe' + bytes(2044)


class InjectedRollback(Exception):
    pass


def paused_writer(path, ready, release, rollback):
    read = archive._read

    def pause(db, rom, receipt):
        data = read(db, rom, receipt)
        if not db.in_transaction or receipt.revision != 2 or data != DATA:
            raise AssertionError('Expected verified insert in an open transaction')
        ready.set()
        if not release.wait(15):
            raise TimeoutError('Reader never released transaction')
        if rollback:
            raise InjectedRollback
        return data

    with patch.object(archive, '_read', pause):
        try:
            archive.backup(path, ROM, DATA, operation=NEW)
        except InjectedRollback:
            return


class LiveWorkerTests(unittest.TestCase):
    def exercise(self, rollback):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / 'archive.sqlite'
            record(folder, OLD, ROM, DATA)
            archive.backup(path, ROM, DATA, operation=OLD)
            record(folder, NEW, ROM, DATA)
            pending = {OLD: 'verified', NEW: 'unconfirmed'}
            self.assertEqual(inventory(folder), pending)

            ctx = multiprocessing.get_context('spawn')
            ready, release = ctx.Event(), ctx.Event()
            child = ctx.Process(target=paused_writer, args=(path, ready, release, rollback))
            child.start()
            try:
                self.assertTrue(ready.wait(10), 'Writer never reached read-back')
                self.assertEqual(inventory(folder), pending)
                self.assertTrue(child.is_alive())
            finally:
                release.set()
                child.join(10)
                if child.is_alive():
                    child.kill()
                    child.join(5)
            self.assertEqual(child.exitcode, 0)

            expected = pending if rollback else {OLD: 'verified', NEW: 'verified'}
            before = path.read_bytes()
            for _ in range(2):
                self.assertEqual(inventory(folder), expected)
            self.assertEqual(path.read_bytes(), before)
            with closing(sqlite3.connect(path.as_uri()+'?mode=ro', uri=True)) as db:
                rows = db.execute('SELECT revision FROM backups ORDER BY revision').fetchall()
                self.assertEqual(rows, [(1,)] if rollback else [(1,), (2,)])

    def test_reader_before_and_after_commit(self):
        self.exercise(rollback=False)

    def test_reader_before_and_after_rollback(self):
        self.exercise(rollback=True)
