"""Append-only synthetic Save Counter backups inside a private test directory."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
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
    digest = sha256(data).hexdigest()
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


def backup(path: Path, rom_sha256: str, data: bytes) -> Receipt:
    _validate_rom(rom_sha256)
    _validate_data(data)
    with closing(_open(path, "rwc")) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS backups (
            rom TEXT NOT NULL, slot INTEGER NOT NULL, format TEXT NOT NULL,
            revision INTEGER NOT NULL, data BLOB NOT NULL, receipt_sha256 TEXT NOT NULL,
            PRIMARY KEY (rom, slot, format, revision))""")
        last, = db.execute(
            "SELECT COALESCE(MAX(revision),0) FROM backups WHERE rom=? AND slot=? AND format=?",
            (rom_sha256, SLOT, FORMAT)).fetchone()
        receipt = _receipt(rom_sha256, last + 1, data)
        db.execute("INSERT INTO backups VALUES (?,?,?,?,?,?)",
                   (rom_sha256, SLOT, FORMAT, receipt.revision, data, receipt.receipt_sha256))
        _read(db, rom_sha256, receipt)
    return receipt


def restore(path: Path, rom_sha256: str, receipt: Receipt) -> bytes:
    _validate_rom(rom_sha256)
    if (type(receipt) is not Receipt or receipt.rom_sha256 != rom_sha256
            or type(receipt.slot) is not int or receipt.slot != SLOT or receipt.format != FORMAT
            or type(receipt.revision) is not int or not 1 <= receipt.revision < 2**63):
        raise ValueError("Expected matching Save Counter receipt")
    with closing(_open(path, "ro")) as db:
        return _read(db, rom_sha256, receipt)
