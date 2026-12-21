#!/usr/bin/env bash
# tests/site.sh: the GitHub Pages site (site/build.py's output), served and opened in headless
# Chromium.
#
#   tests/site.sh SITE PLAYWRIGHT_PREFIX
#
# SITE is site/build.py's OUT; PLAYWRIGHT_PREFIX a cvcpkg prefix with playwright, nodejs22 and
# playwright-chromium-headless-shell (as tests/web.sh takes). Served from 127.0.0.1:
#
#  - the gallery (index.html) loads, every image it shows is there, and every page it links to;
#  - the Ariadne shell page runs shell.ari on the catalog: its Launcher lists the components, and
#    with ?arg=--open&arg=earth the earth draws in its viewer window;
#  - each component's own page runs it (the earth: a lit globe);
#  - the terminal pages (ari.html, no GL) show the earth's pre-rendered globe, its frames found.
# Each page's picture is kept in $EARTH_TEST_OUT.
set -uo pipefail

[[ $# -eq 2 ]] || { echo "usage: $0 SITE PLAYWRIGHT_PREFIX" >&2; exit 2; }
site=$(cd "$1" && pwd) pw=$(cd "$2" && pwd)
ARIGL=${ARIGL:-/bin/true} # lib.sh wants a host; this test runs none of its own
export ARIGL
# shellcheck source=tests/lib.sh
. "$(dirname "$0")/lib.sh"

port=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
python3 -m http.server "$port" --bind 127.0.0.1 --directory "$site" >"$out/site-server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null; rm -rf "$work"' EXIT
for _ in $(seq 50); do curl -fs -o /dev/null "http://127.0.0.1:$port/" && break; sleep 0.1; done
base="http://127.0.0.1:$port"

# the gallery and what it links to
python3 - "$site" >"$out/site-links.txt" 2>&1 <<'PY'
import html.parser, os, sys, urllib.parse
site = sys.argv[1]
class P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.refs = []
    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("href", "src") and v and not v.startswith(("http:", "https:", "#", "mailto:")):
                self.refs.append(v)
p = P(); p.feed(open(os.path.join(site, "index.html"), encoding="utf-8").read())
missing = []
for ref in p.refs:
    path = urllib.parse.urlparse(ref).path
    f = os.path.join(site, path)
    if path.endswith("/"):
        f = os.path.join(f, "index.html")
    if not os.path.isfile(f):
        missing.append(ref)
print(f"{len(p.refs)} links and pictures, {len(missing)} missing: {' '.join(missing)}")
sys.exit(1 if missing else 0)
PY
if [ $? = 0 ]; then pass "site: the gallery's links and pictures are all there ($(tail -1 "$out/site-links.txt"))"
else fail "site: the gallery names files it doesn't have" "$out/site-links.txt"; fi

shot() { # shot NAME URL SECONDS: the page's picture and console
  "$pw/bin/node" "$root/tests/web_shot.js" "$pw" "$2" "$out/$1.png" "$3" 1100x700 \
    >"$out/$1-console.txt" 2>"$out/$1.err"
  [ -s "$out/$1.png" ] || { fail "site: $1: no picture" "$out/$1.err"; return 1; }
  check_not "site: $1: no page error, no failed load" "$out/$1-console.txt" "[pageerror]" "failed to load" "Shader" "ERR|"
}

shot site-gallery "$base/" 2 && pass "site: the gallery opens"
if shot site-shell "$base/shell/" 40; then
  check "site: the shell page fetched shell.ari and ran it" "$out/site-shell-console.txt" "shell.ari:" "file(s) from"
  check_png "site: ... its Launcher over the stage (no blank page)" "$out/site-shell.png" \
    --min-earth 0 --min-blue 0 --max-corner -1
fi
if shot site-shell-earth "$base/shell/?arg=--open&arg=earth" 50; then
  check_png "site: the shell with the earth open: the globe in its viewer window" "$out/site-shell-earth.png" \
    --box 0,0.3,0.45,0.95 --min-earth 0.08 --max-corner -1
fi
# the terminal pages (ari, no GL): the earth's pre-rendered globe, its frames found by cvc:// in
# the site's copy (files/cvc, the configs' --component-path), in real pixels (--graphics iterm)
for page in "earth/ari.html" "shell/ari.html?arg=--open&arg=earth"; do
  name=site-term-$(printf '%s' "${page%%/*}")
  if shot "$name" "$base/$page" 25; then
    check_not "site: $page: every frame found" "$out/$name-console.txt" "not found on the component search path"
    check_png "site: $page: the globe in the terminal" "$out/$name.png" --min-earth 0.05 --max-corner -1
  fi
done
if shot site-earth "$base/earth/" 40; then
  check_png "site: the earth's own page: the globe as the main screen" "$out/site-earth.png" \
    --box 0.3,0.1,0.7,0.9 --min-earth 0.2
fi

finish
