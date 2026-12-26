# Development

Working on ariadne-components: its tests, its GitHub Pages site and its cvcpkg package.

## Tests

```sh
ARIGL=~/deps/bin/arigl ARI=~/deps/bin/ari tests/run.sh
```

`tests/run.sh` snapshots the earth in each host (arigl's window, its low-memory mapper, the
shell's viewer window and main screen, arigl --terminal, ari with FTXUI and tvision) and checks
every picture for a lit globe under a dark sky (`tests/check_png.py`), and zoomed, that the
ground fills the view.

It checks today's clouds too:
- `tests/gibs_decode.py`: the shader reads every colour of GIBS's colour map as its value.
- A stand-in for GIBS on 127.0.0.1 (`tests/gibs_standin.py`): the live layer takes the packaged
  days' place, in both mappers, after asking for three days by `TIME`. These checks need an
  arigl with `raster-paint` and are skipped without one.
- A failed fetch, a reply that is no map, no network, `--no-live-clouds`, `ari` and an arigl
  without `raster-paint` all leave the packaged days, and the last four ask GIBS nothing.
- GIBS itself, when it can be reached; skipped when not, or with `EARTH_TEST_GIBS=0`.

And the relief tiers, from a stand-in for the cvcpkg registry on 127.0.0.1
(`tests/registry_standin.py`, the data store sent to it with `CVCPKG_URL`), whose packages are cut
from the committed atlas with each tier's day map tinted (`tests/tier_tint.py` measures the tints):
- far off nothing is asked of it; zoomed, the ground is drawn from the tiers' tiles; 300 km up,
  tier 3's are under the camera; in both mappers;
- the tiles wear the globe's look: at a transparency of 80 their sea is the globe's at 80, not
  60's, and at `--relief 0` their ground is shaded flat;
- `--no-tiers`, a network that doesn't reach cvcpkg.org and a registry without the packages leave
  the atlas, and the first two ask it nothing.

`tests/web.sh` does the same for the web page, zoomed too, in headless Chromium (Playwright's,
from cvcpkg). CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml)) runs it on the
packaged hosts from
cvcpkg.org, under Xvfb, and keeps the pictures as the `screenshots` artifact.

## Speech

```sh
ARIGL=<libcvc>/build/bin/arigl ARI=<libcvc>/build/bin/ari bash tests/speech.sh   # hosts with SP0
ARI_OLD=~/deps/bin/ari ARIGL=... ARI=... bash tests/speech.sh       # also an ari without it
SPEECH_PREFIX=~/deps ARIGL=... ARI=... bash tests/speech.sh         # also the real engines
```

`tests/speech.sh` tests the speech components ([speech.md](speech.md)) and their app against
libcvc's fake provider, so it needs no engine, no model and no GPU, and against the real engines
where `SPEECH_PREFIX` names a prefix that has them:

