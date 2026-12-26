#!/usr/bin/env bash
# tests/speech.sh: the speech components and their app, from this checkout.
#
#   ARIGL=/path/to/arigl ARI=/path/to/ari tests/speech.sh      # default: arigl and ari on PATH
#   ARI_OLD=/path/to/ari tests/speech.sh                        # also 6, with an ari without SP0
#
# The documents are components/speech_transcribe.ari, components/speech_speak.ari and
# apps/speech/main.ari. They need libcvc's speech service (SP0): a host whose `info --functions`
# lists speech.caps. With an arigl that has none, every check but the fixture's is skipped, with
# the reason, so CI passes until cvcpkg's hosts carry it (no version number tells an SP0 host
# apart). SP0's fake provider, which a host takes from CVC_SPEECH_FAKE=1 in its environment as it
# starts (a document can't turn it on), hears each sound in a recording as "sound N" and speaks
# text as tones: no model and no GPU.
#
#  1. tests/fixtures/two_sounds.wav is what tools/make_speech_fixture.py makes; arigl has the
#     speech forms (else the rest is skipped);
#  2. arigl check and ari check: the three documents load, with no warning but the optional
#     requirements a host lacks (ari has no stream verbs, so no microphone);
#  3. with the fake provider, each document's tests: block in arigl test, then in ari test;
#  4. arigl test without it: the same tests on a host with the service and no provider. A test
#     that needs the fake (or needs no provider) returns at once without it (or with it) and
#     passes, so in 3 and 4 the tests that show the mode print a line as their last form
#     ("speech-fake-ran: ...", "speech-noprovider-ran: ..."), and each run's report must have them;
#  5. snapshots with the fake provider: each component in an arigl window (a PNG), and in ari
#     (its text checked, and drawn as a PNG);
#  6. with ARI_OLD, an ari without SP0: the documents load, with notes, and each component says
#     the host has no speech service;
#  7. bin/speech --dry-run: arigl run on a display, ari run in a terminal (arigl --terminal has no
#     speech service).
#
# Outputs (reports, logs, pictures) go to $EARTH_TEST_OUT, as tests/run.sh's do, each named
# speech-*. With CVC_ARI_COVERAGE=DIR every host run writes its document coverage there. From Git
# Bash on Windows give ARI, ARIGL and ARI_OLD as POSIX paths (/c/...), and PYTHON=/path/to/python
# where python3 is missing or the Store's stub.
set -uo pipefail

