#!/usr/bin/env python3
"""tools/make_textures.py: the earth component's textures, from NASA's images.

    python3 tools/make_textures.py SRC [OUT]      # OUT defaults to components/earth/textures

SRC is a directory holding the NASA source images (the nasa-earth-imagery cvcpkg package's
share/nasa-earth-imagery, or the same files downloaded by hand; components/earth/NOTICE.md lists
each file, where it comes from and its checksum):

    world.topo.bathy.200412.3x5400x2700.jpg   Blue Marble Next Generation, December, with
                                              topography and bathymetry: the day map
    world.topo.200412.3x5400x2700.jpg         the same with topography only: its ocean is one
                                              flat colour, which gives the ocean mask
    cloud_combined_2048.jpg                   Blue Marble (2002) clouds
    BlackMarble_2016_01deg.jpg                Black Marble 2016 city lights

It writes, at sizes a web page can load:

    earth_atlas.jpg   2048 x 1536. The top 2048 x 1024 is the day map. The bottom 2048 x 512 is
                      the surface data the globe's shader reads, at half the vertical
                      resolution: red is the ocean mask (1 on water, where the sun glints),
                      green the city lights (the night side's glow), blue unused. A host that
                      runs no shaders shows the day map alone (the globe's material maps its
                      texture coordinates onto the top part).
    clouds.jpg        2048 x 1024 grey: the cloud cover, read as the cloud layer's opacity.
    stars.jpg         2048 x 1024: a starfield, made here from a fixed seed (no NASA data).

Needs Pillow and NumPy. The output is deterministic for the same inputs.
"""
import argparse
import os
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
}
FLAT_OCEAN = np.array([2, 5, 20])  # the topography-only map's ocean colour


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
    blank = Image.new("L", (W, AUX_H), 0)
    aux = Image.merge("RGB", (ocean_mask(day, flat), city_lights(load(a.src, "lights")), blank))
    atlas.paste(aux, (0, H))
    # 4:4:4, so the surface data's three channels don't bleed into each other
    jpeg = {"quality": a.quality, "subsampling": 0, "optimize": True, "progressive": False}
    atlas.save(os.path.join(a.out, "earth_atlas.jpg"), **jpeg)

    clouds = load(a.src, "clouds").convert("L").resize((W, H), Image.LANCZOS)
    clouds.save(os.path.join(a.out, "clouds.jpg"), quality=a.quality, optimize=True)

    stars().save(os.path.join(a.out, "stars.jpg"), quality=90, subsampling=0, optimize=True)

    for name in ("earth_atlas.jpg", "clouds.jpg", "stars.jpg"):
        path = os.path.join(a.out, name)
        print(f"make_textures: {path}: {os.path.getsize(path) // 1024} KiB")


if __name__ == "__main__":
    main()
