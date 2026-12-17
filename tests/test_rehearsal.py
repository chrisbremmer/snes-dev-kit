"""End-to-end rehearsal without real targets, live sessions or personal saves."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import rehearsal, sdk
from tools.emulation import cores


class ReportTests(unittest.TestCase):
    def test_escaped_rom_header(self):
        report = dict(title='</title><script>', sha256='a'*64, assertions=1,
                      sources_match=True, default_script_matches=True, runs=[], simulations=[])
        page = rehearsal.page(report, [], {})
        self.assertNotIn('<script>', page)
        self.assertIn('&lt;script&gt;', page)
        self.assertIn("default-src 'none'", page)

    def test_missing_pass(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / 'new'
            sdk.new_project(p, 'reef')
            with self.assertRaisesRegex(ValueError, 'test'):
                rehearsal.rehearse(p)


@unittest.skipUnless(all(p.is_file() for p in (
    sdk.KIT / 'toolchains' / cores['bsnes'], sdk.KIT / 'build/core.dylib',
    sdk.CC65 / 'bin/ca65', sdk.CC65 / 'bin/ld65')), 'Run tools/setup.sh')
class RehearsalTests(unittest.TestCase):
    def test_selected_rom_and_failure_guards(self):
        with TemporaryDirectory() as tmp:
            project = Path(tmp) / 'example'
            sdk.new_project(project, 'reef')

            def cli(command):
                result = subprocess.run([sys.executable, sdk.KIT/'tools/sdk.py', command, project],
                                        cwd=tmp, capture_output=True, timeout=80)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return json.loads(result.stdout)

            built = cli('test')
            pointer = project / 'build/last-tested.json'
            previous = pointer.read_bytes()
            (project/'art.py').write_text("raise ValueError('never execute')")
            (project/'playtest.json').write_text("invalid")
            result = cli('rehearse')
            self.assertEqual(pointer.read_bytes(), previous)
            self.assertEqual(result['sha256'], built['sha256'])
            self.assertFalse(result['sources_match'])
            self.assertFalse(result['default_script_matches'])
            self.assertEqual(result['hardware'], 'untested')
            self.assertEqual(result['runs'][0]['differences'], [])
            self.assertEqual([(r['fault'], r['simulated_writes'], r['inspection']['readback'])
                              for r in result['simulations']],
                             [('none', 1, 'match'), ('before', 0, 'missing'),
                              ('partial', 1, 'mismatch'), ('lost-ack', 1, 'match')])
            for row in result['simulations']:
                self.assertEqual(row['inspection']['review']['sha256'], built['sha256'])
                self.assertEqual(row['inspection']['boot'], 'untested')
            path = Path(result['report'])
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), result['html_sha256'])
            self.assertEqual(path.read_text().count('data:image/png;base64,'), 5)
            self.assertNotIn(tmp, path.read_text())
            self.assertNotIn('<script', path.read_text())
            self.assertIn('archived test', path.read_text())
            with patch.object(rehearsal.restart_mock, 'exercise') as transfer:
                frame = Path(built['replay']['evidence'])/'01.png'
                self.addCleanup(frame.write_bytes, frame.read_bytes())
                frame.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'checkpoint'):
                    rehearsal.rehearse(project)
                transfer.assert_not_called()
