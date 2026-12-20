# ariadne-components

A library of reusable [Ariadne](https://github.com/transfix/libcvc/blob/master/docs/ARIADNE.md)
components and apps, written as `.ari` documents, for any project built on libcvc's Ariadne
hosts (`ari`, `arigl`, and the arigl-web / ari wasm pages).

> **Status: starting.** The first app is **earth**, a rendered globe that can run as an
> app's main screen or inside a viewer window. It began life as TX.WTF's old WebGL
> page background.

## Layout

```
apps/<app>/        an app: a main document plus its components and assets
components/        components shared between apps and other projects
docs/              design notes
```

## License

MIT, see [LICENSE](LICENSE). Bundled assets (textures and the like) carry their own
notices next to them; only assets with a clear licence go in.
