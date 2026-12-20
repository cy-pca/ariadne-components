#!/usr/bin/env python3
"""tools/make_textures.py: the earth component's textures, from NASA's images.

    python3 tools/make_textures.py SRC [OUT]      # OUT defaults to components/earth/textures

SRC is a directory holding the source images (the nasa-earth-imagery cvcpkg package's
share/nasa-earth-imagery, or the same files downloaded by hand; components/earth/NOTICE.md lists
each file, where it comes from and its checksum):

    world.topo.bathy.200412.3x5400x2700.jpg   Blue Marble Next Generation, December, with
                                              topography and bathymetry: the day map
    world.topo.200412.3x5400x2700.jpg         the same with topography only: its ocean is one
                                              flat colour, which gives the ocean mask
    gebco_08_rev_elev_5400x2700.jpg           NASA Earth Observatory's land elevation (GEBCO
                                              data, 0-6400 m): the bump map
    cloud_combined_2048.jpg                   The Blue Marble (2002) clouds
    BlackMarble_2016_01deg.jpg                Black Marble 2016 city lights
    MODIS_<Terra|Aqua>_Cloud_Fraction_Day_<date>.png  daily cloud fraction (MODIS on Terra or
                                              Aqua, NASA GIBS's WMS at 2048 x 1024), five
                                              consecutive days (the newest five, by date); and
    MODIS_Cloud_Fraction.xml                  the GIBS colour map they are drawn with
    lroc_color_poles_2k.tif                   NASA SVS's CGI Moon Kit: the moon's colour (LRO)
    ldem_3_8bit.jpg                           ... and its elevation (LOLA)

It writes, at sizes a web page can load:

    earth_atlas.jpg   2048 x 1536. The top 2048 x 1024 is the day map. The bottom 2048 x 512 is
                      the surface data the globe's shader reads, at half the vertical
                      resolution: red is the ocean mask (1 on water, where the sun glints),
                      green the city lights (the night side's glow), blue the land's height
                      (the bump map; 0 at sea level and on the sea). A host that runs no shaders
                      shows the day map alone (the globe's material maps its texture coordinates
                      onto the top part).
    clouds.jpg        2048 x 2048, two maps of the cloud cover one above the other, read by the
                      cloud layer's shader: the top's red, green and blue and the bottom's red
                      and green are the five days' cloud fraction (the GIBS colours turned back
                      into their values, a day's gaps filled from the other days, then from the
                      2002 map, and smoothed to the weather's large scale), which it cross-fades
                      as its weather turns; the bottom's blue is the 2002 cloud map, the clouds'
                      texture.
    moon_atlas.jpg    2048 x 1536, as the earth's: the moon's colour on top, its height below
                      (red; the moon's shader bump-maps it).
    stars.jpg         2048 x 1024: a starfield, made here from a fixed seed (no NASA data).

Needs Pillow and NumPy. The output is deterministic for the same inputs.
"""
import argparse
import glob
import os
import re
import sys

import numpy as np
from PIL import Image, ImageFilter

W, H = 2048, 1024  # the day map and the clouds
AUX_H = 512  # the surface data's rows in the atlas

SOURCES = {
    "day": "world.topo.bathy.200412.3x5400x2700.jpg",
    "flat": "world.topo.200412.3x5400x2700.jpg",
    "clouds": "cloud_combined_2048.jpg",
    "lights": "BlackMarble_2016_01deg.jpg",
    "elevation": "gebco_08_rev_elev_5400x2700.jpg",
    "colormap": "MODIS_Cloud_Fraction.xml",
    "moon": "lroc_color_poles_2k.tif",
    "moon_height": "ldem_3_8bit.jpg",
}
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


def ocean_mask(day, flat):
    """1 on water: where the topography-only map has its flat ocean colour, or where the
    bathymetry map differs from it (the shallows and shelves it shades). Sea ice and lakes
    the maps draw as land stay land."""
    a = np.asarray(flat).astype(np.int16)
    b = np.asarray(day).astype(np.int16)
    is_flat = np.abs(a - FLAT_OCEAN).sum(axis=2) <= 9
    shaded = np.abs(a - b).sum(axis=2) > 12
    m = Image.fromarray(((is_flat | shaded) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MedianFilter(5))  # JPEG speckle inland
    m = m.resize((W, AUX_H), Image.LANCZOS)
    return m.filter(ImageFilter.GaussianBlur(1.0))  # a soft coastline in the glint


def city_lights(lights):
    """The night lights' brightness, the dim haze of the land taken off."""
    g = np.asarray(lights.convert("L").resize((W, AUX_H), Image.LANCZOS)).astype(np.float32)
    g = np.clip((g - 28.0) / (255.0 - 28.0), 0.0, 1.0) ** 1.2
    return Image.fromarray((g * 255.0 + 0.5).astype(np.uint8))


def elevation(elev):
    """The land's height, 0 (sea level, and the sea) to 1 (6400 m), lightly smoothed so the bump
    map's slopes have no JPEG steps."""
    e = elev.convert("L").resize((W, AUX_H), Image.LANCZOS)
    return e.filter(ImageFilter.GaussianBlur(0.7))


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


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("src", help="the directory holding the NASA source images")
    p.add_argument("out", nargs="?", default="components/earth/textures")
    p.add_argument("--quality", type=int, default=87, help="JPEG quality (default 87)")
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)

    day, flat = load(a.src, "day"), load(a.src, "flat")
    atlas = Image.new("RGB", (W, H + AUX_H))
    atlas.paste(day.resize((W, H), Image.LANCZOS), (0, 0))
    aux = Image.merge("RGB", (ocean_mask(day, flat), city_lights(load(a.src, "lights")),
                              elevation(load(a.src, "elevation"))))
    atlas.paste(aux, (0, H))
    # 4:4:4, so the surface data's three channels don't bleed into each other
    jpeg = {"quality": a.quality, "subsampling": 0, "optimize": True, "progressive": False}
    atlas.save(os.path.join(a.out, "earth_atlas.jpg"), **jpeg)

    legacy_img = load(a.src, "clouds").convert("L").resize((W, H), Image.LANCZOS)
    legacy = np.asarray(legacy_img).astype(np.float32) / 255.0
    days, files = cloud_days(a.src, legacy)
    clouds = Image.new("RGB", (W, 2 * H))
    clouds.paste(Image.merge("RGB", (days[0], days[1], days[2])), (0, 0))
    clouds.paste(Image.merge("RGB", (days[3], days[4], legacy_img)), (0, H))
    clouds.save(os.path.join(a.out, "clouds.jpg"), quality=a.quality - 11, subsampling=0, optimize=True)
    print("make_textures: the cloud days:", ", ".join(os.path.basename(f) for f in files))

    moon = Image.new("RGB", (W, H + AUX_H))
    moon.paste(load(a.src, "moon").resize((W, H), Image.LANCZOS), (0, 0))
    height = load(a.src, "moon_height").convert("L").resize((W, AUX_H), Image.LANCZOS)
    moon.paste(Image.merge("RGB", (height, height, height)), (0, H))
    moon.save(os.path.join(a.out, "moon_atlas.jpg"), quality=a.quality - 4, optimize=True)

    stars().save(os.path.join(a.out, "stars.jpg"), quality=90, subsampling=0, optimize=True)

    for name in ("earth_atlas.jpg", "clouds.jpg", "moon_atlas.jpg", "stars.jpg"):
        path = os.path.join(a.out, name)
        print(f"make_textures: {path}: {os.path.getsize(path) // 1024} KiB")


if __name__ == "__main__":
    main()
