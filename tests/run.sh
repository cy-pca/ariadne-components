#!/usr/bin/env bash
# tests/run.sh: the earth in every host it runs in, from this checkout.
#
#   ARIGL=/path/to/arigl ARI=/path/to/ari tests/run.sh       # default: arigl and ari on PATH
#
# Needs arigl and a display (Xvfb in CI: ci/test-env.sh) for the window snapshots; ari for the
# terminal ones (skipped without it). Each snapshot is kept in $EARTH_TEST_OUT (default: a new
# temporary directory) as a PNG, the terminals' drawn from their text by tests/ansi2png.py, and
# checked by tests/check_png.py: a lit globe with ocean in it, under a dark sky.
#
#  1. arigl check and ari check: both documents load, with no warning but the optional
#     requirements a host without GL lists;
#     tests/gibs_decode.py: today's clouds' shader reads every colour of GIBS's colour map as its
#     value, and no other colour as one;
#  2. arigl, the component alone: the globe is the main view (its look: clouds, glow,
#     stars), at the framings and the sun's angles, the sun itself from the night side, the moon
#     (the system framing), the moon's shadow on the earth at the 2026-08-12 eclipse, the zoom
#     framing low over New Zealand, and through
#     WebGL2's low-memory mapper (CVCGL_LOWMEM_MAPPER=force), the mapper the browser draws with;
#     today's clouds: from a stand-in for GIBS on 127.0.0.1 (tests/gibs_standin.py), they take the
#     packaged days' place, in both mappers; a stand-in that fails or sends no map, no network,
#     and ari change nothing; and from GIBS itself when it can be reached (skipped when not);
#     the relief tiers: from a stand-in for the cvcpkg registry on 127.0.0.1
#     (tests/registry_standin.py, tinted tiles cut from the atlas), nothing fetched far off, the
#     zoom's ground drawn from their tiles, tier 3 low down, in both mappers, the tiles wearing the
#     look (the transparency, the relief); --no-tiers, a network that doesn't reach cvcpkg.org and a
#     registry without the packages leave the atlas, and a registry with tier 1 alone draws tier 1,
#     each missing package asked for once;
#  3. arigl, the app: the globe as the main screen;
#  4. the Ariadne shell (libcvc's shell.ari, in arigl): Earth from the catalog in its viewer
#     window, and as the shell's main screen;
#  5. arigl --terminal: the live scene behind the widgets, in half-blocks, and zoomed;
#  6. ari, FTXUI and tvision: the pre-rendered globe, in a window and as the main window;
#  7. bin/earth --dry-run: the host it picks and what it passes (GIBS and cvcpkg.org allowed, or
#     no network);
#  8. arigl test: the documents' own tests: blocks (the component's and the app's), and the
#     component's again against GIBS's stand-in where the host can paint today's clouds.
#
# With CVC_ARI_COVERAGE=DIR every host run writes its document coverage there (libcvc's
# docs/ARIADNE.md 13, "Document coverage"), which CI's ari-coverage job reports over
# ci/ari_coverage/code_base.txt. What a run of a copy of a document records (the stand-in's, and
# 8's) is put back on the document it copies, line for line.
set -uo pipefail

# shellcheck source=tests/lib.sh
. "$(dirname "$0")/lib.sh"
cd "$root"

# Document coverage (above): the directory made, and named absolutely for every host run.
if [ -n "${CVC_ARI_COVERAGE:-}" ]; then
  mkdir -p "$CVC_ARI_COVERAGE" && CVC_ARI_COVERAGE=$(cd "$CVC_ARI_COVERAGE" && pwd -P)
  export CVC_ARI_COVERAGE
fi

comp=components/earth_view.ari
app=apps/earth/main.ari
catalog=apps/catalog.json
snap=("$ARIGL" snapshot --width 960 --height 540 --frames 20)
# the same globe every run: 2026-12-19 00:00 UTC, the clock and the weather still
fixed=(--time 1797638400 --spin 0 --weather 0)
eclipse=1786556760 # 2026-08-12 17:46 UTC: the total eclipse, its greatest near Iceland

# --- 1. loading -------------------------------------------------------------------------------

for doc in "$comp" "$app"; do
  n=$(basename "$(dirname "$doc")")-$(basename "$doc" .ari)
  "$ARIGL" check "$doc" >"$out/check-arigl-$n.txt" 2>&1
  echo "exit $?" >>"$out/check-arigl-$n.txt"
  warnings "$out/check-arigl-$n.txt" >"$work/w.txt"
  if grep -q '^exit 0$' "$out/check-arigl-$n.txt" && [ ! -s "$work/w.txt" ]; then
    pass "arigl check $doc: loads, no warning"
  else
    fail "arigl check $doc" "$out/check-arigl-$n.txt"
  fi
  if [ -n "$ARI" ]; then
    "$ARI" check "$doc" >"$out/check-ari-$n.txt" 2>&1
    echo "exit $?" >>"$out/check-ari-$n.txt"
    warnings "$out/check-ari-$n.txt" >"$work/w.txt"
    if grep -q '^exit 0$' "$out/check-ari-$n.txt" && [ ! -s "$work/w.txt" ]; then
      pass "ari check $doc: loads without GL, no warning but the optional GL ones"
    else
      fail "ari check $doc" "$out/check-ari-$n.txt"
    fi
  fi
done
if python3 -P tests/gibs_decode.py "$comp" >"$work/decode.txt" 2>&1; then
  pass "today's clouds' shader decodes GIBS's colour map ($(tail -1 "$work/decode.txt"))"
else
  fail "today's clouds' shader does not decode GIBS's colour map" "$work/decode.txt"
fi

# --- 2. the component alone in arigl ----------------------------------------------------------

