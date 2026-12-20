# The earth component's assets: where they come from

`components/earth_view.ari` draws these files. The textures are made from NASA images by
`tools/make_textures.py` and are NASA's work. The sphere mesh, the starfield and the terminal
frames are this repository's and fall under its MIT licence (`LICENSE`).

## NASA imagery

NASA's imagery is generally not subject to copyright in the United States (a work of the US
government). NASA asks to be credited, and does not endorse this project. The Earth Observatory
says its Blue Marble images are freely available to educators, scientists, museums, businesses
and the public.

| File | Made from | Credit |
|---|---|---|
| `textures/earth_atlas.jpg`, top two thirds: the day map | Blue Marble Next Generation, December 2004, with topography and bathymetry: `world.topo.bathy.200412.3x5400x2700.jpg` | NASA Earth Observatory (Reto Stöckli, NASA Goddard Space Flight Center) |
| `textures/earth_atlas.jpg`, bottom third, red: the ocean mask | the same, and Blue Marble Next Generation, December 2004, with topography only: `world.topo.200412.3x5400x2700.jpg` (its ocean is one flat colour; the mask is where it is, or where the two differ) | NASA Earth Observatory (Reto Stöckli) |
| `textures/earth_atlas.jpg`, bottom third, green: the city lights | Black Marble 2016, colour, 0.1 degree: `BlackMarble_2016_01deg.jpg` | NASA Earth Observatory images by Joshua Stevens, using Suomi NPP VIIRS data from Miguel Román, NASA Goddard Space Flight Center |
| `textures/clouds.jpg` | The Blue Marble (2002), clouds: `cloud_combined_2048.jpg` | NASA Goddard Space Flight Center; image by Reto Stöckli, enhancements by Robert Simmon |
| `frames/earth_*.jpg` | rendered from the scene above by `tools/render-frames.sh` | the textures' credits above |

The source files, as downloaded on 2026-12-19 from NASA's Earth Observatory
(`https://assets.science.nasa.gov/content/dam/science/esd/eo/`):

| File | Path under that URL | Pixels | SHA-256 |
|---|---|---|---|
| `world.topo.bathy.200412.3x5400x2700.jpg` | `images/bmng/bmng-topography-bathymetry/december/` | 5400 x 2700 | `a9f0088972dee0254610af851c4d6838ca3f2cf79176987e0a5713e2c15ec042` |
| `world.topo.200412.3x5400x2700.jpg` | `images/bmng/bmng-topography/december/` | 5400 x 2700 | `cbdcb991150b9609652e42bd6a0ceb85c0d738491f1f6c88be825da9c534ba59` |
| `cloud_combined_2048.jpg` | `content-feature/bluemarble/images/` | 2048 x 1024 | `daddaad84d7a33bbbc86cdda3f591099f57cee8607b7bcf3b67eb7e4f7a1c793` |
| `BlackMarble_2016_01deg.jpg` | `images/imagerecords/144000/144898/` | 3600 x 1800 | `d87de751a264e4f8ff69c68de5dab9606daee87a6f15ae743c93200743bd7ec1` |

Their pages: Blue Marble Next Generation,
https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/ (its "Credits": please
credit "NASA Earth Observatory"); The Blue Marble (2002),
https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/;
Black Marble flat maps, https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/.

## Ours

- `sphere.ply`: a unit UV sphere, made by `tools/make_sphere.py`.
- `textures/stars.jpg`: a starfield made by `tools/make_textures.py` from a fixed random seed; no
  catalogue or survey data.

## Not used

TX.WTF's SPA drew its earth with `earthmap1k.jpg`, `earthbump1k.jpg`, `earthspec1k.jpg`,
`earthcloudmap.jpg`, `earthcloudmaptrans.jpg` and `starfield.png` (cy-pca/txwtf-spa `web/textures/`).
They came with no licence, so none of them is here.