- `tests/fixtures/two_sounds.wav` is what `tools/make_speech_fixture.py` makes;
- on a host without SP0 (arigl or ari, whichever lacks it, and `ARI_OLD`): the documents load with
  only the optional requirements' notes, their tests pass on the no-speech path (both components'
  `asks_the_host` prints `speech-none-ran: ...` there), and in ari each component says the host has
  no speech service. A host before 4.0.23 fails a test run on any optional requirement it lacks
  ([transfix/libcvc#2061](https://github.com/transfix/libcvc/pull/2061) made them notes), so on
  4.0.21 and 4.0.22 those tests are skipped, saying why;
- `bin/speech --dry-run`: `arigl run` on a display, `ari run` in a terminal;

The rest needs an arigl with SP0:

- `arigl check` and `ari check` of the three documents: no warning but the optional requirements'
  notes;
- each document's own `tests:` block, in `arigl test` and `ari test` with `CVC_SPEECH_FAKE=1`, and
  in `arigl test` again without it (a host with the service and no provider). A test that needs
  the fake, or needs no provider, returns at its guard in the other mode and passes, so the tests
  that show each mode print a line as their last form (`speech-fake-ran: ...`,
  `speech-noprovider-ran: ...`), and the script fails a run whose report lacks them;
- snapshots with the fake provider: each document in an arigl window (PNGs), and each component in
  ari, its text checked for the window and the fake's model;
- with `SPEECH_PREFIX` (libcvc's native provider, SP1): Transcribe's and Speak's tests in
  `arigl test` with the engines and models installed there, whose real-engine tests
  (`hears_speech_for_real`: Speak's engine says a sentence, Transcribe hears it back, and its words
  are checked; `speaks_for_real`) print `speech-native-ran: ...` at their ends. Every other run
  has the native provider off (`CVC_SPEECH_NATIVE=0`), so engines installed beside a host change
  nothing in them. Without `SPEECH_PREFIX` this part is skipped.

Its reports, logs and pictures go to `$EARTH_TEST_OUT` as `tests/run.sh`'s do, each named
`speech-*`, and `CVC_ARI_COVERAGE` works as there.

The fake provider is there only when the host's environment has `CVC_SPEECH_FAKE=1` as it starts:
a document cannot turn it on, so the script sets it for each run. It hears each sound in a
recording as `sound N`, and speaks text as a tone of 0.06 s a character (*Trying it* in
[speech.md](speech.md)). The recording the tests read, `tests/fixtures/two_sounds.wav`, is made by
`tools/make_speech_fixture.py`: 16 kHz mono 16-bit PCM, a 300 Hz tone at half scale for 0.5 s, 0.5 s
of quiet, the tone for 0.3 s and 0.3 s of quiet, which the fake hears as `sound 1 sound 2`.

The tests are programs, not clicks: `arigl test` plays no scripted input, so every button calls a
named function, and each component takes a `request` key that a test (or another document) writes.
`file-pick` needs a person, so the tests give recordings and text files as bytes. The microphone is
tested with the capture's test tone, where the host has the stream verbs (arigl); muting it for a
moment ends each sound.

**It needs a host with libcvc's speech service, SP0**
([transfix/libcvc#2068](https://github.com/transfix/libcvc/pull/2068)), and no release has it yet.
The script asks `"$ARIGL" info --functions` for `speech.caps` (the SP0 branch reports the released
version, 4.0.23, so the version cannot tell) and, when it is not there, runs the no-speech checks
above and skips the rest, saying why. CI ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml))
runs it after `tests/run.sh` on the packaged hosts (4.0.23), so CI checks the no-speech path until
a libcvc release with SP0 is on cvcpkg.

**On Windows, with a local SP0 build.** Until then, test against a libcvc build of SP0's branch
(`feat/speech-sp0`):

1. Configure it with cvcGL and both terminal backends: `-DCVC_BUILD_CVCGL=ON -DCVC_BUILD_ARI=ON
   -DCVC_BUILD_ARIGL=ON -DCVC_BUILD_TESTS=ON`, with FTXUI and tvision found (the configure prints
   `FTXUI terminal backend ENABLED`, `tvision terminal backend ENABLED` and `cvcGL: SDL3
   input/peripheral seam ENABLED`). FFmpeg (`CVC_FFMPEG_*`, from cvcpkg's `ffmpeg-lgpl`) is
   optional: without it `audio:` shows *unsupported*, and a clip cannot be played by hand.
2. Build the targets `ari`, `arigl` and `speech_test`. `arigl.exe info --functions` then lists
   `speech.caps`, and `ari.exe info` says FTXUI is there. A build with no cvcGL or FTXUI can still
   `ari check` a document (it loads it and checks its `requires:`), but not test, snapshot or run
   it.
3. In Git Bash, from this checkout, with the build's `bin` and its dependencies' DLLs on `PATH`.
   The fixture's check and the pictures need Python 3 (with Pillow, to look inside the pictures):
   set `PYTHON=/c/.../python.exe` where `python3` is missing or is the Microsoft Store's stub.

   ```sh
   B=/c/src/libcvc/build-win/bin           # the build's hosts
   ARIGL=$B/arigl.exe ARI=$B/ari.exe bash tests/speech.sh
   CVC_SPEECH_FAKE=1 $B/arigl.exe test --width 640 --height 480 --timeout 120 \
     components/speech_transcribe.ari      # one document's tests
   ```

   Name the hosts by POSIX paths (`/c/...`), `ARI_OLD` too: `tests/lib.sh` takes any other as
   relative to the working directory. `arigl test` draws offscreen with the desktop's own GL in an
   interactive session, with no Xvfb or Mesa.
4. A real microphone can only be tried by hand: `CVC_SPEECH_PREFIX=C:/deps arigl.exe run
   apps/speech/main.ari` with the engines installed there (or `CVC_SPEECH_FAKE=1` and
   `--no-saved-settings` for the fake, which shows each sound as `sound N` and whose models then
   stay out of the user's speech settings), then *Microphone*, the first input, Start, and speak.
5. The real engines (*Real speech* in [speech.md](speech.md)), from cvcpkg into a prefix of their
   own:

   ```sh
   cvcpkg install whisper-cpp-cuda whisper-cpp-model-base-en audio-cpp-cuda \
     audio-cpp-model-kokoro-82m-q8-0 --prefix /c/deps/speech
   SPEECH_PREFIX='C:\deps\speech' ARIGL=$B/arigl.exe ARI=$B/ari.exe bash tests/speech.sh
   ```

   On Windows give `SPEECH_PREFIX` as a Windows path: the host reads it, and several are
   separated by `;`.

Without SP0, the documents still load: `ari check` and `arigl check` on 4.0.21 and 4.0.23 give
only the optional requirements' notes, and the components say the host has no speech service.

## The site

`site/build.py` builds the GitHub Pages site from `site/components.json`, one entry per
component (its pictures, demos, usage and options):

- the gallery, `index.html`;
- `shell/`: libcvc's Ariadne shell (`shell.ari`, from the libcvc tag of the arigl-web release) on
  `apps/catalog.json`, every component one of its applications;
- `<slug>/`: each component's own app, whose demo links add its options as `?arg=`.

<img src="img/site-gallery.jpg" alt="The site's gallery: the components, their demos and pictures" width="49%"> <img src="img/site-shell.jpg" alt="The shell page: the Launcher, and the earth open in its viewer window" width="49%">

The pages share one copy of arigl-web (`web/`) and of the documents (`files/`).
[`.github/workflows/pages.yml`](../.github/workflows/pages.yml) builds it on every push and pull
request and checks it in headless Chromium (`tests/site.sh`), then deploys it from `main`. A new
component joins the site with an entry in `site/components.json` and its app in
`apps/catalog.json`.

```sh
python3 site/build.py <prefix>/share/arigl-web <libcvc>/src/cvc/ariadne/components/shell.ari _site
python3 -m http.server -d _site    # then http://localhost:8000/
```

## Packaging

`recipes/ariadne-components` is a cvcpkg recipe (documents and assets, `platform: any`) that
installs `share/ariadne-components/`, each component again under
`share/libcvc/ariadne/components/ariadne-components/` (so `cvc://components/ariadne-components/...`
finds it), and the launchers `bin/earth` and `bin/speech` (with their `.cmd`s). It depends on the
`arigl` and `ari` packages. CI builds and packs it and checks the install
(`ci/check-packages.sh`).

Publishing it to cvcpkg.org, under the cy-pca organisation, is
[`.github/workflows/publish.yml`](../.github/workflows/publish.yml), run by hand from `main` after the
recipe's `upstream_version` or `cvc_revision` is bumped. It packs the recipe, installs the archive
beside the packaged hosts, runs `ci/check-packages.sh` on it, and only then publishes it and
pushes the recipe's metadata, with this repository's `CVCPKG_PUBLISHER_TOKEN` secret (a cvcpkg.org
publisher token for cy-pca). Without the secret, or with *dry run* ticked, it stops before
publishing and keeps the archive as an artifact. Then:

```sh
cvcpkg install ariadne-components --prefix ~/deps    # with arigl and ari
~/deps/bin/earth
```
