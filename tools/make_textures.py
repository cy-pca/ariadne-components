#!/usr/bin/env python3
"""tools/make_textures.py: the earth component's textures, from NASA's images and NOAA's relief.

    python3 tools/make_textures.py SRC --etopo ETOPO [OUT]      # OUT: components/earth/textures
    python3 tools/make_textures.py SRC --only clouds [OUT]      # clouds.jpg alone (no ETOPO: the
                                                                # cloud days' refresh)

SRC is a directory holding NASA's source images (the nasa-earth-imagery cvcpkg package's
share/nasa-earth-imagery, or the same files downloaded by hand; components/earth/NOTICE.md lists
each file, where it comes from and its checksum):

    world.topo.bathy.200412.3x5400x2700.jpg   Blue Marble Next Generation, December, with
                                              topography and bathymetry: the day map
    world.topo.200412.3x5400x2700.jpg         the same with topography only: its ocean is one
                                              flat colour, which gives the ocean mask
    cloud_combined_2048.jpg                   The Blue Marble (2002) clouds
    BlackMarble_2016_01deg.jpg                Black Marble 2016 city lights
    MODIS_<Terra|Aqua>_Cloud_Fraction_Day_<date>.png  daily cloud fraction (MODIS on Terra or
                                              Aqua, NASA GIBS's WMS at 2048 x 1024), five
                                              consecutive days (the newest five, by date); and
    MODIS_Cloud_Fraction.xml                  the GIBS colour map they are drawn with
    lroc_color_poles_2k.tif                   NASA SVS's CGI Moon Kit: the moon's colour (LRO)
    ldem_3_8bit.jpg                           ... and its elevation (LOLA)

ETOPO is NOAA NCEI's ETOPO 2022 global relief, the 60 arc-second "surface" GeoTIFF (the
noaa-etopo-2022 cvcpkg package's share/noaa-etopo-2022/ETOPO_2022_v1_60s_N90W180_surface.tif, or
the directory holding it): the land's height and the sea floor's depth, in metres, the ice sheets'
tops over Greenland and Antarctica.

It writes, at sizes a web page can load:

    earth_atlas.jpg   2048 x 2048. The top 2048 x 1024 is the day map. The bottom 2048 x 1024 is
                      the surface data the globe's shader reads: red is the ocean mask (1 on
                      water, where the sun glints), green the city lights (the night side's
                      glow), blue the elevation (ETOPO's: the relief's bump map, and the sea's
                      depth, which shades the water and its floor). A host that runs no shaders
                      shows the day map alone (the globe's material maps its texture coordinates
                      onto the top half).
    clouds.jpg        2048 x 2048, two maps of the cloud cover one above the other, read by the
                      cloud layer's shader: the top's red, green and blue and the bottom's red
                      and green are the five days' cloud fraction (the GIBS colours turned back
                      into their values, a day's gaps filled from the other days, then from the
                      2002 map, and smoothed to the weather's large scale), which it cross-fades
                      as its weather turns; the bottom's blue is the 2002 cloud map, the clouds'
                      texture.
    moon_atlas.jpg    2048 x 1536: the moon's colour on top, its height below (red; the moon's
                      shader bump-maps it).
    stars.jpg         2048 x 1024: a starfield, made here from a fixed seed (no NASA data).

The elevation (blue) is signed and square-root companded, so the plains and the shelves keep
their detail: 0.5 + 0.5 * sqrt(e / 8800) on land, 0.5 - 0.5 * sqrt(-e / 11000) under the sea
(the shader's eElev turns it back into metres).

Needs Pillow (with libtiff, for the GeoTIFF) and NumPy, and about 4 GB of memory. The output is
deterministic for the same inputs.
"""
import argparse
import glob
import os
import re
import sys

import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None  # ETOPO's 60 arc-second grid is 233 million cells

W, H = 2048, 1024  # the day map and the clouds
AUX_H = 1024  # the surface data's rows in the atlas
LAND_MAX, SEA_MAX = 8800.0, 11000.0  # metres: the elevation's encoding (eElev in the shader)

