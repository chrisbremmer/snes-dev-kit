# Shared cartridge runtime

[Reef Run](../examples/game.s) and [Orbit Drop](../examples/orbit/game.s) include [runtime.inc](../examples/runtime.inc) from their build directory. Use the [SDK](sdk.md) to stage Orbit Drop or to create a standalone editable copy. Both games use the same startup, controller sampling, audio driver and music sequencer. Movement, collision rules, scene transitions, sprite drawing and musical scores stay in the game sources.

## Frame contract

The include emits a reset entry and polling loop in CODE. Supply three local subroutines ending in RTS. Keep the accumulator at 8 bits, indexes at 16 bits and the direct page and data bank at zero when returning. Keep the hidden accumulator high byte B zero on return and before calling song. A transfer from A to a 16-bit index can copy both bytes even in 8-bit accumulator mode. After wide arithmetic, clear the high byte in 16-bit mode before restoring the 8-bit mode.

1. `init` runs once after forced-blank graphics initialization and a bounded audio upload attempt. Initialize all game state plus `beat` and `note`. The examples call it again for Select.
2. `update` runs after the VBlank edge and automatic controller read. `held` contains the upper byte of joypad 1. `pressed` contains newly set bits. Right, Left, Down, Up, Start and Select use masks $01, $02, $04, $08, $10 and $20 respectively. Y and B use $40 and $80. Read [A, X, L and R](gamepad.md#game-code) separately from $4218. These differ from the host's libretro masks.
3. `draw` writes the current map, scroll and sprite state. Both hooks share the remaining VBlank time. No scheduler interrupts an overrun. Verify timing again after increasing work.

The runtime reserves direct-page bytes 7–10 for `held`, `pressed`, `beat` and `note`. Keep game variables outside that range. The examples use bytes 0–6.

## Graphics and audio boundaries

Keep the asset labels in order. DMA channel 0 loads a 32-byte palette into CGRAM at entries 0 and 128. The mode 1 background tiles start at VRAM word $0000, maps at $1000 and object tiles at $4000. The first two objects use 16 × 16 sprites. Other entries start hidden. Assembly assertions check transfer lengths, palette and object sizes, and tile and map boundaries. The [asset budgets](assets.md) cover the Reef Run layout.

Expand `audio_driver` once, include the game's `sound.inc`, then expand `sequencer STEP_FRAMES`. This ordering preserves the original ROM addresses. Each score supplies 32 pitch words at `music` and three at `chime`. Zero means rest. Call `song` once per active music frame. It plays one step every 1–255 calls according to STEP_FRAMES. A pickup can replace the current note on voice zero. Upload timeouts allow silent gameplay. Note triggers lack acknowledgement.

## Regression checks

Run `python3 tools/sdk.py build examples` and `python3 tools/sdk.py build examples/orbit` from the toolkit root. Expected SHA-256 values following extraction:

| Game | SHA-256 |
|---|---|
| Reef Run | `bd4780741c23f0f3eb2283e03236782cf8d5b463404cac3ac1952fd6d904b6c4` |
| Orbit Drop | `7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe` |

Temporary assembly fixtures with an extra music word or out-of-range tempo failed in both layouts. The runtime is original project source, targets single-bank NTSC games and has no physical qualification or separate distribution grant.
