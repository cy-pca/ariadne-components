#!/usr/bin/env bash
# tests/web.sh: the earth as a web page, in headless Chromium.
#
#   tests/web.sh ARIGL_WEB_SHARE PLAYWRIGHT_PREFIX
#
# ARIGL_WEB_SHARE is the arigl-web package's page (<prefix>/share/arigl-web); PLAYWRIGHT_PREFIX a
# cvcpkg prefix with playwright, nodejs22 and playwright-chromium-headless-shell. Stages the page
# (web/stage.sh) and serves it from 127.0.0.1, then in Chromium (WebGL2 on its software
# rasterizer, through VTK's low-memory mapper, as every browser draws it):
#
#  - the page fetches the document set and runs apps/earth/main.ari, with no page error;
#  - the globe is drawn as the main screen: a lit globe with ocean and cloud, under a dark sky
#    (tests/check_png.py), kept as web.png in $EARTH_TEST_OUT;
#  - zoomed (the page's ?arg= on to the globe: --framing zoom over New Zealand): the ground fills
#    the view (web-zoom.png);
#  - today's clouds come in, from a stand-in for GIBS: the staged component's GIBS origin is the
#    page's own, which serves tests/gibs_standin.py's map (cloud over the north, clear sky over
#    the south) at GIBS's path for every day, so the check never reaches GIBS itself. Skipped
#    when the page's arigl has no raster-paint (libcvc after 4.0.21);
#  - the relief tiers, zoomed: the page's data store asks the page's own origin for their packages
#    (CVCPKG_URL, the staged config's env), which serves tests/registry_standin.py's packages (tiles
#    cut from the atlas, tinted by tier) as the registry's own files, so no check reaches
#    cvcpkg.org: the ground is drawn from their tiles (web-tiers.png), where the same zoom with
#    --no-tiers is the atlas's (web-zoom.png). Skipped when the page's arigl has no cvcpkg:// scene
#    files (libcvc after 4.0.21).
set -uo pipefail

