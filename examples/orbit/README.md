# Orbit Drop

Catch three falling energy capsules before they hit the launchpad. Press Start (Enter) to launch, pause or resume. Steer with Left and Right. One miss ends the run. Select (R) returns to the title at any time.

From the toolkit root after setup, run `python3 tools/sdk.py build examples/orbit`. The JSON result gives the path to the new cartridge. See [SDK instructions](../../docs/sdk.md) to create a separate working copy.

The original NTSC demo shares the Reef Run startup, DMA, SPC700 driver and 32 KiB LoROM layout. It adds a ringed planet, tiled horizon, ship, capsules, a new melody and separate win and loss screens. The generator packs the palette, 230 background tiles, six maps and four 16 × 16 sprite frames. All art and audio are generated from local source. No battery data or enhancement chips.

## Deterministic replay

Allow 100 neutral frames for startup. Hold Start for 3 frames, then release. Waiting 100 more frames should show LOST. For a winning run from a fresh launch, use the following inputs immediately after those 3 Start frames.

| Input | Frames | Resulting ship x |
|---|---:|---:|
| Right | 32 | 184 |
| Neutral | 48 | 184 |
| Left | 64 | 56 |
| Neutral | 16 | 56 |
| Right | 48 | 152 |
| Neutral | 44 | 152 |

These are logical positions after each movement is applied. A displayed frame can lag by one input sample. The ship starts at x=120 and moves two pixels per active frame. Each capsule falls 160 pixels in 80 frames. The catch window is ±12 pixels. WIN or LOST freezes movement until Select. This trace tests the ROM in emulation. Physical timing remains unverified.
