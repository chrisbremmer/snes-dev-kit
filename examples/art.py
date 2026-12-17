"""Reef Run. Draw original art and encode SNES planar tiles."""
import struct
import sys
from pathlib import Path

out = Path(sys.argv[1])
colors = ('091636 102453 163369 19477b 206594 2a95ad 65d9d4 bffff2 '
          'ffe483 ff9d47 ff0000 c03553 773668 291d49 fffcf1 ff7580')
def bgr(color):
    return sum((int(color[i:i+2], 16) >> 3) << (5*i//2) for i in (0,2,4))

palette = struct.pack('<16H', *map(bgr, colors.split()))
(out/'pal').write_bytes(palette)

def encode(rows):
    assert len(rows) == 8 and all(len(row) == 8 for row in rows)
    return bytes(sum(((int(c,16) >> plane) & 1) << (7-x)
                     for x,c in enumerate(row))
                 for pair in (0,2) for row in rows for plane in (pair,pair+1))

def split(rows):
    return [encode([r[x:x+8] for r in rows[y:y+8]])
            for y in range(0,len(rows),8) for x in range(0,len(rows[0]),8)]

blank = bytes(32)
tiles = [blank]
def tile(data):
    if data not in tiles:
        tiles.append(data)
    return tiles.index(data)

def save(name, screen):
    (out/name).write_bytes(struct.pack('<1024H', *screen))

# Seamless reef silhouette, sunbeams, bubbles and branching coral.
sea = []
for y in range(224):
    row = ''
    for x in range(256):
        u = (x+y//3)%64
        col = max(1, 5-y//40) + int(y<80 and (u<7 or 11<=u<14))
        if y<4 and (x//4+y)%5<3:
            col = 7
        if y >= 194-abs(16-x%32):
            col = 2
        if y >= 212-abs(32-x%64)//2:
            col = 13
        dx,dy = x%64-24,210-y
        if (0<=dy<37 and abs(dx)<3 or
            9<=dy<=13 and -12<=dx<=13 or
            10<=dy<=23 and abs(abs(dx)-12)<3 or
            22<=dy<=26 and -8<=dx<=0 or
            23<=dy<=31 and abs(dx+8)<2):
            col = 12 if dy%14<11 else 15
        if (x%64-45)**2+(y%64-32)**2 in (8,9,10) or (x%64,y%64)==(48,24):
            col = 6
        row += format(col,'x')
    sea.append(row)
save('sea', [tile(t) for t in split(sea)] + [0]*128)

font = dict(zip('ACEFGHILNOPRSTUWY3', [
    '699f9','78887','f8e8f','f8e88','78b97','99f99','e444e','8888f',
    '9db99','69996','e9e88','e9ea9','7861e','e4444','99996','999f6',
    '99f44','e161e']))
for name, lines in {
    'title': [(8,'REEF RUN',3),(14,'GET 3 STARS',1),(17,'PRESS START',1)],
    'play': [(1,'GET 3 STARS',1)],
    'pause': [(10,'PAUSE',3),(16,'PRESS START',1)],
    'win': [(9,'YOU WIN',3),(16,'SELECT TO REPLAY',1)]
}.items():
    screen = [0]*1024
    for top,text,scale in lines:
        pixels = [''.join(''.join(('8' if int(font.get(c,'00000')[y],16)&bit
                                   else '0')*scale for bit in (8,4,2,1))+'0'*scale
                          for c in text) for y in range(5) for _ in range(scale)]
        w = (len(pixels[0])+17)//16*2
        art = ['d'*(8*w)] + [s.replace('0','d').center(w*8,'d') for s in pixels]
        art += ['d'*(w*8)]*((-len(art))%8)
        for i,t in enumerate(split(art)):
            screen[(top+i//w)*32+16-w//2+i%w] = tile(t)
    save(name, screen)
(out/'bg').write_bytes(b''.join(tiles))
assert len(tiles)<=256

fish = """
0000000000000000
0000000bbb000000
000000bffb000000
00000dddddddd000
0000dffffffffd00
d00dfaaaaaeeead0
bd0daaaaaaedded0
fddaaaaaaaedded0
fddaaa99aaeeead0
bd0daa899aaaaad0
d00dffaaaaaaad00
0000deeeeeeed000
00000ddddddd0000
0000000bb0000000
0000000000000000
0000000000000000
""".split()
star = """
0000000dd0000000
000000d88d000000
000000de8d000000
00000dee88d00000
00000de888d00000
ddddd888888ddddd
d8ee88888888889d
0d888888888889d0
00d8888888889d00
000d88888889d000
000d88888889d000
00d8888998889d00
00d8899dd9989d00
00d99dd00dd99d00
00ddd000000ddd00
0000000000000000
""".split()
objects = [blank]*32
for i,rows in enumerate((fish,['000'+s[3:] if y in (5,6,9,10) else s.replace('99','ff')
                              for y,s in enumerate(fish)],
                         star, [s.replace('8','e') for s in star])):
    for j,data in zip((0,1,16,17),split(rows)):
        objects[i*2+j] = data
(out/'obj').write_bytes(b''.join(objects))
