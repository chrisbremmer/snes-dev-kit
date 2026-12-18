# Pad Panel

This optional, silent 32 KiB LoROM shows controller 1 on a single screen. It complements the [raw color test](../pad-check/README.md) with readable labels. All glyphs and tile artwork are original. The same cartridge has been tested only in emulation.

After [setup](../../README.md), run from the kit root.

```sh
python3 tools/sdk.py build experiments/pad-panel
python3 tools/pad_check.py bsnes --panel
```

For personal noncommercial comparison after dual-core setup, use `python3 tools/pad_check.py snes9x --panel`. The reviewed ROM SHA-256 is `12f20ba19ee421269d11fc61c7322a15d044f9bf7fc7a82b063f5da149551015`. The SDK linked 8,713 CODE bytes, leaving 23,991 bytes before the header. There is no save memory.

Both cores produced the same 20 checkpoint PNGs. The [checker](../../tools/pad_check.py) samples all 13 indicators at each checkpoint. It tests neutral, 12 single buttons, B + Right + A + X + L + R, release, then the four-button sequence below. It releases Right, A, L and R in that order. The last image must match the original neutral screen. Private reports under `artifacts/<ROM SHA-256>/pads/` include the input script, ROM, PNGs and tool and core identities.

## What to look for

- At rest, only NEUTRAL lights cyan. A stuck or misassigned input may keep it dark.
- Press each direction, face button, shoulder, Select and Start separately. Only its labeled lamp should light. Release between presses and confirm NEUTRAL returns.
- Hold Right, A, L and R together. All four should light simultaneously. Release one at a time and check that the others remain lit. A system menu shortcut may intercept some combinations.

Each frame reads the automatic joypad register and updates 13 palette entries during vertical blank. The emulator checks RGB565 gray `0x39c7` and cyan `0x07ff`. Compare lamp positions visually on a display. Its scaling, color and cropping may differ. This checks held states, without measuring latency, debounce or analog response. Any physical test needs separate authorization and evidence.
