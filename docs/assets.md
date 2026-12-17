# Reef Run asset budgets

[art.py](../examples/art.py) turns trusted Python source into a dictionary of binary assets. Calling `generate()` keeps everything in memory until validation completes. Running the script writes those bytes to the supplied build directory. Never execute an unknown generator. There is no external image decoder here.

| Asset | Current bytes | Starter limit |
|---|---:|---|
| Palette | 32 | 16 six-digit RGB colors, truncated to 5 bits per channel |
| Background graphics | 5,536 | 173 of 256 unique 4bpp tiles, including blank tile zero |
| Sea and four screen maps | 10,240 | 32 × 32 16-bit entries per map |
| Object graphics | 1,024 | One 16 × 2 tile sheet, room for eight 16 × 16 frames |

These limits follow the demo layout. Budget the maps separately for ROM storage and active VRAM. Changing animation frames also requires updating assembly indices. The generator cannot establish scanline timing or sprite visibility.

For new artwork, supply rectangular rows of hexadecimal palette indices. Each axis must be divisible by eight and within 8–256 pixels. Each 8 × 8 tile encodes to 32 bytes, with bit planes 0/1 followed by 2/3 and the left pixel in the high bit. Background deduplication reuses exact matches. Edit the glyph table before using new characters. Keep text on the visible 32 × 28 tile area.

Run `python3 -O -m unittest discover -s tests -p test_art.py` to check packing, invalid geometry, palette errors, deduplication at capacity and current layout with assertions disabled. Repeat the full build and emulator checks after editing. Review any change in tile count or captured baseline before adjusting fixtures.
