#!/usr/bin/env python3
"""tools/make_icons.py: the earth app's icon, components/earth/icons/earth-<size>.png.

    python3 tools/make_icons.py [OUT]       # OUT: components/earth/icons

The icon a shell draws beside the app's name (its Apps menu, its launcher), from the document's
meta.icons: the earth seen from space, made from the component's own textures (the atlas's day
map, its ocean mask and its depth, and the clouds), so it is NASA's imagery like the globe
itself (components/earth/NOTICE.md).

  - an orthographic view of the globe over the Atlantic, Africa and Europe to the east and the
    Americas to the west (centre 15 N, 15 W), its north tilted a little toward the viewer;
  - the sea as the globe draws it by default: the day map where shallow, one deep navy over the
    deep (earth_view.ari's eSeaColour);
  - the 2002 Blue Marble's clouds over it (the clouds texture's blue), lighter in the smaller
    sizes, where they would blur the land; and at 32 px and under a brighter sea and land, so a
    few pixels still read as the earth;
  - lit from the upper left, with a soft day side, a faint glint, and a thin blue rim of
    atmosphere;
  - a transparent background; each size drawn at four times and reduced, so the limb is smooth.

Sizes 16, 24, 32, 48, 64, 128 and 256: a menu draws the smallest at least as large as its line
(libcvc's choose_icon). Needs Pillow and NumPy. The output is deterministic.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "components", "earth", "textures")
SIZES = (16, 24, 32, 48, 64, 128, 256)
SS = 4  # supersampling
CENTER = (15.0, -15.0)  # latitude, longitude, degrees
TILT = 12.0  # the north toward the viewer, degrees
LIGHT = (-0.55, 0.55, 0.63)  # from the upper left and a little in front
NAVY = np.array([0.03, 0.08, 0.19])


def maps():
    atlas = np.asarray(Image.open(os.path.join(TEX, "earth_atlas.jpg")).convert("RGB")).astype(np.float32) / 255.0
    clouds = np.asarray(Image.open(os.path.join(TEX, "clouds.jpg")).convert("RGB")).astype(np.float32) / 255.0
    h = atlas.shape[0] // 2
    day, surf = atlas[:h], atlas[h:]
    s = 2.0 * surf[..., 2] - 1.0
    depth = np.where(s < 0.0, 11000.0 * s * s, 0.0)
    water = surf[..., 0]
    deep = np.clip((depth - 30.0) / 220.0, 0.0, 1.0)
    deep = deep * deep * (3.0 - 2.0 * deep)  # smoothstep(30, 250)
    sea = day * (1.0 - deep[..., None]) + NAVY * deep[..., None]
    colour = day * (1.0 - water[..., None]) + sea * water[..., None]
    cover = clouds[clouds.shape[0] // 2:, :, 2]  # the 2002 Blue Marble's clouds
    return colour, water, cover


def sample(img, lat, lon):
    """Bilinear lookup of an equirectangular map at latitudes and longitudes in radians."""
    h, w = img.shape[:2]
    x = ((lon / (2.0 * math.pi) + 0.5) % 1.0) * w - 0.5
    y = (0.5 - lat / math.pi) * h - 0.5
    x0 = np.floor(x).astype(int)
    y0 = np.clip(np.floor(y).astype(int), 0, h - 1)
    fx, fy = x - x0, np.clip(y - y0, 0.0, 1.0)
    x1, y1 = (x0 + 1) % w, np.clip(y0 + 1, 0, h - 1)
    x0 %= w
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    top = img[y0, x0] * (1 - fx) + img[y0, x1] * fx
    bot = img[y1, x0] * (1 - fx) + img[y1, x1] * fx
    return top * (1 - fy) + bot * fy


def icon(size, colour, water, cover):
    n = size * SS
    r = 0.90  # the globe's radius in the icon's half-width; the rim beyond it
    v = (np.arange(n) + 0.5) / n * 2.0 - 1.0
    X, Y = np.meshgrid(v, -v)
    d2 = (X * X + Y * Y) / (r * r)
    inside = d2 < 1.0
    Z = np.sqrt(np.clip(1.0 - d2, 0.0, 1.0))
    px, py, pz = X / r, Y / r, Z  # the view's frame: x right, y up, z toward the viewer
    # into the earth's frame: tilted about x, then turned to the centre's longitude and latitude
    t = math.radians(TILT + CENTER[0])
    ey = py * math.cos(t) + pz * math.sin(t)
    ez = -py * math.sin(t) + pz * math.cos(t)
    lat = np.arcsin(np.clip(ey, -1.0, 1.0))
    lon = np.arctan2(px, ez) + math.radians(CENTER[1])
    col = sample(colour, lat, lon)
    wat = sample(water, lat, lon)
    cl = sample(cover, lat, lon)
    small = size <= 32
    if small:  # a few pixels across: a brighter sea and land, so it reads as the earth, not a dot
        col = col * (1.0 - wat[..., None]) * 1.25 + np.array([0.10, 0.30, 0.66]) * wat[..., None]
    cl = np.clip((cl - 0.15) / 0.75, 0.0, 1.0) * (0.45 if small else 0.85)
    col = col * (1.0 - cl[..., None]) + 0.93 * cl[..., None]
    # light: soft day side, a little ambient, a faint glint on the water
    L = np.array(LIGHT) / np.linalg.norm(LIGHT)
    ndl = px * L[0] + py * L[1] + pz * L[2]
    lit = 0.28 + 0.92 * np.clip(ndl * 0.85 + 0.15, 0.0, 1.0)
    H = L + np.array([0.0, 0.0, 1.0])
    H /= np.linalg.norm(H)
    glint = np.clip(px * H[0] + py * H[1] + pz * H[2], 0.0, 1.0) ** 40 * wat * (1.0 - cl) * 0.6
    rgb = col * lit[..., None] + glint[..., None]
    # the atmosphere: bluer and brighter toward the limb, and a thin glow just past it
    limb = np.clip(1.0 - Z, 0.0, 1.0) ** 3
    rgb = rgb * (1.0 - 0.45 * limb[..., None]) + np.array([0.35, 0.60, 1.0]) * (0.45 * limb)[..., None]
    dist = np.sqrt(X * X + Y * Y)
    glow = np.clip(1.0 - (dist - r) / (1.0 - r), 0.0, 1.0) ** 2 * (dist >= r)
    alpha = np.where(inside, 1.0, 0.55 * glow)
    rgb = np.where(inside[..., None], rgb, np.array([0.40, 0.65, 1.0]))
    rgba = np.concatenate([np.clip(rgb, 0.0, 1.0), alpha[..., None]], axis=2)
    # reduce with premultiplied alpha, so the rim doesn't darken
    pre = rgba.copy()
    pre[..., :3] *= pre[..., 3:4]
    pre = pre.reshape(size, SS, size, SS, 4).mean(axis=(1, 3))
    out = pre.copy()
    a = pre[..., 3:4]
    out[..., :3] = np.where(a > 1e-6, pre[..., :3] / np.maximum(a, 1e-6), 0.0)
    return Image.fromarray((np.clip(out, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGBA")


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "components", "earth", "icons")
    os.makedirs(out, exist_ok=True)
    colour, water, cover = maps()
    for size in SIZES:
        path = os.path.join(out, f"earth-{size}.png")
        icon(size, colour, water, cover).save(path, optimize=True)
        print(f"make_icons: {path}")


if __name__ == "__main__":
    main()
