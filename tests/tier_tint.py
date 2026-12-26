#!/usr/bin/env python3
"""tests/tier_tint.py: which of the test's relief tiers are drawn in this picture?

    python3 tests/tier_tint.py PNG [--box X0,Y0,X1,Y1] [--ground] [--min T=F ...] [--max T=F ...]

tests/registry_standin.py's fixture tints each tier's day map (registry_standin.TINT: tier 1
magenta, tier 2 red, tier 3 spring green). This measures the share of the box's pixels (fractions
of the picture, 0,0,1,1 by default) wearing each tier's tint: saturated (above 0.45) and within 22
degrees of its hue. NASA's maps have no such colours, so the atlas alone measures near 0 for all
three.
--ground takes the shares of the ground's pixels alone: the open sea (one dark navy, not the day
map's colour, so no tile's tint shows on it) and space are left out.

--min 3=0.5 fails unless tier 3's share is at least 0.5, --max 1=0.01 unless tier 1's is at most
0.01; `any` is the three together. The last line printed is the shares, for the test's log.
"""
import argparse
import colorsys
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from registry_standin import TINT  # noqa: E402


def shares(png, box, ground=False):
    a = np.asarray(Image.open(png).convert("RGB")).astype(np.float32) / 255.0
    h, w, _ = a.shape
    x0, y0, x1, y1 = box
    a = a[int(y0 * h):max(int(y1 * h), int(y0 * h) + 1), int(x0 * w):max(int(x1 * w), int(x0 * w) + 1)]
    hi, lo = a.max(axis=2), a.min(axis=2)
    sat = np.where(hi > 0, (hi - lo) / np.maximum(hi, 1e-6), 0.0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    hue = (np.degrees(np.arctan2(np.sqrt(3.0) * (g - b), 2 * r - g - b)) + 360.0) % 360.0
    keep = np.ones(hi.shape, bool)
    if ground:  # not the open sea (dark, blue over red and green) nor space (near black)
        sea = (b > np.maximum(r, g) + 0.04) & (hi < 0.45)
        keep = ~sea & (hi > 0.08)
    n = max(1, int(keep.sum()))
    out = {}
    for tier, rgb in TINT.items():
        want = colorsys.rgb_to_hsv(*rgb)[0] * 360.0
        near = np.abs((hue - want + 180.0) % 360.0 - 180.0) < 22.0
        out[str(tier)] = float(((sat > 0.45) & (hi > 0.15) & near & keep).sum() / n)
    out["any"] = sum(out[str(t)] for t in TINT)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("png")
    p.add_argument("--box", default="0,0,1,1")
    p.add_argument("--ground", action="store_true")
    p.add_argument("--min", action="append", default=[], metavar="T=F")
    p.add_argument("--max", action="append", default=[], metavar="T=F")
    a = p.parse_args()
    s = shares(a.png, [float(v) for v in a.box.split(",")], a.ground)
    bad = [f"tier {k} {s[k]:.3f} < {v}" for k, v in (x.split("=") for x in a.min) if s[k] < float(v)]
    bad += [f"tier {k} {s[k]:.3f} > {v}" for k, v in (x.split("=") for x in a.max) if s[k] > float(v)]
    for b in bad:
        print(b)
    print("tier 1 %.3f, tier 2 %.3f, tier 3 %.3f" % (s["1"], s["2"], s["3"]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