SOURCES = {
    "day": "world.topo.bathy.200412.3x5400x2700.jpg",
    "flat": "world.topo.200412.3x5400x2700.jpg",
    "clouds": "cloud_combined_2048.jpg",
    "lights": "BlackMarble_2016_01deg.jpg",
    "colormap": "MODIS_Cloud_Fraction.xml",
    "moon": "lroc_color_poles_2k.tif",
    "moon_height": "ldem_3_8bit.jpg",
}
ETOPO = "ETOPO_2022_v1_60s_N90W180_surface.tif"
DAYS = 5  # the daily cloud maps the cloud layer cross-fades
FLAT_OCEAN = np.array([2, 5, 20])  # the topography-only map's ocean colour
# GIBS's colour map, MODIS_Cloud_Fraction.xml, as 16 runs: (BASE, CH, FIRST, N) is the values FIRST
# to FIRST + N - 1 (percent), drawn as the colour BASE with its channel CH (0 red, 1 green, 2 blue)
# counting up from BASE's. Today's clouds' shader decodes GIBS's pictures by these runs
# (components/earth_view.ari, eGibsValue); gibs_palette checks the map is still them.
GIBS_RUNS = [
    ((102, 0, 119), 1, 0, 6), ((183, 15, 141), 1, 6, 6), ((0, 0, 100), 1, 12, 7),
    ((0, 0, 170), 1, 19, 6), ((0, 0, 255), 1, 25, 6), ((0, 136, 238), 0, 31, 7),
    ((0, 80, 0), 0, 38, 6), ((0, 136, 0), 0, 44, 6), ((0, 220, 0), 0, 50, 7),
    ((255, 255, 0), 2, 57, 6), ((240, 190, 64), 2, 63, 6), ((187, 136, 0), 2, 69, 7),
    ((122, 90, 3), 2, 76, 6), ((110, 0, 0), 2, 82, 6), ((170, 0, 0), 2, 88, 7),
    ((255, 0, 0), 2, 95, 6),
]


def gibs_runs_palette():
    """GIBS_RUNS as a colour map: each colour (0xRRGGBB) its value, 0..1."""
    pal = {}
    for base, ch, first, n in GIBS_RUNS:
        for k in range(n):
            rgb = list(base)
            rgb[ch] += k
            pal[(rgb[0] << 16) | (rgb[1] << 8) | rgb[2]] = (first + k) / 100.0
    return pal


def load(src, key):
    path = os.path.join(src, SOURCES[key])
    if not os.path.isfile(path):
        sys.exit(f"make_textures: {path} is missing (see components/earth/NOTICE.md)")
    return Image.open(path).convert("RGB")


# --- the relief ------------------------------------------------------------------------------

class Relief:
    """ETOPO 2022's elevation in metres, as a 32-bit float image, with where its cells lie: the
    west and north edges of its first cell and a cell's size, in degrees."""

    def __init__(self, path):
        if os.path.isdir(path):
            path = os.path.join(path, ETOPO)
        if not os.path.isfile(path):
            sys.exit(f"make_textures: {path} is missing (the noaa-etopo-2022 package; see "
                     "components/earth/NOTICE.md)")
        img = Image.open(path)
        if img.mode not in ("F", "I;16S", "I;16", "I"):
            sys.exit(f"make_textures: {path}: a {img.mode} image, not an elevation grid")
        tags = img.tag_v2
        scale, tie = tags.get(33550), tags.get(33922)  # ModelPixelScale, ModelTiepoint
        if not scale or not tie:
            sys.exit(f"make_textures: {path} has no GeoTIFF georeference")
        self.dx, self.dy = float(scale[0]), float(scale[1])
        west, north = float(tie[3]) - float(tie[0]) * self.dx, float(tie[4]) + float(tie[1]) * self.dy
        keys = tags.get(34735)  # GeoKeyDirectory: GTRasterTypeGeoKey (1025) 2 is PixelIsPoint
        point = False
        if keys:
            for k in range(4, len(keys) - 3, 4):
                if keys[k] == 1025 and keys[k + 3] == 2:
                    point = True
        if point:  # the tie point is the first cell's centre, not its corner
            west, north = west - self.dx / 2, north + self.dy / 2
        a = np.asarray(img.convert("F"), dtype=np.float32)
        nodata = tags.get(42113)  # GDAL_NODATA: ETOPO's is -99999, and no cell of it has it
        bad = ~np.isfinite(a)
        if nodata not in (None, ""):
            bad |= a == np.float32(float(str(nodata).strip("\x00 ")))
        a = np.where(bad, 0.0, a).astype(np.float32)
        # a grid that repeats its first column at +180 drops it, so the columns wrap round
        cols = int(round(360.0 / self.dx))
        if a.shape[1] > cols:
            a = a[:, :cols]
        self.west, self.north = west, north
        self.rows, self.cols = a.shape
        print(f"make_textures: {os.path.basename(path)}: {self.cols} x {self.rows}, "
              f"{a.min():.0f} to {a.max():.0f} m")
        self.grid = Image.fromarray(a, mode="F")

    def sample(self, size, west, north, east, south, resample=Image.BOX):
        """The elevation over a box of longitude and latitude (degrees; west may be below -180 and
        east above 180, north above 90 and south below -90), SIZE (w, h) cells, as a float array."""
        return resample_box(self.grid, size, west, north, east, south,
                            self.west, self.north, self.dx, self.dy, resample)


