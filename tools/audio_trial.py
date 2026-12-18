"""Separate Orbit Drop sound-trigger timing from gameplay and the draw guard."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
import wave

if __package__:
    from . import compare_loop as loop, sdk
else:
    import compare_loop as loop
    import sdk


def suppress(source, count):
    # Keep instruction widths, stores and branches. Only clear the trigger.
    pulse = b'    lda #1\n    sta $2140'
    if source.count(pulse) != count:
        raise ValueError('Unexpected trigger sites')
    return source.replace(pulse, pulse.replace(b'#1', b'#0'))


def queued(inputs, count):
    # One event per update. A later effect takes precedence over music.
    trigger = b'    stx $2141\n    lda #1\n    sta $2140'
    game, runtime = inputs['game.s'], inputs['runtime.inc']
    if game.count(trigger) != count or runtime.count(trigger) != 1:
        raise ValueError('Unexpected sound dispatch sites')
    game = game.replace(trigger, b'    stx $0c')
    runtime = runtime.replace(trigger, b'    stx $0c')
    runtime = loop.replace_once(runtime, b'    stz held\n', b'    stz held\n    stz $0c\n    stz $0d\n')
    runtime = loop.replace_once(runtime, b'    bpl @wait\n', b'    bpl @wait\n    stz $2140\n')
    runtime = loop.replace_once(runtime, b'    stz $2140\n    jsr update', b"""    ldx $0c
    beq @silent
    stx $2141
    lda #1
    sta $2140
    stz $0c
    stz $0d
@silent:
    jsr update""")
    return {**inputs, 'game.s': game, 'runtime.inc': runtime}


def timer(inputs, *, immediate=False):
    runtime = inputs['runtime.inc']
    runtime = loop.replace_once(runtime, b'    stz $0d\n    jsr init', b'    stz $0d\n    stz $0e\n    jsr init')
    runtime = loop.replace_once(runtime, b'    bpl @wait\n    stz $2140', b'    bpl @wait')
    runtime = loop.replace_once(runtime, b'    lda #1\n    sta $2140', b'    inc $0e\n    lda $0e\n    sta $2140')
    start = runtime.index(b'listen:\n')
    end = runtime.index(b'    .byte $8f,2,$f2', start)
    runtime = runtime[:start] + b"""    .byte $8f,$00,$00  ; Last received sequence
    .byte $8f,$10,$fa  ; Timer 0 target
    .byte $8f,$01,$f1  ; Enable timer 0
listen:
    .byte $e4,$fd      ; Read and clear timer counter
    .byte $f0,< (listen-(*+1))
    .byte $e4,$f4      ; Read sequence
    .byte $64,$00      ; CMP A,$00
    .byte $f0,< (listen-(*+1))
    .byte $c4,$00      ; Remember accepted sequence
