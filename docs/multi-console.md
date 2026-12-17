# One development setup for several consoles

US buying review · 2026-12-17 · Mac and HDMI display with sound assumed. No checkout or device testing performed.

**Choose Retro Remake MiSTER Pi v1.7 Turbo Pack** if a preorder is acceptable. Build and automate on the Mac, test on the FPGA, then qualify on an original console when a release needs that evidence. The [original hardware list](first-bench.md) still applies to the third step. Buy one setup at a time.

## Order checklist

| Qty | Exact selection | USD |
|---:|---|---:|
| 1 | [MiSTER Pi v1.7 Turbo Pack](https://retroremake.co/products/mister-pi-retro-gaming-fpga-board-preorder?variant=45756037005335) · confirm Turbo Pack in selector | 225.00 |
| 1 | [Apple 20 W USB-C adapter, US](https://www.apple.com/shop/product/mwvv3am/a/20w-usb-c-power-adapter) | 19.00 |
| 1 | [8BitDo Pro 2 Bluetooth, Hall Effect](https://shop.8bitdo.com/products/8bitdo-pro-2-bluetooth-controller?variant=47846842761393) · use [included USB cable](https://www.8bitdo.com/pro2/) first | 49.99 |
| 1 | [Logitech K120 USB keyboard](https://www.bestbuy.com/product/logitech-k120-full-size-wired-membrane-keyboard-for-pc-with-spill-resistant-design-black/J7H7ZLVX49) for setup and troubleshooting | 12.99 |
| 1 | [Acer UC303C USB-C microSD reader](https://www.bestbuy.com/product/acer-sd-card-reader-usb-c-3-in-1-memory-card-reader-with-dual-slots-usb-3-0-micro-sd-card-adapter-grey/JJ8V8H3L8S) for offline transfers | 18.99 |
| 1 | [Best Buy essentials 6 ft HDMI cable](https://www.bestbuy.com/product/best-buy-essentials-6-4k-ultra-hd-hdmi-cable-black/J2FPJKPLWS) | 7.99 |
| | **Subtotal before shipping, taxes and possible import fees** | **333.96** |

The [storefront variant data](https://retroremake.co/products/mister-pi-retro-gaming-fpga-board-preorder.js) showed $150 for the RAM Bundle and $225 for Turbo. The [shipping dashboard](https://retroremake.co/pages/shipping-dashboard) lists older orders in progress. No new-order delivery date verified. Check landed cost and lead time before paying. The included 128 MB SDRAM, USB hub, A/V board, acrylic enclosure, preflashed 16 GB card, power cable and bonus wireless adapter cover the initial use. No second RAM module, separate scaler, flash cartridge or capture card required. Use ordinary USB data ports for peripherals. The blue SNAC connector is for special adapters. [Power guidance](https://retroremake.co/pages/firmware-setup) specifies 5 V / 2 A minimum and warns about heat with heavy USB loads. [Apple specifications](https://support.apple.com/en-euro/guide/iphone/iph301fc905/ios) list 5 V / 3 A. Exact combination untested.

## What the money buys

- [SNES core](https://github.com/MiSTer-devel/SNES_MiSTer) documents SFC files, LoROM, HiROM, ExHiROM, SA-1 and SuperFX. Reef Run is a format match. Verify the installed core revision and default timing. Save states have extra requirements. Test persistent saves separately.
- [Console cores](https://mister-devel.github.io/MkDocs_MiSTer/cores/console/) share the same base hardware. Start with SNES, NES and Genesis, then GB/GBC and GBA. Check mapper and firmware requirements individually. More demanding systems such as [N64](https://github.com/MiSTer-devel/N64_MiSTer) and PSX need their own compatibility checks, controls and sometimes firmware. Each platform still needs a compiler, assets and tests. A new core may exceed this FPGA's resources.
- [Offline transfer](https://mister-devel.github.io/MkDocs_MiSTer/setup/games/) can use the powered-down system's microSD data partition. A future adapter could verify files over [SFTP](https://mister-devel.github.io/MkDocs_MiSTer/advanced/network/) and generate [MGL menu launchers](https://mister-devel.github.io/MkDocs_MiSTer/advanced/mgl/). These are separate from verified remote boot. Keep networking off until credentials, host identity, access isolation and authorization are resolved. No deployment implemented.
- [Pocket](https://store.analogue.co/products/analogue-pocket-black) plus dock costs $339.98 before controller and media. Choose for portability. [MiSTer Addons](https://misteraddons.com/products/mister-pre-configured-bundle-with-aluminum-case) listed $475 sold out. [iCode](https://www.icode.com/product/mister-fpga-fully-built-digital-dual-ram/) starts at $429.95 with US power, worth considering for a deadline only after confirming stock and software provenance. Mac emulation alone remains the $0 iteration path.

## Expand only when original silicon matters

The original SNES HDMI bench with FXPAK is $664.79 before experimental USB. Adding the same bench after MiSTER Pi costs $637.81 if the reader and HDMI cable are shared. Additional development cartridges alone cost [NES N8 Pro $159](https://krikzz.com/our-products/cartridges/everdrive-n8-pro-72pin.html), [Genesis Mega EverDrive Pro $199](https://krikzz.com/our-products/cartridges/mega-everdrive-pro.html) and [N64 SummerCart64 $95–100](https://store.phenommod.com/product/summercart64/). All advertise USB development. [SummerCart64](https://summercart64.dev/features.html) is particularly relevant for its dedicated deployment tool. Budget separately for each host console, controllers, cables, storage and compatible video. No Mac USB path or cartridge programming is qualified here.