shot() { # shot NAME [env...] -- ARGS...: an arigl window snapshot to $out/NAME.png
  local name=$1
  shift
  local envs=()
  while [ $# -gt 0 ] && [ "$1" != -- ]; do envs+=("$1"); shift; done
  shift
  env "${envs[@]}" "${snap[@]}" --png "$out/$name.png" "$@" >"$out/$name.log" 2>&1
}

shot earth-alone -- "$comp" "${fixed[@]}"
check_png "arigl: the component alone, the globe as the main view" "$out/earth-alone.png" \
  --box 0.3,0.1,0.7,0.9 --min-earth 0.22 --min-cloud 0.01
shot earth-right -- "$comp" "${fixed[@]}" --framing right
check_png "arigl: --framing right puts the globe on the right" "$out/earth-right.png" \
  --box 0.55,0.1,1,0.9 --min-earth 0.22
python3 -P tests/check_png.py "$out/earth-right.png" --box 0,0.1,0.4,0.9 --min-earth 0.02 \
  --min-blue 0 --max-corner -1 >/dev/null 2>&1 &&
  fail "arigl: --framing right: the left of the view has globe in it" || pass "arigl: --framing right: the left of the view is sky"
shot earth-night -- "$comp" "${fixed[@]}" --sun 170
python3 -P tests/check_png.py "$out/earth-night.png" --box 0.3,0.1,0.7,0.9 --min-earth 0.2 \
  --min-blue 0 --max-corner -1 >"$work/night.txt" 2>&1 &&
  fail "arigl: --sun 170 shows the night side (the face still lit: $(tail -1 "$work/night.txt"))" ||
  pass "arigl: --sun 170 shows the night side ($(tail -1 "$work/night.txt"))"
# the sun, from the night side: a bright disc to the left of the limb
shot earth-sunrise -- "$comp" "${fixed[@]}" --framing sunrise
python3 -P - "$out/earth-sunrise.png" >"$work/sun.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("L")).astype(float)
h, w = a.shape
left = a[int(0.1 * h):int(0.8 * h), :int(0.30 * w)]   # left of the limb: sky, stars and the sun
print(f"brightest {left.max():.0f}, share over 160 {(left > 160).mean():.4f}")
sys.exit(0 if left.max() > 175 and (left > 160).mean() > 0.003 else 1)
EOF
if [ $? = 0 ]; then pass "arigl: --framing sunrise: the sun beside the limb ($(tail -1 "$work/sun.txt"))"
else fail "arigl: --framing sunrise: no sun in view" "$work/sun.txt"; fi
# the moon, drawn 10 earth radii out (--moon-distance 10; by default it is where it is, a dot from
# the system framing's 150 radii) in the ephemeris's direction: grey, round, lit on one side
shot earth-system -- "$comp" --time "$eclipse" --spin 0 --weather 0 --framing system --moon-distance 10
python3 -P - "$out/earth-system.png" >"$work/moon.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float)
lum = a.mean(axis=2)
chroma = a.max(axis=2) - a.min(axis=2)
grey = (lum > 60) & (chroma < 25)   # the moon's grey, not the earth's blue or the stars' dots
ys, xs = np.nonzero(grey)
print(f"grey pixels {grey.sum()}")
sys.exit(0 if grey.sum() > 150 else 1)
EOF
if [ $? = 0 ]; then pass "arigl: --framing system: the moon in view ($(tail -1 "$work/moon.txt"))"
else fail "arigl: --framing system: no moon" "$work/moon.txt"; fi
# the moon's shadow: at the eclipse, the North Atlantic near Iceland darker than at the same hour
# a week later, when the moon is far from the sun
shot earth-eclipse -- "$comp" --time "$eclipse" --spin 0 --weather 0 --sun 35 --no-clouds
shot earth-noeclipse -- "$comp" --time $((eclipse + 7 * 86400)) --spin 0 --weather 0 --sun 35 --no-clouds
python3 -P - "$out/earth-eclipse.png" "$out/earth-noeclipse.png" >"$work/ecl.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
def box(p):
    a = np.asarray(Image.open(p).convert("L")).astype(float)
    h, w = a.shape
    return a[int(0.12 * h):int(0.26 * h), int(0.42 * w):int(0.56 * w)].mean()
e, n = box(sys.argv[1]), box(sys.argv[2])
print(f"under the shadow {e:.1f}, a week later {n:.1f}")
sys.exit(0 if e < 0.75 * n else 1)
EOF
if [ $? = 0 ]; then pass "arigl: the 2026-08-12 eclipse: the moon's shadow near Iceland ($(tail -1 "$work/ecl.txt"))"
else fail "arigl: the 2026-08-12 eclipse: no shadow" "$work/ecl.txt"; fi
# the earth's shadow on the moon: 2028-12-31's total lunar eclipse at its greatest (16:51 UTC by
# this ephemeris, as tools/eclipses.py finds it; 16:52 published), dim and copper red, against the full moon four hours later; and the same
# moment by the scrubber (--from, --to, --at), which the controls' Eclipses list sets
lunar=1861894300
shot earth-lunar -- "$comp" --time "$lunar" --spin 0 --weather 0 --framing moon
shot earth-lunar-after -- "$comp" --time $((lunar + 4 * 3600)) --spin 0 --weather 0 --framing moon
shot earth-lunar-scrub -- "$comp" --spin 0 --weather 0 --framing moon \
  --from "2028-12-31 14:21" --to "2028-12-31 19:21" --at 0.5
python3 -P - "$out/earth-lunar.png" "$out/earth-lunar-after.png" "$out/earth-lunar-scrub.png" >"$work/lunar.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
def disc(p):  # the moon's middle, where the framing puts it
    a = np.asarray(Image.open(p).convert("RGB")).astype(float)
    h, w, _ = a.shape
    return a[int(0.42 * h):int(0.58 * h), int(0.45 * w):int(0.55 * w)].reshape(-1, 3).mean(axis=0)
e, f, s = (disc(p) for p in sys.argv[1:4])
print(f"eclipsed {e.round(1)}, four hours on {f.round(1)}, scrubbed {s.round(1)}")
ok = e.mean() < 0.35 * f.mean() and e[0] > 1.3 * e[2] and abs(s.mean() - e.mean()) < 0.25 * e.mean() + 2
sys.exit(0 if ok else 1)
EOF
if [ $? = 0 ]; then pass "arigl: 2028-12-31's lunar eclipse: the moon dim and red in the earth's shadow ($(tail -1 "$work/lunar.txt"))"
else fail "arigl: the lunar eclipse" "$work/lunar.txt"; fi
# the sea floor (--sea floor) and the grid (--grid) draw, the first through the low-memory
# mapper too
shot earth-floor -- "$comp" "${fixed[@]}" --sea floor --grid --no-clouds
check_png "arigl: --sea floor --grid: the sea floor, coloured by its depth" "$out/earth-floor.png" \
  --box 0.3,0.1,0.7,0.9 --min-earth 0.22
check_not "arigl: ... with no shader error" "$out/earth-floor.log" "ERR|" "shader failed"
shot earth-floor-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}" --sea floor --grid --no-clouds
check_not "arigl: ... and through the low-memory mapper" "$out/earth-floor-lowmem.log" "ERR|" "Shader" "shader failed"
# the sea floor under see-through water (--sea glass), zoomed over New Zealand's shelves: ocean blue
# over a lit globe, in both mappers
shot earth-glass -- "$comp" "${fixed[@]}" --sea glass --no-clouds --framing zoom --place -40,172 --altitude 2500
check_png "arigl: --sea glass: the sea floor under see-through water" "$out/earth-glass.png" \
  --box 0,0.06,1,1 --min-earth 0.35 --min-blue 0.2 --max-corner -1
