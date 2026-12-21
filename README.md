# ariadne-components

A library of reusable [Ariadne](https://github.com/transfix/libcvc/blob/master/docs/ARIADNE.md)
components and apps, written as `.ari` documents, for any project built on libcvc's Ariadne
hosts (`ari`, `arigl`, and the arigl-web / ari wasm pages). They run in the stock, packaged hosts:
no compiled code, no custom host, and the terminal is a first-class place to run them.

**Try them live: https://cy-pca.github.io/ariadne-components/** shows every component, and runs
them in libcvc's Ariadne shell in a web page: pick one from its Launcher or Apps menu. It needs a
browser with WebAssembly JSPI (Chrome 137, Firefox 153 or Safari 27 and later).

## Layout

```
apps/<app>/        an app: a main document
apps/catalog.json  the apps, for libcvc's Ariadne shell (arigl --shell apps/catalog.json)
components/        components shared between apps and other projects, each with its assets in
                   components/<name>/ and their notices next to them
bin/               launchers
web/               the web page's config, and the script that stages it beside arigl-web
site/              the GitHub Pages site: its manifest, build script and stylesheet
recipes/           the cvcpkg recipe (ariadne-components)
tools/             what made the assets (meshes, textures, pre-rendered frames)
tests/, ci/        the tests and what CI runs them with
```

## earth

The earth and the moon under the sun, where they are now: NASA's Blue Marble, lit for the date
and the UTC time (the sub-solar point and the season's tilt from a low-precision solar
ephemeris), the sun glinting on the oceans, the land's relief and the sea floor's from NOAA's
ETOPO 2022, the cities' lights on the night side, two layers of evolving clouds (today's, from
NASA GIBS, where the network reaches it), the glow of the atmosphere round the limb, the sun in
the sky, and the moon where a lunar ephemeris puts it, in its phase, its shadow falling on the
earth when it hides the sun. It can be zoomed in on, low over a place. It began as TX.WTF's old
WebGL page background (cy-pca/txwtf-spa
`web/js/backgrounds/earth.js`, three.js), and it runs both ways: as the main screen (the
full-window main view behind every window) and in a viewer window.

| The main screen (`bin/earth`) | In the Ariadne shell's viewer window | The shell's main screen |
|---|---|---|
| ![](docs/img/earth-main-screen.jpg) | ![](docs/img/earth-shell-window.jpg) | ![](docs/img/earth-shell-main-screen.jpg) |
| **A host's background** (`load:` with `view: main`, `--framing right`) | **arigl-web**, in a browser | **arigl --terminal** (half-blocks) |
| ![](docs/img/earth-host-background.jpg) | ![](docs/img/earth-web.jpg) | ![](docs/img/earth-arigl-terminal.jpg) |
| **Sunrise** (`--framing sunrise`): the sun past the limb, the cities' lights | **The 2026-08-12 eclipse**: the moon's shadow over the North Atlantic | **The moon** (`--framing system`), where it is, in its phase |
| ![](docs/img/earth-sunrise.jpg) | ![](docs/img/earth-eclipse.jpg) | ![](docs/img/earth-system.jpg) |
| **ari** (FTXUI, no GL): the main window | **ari** (tvision): its window | **Close** (`--framing close`), the SPA's satellite view |
| ![](docs/img/earth-ari-main-window.jpg) | ![](docs/img/earth-ari-tvision-window.jpg) | ![](docs/img/earth-close.jpg) |
| **Zoomed** (`--framing zoom --place -40,172 --altitude 2500`): New Zealand, its shelves and the trenches to its north-east | **Japan** (`--place 37,142 --altitude 2500`): its relief and the Japan Trench | **The same view before ETOPO**: the GEBCO bump map's steps |
| ![](docs/img/earth-zoom.jpg) | ![](docs/img/earth-zoom-japan.jpg) | ![](docs/img/earth-zoom-before.jpg) |

| | |
|---|---|
| `components/earth_view.ari` | the globe: the scene, its settings, and a terminal fallback |
| `apps/earth/main.ari` | the earth app: the globe as the main screen, with a View menu that moves it into a window and back |
| `apps/catalog.json` | the shell's catalog: Apps > Earth |
| `bin/earth`, `bin/earth.cmd` | the launcher (POSIX sh; Windows cmd) |

### Running it

```sh
bin/earth                                   # arigl: the globe as the main screen
bin/earth -- --spin 240 --framing right     # its options after --
bin/earth --terminal                        # arigl --terminal: the scene in half-blocks or real pixels
bin/earth --shell                           # libcvc's Ariadne shell, with Earth open in its window
bin/earth --offline                         # no network: the packaged clouds, not today's
arigl --shell apps/catalog.json             # the same, by hand: Apps > Earth
```

