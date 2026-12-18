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

    def __init__(self, name, rom_bytes, *, allow_sram=False):
        if name not in cores or len(rom_bytes) != 32768:
            raise ValueError("Expected a known emulator and 32 KiB ROM")
        self.info = inspect_rom(rom_bytes, allow_sram=allow_sram)
        self._save_size = self.info["resources"]["sram_bytes"]
        if self._save_size not in (0, 2048):
            raise ValueError("Unsupported SRAM size")
        self._started = False
        if Emulator._loaded:
            raise RuntimeError("Use a new process for another ROM or core")
        if __package__:
            from .readiness import native_paths
        else:
            from readiness import native_paths
        core, host = native_paths(name)
        Emulator._loaded = True
        self.rom = rom_bytes
        self.core = c.CDLL(str(core), mode=c.RTLD_GLOBAL)
        self.host = c.CDLL(str(host))
        self.host.boot.argtypes = [c.c_char_p]
        self.host.step.argtypes = [c.c_uint, c.c_void_p]
        self.rate = self.host.boot(self.rom)
        if self.rate <= 0:
            raise RuntimeError("Emulator rejected ROM")
        self.buf = c.create_string_buffer(VIDEO_SIZE + 8192)

    def _copy_sram(self, buffer, restore):
        try:
            copy = self.host.copy_sram
        except AttributeError as exc:
            raise RuntimeError("Rebuild the SRAM host with tools/setup.sh") from exc
        copy.argtypes = [c.c_void_p, c.c_size_t, c.c_int]
        if not copy(buffer, self._save_size, restore):
            raise RuntimeError("Emulator SRAM unavailable or inconsistent with cartridge")

    def save_bytes(self) -> bytes:
        buffer = c.create_string_buffer(self._save_size)
        self._copy_sram(buffer, False)
        return buffer.raw

    def load_save(self, data: bytes):
        if self._started:
            raise RuntimeError("Restore SRAM before the first step")
        if not self._save_size or type(data) is not bytes or len(data) != self._save_size:
            raise ValueError("Expected exact SRAM bytes for a save-enabled cartridge")
        self._copy_sram(c.create_string_buffer(data, self._save_size), True)

    def step(self, mask):
        if type(mask) is not int or not 0 <= mask <= 0xfff:
            raise ValueError("Expected a 12-bit controller mask")
        self._started = True
        size = self.host.step(mask, self.buf)
        if not VIDEO_SIZE <= size <= len(self.buf) or size % 4:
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
