# shellcheck shell=bash
# tests/lib.sh: what the test scripts share. Sourced, not run.
#
# After sourcing: $root (the checkout), $ARI, $ARIGL, $out (outputs and screenshots, kept) and
# $work (scratch, removed on exit), and pass / fail / skip / check / check_not / finish.

here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)
root=$(dirname "$here")

ARI=${ARI:-$(command -v ari || true)}
ARIGL=${ARIGL:-$(command -v arigl || true)}
if [ -z "$ARIGL" ] || [ ! -x "$ARIGL" ]; then
  echo "tests: no arigl (put it on PATH, or set ARIGL=/path/to/arigl)" >&2
  exit 2
fi
case $ARI in /* | '') ;; *) ARI=$PWD/$ARI ;; esac
case $ARIGL in /*) ;; *) ARIGL=$PWD/$ARIGL ;; esac
export LC_ALL=C.UTF-8 LANG=C.UTF-8 # FTXUI and tvision draw box glyphs only in a UTF-8 locale

out=${EARTH_TEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/earth-test.XXXXXX")}
mkdir -p "$out" && out=$(cd "$out" && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/earth-work.XXXXXX")
trap 'rm -rf "$work"' EXIT

# A font for the terminal screenshots (tests/ansi2png.py): the one libcvc ships beside the hosts.
font=$(dirname "$ARIGL")/../share/libcvc/fonts/DejaVuSansMono.ttf
[ -f "$font" ] || font=

passed=0 failed=0 skipped=0
pass() { passed=$((passed + 1)); printf 'ok    %s\n' "$1"; }
fail() { failed=$((failed + 1)); printf 'FAIL  %s\n' "$1"; [ -n "${2:-}" ] && sed 's/^/      | /' "$2" | head -40; }
skip() { skipped=$((skipped + 1)); printf 'skip  %s\n' "$1"; }
finish() {
  printf '\n%d passed, %d failed, %d skipped; outputs in %s\n' "$passed" "$failed" "$skipped" "$out"
  [ "$failed" = 0 ]
}

# check NAME FILE TEXT...: FILE contains every TEXT, as fixed strings.
check() {
  local name=$1 file=$2 missing='' t
  shift 2
  for t in "$@"; do
    grep -qF -- "$t" "$file" || missing="$missing [$t]"
  done
  if [ -z "$missing" ]; then pass "$name"; else fail "$name: missing$missing" "$file"; fi
}
# check_not NAME FILE TEXT...: FILE contains none of them.
check_not() {
  local name=$1 file=$2 found='' t
  shift 2
  for t in "$@"; do
    grep -qF -- "$t" "$file" && found="$found [$t]"
  done
  if [ -z "$found" ]; then pass "$name"; else fail "$name: found$found" "$file"; fi
}
# check_png NAME PNG ARGS...: tests/check_png.py's checks of a picture (it says what it measured).
check_png() {
  local name=$1 png=$2
  shift 2
  if [ ! -s "$png" ]; then fail "$name: no picture at $png"; return; fi
  if python3 -P "$here/check_png.py" "$png" "$@" >"$work/png.txt" 2>&1; then
    pass "$name ($(tail -1 "$work/png.txt"))"
  else
    fail "$name" "$work/png.txt"
  fi
}
# warnings FILE: FILE's warnings, less the ones a host without GL or a shell gives every document
# that lists them as optional (gl.scene, gl.scene.shaders, request.*).
warnings() {
  grep -i 'warning' "$1" | grep -v 'optional requirement' | grep -v 'declares a scene but no SceneAdapter' || true
}
