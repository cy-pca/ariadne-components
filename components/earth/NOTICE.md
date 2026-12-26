# The earth component's assets: where they come from

`components/earth_view.ari` draws these files. `tools/make_textures.py` makes the textures from
NASA's images and NOAA's relief, and they are NASA's and NOAA's work. The sphere mesh, the
starfield and the terminal frames are this repository's and fall under its MIT licence
(`LICENSE`).

## NASA imagery

NASA's imagery is generally not subject to copyright in the United States, as a work of the US
government. NASA asks to be credited, and it does not endorse this project. The Earth
Observatory says its Blue Marble images are freely available to educators, scientists, museums,
businesses and the public.

| File | Made from | Credit |
|---|---|---|
| `textures/earth_atlas.jpg`, top half: the day map | Blue Marble Next Generation, December 2004, with topography and bathymetry: `world.topo.bathy.200412.3x5400x2700.jpg` | NASA Earth Observatory (Reto Stöckli, NASA Goddard Space Flight Center) |
| `textures/earth_atlas.jpg`, bottom half, red: the ocean mask | the same image, plus Blue Marble Next Generation, December 2004, with topography only: `world.topo.200412.3x5400x2700.jpg`. The topography-only map's ocean is one flat colour; the mask is where that colour is, or where the two images differ | NASA Earth Observatory (Reto Stöckli) |
| `textures/earth_atlas.jpg`, bottom half, green: the city lights | Black Marble 2016, colour, 0.1 degree: `BlackMarble_2016_01deg.jpg` | NASA Earth Observatory images by Joshua Stevens, using Suomi NPP VIIRS data from Miguel Román, NASA Goddard Space Flight Center |
| `textures/earth_atlas.jpg`, bottom half, blue: the elevation (the land's relief and the sea's depth) | ETOPO 2022, 60 arc-seconds, surface: `ETOPO_2022_v1_60s_N90W180_surface.tif` (below) | NOAA National Centers for Environmental Information |
| `textures/clouds.jpg`: the top half, and the bottom half's red and green (five days' cloud fraction) | MODIS on Terra, daily cloud fraction (day), 2026-11-26 to 2026-11-30, from NASA's Global Imagery Browse Services (GIBS) WMS at 2048 × 1024: `MODIS_Terra_Cloud_Fraction_Day_<date>.png`. GIBS draws them with its colour map `MODIS_Cloud_Fraction.xml`, which turns their colours back into values | Imagery from NASA's Global Imagery Browse Services (GIBS), part of NASA's Earth Science Data and Information System (ESDIS); MODIS Atmosphere, NASA Goddard Space Flight Center |
| today's clouds (not a file here: fetched at run time where the host's network reaches GIBS, and kept only in memory) | MODIS on Aqua, daily cloud fraction (day), the day before yesterday, yesterday and today (UTC), from GIBS's WMS at 2048 × 1024 (`components/earth_view.ari`'s `live.url`), drawn with the same colour map. Terra's MODIS maps on GIBS end on 2026-12-02 | Imagery from NASA's Global Imagery Browse Services (GIBS), part of NASA's Earth Science Data and Information System (ESDIS); MODIS Atmosphere, NASA Goddard Space Flight Center |
| `textures/clouds.jpg`, bottom half, blue: the clouds' texture | The Blue Marble (2002), clouds: `cloud_combined_2048.jpg` | NASA Goddard Space Flight Center; image by Reto Stöckli, enhancements by Robert Simmon |
| `textures/moon_atlas.jpg`: the moon's colour (top two thirds) and height (bottom third) | NASA's CGI Moon Kit: `lroc_color_poles_2k.tif` (LRO LROC WAC colour) and `ldem_3_8bit.jpg` (LOLA elevation) | NASA's Scientific Visualization Studio (Ernie Wright), using Lunar Reconnaissance Orbiter data (LROC, LOLA) |
| `frames/earth_*.jpg` | rendered from the scene above by `tools/render-frames.sh` | the textures' credits above |
| `icons/earth-*.png` | the app's icon, drawn by `tools/make_icons.py` from `textures/earth_atlas.jpg` (the day map, the ocean mask and the depth) and `textures/clouds.jpg` (the 2002 Blue Marble's clouds) | the textures' credits above |
| the relief tiers' tiles (not files here: the `earth-relief-l1`, `-l2` and `-l3` cvcpkg packages, fetched at run time where the host's network reaches cvcpkg.org) | cut by `tools/make_tiles.py`, laid out as `textures/earth_atlas.jpg` is, from the same Blue Marble Next Generation maps and Black Marble 2016, and ETOPO 2022 (below: 60 arc-seconds for tiers 1 and 2, 30 for tier 3) | the credits of the atlas's rows above, and NOAA's below |

## NOAA's relief: ETOPO 2022

ETOPO 2022 was produced by the NOAA National Centers for Environmental Information and is not
subject to copyright protection within the United States. NOAA asks that it be cited:

> NOAA National Centers for Environmental Information. 2022: ETOPO 2022 15 Arc-Second Global
> Relief Model. NOAA National Centers for Environmental Information.
> https://doi.org/10.25921/fd45-gt74 . Accessed 2026-12-20.

NOAA's terms, from its metadata: NOAA and NCEI make no warranty, expressed or implied, regarding
the data, and cannot assume liability for any damages caused by errors or omissions in it. It is
not to be used for navigation. NOAA does not endorse this project. Landing page:
https://www.ncei.noaa.gov/products/etopo-global-relief-model.

