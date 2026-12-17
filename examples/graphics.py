"""Shared 4bpp encoding for the two 32 KiB LoROM templates."""
import struct

HEX = "0123456789abcdefABCDEF"


def bgr(color):
    if len(color) != 6 or any(c not in HEX for c in color):
        raise ValueError("Expected six RGB hex digits")
    return sum((int(color[i:i+2], 16) >> 3) << (5*i//2) for i in (0,2,4))


def palette_data(entries):
    if len(entries) != 16:
        raise ValueError("Expected a 16-color palette")
    return struct.pack('<16H', *map(bgr, entries))


def encode(rows):
    if len(rows) != 8 or any(len(row) != 8 or any(c not in HEX for c in row)
                             for row in rows):
        raise ValueError("Expected an 8x8 tile of hexadecimal color indices")
    return bytes(sum(((int(c,16) >> plane) & 1) << (7-x)
                     for x,c in enumerate(row))
                 for pair in (0,2) for row in rows for plane in (pair,pair+1))


def split(rows):
    if not rows or len(rows) > 256 or len(rows) % 8:
        raise ValueError("Height must be 8..256 pixels in steps of eight")
    width = len(rows[0])
    if not 8 <= width <= 256 or width % 8 or any(len(r) != width for r in rows):
        raise ValueError("Rows must have the same width, 8..256 pixels in steps of eight")
    return [encode([r[x:x+8] for r in rows[y:y+8]])
            for y in range(0,len(rows),8) for x in range(0,len(rows[0]),8)]

blank = bytes(32)


def tile(tiles, data):
    if not isinstance(data, bytes) or len(data) != 32:
        raise ValueError("Expected one encoded 4bpp tile")
    if data not in tiles:
        if len(tiles) >= 256:
            raise ValueError("Exceeded 256 unique background tiles including blank")
        tiles.append(data)
    return tiles.index(data)


def map_data(screen, tiles):
    """Encode a 32x32 map of palette-zero tile IDs for a starter background."""
    if len(screen) != 1024:
        raise ValueError("Expected a 32x32 map")
    if not 1 <= len(tiles) <= 256 or tiles[0] != blank:
        raise ValueError("Expected 1..256 tiles beginning with a blank tile")
    if any(type(index) is not int or not 0 <= index < len(tiles) for index in screen):
        raise ValueError("Map references a missing tile")
    return struct.pack("<1024H", *screen)


def background(tiles, rows):
    """Deduplicate the visible 32x28 tiles and pad the four hidden rows."""
    if len(rows) != 224 or any(len(row) != 256 for row in rows):
        raise ValueError("Expected a 256x224 background")
    return map_data([tile(tiles, data) for data in split(rows)] + [0] * 128, tiles)


def object_sheet(frames):
    """Pack two tile rows, with each 16x16 frame spanning both rows."""
    if not 1 <= len(frames) <= 8:
        raise ValueError("Object sheet holds 1..8 frames")
    objects = [blank] * 32
    for i, frame in enumerate(frames):
        if len(frame) != 16 or any(len(row) != 16 for row in frame):
            raise ValueError("Expected a 16x16 object frame")
        for offset, data in zip((0, 1, 16, 17), split(frame)):
            objects[i * 2 + offset] = data
    return b"".join(objects)