check_not "arigl: ... with no shader error" "$out/earth-glass.log" "ERR|" "shader failed"
shot earth-glass-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}" --sea glass --no-clouds
check_not "arigl: ... and through the low-memory mapper" "$out/earth-glass-lowmem.log" "ERR|" "Shader" "shader failed"
shot earth-close -- "$comp" "${fixed[@]}" --framing close
check_png "arigl: --framing close, the satellite's view" "$out/earth-close.png" \
  --box 0,0.3,1,1 --min-earth 0.15 --max-corner -1
# the zoom framing: 1500 km over New Zealand's South Island near its noon, the ground and the sea
# filling the view (low down the clipping range is set, or the fitted one would cut the ground
# away and show the far side from inside), and through the low-memory mapper too
zoom=(--framing zoom --place -43.5,170.5)
shot earth-zoom -- "$comp" "${fixed[@]}" "${zoom[@]}"
# (the open sea is a dark navy, as photographs show it: lit globe 0.35 of the view at least)
check_png "arigl: --framing zoom, low over a place: ground and sea fill the view" "$out/earth-zoom.png" \
  --box 0,0.06,1,1 --min-earth 0.35 --min-blue 0.2 --max-corner -1
check_not "arigl: ... with no shader error" "$out/earth-zoom.log" "ERR|" "shader failed"
shot earth-zoom-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}" "${zoom[@]}"
check_png "arigl: the zoom through WebGL2's low-memory mapper" "$out/earth-zoom-lowmem.png" \
  --box 0,0.06,1,1 --min-earth 0.35 --min-blue 0.2 --max-corner -1
check_not "arigl: ... with no shader error" "$out/earth-zoom-lowmem.log" "ERR|" "Shader" "shader failed"
shot earth-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}"
check_png "arigl: WebGL2's low-memory mapper draws the same globe (its shaders compile there)" \
  "$out/earth-lowmem.png" --box 0.3,0.1,0.7,0.9 --min-earth 0.22 --min-cloud 0.01
check_not "arigl: ... with no shader error" "$out/earth-lowmem.log" "ERR|" "Shader" "shader failed"
check_not "arigl: the component's shaders compile" "$out/earth-alone.log" "ERR|" "shader failed"

# Today's clouds. The document is copied beside its assets with GIBS's origin replaced by a
# stand-in's on 127.0.0.1 (tests/gibs_standin.py), whose map for every day is cloud over the north
# and clear sky over the south: once today's clouds are in, the globe's north is white and its
# south is not. They need raster-paint (libcvc after 4.0.21): with an arigl that lacks it, the
# checks that they come in are skipped, and the rest show that nothing changes and nothing is
# asked of GIBS.
serve_standin() { # serve_standin FILE LOG [--fail]: the stand-in, in the background ($port, the copy)
  local file=$1 log=$2
  shift 2
  : >"$log"
  : >"$work/port.txt"
  python3 -P tests/gibs_standin.py serve "$file" --log "$log" "$@" >"$work/port.txt" 2>>"$out/standin.err" &
  standin_pid=$!
  port=
  for _ in $(seq 50); do
    port=$(head -1 "$work/port.txt")
    [ -n "$port" ] && break
    sleep 0.1
  done
  mkdir -p "$work/standin"
  ln -sfn "$root/components/earth" "$work/standin/earth"
  sed "s#https://gibs.earthdata.nasa.gov#http://127.0.0.1:$port#" "$comp" >"$work/standin/earth_view.ari"
}
stop_standin() { kill "$standin_pid" 2>/dev/null; wait "$standin_pid" 2>/dev/null; standin_pid=; }
trap '[ -n "${standin_pid:-}" ] && kill "$standin_pid" 2>/dev/null; rm -rf "$work"' EXIT
standin=$work/standin/earth_view.ari
# hemispheres NAME PNG: the stand-in's clouds, over the north and not the south. Cloud is grey or
# white (December's north is in the dusk); the equator is above the middle, the south toward the
# sun. The packaged days are the other way round (more cloud over the Southern Ocean).
hemispheres() {
  python3 -P - "$2" >"$work/hemi.txt" 2>&1 <<'EOF'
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
  if [ $? = 0 ]; then pass "$1 ($(tail -1 "$work/hemi.txt"))"; else fail "$1" "$work/hemi.txt"; fi
}
# globe_diff PNG PNG: the mean difference between the two pictures' globes
globe_diff() {
  python3 -P - "$1" "$2" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
a, b = (np.asarray(Image.open(p).convert("RGB")).astype(float) for p in sys.argv[1:3])
h, w, _ = a.shape
print(f"{np.abs(a - b)[int(0.1 * h):int(0.9 * h), int(0.3 * w):int(0.7 * w)].mean():.2f}")
EOF
}
# same NAME PNG PNG: the two pictures' globes match (the packaged days, unchanged)
same() {
  local d
  d=$(globe_diff "$2" "$3")
  if awk -v d="$d" 'BEGIN { exit !(d + 0 < 1.0) }'; then pass "$1 (mean difference $d)"
  else fail "$1: the globe differs (mean difference $d)"; fi
}
requests() { grep -c . "$1" || true; }
python3 -P tests/gibs_standin.py make "$work/standin.png" >"$out/standin.txt" 2>&1
python3 -P tests/gibs_standin.py make "$work/standin-small.png" --small >>"$out/standin.txt" 2>&1

