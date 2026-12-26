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
finds it), and `bin/earth`. It depends on the `arigl` and `ari` packages. CI builds and packs it
and checks the install (`ci/check-packages.sh`).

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
