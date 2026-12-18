"""Verify a private candidate on every requested core before publishing it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def source_hashes(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((root/'examples').glob('*'))
            if p.is_file() and p.suffix in ('.s', '.py', '.inc', '.cfg', '.sh')}


def check_media(folder, trace):
    hashes = {'game.wav': trace['sha256']['game.wav']}
    for label, _, _, _, expected in trace['trace']:
        if not label.isidentifier():
            raise ValueError('Invalid scene name')
        hashes[label+'.png'] = expected
    if len(hashes) != 17:
        raise ValueError('Incomplete capture set')
    for name, expected in hashes.items():
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Changed evidence: ' + name)


def verify(both=False, root=ROOT, run=subprocess.run):
    for directory in ('build', 'artifacts'):
        if (root / directory).is_symlink():
            raise ValueError('Refusing symlinked output directory')
    binaries = root / 'toolchains/cc65/bin'
    for tool in ('ca65', 'ld65'):
        path = binaries / tool
        if path.is_symlink() or not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError('Missing local toolchain. Run tools/setup.sh')
    sources = source_hashes(root)
    build = root / 'build'
    build.mkdir(exist_ok=True)
    env = dict(os.environ, PATH=str(binaries) + os.pathsep + os.environ['PATH'])
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        staged = Path(tmp)
        candidate = staged / 'a.sfc'
        for path in [candidate, staged / 'b.sfc']:
            run(['examples/build.sh', str(path)], cwd=root, env=env, check=True, timeout=30)
        data = candidate.read_bytes()
        if data != (staged / 'b.sfc').read_bytes():
            raise ValueError('Independent builds differ')
        digest = hashlib.sha256(data).hexdigest()
        cores = ['bsnes', 'snes9x'] if both else ['bsnes']
        for core in cores:
            run([sys.executable, 'tools/reef.py', 'test', core, '--rom', str(candidate), '--stage', tmp],
                cwd=root, env=env, check=True, timeout=60)
            trace = json.loads((staged / core / 'trace.json').read_text())
            if (trace.get('passed') is not True or trace.get('core') != core
                    or trace['rom_sha256'] != digest
                    or candidate.read_bytes() != data
                    or not (staged / core / 'reef.sfc').is_file()
                    or (staged / core / 'reef.sfc').read_bytes() != data):
                raise ValueError('Candidate and evidence differ')
            check_media(staged / core, trace)
        if sources != source_hashes(root):
            raise ValueError('Source changed during verification')
        history = root / 'artifacts' / digest / 'runs'
        if history.resolve() != history:
            raise ValueError('Refusing redirected history')
        history.mkdir(parents=True, exist_ok=True)
        evidence = history / staged.name
        (staged / 'b.sfc').unlink()
        # Keep the verification archive independent of the editable play copy.
        (staged / 'reef.sfc').write_bytes(data)
        (staged / 'verification.json').write_text(json.dumps({
            'rom_sha256': digest, 'cores': cores, 'invocation': sys.argv,
            'repeat_command': 'tools/check.sh' + (' --both' if both else ''),
            'build': 'examples/build.sh OUTPUT.sfc', 'build_count': 2,
            'sources': sources,
        }, indent=2))
        staged.rename(evidence)
        os.replace(evidence / 'a.sfc', build / 'reef.sfc')
        print('Verified', digest, 'evidence', evidence.relative_to(root))
        return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true')
    verify(parser.parse_args().both)
