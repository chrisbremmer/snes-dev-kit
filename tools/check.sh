#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/toolchains/cc65/bin:$PATH"
mkdir -p build
tmp=$(mktemp -d build/check.XXXXXX)
examples/build.sh "$tmp/a.sfc"
examples/build.sh "$tmp/b.sfc"
cmp "$tmp/a.sfc" "$tmp/b.sfc"
mv "$tmp/a.sfc" build/reef.sfc
python3 tools/reef.py test
if [ "${1:-}" = --both ]; then
    python3 tools/reef.py test snes9x
fi
