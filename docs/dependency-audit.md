# Local dependency audit · 2026-12-17

**Keep the emulator cores out of any proposed package.** Both local libraries contain audio boot tables with unresolved provenance. The optional comparator also has personal and noncommercial terms. This inventory records engineering observations for the Apple Silicon build. It grants no rights and makes no distribution decision.

The three checkouts matched [setup.sh](../tools/setup.sh) and had no tracked changes. Links point to files inspected in those exact Git trees. The audit covered the local tools, Accuracy core, optional Snes9x core and preview host. It did not cover every conditional build, bundled data table, system library or future installer.

## Separate the outputs

| Output | Evidence and review needed |
|---|---|
| Assembly tools and optional C compiler | The [cc65 notice](https://github.com/cc65/cc65/blob/02647328e9d19ca765c3b209f619b0320335f2f0/LICENSE) requires accurate origin, marking altered source and retaining the notice in source distributions. The [SDK](../tools/sdk.py) links a game object with its own configuration. Neither starter links the cc65 runtime. Recheck any future startup objects and libraries separately. |
| Starter cartridge | The [shared runtime](runtime.md), graphics generator and scores are project sources. Keep the project license decision separate from tool licensing. No emulator or host library is linked into these ROMs. |
| Preview host | [core.c](../tools/core.c) includes the [RetroArch team API header](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/target-libretro/libretro.h#L1-L24). Preserve its MIT notice when copying the header or substantial portions. The [Python loader](../tools/emulation.py) loads the core dynamically. Review the actual combination before distributing a host. |

## Mercury Accuracy

- [Project identification](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/emulator/emulator.hpp#L4-L12) says GPLv3. Review [sections 4–6](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/LICENSE#L195-L310) for notices, modification history and corresponding source delivery for any proposed binary.
- [Build selection](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/Makefile.common#L48-L80) uses the standard DSP for Accuracy. The [AArch64 coroutine implementation](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/libco/aarch64.c#L1-L5) declares public domain. The [common API header](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/libco/retro_common_api.h#L1-L24) carries its own MIT notice.
- Local symbols include the [64-byte IPL table](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/target-libretro/libretro.cpp#L39) and [DSP-3 data ROM](https://github.com/libretro/bsnes-mercury/blob/79d7f9de218b6ffa65a80bbdc5828532bc239232/sfc/chip/dsp3/dsp3emu.c#L1-L6). The latter is present even though neither game requires DSP-3. Establish independent provenance and redistribution terms for both tables before considering a bundled core.

## Optional Snes9x

- [Upstream terms](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/LICENSE#L159-L200) restrict commercial use including promotion and require notices. Keep this comparison personal and noncommercial. The [libretro source list](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/libretro/Makefile.common) includes the NTSC filter and libretro-common sources including [MIT-licensed deflate code](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/libretro/libretro-common/encodings/encoding_deflate.c#L1-L21). JMA and xBRZ occur in the license discussion but were not listed as build inputs there.
- Local symbols confirm the [IPL table](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/apu/bapu/smp/iplrom.cpp#L3-L8), [SPC DSP](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/apu/bapu/dsp/SPC_DSP.cpp#L1-L19) and [NTSC filter](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/filter/snes_ntsc.c#L1-L14). Both signal-processing files identify LGPL 2.1 or later. Review [source, notice and relinking provisions](https://github.com/libretro/snes9x/blob/af870e0e46e02c64818d02db221040cc06d4aafc/filter/snes_ntsc-license.txt#L227-L333) and the upstream exceptions before considering any redistribution.

## Repeat locally

Run from the checkout after setup. Omit optional binaries that were never built.

```sh
cd toolchains
otool -L cc65/bin/ca65 cc65/bin/ld65 cc65/bin/cc65 ../build/core.dylib
otool -L bsnes-mercury/bsnes_mercury_accuracy_libretro.dylib snes9x/libretro/snes9x_libretro.dylib
nm bsnes-mercury/bsnes_mercury_accuracy_libretro.dylib | grep -E 'iplrom|DSP3_DataROM'
nm snes9x/libretro/snes9x_libretro.dylib | grep -E 'iplrom|snes_ntsc|SPC_DSP'
```

Direct dynamic dependencies observed were libSystem for the host and compiler tools, plus libc++ for the cores. Static objects and embedded data need separate inspection. A missing symbol in a stripped build cannot establish absence. Before any packaging decision, repeat against a clean build, retain hashes and link maps privately, reconcile each included source and data file with its notices, and resolve unanswered rights questions. See [broader software review](software.md).
