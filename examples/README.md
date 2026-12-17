# Reef Run

Use Start to play, pause and resume. Swim with the D-pad. Touch each gold star in turn. Select returns to the title even after a win. No save data. NTSC is the target.

With the repository toolchain prepared, run from the repository root.

```sh
PATH="$PWD/toolchains/cc65/bin:$PATH" examples/build.sh build/reef.sfc
```

The Python generator draws all artwork and lettering from scratch. It packs 4-bit planar tiles, eliminates duplicate background tiles and emits 32×32 maps. BG1 swaps between four screens while BG2 scrolls. Two large objects use separate 16×16 cells in the sprite sheet. The title, map and objects share the same original palette, copied to two CGRAM ranges. The program transfers art under forced blank and updates scroll and OAM in VBlank after automatic joypad reads. See the [register reference](https://github.com/gilligan/snesdev/blob/master/docs/snes_registers.txt).

The original 32-step melody and pickup chimes share voice zero. A pickup replaces the playing note and delays the next step. Pause stops sequencing and lets the last note decay. The sound program loads into ARAM at $0200, with a sample directory followed by SPC700 instructions and one hand-encoded 16-sample BRR loop. See [SPC700 and DSP registers](https://snesmusic.org/files/spc700_documentation.html). The console supplies its own boot ROM. No firmware or third-party samples are included. The host times out on a failed handshake and continues silently. The single-byte note trigger has no receipt acknowledgement. Real hardware timing and reset behavior remain untested.

During development an off-by-one SPC branch produced silence despite healthy video. Check actual PCM output after any changes. For a full game trace use 100 neutral frames, Start for 3, Right for 80, Left+Up for 32, Left+Down for 32, Down for 24, then 30 neutral frames. Expect YOU WIN. Diagonal input moves two pixels on each axis per frame.

All art, code and audio in this example are original. No release license has been selected. The cartridge links no external runtime.
