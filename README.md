# ariadne-components

Reusable components and apps for libcvc's
[Ariadne](https://github.com/transfix/libcvc/blob/master/docs/ARIADNE.md), written as `.ari`
documents. They run in libcvc's stock, packaged hosts (`arigl` in a window, arigl-web in a browser,
`ari` in a terminal, and the Ariadne shell, which runs them as its applications) with no compiled
code and no custom host, so any project built on those hosts can use them.

**Try them live:** https://cy-pca.github.io/ariadne-components/, every component but Speech (not on
the site yet) running in libcvc's Ariadne shell in your browser (it needs WebAssembly JSPI: Chrome
137, Firefox 153 or Safari 27 and later).

![The earth as the main screen](docs/img/earth-main-screen.jpg)

## Components

| Component | What it is | Documentation |
|---|---|---|
| **Earth** (`components/earth_view.ari`, app `apps/earth/`) | The earth and the moon under the sun, where they are now: the WGS 84 globe with NASA's imagery and ETOPO 2022's relief, live clouds from NASA GIBS, both kinds of eclipse, a time scrubber; as a main screen or in a viewer window | [docs/earth.md](docs/earth.md) |
| **Speech** (`components/speech_transcribe.ari`, `components/speech_speak.ari`, app `apps/speech/`) | Speech to text and text to speech through the host's speech service: Transcribe hears the microphone or a recording, Speak reads a typed prompt or a text file aloud; the user picks the model, and sees where it ran. It needs a host with libcvc's speech service (SP0), which no release has yet | [docs/speech.md](docs/speech.md) |

## Using them

```sh
cvcpkg install ariadne-components --prefix ~/deps    # with the arigl and ari hosts
~/deps/bin/earth                                     # an app, through its launcher
~/deps/bin/arigl --shell ~/deps/share/ariadne-components/apps/catalog.json   # the catalog in the shell (not Speech yet)
```

In another document, an installed component is `cvc://components/ariadne-components/<name>.ari`:

```yaml
root:
  - load: cvc://components/ariadne-components/earth_view.ari
    as: earth
```

Each component's page lists its options and how it draws.

## Layout

```
components/        the components, each with its assets and their notices in components/<name>/
apps/              apps built on them, and apps/catalog.json, the Ariadne shell's catalog
bin/               launchers
docs/              each component's documentation, and development.md
site/, web/        the GitHub Pages site, and the web page's config
recipes/           the cvcpkg recipe (ariadne-components)
tools/, tests/, ci/   what made the assets, the tests, and what CI runs them with
```

## Development

[docs/development.md](docs/development.md): the tests (`tests/run.sh`, `tests/speech.sh`,
`tests/web.sh`, `tests/site.sh`), the site's build, and packaging and publishing to cvcpkg.org.

## License

MIT, see [LICENSE](LICENSE). Bundled assets carry their own notices next to them, and only assets
with a clear licence go in. The site's CyberPC Angel logo and mark are CyberPC Angel, LLC's, not
MIT ([site/img/NOTICE.md](site/img/NOTICE.md)).
