"""Original 5 by 7 glyphs and a Mode 1 panel with a palette entry per lamp."""
from pathlib import Path
from struct import pack

GLYPHS = {
    'A': '0e11111f111111', 'B': '1e11111e11111e', 'C': '0f10101010100f',
    'D': '1e11111111111e', 'E': '1f10101e10101f', 'F': '1f10101e101010',
    'G': '0f10101311110f', 'H': '1111111f111111', 'I': '0e04040404040e',
    'L': '1010101010101f', 'N': '11191915131311', 'O': '0e11111111110e',
    'P': '1e11111e101010', 'R': '1e11111e141211', 'S': '0f10100e01011e',
    'T': '1f040404040404', 'U': '1111111111110e', 'W': '1111111515150a',
    'X': '11110a040a1111', 'Y': '11110a04040404', '1': '040c040404040e',
    ' ': '00000000000000',
}
LABELS = 'UP DOWN LEFT RIGHT B Y A X L R SELECT START'.split()


def draw():
    pixels = [bytearray(256) for _ in range(224)]

    def rect(x, y, w, h, color):
        for row in pixels[y:y+h]:
            row[x:x+w] = bytes([color]) * w

    def text(cx, y, word, scale=1, color=14):
        x = cx - len(word)*3*scale
        for letter in word:
            for j, row in enumerate(bytes.fromhex(GLYPHS[letter])):
                for i in range(5):
                    if row & (16 >> i):
                        rect(x + i*scale, y + j*scale, scale, scale, color)
            x += 6*scale

    text(128, 18, 'PAD PANEL', 2)
    rect(20, 40, 216, 1, 15)
    for i, name in enumerate(LABELS):
        x, y = 44 + i%4*56, 60 + i//4*48
        rect(x-18, y-7, 36, 14, i+1)
        rect(x-16, y-9, 32, 18, i+1)
        text(x, y+15, name)
    rect(20, 190, 216, 1, 15)
    rect(36, 200, 16, 8, 13)
    text(80, 200, 'NEUTRAL')
    text(200, 200, 'PAD 1', color=15)
    return pixels


def encode(pixels):
    tiles = {}
    indices = bytearray()
    for y in range(0, 224, 8):
        for x in range(0, 256, 8):
            tile = bytes(sum(((pixel >> bit) & 1) << (7-i) for i, pixel in enumerate(row[x:x+8]))
                         for pair in (0, 2) for row in pixels[y:y+8] for bit in (pair, pair+1))
            indices += pack('<H', tiles.setdefault(tile, len(tiles)))
    if len(tiles) > 512 or next(iter(tiles)) != bytes(32):
        raise ValueError('Expected tiles below map and a blank first tile')
    return b''.join(tiles), indices.ljust(2048, b'\0')


if __name__ == '__main__':
    tiles, tilemap = encode(draw())
    Path('tiles.bin').write_bytes(tiles)
    Path('map.bin').write_bytes(tilemap)