def resample_box(img, size, west, north, east, south, west0, north0, dx, dy, resample):
    """IMG, an equirectangular map whose first cell's west and north edges are WEST0 and NORTH0
    and whose cells are DX by DY degrees, resampled over the box WEST..EAST, NORTH..SOUTH to SIZE.
    The longitudes wrap round; past a pole the last row repeats. Returns a float32 array, or for an
    RGB or L image an image."""
    w0, h0 = img.size
    x0, x1 = (west - west0) / dx, (east - west0) / dx
    y0, y1 = (north0 - north) / dy, (north0 - south) / dy
    # pad: a strip of the other side of the map beyond each edge, and the end rows repeated
    pad_x = int(np.ceil(max(0.0, -x0, x1 - w0))) + 4
    pad_y = int(np.ceil(max(0.0, -y0, y1 - h0))) + 4
    if pad_x or pad_y:
        a = np.asarray(img)
        a = np.concatenate([a[:, w0 - pad_x:], a, a[:, :pad_x]], axis=1)
        a = np.concatenate([np.repeat(a[:1], pad_y, axis=0), a, np.repeat(a[-1:], pad_y, axis=0)], axis=0)
        src = Image.fromarray(a, mode=img.mode)
    else:
        src = img
    out = src.resize(size, resample, box=(x0 + pad_x, y0 + pad_y, x1 + pad_x, y1 + pad_y))
    return np.asarray(out, dtype=np.float32) if img.mode == "F" else out


def encode_elevation(e):
    """Metres to the elevation channel, 0..255: signed, square-root companded (the module's
    docstring; the shader's eElev decodes it)."""
    land = 0.5 + 0.5 * np.sqrt(np.clip(e, 0.0, LAND_MAX) / LAND_MAX)
    sea = 0.5 - 0.5 * np.sqrt(np.clip(-e, 0.0, SEA_MAX) / SEA_MAX)
    v = np.where(e >= 0.0, land, sea)
    return Image.fromarray((v * 255.0 + 0.5).astype(np.uint8))


# --- the surface data ------------------------------------------------------------------------

def water(day, flat):
    """1 on water at the day map's resolution: where the topography-only map has its flat ocean
    colour, or where the bathymetry map differs from it (the shallows and shelves it shades). Sea
    ice and lakes the maps draw as land stay land."""
    a = np.asarray(flat).astype(np.int16)
    b = np.asarray(day).astype(np.int16)
    is_flat = np.abs(a - FLAT_OCEAN).sum(axis=2) <= 9
    shaded = np.abs(a - b).sum(axis=2) > 12
    m = Image.fromarray(((is_flat | shaded) * 255).astype(np.uint8))
    return m.filter(ImageFilter.MedianFilter(5))  # JPEG speckle inland


def lights_level(img):
    """The night lights' brightness, the dim haze of the land taken off."""
    g = np.asarray(img).astype(np.float32)
    g = np.clip((g - 28.0) / (255.0 - 28.0), 0.0, 1.0) ** 1.2
    return Image.fromarray((g * 255.0 + 0.5).astype(np.uint8))