# shellcheck source=tests/lib.sh
. "$(dirname "$0")/lib.sh"
case ${ARI_OLD:-} in /* | '') ;; *) ARI_OLD=$PWD/$ARI_OLD ;; esac
cd "$root"

# Document coverage (above): the directory made, and named absolutely for every host run.
if [ -n "${CVC_ARI_COVERAGE:-}" ]; then
  mkdir -p "$CVC_ARI_COVERAGE" && CVC_ARI_COVERAGE=$(cd "$CVC_ARI_COVERAGE" && pwd -P)
  export CVC_ARI_COVERAGE
fi

# Python 3, for the fixture's check and the pictures: $PYTHON, else python3, else python. On
# Windows the python3 on PATH may be the Microsoft Store's stub, which runs nothing.
py=
for p in "${PYTHON:-}" python3 python; do
  [ -n "$p" ] || continue
  if "$p" -c 'import sys; sys.exit(sys.version_info[0] != 3)' >/dev/null 2>&1; then
    py=$p
    break
  fi
done
if [ -n "$py" ] && [ "$py" != python3 ]; then python3() { "$py" "$@"; }; fi
pil=
[ -n "$py" ] && python3 -c 'import PIL' >/dev/null 2>&1 && pil=1

docs=(components/speech_transcribe.ari components/speech_speak.ari apps/speech/main.ari)
names=(transcribe speak app)

# has_speech HOST: HOST's info --functions lists speech.caps (Windows hosts end lines with CR).
# The listing is read whole before it is searched: a grep that stops at the first match (-q, or
# GNU grep writing to /dev/null) can leave the host or tr writing to a closed pipe, and with
# pipefail their SIGPIPE would read as no speech service.
has_speech() {
  local fns
  fns=$("$1" info --functions 2>/dev/null | tr -d '\r')
  grep -qE '^ +speech\.caps$' <<<"$fns"
}

# --- 1. the fixture and the hosts -------------------------------------------------------------

# The fixture first: it needs no speech service.
fixture=tests/fixtures/two_sounds.wav
if [ -z "$py" ]; then
  skip "$fixture is what tools/make_speech_fixture.py makes: no Python 3 (set PYTHON)"
elif python3 -P tools/make_speech_fixture.py "$work/two_sounds.wav" >"$work/fixture.txt" 2>&1 &&
   cmp -s "$work/two_sounds.wav" "$fixture"; then
  pass "$fixture is what tools/make_speech_fixture.py makes ($(wc -c <"$fixture" | tr -d ' ') bytes)"
else
  fail "$fixture is not what tools/make_speech_fixture.py makes" "$work/fixture.txt"
fi

if ! has_speech "$ARIGL"; then
  skip "speech: $ARIGL has no speech service (no speech.caps in its info --functions; SP0 adds it)"
  finish
  exit
fi
ari_speech=
if [ -z "$ARI" ]; then
  skip "speech: ari's checks, tests and snapshots: no ari (set ARI)"
elif has_speech "$ARI"; then
  ari_speech=1
else
  skip "speech: ari's checks, tests and snapshots: $ARI has no speech service (no SP0)"
fi

# --- 2. loading -------------------------------------------------------------------------------

# loads HOSTNAME HOST DOC NAME: HOST check DOC exits 0 with no warning but the optional
# requirements' notes (lib.sh's warnings).
loads() {
  local what=$1 host=$2 doc=$3 n=$4 log
  log=$out/speech-check-$what-$n.txt
  "$host" check "$doc" >"$log" 2>&1
  echo "exit $?" >>"$log"
  warnings "$log" >"$work/w.txt"
  if grep -q '^exit 0$' "$log" && [ ! -s "$work/w.txt" ]; then
    pass "$what check $doc: loads, no warning but optional requirements"
  else
    fail "$what check $doc" "$log"
  fi
}
for i in "${!docs[@]}"; do
  loads arigl "$ARIGL" "${docs[$i]}" "${names[$i]}"
  [ -n "$ari_speech" ] && loads ari "$ARI" "${docs[$i]}" "${names[$i]}"
done

# --- 3. and 4. the documents' tests -----------------------------------------------------------

# doc_test NAME WHAT COMMAND...: a test run's report in $out/NAME.txt, graded as tests/run.sh's
# doc_test grades one (its exit status).
doc_test() {
  local name=$1 what=$2
  shift 2
  "$@" >"$out/$name.txt" 2>&1
  echo "exit $?" >>"$out/$name.txt"
  if grep -q '^exit 0$' "$out/$name.txt"; then
    pass "$what $(grep -o '([0-9]* tests*, [0-9.]* s)' "$out/$name.txt" | head -1)"
  else
    fail "$what" "$out/$name.txt"
  fi
}
# ran NAME WHAT MARKER...: the run's report has each MARKER, the line a test that shows the mode
# prints as its last form. A missing one means the test returned at its guard: the host was not in
# the mode asked for (CVC_SPEECH_FAKE did not reach it, or a build without the fake provider).
ran() {
  local name=$1 what=$2
  shift 2
  check "$what reached their ends, not their guards" "$out/$name.txt" "$@"
}
for i in "${!docs[@]}"; do
  doc_test "speech-test-arigl-${names[$i]}" "arigl test, the fake provider: ${docs[$i]}" \
    env CVC_SPEECH_FAKE=1 "$ARIGL" test --width 640 --height 480 --timeout 120 "${docs[$i]}"
done
ran speech-test-arigl-transcribe "arigl test, the fake provider: Transcribe's tests that need it" \
  "speech-fake-ran: transcribe hears_a_recording" "speech-fake-ran: transcribe hears_the_microphone"
ran speech-test-arigl-speak "arigl test, the fake provider: Speak's tests that need it" \
  "speech-fake-ran: speak speaks_to_a_clip"
ran speech-test-arigl-app "arigl test, the fake provider: the app's tests that need it" \
  "speech-fake-ran: app a_kept_clip_is_transcribed"
if [ -n "$ari_speech" ]; then
  for i in "${!docs[@]}"; do
    doc_test "speech-test-ari-${names[$i]}" "ari test, the fake provider: ${docs[$i]}" \
      env CVC_SPEECH_FAKE=1 "$ARI" test --timeout 120 "${docs[$i]}"
  done
  # (ari has no microphone: Transcribe's microphone tests return at their guard there)
  ran speech-test-ari-transcribe "ari test, the fake provider: Transcribe's tests that need it" \
    "speech-fake-ran: transcribe hears_a_recording"
  ran speech-test-ari-speak "ari test, the fake provider: Speak's tests that need it" \
    "speech-fake-ran: speak speaks_to_a_clip"
  ran speech-test-ari-app "ari test, the fake provider: the app's tests that need it" \
    "speech-fake-ran: app a_kept_clip_is_transcribed"
fi
for i in "${!docs[@]}"; do
  doc_test "speech-test-arigl-noprovider-${names[$i]}" "arigl test, no provider: ${docs[$i]}" \
    env -u CVC_SPEECH_FAKE "$ARIGL" test --width 640 --height 480 --timeout 120 "${docs[$i]}"
done
ran speech-test-arigl-noprovider-transcribe "arigl test, no provider: Transcribe's tests of it" \
  "speech-noprovider-ran: transcribe no_provider_says_so"
ran speech-test-arigl-noprovider-speak "arigl test, no provider: Speak's tests of it" \
  "speech-noprovider-ran: speak no_provider_refuses"
ran speech-test-arigl-noprovider-app "arigl test, no provider: the app's tests of it" \
  "speech-noprovider-ran: app without_a_provider_both_say_so"

# --- 5. snapshots -----------------------------------------------------------------------------

# picture NAME PNG: a picture was drawn, more than a flat colour (counted with Pillow, where
# there is one).
picture() {
  local name=$1 png=$2
  if [ ! -s "$png" ]; then fail "$name: no picture at $png"; return; fi
  if [ -z "$pil" ]; then
    pass "$name ($(wc -c <"$png" | tr -d ' ') bytes; no Pillow to look inside)"
    return
  fi
  python3 -P - "$png" >"$work/pic.txt" 2>&1 <<'EOF'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGB")
colours = len(im.getcolors(1 << 24) or [])
print(f"{im.size[0]}x{im.size[1]}, {colours} colours")
sys.exit(0 if colours >= 8 else 1)
EOF
  if [ $? = 0 ]; then pass "$name ($(tail -1 "$work/pic.txt"))"; else fail "$name" "$work/pic.txt"; fi
}
# term NAME HOST DOC [VAR=VALUE...]: an ari snapshot of DOC with those in its environment, its
# text in $out/NAME.txt, drawn as $out/NAME.png; the text then ends its last line, so that a
# failure's listing of it (lib.sh's fail) does not run into the next report line
term() {
  local name=$1 host=$2 doc=$3
  shift 3
  env -u CVC_SPEECH_FAKE COLORTERM=truecolor TERM=xterm-256color "$@" "$host" snapshot --ansi \
    --width 80 --height 32 --frames 20 "$doc" >"$out/$name.txt" 2>"$out/$name.log"
  [ -z "$pil" ] || python3 -P tests/ansi2png.py "$out/$name.txt" "$out/$name.png" ${font:+--font "$font"}
  [ -z "$(tail -c 1 "$out/$name.txt")" ] || echo >>"$out/$name.txt"
}

for i in "${!docs[@]}"; do
  n=${names[$i]}
  CVC_SPEECH_FAKE=1 "$ARIGL" snapshot --width 960 --height 540 --frames 20 \
    --png "$out/speech-arigl-$n.png" "${docs[$i]}" >"$out/speech-arigl-$n.log" 2>&1
  picture "arigl snapshot, the fake provider: ${docs[$i]}" "$out/speech-arigl-$n.png"
  warnings "$out/speech-arigl-$n.log" >"$work/w.txt"
  if [ -s "$work/w.txt" ]; then fail "... with a warning" "$work/w.txt"; fi
done
if [ -n "$ari_speech" ]; then
  term speech-ari-transcribe "$ARI" components/speech_transcribe.ari CVC_SPEECH_FAKE=1
  check "ari snapshot, the fake provider: Transcribe, its model picker and the fake model" \
    "$out/speech-ari-transcribe.txt" "Transcribe" "Model" "fake-asr"
  term speech-ari-speak "$ARI" components/speech_speak.ari CVC_SPEECH_FAKE=1
  check "ari snapshot, the fake provider: Speak and the fake model" "$out/speech-ari-speak.txt" \
    "Speak" "fake-tts"
fi

# --- 6. an ari without SP0 --------------------------------------------------------------------

if [ -z "${ARI_OLD:-}" ]; then
  skip "an ari without SP0: set ARI_OLD (ari 4.0.21 or 4.0.23 from cvcpkg)"
elif has_speech "$ARI_OLD"; then
  skip "an ari without SP0: $ARI_OLD has the speech service"
else
  for i in "${!docs[@]}"; do loads ari-old "$ARI_OLD" "${docs[$i]}" "${names[$i]}"; done
  for i in 0 1; do
    n=${names[$i]}
    term "speech-ari-old-$n" "$ARI_OLD" "${docs[$i]}"
    check "ari without SP0: ${docs[$i]} says the host has no speech service" \
      "$out/speech-ari-old-$n.txt" "has no speech"
  done
fi

# --- 7. the launcher --------------------------------------------------------------------------

# launched NAME FILE HOST: FILE's command is HOST's `run` on the app, with no --terminal.
launched() {
  local name=$1 file=$2 host=$3
  if grep -qE "(^|[/\\])$host(\\.exe)? 'run'" "$file" && grep -qF "apps/speech/main.ari'" "$file" &&
     ! grep -qF "'--terminal'" "$file"; then
    pass "$name"
  else
    fail "$name" "$file"
  fi
}
if [ ! -f bin/speech ]; then
  fail "bin/speech: no launcher"
else
  # SPEECH_ARI and SPEECH_ARIGL name the hosts for it, as EARTH_* do for bin/earth
  SPEECH_ARIGL=$ARIGL SPEECH_ARI=$ARI DISPLAY=:0 sh bin/speech --dry-run >"$out/speech-launcher.txt" 2>&1
  launched "bin/speech: arigl run on a display, the app" "$out/speech-launcher.txt" arigl
  if [ -n "$ARI" ]; then
    SPEECH_ARIGL=$ARIGL SPEECH_ARI=$ARI DISPLAY= WAYLAND_DISPLAY= sh bin/speech --dry-run --terminal \
      >"$out/speech-launcher-term.txt" 2>&1
    launched "bin/speech --terminal: ari run (not arigl --terminal, which has no speech service)" \
      "$out/speech-launcher-term.txt" ari
  else
    skip "bin/speech --terminal: no ari (set ARI)"
  fi
fi

finish
