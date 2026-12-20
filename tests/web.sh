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
#    the view (web-zoom.png).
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

# zoomed, the page's own arguments (?arg=) passed on to the globe: low over New Zealand
zoom="?arg=--time&arg=1797638400&arg=--spin&arg=0&arg=--weather&arg=0&arg=--framing&arg=zoom&arg=--place&arg=-43.5,170.5"
"$pw/bin/node" "$root/tests/web_shot.js" "$pw" "http://127.0.0.1:$port/$zoom" "$out/web-zoom.png" 45 800x500 \
  >"$out/web-zoom-console.txt" 2>"$out/web-zoom-shot.err"
if [ -s "$out/web-zoom.png" ]; then pass "web: the zoomed page ran"; else fail "web: no zoomed picture" "$out/web-zoom-shot.err"; fi
check_not "web: ... no page error, no failed load" "$out/web-zoom-console.txt" "[pageerror]" "failed to load" "Shader" "ERR|"
check_png "web: the zoom framing in the browser" "$out/web-zoom.png" \
  --box 0,0.1,1,1 --min-earth 0.6 --min-blue 0.2 --max-corner -1

finish
