"""Keep offline bench rechecks independent of rebuilding or writing."""
from dataclasses import asdict
from pathlib import Path
import unittest
from unittest.mock import patch

from tools import bench
from tools.emulation import cores


class BenchTests(unittest.TestCase):
    def test_token_cannot_supply_a_path(self):
        with patch.object(bench, 'read_file') as read:
            for name in ('../bench-x', '/bench-x', 'bench-a/b', 'bench-', 'bench-a.x'):
                with self.assertRaises(ValueError):
                    bench.recheck(name + '.' + 'a'*64)
            read.assert_not_called()

    def test_pinned_runtime_across_both_games(self):
        def trace(core):
            return dict(core=core, core_revision=bench.readiness.PINS[core],
                        binary_sha256={'core.dylib': 'a'*64, Path(cores[core]).name: 'b'*64})

        binaries = {}
        for core in ('bsnes', 'snes9x'):
            bench.bind_runtime(trace(core), core, binaries)
            with self.assertRaises(ValueError):
                bench.bind_runtime(dict(trace(core), core_revision='0'*40), core, binaries)
            for filename in trace(core)['binary_sha256']:
                changed = trace(core)
                changed['binary_sha256'][filename] = 'c'*64
                with self.assertRaises(ValueError):
                    bench.bind_runtime(changed, core, binaries)

    def test_reference_requires_signal(self):
        for audio in (None, dict(peak=0), dict(peak=True), dict(peak=1, rate=0)):
            with self.assertRaises(ValueError):
                bench.sound(dict(audio=audio))

    def test_expected_faults_and_receipts(self):
        rows = []
        digest = bench.REEF
        for i, (fault, outcome) in enumerate(bench.restart_mock.EXPECTED.items()):
            key = str(i)*32
            review = bench.Review(key, 'mock-' + key, digest, f'games/SNES/{digest}.sfc')
            transfer, readback, writes = outcome
            receipt = bench.Receipt(review, transfer=transfer, readback=readback)
            rows.append(dict(simulation=True, fault=fault, inspection=asdict(receipt),
                             simulated_writes=writes, writer_exit=73 if i else 0))
        bench.simulations(rows, digest)
        for bad in (rows[:-1], [dict(rows[0], simulated_writes=True)] + rows[1:],
                    [dict(rows[0], writer_exit=False)] + rows[1:]):
            with self.assertRaises(ValueError):
                bench.simulations(bad, digest)
        with self.assertRaises(ValueError):
            bench.simulations(rows, bench.ORBIT)
        for field, value in [('received', 1), ('transfer', 'acknowledged'), ('boot', 'passed')]:
            with self.assertRaises(ValueError):
                bench.simulations(rows[:-1] + [dict(rows[-1], inspection={
                    **rows[-1]['inspection'], field: value})], digest)

    @unittest.skipUnless(all(path.is_file() for path in (
        bench.KIT / 'toolchains' / cores['bsnes'], bench.KIT / 'build/core.dylib',
        bench.sdk.CC65 / 'bin/ca65', bench.sdk.CC65 / 'bin/ld65')), 'Run tools/setup.sh')
    def test_pair_survives_restart_and_detects_drift(self):
        result = bench.prepare(False)
        token = result['token']
        game = result['games']['orbit']
        project = Path(game['project'])
        report = Path(game['report'])
        run = game['replay'][0]['run']
        replay = bench.KIT / 'artifacts' / game['sha256'] / 'replays' / run
        with patch.object(bench.subprocess, 'run', side_effect=AssertionError('no workers')):
            self.assertEqual(bench.recheck(token), result)
            for path in (project.parent / 'bench.json', project / 'playtest.json',
                         project / 'art.py', report, report.with_name('verification.json'),
                         replay / 'trace.json', replay / '01.png', Path(game['artifact'])):
                data = path.read_bytes()
                backup = path.with_suffix(".original")
                path.rename(backup)
                try:
                    path.write_bytes(data + b' ')
                    with self.subTest(path=path.name), self.assertRaises(ValueError):
                        bench.recheck(token)
                finally:
                    backup.replace(path)
            self.assertEqual(bench.recheck(token), result)
