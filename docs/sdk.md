# Starter SDK

Use Python 3.9+ from a trusted checkout with the [local toolchain](../README.md) installed. This CLI works offline. For a disposable rehearsal from the repository root, run the following commands once. Choose a fresh directory outside the kit for an independent project and keep its Git history separate.

```sh
python3 tools/sdk.py doctor
python3 tools/sdk.py new build/swim
python3 tools/sdk.py build build/swim
python3 tools/sdk.py inspect build/swim/build/*.sfc
python3 tools/reef.py test bsnes --rom build/swim/build/*.sfc
python3 tools/preview.py build/swim/build/*.sfc
```

The final two commands exercise the untouched example and start its local interactive preview. Stop the preview with Ctrl-C. For changed games, use the preview and [custom controller scripts](replay.md). The Reef Run regression fixtures assume original gameplay.

For Orbit Drop, select the second template explicitly.

```sh
python3 tools/sdk.py new build/space --template orbit
python3 tools/sdk.py build build/space
python3 tools/preview.py build/space/build/*.sfc
```

On the first build there is one ROM. After edits, use the exact path from the build response's `artifact` field in place of the glob. Edit the sprites and tilemaps in `art.py`, audio in `sound.inc` and game logic and header title in `game.s`. The header title is a 21-byte space-padded ASCII field separate from the onscreen title. Keep the 32 KiB layout and checksum placeholders in this starter. Use [the inspector](cartridge.md) for supported ROM layouts.

- **doctor** checks the cc65 checkout revision, tracked changes and local tool version banners. It records binary SHA-256s for comparison. It checks only the assembly toolchain. A matching version banner cannot authenticate an executable.
- **new** creates one fresh directory under an existing parent. Choose `--template reef` (default) or `--template orbit`. It copies six source files including editable copies of [runtime.inc](runtime.md) and [graphics.py](assets.md) and adds ignore rules. No remote, Git repository, license grant or dependency download is created.
- **build** snapshots all six sources, or four for legacy games with neither shared file (1 MiB maximum each), compiles in two separate temporary directories, compares the images and linker usage and validates the result. Publication uses a same-filesystem hard link to a completed file under `PROJECT/build/<sha256>.sfc`. Existing content must match exactly. Earlier files remain available under their original hashes. A successful build indicates structural validation only. Emulator regression and hardware acceptance are separate.
- **inspect** reads one regular file and returns the structural report without executing project code.

Each command emits a JSON object with `schema: 1` and `ok`. Runtime errors return exit 1 and an `error` string. Argument syntax errors use argparse's stderr and exit 2. Build JSON includes the artifact digest, source hashes, tool versions, system, architecture and inspection. Store it privately with the exact invocation if retaining build provenance.

**Cartridge budget.** Build JSON includes a `linker` object from the ld65 segment map. `code_bytes` includes executable code, audio and graphics in CODE. `remaining_bytes` measures the unused gap before the 64-byte HEADER. For Reef Run these are 17,846 and 14,858 bytes respectively. Adding a final $FF to CODE consumes space even though the ROM still hashes identically because unused bytes also contain $FF. Save the build report with the source revision to preserve the correct budget. Only the two-segment starter layout is supported. The standalone inspector cannot infer this budget from the ROM alone.

**Trust boundary.** Build executes Python, assembly and linker inputs from a trusted project. It never takes a command from metadata or project build scripts. Each subprocess has a 30-second timeout. This is no sandbox. Use trusted local filesystems, tool binaries and parent directories. Symlinked source files and final project/build directories are rejected, but paths must remain stable and trusted during execution. Extra project files are omitted from the snapshot. Absolute includes, subprocess descendants, diagnostic output and memory consumption are not isolated. Keep build diagnostics private.
