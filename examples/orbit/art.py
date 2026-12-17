"""Orbit Drop. Draw original art and encode SNES planar tiles."""
import struct
import sys
from pathlib import Path

HEX = '0123456789abcdefABCDEF'
colors = ('080d29 101639 1e2059 343075 684090 c65e9b ff884f ffd46e '
          'fff8da 54f8ef 2ab2ce 28709b a7bcea 6276af 394675 ff0000')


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
    if data not in tiles:
        if len(tiles) >= 256:
            raise ValueError("Exceeded 256 unique background tiles including blank")
        tiles.append(data)
    return tiles.index(data)


FONT = {
    'A':'69f99', 'B':'e9e9e', 'C':'78887', 'D':'e999e', 'E':'f8e8f',
    'G':'78b97', 'H':'99f99', 'I':'e444e', 'L':'8888f', 'N':'9db99',
    'O':'69996', 'P':'e9e88', 'R':'e9e99', 'S':'7861e', 'T':'f2222',
    'U':'99996', 'W':'999f6', '3':'e161e', ' ':'00000',
}


def sky(x, y):
    # Tileable star fields and a lavender atmosphere.
    c = 1 + int(y >= 128) + int(y >= 152) + int(y >= 168) + int(y >= 176)
    if (x % 64, y % 64) in ((27,13), (51,42), (4,28), (37,57)):
        c = 13
    if (x % 64, y % 64) in ((13,51), (40,27)):
        c = 8
    # Ringed planet. The ellipse crosses in front of the lower hemisphere.
    dx, dy = x-128, y-106
    depth = dy*3+dx
    ring = dx*dx + depth*depth
    if 1270 <= ring < 1800:
        c = 5
    if dx*dx + dy*dy < 28**2:
        c = 6 if dx > -12 else 5
        if dy+dx//4 < -10:
            c = 7
        if dy+dx//4 in (3,4,11,12,13):
            c = 5
        if (dx-6)**2 + (dy+4)**2 > 28**2:
            c = 4
    if 1270 <= ring < 1800 and depth > 0:
        c = 8 if ring < 1450 else 7
    if y >= 182:
        if y >= 192-abs(16-x%32):
            c = 4
        if y >= 201-abs(16-(x+10)%32):
            c = 2
        if y >= 204:
            c = 11 if y in (204,207) or x%16 == 0 else 1
    return format(c, 'x')


def generate():
    tiles = [blank]
    assets = {'pal': palette_data(colors.split())}

    def save(name, rows):
        screen = [tile(tiles, t) for t in split(rows)]
        assets[name] = struct.pack('<1024H', *(screen + [0]*128))

    save('space', [''.join(sky(x,y) for x in range(256)) for y in range(224)])
    for name, labels in {
        'title': [(32,'ORBIT DROP',4,'8'), (64,'CATCH 3',1,'9'), (152,'PRESS START',2,'7')],
        'play': [(4,'CATCH 3',1,'9')],
        'pause': [(80,'PAUSE',3,'8'), (152,'PRESS START',2,'7')],
        'win': [(80,'WIN',3,'9'), (152,'SELECT',2,'7')],
        'loss': [(80,'LOST',3,'6'), (152,'SELECT',2,'7')],
    }.items():
        rows = ['0'*256 for _ in range(224)]
        for top,text,zoom,ink in labels:
            width = len(text)*5*zoom
            x = (256-width)//2
            if x < 4 or top < 3 or top+5*zoom+3 > 224:
                raise ValueError('Text exceeds visible screen')
            for y in range(-3, 5*zoom+3):
                line = '1'*width
                if 0 <= y < 5*zoom:
                    shade = ('8889a'[y//zoom] if zoom == 4 else ink)
                    line = ''.join(''.join((shade if int(FONT[c][y//zoom],16)&bit else '1')
                                             *zoom for bit in (8,4,2,1))+'1'*zoom for c in text)
                rows[top+y] = '0'*(x-4)+'1111'+line+'1111'+'0'*(256-x-width-4)
        save(name, rows)
    assets['bg'] = b''.join(tiles)
    ship = """
0000000990000000
0000009889000000
0000098aa9900000
0c0009aaab9000c0
0800cbbbbbbc0080
08c08cccccc80c80
0888888888888880
0cdd8ffffff8ddc0
00eddfffffffdee0
000eeddddddee000
0000eebbbbee0000
0000067007600000
0000066006600000
0000005005000000
0000000000000000
0000000000000000
""".split()
    cargo = """
0000000660000000
0000006776000000
0000067887600000
0000678888760000
0006788778876000
0067887997887600
0678879999788760
6788799889978876
6788799889978876
0678879999788760
0067887997887600
0006788778876000
0000678888760000
0000067887600000
0000006776000000
0000000660000000
""".split()
    objects = [blank]*32
    for i,frame in enumerate((ship, ship[:13]+ship[11:14], cargo,
                              [s.replace('7','8') for s in cargo])):
        if len(frame) != 16 or any(len(row) != 16 for row in frame):
            raise ValueError('Expected 16x16 object')
        for j,data in zip((0,1,16,17), split(frame)):
            objects[i*2+j] = data
    assets['obj'] = b''.join(objects)
    return assets


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, data in generate().items():
        (out / name).write_bytes(data)
