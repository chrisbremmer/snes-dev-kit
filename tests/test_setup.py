"""Run a copied setup script with disposable paths and offline tool substitutes."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/setup.sh'
FAKE = r'''#!/bin/sh
set -eu
echo "$0 $*" >> "$LOG"
case "${0##*/}" in
  git)
    if [ "$1" = init ]; then
      mkdir -p "$3/.git"
    elif [ "$3" = rev-parse ]; then
      case "${2##*/}" in
        cc65) echo 02647328e9d19ca765c3b209f619b0320335f2f0 ;;
        bsnes-mercury) echo 79d7f9de218b6ffa65a80bbdc5828532bc239232 ;;
        snes9x) echo af870e0e46e02c64818d02db221040cc06d4aafc ;;
        *) exit 1 ;;
      esac
    fi ;;
  clang)
    while [ "$1" != -o ]; do shift; done
    echo new > "$2"
    if [ "$REDIRECT" ]; then mkdir build/core.dylib; fi ;;
esac
'''


class SetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.log = self.root / 'calls'
        for name in ('git', 'clang', 'make'):
            tool = self.root / name
            tool.write_text(FAKE)
            tool.chmod(0o700)

    def kit(self):
        root = Path(tempfile.mkdtemp(prefix='test kit ', dir=self.root))
        (root / 'tools').mkdir()
        shutil.copyfile(SCRIPT, root / 'tools/setup.sh')
        return root

    def setup(self, kit, *args, redirect=''):
        env = dict(PATH=str(self.root) + os.pathsep + os.defpath, LOG=str(self.log),
                   REDIRECT=redirect)
        return subprocess.run(['/bin/sh', kit / 'tools/setup.sh', *args], cwd=self.root,
                              env=env, timeout=10, text=True, capture_output=True)

    def test_incremental_and_optional(self):
        kit = self.kit()
        self.setup(kit).check_returncode()
        self.assertFalse((kit / 'toolchains/snes9x').exists())
        host = kit / 'build/core.dylib'
        host.write_text('previous')
        self.setup(kit, '--both').check_returncode()
        self.assertEqual(host.read_text(), 'new\n')
        self.assertIn('snes9x/libretro', self.log.read_text())

    def test_redirects_rejected_before_tools(self):
        for path in ('build', 'build/core.dylib', 'toolchains', 'toolchains/cc65',
                     'toolchains/cc65/bin', 'toolchains/cc65/bin/ca65',
                     'toolchains/bsnes-mercury/.git', 'toolchains/bsnes-mercury/target-libretro',
                     'toolchains/snes9x', 'toolchains/snes9x/libretro'):
            with self.subTest(path=path):
                kit = self.kit()
                link = kit / path
                link.parent.mkdir(parents=True, exist_ok=True)
                link.symlink_to(self.root if path != 'build/core.dylib' else self.root / 'missing')
                result = self.setup(kit, '--both')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(path, result.stderr)
                self.assertFalse(self.log.exists())

    def test_bad_destination_before_and_during_compile(self):
        kit = self.kit()
        (kit / 'build/core.dylib').mkdir(parents=True)
        self.assertNotEqual(self.setup(kit).returncode, 0)
        self.assertFalse(self.log.exists())
        kit = self.kit()
        self.assertNotEqual(self.setup(kit, redirect='1').returncode, 0)
        self.assertEqual(list((kit / 'build/core.dylib').iterdir()), [])
