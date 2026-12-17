# First hardware bench · US SNES and HDMI

Reviewed 2026-12-17. Assumes a USB-C Mac, a TV or monitor accepting 480p over HDMI at approximately 60 Hz and US power. No device tested or ordered. Check the display manual first, including HDMI audio or headphone output. A monitor without speakers or audio out also needs an audio solution, such as powered speakers accepting the SNES red and white RCA plugs.

**Recommendation for toolkit development** — full-size original NTSC-U system with an FXPAK Pro if SD-only use would justify the cost. The cheaper X5 is sufficient on paper for this example. Choose it if the only goal is to run ordinary homebrew from a card. Hold off on the premium cartridge if reliable Mac USB launch is a condition of purchase.

## Complete shopping list

Prices in USD before shipping and tax. These are observed listings, not stock reservations. The console product page differed from search snippets. Verify the selected variant and return window at checkout.

| Item | Budget | Check before paying |
|---|---:|---|
| [Lukie Games refurbished original SNES](https://www.lukiegames.com/Original-Super-Nintendo-System-SNES-Console.html) | 202.84 | Listed in stock with two controllers, power supply, A/V hookup and one-year warranty. Cosmetic damage possible. Require working reset, cartridge slot and controller ports, full-size US SNS-001, correct US supply and yellow/red/white composite lead. Decline RF-only hookup or a damaged shell around the slot. |
| [Stone Age Gamer FXPAK Pro Base](https://stoneagegamer.com/fxpak-sd2snes-pro-base-all-region.html) | 269.99 | Mk III Rev D, US-compatible shell. Confirm stock. [Manufacturer](https://krikzz.com/our-products/cartridges/fxpak-pro.html) also lists $229 but shows conflicting availability and no equivalent revision guarantee. |
| Same seller's 8 GB microSD option | 15.00 | Dedicated FAT32 card. Confirm installed menu version or plan a separately authorized setup. |
| [Acer UC303C USB-C reader](https://www.bestbuy.com/product/acer-sd-card-reader-usb-c-3-in-1-memory-card-reader-with-dual-slots-usb-3-0-micro-sd-card-adapter-grey/JJ8V8H3L8S) | 18.99 | Lists macOS and microSDHC. Omit if an existing reader or SD slot with adapter works. |
| [RetroTINK-2X Pro](https://www.retrotink.com/shop/retrotink-2x-pro) | 139.99 | Includes micro-USB power cable. Use composite into shared green input plus stereo audio. 240p to 480p. Optional NTSC S-video improves detail. [2X Mini](https://www.retrotink.com/shop/retrotink-2x-mini) at $99.99 with S-video lead showed out of stock. |
| [6 ft HDMI cable](https://www.bestbuy.com/product/best-buy-essentials-6-4k-ultra-hd-hdmi-cable-black/J2FPJKPLWS) | 7.99 | Standard HDMI from converter to display. Use 4:3 and game mode. |
| [12 W USB-A wall charger pack](https://www.bestbuy.com/product/best-buy-essentials-12w-dual-port-wall-charger-2-pack-for-smartphones-tablets-and-other-usb-devices-white/J2FPJK9ZX6) | 9.99 | Omit if the display supplies a dedicated 5 V / 1 A USB port or better. |
| **SD-first total** | **664.79** | No capture card, programmer, second console or separate controller needed. |
| Optional [StarTech USB2CUB1M](https://www.startech.com/en-us/products/usb2cub1m) | 12.29 | For future Mac-to-cart experiments only. Confirm actual [Micro-B socket](https://stoneagegamer.com/rubber-micro-usb-cover.html) before buying. |
| **Including experimental USB** | **677.08** | Cable alone cannot provide software support. |

**Budget alternative** — substitute [Super EverDrive X5](https://stoneagegamer.com/super-everdrive-x5-base-gray.html?setCurrencyId=1) at $71.99 plus $18 for 8 GB. Total **$469.79** ($477.79 at regular price). No documented equivalent host launch or enhancement-chip path. The FXPAK premium is $195 for the card-based configurations. Avoid the cheaper acceptable-condition console from the [broader comparison](hardware.md) because the listing permits a broken reset. An FPGA console can simplify HDMI but cannot validate an original SNES.

## Evidence and acceptance

- **Strong format match, untested boot.** Rechecked the [baseline](../STATUS.md) file digest and header. Firmware [1.12.0](https://sd2snes.de/blog/downloads) accepts [SFC](https://github.com/mrehkopf/sd2snes/blob/v1.12.0/src/filetypes.c). Its [mapper code](https://github.com/mrehkopf/sd2snes/blob/v1.12.0/src/smc.c#L348-L390) scores a header at $7FB0 with title at $7FC0, map $20 and reset $8000. Only this candidate fits our headerless file. [Size handling](https://github.com/mrehkopf/sd2snes/blob/v1.12.0/src/smc.c#L302-L315) gives 1024 × 2⁵ = 32,768 bytes. Cartridge type and SRAM size are zero. No expansion chip, external game BIOS or save backup required for Reef Run.
- **Conditional video match.** Console → composite A/V → powered line doubler → HDMI display. Check stable sync, color, sound and input latency during the return window. HDMI alone does not guarantee acceptance of this timing. The Mac is outside this video path.
- **Unproven USB.** [SNI v0.0.103](https://github.com/alttpo/sni/releases/tag/v0.0.103) lists a Darwin universal archive. Its [protocol](https://github.com/alttpo/sni/blob/v0.0.103/protos/sni/sni.proto) defines ResetToMenu, PutFile, GetFile and BootFile. [Maintainer release notes](https://github.com/alttpo/sni/releases) flag Rev D USB issues. [Firmware notes](https://sd2snes.de/blog/archives/1370) do not establish a fix for this exact combination. Archive naming does not verify arm64 execution, permissions, isolation or sustained transfer. No drivers or companion needed for SD-only use.
- **Future separately authorized test.** First verify an SD file against the original SHA-256 after remount, then cold boot without Mac, check title, movement, pause, chimes, victory, reset and power-cycle menu selection. Record each result separately. Card storage persists, no standalone cartridge programming is implied. This ROM cannot qualify save persistence. Only after mock failure tests and separate approval should USB replacement, read-back and disconnect recovery be tested. Follow [device and save policy](hardware.md).
