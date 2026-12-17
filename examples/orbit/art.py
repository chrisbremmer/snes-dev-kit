"""Orbit Drop. Draw original art and encode SNES planar tiles."""
import sys
from pathlib import Path

if __package__:
    from ..graphics import background, blank, object_sheet, palette_data
else:
    from graphics import background, blank, object_sheet, palette_data

colors = ('080d29 101639 1e2059 343075 684090 c65e9b ff884f ffd46e '
          'fff8da 54f8ef 2ab2ce 28709b a7bcea 6276af 394675 ff0000')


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

    assets['space'] = background(tiles, [''.join(sky(x,y) for x in range(256)) for y in range(224)])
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
        assets[name] = background(tiles, rows)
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
    assets['obj'] = object_sheet((ship, ship[:13]+ship[11:14], cargo,
                                  [s.replace('7','8') for s in cargo]))
    return assets


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, data in generate().items():
        (out / name).write_bytes(data)
