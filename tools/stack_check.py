"""Measure stack writes in the pinned Orbit Drop comparison ROMs only."""
import argparse
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

if __package__:
    from . import compare_loop as loop, emulation, readiness, sdk
else:
    import compare_loop as loop
    import emulation
    import readiness
    import sdk

WINDOW = 256
ROM_IDS = {'assembly': loop.REFERENCE, 'hybrid': loop.CANDIDATE}


def depth(window, fill):
    if len(window) != WINDOW:
        raise ValueError('Incomplete stack window')
    return WINDOW - next((i for i, b in enumerate(window) if b != fill), WINDOW)


def stack_pointer(core):
    size = core.retro_get_memory_size
    size.argtypes, size.restype = [c.c_uint], c.c_size_t
    pointer = core.retro_get_memory_data
    pointer.argtypes, pointer.restype = [c.c_uint], c.c_void_p
    # RETRO_MEMORY_SYSTEM_RAM, no save RAM operations.
    if size(2) != 128 * 1024:
        raise ValueError('Unexpected WRAM size')
    address = pointer(2)
    if not address:
        raise ValueError('Missing WRAM')
    return address + 0x2000 - WINDOW


def worker(name, variant, fill, rom):
    if loop.sha(rom) != ROM_IDS[variant] or fill not in (None, 0x55, 0xaa):
        raise ValueError('Expected a pinned Orbit build and known stack pattern')
    machine = emulation.Emulator(name, rom)
    if fill is not None:
        c.memset(stack_pointer(machine.core), fill, WINDOW)
    video, audio = sha256(), sha256()
    peak, elapsed, trace = 0, 0, []
    for label, pad, count in loop.route():
        for _ in range(count):
            frame = machine.step(pad)
            if len(frame) < emulation.VIDEO_SIZE:
                raise ValueError('Missing video')
            elapsed += 1
            video.update(frame[:emulation.VIDEO_SIZE])
            audio.update(frame[emulation.VIDEO_SIZE:])
            if fill is not None:
                window = c.string_at(stack_pointer(machine.core), WINDOW)
                observed = depth(window, fill)
                if observed > peak:
                    peak = observed
                    trace.append(dict(frame=elapsed, scene=label, bytes=peak))
    return dict(fill=fill, frames=elapsed, video=video.hexdigest(), pcm=audio.hexdigest(),
                changes=trace, deepest=peak if fill is not None else None)


def summarize(runs):
    if [r['fill'] for r in runs] != [None, 0x55, 0xaa]:
        raise ValueError('Incomplete stack comparison')
    if any(len({r[k] for r in runs}) != 1 for k in ('video', 'pcm', 'frames')):
        raise ValueError('Stack instrumentation changed playback')
    peak = max(r['deepest'] for r in runs[1:])
    if not 0 < peak < WINDOW:
        raise ValueError('Empty or exhausted stack window')
    return peak


def probe(core, variant, rom, fill):
    code = ('import sys, os, json; sys.path.insert(0,sys.argv[1]); '
            'from stack_check import worker; out=os.fdopen(os.dup(1),"w"); '
            'os.dup2(2,1); print(json.dumps(worker(sys.argv[2],sys.argv[3],'
            'json.loads(sys.argv[4]),sys.stdin.buffer.read(32769))),file=out); out.close()')
    with tempfile.TemporaryDirectory() as cwd:
        child = subprocess.run([sys.executable, '-IB', '-c', code, Path(__file__).parent.resolve(),
                                core, variant, json.dumps(fill)], cwd=cwd, input=rom,
                               capture_output=True, timeout=60, check=True)
    return json.loads(child.stdout)


def check(both):
    tools = sdk.doctor()
    files = sdk.project_sources(sdk.TEMPLATES['orbit'])
    source = sdk.read_file(sdk.KIT / 'experiments/orbit-c/loop.c', 65536)
    pair, listing = loop.compile_pair(files, source)
    if (pair, listing) != loop.compile_pair(files, source):
        raise ValueError('Independent builds differ')
    root = sdk.KIT / 'artifacts' / loop.CANDIDATE / 'stack'
    if root.resolve() != root:
        raise ValueError('Redirected stack output')
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=root))
    report = dict(command=sys.argv, tools=tools, rom_sha256=ROM_IDS, route=loop.route(),
                  listing=loop.sha(listing), compiler=loop.sha(loop.COMPILER.read_bytes()),
                  sources={k: loop.sha(v) for k, v in {**files, 'loop.c': source}.items()},
                  drivers={k: loop.sha((sdk.KIT/'tools'/k).read_bytes()) for k in
                           ('stack_check.py','compare_loop.py','emulation.py')}, cores={})
    for variant, (rom, _) in pair.items():
        if sdk.inspect_rom(rom)['sha256'] != ROM_IDS[variant]:
            raise ValueError('Unexpected Orbit build')
        (folder / (variant+'.sfc')).write_bytes(rom)
    for name in (['bsnes','snes9x'] if both else ['bsnes']):
        hashes = readiness.native_hashes(name)
        if report.setdefault('host', hashes['core.dylib']) != hashes['core.dylib']:
            raise ValueError('Host changed between cores')
        entry = dict(revision=readiness.PINS[name], binary=hashes[Path(emulation.cores[name]).name])
        for variant, (rom, _) in pair.items():
            runs = [probe(name, variant, rom, fill) for fill in (None, 0x55, 0xaa)]
            peak = summarize(runs)
            entry[variant] = dict(runs=runs, high_water_bytes=peak)
            print(name, variant, peak, runs[1]['changes'], flush=True)
            if peak != 4:
                raise ValueError('Unexpected stack write depth')
        if entry['assembly']['runs'][0]['video'] != entry['hybrid']['runs'][0]['video']:
            raise ValueError('Orbit variants differ in video')
        report['cores'][name] = entry
    (folder / 'stack.json').write_text(json.dumps(report, indent=2))
    print(folder.relative_to(sdk.KIT))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='include personal noncommercial Snes9x')
    check(parser.parse_args().both)
