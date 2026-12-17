# Starter graphics budgets

[Reef Run](../examples/art.py) and [Orbit Drop](../examples/orbit/art.py) share [graphics.py](../examples/graphics.py). Each trusted art generator returns binary assets from `generate()` and writes them only after conversion succeeds. The SDK copies the graphics module next to the project's generator so an independent game can evolve its own artwork. There is no external image decoder here.

For direct in-tree generation use `python3 -m examples.orbit.art OUTPUT` or `python3 -m examples.art OUTPUT` from the repository root with a fresh existing output directory. Running the nested Orbit file by path omits its shared module. Generated projects can run `python3 art.py OUTPUT` directly.

| Asset | Reef Run bytes | Orbit Drop bytes | Starter limit |
|---|---:|---:|---|
| Palette | 32 | 32 | 16 six-digit RGB colors, truncated to 5 bits per channel |
| Background graphics | 5,536 | 7,360 | 256 unique 4bpp tiles, including blank tile zero |
| Screen maps | 10,240 | 12,288 | 32 × 32 16-bit entries per map |
| Object graphics | 1,024 | 1,024 | One 16 × 2 tile sheet with room for eight 16 × 16 frames |

## Draw a new background

```python
from graphics import background, blank

tiles = [blank]
rows = ["".join("1" if (x+y) % 8 else "2" for x in range(256)) for y in range(224)]
screen = background(tiles, rows)
pattern_bytes = b"".join(tiles)
```

Pass the same tile list to each background in a game. The visible 256 × 224 area fills the first 28 map rows. The remaining four rows use blank tile zero. Exact duplicates share a tile ID. For smaller patches, `split` accepts rectangular rows of hexadecimal palette indices between 8 and 256 pixels on each axis, divisible by eight. Each tile uses 32 bytes with bit planes 0/1 followed by 2/3, left pixel in the high bit. Use `tile` to allocate an index and `map_data` to validate and pack the full 1,024-index map. Both templates use one palette and unflipped maps. Edit the game-specific glyph table before using new characters.

For sprites, `object_sheet` places the four tiles of a frame at offsets 0, 1, 16 and 17 relative to the frame's first tile. A new frame starts two tiles to the right. Update the assembly indices when changing animation layout. The generator cannot establish scanline timing or sprite visibility.

Run `python3 -O -m unittest discover -s tests -p test_art.py` to check plane order, invalid geometry, palette errors, map padding, object packing, deduplication and both layouts with assertions disabled. Repeat the build and emulator checks after editing. Review any change in tile count or captured baseline before adjusting fixtures.
