"""Shared progressive 256x224 host. Each native core requires its own process."""
import ctypes as c
from pathlib import Path
import struct
import zlib

if __package__:
    from .cartridge import inspect_rom
else:
    from cartridge import inspect_rom

ROOT = Path(__file__).resolve().parents[1]
VIDEO_SIZE = 256 * 224 * 2
cores = {'snes9x': 'snes9x/libretro/snes9x_libretro.dylib',
         'bsnes': 'bsnes-mercury/bsnes_mercury_accuracy_libretro.dylib'}


class Emulator:
    _loaded = False

    def __init__(self, name, rom_bytes):
        if name not in cores or len(rom_bytes) != 32768:
            raise ValueError("Expected a known emulator and 32 KiB ROM")
        self.info = inspect_rom(rom_bytes)
        if Emulator._loaded:
            raise RuntimeError("Use a new process for another ROM or core")
        Emulator._loaded = True
        self.rom = rom_bytes
        self.core = c.CDLL(str(ROOT / 'toolchains' / cores[name]), mode=c.RTLD_GLOBAL)
        self.host = c.CDLL(str(ROOT / 'build/core.dylib'))
        self.host.boot.argtypes = [c.c_char_p]
        self.host.step.argtypes = [c.c_uint, c.c_void_p]
        self.rate = self.host.boot(self.rom)
        if self.rate <= 0:
            raise RuntimeError("Emulator rejected ROM")
        self.buf = c.create_string_buffer(VIDEO_SIZE + 8192)

    def step(self, mask):
        if type(mask) is not int or not 0 <= mask <= 255:
            raise ValueError("Expected a single controller byte")
        size = self.host.step(mask, self.buf)
        if size and (not VIDEO_SIZE <= size <= len(self.buf) or size % 4):
            raise RuntimeError("Invalid frame size")
        return self.buf[:size]


def png(raw):
    if len(raw) < VIDEO_SIZE:
        raise ValueError('Incomplete frame')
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
