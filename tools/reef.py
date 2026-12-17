"""Reef Run local emulator and regression driver. Run from repository root."""
import ctypes as c
import hashlib
import json
import platform
import struct
import subprocess
import sys
import zlib
from pathlib import Path

cores = {'snes9x': 'snes9x/libretro/snes9x_libretro.dylib',
         'bsnes': 'bsnes-mercury/bsnes_mercury_accuracy_libretro.dylib'}
if len(sys.argv) not in (2,3) or sys.argv[1] not in ('play','test') or (
        len(sys.argv)==3 and sys.argv[2] not in cores):
    sys.exit('Usage: python3 tools/reef.py {test|play} [bsnes|snes9x]')
name = sys.argv[2] if len(sys.argv) > 2 else 'bsnes'
core = Path('toolchains') / cores[name]
rom = Path('build/reef.sfc').read_bytes()
digest = hashlib.sha256(rom).hexdigest()
inv, check = struct.unpack_from('<HH', rom, 0x7fdc)
reset = struct.unpack_from('<H', rom, 0x7ffc)[0]
if not (len(rom) == 32768 and rom[0x7fc0:0x7fd5].rstrip() == b'REEF RUN'
        and rom[0x7fd5:0x7fd9] == bytes([32, 0, 5, 0])
        and check == sum(rom) % 65536 and inv ^ check == 65535
        and 0x8000 <= reset < 0xffc0):
    raise ValueError("Invalid Reef Run LoROM header, reset vector or checksum")

emulator = c.CDLL(str(core.resolve()), mode=c.RTLD_GLOBAL)
host = c.CDLL(str(Path('build/core.dylib').resolve()))
rate = host.boot(rom)
if rate <= 0:
    raise RuntimeError("Emulator rejected ROM")
buf = c.create_string_buffer(256*224*2 + 8192)
print(name, rate, digest, flush=True)

def step(mask):
    size = host.step(mask, buf)
    return buf[:size]

def png(raw):
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag+data))
    pixels = memoryview(raw)[:256*224*2].cast('H')
    rows = bytearray()
    red = []
    for i, p in enumerate(pixels):
        if i % 256 == 0:
            rows.append(0)
        r, g, b = (p >> 11)*255//31, ((p >> 5)&63)*255//63, (p&31)*255//31
        rows.extend((r,g,b))
        if r > 220 and g < 48 and b < 48:
            red.append(i % 256)
    header = struct.pack('>IIBBBBB',256,224,8,2,0,0,0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR',header) + chunk(b'IDAT',zlib.compress(rows))
            + chunk(b'IEND',b'')), min(red, default=None)

def test():
    out = Path('artifacts') / digest / name
    out.mkdir(parents=True, exist_ok=True)
    (out/'reef.sfc').write_bytes(rom)
    trace = []
    pcm = bytearray()
    def run(label, mask, count):
        for _ in range(count):
            frame = step(mask)
            pcm.extend(frame[114688:])
        if not frame:
            raise RuntimeError("No progressive video")
        data, x = png(frame)
        (out / (label+'.png')).write_bytes(data)
        trace.append([label, mask, count, x, hashlib.sha256(data).hexdigest()])
        print(label, x)
        return x
    run('title',0,100)
    run('start',8,3)
    x = run('idle',0,20)
    y = run('right',128,20)
    z = run('stop',0,10)
    run('pause',8,3)
    paused = run('blocked',128,15)
    run('resume',8,3)
    run('first',128,60)
    run('second',80,32)
    run('turn',96,32)
    run('third',32,24)
    win = run('win',0,30)
    win_hash = trace[-1][-1]
    frozen = run('won',128,15)
    run('select',4,3)
    reset_x = run('reset',0,10)
    peak = max(map(abs,memoryview(pcm).cast('h')))
    import wave
    with wave.open(str(out/'game.wav'),'wb') as wav:
        wav.setparams((2,2,rate,0,'NONE',''))
        wav.writeframes(pcm)
    def command(*args):
        return subprocess.check_output(args,stderr=subprocess.STDOUT,text=True).strip()
    binaries = [core,Path('build/core.dylib'),Path('toolchains/cc65/bin/ca65'),
                Path('toolchains/cc65/bin/ld65')]
    report = dict(rom_sha256=digest, checksum=hex(check), reset=hex(reset),
                  command=sys.argv, platform=platform.platform(), python=platform.python_version(),
                  clang=command('clang','--version').splitlines()[0],
                  tools={p.name:command(str(p),'-V') for p in binaries[2:]},
                  revisions={d:command('git','-C','toolchains/'+d,'rev-parse','HEAD')
                             for d in ('cc65',cores[name].split('/')[0])},
                  sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in binaries+[out/'game.wav']},
                  rate=rate,peak=peak,columns=['scene','pad','frames','red_x','png_sha256'],
                  trace=trace)
    (out/'trace.json').write_text(json.dumps(report,indent=2))
    print('PCM peak',peak)
    # Reviewed YOU WIN capture on the pinned Mac stack.
    if win_hash != 'edcce9ad3109ffdb8464e5307a107e4aae17716fd84d9cdd463e51f9dce8a827':
        raise RuntimeError("Review changed win.png before updating reference")
    if (x != 35 or y not in (73,75) or z != 75 or paused != z or
            win != 66 or win != frozen or reset_x != x or peak < 100):
        raise RuntimeError("Unexpected movement or audio")

if sys.argv[1:] and sys.argv[1] == 'test':
    test()

def play():
    from http.server import BaseHTTPRequestHandler, HTTPServer
    import secrets
    token = secrets.token_urlsafe()
    page = Path('tools/play.html').read_text().replace('RATE',str(rate)).replace('DIGEST',digest[:12])
    class Handler(BaseHTTPRequestHandler):
        timeout = 3

        def log_message(self,*args):
            pass

        def send(self, data, mime):
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path != '/' or self.headers.get('Host') != hostport:
                return self.send_error(404)
            self.send(page.encode(),'text/html; charset=utf-8')

        def do_POST(self):
            if (self.headers.get('Origin') != 'http://'+hostport or
                self.headers.get('Host') != hostport or
                self.headers.get('X-Session') != token or
                self.path != '/' or self.headers.get('Content-Length') != '1'):
                return self.send_error(403)
            pad = self.rfile.read(1)
            if not pad:
                return self.send_error(400)
            self.send(step(pad[0]),'application/octet-stream')

    with HTTPServer(('127.0.0.1',0),Handler) as server:
        hostport = '127.0.0.1:'+str(server.server_port)
        print('http://'+hostport+'/#'+token,flush=True)
        server.serve_forever()

if sys.argv[1:] and sys.argv[1] == 'play':
    play()