In a browser: `web/stage.sh <prefix>/share/arigl-web OUT` lays arigl-web's page beside the
documents, with `web/ariadne.config.json` (the app, the files it fetches beside it, and
`--net-allow https://gibs.earthdata.nasa.gov` for today's clouds); serve OUT and open it
(`ari.html` for the terminal page).

In the shell, Earth opens in its viewer window. Its application menu's *Show in the main view*
makes it the shell's main screen, and *Show in a window* (or Escape held for a second) puts it
back. Its *Globe* page is in the shell's Settings.

### In another document

Installed (`cvcpkg install ariadne-components`), the component is
`cvc://components/ariadne-components/earth_view.ari`. As a host's background:

```yaml
front: app.front                     # the application in the main view
root:
  - load: cvc://components/ariadne-components/earth_view.ari
    as: earth
    view: main                       # behind every window; leave it out for a viewer window
    argv: [--framing, right, --spin, "240"]
```

From a checkout, load `components/earth_view.ari` by its relative path instead.

### Options

Given on the command line (or a `load:`'s `argv:`), and live afterwards under `earth.*` (its
*Earth controls* window, its settings page, or a program's `state-set`):

| Option | What | Default |
|---|---|---|
| `--time T` | the moment shown, seconds since 1970 UTC | now |
| `--spin S` | seconds a turn: 86400 is real time; 120 the SPA's spin (the clock then runs 720 times as fast, the sun and the moon with it); 0 holds it | 86400 |
| `--clouds`, `--no-clouds` | the cloud layers | on |
| `--weather S` | seconds a day of the clouds' weather takes; 0 holds it | 60 |
| `--live-clouds`, `--no-live-clouds` | today's clouds from NASA GIBS, where the host's network reaches `https://gibs.earthdata.nasa.gov` (and has `raster-paint`, after libcvc 4.0.21); else the packaged days | on |
| `--glow`, `--no-glow` | the atmosphere's glow | on |
| `--moon`, `--no-moon` | the moon | on |
| `--moon-distance D` | the moon's distance as drawn, earth radii, or `true` (about 60; then it is seldom in view). Its shadow always comes from the real distances | 10 |
| `--sun DEG` | where the camera is: the angle at the earth from the sun round to it. 0 lights the whole face, 90 puts the terminator down the middle, 180 looks at the night side | 30 |
| `--size X` | the globe's size | 1 |
| `--framing F` | `center`; `right` or `left` (beside text, for a background); `close` (near the surface, as the SPA's satellite view); `sunrise` (from the night side, the sun coming up past the limb); `system` (back far enough to see the moon go round); `zoom` (low over a place, looking north across it) | `center` |
| `--place LAT,LON` | `zoom`: the place, in degrees, south and west negative. It turns with the earth and the camera follows it. Without it, the point that faces the camera at the `--sun` angle, with the ground turning under it | the point facing the camera |
| `--altitude KM` | `zoom`: the camera's height over the place. The mouse wheel changes it after that | 1500 |
| `--view V` | `window` or `main`: where a shell or host shows it as it opens (`main` asks for the main view, `request.main_view`) | `window` |

### Hosts

| Host | What it draws |
|---|---|
| `arigl` (a window), arigl-web | the scene, with its shaders (glint, night lights, clouds, glow) |
| `arigl --terminal` | the same scene, rendered offscreen and drawn behind the widgets: half-blocks, or a kitty or Sixel terminal's real pixels |
| `ari` (FTXUI, tvision): no GL | the globe pre-rendered from the same scene for each hour of a day (`components/earth/frames/`), the hour's frame shown: in its window, or, from `apps/earth/main.ari`, as the main window's picture. In a terminal shell, *Set as the main window's picture* asks to make it the shell's |
| a scene host that runs no document shaders | the day map with plain lighting; the clouds and glow are left out |

`requires:` names what it needs: `gl.scene` and `gl.scene.shaders` (both optional, so `ari`
loads it and shows the fallback), and `request.main_view` and `request.main_window` (optional;
granted by a shell or a host that wants to let it ask).

### How it is drawn

- **One sphere mesh** (`components/earth/sphere.ply`, `tools/make_sphere.py`). libcvc's
  `source: { sphere: }` has no texture coordinates, so every round thing is this UV sphere,
  scaled: the globe, the clouds, the glow, the moon, the sun, the shadow's shell and the sky.
- **The sun stands still.** It is the scene's one light, and a disc with a glare round it.
  - Each tick a program works out where the sun and the moon are for the moment shown, using the
    Astronomical Almanac's low-precision formulas (the sun to about 0.01°, the moon to about 0.3°).
  - It then tilts the earth's axis toward the sun by the declination and turns the earth so the
    sub-solar meridian faces it. Everything is written as node `matrix` keys, because the DSL
    has no `atan2` or `asin` yet.
  - `--sun` and `--framing` move the camera, not the sun.
- **The globe's texture is an atlas** (`components/earth/textures/earth_atlas.jpg`,
  `tools/make_textures.py`).
  - The day map fills its top half. Below it, at the same resolution, are the ocean mask (red),
    the city lights (green) and the elevation (blue: ETOPO's, below).
  - The material's `uv:` maps the mesh onto the day map, so a host that runs no shaders draws
    the plain globe.
  - The shader is a `shader: fragment:` splice after VTK's texture step. It reads the bottom
    half: it bump-maps the land, shades the sea by its depth, keeps the sun's glint to the water,
    and lights the night side's cities.
  - The splice uses only names both of VTK's polydata mappers have by then (the desktop's and
    WebGL2's low-memory one), which the tests check with `CVCGL_LOWMEM_MAPPER=force`.
- **The clouds** are two shells, 0.6% and 1.2% above the ground, drifting east over it.
  - The low one takes its texture from NASA's 2002 cloud map. It is thickened or thinned by five
    days of MODIS daily cloud fraction (from GIBS, smoothed to the weather's scale), cross-fading
    from day to day, with fractal noise that forms and breaks the clouds as it goes.
  - The high one is thin cirrus along the parallels.
  - Shaders get no clock, so an animation of the shells' colour carries the weather's time.
- **Today's clouds** take the low shell's place where the host's network reaches GIBS.
  - They are a third shell, wearing a raster the document paints (a live texture,
    `material: { texture: { stream } }`).
  - A program `on_tick` spawns keeps it, so the tick never waits on the network. Each round it
    fetches GIBS's maps of MODIS (Aqua) cloud fraction for the day before yesterday, yesterday
    and today (UTC), with `http-get`. It paints them in that order with `raster-paint`, each over
    the one before, so every place shows the newest day that saw it: today's swaths so far over
    yesterday's whole day. It goes round again every three hours.
  - Terra's MODIS maps on GIBS end on 2026-12-02, so the maps are Aqua's.
  - `raster-paint` comes after libcvc 4.0.21. A host without it, with no network, with every
    fetch failing, or without the shaders (`ari`) draws the packaged days as before.
  - Its shader turns GIBS's colours back into the cover: the colour map is 101 colours in 16
    runs, decoded texel by texel (`texelFetch`) before any filtering. The gaps between swaths
    are filled from beside them, and the same noise gives the cover its thick and thin.
- **The moon** is the LRO colour map, bump-mapped from LOLA's heights. Its near side faces the
  earth, and the same sun lights it, so it shows its phase.
- **Its shadow** is a shell round the earth.
  - Its matrix points at the moon, and its bound opacity carries the moon's real distance: the two
    inputs a shader can be given.
  - Each point darkens by the share of the sun's disc the moon hides from it. That gives the
    penumbra, and the umbra's dark spot in a total eclipse; at 2026-08-12 17:46 UTC it lies over
    Iceland.
- **The glow** is a sphere 6% larger, brightest just outside the limb.
- **The relief** is NOAA's ETOPO 2022 (60 arc-seconds), in the atlas's blue channel: the land's
  height and the sea floor's depth, signed and square-root companded so the plains and the shelves
  keep their detail.
  - The shader bump-maps the land, its relief exaggerated about 18 times. Its slope is taken from
    four taps a texel apart, not from screen derivatives, so a close view is smooth rather than
    faceted texel by texel.
  - The water stays flat for the glint. The sea is lighter over the shelves and darker over the
    deep, and its floor's slopes show through it, most where it is shallow.
- **The zoom** puts the orbit camera's centre on the place and works out its angles from the
  place's up and north every tick, with a small polynomial `atan2` (the DSL has none yet). Low over
  the ground the camera's clipping range is set rather than fitted, since the fitted one, sized to
  the sky, would cut the ground away. The cloud layers thin out there, the 2002 map being too
  coarse to look at from so close.
  - The atlas is all the detail there is for now. Finer tiers of ETOPO (packaged in cvcpkg,
    fetched as the view needs them) and libcvc's scene-graph LOD to switch them are the next
    step.

### Offline, and fresher clouds

Everything the earth draws ships with it: the textures in this repository and its cvcpkg
package, and their sources in the `nasa-earth-imagery` and `noaa-etopo-2022` packages. Where the
host's network reaches NASA GIBS (`bin/earth`, `bin/earth.cmd` and the web page allow
`https://gibs.earthdata.nasa.gov`, and no other origin), today's clouds come over the packaged
days once they are in. A native host with no network draws the last cloud maps packaged, and one
that loses it keeps the maps it has painted until it reaches GIBS again; `bin/earth --offline`
asks for no network at all.

The packaged days are refreshed by `tools/refresh-clouds.py` (below, *Refreshing the packaged
clouds*), which `.github/workflows/refresh-clouds.yml` runs every week.

### Refreshing the packaged clouds

```sh
python3 tools/refresh-clouds.py --cvcpkg ~/src/cvcpkg --arigl ~/deps/bin/arigl [--pr]
```

1. It finds the newest five whole days of MODIS (Aqua) cloud fraction on GIBS: each day's map
   must have data over 90% of the globe, as a finished day's does. A recipe that still has
   Terra's days is moved to Aqua's, since Terra's maps end on 2026-12-02.
2. It downloads those days. The rest of what `clouds.jpg` is made from, the 2002 clouds and
   GIBS's colour map, comes from the `nasa-earth-imagery` recipe's URLs, or from `--sources DIR`
   where it holds them; each is checked against the recipe's sha256.
3. It remakes `components/earth/textures/clouds.jpg` (`tools/make_textures.py --only clouds`,
   which needs no ETOPO) and the terminal frames (`tools/render-frames.sh`, which needs a
   display).
4. It writes the five days and their sha256s into `components/earth/NOTICE.md`.
5. In the cvcpkg checkout it bumps the `nasa-earth-imagery` recipe: the version is the day of
   the run, with the new days and sums in `build.sh`.
6. With `--pr` it commits each change on a branch and opens a pull request in
   cy-pca/ariadne-components and in cy-pca/cvcpkg. The cvcpkg branch starts from `main` once
   the recipe is there, else from the recipe's own branch. It never publishes a package:
   publishing is a separate step for the owner.

The workflow runs it on Mondays (and by hand: *Run workflow*). Opening the pull requests needs
the `CLOUDS_REFRESH_TOKEN` secret: a fine-grained token with contents and pull-request write on
both repositories, since a pull request opened with the workflow's own token runs no checks.
Without the secret the workflow runs the refresh anyway and keeps its outputs as an artifact.

### Assets

NASA imagery (Blue Marble Next Generation, The Blue Marble 2002 clouds, Black Marble 2016, MODIS
daily cloud fraction from GIBS, today's at run time, the CGI Moon Kit) and NOAA NCEI's ETOPO 2022
relief, credited in [`components/earth/NOTICE.md`](components/earth/NOTICE.md) with each source
file's URL and checksum.

- `tools/make_textures.py` remakes the textures from those files: the `nasa-earth-imagery`
  cvcpkg package's `share/nasa-earth-imagery`, and `noaa-etopo-2022`'s `share/noaa-etopo-2022`,
  given as `--etopo`.
- `tools/make_sphere.py` makes the sphere mesh, and `tools/render-frames.sh` the terminal frames
  from the scene.
- The SPA's own textures had no licence and are not used.

## The site

`site/build.py` builds the GitHub Pages site from `site/components.json`, one entry per
component (its pictures, demos, usage and options):

- the gallery, `index.html`;
- `shell/`: libcvc's Ariadne shell (`shell.ari`, from the libcvc tag of the arigl-web release) on
  `apps/catalog.json`, every component one of its applications;
- `<slug>/`: each component's own app, whose demo links add its options as `?arg=`.

<img src="docs/img/site-gallery.jpg" alt="The site's gallery: the components, their demos and pictures" width="49%"> <img src="docs/img/site-shell.jpg" alt="The shell page: the Launcher, and the earth open in its viewer window" width="49%">

The pages share one copy of arigl-web (`web/`) and of the documents (`files/`).
[`.github/workflows/pages.yml`](.github/workflows/pages.yml) builds it on every push and pull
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
finds it), and `bin/earth`. It depends on the `arigl` and `ari` packages. CI builds and packs it
and checks the install (`ci/check-packages.sh`); publishing is a separate step.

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

`tests/web.sh` does the same for the web page, zoomed too, in headless Chromium (Playwright's,
from cvcpkg). CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs it on the
packaged hosts from
cvcpkg.org, under Xvfb, and keeps the pictures as the `screenshots` artifact.

## License

MIT, see [LICENSE](LICENSE). Bundled assets (textures and the like) carry their own
notices next to them; only assets with a clear licence go in. The site's CyberPC Angel logo and
mark are CyberPC Angel, LLC's, not MIT ([site/img/NOTICE.md](site/img/NOTICE.md)).