paint=
"$ARIGL" info --functions 2>/dev/null | grep -qE '^ +raster-paint$' && paint=1
serve_standin "$work/standin.png" "$out/live-requests.txt"
shot live-standin -- --net-allow "http://127.0.0.1:$port" "$standin" "${fixed[@]}"
if [ -n "$paint" ]; then
  hemispheres "today's clouds, from a stand-in for GIBS, take the packaged days' place" "$out/live-standin.png"
  days=$(sed -n 's/.*&TIME=\([0-9-]*\).*/\1/p' "$out/live-requests.txt" | tr '\n' ' ')
  if [ "$(wc -w <<<"$days")" = 5 ]; then pass "today's clouds: the last five days asked for ($days)"
  else fail "today's clouds: asked for '$days', not five days" "$out/live-requests.txt"; fi
  check_not "today's clouds: no warning, no shader error" "$out/live-standin.log" "warning" "ERR|" "shader failed"
  shot live-lowmem CVCGL_LOWMEM_MAPPER=force -- --net-allow "http://127.0.0.1:$port" "$standin" "${fixed[@]}"
  hemispheres "today's clouds through WebGL2's low-memory mapper" "$out/live-lowmem.png"
  check_not "today's clouds: ... with no shader error" "$out/live-lowmem.log" "ERR|" "Shader" "shader failed"
else
  skip "today's clouds come in: this arigl has no raster-paint (libcvc after 4.0.21)"
  same "... without raster-paint, with the network: the packaged days" "$out/live-standin.png" "$out/earth-alone.png"
  n=$(requests "$out/live-requests.txt")
  if [ "$n" = 0 ]; then pass "... and GIBS is not asked"; else fail "without raster-paint: $n requests" "$out/live-requests.txt"; fi
fi
: >"$out/live-requests.txt"
shot live-off -- --net-allow "http://127.0.0.1:$port" "$standin" "${fixed[@]}" --no-live-clouds
same "--no-live-clouds: the packaged days" "$out/live-off.png" "$out/earth-alone.png"
n=$(requests "$out/live-requests.txt")
if [ "$n" = 0 ]; then pass "--no-live-clouds: GIBS is not asked"; else fail "--no-live-clouds: $n requests" "$out/live-requests.txt"; fi
: >"$out/live-requests.txt"
shot live-nonet -- "$standin" "${fixed[@]}"
same "no network: the packaged days" "$out/live-nonet.png" "$out/earth-alone.png"
n=$(requests "$out/live-requests.txt")
if [ "$n" = 0 ]; then pass "no network: GIBS is not asked"; else fail "no network: $n requests" "$out/live-requests.txt"; fi
if [ -n "$ARI" ]; then
  "$ARI" snapshot --net-allow "http://127.0.0.1:$port" --width 80 --height 32 --settle 4 "$standin" \
    "${fixed[@]}" >"$out/live-ari.txt" 2>&1
  n=$(requests "$out/live-requests.txt")
  if [ "$n" = 0 ]; then pass "ari (no GL) with the network: GIBS is not asked"
  else fail "ari: $n requests to GIBS's stand-in" "$out/live-requests.txt"; fi
fi
stop_standin

serve_standin "$work/standin.png" "$out/live-fail-requests.txt" --fail
shot live-fail -- --net-allow "http://127.0.0.1:$port" "$standin" "${fixed[@]}"
same "a failed fetch: the packaged days" "$out/live-fail.png" "$out/earth-alone.png"
n=$(requests "$out/live-fail-requests.txt")
if [ -z "$paint" ]; then :
elif [ "$n" -ge 1 ]; then pass "... after asking ($n requests)"
else fail "a failed fetch: GIBS's stand-in was not asked"; fi
stop_standin
serve_standin "$work/standin-small.png" "$out/live-small-requests.txt"
shot live-small -- --net-allow "http://127.0.0.1:$port" "$standin" "${fixed[@]}"
same "a reply that is not a day's map: the packaged days" "$out/live-small.png" "$out/earth-alone.png"
stop_standin

# GIBS itself, where this machine reaches it: skipped where it does not, so CI does not fail when
# GIBS is down or slow, and with EARTH_TEST_GIBS=0 (a machine that must not reach it). Yesterday's
# map is the check that it answers.
gibs=$(sed -n 's/^  live\.url: "\(.*\)"$/\1/p' "$comp")
yesterday=$(date -u -d @$(($(date +%s) - 86400)) +%F 2>/dev/null || date -u -r $(($(date +%s) - 86400)) +%F)
if [ "${EARTH_TEST_GIBS:-1}" = 0 ]; then
  skip "today's clouds from NASA GIBS: EARTH_TEST_GIBS=0"
