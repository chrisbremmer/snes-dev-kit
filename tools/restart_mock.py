"""Crash and recover a one-operation simulated SD transfer in disposable storage."""
import argparse
from contextlib import contextmanager, closing
from dataclasses import asdict
import fcntl
import json
import multiprocessing
import os
import re
from pathlib import Path
import sqlite3
import stat
import tempfile
import uuid

if __package__:
    from .mister_mock import BASELINE, Receipt, Review, digest
    from .sdk import KIT, read_file, status, preview_bytes
else:
    from mister_mock import BASELINE, Receipt, Review, digest
    from sdk import KIT, read_file, status, preview_bytes

CRASH = 73
EXPECTED = {
    "none": ("acknowledged", "match", 1),
    "before": ("uncertain", "missing", 0),
    "partial": ("uncertain", "mismatch", 1),
    "lost-ack": ("uncertain", "match", 1),
}


def initialize(folder, rom):
    """Create a single disposable operation. No database path comes from game data."""
    if folder.is_symlink() or any(folder.iterdir()) or not isinstance(rom, bytes) or not rom:
        raise ValueError("Expected a private empty directory and immutable ROM")
    sha = digest(rom)
    review = Review(uuid.uuid4().hex, "mock-" + uuid.uuid4().hex, sha, f"games/SNES/{sha}.sfc")
    (folder / "lock").touch(exist_ok=False)
    with closing(sqlite3.connect(folder / "journal.sqlite")) as journal, journal:
        journal.execute("CREATE TABLE operation (id TEXT PRIMARY KEY, target TEXT, sha TEXT, state TEXT)")
        journal.execute("INSERT INTO operation VALUES (?,?,?, 'planned')",
                        (review.operation, review.target, sha))
    with closing(sqlite3.connect(folder / "slot.sqlite")) as slot, slot:
        slot.execute("CREATE TABLE slot (target TEXT, writes INTEGER)")
        slot.execute("INSERT INTO slot VALUES (?,0)", (review.target,))
        slot.execute("CREATE TABLE files (path TEXT PRIMARY KEY COLLATE NOCASE, data BLOB)")
        slot.execute("CREATE TABLE saves (path TEXT PRIMARY KEY)")
    return review


def database(folder, name, mode):
    path = folder / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or redirected simulated database")
    return sqlite3.connect(path.absolute().as_uri() + "?mode=" + mode, uri=True)


