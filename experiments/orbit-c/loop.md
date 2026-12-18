# Orbit Drop physics in C

The [movement experiment](README.md) covers one horizontal input rule. This second trial replaces horizontal motion, falling, catch detection, scoring and win or loss transitions with [a C leaf function](loop.c). It returns a sound event in A. Assembly still handles boot, scene navigation, controller reads, music, chimes and display. All changes to starter sources happen in temporary copies.

## Reproduce

From the kit root after [setup](../../README.md#play-your-first-game), build the optional compiler and compare the two cartridges.

```sh
make -C toolchains/cc65 -j4 cc65
python3 -m unittest discover -s tests -p test_compare_loop.py
python3 tools/compare_loop.py
```

For the personal noncommercial Snes9x comparison, use `tools/setup.sh --both` and `python3 tools/compare_loop.py --both`. Both builds run twice before playback. The printed directory retains the local cartridge images, generated assembly, comparison report, input traces, core and tool fingerprints and checkpoints. The script rejects changed compiler output or ROM bytes.

| Build | SHA-256 | CODE | Remaining |
|---|---|---:|---:|
| Assembly | `7c22da2de8d5104afdbf193f88c229332d407e1892d858de7e330cb767fba0fe` | 21,679 | 11,025 |
| Guarded hybrid | `4ecc6756d702e5c00433226938a06022d9ad5b9a7d7704e4e5563eb2ecdba052` | 21,748 | 10,956 |

The extra 69 bytes include the calling wrapper and a timing check. Both images remain 32 KiB. With the pinned [cc65 checkout](https://github.com/cc65/cc65/tree/02647328e9d19ca765c3b209f619b0320335f2f0), the generated listing SHA-256 is `b4500afaa7ef3bcb32f0b575dfdd5cafb218791f40eadff7284f97ea3128b2fc`. No third-party C runtime objects are linked. See [tool licenses](../../docs/software.md).

## Evidence and limits

The [comparison](../../tools/compare_loop.py) extends the original 492-step route with six attempts. The first capsule sits at x = 184. The ship catches at 172 and 196, misses at 170 and 198, and stays at x = 0 or 240 during prolonged movement into either wall. Checks sample final ship positions and loss glyphs, compare the two expected catches against the loss screen, and require identical full video hashes and 40 checkpoint records within each core. Audio must have a detectable peak. The checker also retains and compares concatenated stereo PCM, independently of how the cores split samples between frames.

| Core | Stereo frames per build | First differing stereo frame (zero-based) | Unequal individual channel samples |
|---|---:|---:|---:|
| bsnes | 585,334 | 166,805 | 28 |
| Snes9x | 585,292 | 95,897 | 110,102 |

All four streams peaked at 6,340. The lengths matched within each core, but the PCM digests differed reproducibly. Inspect `comparison.json` and each run's `audio.pcm` (interleaved signed 16-bit, little endian on this Mac). This test does not establish audibility or the cause of the difference.

Video matched on all 1,098 steps per core in the local trial. The accumulated video digests were `b4e12ed91ccded6dadb6fb3cb3082903b32a4adfbf1d1d379c99446d6da06d5d` in bsnes-mercury Accuracy and `1e9f5461c454bf465b7fbd804a621c2ed9a2f1523c30ef00eda25a95531b9065` in Snes9x.

- The hybrid checks bit 7 of $4212 just after draw. An inactive VBlank at that sample would latch forced blank. The tested route showed no visible trip. This single observation per loop does not quantify remaining cycles, detect every possible overrun or qualify real hardware.
- Static inspection shows one JSR return address, two extra hardware stack bytes during physics. The listing uses no other push, nested call or software stack access. A separate [stack probe](stack.md) observed four bytes of stack writes in both builds. The [post-draw probe](vblank.md) measured remaining whole scanlines on staged builds.
- This compiler emits 8-bit immediate LDX instructions, so the wrapper switches indexes to 8 bits and restores 16-bit width on return. X and Y may be clobbered. The ship coordinate moves from address zero to unused byte 2. The game depends on a fixed direct-page layout, an even ship coordinate and duplicated catch bounds. The byte access convention remains compiler-specific.
- Keep the experiment separate from the assembly starter. Changes involving parameters, nested calls, wider values or a runtime library require a new memory layout and calling convention review.

The [follow-up audio trial](audio.md) separates guard effects from sound scheduling and compares recorded samples in both emulators.
