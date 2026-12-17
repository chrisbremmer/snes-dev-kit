"""Recovery by original operation in a private synthetic save archive."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from tools.save_archive import backup, lookup, restore


ROM = "a" * 64
OTHER = "b" * 64
FIRST = "c" * 32
SECOND = "d" * 32
DATA = b"\x53\x01\x01\xfe" + bytes(2044)
DIGEST = sha256(DATA).hexdigest()


class OperationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "archive.sqlite"

    def race(self, operations):
        ready = Barrier(2, timeout=10)

        def write(operation):
            ready.wait()
            try:
                return backup(self.path, ROM, DATA, operation=operation)
            except ValueError:
                return None

        with ThreadPoolExecutor(2) as pool:
            return list(pool.map(write, operations))

    def test_duplicate_id_one_commit(self):
        results = self.race([FIRST, FIRST])
        self.assertEqual(results.count(None), 1)
        receipt = lookup(self.path, ROM, FIRST, DIGEST)
        self.assertEqual(receipt.revision, 1)
        self.assertIn(receipt, results)
        with self.assertRaises(ValueError):
            backup(self.path, OTHER, DATA, operation=FIRST)
        self.assertEqual(backup(self.path, OTHER, DATA).revision, 1)
        self.assertEqual(backup(self.path, ROM, DATA).revision, 2)

    def test_concurrent_identical_saves_keep_distinct_receipts(self):
        operations = [FIRST, SECOND]
        results = self.race(operations)
        self.assertEqual(sorted(r.revision for r in results), [1, 2])
        self.assertEqual(backup(self.path, ROM, DATA).revision, 3)
        before = self.path.read_bytes()
        for operation, expected in zip(operations, results):
            receipt = lookup(self.path, ROM, operation, DIGEST)
            self.assertEqual(receipt, expected)
            self.assertEqual(restore(self.path, ROM, receipt), DATA)
        self.assertIsNone(lookup(self.path, ROM, "0" * 32, DIGEST))
        self.assertEqual(self.path.read_bytes(), before)

    def test_malformed_and_conflicting_requests(self):
        for bad in ("", FIRST.upper(), FIRST[:-1], FIRST + "\n", "x" * 32, 3, b"a" * 32):
            with self.assertRaises(ValueError):
                backup(self.path, ROM, DATA, operation=bad)
        with self.assertRaises(ValueError):
            lookup(self.path, ROM, FIRST, DIGEST)
        self.assertFalse(self.path.exists())
        backup(self.path, ROM, DATA, operation=FIRST)
        for rom, operation, digest in [
                (OTHER, FIRST, DIGEST), (ROM, FIRST, OTHER), (ROM, None, DIGEST),
                (ROM, SECOND.upper(), DIGEST), (ROM.upper(), SECOND, DIGEST),
                (ROM, SECOND, DIGEST[:-1]), (ROM, SECOND, DIGEST.upper())]:
            with self.subTest(rom=rom, operation=operation, digest=digest):
                with self.assertRaises(ValueError):
                    lookup(self.path, rom, operation, digest)

    def test_substituted_id_cannot_claim_identical_revision(self):
        backup(self.path, ROM, DATA, operation=FIRST)
        backup(self.path, ROM, DATA, operation=SECOND)
        # Exchange only the IDs, leaving both valid revision records intact.
        with closing(sqlite3.connect(self.path)) as db, db:
            for old, new in [(FIRST, "tmp"), (SECOND, FIRST), ("tmp", SECOND)]:
                db.execute("UPDATE operations SET operation=? WHERE operation=?", (new, old))
        for operation in (FIRST, SECOND):
            with self.assertRaises(ValueError):
                lookup(self.path, ROM, operation, DIGEST)

    def test_lookup_revalidates_payload(self):
        backup(self.path, ROM, DATA, operation=FIRST)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE backups SET data=?", (DATA[:-1] + b"x",))
        with self.assertRaises(ValueError):
            lookup(self.path, ROM, FIRST, DIGEST)

    def test_failed_operation_verification_rolls_back_both_rows(self):
        previous = backup(self.path, ROM, DATA, operation=FIRST)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""CREATE TRIGGER fault AFTER INSERT ON operations BEGIN
                UPDATE operations SET binding='' WHERE operation=NEW.operation; END""")
        with self.assertRaises(ValueError):
            backup(self.path, ROM, DATA, operation=SECOND)
        self.assertIsNone(lookup(self.path, ROM, SECOND, DIGEST))
        self.assertEqual(lookup(self.path, ROM, FIRST, DIGEST), previous)
        self.assertEqual(backup(self.path, ROM, DATA).revision, 2)
