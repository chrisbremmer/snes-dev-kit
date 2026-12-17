"""Reef Run local emulator and regression driver. Run from repository root."""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

from cartridge import inspect_rom

from emulation import Emulator, cores, png

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('action', choices=('test','play'))
parser.add_argument('core', choices=cores, nargs='?', default='bsnes')
parser.add_argument('--rom', type=Path, default=Path('build/reef.sfc'),
                    help='trusted 32 KiB template build')
parser.add_argument('--stage', type=Path, help=argparse.SUPPRESS)
args = parser.parse_args()
name = args.core
core = Path('toolchains') / cores[name]
if args.rom.stat().st_size != 32768:
    parser.error('Expected a 32 KiB template build')
rom = args.rom.read_bytes()
info = inspect_rom(rom)
if info['size'] != 32768 or (args.action == 'test' and info['title'] != 'REEF RUN'):
    parser.error('Regression tests require the 32 KiB Reef Run example')
digest = info['sha256']
check = info['header']['checksum']
reset = info['header']['reset']

if args.action == 'play':
    from preview import Emulator
emulator = Emulator(name, rom)
rate = emulator.rate
step = emulator.step
print(name, rate, digest, flush=True)


def test():
    import tempfile
    if args.stage is not None:
        if (args.stage.parent != Path.cwd() / 'build' or args.stage.resolve() != args.stage
                or args.rom != args.stage / 'a.sfc'):
            parser.error('Invalid verification directory')
        out = args.stage / name
        out.mkdir()
    else:
        history = Path('artifacts') / digest / 'manual'
        if history.resolve() != Path.cwd() / history:
            parser.error('Refusing redirected evidence directory')
        history.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix=name+'-', dir=history))
        print('Manual run', out)
    (out/'reef.sfc').write_bytes(rom)
    trace = []
    pcm = bytearray()
    def run(label, mask, count):
        for _ in range(count):
            frame = step(mask)
            pcm.extend(frame[114688:])
        if not frame:
            raise RuntimeError("No progressive video")
        data, x = png(frame)
        (out / (label+'.png')).write_bytes(data)
        trace.append([label, mask, count, x, hashlib.sha256(data).hexdigest()])
        print(label, x)
        return x
    run('title',0,100)
    run('start',8,3)
    x = run('idle',0,20)
    y = run('right',128,20)
    z = run('stop',0,10)
    run('pause',8,3)
    paused = run('blocked',128,15)
    run('resume',8,3)
    run('first',128,60)
    run('second',80,32)
    run('turn',96,32)
    run('third',32,24)
    win = run('win',0,30)
    win_hash = trace[-1][-1]
    frozen = run('won',128,15)
    run('select',4,3)
    reset_x = run('reset',0,10)
    peak = max(map(abs,memoryview(pcm).cast('h')))
    import wave
    with wave.open(str(out/'game.wav'),'wb') as wav:
        wav.setparams((2,2,rate,0,'NONE',''))
        wav.writeframes(pcm)
    def command(*args):
        return subprocess.check_output(args,stderr=subprocess.STDOUT,text=True).strip()
    binaries = [core,Path('build/core.dylib'),Path('toolchains/cc65/bin/ca65'),
                Path('toolchains/cc65/bin/ld65')]
    report = dict(rom_sha256=digest, checksum=hex(check), reset=hex(reset),
                  command=sys.argv, platform=platform.platform(), python=platform.python_version(),
                  clang=command('clang','--version').splitlines()[0],
                  tools={p.name:command(str(p),'-V') for p in binaries[2:]},
                  revisions={d:command('git','-C','toolchains/'+d,'rev-parse','HEAD')
                             for d in ('cc65',cores[name].split('/')[0])},
                  sha256={p.name if p.parent == out else str(p):hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in binaries+[out/'game.wav']},
                  rate=rate,peak=peak,columns=['scene','pad','frames','red_x','png_sha256'],
                  trace=trace)
    report['passed'] = False
    (out/'trace.json').write_text(json.dumps(report,indent=2))
    print('PCM peak',peak)
    # Reviewed YOU WIN capture on the pinned Mac stack.
    if win_hash != 'edcce9ad3109ffdb8464e5307a107e4aae17716fd84d9cdd463e51f9dce8a827':
        raise RuntimeError("Review changed win.png before updating reference")
    if (x != 35 or y not in (73,75) or z != 75 or paused != z or
            win != 66 or win != frozen or reset_x != x or peak < 100):
        raise RuntimeError("Unexpected movement or audio")
    report['passed'] = True
    (out/'trace.json').write_text(json.dumps(report,indent=2))

if args.action == 'test':
    test()

if args.action == 'play':
    from preview import serve
    serve(emulator)
