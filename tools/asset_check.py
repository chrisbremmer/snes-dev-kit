"""Audit linked graphics and sound data in both trusted starter layouts."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

if __package__:
    from . import sdk
else:
    import sdk

MAPS = {
    'reef': ('sea', 'title', 'play', 'pause', 'win'),
    'orbit': ('space', 'title', 'play', 'pause', 'win', 'loss'),
}
LABELS = 'program wave programEnd music chime song palette background maps objects endobj STEP_FRAMES'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def graphics(palette, tiles, screens, objects):
    if len(palette) != 32 or any(b & 0x80 for b in palette[1::2]):
        raise ValueError('Expected 16 BGR555 colors')
    if not 32 <= len(tiles) <= 8192 or len(tiles) % 32 or tiles[:32] != bytes(32):
        raise ValueError('Expected 1–256 whole background tiles with blank tile zero')
    if len(objects) != 1024:
        raise ValueError('Expected a 32-tile object sheet')
    if not 1 <= len(screens) <= 12:
        raise ValueError('Screen maps must fit below the object tiles')
    used = set()
    for name, data in screens.items():
        if len(data) != 2048 or any(data[28*64:]):
            raise ValueError(f'{name}: expected a 32x32 screen with four blank rows')
        indices = struct.unpack('<1024H', data)
        if max(indices) >= len(tiles)//32:
            raise ValueError(f'{name}: missing background tile or unsupported attributes')
        used.update(indices)
    return dict(colors=16, background_tiles=len(tiles)//32, referenced_tiles=len(used),
                free_tile_slots=256-len(tiles)//32, map_count=len(screens),
                free_map_slots=12-len(screens), object_tiles=32,
                vram_bytes=len(tiles)+len(screens)*2048+len(objects))


def audio(program, wave_offset, music, chime, tempo):
    if not 4 < wave_offset < len(program) < 254:
        raise ValueError('Invalid SPC upload length or wave offset')
    if program[:4] != struct.pack('<H', 0x200+wave_offset)*2:
        raise ValueError('Sample directory must start and loop at the wave')
    wave = program[wave_offset:]
    if len(wave) != 9 or wave[0] & 15 != 3 or wave[0] >> 4 > 12:
        raise ValueError('Expected one looping filter-zero BRR block')
    if len(music) != 64 or len(chime) != 6 or not 1 <= tempo <= 255:
        raise ValueError('Invalid starter score length or tempo')
    pitches = struct.unpack('<35H', music+chime)
    if max(pitches) > 0x3fff or not all(pitches[32:]) or not any(pitches[:32]):
        raise ValueError('Expected 14-bit pitches, audible score entries and three chime notes')
    return dict(upload_bytes=len(program), upload_remaining=253-len(program),
                brr_bytes=len(wave), score_bytes=len(music+chime),
                step_frames=tempo, rests=pitches[:32].count(0), highest_pitch=max(pitches))


def audit(name):
    files = sdk.project_sources(sdk.TEMPLATES[name])
    probe = dict(files)
    probe['game.s'] += ('\n.export ' + LABELS.replace(' ', ',') + '\n').encode()
    with TemporaryDirectory() as a, TemporaryDirectory() as b:
        work = Path(b)
        rom, usage = sdk.compile_rom(Path(a), files)
        if (rom, usage) != sdk.compile_rom(work, probe):
            raise ValueError('Exporting diagnostic labels changed the build')
        sdk.run([sdk.CC65/'bin/ld65', '-C', 'lorom.cfg', '-Ln', 'labels',
                 '-o', 'probe.bin', 'game.o'], work)
        if sdk.read_file(work/'probe.bin', 32768) != sdk.read_file(work/'game.bin', 32768):
            raise ValueError('Label link changed the image')
        addresses = {}
        for line in sdk.read_file(work/'labels', 65536).decode().splitlines():
            kind, address, label = line.split()
            if kind == 'al' and label.startswith('.'):
                addresses[label[1:]] = int(address, 16)
        if not set(LABELS.split()) <= addresses.keys():
            raise ValueError('Missing diagnostic label')
        assets = {part: sdk.read_file(work/part, 8192) for part in ('pal', 'bg', *MAPS[name], 'obj')}

    def region(start, end):
        left, right = addresses[start]-0x8000, addresses[end]-0x8000
        if not 0 <= left < right <= usage['code_bytes']:
            raise ValueError(f'Invalid linked range at {start}')
        return rom[left:right]

    screens = {key: assets[key] for key in MAPS[name]}
    for start, end, data in [('palette', 'background', assets['pal']),
                             ('background', 'maps', assets['bg']),
                             ('maps', 'objects', b''.join(screens.values())),
                             ('objects', 'endobj', assets['obj'])]:
        if region(start, end) != data:
            raise ValueError(f'Linked {start} differs from generated assets')
    sound = audio(region('program', 'programEnd'), addresses['wave']-addresses['program'],
                  region('music', 'chime'), region('chime', 'song'), addresses['STEP_FRAMES'])
    return dict(sha256=sdk.inspect_rom(rom)['sha256'], linker=usage, audio=sound,
                graphics=graphics(assets['pal'], assets['bg'], screens, assets['obj']),
                asset_sha256={k: digest(v) for k, v in assets.items()},
                source_sha256={k: digest(v) for k, v in files.items()})


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        print(json.dumps(dict(ok=True, toolchain=sdk.doctor(),
                              starters={name: audit(name) for name in MAPS})))
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps(dict(ok=False, error=str(exc))))
        raise SystemExit(1)
