"""Append-only synthetic Save Counter backups inside a private test directory."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Optional
import re
import sqlite3

FORMAT = "save-counter-v1"
SLOT = 0


@dataclass(frozen=True)
class Receipt:
    rom_sha256: str
    slot: int
    format: str
    revision: int
    save_sha256: str
    receipt_sha256: str


def _validate_rom(rom):
    if type(rom) is not str or not re.fullmatch("[0-9a-f]{64}", rom):
        raise ValueError("Expected a lowercase ROM SHA-256")


def _validate_data(data):
    if (type(data) is not bytes or len(data) != 2048 or data[:2] != b"\x53\x01"
            or not data[2] or data[2] ^ data[3] != 0xff):
        raise ValueError("Invalid Save Counter SRAM")


def _receipt(rom, revision, data):
    return _expected(rom, revision, sha256(data).hexdigest())


def _expected(rom, revision, digest):
    # Detect accidental substitutions, including revisions with identical bytes.
    fields = f"{rom}:{SLOT}:{FORMAT}:{revision}:{digest}".encode("ascii")
    return Receipt(rom, SLOT, FORMAT, revision, digest, sha256(fields).hexdigest())


def _open(path, mode):
    if path.is_symlink() or (not path.is_file() and (mode == "ro" or path.exists())):
        raise ValueError("Missing or redirected synthetic archive")
    return sqlite3.connect(path.absolute().as_uri() + "?mode=" + mode, uri=True)


def _read(db, rom, receipt):
    row = db.execute(
        "SELECT data, receipt_sha256 FROM backups WHERE rom=? AND slot=? AND format=? "
        "AND revision=? AND typeof(data)='blob' AND length(data)=2048 AND length(receipt_sha256)=64",
        (rom, SLOT, FORMAT, receipt.revision)).fetchone()
    if row is None:
        raise ValueError("Missing save revision")
    data, binding = row
    _validate_data(data)
    if binding != receipt.receipt_sha256 or _receipt(rom, receipt.revision, data) != receipt:
        raise ValueError("Save does not match receipt")
    return data


def _validate_operation(operation):
    if type(operation) is not str or not re.fullmatch("[0-9a-f]{32}", operation):
        raise ValueError("Expected a lowercase hexadecimal operation ID")


def _binding(operation, receipt):
    return sha256(f"{operation}:{receipt.receipt_sha256}".encode("ascii")).hexdigest()


def _lookup(db, rom, operation, digest):
    row = db.execute("SELECT rom, revision, save_sha256, binding FROM operations WHERE operation=?",
                     (operation,)).fetchone()
    if row is None:
        return None
    target, revision, saved, binding = row
    if target != rom or saved != digest or type(revision) is not int or revision < 1:
        raise ValueError("Operation does not match requested backup")
    receipt = _expected(rom, revision, digest)
    if binding != _binding(operation, receipt):
        raise ValueError("Invalid operation binding")
    _read(db, rom, receipt)
    return receipt


def lookup(path: Path, rom_sha256: str, operation: str, save_sha256: str) -> Optional[Receipt]:
    """Inspect one operation in an initialized archive. Absence never authorizes replay."""
    _validate_rom(rom_sha256)
    _validate_operation(operation)
    if type(save_sha256) is not str or not re.fullmatch("[0-9a-f]{64}", save_sha256):
        raise ValueError("Expected a lowercase save SHA-256")
    with closing(_open(path, "ro")) as db:
        db.execute("BEGIN")
        return _lookup(db, rom_sha256, operation, save_sha256)


def backup(path: Path, rom_sha256: str, data: bytes, *, operation: Optional[str] = None) -> Receipt:
    _validate_rom(rom_sha256)
    _validate_data(data)
    if operation is not None:
        _validate_operation(operation)
    with closing(_open(path, "rwc")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS backups (
            rom TEXT NOT NULL, slot INTEGER NOT NULL, format TEXT NOT NULL,
            revision INTEGER NOT NULL, data BLOB NOT NULL, receipt_sha256 TEXT NOT NULL,
            PRIMARY KEY (rom, slot, format, revision))""")
        db.execute("""CREATE TABLE IF NOT EXISTS operations (
            operation TEXT NOT NULL PRIMARY KEY, rom TEXT NOT NULL, revision INTEGER NOT NULL,
            save_sha256 TEXT NOT NULL, binding TEXT NOT NULL, UNIQUE (rom, revision))""")
        if operation is not None and db.execute(
                "SELECT 1 FROM operations WHERE operation=?", (operation,)).fetchone():
            raise ValueError("Duplicate backup operation")
        last, = db.execute(
            "SELECT COALESCE(MAX(revision),0) FROM backups WHERE rom=? AND slot=? AND format=?",
            (rom_sha256, SLOT, FORMAT)).fetchone()
        receipt = _receipt(rom_sha256, last + 1, data)
        db.execute("INSERT INTO backups VALUES (?,?,?,?,?,?)",
                   (rom_sha256, SLOT, FORMAT, receipt.revision, data, receipt.receipt_sha256))
        if operation is None:
            _read(db, rom_sha256, receipt)
        else:
            db.execute("INSERT INTO operations VALUES (?,?,?,?,?)",
                       (operation, rom_sha256, receipt.revision, receipt.save_sha256,
                        _binding(operation, receipt)))
            if _lookup(db, rom_sha256, operation, receipt.save_sha256) != receipt:
                raise ValueError("Operation read-back failed")
    return receipt


def restore(path: Path, rom_sha256: str, receipt: Receipt) -> bytes:
    _validate_rom(rom_sha256)
    if (type(receipt) is not Receipt or receipt.rom_sha256 != rom_sha256
            or type(receipt.slot) is not int or receipt.slot != SLOT or receipt.format != FORMAT
            or type(receipt.revision) is not int or not 1 <= receipt.revision < 2**63):
        raise ValueError("Expected matching Save Counter receipt")
    with closing(_open(path, "ro")) as db:
        return _read(db, rom_sha256, receipt)