elif [ -z "$paint" ]; then
  skip "today's clouds from NASA GIBS: this arigl has no raster-paint"
elif [ -n "$gibs" ] && curl -fsS --max-time 40 -o "$work/gibs.png" "$gibs&TIME=$yesterday" 2>"$work/gibs.err" &&
   python3 -P -c 'import sys; from PIL import Image; im = Image.open(sys.argv[1]); sys.exit(0 if im.size == (2048, 1024) else 1)' "$work/gibs.png" 2>>"$work/gibs.err"; then
  shot live-gibs -- --net-allow https://gibs.earthdata.nasa.gov "$comp" "${fixed[@]}"
  check_png "today's clouds from NASA GIBS (the last five days' maps)" "$out/live-gibs.png" \
    --box 0.3,0.1,0.7,0.9 --min-earth 0.22 --min-cloud 0.01
  d=$(globe_diff "$out/live-gibs.png" "$out/earth-alone.png")
  if awk -v d="$d" 'BEGIN { exit !(d + 0 >= 1.0) }'; then pass "... in the packaged days' place (mean difference $d)"
  else fail "today's clouds from GIBS: the globe is the packaged days' (mean difference $d)" "$out/live-gibs.log"; fi
else
  skip "today's clouds from NASA GIBS: not reachable from here ($(head -c 160 "$work/gibs.err" | tr '\n' ' '))"
fi

# The relief tiers. A stand-in for the cvcpkg registry on 127.0.0.1 (tests/registry_standin.py)
# serves the three tier packages at the version the document pins, cut from the committed atlas
# and each tier's day map tinted (tier 1 magenta, tier 2 red, tier 3 green; tests/tier_tint.py
# measures them), so the checks need neither the network nor NOAA's data, and a picture says which
# tier drew where. The host's data store asks the stand-in (CVCPKG_URL), with a cache of the test's
# own; the host allows cvcpkg.org too, which the document asks for before it turns the tiers on,
# and which nothing then reaches.
tiers_ver=$(sed -n 's#.*cvcpkg://cy-pca/earth-relief-l{lvl}@\([^/]*\)/share/.*#\1#p' "$comp" | head -1)
python3 -P tests/registry_standin.py fixture "$work/registry" "$tiers_ver" components/earth/textures/earth_atlas.jpg \
  >"$out/registry.txt" 2>&1 || fail "the stand-in registry's packages" "$out/registry.txt"
