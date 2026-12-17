"""Reef Run. Draw original art and encode SNES planar tiles."""
import sys
from pathlib import Path

if __package__:
    from .graphics import background, blank, map_data, object_sheet, palette_data, split, tile
else:
    from graphics import background, blank, map_data, object_sheet, palette_data, split, tile

colors = ('091636 102453 163369 19477b 206594 2a95ad 65d9d4 bffff2 '
          'ffe483 ff9d47 ff0000 c03553 773668 291d49 fffcf1 ff7580')


def generate():
    assets = {"pal": palette_data(colors.split())}
    tiles = [blank]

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
    assets['sea'] = background(tiles, sea)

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
            if not text or len(text) > 32 or scale not in (1, 2, 3):
                raise ValueError("Text must have 1..32 characters at scale 1..3")
            if any(c != ' ' and c not in font for c in text):
                raise ValueError("Unsupported font character")
            pixels = [''.join(''.join(('8' if int(font.get(c,'00000')[y],16)&bit
                                       else '0')*scale for bit in (8,4,2,1))+'0'*scale
                              for c in text) for y in range(5) for _ in range(scale)]
            w = (len(pixels[0])+17)//16*2
            art = ['d'*(8*w)] + [s.replace('0','d').center(w*8,'d') for s in pixels]
            art += ['d'*(w*8)]*((-len(art))%8)
            if top < 0 or top + len(art)//8 > 28:
                raise ValueError("Text exceeds visible screen")
            for i,t in enumerate(split(art)):
                screen[(top+i//w)*32+16-w//2+i%w] = tile(tiles, t)
        assets[name] = map_data(screen, tiles)
    assets['bg'] = b''.join(tiles)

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
    swimming = ['000'+s[3:] if y in (5,6,9,10) else s.replace('99','ff')
                for y,s in enumerate(fish)]
    assets['obj'] = object_sheet((fish, swimming, star, [s.replace('8','e') for s in star]))
    return assets


if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name, data in generate().items():
        (out / name).write_bytes(data)
