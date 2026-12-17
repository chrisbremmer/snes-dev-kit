# Orbit Drop movement in C

This experiment asks what it costs to write one gameplay rule in C while keeping [Orbit Drop](../../examples/orbit/README.md)'s assembly boot, graphics, sound and input loop. The starter still builds without a C compiler.

## Reproduce

After [local setup](../../README.md#play-your-first-game), run from the kit root.

```sh
make -C toolchains/cc65 -j4 cc65
python3 tools/compare_c.py
```

For the optional personal noncommercial Snes9x comparison, prepare `tools/setup.sh --both` and run `python3 tools/compare_c.py --both`. See [verified results](../../STATUS.md) for build and replay evidence.

The experiment compiles [move.c](move.c) with `cc65 -t none -O`. In a staged copy of [game.s](../../examples/orbit/game.s), replace the horizontal controls in `update` from the first `lda held` up to, but excluding, `@fall:` with `jsr _move`. Include the generated assembly after the header. It switches the assembler to 6502 mode and emits code in CODE. Keep it last. Both versions use the same linker layout.

## What the listing shows

With [cc65, ca65 and ld65 at 0264732](https://github.com/cc65/cc65/tree/02647328e9d19ca765c3b209f619b0320335f2f0), the inline block occupied 32 bytes at CODE offsets $01C0–$01DF. The C version used a 3-byte call plus a 39-byte function. Linked CODE grew from 21,679 to 21,689 bytes. Both images still fill 32 KiB. The call uses two extra hardware stack bytes for its return address.

| Horizontal input | Inline instructions | C instructions | Inline cycles | C cycles |
|---|---:|---:|---:|---:|
| Neither | 6 | 8 | 16 | 28 |
| Right at x = 240 | 6 | 8 | 15 | 27 |
| Left at x = 0 | 8 | 10 | 21 | 32 |
| Right, moving | 9 | 13 | 27 | 39 |
| Left, moving | 10 | 14 | 30 | 43 |

These are static path counts through the movement block only, including JSR and RTS. They assume native mode, 8-bit accumulator and aligned direct page. Count 6 cycles per call or return, 5 per direct-page increment or decrement, 3 per direct-page load, arithmetic read or store, 3 for a jump or taken branch and 2 for the other instructions here. Compare the pinned emulator's [control flow](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/processor/r65816/opcode_pc.cpp) and [read-modify-write](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/processor/r65816/opcode_rmw.cpp) implementations. Bus speed, refresh and full-frame VBlank margin require separate measurement.

## Why this particular call works

The ship starts at x = 120 and moves by two, so only even positions from 0 to 240 occur. Right takes priority if both directions are held, even at the right edge. The generated code reads the sampled controller byte at $07 and updates x at $00. It writes the final position once where the assembly performs two increments or decrements. This assumes ordinary RAM with no observer between writes.

The fixed address at zero depends on the pinned compiler's behavior. Dereferencing a null pointer is undefined in portable C. Inspect the emitted instructions again after changing code or compiler. This leaf routine uses only the accumulator and flags, leaves the hidden high byte alone, and requires binary arithmetic and direct page zero. It never uses the 16-bit index registers, cc65 software stack, zero-page temporaries or C runtime helpers. The [runtime contract](../../docs/runtime.md) does not provide a general C calling convention. Reconsider that boundary before adding parameters, nested calls or larger expressions.

The [compiler toolchain license](https://github.com/cc65/cc65/blob/02647328e9d19ca765c3b209f619b0320335f2f0/LICENSE) is separate from the project's original code. No third-party startup or C library was linked.
