# Orbit Drop stack probe

Run the [C physics trial](loop.md) setup first, including the optional cc65 compiler. From the trusted kit root, run `python3 tools/stack_check.py`. Add `--both` for the optional personal noncommercial Snes9x comparison. The [probe](../../tools/stack_check.py) has no ROM or filesystem input arguments. It rebuilds both pinned variants twice and verifies their identities before loading them.

The [runtime](../../examples/runtime.inc) initializes S to $1FFF. The probe starts three fresh emulator processes per variant per core. The first is an unmodified control. Before the first step of the other runs it fills the top 256 stack bytes ($1F00–$1FFF) with either $55 or $AA, then samples the window after each step. The pinned [Mercury](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/target-libretro/libretro.cpp#L1296) and [Snes9x](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/libretro/libretro.cpp#L2361) cores expose WRAM through libretro system RAM ID 2. The probe requires a non-null 128 KiB region. No save RAM, real device, existing preview or user game participates.

The observed high-water mark is the deepest changed byte relative to the initial stack top across both patterns. Two patterns reduce the risk of missing a pushed value equal to the fill. Any changed video or PCM digest between a variant's control and its patterned runs fails the test. The printed private directory contains both ROMs and `stack.json` with build, emulator, controller and comparison evidence.

## Measured on the development Mac

The dual-core run covered 1,098 steps in each of 12 processes. Both patterns on both builds reached four changed bytes ($1FFC–$1FFF) on step 1 in bsnes-mercury Accuracy. Snes9x showed two on step 1 and four on step 2. Neither pattern showed deeper changes during gameplay. Every instrumented video and audio digest matched its corresponding control. Assembly and hybrid audio still differed from each other as in the [PCM trial](loop.md).

## Interpreting four bytes

The polling loop calls update, which calls song. Each JSR leaves a two-byte return address. The hybrid calls its C leaf **after** song returns, reusing the same two bytes. This explains why adding the C call does not increase the expected route maximum. Static call analysis is separate from the observed memory changes.

This technique measures write residue at frame boundaries. It cannot detect every transient write, read the minimum stack register directly, distinguish arbitrary writes from pushes or prove a global worst case. A deeper write outside the window could escape detection. The four-byte limit applies only to these pinned builds on the measured route. Recheck after changing compiler output, call structure, interrupts or the memory layout.
