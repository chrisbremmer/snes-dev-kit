import hashlib
import struct
import unittest

from tools.cartridge import MAX_ROM_SIZE, inspect_rom


def fixture(size=32768):
    data = bytearray([255]) * size
    data[:3] = b"\x78\x80\xfe"
    data[0x7FC0:0x7FD5] = b"TEST".ljust(21)
    data[0x7FD5:0x7FDA] = bytes([32, 0, size.bit_length() - 11, 0, 1])
    data[0x7FFC:0x7FFE] = b"\x00\x80"
    return seal(data)


def seal(data):
    data[0x7FDC:0x7FE0] = b"\xff\xff\0\0"
    check = sum(data) % 65536
    struct.pack_into("<HH", data, 0x7FDC, 65535 - check, check)
    return bytes(data)


class CartridgeTests(unittest.TestCase):
    def test_sram_opt_in(self):
        for size, cart, ram in [(32768, 2, 1), (65536, 2, 1), (32768, 1, 1),
                                (32768, 2, 0), (32768, 2, 2), (32768, 0, 1)]:
            data = bytearray(fixture(size))
            data[0x7fd6], data[0x7fd8] = cart, ram
            rom = seal(data)
            with self.assertRaises(ValueError):
                inspect_rom(rom)
            if (size, cart, ram) == (32768, 2, 1):
                self.assertEqual(inspect_rom(rom, allow_sram=True)["resources"]["sram_bytes"], 2048)
            else:
                with self.assertRaises(ValueError):
                    inspect_rom(rom, allow_sram=True)

    def test_valid_sizes(self):
        for size in (32768, 65536, MAX_ROM_SIZE):
            data = fixture(size)
            report = inspect_rom(data)
            self.assertEqual(report["title"], "TEST")
            self.assertEqual(report["size"], size)
            self.assertEqual(report["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(report["header"]["reset"], 32768)
            self.assertEqual(report["resources"]["banks"], size // 32768)
            self.assertEqual(report["resources"]["bank0_preheader_ff_run_bytes"], 0x7FC0 - 3)

    def test_length(self):
        rom = fixture()
        for invalid in (b"", rom[:-1], bytes(512) + rom, rom * 3, bytes(MAX_ROM_SIZE + 1)):
            with self.assertRaisesRegex(ValueError, "ROM size"):
                inspect_rom(invalid)

    def test_header_even_with_valid_checksum(self):
        for offset, replacement, error in [
            (0x7FC0, b" " * 21, "title"), (0x7FC0, b"\x1b", "title"),
            (0x7FD5, b"\x21", "map mode"), (0x7FD6, b"\x01", "ROM-only"),
            (0x7FD7, b"\x06", "size"), (0x7FD8, b"\x01", "SRAM"),
            (0x7FD9, b"\x02", "destination"), (0x7FFC, b"\xff\x7f", "Reset"),
            (0x7FFC, b"\xc0\xff", "Reset"),
        ]:
            data = bytearray(fixture())
            data[offset:offset + len(replacement)] = replacement
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, error):
                inspect_rom(seal(data))

    def test_corruption(self):
        for offset, error in ((0, "checksum mismatch"), (0x7FDC, "complement")):
            data = bytearray(fixture())
            data[offset] ^= 1
            with self.assertRaisesRegex(ValueError, error):
                inspect_rom(bytes(data))
