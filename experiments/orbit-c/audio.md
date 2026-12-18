# Orbit Drop sound timing

The [physics trial](loop.md) matched video but produced different audio samples after replacing assembly gameplay with C. This experiment compares 14 temporary builds to separate three questions. Does the draw guard change sound? Does dispatching notes at a common point help? What happens if the sound processor also samples a sequence number on a timer?

## Reproduce

After [setting up cc65](loop.md), run `python3 tools/audio_trial.py` from the kit root. Add `--both` for the personal noncommercial Snes9x comparison. No game paths or devices are inputs. Run `python3 -m unittest discover -s tests -p test_audio_trial.py` for the focused checks.

The [driver](../../tools/audio_trial.py) assembles every variant twice. It reuses the full 1,098-step win, loss, collision and movement route. It requires all 40 checkpoints and the complete video stream to match the original assembly version within each emulator. Each pair below compares interleaved 16-bit channel samples at identical offsets, concatenated across emulator steps. Neither stream in any pair had extra samples.

| Comparison | Unequal samples in bsnes | Unequal samples in Snes9x |
|---|---:|---:|
| Original assembly and guarded C | 28 | 110,102 |
| Assembly with and without guard | 0 | 0 |
| Assembly and C without guard | 28 | 110,102 |
| C with and without guard | 0 | 0 |
| Assembly and C, effect triggers cleared | 25,572 | 2 |
| Assembly and C, music triggers cleared | 33,244 | 99,688 |
| Assembly and C, next-update dispatch only | 37,294 | 19,196 |
| Assembly and C, timer with same-update dispatch | 0 | 51,172 |
| **Assembly and C, timer with next-update dispatch** | **0** | **0** |

These are individual sample differences, not dropped notes or a measure of audible quality. The two trigger controls change the command value from 1 to 0 while retaining pitch writes and instruction widths. They do not isolate independent voices. Music and effects share voice zero. The guard alone reproduced the original audio. The other outcomes are consistent with timing sensitivity, but do not identify a single root cause.

## How the timed pair works

The gameplay update writes a pending pitch into direct-page bytes $0C–$0D. A later effect in that update replaces a music note. Just before the next update, the CPU sends the pitch and increments the one-byte sequence at $0E. The SPC program checks the incoming sequence on timer 0 ticks, remembers the last value and keys on only when it changes. The code uses target $10 and reads the counter at $FD. See the pinned core's [timer logic](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/sfc/smp/timing.cpp), [register behavior](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/sfc/smp/memory.cpp) and [instruction decoding](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/processor/spc700/spc700.cpp).

| Experimental ROM | SHA-256 | CODE |
|---|---|---:|
| Timed assembly | `b21f64b6a6ccee7a6a68732954dd724506b4a3f8e0eb68027bea6cdc4c64028c` | 21,695 |
| Timed hybrid | `9248a2a678ff16a31291701a5876e7bc7527eea08f643f4211c1973eebcf60ad` | 21,770 |

Equality alone could conceal silence or missing effects. The timed pair must also pass six melody and ten gameplay pitch checks on both channels. Each check estimates the pitch from rising zero crossings in a 2,200-sample window roughly four video frames after the expected event. The looping sample has 16 source samples per period. Multiplying the measured cycles per sample by 65,536 gives the estimated pitch word. The test requires at least four crossings, peak magnitude of 100 and pitch within two units of the expected value. This test is specific to the current waveform and input script.

## Inspect the recordings

The printed local directory contains `trial.json`, the ROMs, per-run trace files, captures, raw PCM and three stereo WAVs per core. The WAVs contain the original assembly, guarded hybrid and timed assembly outputs. The timed hybrid shares the timed assembly's PCM within the same core. Compare recordings at their recorded rates. The checker reads each WAV back and verifies its samples.

Identical PCM within the timed pair does not imply equality to the original driver or across cores. Deferral adds one gameplay update of latency plus the wait for the sound timer. This is a one-slot command buffer without acknowledgment. Simultaneous events can collapse, and the measured route does not test sustained traffic, counter wrap or physical playback. The starter ROMs retain their existing driver.
