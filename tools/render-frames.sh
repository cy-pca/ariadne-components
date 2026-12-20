#!/usr/bin/env bash
# tools/render-frames.sh: the earth component's terminal globe, components/earth/frames/, rendered
# from its own scene by arigl.
#
#   tools/render-frames.sh [ARIGL]        # ARIGL defaults to arigl on PATH
#
# ari has no GL, so in a plain terminal earth_view.ari shows these pictures instead of its scene:
# 24 frames a turn, 15 degrees apart (earth_<k>.jpg is the turn k * 15), each 384 x 384, drawn as
# arigl --terminal draws the scene (its offscreen renderer, at a kitty terminal's pixels), so
# there is no window chrome in them. Run it again after changing the scene or its textures; it
# needs a display or EGL, as arigl's snapshots do.
set -euo pipefail

arigl=${1:-arigl}
here=$(cd "$(dirname "$0")/.." && pwd)
doc=$here/components/earth_view.ari
out=$here/components/earth/frames
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$out"

for k in $(seq 0 23); do
  "$arigl" snapshot --terminal --graphics kitty --cell-size 10x20 --width 48 --height 24 \
    --frames 30 --png "$tmp/earth_$k.png" "$doc" --start $((k * 15)) --spin 0 >/dev/null 2>"$tmp/log"
  [ -s "$tmp/earth_$k.png" ] || { cat "$tmp/log" >&2; echo "render-frames: frame $k failed" >&2; exit 1; }
  python3 -P -c 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").save(sys.argv[2], quality=85, optimize=True)' \
    "$tmp/earth_$k.png" "$out/earth_$k.jpg"
done
du -ch "$out"/earth_*.jpg | tail -1