serve_registry() { # serve_registry LOG [--fail NAMES]: the stand-in registry, in the background ($rport)
  local log=$1
  shift
  : >"$log"
  : >"$work/rport.txt"
  python3 -P tests/registry_standin.py serve "$work/registry" --log "$log" "$@" >"$work/rport.txt" 2>>"$out/registry.err" &
  registry_pid=$!
  rport=
  for _ in $(seq 50); do
    rport=$(head -1 "$work/rport.txt")
    [ -n "$rport" ] && break
    sleep 0.1
  done
}
stop_registry() { kill "$registry_pid" 2>/dev/null; wait "$registry_pid" 2>/dev/null; registry_pid=; }
trap '[ -n "${standin_pid:-}" ] && kill "$standin_pid" 2>/dev/null; [ -n "${registry_pid:-}" ] && kill "$registry_pid" 2>/dev/null; rm -rf "$work"' EXIT
# tier_shot NAME [env...] -- [ALLOW] ARGS...: shot, its data store asking the stand-in (with a cache
# of the test's own), and frames enough for the packages to come in. The host allows cvcpkg.org and
# the stand-in, or with ALLOW=stand-in only the stand-in.
tier_shot() {
  local name=$1 envs=() allow=(--net-allow https://cvcpkg.org)
  shift
  while [ $# -gt 0 ] && [ "$1" != -- ]; do envs+=("$1"); shift; done
  shift
  [ "${1:-}" = ALLOW=stand-in ] && { allow=(); shift; }
  shot "$name" "CVCPKG_URL=http://127.0.0.1:$rport" "CVC_DATA_CACHE=$work/cvc-data" "${envs[@]}" -- \
    --frames 60 "${allow[@]}" --net-allow "http://127.0.0.1:$rport" "$@"
}
tint() { # tint NAME PNG ARGS...: tests/tier_tint.py's check
  local name=$1 png=$2
  shift 2
  if python3 -P tests/tier_tint.py "$png" "$@" >"$work/tint.txt" 2>&1; then pass "$name ($(tail -1 "$work/tint.txt"))"
  else fail "$name" "$work/tint.txt"; fi
}
tint "the atlas alone wears no tier's tint (earth-zoom)" "$out/earth-zoom.png" --box 0,0.06,1,1 --max any=0.01
serve_registry "$out/tiers-requests.txt"
# far off: the ladders draw nothing, and nothing is fetched
tier_shot tiers-far -- "$comp" "${fixed[@]}"
same "the relief tiers, far off: the globe is the atlas's" "$out/tiers-far.png" "$out/earth-alone.png"
if [ "$(requests "$out/tiers-requests.txt")" = 0 ]; then pass "... and nothing is asked of the registry"
else fail "the relief tiers, far off: the registry was asked" "$out/tiers-requests.txt"; fi
# the zoom: the tiers' packages come in, and the finer tiles cover the ground
tier_shot tiers-zoom -- "$comp" "${fixed[@]}" "${zoom[@]}"
# (the shares of the ground's pixels, --ground: the open sea is one navy, not the day map's colour,
# so no tile's tint shows on it; the clouds over it still count)
tint "the relief tiers: the zoom's ground is drawn from their tiles, not the atlas" "$out/tiers-zoom.png" \
  --box 0,0.06,1,1 --ground --min any=0.15
check "... their packages asked of the registry, at the version the document pins" "$out/tiers-requests.txt" \
  "/v1/packages/earth-relief-l1/latest?org=cy-pca&" "&version=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$tiers_ver")"
check_not "... with no warning, no shader error" "$out/tiers-zoom.log" "warning: ari" "ERR|" "shader failed"
# low over the place: the finest tier under the camera
tier_shot tiers-low -- "$comp" "${fixed[@]}" "${zoom[@]}" --altitude 300
tint "the relief tiers, 300 km up: tier 3 under the camera" "$out/tiers-low.png" \
  --box 0.3,0.45,0.7,0.95 --min 3=0.3 --max 1=0.02 --max 2=0.02
check "... tier 3's package asked for" "$out/tiers-requests.txt" "/v1/packages/earth-relief-l3/latest?"
# the sea floor's and the see-through sea's own tiers (tiers_floor; tiers_glass at 60): tier 3 under the
# camera there too, the land's tint the same, in their shaders
for sea in floor glass; do
  tier_shot tiers-$sea -- "$comp" "${fixed[@]}" "${zoom[@]}" --altitude 300 --sea $sea --no-clouds
  tint "the relief tiers under --sea $sea: tier 3 under the camera" "$out/tiers-$sea.png" \
    --box 0.3,0.45,0.7,0.95 --min 3=0.2 --max 1=0.02 --max 2=0.02
  check_not "... with no shader error" "$out/tiers-$sea.log" "ERR|" "shader failed"
done
# ... and the tiles wear the look as the globe does (the look animation, nudged for the tiles LOD
# makes later). At 80 the see-through sea's tiles are the globe's at 80, not 60's (where every one
# was before): the stand-in's tiles are the atlas's, so they draw the sea as the globe does, and over
# the pixels the two transparencies draw differently they're much nearer the globe's at 80.
glass=("${fixed[@]}" "${zoom[@]}" --altitude 800 --no-clouds)
tier_shot tiers-glass-80 -- "$comp" "${glass[@]}" --transparency 80
tier_shot tiers-glass-80-flat -- "$comp" "${glass[@]}" --transparency 80 --relief 0
shot glass-80 -- --frames 60 "$comp" "${glass[@]}" --transparency 80 --no-tiers
shot glass-60 -- --frames 60 "$comp" "${glass[@]}" --transparency 60 --no-tiers
if python3 -P - "$out/tiers-glass-80.png" "$out/glass-80.png" "$out/glass-60.png" >"$work/glass.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
tiles, at, was = (np.asarray(Image.open(p).convert("RGB")).astype(float) for p in sys.argv[1:4])
h, w, _ = tiles.shape
keep = np.zeros((h, w), bool)
keep[int(0.08 * h):, :int(0.88 * w)] = True           # not the menu bar or the controls' button
sea = (np.abs(at - was).sum(2) > 30) & keep
d_at, d_was = (np.abs(tiles - g).sum(2)[sea].mean() / 3 for g in (at, was))
print(f"{sea.mean():.2f} of the view; from the globe's at 80 {d_at:.1f}, at 60 {d_was:.1f}")
sys.exit(0 if sea.mean() > 0.2 and d_at < 0.5 * d_was else 1)
EOF
then pass "the see-through sea's tiers at 80: their sea is the globe's at 80, not 60's ($(tail -1 "$work/glass.txt"))"
else fail "the see-through sea's tiers at 80: their sea isn't the globe's" "$work/glass.txt"; fi
check_not "... with no shader error" "$out/tiers-glass-80.log" "ERR|" "shader failed"
# ... and --relief 0 shades their ground flat: over the land it differs from the default's 18 (it
# didn't when the tiles' look was fixed)
if python3 -P - "$out/tiers-glass-80-flat.png" "$out/tiers-glass-80.png" "$out/glass-80.png" "$out/glass-60.png" >"$work/flat.txt" 2>&1 <<'EOF'
import sys, numpy as np
from PIL import Image
flat, shaded, at, was = (np.asarray(Image.open(p).convert("RGB")).astype(float) for p in sys.argv[1:5])
h, w, _ = flat.shape
keep = np.zeros((h, w), bool)
keep[int(0.08 * h):, :int(0.88 * w)] = True
land = (np.abs(at - was).sum(2) <= 30) & keep        # what the transparency doesn't change
d = np.abs(flat - shaded).sum(2)[land].mean() / 3
print(f"{land.mean():.2f} of the view; relief 0 against 18 there {d:.2f}")
sys.exit(0 if land.mean() > 0.1 and d > 1.0 else 1)
EOF
then pass "the tiers at --relief 0: their ground shaded flat, as the globe's ($(tail -1 "$work/flat.txt"))"
else fail "the tiers at --relief 0: their ground's shading didn't change" "$work/flat.txt"; fi
tier_shot tiers-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}" "${zoom[@]}"
tint "the relief tiers through WebGL2's low-memory mapper" "$out/tiers-lowmem.png" --box 0,0.06,1,1 --ground --min any=0.15
check_not "... with no shader error" "$out/tiers-lowmem.log" "ERR|" "Shader" "shader failed"
stop_registry
# the tiers off: --no-tiers, or a host whose network doesn't reach cvcpkg.org (only the stand-in),
# or no network: the atlas alone, and nothing asked of the registry
serve_registry "$out/tiers-off-requests.txt"
tier_shot tiers-off -- "$comp" "${fixed[@]}" "${zoom[@]}" --no-tiers
same "--no-tiers: the zoom is the atlas's" "$out/tiers-off.png" "$out/earth-zoom.png"
tier_shot tiers-elsewhere -- ALLOW=stand-in "$comp" "${fixed[@]}" "${zoom[@]}"
same "a network that doesn't reach cvcpkg.org: the zoom is the atlas's" "$out/tiers-elsewhere.png" "$out/earth-zoom.png"
if [ "$(requests "$out/tiers-off-requests.txt")" = 0 ]; then pass "... and in neither is the registry asked"
else fail "the tiers off: the registry was asked" "$out/tiers-off-requests.txt"; fi
stop_registry
# a registry that has none of the packages: the atlas, as before
serve_registry "$out/tiers-fail-requests.txt" --fail earth-relief-l1,earth-relief-l2,earth-relief-l3
tier_shot tiers-fail -- "$comp" "${fixed[@]}" "${zoom[@]}"
same "a registry without the tiers' packages: the zoom is the atlas's" "$out/tiers-fail.png" "$out/earth-zoom.png"
check_not "... with no shader error" "$out/tiers-fail.log" "ERR|" "shader failed"
asked_once() { # asked_once NAME LOG PACKAGE...: each package's registry entry asked for once, not each frame
  local name=$1 log=$2 pkg n bad=
  shift 2
  for pkg in "$@"; do
    n=$(grep -c "^/v1/packages/$pkg/latest?" "$log" || true)
    [ "$n" -le 1 ] || bad="$bad $pkg:$n"
  done
  if [ -z "$bad" ]; then pass "$name"; else fail "$name: asked again and again:$bad" "$log"; fi
}
asked_once "... each missing package asked for once" "$out/tiers-fail-requests.txt" earth-relief-l1 earth-relief-l2 earth-relief-l3
stop_registry
# a registry with tier 1 alone: the finer tiers give way to it
serve_registry "$out/tiers-partial-requests.txt" --fail earth-relief-l2,earth-relief-l3
tier_shot tiers-partial -- "$comp" "${fixed[@]}" "${zoom[@]}"
tint "a registry with tier 1 alone: the zoom is drawn from tier 1's tiles" "$out/tiers-partial.png" \
  --box 0,0.06,1,1 --ground --min 1=0.15 --max 2=0.01 --max 3=0.01