[[ $# -eq 2 ]] || { echo "usage: $0 ARIGL_WEB_SHARE PLAYWRIGHT_PREFIX" >&2; exit 2; }
page=$1 pw=$(cd "$2" && pwd)
ARIGL=${ARIGL:-/bin/true} # lib.sh wants a host; this test runs none of its own
export ARIGL
# shellcheck source=tests/lib.sh
. "$(dirname "$0")/lib.sh"

site=$work/site
bash "$root/web/stage.sh" "$page" "$site" >"$out/web-stage.txt" 2>&1 || { fail "web: staging the page" "$out/web-stage.txt"; finish; exit 1; }
port=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
# the stand-in for GIBS, on the page's origin (http.server leaves out the query)
sed -i "s#https://gibs.earthdata.nasa.gov#http://127.0.0.1:$port#" "$site/components/earth_view.ari"
mkdir -p "$site/wms/epsg4326/best"
python3 -P "$root/tests/gibs_standin.py" make "$site/wms/epsg4326/best/wms.cgi" >"$out/web-standin.txt" 2>&1 ||
  fail "web: making GIBS's stand-in" "$out/web-standin.txt"
paint=
grep -qa 'raster-paint' "$page/arigl.wasm" && paint=1
# the relief tiers' packages, at the version the component pins, from the page's own origin
tiers=
grep -qa 'its package is still being fetched' "$page/arigl.wasm" && tiers=1
tiers_ver=$(sed -n 's#.*cvcpkg://cy-pca/earth-relief-l{lvl}@\([^/]*\)/share/.*#\1#p' "$root/components/earth_view.ari" | head -1)
python3 -P "$root/tests/registry_standin.py" fixture "$work/registry" "$tiers_ver" \
  "$root/components/earth/textures/earth_atlas.jpg" >"$out/web-registry.txt" 2>&1
cp -R "$work/registry/v1" "$site/"
python3 -P - "$site/ariadne.config.json" <<'EOF'
import json, sys
c = json.load(open(sys.argv[1]))
c["env"] = dict(c.get("env") or {}, CVCPKG_URL="{origin}")
json.dump(c, open(sys.argv[1], "w"), indent=2)
EOF
python3 -m http.server "$port" --bind 127.0.0.1 --directory "$site" >"$out/web-server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null; rm -rf "$work"' EXIT
for _ in $(seq 50); do curl -fs -o /dev/null "http://127.0.0.1:$port/" && break; sleep 0.1; done

"$pw/bin/node" "$root/tests/web_shot.js" "$pw" "http://127.0.0.1:$port/" "$out/web.png" 45 800x500 \
  >"$out/web-console.txt" 2>"$out/web-shot.err"
if [ -s "$out/web.png" ]; then pass "web: the page ran ($(head -1 "$out/web-console.txt"))"; else fail "web: no picture" "$out/web-shot.err"; fi
check "web: it fetched the document set and ran it" "$out/web-console.txt" "/apps/earth/main.ari:" "file(s) from"
check_not "web: no page error, no failed load" "$out/web-console.txt" "[pageerror]" "failed to load" "Shader" "ERR|"
check_png "web: the globe as the main screen, in the browser" "$out/web.png" \
  --box 0.3,0.1,0.7,0.9 --min-earth 0.22 --min-cloud 0.005
# today's clouds, from the stand-in (it answers every request for a day's map)
if [ -z "$paint" ]; then
  skip "web: today's clouds: this arigl-web has no raster-paint (libcvc after 4.0.21)"
  check_not "web: ... and asks GIBS's stand-in nothing" "$out/web-server.log" "GET /wms/"
else
  check "web: today's clouds: three days asked of the stand-in" "$out/web-server.log" "GET /wms/epsg4326/best/wms.cgi?" "&TIME="
  python3 -P - "$out/web.png" >"$work/hemi.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
h, w, _ = a.shape
cloud = (a @ np.array([0.299, 0.587, 0.114]) > 90) & (a.max(axis=2) - a.min(axis=2) < 45)
north = cloud[int(0.15 * h):int(0.33 * h), int(0.40 * w):int(0.60 * w)].mean()
south = cloud[int(0.50 * h):int(0.85 * h), int(0.40 * w):int(0.60 * w)].mean()
print(f"cloud over the north {north:.3f}, over the south {south:.3f}")
sys.exit(0 if north > 0.25 and north > 2.5 * south else 1)
EOF
  if [ $? = 0 ]; then pass "web: today's clouds in the packaged days' place ($(tail -1 "$work/hemi.txt"))"
  else
    # what the page said about them (its console: the document's warnings, the host's errors)
    grep -i -E 'warn|error|live|raster|paint|stream|\[http ' "$out/web-console.txt" | head -30 >>"$work/hemi.txt"
    grep -E 'GET /wms/' "$out/web-server.log" | head -6 >>"$work/hemi.txt"
    fail "web: today's clouds are not drawn" "$work/hemi.txt"
  fi
fi

# zoomed, the page's own arguments (?arg=) passed on to the globe: low over New Zealand, the atlas
# alone (--no-tiers)
zoom="?arg=--time&arg=1797638400&arg=--spin&arg=0&arg=--weather&arg=0&arg=--framing&arg=zoom&arg=--place&arg=-43.5,170.5"
"$pw/bin/node" "$root/tests/web_shot.js" "$pw" "http://127.0.0.1:$port/$zoom&arg=--no-tiers" "$out/web-zoom.png" 45 800x500 \
  >"$out/web-zoom-console.txt" 2>"$out/web-zoom-shot.err"
if [ -s "$out/web-zoom.png" ]; then pass "web: the zoomed page ran"; else fail "web: no zoomed picture" "$out/web-zoom-shot.err"; fi
check_not "web: ... no page error, no failed load" "$out/web-zoom-console.txt" "[pageerror]" "failed to load" "Shader" "ERR|"
# (the open sea is a dark navy, as photographs show it: lit globe 0.35 of the view at least)
check_png "web: the zoom framing in the browser" "$out/web-zoom.png" \
  --box 0,0.1,1,1 --min-earth 0.35 --min-blue 0.2 --max-corner -1

# ... and with the relief tiers, from the stand-in registry on the page's origin
if [ -z "$tiers" ]; then
  skip "web: the relief tiers: this arigl-web has no cvcpkg:// scene files (libcvc after 4.0.21)"
else
  # Smaller than the other shots: a frame drawn from the tiles takes minutes on the runner's
  # software rasterizer (its cost is the pixels'), and it timed out now and then at 800 x 500.
  # Once more if it still does.
  for try in 1 2; do
    "$pw/bin/node" "$root/tests/web_shot.js" "$pw" "http://127.0.0.1:$port/$zoom" "$out/web-tiers.png" 60 560x350 \
      >"$out/web-tiers-console.txt" 2>"$out/web-tiers-shot.err"
    [ -s "$out/web-tiers.png" ] && break
    cp "$out/web-tiers-shot.err" "$out/web-tiers-shot-$try.err"
  done
  if [ -s "$out/web-tiers.png" ]; then pass "web: the zoomed page with the relief tiers ran"; else fail "web: no picture with the tiers" "$out/web-tiers-shot.err"; fi
  check_not "web: ... no page error, no failed load" "$out/web-tiers-console.txt" "[pageerror]" "failed to load" "Shader" "ERR|"
  check "web: ... their packages asked of the page's origin" "$out/web-server.log" "GET /v1/packages/earth-relief-l1/latest?"
  for png in web-zoom web-tiers; do
    want=--min; [ "$png" = web-zoom ] && want=--max
    # the shares of the ground's pixels (--ground: no tile's tint shows on the open sea's navy)
    lim=0.15; [ "$png" = web-zoom ] && lim=0.01
    if python3 -P "$root/tests/tier_tint.py" "$out/$png.png" --box 0,0.1,1,1 --ground "$want" "any=$lim" >"$work/tint.txt" 2>&1; then
      pass "web: $png: $([ "$png" = web-zoom ] && echo "the atlas alone" || echo "the ground drawn from the tiers' tiles") ($(tail -1 "$work/tint.txt"))"
    else
      fail "web: $png: the tiers' tint" "$work/tint.txt"
    fi
  done
fi

finish
