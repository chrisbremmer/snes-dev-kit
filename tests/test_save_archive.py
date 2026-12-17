"""Synthetic SRAM only. No device, save directory or game access."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import FrozenInstanceError, replace
from hashlib import sha256
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from tools.save_archive import backup, restore


ROM = "a" * 64
OTHER = "b" * 64
ONE = b"\x53\x01\x01\xfe" + bytes(2044)
TWO = b"\x53\x01\x02\xfd" + b"\xff" * 2044


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "archive.sqlite"

    def sql(self, statement, *args):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(statement, args)

    def test_independent_revisions_and_read_only_restore(self):
        a = backup(self.path, ROM, ONE)
        b = backup(self.path, ROM, TWO)
        other = backup(self.path, OTHER, TWO)
        self.assertEqual((a.revision, b.revision, other.revision), (1, 2, 1))
        self.assertEqual(a.save_sha256, sha256(ONE).hexdigest())
        with self.assertRaises(FrozenInstanceError):
            a.revision = 2
        before = self.path.read_bytes()
        for receipt, expected in ((b, TWO), (a, ONE), (other, TWO)):
            self.assertEqual(restore(self.path, receipt.rom_sha256, receipt), expected)
        self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_input_does_not_create_archive(self):
        for rom in (ROM.upper(), ROM[:-1], "z" * 64, ROM + "\n", None):
            with self.assertRaises(ValueError):
                backup(self.path, rom, ONE)
        for data in (ONE[:-1], ONE + b"x", bytearray(ONE), b"x" + ONE[1:],
                     b"S\x02" + ONE[2:], b"S\x01\0\xff" + ONE[4:], ONE[:3] + b"x" + ONE[4:]):
            with self.assertRaises(ValueError):
                backup(self.path, ROM, data)
        self.assertFalse(self.path.exists())

    def test_wrong_target_and_substituted_receipts(self):
        a = backup(self.path, ROM, ONE)
        backup(self.path, OTHER, ONE)
        backup(self.path, ROM, ONE)
        with self.assertRaises(ValueError):
            restore(self.path, OTHER, a)
        for changes in (dict(slot=1), dict(slot=False), dict(format="other"), dict(revision=2),
                        dict(revision=True), dict(revision=3), dict(rom_sha256=OTHER),
                        dict(save_sha256=ROM), dict(receipt_sha256=ROM)):
            receipt = replace(a, **changes)
            with self.assertRaises(ValueError):
                restore(self.path, receipt.rom_sha256, receipt)

    def test_swapped_payloads_and_changed_unused_bytes(self):
        a = backup(self.path, ROM, ONE)
        b = backup(self.path, ROM, TWO)
        self.sql("UPDATE backups SET data=CASE revision WHEN 1 THEN ? ELSE ? END", TWO, ONE)
        for receipt in (a, b):
            with self.assertRaises(ValueError):
                restore(self.path, ROM, receipt)
        self.sql("UPDATE backups SET data=?", ONE[:-1] + b"x")
        with self.assertRaises(ValueError):
            restore(self.path, ROM, a)

    def test_failed_readback_rolls_back_insert(self):
        a = backup(self.path, ROM, ONE)
        self.sql("""CREATE TRIGGER fault AFTER INSERT ON backups BEGIN
                    UPDATE backups SET data=zeroblob(2048); END""")
        with self.assertRaises(ValueError):
            backup(self.path, ROM, TWO)
        self.assertEqual(restore(self.path, ROM, a), ONE)
        self.sql("DROP TRIGGER fault")
        self.assertEqual(backup(self.path, ROM, TWO).revision, 2)

    def test_serialized_backups(self):
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda data: backup(self.path, ROM, data), (ONE, TWO)))
        self.assertEqual(sorted(r.revision for r in results), [1, 2])
        self.assertEqual([restore(self.path, ROM, r) for r in results], [ONE, TWO])

    def test_missing_and_redirected_paths(self):
        a = backup(self.path, ROM, ONE)
        link = self.path.with_name("alias")
        with self.assertRaises(ValueError):
            restore(link, ROM, a)
        self.assertFalse(link.exists())
        link.symlink_to(self.path)
        with self.assertRaises(ValueError):
            restore(link, ROM, a)
        with self.assertRaises(ValueError):
            backup(link, ROM, TWO)
