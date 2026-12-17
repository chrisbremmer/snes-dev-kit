"""Test losing both the Save Counter coordinator and its writer. Private fixtures only."""
from contextlib import closing
from dataclasses import asdict
from hashlib import sha256
import json
import multiprocessing
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile, TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

if __package__:
    from . import save_archive as archive
    from .sdk import read_file
else:
    import save_archive as archive
    from sdk import read_file


def intent_path(folder, operation):
    if folder.is_symlink() or not isinstance(operation, str) or not re.fullmatch('[0-9a-f]{32}', operation):
        raise ValueError('Invalid synthetic workspace or operation')
    return folder / (operation + '.intent')


def record(folder, operation, rom, data):
    archive._validate_rom(rom)
    archive._validate_data(data)
    fields = f'v1:{operation}:{rom}:{sha256(data).hexdigest()}'.encode('ascii')
    destination = intent_path(folder, operation)
    # Link only a complete request, without replacing an existing ID.
    with NamedTemporaryFile(dir=folder, suffix='.pending') as output:
        output.write(fields + b':' + sha256(fields).hexdigest().encode('ascii'))
        output.flush()
        os.fsync(output.fileno())
        os.link(output.name, destination)


def _request(folder, operation):
    raw = read_file(intent_path(folder, operation), 256)
    fields, _, check = raw.rpartition(b':')
    if sha256(fields).hexdigest().encode('ascii') != check:
        raise ValueError('Damaged backup intent')
    version, stored, rom, digest = fields.decode('ascii').split(':')
    if version != 'v1' or stored != operation:
        raise ValueError('Wrong backup intent')
    archive._validate_rom(rom)
    if not re.fullmatch('[0-9a-f]{64}', digest):
        raise ValueError('Invalid intent digest')
    return rom, digest


def inspect(folder, operation):
    rom, digest = _request(folder, operation)
    receipt = archive.lookup(folder / 'archive.sqlite', rom, operation, digest)
    return dict(operation=operation, acknowledgment='unknown',
                receipt=asdict(receipt) if receipt else None)


class InventoryBusy(RuntimeError):
    """No stable request set was observed. Do not infer a missing backup."""


def _intent_names(folder):
    return frozenset(p.name[:-7] for p in folder.iterdir() if p.name.endswith('.intent'))


def inventory(folder):
    """Observe one committed snapshot in an initialized append-only fixture."""
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Expected private fixture directory')
    for _ in range(3):
        names = _intent_names(folder)
        intents = {operation: _request(folder, operation) for operation in names}
        with closing(archive._open(folder / 'archive.sqlite', 'ro')) as db:
            db.execute('BEGIN')
            # BEGIN is deferred. Read before checking for new request files.
            operations = db.execute('SELECT operation FROM operations').fetchall()
            if names != _intent_names(folder):
                continue
            result = {}
            for operation, in operations:
                archive._validate_operation(operation)
                result[operation] = 'orphan'
            for operation, (rom, digest) in intents.items():
                receipt = archive._lookup(db, rom, operation, digest)
                result[operation] = 'verified' if receipt else 'unconfirmed'
            return result
    raise InventoryBusy('Backup requests kept changing during inspection')


def _discover(folder, pipe):
    pipe.send_bytes(json.dumps(inventory(folder)).encode())
    pipe.close()


def _run(target, args, expected=0):
    child = multiprocessing.get_context('spawn').Process(target=target, args=args)
    child.start()
    try:
        child.join(20)
        if child.exitcode != expected:
            raise RuntimeError(f'{target.__name__} unexpected exit {child.exitcode}')
    finally:
        if child.is_alive():
            child.kill()
            child.join()


def _write(db, operation, rom, data, before):
    read = archive._read

    def interrupt(conn, target, receipt):
        result = read(conn, target, receipt)
        if before and conn.in_transaction and result == data:
            os._exit(71)
        return result

    with patch.object(archive, '_read', interrupt):
        archive.backup(db, rom, data, operation=operation)
        os._exit(72)


def _coordinate(folder, operation, rom, data, before):
    record(folder, operation, rom, data)
    db = folder / 'archive.sqlite'
    archive.backup(db, rom, data, operation=uuid4().hex)
    _run(_write, (db, operation, rom, data, before), 71 if before else 72)
    os._exit(73)


def _report(folder, operation, pipe):
    pipe.send_bytes(json.dumps(inspect(folder, operation)).encode())
    pipe.close()


def exercise(rom, data, *, before):
    """Only the harness survives. Readers get no payload, digest or revision hint."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        operation = uuid4().hex
        _run(_coordinate, (folder, operation, rom, data, before), 73)
        db = folder / 'archive.sqlite'
        reports = []
        for index in range(3):
            if index == 1:
                later = archive.backup(db, rom, data, operation=uuid4().hex)
                if later.revision != (2 if before else 3):
                    raise ValueError('Unexpected competing revision')
            fingerprint = sha256(db.read_bytes()).digest()
            reader, writer = multiprocessing.get_context('spawn').Pipe(duplex=False)
            with reader, writer:
                _run(_report, (folder, operation, writer))
                writer.close()
                reports.append(json.loads(reader.recv_bytes(2048)))
            if sha256(db.read_bytes()).digest() != fingerprint:
                raise ValueError('Inspection changed archive')
        # This process receives only the workspace and its output channel.
        reader, writer = multiprocessing.get_context('spawn').Pipe(duplex=False)
        with reader, writer:
            _run(_discover, (folder, writer))
            writer.close()
            found = json.loads(reader.recv_bytes(2048))
        if (found.get(operation) != ('unconfirmed' if before else 'verified')
                or len(found) != 3 or list(found.values()).count('orphan') != 2
                or sha256(db.read_bytes()).digest() != fingerprint):
            raise ValueError('Inconsistent backup inventory')
        report = reports[0]
        if (reports[1:] != [report, report] or report['operation'] != operation
                or report['acknowledgment'] != 'unknown' or (report['receipt'] is None) != before):
            raise ValueError('Inconsistent inspection')
        recovered = None
        if not before:
            receipt = archive.Receipt(**report['receipt'])
            recovered = archive.restore(db, rom, receipt)
            if receipt.revision != 2 or recovered != data:
                raise ValueError('Recovered wrong save')
        report.update(inventory=found, writer_exit=71 if before else 72, coordinator_exit=73,
                      latest_revision=later.revision, inspections=len(reports))
        return recovered, report
