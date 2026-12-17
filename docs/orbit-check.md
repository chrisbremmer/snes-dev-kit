# Orbit Drop acceptance

Use a trusted project checkout and the [starter SDK](sdk.md). From the kit root with both local cores prepared, create a private test directory. The Snes9x pass is optional and restricted to personal, noncommercial comparison. Each native core runs in its own process.

```sh
trial=$(mktemp -d build/orbit.XXXXXX)
python3 tools/sdk.py new "$trial/game" --template orbit
python3 tools/sdk.py build "$trial/game" > "$trial/build.json"
python3 tools/orbit_check.py bsnes "$trial"/game/build/*.sfc "$trial/bsnes"
python3 tools/orbit_check.py snes9x "$trial"/game/build/*.sfc "$trial/snes9x"
```

Each output directory must be new under a trusted, existing parent. Keep the SDK build report for source and assembler provenance. Each run archives orbit.sfc, 16 PNG captures and trace.json with the ROM digest, core revision, binary hashes, host environment, command, input masks, frame counts, first red ship pixel, PCM peak and capture hashes. Only a successful exit and `passed: true` count as acceptance. The test reads emulator output and sends controller input without accessing game memory.

The first game stays still until a miss. Select must restore the title area, excluding the animated ship. Start begins a second game. Right during pause must leave the picture unchanged. After resume, Right, Left and Right steer the ship through the three catches. The leftmost red ship pixel must settle at horizontal positions 189, 61 and 157 after starting at 125. Intermediate frames may differ between cores. The test samples the orange LOST and cyan WIN letter grids against independently recorded bit masks. A PCM peak of at least 100 checks for signal presence only.

Both cores passed on 2026-12-17 with ROM SHA-256 `7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe` and absolute PCM peak 6340. An initial full-frame reset comparison failed because the ship animation changes independently of the title. Physical devices, audio fidelity and all untested input sequences remain unqualified.
