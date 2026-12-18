"""Exercise the experimental Orbit timer with 1,024 successive pitches."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

if __package__:
    from . import audio_trial as trial
else:
    import audio_trial as trial

loop, sdk = trial.loop, trial.sdk
COUNT = 1024
PITCHES = (1024, 2048, 1536, 3072)


def stage(files, competing):
    runtime = loop.replace_once(files['runtime.inc'], b'    stz $0e\n', b'''    stz $0e
    ldx #0
    stx $0f
''')
    # Independent counter, so a broken sequence increment cannot skip an expectation.
    runtime = loop.replace_once(runtime, b'    jsr update\n', f'''    jsr update
    ldx $0f
    cpx #{COUNT}
    bcs @over
    txa
    and #3
    asl
    tay
    inx
    stx $0f
    ldx #4096
    stx ${"0c" if competing else "11"}
    ldx stressTable,y
    stx $0c
@over:
'''.encode())
    table = '\n.segment "CODE"\nstressTable: .word ' + ','.join(map(str, PITCHES)) + '\n'
    return {**files, 'runtime.inc': runtime, 'game.s': files['game.s'] + table.encode()}


def verify(pcm):
    if len(pcm) % 4:
        raise ValueError('Incomplete stereo pair')
    samples = memoryview(pcm).cast('h')
    frames = len(samples) // 2
    steps = sum(n for _, _, n in loop.route())
    stride = frames / steps
    if not 532 <= stride <= 534:
        raise ValueError('Unexpected audio length')
    onset = next((i for i, x in enumerate(samples[::2]) if abs(x) > 100), None)
    if onset is None or not 1000 <= onset <= 1200:
        raise ValueError('Unexpected attack')
    measurements = []
    for index in range(COUNT):
        start = onset + round(index * stride) + 120
        pitches = [trial.pitch(samples[2*start+c:2*(start+288)+c:2]) for c in (0, 1)]
        expected = PITCHES[index % len(PITCHES)]
        if any(abs(p-expected) > 18 for p in pitches):
            raise ValueError(f'Unexpected pitch at command {index+1}: {pitches}')
        measurements.append(dict(command=index+1, start=start, expected=expected, pitches=pitches))
    return dict(onset=onset, measurements=measurements)


def stress(both):
    tools = sdk.doctor()
    files = sdk.project_sources(sdk.TEMPLATES['orbit'])
    source = sdk.read_file(sdk.KIT / 'experiments/orbit-c/loop.c', 65536)
    _, listing = loop.compile_pair(files, source)
    parent = sdk.KIT / 'artifacts' / loop.CANDIDATE / 'stress'
    if parent.resolve() != parent:
        raise ValueError('Redirected comparison directory')
    parent.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=parent))
    print(out.relative_to(sdk.KIT), flush=True)
    report = dict(command=sys.argv, toolchain=tools, compiler=loop.sha(loop.COMPILER.read_bytes()),
                  listing=loop.sha(listing), builds={}, results={},
                  sources={k: loop.sha(v) for k, v in {**files, 'loop.c': source}.items()},
                  drivers={k: loop.sha((sdk.KIT / 'tools' / k).read_bytes()) for k in
                           ('audio_stress.py', 'audio_trial.py', 'compare_loop.py', 'orbit_check.py',
                            'emulation.py', 'sdk.py')})
    variants = dict(trial.variants(files, listing))
    for key, expected in trial.TIMED.items():
        inputs = variants[key]
        if loop.sha(trial.assemble(inputs)[0]) != expected:
            raise ValueError('Unexpected timed reference')
        for competing in (False, True):
            name = key + ('-dual' if competing else '-single')
            staged = stage(inputs, competing)
            rom, usage = trial.assemble(staged)
            if (rom, usage) != trial.assemble(staged):
                raise ValueError('Unstable build')
            report['builds'][name] = dict(sha256=sdk.inspect_rom(rom)['sha256'], **usage)
            (out / (name + '.sfc')).write_bytes(rom)
    reference = out / 'reference.sfc'
    reference.write_bytes(trial.assemble(files)[0])
    if loop.sha(reference.read_bytes()) != loop.REFERENCE:
        raise ValueError('Unexpected original ROM')
    for core in (['snes9x', 'bsnes'] if both else ['bsnes']):
        baseline, _ = loop.playback(core, reference, out / (core + '-reference'))
        if baseline['rom_sha256'] != loop.REFERENCE or loop.sha(reference.read_bytes()) != loop.REFERENCE:
            raise ValueError('Changed stress reference')
        runs = {}
        checks = {}
        report['results'][core] = dict(reference=loop.REFERENCE, checks=checks)
        for name, build in report['builds'].items():
            trace, pcm = loop.playback(core, out / (name + '.sfc'), out / (core + '-' + name))
            if trace['rom_sha256'] != build['sha256']:
                raise ValueError('Unexpected stress ROM')
            if any(trace[k] != baseline[k] for k in ('video_sha256', 'trace', 'rate')):
                raise ValueError('Unexpected change to video or sample rate')
            checks[name] = verify(pcm)
            runs[name] = trace, pcm
        for key in trial.TIMED:
            if runs[key+'-single'][1] != runs[key+'-dual'][1]:
                raise ValueError('Competing writes affected PCM')
        report['results'][core]['comparison'] = loop.compare_audio(
            runs['assembly-timed-dual'], runs['hybrid-timed-dual'])
    (out / 'stress.json').write_text(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='include personal noncommercial Snes9x')
    stress(parser.parse_args().both)
