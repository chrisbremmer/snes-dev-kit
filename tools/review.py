"""Offline acceptance checks for both reviewed reference builds."""
import argparse
import hashlib
import os
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from mister_mock import BASELINE
from verify import ROOT, verify
from orbit_check import ROUTE
from pad_check import BASELINE as PAD_ROM, PANEL
from save_check import BASELINE as SAVE_ROM


def run(*args, payload=None):
    result = subprocess.run([sys.executable, *args], cwd=ROOT, input=payload,
                            stdout=subprocess.PIPE, text=True, timeout=100, check=True)
    return result.stdout


def orbit_review(both):
    """Require generated source, byte inspection and game-specific playback to agree."""
    with tempfile.TemporaryDirectory() as tmp:
        project = str(Path(tmp) / 'orbit game')
        run('tools/sdk.py', 'new', project, '--template', 'orbit')
        built = json.loads(run('tools/sdk.py', 'build', project))
        inspection = json.loads(run('tools/sdk.py', 'inspect', built['artifact']))
        rom = Path(built['artifact']).read_bytes()
    digest = hashlib.sha256(rom).hexdigest()
    if (digest != built['sha256'] or digest != inspection['sha256']
            or digest != '7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe'
            or inspection['title'] != 'ORBIT DROP'):
        raise ValueError('Orbit source build and inspection disagree')
    build = ROOT / 'build'
    history = ROOT / 'artifacts' / digest / 'runs'
    if build.resolve() != build or history.resolve() != history:
        raise ValueError('Refusing redirected output')
    history.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=history))
    candidate = out / 'orbit.sfc'
    candidate.write_bytes(rom)
    built.update(artifact=candidate.name, passed=False, cores=['bsnes', 'snes9x'] if both else ['bsnes'],
                 invocation=sys.argv)
    manifest = out / 'verification.json'
    manifest.write_text(json.dumps(built, indent=2))
    for core in built['cores']:
        folder = out / core
        run('tools/orbit_check.py', core, str(candidate), str(folder))
        report = json.loads((folder/'trace.json').read_text())
        if (report['passed'] is not True or report['rom_sha256'] != digest
                or report['core'] != core or (folder/'orbit.sfc').read_bytes() != rom
                or [(r['scene'], r['pad'], r['frames']) for r in report['trace']] != ROUTE):
            raise ValueError('Inconsistent Orbit Drop evidence')
        for row in report['trace']:
            image = (folder/(row['scene']+'.png')).read_bytes()
            if hashlib.sha256(image).hexdigest() != row['png_sha256']:
                raise ValueError('Capture digest mismatch')
    if candidate.read_bytes() != rom:
        raise ValueError('Archived Orbit Drop image changed')
    built['passed'] = True
    manifest.write_text(json.dumps(built, indent=2))
    with tempfile.TemporaryDirectory(dir=build) as stage:
        play = Path(stage)/'orbit.sfc'
        play.write_bytes(rom)
        os.replace(play, build/'orbit.sfc')
    print('Orbit Drop verified', digest, 'evidence', out.relative_to(ROOT))
    return built


