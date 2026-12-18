"""Verify the twelve controller lines against Pad Check's displayed colors."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory, mkdtemp

if __package__:
    from .emulation import Emulator, VIDEO_SIZE, cores, png
    from .replay import mask, parse_script, sha
    from .sdk import KIT, build, run
else:
    from emulation import Emulator, VIDEO_SIZE, cores, png
    from replay import mask, parse_script, sha
    from sdk import KIT, build, run

BASELINE = 'ca7890bacc836916f1992cad339f5b9397a7ce922176c2862f59fa059f2f718f'
# Independent of replay.BUTTONS. The ROM copies the upper 12 controller
# bits into CGRAM. Green's top bit also fills the low bit in RGB565.
COLORS = {
    'b': 0x0002, 'y': 0x0001, 'select': 0x0420, 'start': 0x0200,
    'up': 0x0100, 'down': 0x0080, 'left': 0x0040, 'right': 0x8000,
    'a': 0x4000, 'x': 0x2000, 'l': 0x1000, 'r': 0x0800,
}


PANEL = '12f20ba19ee421269d11fc61c7322a15d044f9bf7fc7a82b063f5da149551015'
LABELS = 'up down left right b y a x l r select start'.split()


def lamps(raw, buttons):
    if len(raw) < VIDEO_SIZE:
        raise ValueError("Missing panel frame")
    pixels = memoryview(raw)[:VIDEO_SIZE].cast('H')
    measured = {}
    for i, label in enumerate(LABELS + ['neutral']):
        x, y = 44 + 56*(i % 4), 60 + 48*(i // 4)
        lit = not buttons if label == 'neutral' else label in buttons
        expected = 0x07ff if lit else 0x39c7
        measured[label] = pixels[y*256 + x]
        if measured[label] != expected:
            raise ValueError(f"Unexpected {label} lamp for {buttons}: {measured[label]:04x}")
    return measured


def check(core, panel=False):
    expected = PANEL if panel else BASELINE
    built = build(KIT / ('experiments/pad-panel' if panel else 'experiments/pad-check'))
    rom = Path(built['artifact']).read_bytes()
    if sha(rom) != expected or built['sha256'] != expected:
        raise ValueError('Unexpected Pad Check ROM')
    root = KIT / 'artifacts' / expected / 'pads'
    if root.resolve() != root:
        raise ValueError('Redirected output')
    root.mkdir(parents=True, exist_ok=True)
    out = Path(mkdtemp(dir=root))
    built['artifact'] = 'pad.sfc'
    (out / 'pad.sfc').write_bytes(rom)
    binary = KIT / 'toolchains' / cores[core]
    report = dict(build=built, core=core, command=sys.argv,
                  revision=run(['git', 'rev-parse', 'HEAD'], binary.parent),
                  binaries={p.name: sha(p.read_bytes()) for p in (binary, KIT / 'build/core.dylib')},
                  trace=[])
    steps = [dict(label='idle', frames=60)]
    steps.extend(dict(label=b, frames=6, buttons=[b], different_from='idle') for b in COLORS)
    steps.extend([dict(label='chord', frames=6, buttons=['b', 'right', 'a', 'x', 'l', 'r'],
                       different_from='idle'), dict(label='release', frames=6, same_as='idle')])
    if panel:
        held = ['right', 'a', 'l', 'r']
        for i, label in enumerate(('four', 'three', 'two', 'one')):
            steps.append(dict(label=label, frames=6, buttons=held[i:], different_from='idle'))
        steps.append(dict(label='neutral', frames=6, same_as='idle'))
    script = json.dumps(dict(schema=1, steps=steps), indent=2).encode()
    (out / 'script.json').write_bytes(script)
    report['script_sha256'] = sha(script)
    machine = Emulator(core, rom)
    hashes = {}
    for step in parse_script(script):
        pad = mask(step)
        for _ in range(step['frames']):
            raw = machine.step(pad)
        buttons = step.get('buttons', [])
        if panel:
            result = dict(lamps=lamps(raw, buttons))
        else:
            color = sum(COLORS[b] for b in buttons)
            if raw[:VIDEO_SIZE] != color.to_bytes(2, 'little') * (VIDEO_SIZE // 2):
                raise ValueError(f"Unexpected {core} input at {step['label']}")
            result = dict(rgb565=color)
        image, _ = png(raw)
        hashes[step['label']] = sha(image)
        if ('same_as' in step and hashes[step['same_as']] != sha(image)
                or 'different_from' in step and hashes[step['different_from']] == sha(image)):
            raise ValueError('Unexpected pad image transition')
        path = out / (step['label'] + '.png')
        path.write_bytes(image)
        if path.read_bytes() != image:
            raise ValueError('Capture changed')
        report['trace'].append(dict(**step, pad=pad, **result, png_sha256=sha(image)))
    if (out / 'pad.sfc').read_bytes() != rom or (out / 'script.json').read_bytes() != script:
        raise ValueError('Archived inputs changed')
    (out / 'verification.json').write_text(json.dumps(report, indent=2))
    return dict(core=core, sha256=expected, captures=len(report['trace']), evidence=str(out))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('core', choices=cores, help='Snes9x is for personal noncommercial use')
    parser.add_argument('--panel', action='store_true', help='check labeled lamps')
    args = parser.parse_args()
    # Isolate relative companion lookups and keep native diagnostics off JSON stdout.
    with TemporaryDirectory() as cwd:
        os.chdir(cwd)
        with os.fdopen(os.dup(1), 'w') as output:
            os.dup2(2, 1)
            print(json.dumps(check(args.core, args.panel)), file=output)