| File | Where | Cells | Bytes | SHA-256 |
|---|---|---|---|---|
| `ETOPO_2022_v1_60s_N90W180_surface.tif` | `https://www.ngdc.noaa.gov/mgg/global/relief/ETOPO2022/data/60s/60s_surface_elev_gtif/` | 21600 x 10800 | 465,969,062 | `9d27d4b8ea8e76977e2988bca667d7c8fa68b927355feffcddd6b4875a7fd08e` |

The noaa-etopo-2022 cvcpkg package holds the same file. The relief tiers' tier 3 is cut from the
30 arc-second grid, `ETOPO_2022_v1_30s_N90W180_surface.tif` (`.../ETOPO2022/data/30s/30s_surface_elev_gtif/`,
43200 x 21600 cells, 1,585,813,987 bytes, SHA-256
`8630abc401cc6bdd30b507a68d3eb9eda5b65f5636f7199e4b1eefd476b5a9e2`), which the noaa-etopo-2022-30s
package holds.

The source files, as the nasa-earth-imagery cvcpkg package holds them (version 2026.12.20;
`tools/refresh-clouds.py` brings its cloud days up to date):

| File | Where | Pixels | SHA-256 |
|---|---|---|---|
| `world.topo.bathy.200412.3x5400x2700.jpg` | `https://assets.science.nasa.gov/content/dam/science/esd/eo/images/bmng/bmng-topography-bathymetry/december/` | 5400 x 2700 | `a9f0088972dee0254610af851c4d6838ca3f2cf79176987e0a5713e2c15ec042` |
| `world.topo.200412.3x5400x2700.jpg` | `.../esd/eo/images/bmng/bmng-topography/december/` | 5400 x 2700 | `cbdcb991150b9609652e42bd6a0ceb85c0d738491f1f6c88be825da9c534ba59` |
| `cloud_combined_2048.jpg` | `.../esd/eo/content-feature/bluemarble/images/` | 2048 x 1024 | `daddaad84d7a33bbbc86cdda3f591099f57cee8607b7bcf3b67eb7e4f7a1c793` |
| `BlackMarble_2016_01deg.jpg` | `.../esd/eo/images/imagerecords/144000/144898/` | 3600 x 1800 | `d87de751a264e4f8ff69c68de5dab9606daee87a6f15ae743c93200743bd7ec1` |
| `lroc_color_poles_2k.tif` | `https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/` | 2048 x 1024 | `13b797422e8c4b8607ff2b2623ac3a046a6da0132d567c2d272d92fad7052c4a` |
| `ldem_3_8bit.jpg` | the same | 1024 x 512 | `6d93f887e7d8bedfe35ab89ba785e5e3ca12381bd092a5e6abe2c707dda8bb98` |
| `MODIS_Cloud_Fraction.xml` | `https://gibs.earthdata.nasa.gov/colormaps/v1.3/` | | `2c6b94b2ac521a4bf5056e84d71fc37d22b71f8217d7838031c73f1c7e3c6760` |
| `MODIS_Terra_Cloud_Fraction_Day_2026-11-26.png` | GIBS WMS (`https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi`, `LAYERS=MODIS_Terra_Cloud_Fraction_Day`, `BBOX=-90,-180,90,180`, `TIME=<date>`) | 2048 x 1024 | `54cc65de984a4965f3181ef17d94c2e262522198a6184800e8056888a5e1331d` |
| `..._2026-11-27.png` | the same | 2048 x 1024 | `7b8012f99d676b16a97772da524d0090be6eba22c99cbcdf87c04f83648ac23c` |
| `..._2026-11-28.png` | the same | 2048 x 1024 | `bcce9606a981894c3d9d904a0b24ae6fe7e0bfc4d4379f65f1b304f09fd95a5a` |
| `..._2026-11-29.png` | the same | 2048 x 1024 | `fd95d30d81f74d07d86026676d07c908192f0f8e27ecfa4e1a73bec5552bbd66` |
| `..._2026-11-30.png` | the same | 2048 x 1024 | `02d55994b4882e53bb5ec34f2f5686bca7ed08e554a43879bab68409f03b87bc` |

The source pages:
- Blue Marble Next Generation:
  https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/. Its "Credits"
  section asks for the credit "NASA Earth Observatory". Its topography and bathymetry maps:
  https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/topography-bathymetry-maps/.
- The Blue Marble (2002):
  https://science.nasa.gov/earth/earth-observatory/the-blue-marble-true-color-global-imagery-at-1km-resolution/.
- The Black Marble flat maps: https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/.
- The CGI Moon Kit: https://svs.gsfc.nasa.gov/4720.
- GIBS: https://www.earthdata.nasa.gov/engage/open-data-services-software/earthdata-developer-portal/gibs-api.
  NASA Earth Observations (NEO) served these daily maps until it closed in September 2026.

## Ours

- `sphere.ply`: a unit UV sphere, made by `tools/make_sphere.py`.
- `textures/stars.jpg`: a starfield made by `tools/make_textures.py` from a fixed random seed; no
  catalogue or survey data.

## Not used

TX.WTF's old page drew its earth with `earthmap1k.jpg`, `earthbump1k.jpg`, `earthspec1k.jpg`,
`earthcloudmap.jpg`, `earthcloudmaptrans.jpg` and `starfield.png` (its `web/textures/`).
They came with no licence, so none of them is here.
