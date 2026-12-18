# Consecutive Orbit sound commands

The [experimental timer](audio.md) matched PCM across assembly and C on the original gameplay route. That result depends on workload. In a sustained burst, both emulators reproduced every expected pitch window but Snes9x produced different samples between the two builds. Keep [decision 0015](../../docs/decisions/0015-orbit-timing.md) in force.

After [setting up cc65](loop.md), run `python3 tools/audio_stress.py` or add `--both` for personal noncommercial Snes9x comparison. Run `python3 -m unittest discover -s tests -p test_audio_stress.py` for offline fixtures. The printed local directory contains the ROMs, traces, captures and raw audio. Only a completed run writes `stress.json` with build hashes, tool details and per-channel measurements.

The [driver](../../tools/audio_stress.py) verifies both timed reference hashes before staging temporary variants. During the first 1,024 updates it overrides normal cues with a repeating pattern of pitch words 1024, 2048, 1536 and 3072. An independent 16-bit counter at $0F–$10 advances even during pause and game reset. The ordinary audio sequence at $0E increments once per dispatch, crossing 255 to 0 four times. In the dual case a 4096 cue goes into the same pending slot just before each final pitch. In the single control the same instruction stores to unused scratch bytes $11–$12. Neither changes the sound processor code.

| Stress variant | ROM SHA-256 |
|---|---|
| Assembly single | `33ea2cffab74800f96f9c86d91f411ec5ea28d3563bde694ca87c3dae082cb02` |
| Assembly dual | `79d29666d7fa0029fdecae40ec5cc7241487e05e4b0c38660954a69f9777ea64` |
| Hybrid single | `983e22d44c8e74b2ef0d68f87a3989986397ab29f11d4a6ce3138d87e17a6ebd` |
| Hybrid dual | `04616acc30db82b38a1d55cdb9fe0f6425f6b436f714ba0050382e72c86c8450` |

Each staged variant built twice identically and matched the original Orbit video over 1,098 steps and 40 checkpoints within each core. Single and dual PCM were byte-identical within each implementation, consistent with last-write wins. Comparing assembly and hybrid, bsnes had zero differences and Snes9x had 1,152 unequal interleaved channel samples beginning at stereo frame index 283,555. Neither comparison had unmatched trailing samples.

The first left-channel magnitude over 100 was at stereo frame 1,064. The test accepts 1,000–1,200 and estimates update spacing from total audio length divided by route length. It measures rising crossings over 288 samples per channel starting 120 samples into each estimated interval. A tolerance of 18 pitch units accommodates integer crossing positions in these short windows. The nearest two targets differ by 512. All eight stress runs passed all 1,024 windows on both channels.

This checks sustained pitch changes across wrap boundaries. It cannot prove every key-on, detect arbitrary brief glitches, measure end-to-end latency or demonstrate delivery of both competing commands. The synthetic pattern masks game cues, including during pause and reset. Normal game sound behavior, other workloads and physical playback need separate evaluation.
