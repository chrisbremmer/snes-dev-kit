#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p toolchains build
cd toolchains
fetch_source() {
  if [ ! -d "$1/.git" ]; then
    git init -q "$1"
    git -C "$1" fetch --depth 1 "https://github.com/$2.git" "$3"
    git -C "$1" checkout -q --detach "$3"
  fi
  test "$(git -C "$1" rev-parse HEAD)" = "$3"
  git -C "$1" fsck
  git -C "$1" diff --quiet HEAD --
}
fetch_source cc65 cc65/cc65 02647328e9d19ca765c3b209f619b0320335f2f0
fetch_source snes9x libretro/snes9x af870e0e46e02c64818d02db221040cc06d4aafc
make -C cc65 -j4 ca65 ld65
make -C snes9x/libretro -j4
if [ "${1:-}" = --both ]; then
  fetch_source bsnes-mercury libretro/bsnes-mercury 79d7f9de218b6ffa65a80bbdc5828532bc239232
  make -C bsnes-mercury -j4 PROFILE=accuracy
fi
clang -Wall -O2 -dynamiclib -undefined dynamic_lookup -I snes9x/libretro ../tools/core.c -o ../build/core.dylib
