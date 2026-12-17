#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p toolchains build
cd toolchains
fetch_source() {
  if [ ! -d "$1/.git" ]; then
    git init -q "$1"
  fi
  if ! git -C "$1" rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C "$1" fetch --depth 1 "https://github.com/$2.git" "$3"
    git -C "$1" checkout -q --detach "$3"
  fi
  test "$(git -C "$1" rev-parse HEAD)" = "$3"
  git -C "$1" fsck
  git -C "$1" diff --quiet HEAD --
}
fetch_source cc65 cc65/cc65 02647328e9d19ca765c3b209f619b0320335f2f0
fetch_source bsnes-mercury libretro/bsnes-mercury 79d7f9de218b6ffa65a80bbdc5828532bc239232
make -C cc65 -j4 ca65 ld65
make -C bsnes-mercury -j4 PROFILE=accuracy
if [ "${1:-}" = --both ]; then
  fetch_source snes9x libretro/snes9x af870e0e46e02c64818d02db221040cc06d4aafc
  make -C snes9x/libretro -j4
fi
host=$(mktemp -d ../build/host.XXXXXXXX)
clang -Wall -O2 -dynamiclib -undefined dynamic_lookup -I bsnes-mercury/target-libretro ../tools/core.c -o "$host/core.dylib"
mv -f "$host/core.dylib" ../build/core.dylib
rmdir "$host"
