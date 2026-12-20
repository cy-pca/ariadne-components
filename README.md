# ariadne-components

A library of reusable [Ariadne](https://github.com/transfix/libcvc/blob/master/docs/ARIADNE.md)
components and apps, written as `.ari` documents, for any project built on libcvc's Ariadne
hosts (`ari`, `arigl`, and the arigl-web / ari wasm pages). They run in the stock, packaged hosts:
no compiled code, no custom host, and the terminal is a first-class place to run them.

## Layout

```
apps/<app>/        an app: a main document
apps/catalog.json  the apps, for libcvc's Ariadne shell (arigl --shell apps/catalog.json)
components/        components shared between apps and other projects, each with its assets in
                   components/<name>/ and their notices next to them
bin/               launchers
web/               the web page's config, and the script that stages it beside arigl-web
recipes/           the cvcpkg recipe (ariadne-components)
tools/             what made the assets (meshes, textures, pre-rendered frames)
tests/, ci/        the tests and what CI runs them with
```

## earth

A turning globe under a sun: NASA's Blue Marble, the sun glinting on the oceans, the cities'
lights on the night side, a cloud layer drifting a little faster than the ground, the glow of the
atmosphere round the limb, and stars. It is TX.WTF's old WebGL page background
(cy-pca/txwtf-spa `web/js/backgrounds/earth.js`, three.js) as an Ariadne component, and it runs
both ways: as the main screen (the full-window main view behind every window) and in a viewer
window.

| The main screen (`bin/earth`) | In the Ariadne shell's viewer window | The shell's main screen |
|---|---|---|
| ![](docs/img/earth-main-screen.jpg) | ![](docs/img/earth-shell-window.jpg) | ![](docs/img/earth-shell-main-screen.jpg) |
| **A host's background** (`load:` with `view: main`, `--framing right`) | **arigl-web**, in a browser | **arigl --terminal** (half-blocks) |
| ![](docs/img/earth-host-background.jpg) | ![](docs/img/earth-web.jpg) | ![](docs/img/earth-arigl-terminal.jpg) |
| **ari** (FTXUI, no GL): the main window | **ari** (tvision): its window | |
| ![](docs/img/earth-ari-main-window.jpg) | ![](docs/img/earth-ari-tvision-window.jpg) | |

| | |
|---|---|
| `components/earth_view.ari` | the globe: the scene, its settings, and a terminal fallback |
| `apps/earth/main.ari` | the earth app: the globe as the main screen, with a View menu that moves it into a window and back |
| `apps/catalog.json` | the shell's catalog: Apps > Earth |
| `bin/earth` | the launcher |

### Running it

```sh
bin/earth                                   # arigl: the globe as the main screen
bin/earth -- --spin 240 --framing right     # its options after --
bin/earth --terminal                        # arigl --terminal: the scene in half-blocks or real pixels
bin/earth --shell                           # libcvc's Ariadne shell, with Earth open in its window
arigl --shell apps/catalog.json             # the same, by hand: Apps > Earth
```

In a browser: `web/stage.sh <prefix>/share/arigl-web OUT` lays arigl-web's page beside the
documents, with `web/ariadne.config.json` (the app, and the files it fetches beside it); serve OUT
and open it (`ari.html` for the terminal page).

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
| `--spin S` | seconds a turn; 0 holds it; 86164 turns it in step with the earth | 120 (the SPA's) |
| `--clouds`, `--no-clouds` | the cloud layer | on |
| `--glow`, `--no-glow` | the atmosphere's glow | on |
| `--sun DEG` | where the sun is, degrees to the left of the view: 0 lights the whole face, 90 puts the terminator down the middle, 180 shows the night side | 55 |
| `--size X` | the globe's size | 1 |
| `--framing F` | `center`, `right` or `left` (beside text, for a background), `close` (near the surface, as the SPA's satellite view) | `center` |
| `--tilt DEG` | the axis's tilt toward the viewer | 23.4 |
| `--start DEG` | the turn it starts at | from the UTC time of day, as the SPA |
| `--view V` | `window` or `main`: where a shell or host shows it as it opens (`main` asks for the main view, `request.main_view`) | `window` |

### Hosts

| Host | What it draws |
|---|---|
| `arigl` (a window), arigl-web | the scene, with its shaders (glint, night lights, clouds, glow) |
| `arigl --terminal` | the same scene, rendered offscreen and drawn behind the widgets: half-blocks, or a kitty or Sixel terminal's real pixels |
| `ari` (FTXUI, tvision): no GL | the globe pre-rendered from the same scene (`components/earth/frames/`, 24 frames a turn), turning frame by frame: in its window, or, from `apps/earth/main.ari`, as the main window's picture. In a terminal shell, *Set as the main window's picture* asks to make it the shell's |
| a scene host that runs no document shaders | the day map with plain lighting; the clouds and glow are left out |

`requires:` names what it needs: `gl.scene` and `gl.scene.shaders` (both optional, so `ari`
loads it and shows the fallback), and `request.main_view` and `request.main_window` (optional;
granted by a shell or a host that wants to let it ask).

### How it is drawn

- **One sphere mesh** (`components/earth/sphere.ply`, `tools/make_sphere.py`): libcvc's
  `source: { sphere: }` has no texture coordinates, so the globe, the clouds, the glow and the
  sky are this UV sphere, scaled (one `assets:` entry, shared).
- **The globe's texture is an atlas** (`components/earth/textures/earth_atlas.jpg`,
  `tools/make_textures.py`): the day map in its top two thirds, and below it the ocean mask (red)
  and the city lights (green). The material's `uv:` maps the mesh onto the day map, so a host that
  runs no shaders draws the plain globe. The shader (a `shader: fragment:` splice after VTK's
  texture step) reads the bottom third for the sun's glint, kept to the water, and the night
  lights, and lights the surface itself. It is written against the names both of VTK's polydata
  mappers have by then (the desktop's and WebGL2's low-memory one), which the tests check with
  `CVCGL_LOWMEM_MAPPER=force`.
- **The clouds** are a sphere 0.6% larger, its texture's brightness its opacity, turning 1.15
  times as fast as the ground. **The glow** is a sphere 6% larger, brightest just outside the limb.
- **The turning** is two looping `animations:` (`spin`, `drift`), their speed set from `--spin`.
- **The sun** stands still and the camera goes round it: `--sun` places the camera, once the
  scene has framed it, for the main view (`viewers.main.camera`) and arigl --terminal's view
  (`viewers.terminal.camera`).

### Assets

NASA imagery (Blue Marble Next Generation, The Blue Marble 2002 clouds, Black Marble 2016),
credited in [`components/earth/NOTICE.md`](components/earth/NOTICE.md) with each source file's
URL and checksum. `tools/make_textures.py` remakes the textures from those files, and
`tools/render-frames.sh` the terminal frames from the scene. The SPA's own textures had no licence
and are not used.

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
every picture for a lit globe under a dark sky (`tests/check_png.py`); `tests/web.sh` does the
same for the web page in headless Chromium (Playwright's, from cvcpkg). CI
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs it on the packaged hosts from
cvcpkg.org, under Xvfb, and keeps the pictures as the `screenshots` artifact.

## License

MIT, see [LICENSE](LICENSE). Bundled assets (textures and the like) carry their own
notices next to them; only assets with a clear licence go in.
