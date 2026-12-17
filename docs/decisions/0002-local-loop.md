# 0002 · First local build and play loop

Accepted for the experiment on 2026-12-17. Distribution remains undecided.

The first proof needs an inspectable image, scripted input and a playable view of exactly those bytes. Use ca65 and ld65 with a small explicit LoROM layout, generated Python assets and original assembly. The cartridge has no linked third-party runtime. [Toolchain comparison](../software.md) covers PVSnesLib and C alternatives. They could reduce game logic complexity but add runtime, ABI and build review before this baseline. Try C for gameplay next against the same trace, frame budget and binary size. Retain assembly for timing-sensitive code.

Use the accuracy profile of bsnes-mercury through the [libretro API](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/target-libretro/libretro.h). Snes9x is an optional personal, noncommercial cross-check. Both ran on arm64 and reached the same win image with a one-frame difference in observed input timing. See [measurements](../../STATUS.md). The first Mercury run rejected doubled video dimensions. The host now samples the progressive demo at native 256×224. It would discard detail in true high-resolution or interlaced software. Revisit before supporting those modes, publishing, or claiming broad compatibility. Neither emulator establishes physical timing. Both have firmware provenance questions.

The browser sends a controller mask to one local native process and draws its returned pixels. This avoids a second game implementation, GUI automation and a separate WebAssembly distribution. Costs include about 7 MB/s of loopback data, browser pacing, Web Audio buffering and a native build. The browser can run slow under load. Tests bypass wall time. Evaluate a persistent transport or a separately licensed web core when platform coverage or latency warrants it.

No physical transport is selected. [Hardware research](../hardware.md) favors an SD baseline before USB. Revisit only after simulated failure recovery, license review, an exact equipment list and separate permission.
