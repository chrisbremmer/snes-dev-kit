#!/bin/sh
set -eu
out=${1:?Usage: examples/build.sh OUTPUT.sfc}
src=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$(dirname "$out")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 "$src/art.py" "$tmp"
ca65 --bin-include-dir "$tmp" -o "$tmp/game.o" "$src/game.s"
ld65 -C "$src/lorom.cfg" -o "$tmp/game.bin" "$tmp/game.o"
python3 - "$tmp/game.bin" "$out" <<'PY'
from pathlib import Path
import struct, sys
rom = bytearray(Path(sys.argv[1]).read_bytes())
assert len(rom) == 32768 and rom[0x7fdc:0x7fe0] == b'\xff\xff\0\0'
checksum = sum(rom) & 65535
struct.pack_into('<HH', rom, 0x7fdc, checksum ^ 65535, checksum)
Path(sys.argv[2]).write_bytes(rom)
PY
