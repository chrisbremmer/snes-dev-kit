"""Rehearse the source-only tests offline from a trusted Git index."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {
    'tools': {'.py', '.html', '.c', '.sh'},
    'tests': {'.py', '.js'},
    'examples': {'.py', '.s', '.inc', '.cfg', '.json', '.sh'},
    'experiments': {'.py', '.s', '.inc', '.cfg', '.c'},
}
EXTRA = {'.agents/skills/snes-starter/SKILL.md', 'plugin/plugin.json', 'plugin/dusk-playtest.json'}


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH='1'), timeout=15)


def snapshot(folder):
    manifest = hashlib.sha256()
    count = 0
    for entry in git('ls-files', '--stage', '-z').split(b'\0'):
        if not entry:
            continue
        meta, raw = entry.split(b'\t', 1)
        mode, oid, stage = meta.split()
        name = raw.decode('utf-8')
        path = Path(name)
        if name not in EXTRA and path.suffix not in SUFFIXES.get(path.parts[0], set()):
            continue
        if (path.is_absolute() or '..' in path.parts or '.git' in path.parts or
                mode not in (b'100644', b'100755') or stage != b'0'):
            raise ValueError(f'Expected regular indexed source at {name}')
        data = git('cat-file', 'blob', oid.decode('ascii'))
        if b'\0' in data:
            raise ValueError(f'Unexpected binary at {name}')
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output:
            output.write(data)
        if mode == b'100755':
            target.chmod(0o700)
        manifest.update(entry + b'\0')
        count += 1
    if not any((folder / 'tests').glob('test_*.py')):
        raise ValueError('No indexed Python tests')
    print(f'Indexed source files: {count}, manifest SHA-256: {manifest.hexdigest()}', flush=True)


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    node = shutil.which('node')
    if not node:
        raise SystemExit('Node is required for the simulated controller checks')
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        folder = root / 'source'
        snapshot(folder)
        env = dict(PATH=os.defpath, HOME=str(root), TMPDIR=str(root),
                   PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1')
        subprocess.run([sys.executable, '-B', '-s', '-m', 'unittest', 'discover', '-s', 'tests'],
                       cwd=folder, env=env, check=True, timeout=180)
        subprocess.run([str(Path(node).absolute()), 'tests/gamepad.js'],
                       cwd=folder, env=env, check=True, timeout=15)


if __name__ == '__main__':
    main()
