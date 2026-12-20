#!/usr/bin/env python3
"""tests/ansi2png.py: draw a terminal snapshot (`ari snapshot --ansi`) as a PNG.

    python3 tests/ansi2png.py IN.txt OUT.png [--font FONT.ttf] [--cell 8x16]

Reads the snapshot's text with its 24-bit colour escapes (SGR 38;2 and 48;2, and the basic 30-37,
40-47 and 90-97 colours) and draws each cell: a half-block (U+2580, U+2584, U+2588) as its two
halves' colours, any other character in its foreground over its background. For the README's and
the pull request's screenshots of the terminal hosts, and CI's artifacts; not a terminal emulator.
Needs Pillow.
"""
import argparse
import re
import sys

from PIL import Image, ImageDraw, ImageFont

BASIC = [(0, 0, 0), (205, 49, 49), (13, 188, 121), (229, 229, 16), (36, 114, 200),
         (188, 63, 188), (17, 168, 205), (229, 229, 229)]
BRIGHT = [(102, 102, 102), (241, 76, 76), (35, 209, 139), (245, 245, 67), (59, 142, 234),
          (214, 112, 214), (41, 184, 219), (255, 255, 255)]
DEFAULT_FG, DEFAULT_BG = (204, 204, 204), (12, 12, 12)
ESC = re.compile(r"\x1b\[([0-9;]*)([A-Za-z])")


def parse(text):
    """Rows of (char, fg, bg) cells."""
    rows = []
    fg, bg = DEFAULT_FG, DEFAULT_BG
    for line in text.split("\n"):
        row, i = [], 0
        while i < len(line):
            m = ESC.match(line, i)
            if m:
                if m.group(2) == "m":
                    codes = [int(c) if c else 0 for c in m.group(1).split(";")]
                    k = 0
                    while k < len(codes):
                        c = codes[k]
                        if c == 0:
                            fg, bg = DEFAULT_FG, DEFAULT_BG
                        elif c in (38, 48) and k + 4 < len(codes) and codes[k + 1] == 2:
                            col = tuple(codes[k + 2:k + 5])
                            fg, bg = (col, bg) if c == 38 else (fg, col)
                            k += 4
                        elif c == 39:
                            fg = DEFAULT_FG
                        elif c == 49:
                            bg = DEFAULT_BG
                        elif 30 <= c <= 37:
                            fg = BASIC[c - 30]
                        elif 40 <= c <= 47:
                            bg = BASIC[c - 40]
                        elif 90 <= c <= 97:
                            fg = BRIGHT[c - 90]
                        elif 100 <= c <= 107:
                            bg = BRIGHT[c - 100]
                        k += 1
                i = m.end()
                continue
            if line[i] != "\r":
                row.append((line[i], fg, bg))
            i += 1
        rows.append(row)
    while rows and not rows[-1]:
        rows.pop()
    return rows


def draw(rows, cw, ch, font):
    width = max((len(r) for r in rows), default=1)
    img = Image.new("RGB", (width * cw, max(1, len(rows)) * ch), DEFAULT_BG)
    d = ImageDraw.Draw(img)
    for y, row in enumerate(rows):
        for x, (c, fg, bg) in enumerate(row):
            x0, y0 = x * cw, y * ch
            if c == "▀":  # upper half: fg on top, bg below
                d.rectangle([x0, y0, x0 + cw - 1, y0 + ch // 2 - 1], fill=fg)
                d.rectangle([x0, y0 + ch // 2, x0 + cw - 1, y0 + ch - 1], fill=bg)
            elif c == "▄":
                d.rectangle([x0, y0, x0 + cw - 1, y0 + ch // 2 - 1], fill=bg)
                d.rectangle([x0, y0 + ch // 2, x0 + cw - 1, y0 + ch - 1], fill=fg)
            elif c == "█":
                d.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=fg)
            else:
                d.rectangle([x0, y0, x0 + cw - 1, y0 + ch - 1], fill=bg)
                if c != " " and font is not None:
                    d.text((x0, y0), c, fill=fg, font=font)
    return img


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("src")
    p.add_argument("out")
    p.add_argument("--font", help="a monospace TrueType font (default: Pillow's own)")
    p.add_argument("--cell", default="8x16", help="a cell's size in pixels (8x16)")
    a = p.parse_args()
    cw, ch = (int(v) for v in a.cell.lower().split("x"))
    try:
        font = ImageFont.truetype(a.font, ch - 3) if a.font else ImageFont.load_default()
    except OSError as e:
        sys.exit(f"ansi2png: {a.font}: {e}")
    with open(a.src, encoding="utf-8", errors="replace") as f:
        rows = parse(f.read())
    draw(rows, cw, ch, font).save(a.out)


if __name__ == "__main__":
    main()
