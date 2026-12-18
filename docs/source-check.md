# Source-only review

Run this quick local check before the [native emulator review](../README.md). Use a trusted full Git checkout with Python 3.9 or newer and Node on the path.

```sh
git status --short
python3 -B tools/check_source.py
```

The [runner](../tools/check_source.py) reads **the Git index**, including staged changes. Unstaged and untracked files do not enter the copy. The launcher itself runs from the checkout. For reproducible results use a clean checkout and record the commit, printed source manifest digest, Python and Node versions, and test counts. The digest covers selected Git index entries including modes, names and object IDs.

The runner creates a temporary tree containing the selected source files from tools, tests, examples and experiments plus the starter skill, plugin manifest and sample script. It checks file modes and rejects binary content containing NUL bytes. It reads Git blobs directly without copying repository metadata, toolchains, native binaries, build folders, saves, screenshots or replay evidence.

The Python suite runs with a temporary home and temporary storage. Existing skip conditions exclude tests that require assembled ROMs, compiled cores or the optional C compiler. The simulated browser checks then run with Node. The runner returns nonzero for a failed command or timeout. No CI workflow, package installation or remote service is required.

On the local Mac, source manifest `41ee0efebedee8a03bafa24570efef8069ec5b0ed975b6ec05e1ab304c1b46fc` selected 107 files and discovered 193 Python tests. Of those, 170 passed and 23 skipped. The simulated gamepad checks passed. Any verification paths printed by temporary fixtures disappear at exit. Counts evolve as tests are added.

The copy isolates inputs from developer build products. It does not sandbox code or enforce network isolation. Run trusted source only. Passing this check cannot establish emulator behavior, host compatibility on other operating systems or physical hardware support.
