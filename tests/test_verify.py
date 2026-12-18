import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

from tools.verify import verify


class CandidateTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        binaries = self.root / 'toolchains/cc65/bin'
        binaries.mkdir(parents=True)
        for tool in ('ca65', 'ld65'):
            (binaries/tool).touch(mode=0o700)
        self.live = self.root / 'build/reef.sfc'
        self.live.parent.mkdir()
        self.live.write_bytes(b'known good')
        self.fault = None

    def simulate(self, cmd, **options):
        self.assertTrue(options['check'])
        self.assertLessEqual(options['timeout'], 60)
        if cmd[0] == 'examples/build.sh':
            path = Path(cmd[1])
            path.write_bytes(b'bad' if self.fault == path.name else b'new')
            return
        core = cmd[3]
        if self.fault == core:
            raise subprocess.TimeoutExpired(cmd, 60)
        out = Path(cmd[-1]) / core
        out.mkdir()
        data = Path(cmd[5]).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if self.fault != 'missing':
            (out/'reef.sfc').write_bytes(b'bad' if self.fault == 'copy' else data)
        scenes = ['scene'+str(i) for i in range(16)]
        for scene in scenes:
            (out/(scene+'.png')).write_bytes(data)
        (out/'game.wav').write_bytes(b'bad' if self.fault == 'audio' else data)
        if self.fault == 'source':
            (self.root/'examples').mkdir(exist_ok=True)
            (self.root/'examples/game.s').write_text('changed')
        (out/'trace.json').write_text(json.dumps({
            'core': 'bsnes' if self.fault == 'same-core' else core,
            'sha256': {'game.wav': sha},
            'trace': [[scene, 0, 1, 0, sha] for scene in scenes],
            'passed': self.fault != 'fail',
            'rom_sha256': 'wrong' if self.fault == 'digest' else sha,
        }))

    def test_failed_candidate_never_replaces_live_rom(self):
        for self.fault in ('b.sfc', 'bsnes', 'snes9x', 'fail', 'digest', 'audio', 'source', 'missing', 'copy', 'same-core'):
            with self.subTest(fault=self.fault):
                with self.assertRaises((ValueError, subprocess.TimeoutExpired)):
                    verify(True, self.root, self.simulate)
                self.assertEqual(self.live.read_bytes(), b'known good')
                self.assertEqual(list(self.live.parent.iterdir()), [self.live])

    def test_redirected_output_and_missing_tools(self):
        redirect = self.root/'artifacts'
        redirect.symlink_to(self.live.parent)
        with self.assertRaisesRegex(ValueError, 'symlinked'):
            verify(False, self.root, self.simulate)
        redirect.unlink()
        (self.root/'toolchains/cc65/bin/ca65').unlink()
        with self.assertRaisesRegex(ValueError, 'toolchain'):
            verify(False, self.root, self.simulate)

        (self.root/'toolchains/cc65/bin/ca65').mkdir()
        with self.assertRaisesRegex(ValueError, 'toolchain'):
            verify(False, self.root, self.simulate)

    def test_repeated_success_retains_independent_history(self):
        first = verify(True, self.root, self.simulate)
        second = verify(True, self.root, self.simulate)
        self.assertNotEqual(first, second)
        self.assertEqual(self.live.read_bytes(), b'new')
        self.live.write_bytes(b'edited')
        for archive in (first, second):
            self.assertEqual((archive/'reef.sfc').read_bytes(), b'new')
            self.assertTrue((archive/'snes9x/trace.json').is_file())
