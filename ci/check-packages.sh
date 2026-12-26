#!/usr/bin/env bash
# ci/check-packages.sh: the ariadne-components package, built into PREFIX beside the packaged hosts
# (cvcpkg build ariadne-components --local --platform any --prefix PREFIX), used as an installed
# host uses it:
#
#   ci/check-packages.sh PREFIX
#
#  1. the files: the apps, the components and their assets under share/ariadne-components, each
#     component again under share/libcvc/ariadne/components/ariadne-components, the launchers;
#  2. tests/host_cvc.ari, a host that names the earth only by
#     cvc://components/ariadne-components/earth_view.ari, run by PREFIX's arigl with no
#     --component-path: it loads with no warning, and the earth is its main screen, the host's own
#     window over it (a PNG, checked);
#  3. the same host in PREFIX's ari: the component's terminal globe, by the same cvc:// URL;
#  4. the installed app: bin/earth --dry-run runs PREFIX's arigl on PREFIX's main.ari, and a
#     snapshot of what it runs shows the globe; bin/speech --dry-run runs PREFIX's arigl on the
#     Speech app's.
set -uo pipefail

[[ $# -eq 1 ]] || { echo "usage: $0 PREFIX" >&2; exit 2; }
prefix=$(cd "$1" && pwd)
repo=$(cd "$(dirname "$0")/.." && pwd)
export ARIGL=$prefix/bin/arigl ARI=$prefix/bin/ari
export EARTH_TEST_OUT=${EARTH_TEST_OUT:-$(mktemp -d)}
# shellcheck source=tests/lib.sh
. "$repo/tests/lib.sh"

# 1. the files
missing=
for f in bin/earth bin/earth.cmd bin/speech bin/speech.cmd share/ariadne-components/apps/speech/main.ari \
         share/ariadne-components/apps/earth/main.ari share/ariadne-components/apps/catalog.json \
         share/ariadne-components/components/earth_view.ari share/ariadne-components/components/earth/sphere.ply \
         share/ariadne-components/components/earth/NOTICE.md \
         share/ariadne-components/components/earth/textures/earth_atlas.jpg \
         share/ariadne-components/components/earth/textures/clouds.jpg \
         share/ariadne-components/components/earth/textures/stars.jpg \
         share/ariadne-components/components/earth/textures/moon_atlas.jpg \
         share/ariadne-components/components/earth/frames/earth_0.jpg \
         share/ariadne-components/components/earth/frames/earth_23.jpg \
         share/libcvc/ariadne/components/ariadne-components/earth/frames/earth_0.jpg \
         share/ariadne-components/components/earth/icons/earth-16.png \
         share/libcvc/ariadne/components/ariadne-components/earth/icons/earth-16.png \
         share/doc/ariadne-components/NOTICE-earth.md; do
  [ -e "$prefix/$f" ] || missing="$missing $f"
done
for c in "$repo"/components/*.ari; do
  n=$(basename "$c")
  [ -e "$prefix/share/libcvc/ariadne/components/ariadne-components/$n" ] ||
    missing="$missing share/libcvc/ariadne/components/ariadne-components/$n"
done
if [ -z "$missing" ]; then pass "packages: every file installed"; else fail "packages: missing$missing"; fi

# 2. by cvc://, in arigl
"$ARIGL" check "$repo/tests/host_cvc.ari" >"$out/pkg-check.txt" 2>&1
echo "exit $?" >>"$out/pkg-check.txt"
warnings "$out/pkg-check.txt" >"$work/w.txt"
if grep -q '^exit 0$' "$out/pkg-check.txt" && [ ! -s "$work/w.txt" ]; then
  pass "packages: cvc://components/ariadne-components/earth_view.ari resolves, with no --component-path, no warning"
else
  fail "packages: the cvc:// host" "$out/pkg-check.txt"
fi
"$ARIGL" snapshot --width 960 --height 540 --frames 20 --png "$out/pkg-host.png" \
  "$repo/tests/host_cvc.ari" >"$out/pkg-host.log" 2>&1
check_png "packages: the installed earth as a host's main screen, its assets found" "$out/pkg-host.png" \
  --box 0.55,0.1,1,0.9 --min-earth 0.22
check_not "packages: ... with no file it can't find" "$out/pkg-host.log" "not found" "cannot" "No such file"

# 3. by cvc://, in ari
COLORTERM=truecolor TERM=xterm-256color "$ARI" snapshot --ansi --graphics color --width 80 --height 32 \
  --settle 4 "$repo/tests/host_cvc.ari" >"$out/pkg-ari.txt" 2>"$out/pkg-ari.log"
python3 -P "$repo/tests/ansi2png.py" "$out/pkg-ari.txt" "$out/pkg-ari.png" ${font:+--font "$font"}
check "packages: ari: the installed component's terminal window" "$out/pkg-ari.txt" "pre-rendered"
check_png "packages: ari: ... its pre-rendered globe found" "$out/pkg-ari.png" --min-earth 0.04 --max-corner -1

# 4. the installed app
DISPLAY=${DISPLAY:-:99} "$prefix/bin/earth" --dry-run >"$out/pkg-launcher.txt" 2>&1
check "packages: bin/earth runs the prefix's arigl on the prefix's app" "$out/pkg-launcher.txt" \
  "$prefix/bin/arigl 'run' '--net-allow' 'https://gibs.earthdata.nasa.gov' '--net-allow' 'https://cvcpkg.org' '$prefix/share/ariadne-components/apps/earth/main.ari'"
"$ARIGL" snapshot --width 960 --height 540 --frames 20 --png "$out/pkg-app.png" \
  "$prefix/share/ariadne-components/apps/earth/main.ari" --time 1797638400 --spin 0 --weather 0 >"$out/pkg-app.log" 2>&1
check_png "packages: the installed app draws the globe" "$out/pkg-app.png" --box 0.3,0.1,0.7,0.9 --min-earth 0.22
DISPLAY=${DISPLAY:-:99} "$prefix/bin/speech" --dry-run >"$out/pkg-speech-launcher.txt" 2>&1
check "packages: bin/speech runs the prefix's arigl on the prefix's Speech app" "$out/pkg-speech-launcher.txt" \
  "$prefix/bin/arigl 'run' '$prefix/share/ariadne-components/apps/speech/main.ari'"

finish