""" + runtime[end:]
    runtime = runtime[:runtime.index(b'release:\n')] + runtime[runtime.index(b'    .byte $2f,< (listen-'):]
    if immediate:
        runtime = loop.replace_once(runtime, b'@silent:\n    jsr update', b'@silent:')
        runtime = loop.replace_once(runtime, b'    ldx $0c', b'    jsr update\n    ldx $0c')
    return {**inputs, 'runtime.inc': runtime}

TIMED = {
    'assembly-timed': 'b21f64b6a6ccee7a6a68732954dd724506b4a3f8e0eb68027bea6cdc4c64028c',
    'hybrid-timed': '9248a2a678ff16a31291701a5876e7bc7527eea08f643f4211c1973eebcf60ad',
}


def variants(files, listing):
    hybrid = loop.variant(files, listing)
    yield 'assembly', files
    yield 'hybrid', hybrid
    yield 'guard-only', dict(files, **{'runtime.inc': hybrid['runtime.inc']})
    yield 'physics-only', dict(hybrid, **{'runtime.inc': files['runtime.inc']})
    for name, inputs, count in [('assembly', files, 2), ('hybrid', hybrid, 1)]:
        deferred = queued(inputs, count)
        yield name + '-queued', deferred
        yield name + '-timed', timer(deferred)
        yield name + '-immediate', timer(deferred, immediate=True)
        yield name + '-music', {**inputs, 'game.s': suppress(inputs['game.s'], count)}
        yield name + '-effects', {**inputs, 'runtime.inc': suppress(inputs['runtime.inc'], 1)}


def assemble(inputs):
    with tempfile.TemporaryDirectory() as tmp:
        return sdk.compile_rom(Path(tmp), inputs)


# Approximate route steps, followed by the expected DSP pitch word.
NOTES = [(12, 402), (24, 804), (48, 1204), (72, 804), (84, 1012), (108, 451)]
EFFECTS = [(180, 190), (312, 1607), (392, 2025), (472, 2408), (576, 190),
           (677, 1607), (778, 1607), (879, 190), (980, 190), (1081, 190)]


def pitch(window):
    # One 16-sample BRR period, with 4096 pitch units per source sample.
    edges = [i for i in range(1, len(window)) if window[i-1] < 0 <= window[i]]
    if len(edges) < 4 or max(map(abs, window)) < 100:
        raise ValueError('Missing sound in pitch window')
    return round(65536 * (len(edges)-1) / (edges[-1]-edges[0]))


def verify_events(pcm):
    if len(pcm) % 4:
        raise ValueError('Incomplete stereo pair')
    samples = memoryview(pcm).cast('h')
    frames = sum(n for _, _, n in loop.route())
    events = []
    for tick, expected in NOTES + EFFECTS:
        start = round((tick+4) * (len(samples)//2) / frames)
        measured = [pitch(samples[2*start+ch:2*(start+2200)+ch:2]) for ch in (0, 1)]
        if any(abs(value-expected) > 2 for value in measured):
            raise ValueError(f'Unexpected pitch near step {tick}: {measured}')
        events.append(dict(step=tick, start=start, expected=expected, measured=measured))
    return events


def write_wave(path, run):
    trace, pcm = run
    with wave.open(str(path), 'wb') as output:
        output.setparams((2, 2, trace['rate'], 0, 'NONE', ''))
        output.writeframes(pcm)
    with wave.open(str(path), 'rb') as check:
        if (check.getframerate() != trace['rate'] or check.getnchannels() != 2
                or check.getsampwidth() != 2 or check.readframes(check.getnframes()) != pcm):
            raise ValueError('WAV read-back failed')
    return loop.sha(path.read_bytes())


def trial(both):
    tools = sdk.doctor()
    files = sdk.project_sources(sdk.TEMPLATES['orbit'])
    source = sdk.read_file(sdk.KIT / 'experiments/orbit-c/loop.c', 65536)
    pair, listing = loop.compile_pair(files, source)
    if (pair, listing) != loop.compile_pair(files, source):
        raise ValueError('Unstable comparison build')
    parent = sdk.KIT / 'artifacts' / loop.CANDIDATE / 'audio'
    if parent.resolve() != parent:
        raise ValueError('Redirected comparison folder')
    parent.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=parent))
    report = dict(command=sys.argv, toolchain=tools, listing=loop.sha(listing),
                  compiler=loop.sha(loop.COMPILER.read_bytes()),
                  sources={k: loop.sha(v) for k, v in {**files, 'loop.c': source}.items()},
                  drivers={k: loop.sha((sdk.KIT / 'tools' / k).read_bytes()) for k in
                           ('audio_trial.py', 'compare_loop.py', 'orbit_check.py', 'emulation.py', 'sdk.py')},
                  builds={}, comparisons={}, events={}, waves={})
    for name, inputs in variants(files, listing):
        rom, usage = assemble(inputs)
        if (rom, usage) != assemble(inputs):
            raise ValueError('Inconsistent sound trial builds')
        digest = sdk.inspect_rom(rom)['sha256']
        if name in pair and (rom != pair[name][0] or digest !=
                             {'assembly': loop.REFERENCE, 'hybrid': loop.CANDIDATE}[name]):
            raise ValueError('Unexpected reference build')
        if name in TIMED and TIMED[name] != digest:
            raise ValueError('Unreviewed timer build')
        report['builds'][name] = dict(sha256=digest, **usage)
        (out / (name + '.sfc')).write_bytes(rom)
    comparisons = [('assembly', 'hybrid'), ('assembly', 'guard-only'),
                   ('assembly', 'physics-only'), ('physics-only', 'hybrid'),
                   ('assembly-queued', 'hybrid-queued'), ('assembly-timed', 'hybrid-timed'),
                   ('assembly-immediate', 'hybrid-immediate'),
                   ('assembly-music', 'hybrid-music'), ('assembly-effects', 'hybrid-effects')]
    for core in (['bsnes', 'snes9x'] if both else ['bsnes']):
        def capture(name):
            path = out / (name + '.sfc')
            result = loop.playback(core, path, out / (core + '-' + name))
            if result[0]['rom_sha256'] != report['builds'][name]['sha256']:
                raise ValueError('Unexpected trial ROM')
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            names = report['builds'].keys()
            runs = dict(zip(names, pool.map(capture, names)))
        for trace, _ in runs.values():
            if any(trace[key] != runs['assembly'][0][key] for key in ('trace', 'video_sha256', 'rate')):
                raise ValueError('Video or sample rate changed in audio trial')
        report['comparisons'][core] = {}
        for a, b in comparisons:
            diff = loop.compare_audio(runs[a], runs[b])
            diff['left'] = dict(name=a, **diff.pop('assembly'))
            diff['right'] = dict(name=b, **diff.pop('hybrid'))
            report['comparisons'][core][a+' vs '+b] = diff
        if runs['assembly-timed'][1] != runs['hybrid-timed'][1]:
            raise ValueError(f'{core} timer audio differs in {out}')
        report['events'][core] = verify_events(runs['assembly-timed'][1])
        for name in ('assembly', 'hybrid', 'assembly-timed'):
            path = out / f'{core}-{name}.wav'
            report['waves'][path.name] = write_wave(path, runs[name])
    (out / 'trial.json').write_text(json.dumps(report, indent=2))
    print(out.relative_to(sdk.KIT))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='also test personal noncommercial Snes9x')
    trial(parser.parse_args().both)