def atlas_surface(mask, lights, relief):
    """The atlas's bottom half: the ocean mask, the lights and the elevation, W x AUX_H."""
    m = mask.resize((W, AUX_H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.0))  # a soft coastline
    g = lights_level(lights.convert("L").resize((W, AUX_H), Image.LANCZOS))
    e = relief.sample((W, AUX_H), -180.0, 90.0, 180.0, -90.0)
    b = encode_elevation(e).filter(ImageFilter.GaussianBlur(0.5))
    return Image.merge("RGB", (m, g, b))


# --- the clouds ------------------------------------------------------------------------------

def gibs_palette(src):
    """The GIBS colour map: each colour its cloud fraction, 0..1."""
    path = os.path.join(src, SOURCES["colormap"])
    if not os.path.isfile(path):
        sys.exit(f"make_textures: {path} is missing (see components/earth/NOTICE.md)")
    text = open(path, encoding="utf-8").read()
    pal = {}
    for r, g, b, transparent, value in re.findall(
            r'rgb="(\d+),(\d+),(\d+)" transparent="(\w+)" sourceValue="\d+" value="([\d.]+)"', text):
        if transparent == "false":
            pal[(int(r) << 16) | (int(g) << 8) | int(b)] = float(value) / 100.0
    if len(pal) < 50:
        sys.exit(f"make_textures: {path} is not the cloud fraction colour map")
    if pal != gibs_runs_palette():
        sys.exit(f"make_textures: {path} is not the colour map today's clouds' shader decodes "
                 "(GIBS_RUNS, and eGibsValue in components/earth_view.ari): update both")
    return pal


def cloud_days(src, legacy):
    """The five days' cloud fraction maps, W x H in 0..1, oldest first: each GIBS picture's colours
    turned back into their values, its gaps (no data: transparent) filled from the mean of the
    other days there, then from the 2002 map."""
    files = sorted(glob.glob(os.path.join(src, "MODIS_*_Cloud_Fraction_Day_*.png")),
                   key=lambda f: os.path.basename(f).rsplit("_", 1)[-1])[-DAYS:]
    if len(files) != DAYS:
        sys.exit(f"make_textures: need {DAYS} MODIS_<Terra|Aqua>_Cloud_Fraction_Day_<date>.png in {src}, "
                 f"found {len(files)}")
    pal = gibs_palette(src)
    lut_keys = np.array(sorted(pal), dtype=np.int64)
    lut_vals = np.array([pal[k] for k in lut_keys], dtype=np.float32)
    days, valid = [], []
    for f in files:
        a = np.asarray(Image.open(f).convert("RGBA").resize((W, H), Image.NEAREST)).astype(np.int64)
        key = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
        idx = np.clip(np.searchsorted(lut_keys, key), 0, len(lut_keys) - 1)
        ok = (a[..., 3] > 0) & (lut_keys[idx] == key)
        days.append(np.where(ok, lut_vals[idx], 0.0))
        valid.append(ok)
    days, valid = np.stack(days), np.stack(valid)
    count = valid.sum(axis=0)
    mean = np.where(count > 0, (days * valid).sum(axis=0) / np.maximum(count, 1), legacy)
    filled = np.where(valid, days, mean[None])
    # Kept as the weather's large scale only, smoothed hard: a day's swaths, taken hours apart,
    # meet in seams, and its granules' edges are straight; the cloud layer takes its texture from
    # the 2002 map and the detail from its own noise.
    return [Image.fromarray((np.clip(d, 0, 1) * 255 + 0.5).astype(np.uint8))
            .filter(ImageFilter.GaussianBlur(7.0)) for d in filled], files


