# Orbit Drop post-draw timing

After [setting up the C physics trial](loop.md), run `python3 tools/vblank_check.py`. Use `python3 tools/vblank_check.py --both` for the optional personal noncommercial Snes9x comparison. Run the four synthetic checks with `python3 -B -m unittest discover -s tests -p test_vblank_check.py`.

## What the probe measured

Each staged build latches the vertical counter on its first instruction after returning from `draw`. The sample precedes the hybrid's guard and the final brightness write. The ROM enables latching with $4201, reads $2137, resets the read phase with $213F and combines the low byte and high bit from $213D. The [pinned PPU source](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/sfc/ppu/mmio/mmio.cpp#L601-L716) defines these reads. The host observes four instrumented bytes at $01C0–$01C3 in emulated work RAM. They hold the line, a wrapping draw count and a marker. Missing or repeated counts after startup fail the check.

For this progressive NTSC mode, [VBlank starts at line 225](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/sfc/cpu/mmio/mmio.cpp#L178). The [bsnes counter](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/sfc/ppu/counter/counter-inline.hpp#L30) wraps after line 261. [Snes9x](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/snes9x.h#L49) also uses a 262-line NTSC frame. Discard the partial current line. A sample on line 230 leaves lines 231 through 261, or 31 complete lines before wrap.

| Core | Instrumented build | Startup steps without marker | Samples at 229 | Samples at 230 | Minimum whole lines left |
|---|---|---:|---:|---:|---:|
| bsnes Accuracy | Assembly | 0 | 1,086 | 12 | 31 |
| bsnes Accuracy | Hybrid | 0 | 1,046 | 52 | 31 |
| Snes9x | Assembly | 1 | 1,097 | 0 | 32 |
| Snes9x | Hybrid | 1 | 1,079 | 18 | 31 |

These are observations at the latch point during the 1,098-step route. The probe changes code layout and execution timing. All four instrumented streams had different PCM hashes from their uninstrumented controls. The report records this as `pcm_matches: false`. Later instructions consume some of the remaining interval. No cycle-accurate budget, hardware timing, audio identity, other game route or other video mode is established.

## Evidence

The [driver](../../tools/vblank_check.py) builds each instrumented image twice and checks the original and probe digests. The probe ROMs have SHA-256 values:

- Assembly `fa3de931e83cd5ef0e676c1597858e0b9cfb3b48d81b8db8411f1338015707a9`
- Hybrid `ffcb35537d3cd1627e08898fa8b572cdcb05f986ac1a24dfb327aa4f5fb37394`

Each instrumented video stream and its 40 checkpoints matched a fresh run of the corresponding [original variant](loop.md) within the same core. Each run uses a fresh process with a private working directory. Keep the printed evidence folder local. Its `report.json` identifies builds, driver and source hashes, and sample histograms. Each probe directory contains `lines.json` in step order plus the emulator trace, binary hashes, ROM, PNGs and PCM.
