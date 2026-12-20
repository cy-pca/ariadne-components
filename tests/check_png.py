#!/usr/bin/env python3
"""tests/check_png.py: is there a globe in this picture?

    python3 tests/check_png.py PNG [--box X0,Y0,X1,Y1] [--min-earth F] [--min-cloud F]
                                   [--max-corner L] [--min-blue F]

Measures the box (fractions of the picture, 0,0,1,1 by default) and fails unless:
  earth   the share of its pixels that look like the lit globe: bright enough (luma > 40) and not
          grey sky, at least --min-earth (0.10);
  blue    the share of those that are ocean blue (blue above red), at least --min-blue (0.15);
  cloud   the share that are near-white (all channels > 170): clouds and ice, at least
          --min-cloud (0, off by default);
  corner  the four corners' mean luma (the sky: black and stars), at most --max-corner (40;
          negative turns it off).
The last line printed is the measurements, for the test's log. Needs Pillow and NumPy.
"""
import argparse
import sys

import numpy as np
from PIL import Image


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("png")
    p.add_argument("--box", default="0,0,1,1")
    p.add_argument("--min-earth", type=float, default=0.10)
    p.add_argument("--min-blue", type=float, default=0.15)
    p.add_argument("--min-cloud", type=float, default=0.0)
    p.add_argument("--max-corner", type=float, default=40.0)
    a = p.parse_args()
    img = np.asarray(Image.open(a.png).convert("RGB")).astype(np.float32)
    h, w, _ = img.shape
    x0, y0, x1, y1 = (float(v) for v in a.box.split(","))
    box = img[int(y0 * h):max(int(y1 * h), int(y0 * h) + 1), int(x0 * w):max(int(x1 * w), int(x0 * w) + 1)]
    r, g, b = box[..., 0], box[..., 1], box[..., 2]
    luma = 0.299 * r + 0.587 * g + 0.114 * b
    chroma = box.max(axis=2) - box.min(axis=2)
    lit = (luma > 40) & ((chroma > 18) | (luma > 170))
    earth = lit.mean()
    blue = ((b > r + 8) & lit).sum() / max(1, lit.sum())
    cloud = ((r > 170) & (g > 170) & (b > 170)).mean()
    k = max(2, min(h, w) // 20)
    corners = np.concatenate([img[:k, :k], img[:k, -k:], img[-k:, :k], img[-k:, -k:]]).reshape(-1, 3)
    corner = float((corners @ np.array([0.299, 0.587, 0.114])).mean())
    problems = []
    if earth < a.min_earth:
        problems.append(f"too little lit globe: {earth:.3f} < {a.min_earth}")
    if blue < a.min_blue:
        problems.append(f"too little ocean blue: {blue:.3f} < {a.min_blue}")
    if cloud < a.min_cloud:
        problems.append(f"too little cloud: {cloud:.3f} < {a.min_cloud}")
    if a.max_corner >= 0 and corner > a.max_corner:
        problems.append(f"the corners are not dark sky: luma {corner:.1f} > {a.max_corner}")
    for line in problems:
        print("check_png:", line)
    print(f"earth {earth:.2f}, blue {blue:.2f}, cloud {cloud:.3f}, corners {corner:.0f}")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
