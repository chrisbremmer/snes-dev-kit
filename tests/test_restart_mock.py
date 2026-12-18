"""Exercise a disposable SQLite simulation without reading any device or game."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

from tools.mister_mock import Receipt, digest
from tools.restart_mock import initialize, recover, transfer


class RestartTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.rom = b"synthetic cartridge"
        self.review = initialize(self.root, self.rom)
        self.slot = self.root / "slot.sqlite"
        self.journal = self.root / "journal.sqlite"

    def sql(self, statement, *args):
        with closing(sqlite3.connect(self.slot.as_uri() + "?mode=rw", uri=True)) as db:
            with db:
                return db.execute(statement, args).fetchall()

    def send(self):
        return transfer(self.root, self.review, self.rom)

    def test_planned_operation_is_not_a_transfer(self):
        with self.assertRaises(ValueError):
            recover(self.root, self.review.operation)
        with self.assertRaises(ValueError):
            initialize(self.root, b"another")
        self.assertEqual(self.send().readback, "match")

    def test_stale_planned_journal_cannot_repeat_committed_write(self):
        planned = self.journal.read_bytes()
        self.assertEqual(self.send().transfer, "acknowledged")
        self.sql("DELETE FROM files")
        self.journal.write_bytes(planned)
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(1,)])
        self.assertEqual(self.sql("SELECT * FROM files"), [])

    def test_inconsistent_slot_history_blocks_readback(self):
        self.send()
        for count in (None, -1, 0, 0.5, 2, "invalid"):
            self.sql("UPDATE slot SET writes=?", count)
            with self.subTest(count=count), self.assertRaises(ValueError):
                recover(self.root, self.review.operation)
        with closing(sqlite3.connect(self.journal)) as db, db:
            db.execute("UPDATE operation SET state='uncertain'")
        self.sql("UPDATE slot SET writes=0")
        with self.assertRaises(ValueError):
            recover(self.root, self.review.operation)

    def test_no_retry_even_after_missing_readback(self):
        # Model the already-committed journal entry from a pre-write crash.
        with closing(sqlite3.connect(self.journal)) as db, db:
            db.execute("UPDATE operation SET state = 'uncertain'")
        before = self.journal.read_bytes()
        receipt = recover(self.root, self.review.operation)
        self.assertEqual((receipt.transfer, receipt.readback), ("uncertain", "missing"))
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(0,)])
        self.assertEqual(self.journal.read_bytes(), before)

    def test_concurrent_same_approval(self):
        start = Barrier(2, timeout=5)

        def attempt():
            start.wait()
            try:
                return self.send()
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=2) as workers:
            futures = [workers.submit(attempt) for _ in range(2)]
            results = [f.result(timeout=10) for f in futures]
        self.assertEqual(results.count(None), 1)
        receipt = next(r for r in results if r is not None)
        self.assertIsInstance(receipt, Receipt)
        self.assertEqual(receipt.review, self.review)
        self.assertEqual(receipt.transfer, "acknowledged")
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(1,)])
        self.assertEqual(self.sql("SELECT path, data FROM files"), [(self.review.path, self.rom)])

    def test_invalid_consent_and_changed_artifact(self):
        changed = b"another cartridge"
        attempts = [
            (None, self.rom),
            (replace(self.review, operation="0" * 32), self.rom),
            (replace(self.review, target="other"), self.rom),
            (replace(self.review, path="../other"), self.rom),
            (replace(self.review, overwrite="allowed"), self.rom),
            (replace(self.review, saves="ignore"), self.rom),
            (replace(self.review, sha256=digest(changed)), changed),
            (self.review, bytearray(self.rom)),
            (self.review, changed),
        ]
        for approval, artifact in attempts:
            with self.subTest(approval=approval), TemporaryDirectory() as name:
                folder = Path(name)
                fresh = initialize(folder, self.rom)
                if approval:
                    changed_fields = {k: v for k, v in vars(approval).items()
                                      if v != getattr(self.review, k)}
                    approval = replace(fresh, **changed_fields)
                before = (folder / "slot.sqlite").read_bytes()
                with self.assertRaises(ValueError):
                    transfer(folder, approval, artifact)
                self.assertEqual((folder / "slot.sqlite").read_bytes(), before)

    def test_rejected_preflight_consumes_review(self):
        self.sql("INSERT INTO saves VALUES ('collision.srm')")
        with self.assertRaises(ValueError):
            self.send()
        self.sql("DELETE FROM saves")
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(0,)])

    def test_nonregular_lock(self):
        lock = self.root / "lock"
        lock.rename(self.root / "old-lock")
        os.mkfifo(lock)
        with self.assertRaises(ValueError):
            self.send()

    def test_target_changed_before_transfer(self):
        self.sql("UPDATE slot SET target = 'different'")
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(0,)])

    def test_save_blocks_transfer(self):
        self.sql("INSERT INTO saves(path) VALUES (?)", "prior.srm")
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.sql("SELECT path FROM saves"), [("prior.srm",)])
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(0,)])
        self.assertEqual(self.sql("SELECT * FROM files"), [])

    def test_case_insensitive_collision(self):
        existing = (self.review.path.upper(), b"previous contents")
        self.sql("INSERT INTO files(path, data) VALUES (?, ?)", *existing)
        with self.assertRaises(ValueError):
            self.send()
        self.assertEqual(self.sql("SELECT path, data FROM files"), [existing])
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(0,)])

    def test_missing_slot_not_recreated(self):
        self.slot.rename(self.root / "detached.sqlite")
        with self.assertRaises(ValueError):
            self.send()
        self.assertFalse(self.slot.exists())

    def test_recovery_never_recreates_disconnected_slot(self):
        self.send()
        self.slot.rename(self.root / "detached.sqlite")
        with self.assertRaises(ValueError):
            recover(self.root, self.review.operation)
        self.assertFalse(self.slot.exists())

    def test_recover_only_original_target_and_operation(self):
        self.send()
        with self.assertRaises(ValueError):
            recover(self.root, "0" * 32)
        self.sql("UPDATE slot SET target = 'different'")
        with self.assertRaises(ValueError):
            recover(self.root, self.review.operation)
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(1,)])

    def test_corrupt_journal_identity_never_returns_a_receipt(self):
        self.send()
        for field, value in [('sha', '../bad'), ('sha', bytes(64)), ('id', 'bad'),
                             ('target', 'unrecognized')]:
            with self.subTest(field=field), closing(sqlite3.connect(self.journal)) as db:
                with db:
                    db.execute('UPDATE operation SET id=?, target=?, sha=?',
                               (self.review.operation, self.review.target, self.review.sha256))
                    db.execute(f'UPDATE operation SET {field}=?', (value,))
                if field == 'target':
                    self.sql('UPDATE slot SET target=?', value)
                key = value if field == 'id' else self.review.operation
                with self.assertRaisesRegex(ValueError, 'journal identity'):
                    recover(self.root, key)
        self.assertEqual(self.sql("SELECT writes FROM slot"), [(1,)])

    def test_repeat_inspection_reads_current_bytes_without_repair(self):
        self.send()
        for state, statement in [
            ("match", None),
            ("mismatch", "UPDATE files SET data = X'ff'"),
            ("missing", "DELETE FROM files"),
        ]:
            with self.subTest(state=state):
                if statement:
                    self.sql(statement)
                before = (self.slot.read_bytes(), self.journal.read_bytes())
                for _ in range(2):
                    receipt = recover(self.root, self.review.operation)
                    self.assertEqual(receipt.review, self.review)
                    self.assertEqual(receipt.readback, state)
                    self.assertEqual(receipt.boot, "untested")
                    self.assertEqual(receipt.gameplay, "untested")
                    self.assertEqual(receipt.programming, "inapplicable")
                with self.assertRaises(ValueError):
                    self.send()
                self.assertEqual((self.slot.read_bytes(), self.journal.read_bytes()), before)
                self.assertEqual(self.sql("SELECT writes FROM slot"), [(1,)])
