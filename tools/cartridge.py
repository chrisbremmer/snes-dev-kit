"""Structural checks for plain headerless NTSC-U SlowROM LoROM images."""
import hashlib
import struct

BANK_SIZE = 0x8000
MAX_ROM_SIZE = 4 * 1024 * 1024
HEADER = 0x7FC0


def inspect_rom(data: bytes, *, allow_sram=False) -> dict:
    """Return JSON-ready facts or raise ValueError for an unsupported image."""
    if not isinstance(data, bytes):
        raise ValueError("Expected immutable ROM bytes")
    size = len(data)
    if not BANK_SIZE <= size <= MAX_ROM_SIZE or size & (size - 1):
        raise ValueError("Expected a power-of-two ROM size from 32 KiB to 4 MiB without a copier header")

    raw_title = data[HEADER:HEADER + 21]
    if not raw_title.strip() or not all(32 <= ch <= 126 for ch in raw_title):
        raise ValueError("Expected a nonblank 21-byte printable ASCII title")
    mode, cart, exponent, ram, region = data[0x7FD5:0x7FDA]
    if mode != 0x20:
        raise ValueError("Expected SlowROM LoROM map mode $20")
    experiment = allow_sram is True and (size, cart, ram) == (BANK_SIZE, 2, 1)
    if (cart or ram) and not experiment:
        raise ValueError("Only ROM-only cartridges without SRAM are supported")
    if exponent != size.bit_length() - 11:
        raise ValueError("Header ROM size disagrees with file length")
    if region != 1:
        raise ValueError("Expected destination $01 (NTSC-U)")

    reset, = struct.unpack_from("<H", data, 0x7FFC)
    if not 0x8000 <= reset < 0xFFC0:
        raise ValueError("Reset vector must address bank 0 ROM before the header")
    complement, checksum = struct.unpack_from("<HH", data, 0x7FDC)
    if checksum ^ complement != 0xFFFF:
        raise ValueError("Invalid checksum complement")
    if sum(data) & 0xFFFF != checksum:
        raise ValueError("ROM checksum mismatch")

    # The template fills unused space before the header with $FF. Real
    # instructions and assets may also end in $FF, so this is not free space.
    ff_run = HEADER - len(data[:HEADER].rstrip(b"\xff"))
    return {
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": size,
        "title": raw_title.decode("ascii").rstrip(),
        "header": {
            "offset": HEADER, "mapper": "LoROM", "map_mode": mode,
            "cartridge_type": cart, "destination": region,
            "rom_size_code": exponent, "reset": reset,
            "checksum": checksum, "complement": complement,
        },
        "resources": {
            "bank_bytes": BANK_SIZE, "banks": size // BANK_SIZE,
            "sram_bytes": 2048 if experiment else 0, "bank0_preheader_ff_run_bytes": ff_run,
        },
    }
