# Pad Check

This original 32 KiB diagnostic turns controller 1 into a single full-screen color. It shifts the 16-bit automatic controller reading right four places and writes the remaining 12 bits to the backdrop palette entry. Some buttons produce nearly black colors. The test compares every RGB565 pixel directly.

After [setup](../../README.md), run from the repository root.

```sh
python3 tools/pad_check.py bsnes
```

For the optional personal noncommercial comparison, use `tools/setup.sh --both` and `python3 tools/pad_check.py snes9x`. Both commands build twice and require SHA-256 `ca7890bacc836916f1992cad339f5b9397a7ce922176c2862f59fa059f2f718f`. The SDK stages an ignored local build. The JSON response points to a private evidence directory under `artifacts/<sha256>/pads/`.

The 15 checkpoints cover neutral input, each of the 12 buttons, B + Right + A + X + L + R held together and release. The expected colors are independent of the replay button table. The report records the ROM, build tools, core checkout, binaries, controller trace, expected colors and PNG hashes. Run `python3 tools/replay.py "$DIR/pad.sfc" "$DIR/script.json"` with `DIR` set to the reported directory to repeat the visual assertions in bsnes.

This checks the host-to-ROM path. [Keyboard and browser controls](../../docs/gamepad.md) have separate simulated tests. The diagnostic neither polls physical devices nor qualifies controller hardware.
