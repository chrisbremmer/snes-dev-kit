"""Offline acceptance checks for the reviewed Reef Run reference build."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from mister_mock import BASELINE
from verify import ROOT, verify


def run(*args, payload=None):
    result = subprocess.run([sys.executable, *args], cwd=ROOT, input=payload,
                            stdout=subprocess.PIPE, text=True, timeout=100, check=True)
    return result.stdout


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

    messages = [
        {'id': 1, 'method': 'initialize', 'params': {
            'clientInfo': {'name': 'review', 'version': '1'}, 'capabilities': {},
            'protocolVersion': '2025-11-25'}},
        {'method': 'notifications/initialized'},
        {'id': 2, 'method': 'tools/list'},
        {'id': 3, 'method': 'tools/call', 'params': {'name': 'inspect_reef'}},
    ]
    payload = ''.join(json.dumps({'jsonrpc': '2.0', **m})+'\n' for m in messages)
    replies = [json.loads(line) for line in run('-B', 'tools/bridge.py', payload=payload).splitlines()]
    if ([r['id'] for r in replies] != [1, 2, 3]
            or [t['name'] for t in replies[1]['result']['tools']] != ['inspect_reef']
            or replies[2]['result']['structuredContent'] != built['inspection']):
        raise ValueError('Unexpected MCP response')
    mock = json.loads(run('tools/mister_mock.py', '--fault', 'lost-ack'))
    if (not mock['simulation'] or mock['review']['sha256'] != BASELINE
            or mock['simulated_writes'] != 1 or mock['inspection']['transfer'] != 'uncertain'
            or mock['inspection']['readback'] != 'match'):
        raise ValueError('Unexpected simulated recovery')
    print('Starter, emulator, MCP and simulated read-back agree:', BASELINE)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--both', action='store_true', help='also run personal noncommercial Snes9x')
    review(parser.parse_args().both)