asked_once "... the missing tiers asked for once" "$out/tiers-partial-requests.txt" earth-relief-l2 earth-relief-l3
stop_registry

# --- 3. the app -------------------------------------------------------------------------------

shot app-main -- "$app" "${fixed[@]}"
check_png "arigl: the app, the globe as the main screen" "$out/app-main.png" \
  --box 0.3,0.1,0.7,0.9 --min-earth 0.22
check_not "arigl: the app loads with no warning" "$out/app-main.log" "warning"

# --- 4. the shell -----------------------------------------------------------------------------

# The shell's catalog opens components/earth_view.ari under the id app-open gives it, earth_view;
# its entry's argv (written before the shell loads, read as the entry opens) fixes its turn.
pin=(--set shell.apps.earth_view.argv.0=--time --set shell.apps.earth_view.argv.1=1797638400
     --set shell.apps.earth_view.argv.2=--spin --set shell.apps.earth_view.argv.3=0)
shot shell-window -- "${pin[@]}" --shell "$catalog" --open earth
check_png "shell: Earth from the catalog, in its viewer window" "$out/shell-window.png" \
  --box 0.52,0.12,0.96,0.68 --min-earth 0.08 --max-corner -1
shot shell-main -- "${pin[@]}" --set shell.apps.earth_view.view=main --shell "$catalog" --open earth
check_png "shell: Earth as the shell's main screen, behind its windows" "$out/shell-main.png" \
  --box 0.27,0.55,0.48,1 --min-earth 0.12 --max-corner -1

# --- 5. arigl --terminal ----------------------------------------------------------------------

"$ARIGL" snapshot --terminal --ansi --width 100 --height 32 --frames 30 --png "$out/terminal-scene.png" \
  "$comp" "${fixed[@]}" >"$out/terminal-arigl.txt" 2>"$out/terminal-arigl.log"
check_png "arigl --terminal: the live scene, in half-blocks" "$out/terminal-scene.png" --min-earth 0.06
check "arigl --terminal: the widgets over it" "$out/terminal-arigl.txt" "Windows"
"$ARIGL" snapshot --terminal --ansi --width 100 --height 32 --frames 40 --png "$out/terminal-zoom.png" \
  "$comp" "${fixed[@]}" "${zoom[@]}" >"$out/terminal-zoom.txt" 2>"$out/terminal-zoom.log"
check_png "arigl --terminal: the zoom framing (its camera, viewers.terminal, written too)" \
  "$out/terminal-zoom.png" --box 0,0.1,1,1 --min-earth 0.35 --min-blue 0.2 --max-corner -1

# --- 6. ari: no GL ----------------------------------------------------------------------------

if [ -z "$ARI" ]; then
  skip "ari: no ari (set ARI)"
else
  term() { # term NAME BACKEND DOC ARGS...: an ari snapshot, kept as text and drawn as a PNG
    local name=$1 backend=$2
    shift 2
    COLORTERM=truecolor TERM=xterm-256color "$ARI" snapshot --ansi --graphics color \
      --backend "$backend" --width 80 --height 32 --settle 4 "$@" \
      >"$out/$name.txt" 2>"$out/$name.log"
    python3 -P tests/ansi2png.py "$out/$name.txt" "$out/$name.png" ${font:+--font "$font"}
  }
  for be in ftxui tvision; do
    term "ari-$be-component" "$be" "$comp" "${fixed[@]}"
    check "ari ($be): the component without GL: its Earth window" "$out/ari-$be-component.txt" \
      "Earth" "pre-rendered"
    check_png "ari ($be): ... with the pre-rendered globe in it" "$out/ari-$be-component.png" \
      --box 0,0,0.8,0.9 --min-earth 0.05 --max-corner -1
    term "ari-$be-app" "$be" "$app" "${fixed[@]}"
    check_png "ari ($be): the app: the globe as the terminal's main window" "$out/ari-$be-app.png" \
      --box 0.2,0.1,0.8,0.95 --min-earth 0.2 --max-corner -1
    check_not "ari ($be): ... with its window closed (the main window shows it)" \
      "$out/ari-$be-app.txt" "pre-rendered"
  done