def stars(seed=1977):
    """A starfield on an equirectangular map: stars spread evenly over the sphere (more per
    row near the equator), mostly faint, a few bright, tinted from blue-white to orange."""
    rng = np.random.default_rng(seed)
    img = np.zeros((H, W, 3), np.float32)
    n = 9000
    z = rng.uniform(-1.0, 1.0, n)  # uniform on the sphere: z uniform, longitude uniform
    lon = rng.uniform(0.0, 1.0, n)
    rows = np.clip(((1.0 - (np.arcsin(z) / np.pi + 0.5)) * H).astype(int), 0, H - 1)
    cols = np.clip((lon * W).astype(int), 0, W - 1)
    mag = rng.power(6.0, n)  # brightness, most of them faint
    bright = 0.15 + 0.85 * (1.0 - mag) ** 3
    tint = rng.uniform(0.0, 1.0, n)
    colour = np.stack([0.85 + 0.15 * tint, 0.85 + 0.05 * tint, 1.0 - 0.25 * tint], axis=1)
    for r, c, b, col in zip(rows, cols, bright, colour):
        img[r, c] += b * col
        if b > 0.55:  # the brightest bleed into their neighbours
            for dr, dc in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                img[(r + dr) % H, (c + dc) % W] += 0.35 * b * col
    return Image.fromarray((np.clip(img, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8))


def make_clouds(a):
    """clouds.jpg: the five days' cover and the 2002 clouds (the module docstring)."""
    legacy_img = load(a.src, "clouds").convert("L").resize((W, H), Image.LANCZOS)
    legacy = np.asarray(legacy_img).astype(np.float32) / 255.0
    days, files = cloud_days(a.src, legacy)
    clouds = Image.new("RGB", (W, 2 * H))
    clouds.paste(Image.merge("RGB", (days[0], days[1], days[2])), (0, 0))
    clouds.paste(Image.merge("RGB", (days[3], days[4], legacy_img)), (0, H))
    path = os.path.join(a.out, "clouds.jpg")
    clouds.save(path, quality=a.quality - 11, subsampling=0, optimize=True)
    print("make_textures: the cloud days:", ", ".join(os.path.basename(f) for f in files))
    if a.only:
        print(f"make_textures: {path}: {os.path.getsize(path) // 1024} KiB")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("src", help="the directory holding the NASA source images")
    p.add_argument("out", nargs="?", default="components/earth/textures")
    p.add_argument("--etopo",
                   help=f"ETOPO 2022's 60 arc-second surface GeoTIFF, or the directory holding {ETOPO}")
    p.add_argument("--only", choices=["clouds"],
                   help="make clouds.jpg alone, from the 2002 clouds, the colour map and the days")
    p.add_argument("--quality", type=int, default=87, help="JPEG quality (default 87)")
    a = p.parse_args()
    if not a.only and not a.etopo:
        p.error("--etopo is needed for the atlas (or --only clouds)")
    os.makedirs(a.out, exist_ok=True)
    if a.only == "clouds":
        make_clouds(a)
        return

    day, flat = load(a.src, "day"), load(a.src, "flat")
    lights = load(a.src, "lights")
    relief = Relief(a.etopo)
    mask = water(day, flat)
    atlas = Image.new("RGB", (W, H + AUX_H))
    atlas.paste(day.resize((W, H), Image.LANCZOS), (0, 0))
    atlas.paste(atlas_surface(mask, lights, relief), (0, H))
    # 4:4:4, so the surface data's three channels don't bleed into each other
    jpeg = {"quality": a.quality, "subsampling": 0, "optimize": True, "progressive": False}
    atlas.save(os.path.join(a.out, "earth_atlas.jpg"), **jpeg)

    make_clouds(a)

    moon = Image.new("RGB", (W, H + H // 2))
    moon.paste(load(a.src, "moon").resize((W, H), Image.LANCZOS), (0, 0))
    height = load(a.src, "moon_height").convert("L").resize((W, H // 2), Image.LANCZOS)
    moon.paste(Image.merge("RGB", (height, height, height)), (0, H))
    moon.save(os.path.join(a.out, "moon_atlas.jpg"), quality=a.quality - 4, optimize=True)

    stars().save(os.path.join(a.out, "stars.jpg"), quality=90, subsampling=0, optimize=True)

    for name in ("earth_atlas.jpg", "clouds.jpg", "moon_atlas.jpg", "stars.jpg"):
        path = os.path.join(a.out, name)
        print(f"make_textures: {path}: {os.path.getsize(path) // 1024} KiB")


if __name__ == "__main__":
    main()
