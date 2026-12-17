# Cartridge inspection

`tools.cartridge.inspect_rom(data)` accepts immutable bytes, checks this SDK's narrow cartridge profile and returns a JSON-ready dictionary. Catch `ValueError` for unsupported or malformed inputs. Cap reads at `MAX_ROM_SIZE + 1` bytes to detect oversize files. Never use a title as a path or command. The digest identifies the exact inspected bytes.

The profile follows the [example layout](../examples/lorom.cfg), [LoROM header example](https://wiki.superfamicom.org/writing-the-header) and [mapper reference](https://github.com/mrehkopf/sd2snes/blob/v1.12.0/src/smc.c). Accept headerless power-of-two images from 32 KiB to 4 MiB, a printable ASCII title at $7FC0, map $20, cartridge type and SRAM zero, matching size code, destination $01 and reset address $8000–$FFBF. The two checksum words must complement each other. For this size profile the checksum is the low 16 bits of the byte sum including those words. Other formats may be valid elsewhere.

Report fields include `sha256`, `size` in bytes, `title`, `header` with numeric offsets and fields, and `resources` with bank count, bank size, SRAM bytes and the consecutive $FF bytes immediately before the header. The latter is an observation only. Use a linker map to establish actual free space. No inference about code safety, runtime memory, gameplay or physical compatibility follows from these checks.

Run `python3 -m unittest discover -s tests -p test_cartridge.py` from the checkout root. Fixtures cover both size boundaries, malformed headers with valid checksums, accidental copier prefixes and corrupt data. The [Reef Run baseline](../STATUS.md) is the only game checked here.