fi

# --- 7. the launcher --------------------------------------------------------------------------

# (a zone of its own, so the host's time zone it passes is known: six hours west, XST)
TZ=XST6 EARTH_ARIGL=$ARIGL EARTH_ARI=${ARI:-} DISPLAY=:0 bin/earth --dry-run -- --spin 60 >"$out/launcher.txt" 2>&1
check "bin/earth: arigl on a display, GIBS and cvcpkg.org allowed, the app, the host's time zone, its options passed on" "$out/launcher.txt" \
  "$ARIGL 'run' '--net-allow' 'https://gibs.earthdata.nasa.gov' '--net-allow' 'https://cvcpkg.org' '$root/apps/earth/main.ari' '--utc-offset' '-0600' '--zone' 'XST' '--spin' '60'"
EARTH_ARIGL=$ARIGL DISPLAY=:0 bin/earth --dry-run --offline >"$out/launcher-offline.txt" 2>&1
check "bin/earth --offline: no network" "$out/launcher-offline.txt" "$ARIGL 'run' '$root/apps/earth/main.ari'"
check_not "... and no origin allowed" "$out/launcher-offline.txt" "net-allow"
EARTH_ARIGL=$ARIGL EARTH_ARI=${ARI:-} DISPLAY= WAYLAND_DISPLAY= bin/earth --dry-run >"$out/launcher-term.txt" 2>&1
check "bin/earth: no display, arigl --terminal" "$out/launcher-term.txt" "'run' '--terminal'"
EARTH_ARIGL=$ARIGL DISPLAY=:0 bin/earth --dry-run --shell >"$out/launcher-shell.txt" 2>&1
check "bin/earth --shell: the shell on the catalog, Earth open" "$out/launcher-shell.txt" \
  "shell.ari' '--catalog' '$root/apps/catalog.json' '--open' 'earth'"

# --- 8. the documents' tests ------------------------------------------------------------------

# Each document's tests: block (libcvc's docs/ARIADNE.md 13), in arigl test: offscreen and small
# (llvmpipe draws every frame), the network on to an origin nothing answers, so that net and
# http-get are there and GIBS is never asked. Not in ari test: a test run fails a document on a
# requirement it lists as optional and the host lacks ("load warning: optional requirement gl.scene
# ... is not available on this host"), and both list gl.scene so; the ari snapshots (6) cover the
# hosts without GL. For the same reason an arigl without raster-paint (4.0.21) runs the
# component's tests on a copy whose requires: leaves raster-paint out, its two lines made comments
# so that every other line keeps its place.
doc_test() { # doc_test NAME WHAT [arigl test flags...] DOC: its report in $out/NAME.txt
  local name=$1 what=$2
  shift 2
  "$ARIGL" test --width 320 --height 240 --timeout 600 "$@" >"$out/$name.txt" 2>&1
  echo "exit $?" >>"$out/$name.txt"
  if grep -q '^exit 0$' "$out/$name.txt"; then
    pass "$what $(grep -o '([0-9]* tests*, [0-9.]* s)' "$out/$name.txt" | head -1)"
  else
    fail "$what" "$out/$name.txt"
  fi
}
tested=$comp
if [ -z "$paint" ]; then
  mkdir -p "$work/doc/components"
  ln -sfn "$root/components/earth" "$work/doc/components/earth"
  awk '/^  - name: raster-paint( |$)/ { sub(/^  - /, "  # - "); print; getline; sub(/^    optional/, "    # optional") }
       { print }' "$comp" >"$work/doc/components/earth_view.ari"
  tested=$work/doc/components/earth_view.ari
fi
doc_test doc-component "arigl test: the component's tests" --net-allow http://127.0.0.1:9 "$tested"
doc_test doc-app "arigl test: the app's tests" "$app"
# Against GIBS's stand-in (2), today's clouds come in, where this arigl can paint them.
if [ -n "$paint" ]; then
  serve_standin "$work/standin.png" "$out/doc-live-requests.txt"
  doc_test doc-component-live "arigl test: the component's tests against GIBS's stand-in (today's clouds in)" \
    --net-allow "http://127.0.0.1:$port" "$standin"
  stop_standin
  n=$(requests "$out/doc-live-requests.txt")
  if [ "$n" -ge 5 ]; then pass "... GIBS's stand-in asked for the five days ($n requests)"
  else fail "... GIBS's stand-in asked $n times, not for five days" "$out/doc-live-requests.txt"; fi
else
  skip "arigl test: the component's tests against GIBS's stand-in: this arigl has no raster-paint"
fi

# The copies' coverage, put back on the component: a shard names a document by the absolute path
# its host loaded it from, and the copies (the stand-in's, and 8's) keep the component's lines.
if [ -n "${CVC_ARI_COVERAGE:-}" ]; then
  native() { if command -v cygpath >/dev/null 2>&1; then cygpath -m "$1"; else (cd "$1" && pwd -P); fi; }
  w=$(native "$work") r=$(native "$root")
  for f in "$CVC_ARI_COVERAGE"/*.json; do
    [ -f "$f" ] || continue
    sed -e "s#\"$w/standin/earth_view\\.ari\"#\"$r/components/earth_view.ari\"#g" \
        -e "s#\"$w/doc/components/earth_view\\.ari\"#\"$r/components/earth_view.ari\"#g" "$f" >"$f.tmp" &&
      mv "$f.tmp" "$f"
  done
  n=$(find "$CVC_ARI_COVERAGE" -name '*.json' | wc -l | tr -d ' ')
  if [ "$n" -gt 0 ]; then pass "document coverage: $n shards in $CVC_ARI_COVERAGE"
  else fail "document coverage: no shard in $CVC_ARI_COVERAGE"; fi
fi

finish
