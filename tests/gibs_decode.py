#!/usr/bin/env python3
"""tests/gibs_decode.py: does today's clouds' shader read GIBS's colours as GIBS's colour map says?

    python3 tests/gibs_decode.py [components/earth_view.ari]

Takes eGibsValue's tests from the shader (its `if (...) v = ...;` lines) and runs them in Python
on every colour of tools/make_textures.py's GIBS_RUNS (the map, which make_textures.py checks
against GIBS's MODIS_Cloud_Fraction.xml), and on every colour one step from one of them. It fails
unless each colour of the map gives its value and no other colour gives any. The last line printed
is what it counted, for the test's log.
"""
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "tools"))
from make_textures import gibs_runs_palette  # noqa: E402  (tools/ is not a package)


def shader_tests(doc):
    """eGibsValue's tests, as Python: [(condition, value)], each a function of r, g, b."""
    text = open(doc, encoding="utf-8").read()
    body = text[text.index("float eGibsValue(vec4 c)"):]
    body = body[:body.index("return v < 0")]
    tests = []
    for cond, value in re.findall(r"if \(([^;]*)\) v = ([^;]*);", body):
        cond = cond.replace("&&", " and ")
        tests.append((eval(f"lambda r, g, b: {cond}"), eval(f"lambda r, g, b: {value}")))
    if len(tests) != 16:
        sys.exit(f"gibs_decode: found {len(tests)} runs in eGibsValue, not 16")
    return tests


def decode(tests, rgb):
    r, g, b = rgb
    for cond, value in tests:
        if cond(r, g, b):
            return value(r, g, b)
    return -1


def main():
    doc = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "components", "earth_view.ari")
    tests = shader_tests(doc)
    pal = gibs_runs_palette()
    wrong = []
    for key, value in sorted(pal.items()):
        rgb = (key >> 16, (key >> 8) & 255, key & 255)
        got = decode(tests, rgb)
        if got != round(value * 100):
            wrong.append(f"{rgb} gives {got}, the map says {round(value * 100)}")
    near = set()
    for key in pal:
        rgb = (key >> 16, (key >> 8) & 255, key & 255)
        for ch in range(3):
            for d in (-1, 1):
                n = list(rgb)
                n[ch] += d
                if 0 <= n[ch] <= 255 and ((n[0] << 16) | (n[1] << 8) | n[2]) not in pal:
                    near.add(tuple(n))
    near |= {(192, 192, 192), (0, 0, 0), (255, 255, 255)}  # GIBS's no-data colour, black, white
    for rgb in sorted(near):
        got = decode(tests, rgb)
        if got != -1:
            wrong.append(f"{rgb} is not in the map but gives {got}")
    for line in wrong[:20]:
        print("gibs_decode:", line)
    print(f"{len(pal)} colours of the map, {len(near)} beside them, {len(wrong)} wrong")
    sys.exit(1 if wrong else 0)


if __name__ == "__main__":
    main()
