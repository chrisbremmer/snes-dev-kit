"""Exercise synthetic cartridge SRAM across isolated emulator boots."""
import argparse
from contextlib import closing
import sqlite3
from dataclasses import asdict
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

import emulation
import readiness
import sdk
import save_recovery
from save_archive import backup, restore

ROOT = sdk.KIT
BASELINE = 'd5f6962f51c2f80dc47fdee3d397605b27ae1a5384eee2b6746a06aa4e903123'
BLANK = bytes(2048)
ONE = b'\x53\x01\x01\xfe' + bytes(2044)
TWO = b'\x53\x01\x02\xfd' + bytes(2044)
BAD = b'\x53\x01\x02\xfc' + bytes(2044)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def worker(pipe, cwd, core, rom, initial, expected):
    os.chdir(cwd)
    os.dup2(2, 1)  # Some cores print diagnostics on stdout.
    emulator = emulation.Emulator(core, rom, allow_sram=True)
    try:
        emulator.load_save(initial[:-1])
    except ValueError:
        pass
    else:
        raise ValueError('Short save accepted')
    emulator.load_save(initial)
    boot = 0x07e0 if initial == ONE else 0x001f
    written = 0xf800 if expected == ONE else 0xffe0
    scenes = []
    for label, mask, frames, color, data in [
            ('boot', 0, 100, boot, initial), ('press', 8, 4, written, expected),
            ('hold', 8, 10, written, expected), ('release', 0, 4, written, expected)]:
        for _ in range(frames):
            raw = emulator.step(mask)
        actual = emulator.save_bytes()
        if actual != data or raw[:emulation.VIDEO_SIZE] != color.to_bytes(2, 'little') * (256*224):
            raise ValueError(f'{core} {label} SRAM or backdrop mismatch')
        image, _ = emulation.png(raw)
        scenes.append((dict(scene=label, pad=mask, frames=frames, rgb565=color,
                            png_sha256=digest(image), sram_sha256=digest(actual)), image))
    try:
        emulator.load_save(initial)
    except RuntimeError:
        pass
    else:
        raise ValueError('Late restore accepted')
    pipe.send((actual, scenes))
    pipe.close()


def boot(out, label, core, rom, initial, expected):
    ctx = multiprocessing.get_context('spawn')
    reader, writer = ctx.Pipe(duplex=False)
    with TemporaryDirectory() as cwd, reader, writer:
        child = ctx.Process(target=worker, args=(writer, cwd, core, rom, initial, expected))
        child.start()
        writer.close()
        try:
            if not reader.poll(30):
                raise TimeoutError('No emulator result')
            data, scenes = reader.recv()
            child.join(5)
            if child.exitcode != 0 or data != expected:
                raise ValueError('Incomplete save test')
        finally:
            if child.is_alive():
                child.kill()
                child.join()
    folder = out / label
    folder.mkdir()
    for row, image in scenes:
        path = folder / (row['scene'] + '.png')
        path.write_bytes(image)
        if digest(path.read_bytes()) != row['png_sha256']:
            raise ValueError('Capture changed')
    return data, dict(label=label, core=core, trace=[row for row, _ in scenes])


def check(both):
    tools = sdk.doctor()
    files = sdk.project_sources(ROOT / 'experiments/save-counter')
    with TemporaryDirectory() as first, TemporaryDirectory() as second:
        rom, usage = sdk.compile_rom(Path(first), files)
        if (rom, usage) != sdk.compile_rom(Path(second), files) or digest(rom) != BASELINE:
            raise ValueError('Unexpected Save Counter build')
    inspection = sdk.inspect_rom(rom, allow_sram=True)
    base = ROOT / 'artifacts' / BASELINE / 'saves'
    if base.resolve() != base:
        raise ValueError('Redirected evidence directory')
    base.mkdir(parents=True, exist_ok=True)
    out = Path(mkdtemp(dir=base))
    (out / 'counter.sfc').write_bytes(rom)
    cores = ['bsnes', 'snes9x'] if both else ['bsnes']
    binaries = {}
    for core in cores:
        hashes = readiness.native_hashes(core)
        binaries[core] = hashes[Path(emulation.cores[core]).name]
        if binaries.setdefault('host', hashes['core.dylib']) != hashes['core.dylib']:
            raise ValueError('Host changed between cores')
    revisions = {name: readiness.PINS[name] for name in cores}
    manifest = dict(core_checkouts=revisions, inspection=inspection, usage=usage, toolchain=tools,
                    command='python3 tools/save_check.py' + (' --both' if both else ''),
                    sources={name: digest(data) for name, data in files.items()},
                    binaries=binaries,
                    runs=[], backups=[], recovery={})
    for index, core in enumerate(cores):
        target = cores[(index+1) % len(cores)]
        with TemporaryDirectory() as tmp:
            db = Path(tmp) / 'synthetic.sqlite'
            data, run = boot(out, core+'-blank', core, rom, BLANK, ONE)
            manifest['runs'].append(run)
            first = backup(db, BASELINE, data)
            _, interrupted = save_recovery.exercise(BASELINE, data, before=True)
            recovered, committed = save_recovery.exercise(BASELINE, data, before=False)
            manifest['recovery'][core] = dict(before_commit=interrupted, lost_reply=committed)
            data, run = boot(out, core+'-resume', target, rom, recovered, TWO)
            manifest['runs'].append(run)
            second = backup(db, BASELINE, data)
            if restore(db, BASELINE, second) != TWO or restore(db, BASELINE, first) != ONE:
                raise ValueError('Revision recovery failed')
            manifest['backups'].append([asdict(first), asdict(second)])
            _, run = boot(out, core+'-damaged', core, rom, BAD, ONE)
            manifest['runs'].append(run)
            # Damage only the newest revision, retaining a valid counter record.
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("UPDATE backups SET data=? WHERE revision=?", (TWO[:-1]+b'x', second.revision))
            try:
                restore(db, BASELINE, second)
            except ValueError:
                pass
            else:
                raise ValueError('Damaged backup accepted')
            _, run = boot(out, core+'-rollback', target, rom, restore(db, BASELINE, first), TWO)
            manifest['runs'].append(run)
    if (out / 'counter.sfc').read_bytes() != rom:
        raise ValueError('Archived ROM changed')
    (out / 'verification.json').write_text(json.dumps(manifest, indent=2))
    return dict(sha256=BASELINE, cores=cores, boots=len(manifest['runs']), evidence=str(out))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='include personal noncommercial Snes9x')
    print(json.dumps(check(parser.parse_args().both)))