def review(both):
    run('tools/sdk.py', 'doctor')
    run('-m', 'unittest', 'discover', '-s', 'tests')
    subprocess.run(['node', 'tests/gamepad.js'], cwd=ROOT, timeout=15, check=True)
    with tempfile.TemporaryDirectory() as tmp:
        project = str(Path(tmp) / 'first game')
        run('tools/sdk.py', 'new', project)
        built = json.loads(run('tools/sdk.py', 'build', project))
        inspection = json.loads(run('tools/sdk.py', 'inspect', built['artifact']))
        if built['sha256'] != BASELINE or inspection['sha256'] != BASELINE:
            raise ValueError('Starter drifted from the reviewed game')
        evidence = verify(both)
        if (evidence/'reef.sfc').read_bytes() != Path(built['artifact']).read_bytes():
            raise ValueError('Starter and emulated images differ')

    orbit = orbit_review(both)
    assets = json.loads(run('tools/asset_check.py'))
    if (assets['ok'] is not True or assets['starters']['reef']['sha256'] != BASELINE
            or assets['starters']['orbit']['sha256'] != orbit['sha256']):
        raise ValueError('Asset audit and emulator ROMs differ')
    for name, game in [("reef", built), ("orbit", orbit)]:
        result = json.loads(run("tools/replay.py", f"build/{name}.sfc", "examples/pause.json"))
        if (result["ok"] is not True or result["assertions"] != 3
                or result["rom_sha256"] != game["sha256"]):
            raise ValueError(f"Unexpected pause replay for {name}")
    messages = [
        {'id': 1, 'method': 'initialize', 'params': {
            'clientInfo': {'name': 'review', 'version': '1'}, 'capabilities': {},
            'protocolVersion': '2025-11-25'}},
        {'method': 'notifications/initialized'},
        {'id': 2, 'method': 'tools/list'},
        {'id': 3, 'method': 'tools/call', 'params': {'name': 'inspect_reef'}},
        {'id': 4, 'method': 'tools/call', 'params': {'name': 'inspect_orbit'}},
        {'id': 5, 'method': 'tools/call', 'params': {'name': 'list_starters'}},
    ]
    payload = ''.join(json.dumps({'jsonrpc': '2.0', **m})+'\n' for m in messages)
    replies = [json.loads(line) for line in run('-B', 'tools/bridge.py', payload=payload).splitlines()]
    if ([r['id'] for r in replies] != [1, 2, 3, 4, 5]
            or sorted(t['name'] for t in replies[1]['result']['tools'])
               != ['inspect_orbit', 'inspect_reef', 'list_starters']
            or replies[3]['result']['structuredContent'] != orbit['inspection']
            or replies[4]['result']['structuredContent']['starters'] != [
                {'id': key, 'title': report['inspection']['title'], 'inspect': 'inspect_' + key}
                for key, report in [('reef', built), ('orbit', orbit)]]
            or replies[2]['result']['structuredContent'] != built['inspection']):
        raise ValueError('Unexpected MCP response')
    for core in (['bsnes', 'snes9x'] if both else ['bsnes']):
        pad = json.loads(run('tools/pad_check.py', core))
        if pad['sha256'] != PAD_ROM or pad['core'] != core or pad['captures'] != 15:
            raise ValueError('Unexpected controller evidence')
        print('Pad Check verified:', pad['evidence'])
        panel = json.loads(run('tools/pad_check.py', core, '--panel'))
        if panel['sha256'] != PANEL or panel['core'] != core or panel['captures'] != 20:
            raise ValueError('Unexpected panel evidence')
        print('Pad Panel verified:', panel['evidence'])
    saves = json.loads(run('tools/save_check.py', *(['--both'] if both else [])))
    if (saves['sha256'] != SAVE_ROM or saves['boots'] != (8 if both else 4)
            or saves['cores'] != (['bsnes', 'snes9x'] if both else ['bsnes'])):
        raise ValueError('Unexpected SRAM exercise')
    print('Save Counter verified:', saves['evidence'])
    mock = json.loads(run('tools/mister_mock.py', '--fault', 'lost-ack'))
    if (not mock['simulation'] or mock['review']['sha256'] != BASELINE
            or mock['simulated_writes'] != 1 or mock['inspection']['transfer'] != 'uncertain'
            or mock['inspection']['readback'] != 'match'):
        raise ValueError('Unexpected simulated recovery')
    restart = json.loads(run('tools/restart_mock.py', '--fault', 'lost-ack'))
    if (restart['simulation'] is not True or restart['writer_exit'] != 73
            or restart['inspection']['review']['sha256'] != BASELINE
            or restart['simulated_writes'] != 1 or restart['inspection']['transfer'] != 'uncertain'
            or restart['inspection']['readback'] != 'match'):
        raise ValueError('Unexpected simulated restart')
    print('Reef Run starter, emulator, MCP and simulated read-back agree:', BASELINE)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='also run personal noncommercial Snes9x')
    review(parser.parse_args().both)
