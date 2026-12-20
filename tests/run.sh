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
#  2. arigl, the component alone: the globe is the main view (the SPA's look: clouds, glow,
#     stars), at the framings and the sun's angles, the sun itself from the night side, the moon
#     (the system framing), the moon's shadow on the earth at the 2026-08-12 eclipse, the zoom
#     framing low over New Zealand, and through
#     WebGL2's low-memory mapper (CVCGL_LOWMEM_MAPPER=force), the mapper the browser draws with;
#  3. arigl, the app: the globe as the main screen;
#  4. the Ariadne shell (libcvc's shell.ari, in arigl): Earth from the catalog in its viewer
#     window, and as the shell's main screen;
#  5. arigl --terminal: the live scene behind the widgets, in half-blocks, and zoomed;
#  6. ari, FTXUI and tvision: the pre-rendered globe, in a window and as the main window;
#  7. bin/earth --dry-run: the host it picks and what it passes.
set -uo pipefail

# shellcheck source=tests/lib.sh
. "$(dirname "$0")/lib.sh"
cd "$root"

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
# the moon, drawn 10 earth radii out where the ephemeris puts it: grey, round, lit on one side
shot earth-system -- "$comp" --time "$eclipse" --spin 0 --weather 0 --framing system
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
shot earth-close -- "$comp" "${fixed[@]}" --framing close
check_png "arigl: --framing close, the satellite's view" "$out/earth-close.png" \
  --box 0,0.3,1,1 --min-earth 0.15 --max-corner -1
# the zoom framing: 1500 km over New Zealand's South Island near its noon, the ground and the sea
# filling the view (low down the clipping range is set, or the fitted one would cut the ground
# away and show the far side from inside), and through the low-memory mapper too
zoom=(--framing zoom --place -43.5,170.5)
shot earth-zoom -- "$comp" "${fixed[@]}" "${zoom[@]}"
check_png "arigl: --framing zoom, low over a place: ground and sea fill the view" "$out/earth-zoom.png" \
  --box 0,0.06,1,1 --min-earth 0.6 --min-blue 0.2 --max-corner -1
check_not "arigl: ... with no shader error" "$out/earth-zoom.log" "ERR|" "shader failed"
shot earth-zoom-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}" "${zoom[@]}"
check_png "arigl: the zoom through WebGL2's low-memory mapper" "$out/earth-zoom-lowmem.png" \
  --box 0,0.06,1,1 --min-earth 0.6 --min-blue 0.2 --max-corner -1
check_not "arigl: ... with no shader error" "$out/earth-zoom-lowmem.log" "ERR|" "Shader" "shader failed"
shot earth-lowmem CVCGL_LOWMEM_MAPPER=force -- "$comp" "${fixed[@]}"
check_png "arigl: WebGL2's low-memory mapper draws the same globe (its shaders compile there)" \
  "$out/earth-lowmem.png" --box 0.3,0.1,0.7,0.9 --min-earth 0.22 --min-cloud 0.01
check_not "arigl: ... with no shader error" "$out/earth-lowmem.log" "ERR|" "Shader" "shader failed"
check_not "arigl: the component's shaders compile" "$out/earth-alone.log" "ERR|" "shader failed"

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
  "$out/terminal-zoom.png" --box 0,0.1,1,1 --min-earth 0.6 --min-blue 0.2 --max-corner -1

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
      "Earth" "arigl draws it live"
    check_png "ari ($be): ... with the pre-rendered globe in it" "$out/ari-$be-component.png" \
      --box 0,0,0.8,0.9 --min-earth 0.05 --max-corner -1
    term "ari-$be-app" "$be" "$app" "${fixed[@]}"
    check_png "ari ($be): the app: the globe as the terminal's main window" "$out/ari-$be-app.png" \
      --box 0.2,0.1,0.8,0.95 --min-earth 0.2 --max-corner -1
    check_not "ari ($be): ... with its window closed (the main window shows it)" \
      "$out/ari-$be-app.txt" "arigl draws it live"
  done
fi

# --- 7. the launcher --------------------------------------------------------------------------

EARTH_ARIGL=$ARIGL EARTH_ARI=${ARI:-} DISPLAY=:0 bin/earth --dry-run -- --spin 60 >"$out/launcher.txt" 2>&1
check "bin/earth: arigl on a display, the app, its options passed on" "$out/launcher.txt" \
  "$ARIGL 'run' '$root/apps/earth/main.ari' '--spin' '60'"
EARTH_ARIGL=$ARIGL EARTH_ARI=${ARI:-} DISPLAY= WAYLAND_DISPLAY= bin/earth --dry-run >"$out/launcher-term.txt" 2>&1
check "bin/earth: no display, arigl --terminal" "$out/launcher-term.txt" "'run' '--terminal'"
EARTH_ARIGL=$ARIGL DISPLAY=:0 bin/earth --dry-run --shell >"$out/launcher-shell.txt" 2>&1
check "bin/earth --shell: the shell on the catalog, Earth open" "$out/launcher-shell.txt" \
  "shell.ari' '--catalog' '$root/apps/catalog.json' '--open' 'earth'"

finish
