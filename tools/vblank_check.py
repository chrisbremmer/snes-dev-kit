"""Measure post-draw scanlines in instrumented Orbit Drop builds only."""
import argparse
from collections import Counter
import ctypes as c
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

if __package__:
    from . import compare_loop as loop, emulation, sdk
else:
    import compare_loop as loop
    import emulation, sdk

PROBE_HASH = {
    'assembly': 'fa3de931e83cd5ef0e676c1597858e0b9cfb3b48d81b8db8411f1338015707a9',
    'hybrid': 'ffcb35537d3cd1627e08898fa8b572cdcb05f986ac1a24dfb327aa4f5fb37394',
}
SETUP = b"""    lda #$80
    sta $4201
    stz $01c2
    stz $01c3
    jsr init
frame:
"""
PROBE = b"""    jsr draw
    lda $2137
    lda $213f
    lda $213d
    sta $01c0
    lda $213d
    and #1
    sta $01c1
    inc $01c2
    lda #$a7
    sta $01c3
"""


def instrument(files):
    runtime = loop.replace_once(files['runtime.inc'], b'    jsr init\nframe:\n', SETUP)
    return {**files, 'runtime.inc': loop.replace_once(runtime, b'    jsr draw\n', PROBE)}


def summary(rows):
    if len(rows) != sum(n for _, _, n in loop.route()):
        raise ValueError('Incomplete replay')
    active = next((i for i, row in enumerate(rows) if row), len(rows))
    if active > 1:
        raise ValueError('Missing probe at title')
    counts = Counter()
    previous = 0
    for row in rows[active:]:
        if not row or row[0] != (previous + 1) % 256:
            raise ValueError('Missing or repeated draw')
        previous, scanline = row
        if not 225 <= scanline < 262:
            raise ValueError('Unexpected post-draw scanline')
        counts[scanline] += 1
    return dict(startup_steps=active, samples=sum(counts.values()),
                histogram=dict(counts), remaining_whole_lines=261-max(counts))


class Probe(emulation.Emulator):
    def __init__(self, name, rom):
        super().__init__(name, rom)
        self.rows = []
        self.core.retro_get_memory_size.argtypes = [c.c_uint]
        self.core.retro_get_memory_size.restype = c.c_size_t
        self.core.retro_get_memory_data.argtypes = [c.c_uint]
        self.core.retro_get_memory_data.restype = c.c_void_p

    def step(self, mask):
        frame = super().step(mask)
        # RETRO_MEMORY_SYSTEM_RAM. Read only the four-byte instrumentation.
        address = self.core.retro_get_memory_data(2)
        if not address or self.core.retro_get_memory_size(2) != 131072:
            raise ValueError('Expected 128 KiB emulator work RAM')
        low, high, sequence, marker = c.string_at(address + 0x1c0, 4)
        self.rows.append([sequence, low + 256*high] if marker == 0xa7 else None)
        return frame


def capture(name, rom, out):
    # Reuse every checkpoint and gameplay assertion, then retain timing samples.
    data = sdk.read_file(rom, 32768)
    if loop.sha(data) not in PROBE_HASH.values():
        raise ValueError('Unexpected timing probe ROM')
    machine = Probe(name, data)
    with patch.object(emulation, 'Emulator', return_value=machine):
        loop.capture(name, rom, out)
    if machine.info['sha256'] != json.loads((out / 'trace.json').read_bytes())['rom_sha256']:
        raise ValueError('Instrumented cartridge changed during capture')
    (out / 'lines.json').write_text(json.dumps(machine.rows))


def run(both):
    tools = sdk.doctor()
    tools['tools']['cc65'] = dict(version=sdk.run([loop.COMPILER, '-V'], sdk.CC65),
                                  sha256=loop.sha(sdk.read_file(loop.COMPILER, 32 * 1024 * 1024)))
    files = sdk.project_sources(sdk.TEMPLATES['orbit'])
    source = sdk.read_file(sdk.KIT / 'experiments/orbit-c/loop.c', 65536)
    pair, listing = loop.compile_pair(files, source)
    base = sdk.KIT / 'artifacts' / loop.CANDIDATE / 'vblank'
    if base.resolve() != base:
        raise ValueError('Redirected probe output')
    base.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=base))
    report = dict(command=sys.argv, toolchain=tools,
                  sources={k: loop.sha(v) for k, v in {**files, 'loop.c': source}.items()},
                  drivers={k: loop.sha((sdk.KIT / 'tools' / k).read_bytes()) for k in
                           ('vblank_check.py', 'compare_loop.py', 'orbit_check.py', 'emulation.py', 'sdk.py')},
                  listing=loop.sha(listing), builds={})
    for kind, reference, inputs in [('assembly', loop.REFERENCE, files),
                                    ('hybrid', loop.CANDIDATE, loop.variant(files, listing))]:
        if loop.sha(pair[kind][0]) != reference:
            raise ValueError('Unexpected reference build')
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            image, usage = sdk.compile_rom(Path(a), instrument(inputs))
            if (image, usage) != sdk.compile_rom(Path(b), instrument(inputs)):
                raise ValueError('Probe build mismatch')
        if loop.sha(image) != PROBE_HASH[kind]:
            raise ValueError('Unreviewed timing probe')
        original = out / (kind + '.sfc')
        original.write_bytes(pair[kind][0])
        probe = out / (kind + '-probe.sfc')
        probe.write_bytes(image)
        build = dict(reference=reference, probe=loop.sha(image), usage=usage, results={})
        report['builds'][kind] = build
        print(kind, build['probe'], flush=True)
        for core in (['bsnes', 'snes9x'] if both else ['bsnes']):
            target = out / (kind + '-' + core)
            with tempfile.TemporaryDirectory() as tmp:
                sdk.run([sys.executable, Path(__file__).resolve(), '--capture', core, probe, target], Path(tmp))
            raw = (target / 'lines.json').read_bytes()
            stats = summary(json.loads(raw))
            trace = json.loads((target / 'trace.json').read_bytes())
            baseline, _ = loop.playback(core, original, out / (target.name + '-base'))
            if (trace['rom_sha256'] != build['probe'] or trace['passed'] is not True
                    or (target / 'orbit.sfc').read_bytes() != image
                    or any(trace[k] != baseline[k] for k in ('video_sha256', 'trace', 'core'))):
                raise ValueError('Observed playback changed')
            for row in trace['trace']:
                if loop.sha((target / (row['scene'] + '.png')).read_bytes()) != row['png_sha256']:
                    raise ValueError('Timing checkpoint changed')
            if loop.sha((target / 'audio.pcm').read_bytes()) != trace['pcm_sha256']:
                raise ValueError('Timing probe audio changed')
            build['results'][core] = dict(**stats, pcm_matches=trace['pcm_sha256'] == baseline['pcm_sha256'], lines_sha256=loop.sha(raw),
                                          video_sha256=trace['video_sha256'])
            print(core, stats, flush=True)
    (out / 'report.json').write_text(json.dumps(report, indent=2))
    print(out.relative_to(sdk.KIT))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='include personal noncommercial Snes9x')
    parser.add_argument('--capture', nargs=3, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.capture:
        core, path, folder = args.capture
        capture(core, Path(path), Path(folder))
    else:
        run(args.both)
