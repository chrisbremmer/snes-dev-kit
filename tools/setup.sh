#!/bin/sh
set -eu
unset CDPATH
cd "$(dirname "$0")/.."
case "$#:${1:-}" in
  0:|1:--both) ;;
  *) echo 'Usage: tools/setup.sh [--both]' >&2; exit 2 ;;
esac
mode=${1:-}

# Existing checkouts and intermediate build files must be trusted. Guard the
# paths this script selects, including dangling links, before invoking tools.
check_path() {
  if [ -L "$2" ] || { [ -e "$2" ] && ! test "$1" "$2"; }; then
    echo "Unexpected setup path: $2" >&2
    exit 1
  fi
}
check_paths() {
  check_path -d build
  check_path -f build/core.dylib
  check_path -d toolchains
  for dep in cc65 bsnes-mercury snes9x; do
    if [ "$dep" = snes9x ] && [ "$mode" != --both ]; then continue; fi
    check_path -d "toolchains/$dep"
    check_path -d "toolchains/$dep/.git"
  done
  check_path -d toolchains/cc65/bin
  check_path -f toolchains/cc65/bin/ca65
  check_path -f toolchains/cc65/bin/ld65
  check_path -d toolchains/bsnes-mercury/target-libretro
  check_path -f toolchains/bsnes-mercury/bsnes_mercury_accuracy_libretro.dylib
  if [ "$mode" = --both ]; then
    check_path -d toolchains/snes9x/libretro
    check_path -f toolchains/snes9x/libretro/snes9x_libretro.dylib
  fi
}
check_paths
mkdir -p toolchains build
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
fetch_source toolchains/cc65 cc65/cc65 02647328e9d19ca765c3b209f619b0320335f2f0
fetch_source toolchains/bsnes-mercury libretro/bsnes-mercury 79d7f9de218b6ffa65a80bbdc5828532bc239232
if [ "$mode" = --both ]; then
  fetch_source toolchains/snes9x libretro/snes9x af870e0e46e02c64818d02db221040cc06d4aafc
fi
check_paths
make -C toolchains/cc65 -j4 ca65 ld65
make -C toolchains/bsnes-mercury -j4 PROFILE=accuracy
if [ "$mode" = --both ]; then
  make -C toolchains/snes9x/libretro -j4
fi
check_paths
host=$(mktemp -d build/host.XXXXXXXX)
clang -Wall -O2 -dynamiclib -undefined dynamic_lookup -I toolchains/bsnes-mercury/target-libretro tools/core.c -o "$host/core.dylib"
check_paths
check_path -d "$host"
check_path -f "$host/core.dylib"
mv -f "$host/core.dylib" build/core.dylib
rmdir "$host"
