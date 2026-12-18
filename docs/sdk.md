# Starter SDK

Use Python 3.9+ from a trusted checkout with the [local toolchain](../README.md) installed. This CLI works offline. For a disposable rehearsal from the repository root, run the following commands once. Choose a fresh directory outside the kit for an independent project and keep its Git history separate.

```sh
python3 tools/sdk.py doctor --play
python3 tools/sdk.py new build/swim
python3 tools/sdk.py play build/swim --check
```

Open the private `url` from the JSON response in a browser. Keep the entire play response private because the URL includes a live session token. Ctrl-C stops that preview. Relaunch after a worker failure, 15 minutes without a successful frame request or four hours of total session time. A visible page normally keeps sending neutral frames while the player is idle. Each launch starts the game from boot. Rebuild and relaunch after edits.

For Orbit Drop, select the second template explicitly. Use `test` for a noninteractive run or `play` for a quick build and preview.

```sh
python3 tools/sdk.py new build/space --template orbit
python3 tools/sdk.py test build/space
python3 tools/sdk.py play build/space
```

For older projects without a test, use `python3 tools/sdk.py test PROJECT --script examples/pause.json` from the kit root. Both commands accept `--script PATH` relative to the invoking directory. Supplying a script always enables testing. To make it the default, save your adapted script as `playtest.json` in the project root.

Edit the sprites and tilemaps in `art.py`, audio in `sound.inc` and game logic and header title in `game.s`. The header title is a 21-byte space-padded ASCII field separate from the onscreen title. Keep the 32 KiB layout and checksum placeholders in this starter. Use [the inspector](cartridge.md) for supported ROM layouts.

- **doctor** checks the cc65 checkout revision, tracked changes and local tool version banners. It records binary SHA-256s for comparison. Add `--play` to check the pinned bsnes source, arm64 exports of the core and host, and preview template after the assembly check. This only inspects files and symbols. It never installs or boots the emulator. Emulator startup checks the selected core's pinned checkout and tracked changes before loading local libraries. A matching version banner or revision cannot authenticate an executable. Keep ignored build products and parent directories trusted. Missing video frames stop the preview worker. Rebuild the host after changes to `tools/core.c` to enable its callback checks.
- **new** creates one fresh directory under an existing parent. Choose `--template reef` (default) or `--template orbit`. It copies six source files including editable copies of [runtime.inc](runtime.md) and [graphics.py](assets.md) and adds ignore rules and an editable copy of [the sample controller script](../examples/pause.json). No remote, Git repository, license grant or dependency download is created.
- **build** snapshots all six sources, or four for legacy games with neither shared file (1 MiB maximum each), compiles in two separate temporary directories, compares the images and linker usage and validates the result. Publication uses a same-filesystem hard link to a completed file under `PROJECT/build/<sha256>.sfc`. Existing content must match exactly. Earlier files remain available under their original hashes. A successful build indicates structural validation only. Emulator regression and hardware acceptance are separate.
- **test** builds the project and runs its [controller script](replay.md) in bsnes. It requires at least one visual assertion. The result includes the build report and a `replay` object. Look in `replay.evidence` for the archived ROM, script, screenshots and trace with build provenance. The script has its own digest and does not affect ROM bytes.
- **play** builds and starts the local preview. With `--check` or `--script`, a child process builds and tests first with a 120-second timeout. The parent verifies the artifact hash again before passing the loaded bytes to a fresh emulator. A failed check prevents server startup. Without either option, play skips the replay. For an existing ROM without rebuilding, use `python3 tools/preview.py "ARTIFACT"`.
- **rehearse** validates the last passing test, replays the selected ROM and checks four mock transfer outcomes. The [offline report](rehearsal.md) contains every checkpoint.
- **inspect** reads one regular file and returns the structural report without executing project code.

Each command emits a JSON object with `schema: 1` and `ok`. Runtime errors return exit 1 and an `error` string. Argument syntax errors use argparse's stderr and exit 2. Build JSON includes the artifact digest, source hashes, tool versions, system, architecture and inspection. Store it privately with the exact invocation if retaining build provenance.

**Cartridge budget.** Build JSON includes a `linker` object from the ld65 segment map. `code_bytes` includes executable code, audio and graphics in CODE. `remaining_bytes` measures the unused gap before the 64-byte HEADER. For Reef Run these are 17,846 and 14,858 bytes respectively. Adding a final $FF to CODE consumes space even though the ROM still hashes identically because unused bytes also contain $FF. Save the build report with the source revision to preserve the correct budget. Only the two-segment starter layout is supported. The standalone inspector cannot infer this budget from the ROM alone.

**Trust boundary.** Build executes Python, assembly and linker inputs from a trusted project. It never takes a command from metadata or project build scripts. Each subprocess has a 30-second timeout. This is no sandbox. Use trusted local filesystems, tool binaries and parent directories. Symlinked source files and final project/build directories are rejected, but paths must remain stable and trusted during execution. Extra project files are omitted from the snapshot. Absolute includes, subprocess descendants, diagnostic output and memory consumption are not isolated. Keep build diagnostics private.

## Select among projects

Use `projects DIR [DIR ...]` with up to 16 explicit game folders. Add `--id UUID` to inspect a listed game. The [selection guide](bridge.md#connect-selected-games-to-codex) covers output fields and the matching MCP tools. Use status for full local paths.

## Return to a game

```sh
python3 tools/sdk.py status ../my-game
python3 tools/sdk.py reopen ../my-game
```

New projects have a data-only `snes.json` file. Keep the generated UUID through title and directory changes. Edit the title, objective and controls for your game. These are displayed in new project previews. The ROM header and in-game text remain separate. Schema 1 allows exactly the generated fields, up to 80 printable characters for the title and 256 each for controls and objective. Keep the UTF-8 file within 4 KiB. Treat metadata as data only.

**Status** works before the first build. A null `last_tested` means there is no local selection. After a passing SDK test, check `sources_match` and `default_script_matches` separately. An external script can pass even when the project's default test differs. Missing or unreadable inputs count as a mismatch. Neither a new display title nor a directory rename changes the source hashes.

**Reopen** starts a private preview from reset using the last passing ROM, even if the current source cannot compile. The page labels the previous build and shows its ROM title. It does not restore a running session. Keep the response private just as with play.

**Retention** depends on the ignored project build directory and the kit's private replay archive. A passing SDK test or checked play updates `build/last-tested.json` after verification. Failure, direct replay, ordinary build and unchecked play leave it alone. The preview can still fail to open after a successful test. Missing or inconsistent evidence blocks reopening. Run a fresh passing test to restore the selection. Avoid deleting evidence for a build you want to keep. Older projects without metadata still support build, test and play, but do not track a last passing ROM. [Design and limits](decisions/0007-project-return.md)