@contextmanager
def locked(folder, *, consume=None):
    if folder.is_symlink():
        raise ValueError("Redirected workspace")
    fd = os.open(folder / "lock", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Expected a regular lock file")
        fcntl.flock(fd, fcntl.LOCK_EX)
        mode = "ro" if consume is None else "rw"
        with closing(database(folder, "journal.sqlite", mode)) as journal:
            if consume is not None:
                # A rejected preflight must not leave reusable consent.
                with journal:
                    change = journal.execute(
                        "UPDATE operation SET state='consumed' WHERE id=? AND state='planned'",
                        (consume,))
                    if change.rowcount != 1:
                        raise ValueError("Unknown or consumed review")
            with closing(database(folder, "slot.sqlite", mode)) as slot:
                if mode == "ro":
                    slot.execute("PRAGMA query_only=ON")
                    journal.execute("PRAGMA query_only=ON")
                yield journal, slot
    finally:
        os.close(fd)


def original(journal, slot, operation):
    rows = journal.execute("SELECT id,target,sha,state FROM operation").fetchmany(2)
    if len(rows) != 1 or rows[0][0] != operation:
        raise ValueError("Unknown operation")
    key, target, sha, state = rows[0]
    if (not all(isinstance(value, str) for value in (key, target, sha))
            or not re.fullmatch("[0-9a-f]{32}", key)
            or not re.fullmatch("mock-[0-9a-f]{32}", target)
            or not re.fullmatch("[0-9a-f]{64}", sha)):
        raise ValueError("Invalid simulated journal identity")
    slots = slot.execute("SELECT target,writes FROM slot").fetchmany(2)
    if len(slots) != 1 or slots[0][0] != target:
        raise ValueError("Simulated target changed")
    writes = slots[0][1]
    if type(writes) is not int or writes not in (0, 1):
        raise ValueError("Invalid simulated write count")
    return Review(key, target, sha, f"games/SNES/{sha}.sfc"), state, writes


def transfer(folder, review, rom, fault="none"):
    """Consume a single simulated approval. Crash faults are for disposable workers only."""
    if not isinstance(review, Review) or not isinstance(review.operation, str) or fault not in EXPECTED:
        raise ValueError("Invalid review or fault")
    if fault != "none" and multiprocessing.parent_process() is None:
        raise ValueError("Fault injection requires a disposable worker")
    with locked(folder, consume=review.operation) as (journal, slot), slot:
        slot.execute("BEGIN IMMEDIATE")
        planned, state, writes = original(journal, slot, review.operation)
        if planned != review or state != "consumed" or writes:
            raise ValueError("Altered or consumed review")
        if not isinstance(rom, bytes) or digest(rom) != planned.sha256:
            raise ValueError("Artifact changed")
        if slot.execute("SELECT 1 FROM saves LIMIT 1").fetchone():
            raise ValueError("Simulated saves present")
        if slot.execute("SELECT 1 FROM files WHERE path=?", (planned.path,)).fetchone():
            raise ValueError("Would overwrite a simulated file")

        # Separate commits make the uncertain interval observable after process exit.
        with journal:
            journal.execute("UPDATE operation SET state='uncertain'")
        if fault == "before":
            os._exit(CRASH)
        data = rom[:len(rom)//2] if fault == "partial" else rom
        slot.execute("INSERT INTO files VALUES (?,?)", (planned.path, data))
        slot.execute("UPDATE slot SET writes=writes+1")
        slot.commit()
        if fault in ("partial", "lost-ack"):
            os._exit(CRASH)
        with journal:
            journal.execute("UPDATE operation SET state='acknowledged'")
    return recover(folder, review.operation)


def recover(folder, operation):
    """Original operation lookup only. Both databases are opened read-only."""
    with locked(folder) as (journal, slot):
        slot.execute("BEGIN")
        review, state, writes = original(journal, slot, operation)
        if state not in ("uncertain", "acknowledged"):
            raise ValueError("No recorded transfer")
        row = slot.execute("SELECT data FROM files WHERE path=?", (review.path,)).fetchone()
        if not writes and (state == "acknowledged" or row is not None):
            raise ValueError("Inconsistent simulated write count")
        match = "missing" if row is None else ("match" if digest(row[0]) == review.sha256 else "mismatch")
        return Receipt(review, transfer=state, readback=match)


def inspect_worker(folder, operation, channel):
    with channel:
        channel.send(recover(folder, operation))


def finish(worker, expected):
    worker.join(15)
    if worker.is_alive():
        worker.kill()
        worker.join()
        raise TimeoutError("Simulation worker timed out")
    if worker.exitcode != expected:
        raise RuntimeError("Unexpected simulation worker exit")


def exercise(rom, fault):
    ctx = multiprocessing.get_context("spawn")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        review = initialize(folder, rom)
        writer = ctx.Process(target=transfer, args=(folder, review, rom, fault))
        writer.start()
        finish(writer, 0 if fault == "none" else CRASH)
        reader, sender = ctx.Pipe(duplex=False)
        with reader, sender:
            inspector = ctx.Process(target=inspect_worker, args=(folder, review.operation, sender))
            inspector.start()
            sender.close()
            finish(inspector, 0)
            receipt = reader.recv()
        with locked(folder) as (_, slot):
            writes = slot.execute("SELECT writes FROM slot").fetchone()[0]
        if (receipt.review != review or receipt != recover(folder, review.operation)
                or (receipt.transfer, receipt.readback, writes) != EXPECTED[fault]):
            raise ValueError("Unexpected restart outcome")
        return {"simulation": True, "fault": fault, "writer_exit": writer.exitcode,
                "inspection": asdict(receipt), "simulated_writes": writes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fault", choices=EXPECTED, default="lost-ack")
    parser.add_argument("--project", type=Path, help="use a trusted project's last tested ROM")
    options = parser.parse_args()
    if options.project:
        try:
            last = status(options.project, compare=False)["last_tested"]
            if not last:
                raise ValueError("No passing project test")
            data = preview_bytes(last)
        except (OSError, ValueError, RuntimeError) as exc:
            parser.error(str(exc))
        print(json.dumps(exercise(data, options.fault)))
        raise SystemExit(0)
    path = KIT / "build/reef.sfc"
    if path.resolve() != path:
        parser.error("Refusing redirected build")
    data = read_file(path, 32768)
    if digest(data) != BASELINE:
        parser.error("Expected the verified Reef Run build")
    print(json.dumps(exercise(data, options.fault)))
