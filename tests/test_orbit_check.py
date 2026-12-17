from pathlib import Path
import tempfile
import unittest

from tools.orbit_check import VIDEO_BYTES, read_game, ship_x


class OrbitTests(unittest.TestCase):
    def test_red_position(self):
        frame = bytearray(VIDEO_BYTES)
        screen = memoryview(frame).cast("H")
        screen[10] = 0xf800  # HUD red must not count
        self.assertIsNone(ship_x(frame))
        screen[193*256 + 149] = 0xf800
        self.assertEqual(ship_x(frame), 149)
        with self.assertRaises(ValueError):
            ship_x(frame[:-1])

    def test_refuse_non_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "invalid.sfc")
            for size in (0, 1024, 32768, 32769):
                path.write_bytes(bytes(size))
                with self.assertRaises(ValueError):
                    read_game(path)
            link = Path(tmp, "link.sfc")
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                read_game(link)

    def test_terminal_ink_and_shape(self):
        from tools.orbit_check import terminal
        frame = bytearray(VIDEO_BYTES)
        screen = memoryview(frame).cast("H")
        # Hand-drawn W/I/N in the observed 4x5 grid with single-cell spaces.
        rows = ("1001 1110 1001", "1001 0100 1101", "1001 0100 1011",
                "1111 0100 1001", "0110 1110 1001")
        for row, bits in enumerate(rows):
            for column, bit in enumerate(bits):
                if bit == "1":
                    screen[(80+row*3)*256 + 106+column*3] = 0x57fd
        terminal(frame, "win")
        with self.assertRaises(ValueError):
            terminal(frame, "loss")
        screen[80*256 + 106] = 0xfc49
        with self.assertRaises(ValueError):
            terminal(frame, "win")
