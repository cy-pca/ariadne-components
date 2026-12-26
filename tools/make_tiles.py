#!/usr/bin/env python3
"""tools/make_tiles.py: the earth's relief tiers, finer tiles of the globe for a close view.

    python3 tools/make_tiles.py tiles --level N SRC ETOPO OUT     # tier N's tiles into OUT
    python3 tools/make_tiles.py nodes [DOC]                       # the quadtree in DOC (rewritten)

The globe's atlas (tools/make_textures.py) holds the whole earth at 2048 texels round, about 20 km
a texel. Low over the ground the zoom framing wants more, so the component lays a quadtree of tiles
over the globe (components/earth_view.ari's `tiers` node, libcvc's `lod: { rungs }`), each tier a
cvcpkg data package fetched only when the view first wants it:

    tier  tiles                      a tile          a texel   relief from       package
    1     32, 45 degrees square      1024 x 2048     4.9 km    ETOPO 2022 60s    earth-relief-l1
    2     128, 22.5 degrees          1024 x 2048     2.5 km    ETOPO 2022 60s    earth-relief-l2
    3     512, 11.25 degrees         1024 x 2048     1.2 km    ETOPO 2022 30s    earth-relief-l3

Each tier's tiles are its parent's quarters: tier 1's are named r<row>c<col> (row 0 is 90-45 N,
column 0 from longitude -180 east), and a tile's quarters are its name and _0 (north-west), _1
(north-east), _2 (south-west) or _3 (south-east), so r1c5_2_1 is tier 3. Each tile is two files:

    <name>.jpg   laid out as the atlas is: the day map on top, the surface data below (red the
                 ocean mask, green the city lights, blue the elevation, signed and square-root
                 companded as the atlas's, which the globe's shader reads with eElev), each half
                 TILE_SIZE square with TILE_INSET texels of margin round it, so the bump map's
                 differences and the filtering never reach past the tile's edge
    <name>.ply   the patch of the globe under it, (SEGMENTS[N] + 1)^2 points just above the
                 globe (RADIUS[N]; a finer tier a little higher, so where two meet the finer one
                 shows), its texture coordinates running over the picture inside that margin as
                 tools/make_sphere.py's sphere's run over the atlas (v from the south edge north)

SRC is the directory of NASA's images (the nasa-earth-imagery package's share/nasa-earth-imagery;
tools/make_textures.py lists them): the day map, the topography-only map the ocean mask comes
from, and the city lights. ETOPO is NOAA's ETOPO 2022 surface GeoTIFF, the 60 arc-second one
(noaa-etopo-2022) for tiers 1 and 2 and the 30 arc-second one (noaa-etopo-2022-30s) for tier 3, or
a directory holding the one the tier wants. It is read a window at a time, straight from its
256 x 256 deflated tiles, so the 30 arc-second grid's 3.7 GB never sit in memory at once.

The coastline: the day map's ocean mask away from its coast, ETOPO's sea level within a few of the
mask's texels of it (the day map is 7.4 km a texel, ETOPO 1.85 or 0.93 km), so the coast has no
7.4 km steps. The elevation is smoothed before it is rounded to 8 bits and dithered, so the bump
map of a close view shows the sea floor's slopes, not the steps between its levels. The day map
and the lights are NASA's 5400 and 3600 texel maps enlarged: the finer tiers' detail is the
relief's.

`nodes` writes the quadtree's nodes into DOC (default components/earth_view.ari) between its
`# tiers: begin` and `# tiers: end` lines: a ladder per tier 1 tile, its rungs (finest first) its
four quarters, itself, and a stand-in that draws nothing, with its bounds; each quarter a ladder of
its own quarters and itself. The errors are the tiles' texel sizes on the unit globe, so a tile gives
way to its quarters once its texels would be more than the host's few pixels. The document has
three sets of them, one for each way the sea is drawn:

    python3 tools/make_tiles.py nodes                             # tiers: the ocean's
    python3 tools/make_tiles.py nodes --suffix _floor             # tiers_floor: the sea floor's
    python3 tools/make_tiles.py nodes --suffix _glass --pass b --tile-material 'color: [1, 0.45, "{b}"]'
                                                                  # tiers_glass: under see-through water

With --suffix the ladders use that set's prototypes (tier2_floor and tier_tile_floor). The
see-through sea's set is itself a prototype, tiers_glass_set, instanced once for each tenth of the
water's transparency, since a tile can't follow the look: its arg b is the tiles' colour's blue
(0.45 of the transparency). --pass b hands it on to every tier2_glass, and --tile-material gives
tier 1's own tiles that colour over tier_tile_glass's (tier2_glass gives its tiles theirs). A
material at the use, rather than an arg of the tile, keeps the tiles' expansions the same in every
step, so the loader checks each once.

Needs Pillow and NumPy. The output is deterministic for the same inputs.
"""
import argparse
import collections
import math
import os
import struct
import sys
import zlib

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_textures import LAND_MAX, SEA_MAX, lights_level, load, water  # noqa: E402

Image.MAX_IMAGE_PIXELS = None

TILE_SIZE = 1024  # texels a side, each half of a tile's picture
TILE_INSET = 4  # texels of margin round each half
SPAN = {1: 45.0, 2: 22.5, 3: 11.25}  # degrees a tile spans
SEGMENTS = {1: 32, 2: 16, 3: 8}  # a tile's patch, segments a side: about 1.4 degrees each
RADIUS = {1: 1.0004, 2: 1.00045, 3: 1.0005}  # just above the globe; a finer tier higher
ETOPO = {1: "ETOPO_2022_v1_60s_N90W180_surface.tif", 2: "ETOPO_2022_v1_60s_N90W180_surface.tif",
         3: "ETOPO_2022_v1_30s_N90W180_surface.tif"}
MASK_BLUR = 2.0  # the day map's ocean mask's blur, its texels: the band where ETOPO draws the coast
ATLAS_TEXELS = 2048  # the globe's atlas, texels round: the stand-in rung's error
PACKAGE = "earth-relief-l{level}"
DOC = "components/earth_view.ari"
BEGIN, END = "# tiers: begin", "# tiers: end"


def log(msg):
    print(f"make_tiles: {msg}", flush=True)


# --- the relief, a window at a time ---------------------------------------------------------

class GeoTiff:
    """A tiled, deflated 32-bit float GeoTIFF (ETOPO 2022's), read a window of cells at a time:
    only the tiles a window touches are decoded, and the last few hundred are kept."""

    TYPES = {1: "B", 2: "s", 3: "H", 4: "I", 11: "f", 12: "d", 16: "Q"}

    def __init__(self, path, keep=768):
        self.path = path
        self.f = open(path, "rb")
        head = self.f.read(8)
        self.bo = {b"II": "<", b"MM": ">"}.get(head[:2])
        if self.bo is None or struct.unpack(self.bo + "H", head[2:4])[0] != 42:
            sys.exit(f"make_tiles: {path}: not a classic TIFF")
        (ifd,) = struct.unpack(self.bo + "I", head[4:8])
        self.f.seek(ifd)
        (n,) = struct.unpack(self.bo + "H", self.f.read(2))
        entries = [struct.unpack(self.bo + "HHII", self.f.read(12)) for _ in range(n)]
        tags = {}
        for tag, typ, count, value in entries:
            code = self.TYPES.get(typ)
            if code is None:
                continue
            size = struct.calcsize(code) * count
            if size <= 4:
                raw = struct.pack(self.bo + "I", value)[:size]
            else:
                self.f.seek(value)
                raw = self.f.read(size)
            tags[tag] = raw if code == "s" else struct.unpack(self.bo + code * count, raw)
        one = lambda t, d=None: tags[t][0] if t in tags else d  # noqa: E731
        self.width, self.height = one(256), one(257)
        self.tw, self.th = one(322), one(323)
        want = {258: 32, 339: 3, 277: 1}  # 32 bits, IEEE float, one sample
        if any(one(t) != v for t, v in want.items()) or self.tw is None:
            sys.exit(f"make_tiles: {path}: not a tiled one-band 32-bit float grid")
        self.compression, self.predictor = one(259, 1), one(317, 1)
        if self.compression not in (1, 8, 32946) or self.predictor not in (1, 3):
            sys.exit(f"make_tiles: {path}: compression {self.compression}, predictor "
                     f"{self.predictor}: only none or deflate, and the float predictor")
        self.offsets, self.counts = tags[324], tags[325]
        self.across = -(-self.width // self.tw)
        scale, tie = tags.get(33550), tags.get(33922)  # ModelPixelScale, ModelTiepoint
        if not scale or not tie:
            sys.exit(f"make_tiles: {path} has no GeoTIFF georeference")
        self.dx, self.dy = scale[0], scale[1]
        self.west = tie[3] - tie[0] * self.dx
        self.north = tie[4] + tie[1] * self.dy
        keys = tags.get(34735, ())  # GTRasterTypeGeoKey (1025) 2 is PixelIsPoint
        if any(keys[k] == 1025 and keys[k + 3] == 2 for k in range(4, len(keys) - 3, 4)):
            self.west, self.north = self.west - self.dx / 2, self.north + self.dy / 2
        nodata = tags.get(42113)  # GDAL_NODATA, as text
        self.nodata = float(nodata.strip(b"\x00 ")) if nodata else None
        self.cols = int(round(360.0 / self.dx))  # a grid repeating -180 at +180 wraps before it
        self.cache = collections.OrderedDict()
        self.keep = keep

    def tile(self, tx, ty):
        key = (tx, ty)
        t = self.cache.get(key)
        if t is not None:
            self.cache.move_to_end(key)
            return t
        k = ty * self.across + tx
        self.f.seek(self.offsets[k])
        raw = self.f.read(self.counts[k])
        if self.compression != 1:
            raw = zlib.decompress(raw)
        if self.predictor == 3:
            # TIFF Technical Note 3: each row's bytes differenced, and its samples' bytes split
            # into planes, the most significant first, whatever the file's byte order
            b = np.frombuffer(raw, np.uint8).reshape(self.th, self.tw * 4)
            b = np.cumsum(b, axis=1, dtype=np.uint8)
            t = b.reshape(self.th, 4, self.tw).transpose(0, 2, 1).copy().view(">f4")[..., 0]
        else:
            t = np.frombuffer(raw, self.bo + "f4").reshape(self.th, self.tw)
        t = t.astype(np.float32)
        bad = ~np.isfinite(t)
        if self.nodata is not None:
            bad |= t == np.float32(self.nodata)
        t[bad] = 0.0
        self.cache[key] = t
        if len(self.cache) > self.keep:
            self.cache.popitem(last=False)
        return t

    def cells(self, x0, y0, x1, y1):
        """Rows y0..y1 and columns x0..x1 (end exclusive) as a float32 array: the columns wrap round
        the globe, and past a pole its last row repeats."""
        ys = np.clip(np.arange(y0, y1), 0, self.height - 1)
        xs = np.arange(x0, x1) % self.cols
        out = np.empty((len(ys), len(xs)), np.float32)
        for ty in np.unique(ys // self.th):
            ri = np.nonzero(ys // self.th == ty)[0]
            for tx in np.unique(xs // self.tw):
                ci = np.nonzero(xs // self.tw == tx)[0]
                t = self.tile(int(tx), int(ty))
                out[np.ix_(ri, ci)] = t[np.ix_(ys[ri] % self.th, xs[ci] % self.tw)]
        return out


# --- sampling a box of longitude and latitude ------------------------------------------------

def box_cells(box, west0, north0, dx, dy, pad=3):
    """A box (west, north, east, south, in degrees) in a grid's cells: the window of whole cells
    round it (x0, y0, x1, y1) and the box within that window (left, top, right, bottom)."""
    west, north, east, south = box
    fx0, fx1 = (west - west0) / dx, (east - west0) / dx
    fy0, fy1 = (north0 - north) / dy, (north0 - south) / dy
    x0, y0 = int(math.floor(fx0)) - pad, int(math.floor(fy0)) - pad
    x1, y1 = int(math.ceil(fx1)) + pad, int(math.ceil(fy1)) + pad
    return (x0, y0, x1, y1), (fx0 - x0, fy0 - y0, fx1 - x0, fy1 - y0)


def resize(a, size, box, resample):
    """A window's array (2D float, or 8-bit with or without channels) resized over BOX to SIZE."""
    mode = "F" if a.dtype == np.float32 else ("RGB" if a.ndim == 3 else "L")
    out = Image.fromarray(a, mode=mode).resize(size, resample, box=box)
    return np.asarray(out, dtype=np.float32) if mode == "F" else out


class Map:
    """An equirectangular map of the whole globe, in memory, sampled a box at a time."""

    def __init__(self, img):
        self.a = np.asarray(img)
        self.h, self.w = self.a.shape[:2]
        self.dx, self.dy = 360.0 / self.w, 180.0 / self.h

    def sample(self, box, size, resample):
        (x0, y0, x1, y1), sub = box_cells(box, -180.0, 90.0, self.dx, self.dy)
        ys = np.clip(np.arange(y0, y1), 0, self.h - 1)
        xs = np.arange(x0, x1) % self.w
        return resize(np.ascontiguousarray(self.a[np.ix_(ys, xs)]), size, sub, resample)


def sample_relief(grid, box, size):
    (x0, y0, x1, y1), sub = box_cells(box, grid.west, grid.north, grid.dx, grid.dy)
    return resize(grid.cells(x0, y0, x1, y1), size, sub, Image.BOX)


# --- the tiles ---------------------------------------------------------------------------------

def tiles(level):
    """Tier LEVEL's tiles, (name, row, column), row 0 the northernmost, column 0 from -180."""
    rows, cols = int(round(180 / SPAN[level])), int(round(360 / SPAN[level]))
    out = []
    for r in range(rows):
        for c in range(cols):
            name = f"r{r >> (level - 1)}c{c >> (level - 1)}"
            for k in range(level - 2, -1, -1):  # the quarters, coarsest first
                name += f"_{2 * ((r >> k) & 1) + ((c >> k) & 1)}"
            out.append((name, r, c))
    return out


def tile_box(level, row, col, margin=TILE_INSET):
    """A tile's picture's box, MARGIN texels of margin included: west, north, east, south."""
    span = SPAN[level]
    deg = span / (TILE_SIZE - 2 * TILE_INSET)
    west = -180.0 + span * col - margin * deg
    north = 90.0 - span * row + margin * deg
    return west, north, west + span + 2 * margin * deg, north - span - 2 * margin * deg


def blur(a, sigma):
    """A float array blurred by a Gaussian of SIGMA texels (Pillow blurs no float image)."""
    r = max(1, int(math.ceil(3 * sigma)))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    for axis in (0, 1):
        p = np.pad(a, [(r, r) if ax == axis else (0, 0) for ax in (0, 1)], mode="edge")
        n = a.shape[axis]
        a = sum(w * np.take(p, np.arange(i, i + n), axis=axis) for i, w in enumerate(k))
    return a.astype(np.float32)


def encode_elevation(e, seed):
    """Metres to the elevation channel, as tools/make_textures.py's encode_elevation (signed,
    square-root companded; the shader's eElev decodes it), smoothed before it is rounded to 8 bits
    and dithered (triangular, a step either way, from SEED), so a close view's bump map shows the
    sea floor's slopes rather than the steps between its levels."""
    land = 0.5 + 0.5 * np.sqrt(np.clip(e, 0.0, LAND_MAX) / LAND_MAX)
    sea = 0.5 - 0.5 * np.sqrt(np.clip(-e, 0.0, SEA_MAX) / SEA_MAX)
    v = blur(np.where(e >= 0.0, land, sea).astype(np.float32) * 255.0, 0.5)
    rng = np.random.default_rng(seed)
    v += rng.random(v.shape, np.float32) - rng.random(v.shape, np.float32)
    return Image.fromarray(np.clip(v + 0.5, 0.0, 255.0).astype(np.uint8))


def tile_picture(level, row, col, day, mask, lights, grid):
    """A tile's picture: its day map above its surface data, each TILE_SIZE square."""
    box = tile_box(level, row, col)
    size = (TILE_SIZE, TILE_SIZE)
    e = sample_relief(grid, box, size)
    # the coastline: the day map's mask (blurred, MASK_BLUR) where it is clear, ETOPO's sea level
    # within a few of its texels of its coast, where the day map's 7.4 km steps would show
    m = np.asarray(mask.sample(box, size, Image.BILINEAR)).astype(np.float32) / 255.0
    coast = (m > 0.03) & (m < 0.97)
    m = np.where(coast, (e <= 0.0).astype(np.float32), (m >= 0.5).astype(np.float32))
    m = Image.fromarray((m * 255.0 + 0.5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    g = lights_level(lights.sample(box, size, Image.BICUBIC))
    b = encode_elevation(e, (level << 16) | (row << 8) | col)
    out = Image.new("RGB", (TILE_SIZE, 2 * TILE_SIZE))
    out.paste(day.sample(box, size, Image.LANCZOS), (0, 0))
    out.paste(Image.merge("RGB", (m, g, b)), (0, TILE_SIZE))
    return out


def patch(level, row, col):
    """The patch of the globe under a tile: its points (x, y, z, u, v) and triangles."""
    n, span, rad = SEGMENTS[level], SPAN[level], RADIUS[level]
    top, west = 90.0 - span * row, -180.0 + span * col
    lo = TILE_INSET / TILE_SIZE
    k = (TILE_SIZE - 2 * TILE_INSET) / TILE_SIZE
    verts = []
    for j in range(n + 1):
        lat = math.radians(top - span * j / n)
        for i in range(n + 1):
            lon = math.radians(west + span * i / n)
            x, y, z = math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)
            verts.append((x, y, z, lo + k * i / n, lo + k * (1 - j / n)))
    faces = []
    nrows = int(round(180 / span))
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            b, c = a + 1, a + n + 1
            d = c + 1
            if not (row == 0 and j == 0):  # the pole's row has no triangles on the pole
                faces.append((a, c, b))
            if not (row == nrows - 1 and j == n - 1):
                faces.append((b, c, d))
    return [(x * rad, y * rad, z * rad, x, y, z, u, v) for x, y, z, u, v in verts], faces


def write_ply(path, verts, faces, what):
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"comment ariadne-components earth: {what}, tools/make_tiles.py\n"
        f"element vertex {len(verts)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property float nx\nproperty float ny\nproperty float nz\n"
        "property float s\nproperty float t\n"
        f"element face {len(faces)}\n"
        "property list uchar int vertex_indices\nend_header\n"
    )
    with open(path, "wb") as f:
        f.write(header.encode("ascii"))
        for v in verts:
            f.write(struct.pack("<8f", *v))
        for a, b, c in faces:
            f.write(struct.pack("<B3i", 3, a, b, c))


def make_tiles(a):
    etopo = a.etopo
    if os.path.isdir(etopo):
        etopo = os.path.join(etopo, ETOPO[a.level])
    if not os.path.isfile(etopo):
        sys.exit(f"make_tiles: {etopo} is missing (tier {a.level} reads {ETOPO[a.level]})")
    grid = GeoTiff(etopo)
    if (a.level == 3) != (grid.dx < 1.0 / 90):
        sys.exit(f"make_tiles: tier {a.level} reads {ETOPO[a.level]}, not {os.path.basename(etopo)}")
    log(f"{os.path.basename(etopo)}: {grid.width} x {grid.height}, {grid.tw} x {grid.th} tiles")
    day_img, flat = load(a.src, "day"), load(a.src, "flat")
    day, mask = Map(day_img), Map(water(day_img, flat).filter(ImageFilter.GaussianBlur(MASK_BLUR)))
    lights = Map(load(a.src, "lights").convert("L"))
    del flat
    os.makedirs(a.out, exist_ok=True)
    jpeg = {"quality": a.quality, "subsampling": 0, "optimize": True, "progressive": False}
    todo = tiles(a.level)
    if a.only:
        todo = [t for t in todo if t[0] in set(a.only.split(","))]
    total = 0
    for k, (name, row, col) in enumerate(todo):
        path = os.path.join(a.out, name + ".jpg")
        tile_picture(a.level, row, col, day, mask, lights, grid).save(path, **jpeg)
        verts, faces = patch(a.level, row, col)
        write_ply(os.path.join(a.out, name + ".ply"), verts, faces, f"relief tier {a.level}, {name}")
        total += os.path.getsize(path) + os.path.getsize(os.path.join(a.out, name + ".ply"))
        if (k + 1) % 32 == 0 or k + 1 == len(todo):
            log(f"tier {a.level}: {k + 1} of {len(todo)} tiles, {total / 1e6:.1f} MB")


# --- the quadtree's nodes -----------------------------------------------------------------------

def texel(level):
    """A tile's texel on the unit globe, at the equator: the rung's error."""
    return math.radians(SPAN[level]) / (TILE_SIZE - 2 * TILE_INSET)


def frame(level, row, col):
    """A tile's own frame: the turn that takes +z to its centre (about y by its colatitude, then
    about z by its longitude), as a 3 x 3 matrix whose columns are the frame's axes on the globe.
    In it a tile's box is tight, so a ladder's distance (libcvc's, from the eye to its bounds box in
    its own frame) is the distance to the tile, not to a box whose corners stand off the globe."""
    span = SPAN[level]
    lat, lon = math.radians(90.0 - span * (row + 0.5)), math.radians(-180.0 + span * (col + 0.5))
    t = math.pi / 2 - lat
    ry = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    rz = np.array([[math.cos(lon), -math.sin(lon), 0], [math.sin(lon), math.cos(lon), 0], [0, 0, 1]])
    return rz @ ry


def euler(r):
    """A turn as Ariadne's `rotation:`, degrees about x, then y, then z (r = Rz Ry Rx)."""
    b = math.asin(max(-1.0, min(1.0, -r[2, 0])))
    a, c = math.atan2(r[2, 1], r[2, 2]), math.atan2(r[1, 0], r[0, 0])
    return [round(math.degrees(v), 5) + 0.0 for v in (a, b, c)]


def num(x):
    return f"{x:.5f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(x) < 5e-6 else f"{x:.5f}".rstrip("0").rstrip(".")


def bounds(level, row, col):
    """A tile's patch's box in its own frame (frame()): its least x, y and z, then its greatest,
    rounded outward."""
    v = np.array([p[:3] for p in patch(level, row, col)[0]]) @ frame(level, row, col)
    lo, hi = np.floor(v.min(0) * 1e4) / 1e4, np.ceil(v.max(0) * 1e4) / 1e4
    return [num(x) for x in list(lo) + list(hi)]


def nodes_text(indent, suffix="", passed=(), tile_material=""):
    """The tiers node's children: tier 1's ladders (the module docstring), each in its tile's own
    frame, its tile and quarters turned back. The tier2 prototype in the document is the quarters'
    ladder (its error is texel(2)): its args are its name, the turn back to the globe for what it
    draws (ix, iy, iz) and its box (x0 .. z1). With SUFFIX the ladders use the prototypes of that
    name (tier2_floor and tier_tile_floor: the sea floor's). Each arg in PASSED, the enclosing
    prototype's, is handed on to every tier2 as itself (b: "{b}"), and TILE_MATERIAL, a flow
    mapping's keys, is the material tier 1's own tiles wear over tier_tile's."""
    pad = " " * indent
    more = "".join(f", {k}: \"{{{k}}}\"" for k in passed)
    mat = f", material: {{ {tile_material} }}" if tile_material else ""
    e1, e0 = f"{texel(1):.6f}", f"{2 * math.pi / ATLAS_TEXELS:.6f}"
    out = [f"{pad}# tools/make_tiles.py nodes writes these, tier 1's ladders: each tile's rungs its",
           f"{pad}# quarters (tier2: tier 3's tiles, or itself), itself, and nothing (the atlas shows).",
           f"{pad}# Each ladder is turned to its tile's centre, so its box is tight; what it draws is",
           f"{pad}# turned back."]
    rot = lambda r: "[" + ", ".join(num(x) for x in euler(r)) + "]"  # noqa: E731
    for name, row, col in tiles(1):
        r1 = frame(1, row, col)
        out += [f"{pad}- node: {name}",
                f"{pad}  transform: {{ rotation: {rot(r1)} }}",
                f"{pad}  lod:",
                f"{pad}    bounds: [{', '.join(bounds(1, row, col))}]",
                f"{pad}    rungs:",
                f"{pad}      - error_m: 0",
                f"{pad}        nodes:"]
        for q in range(4):
            r2, c2 = 2 * row + q // 2, 2 * col + q % 2
            f2 = frame(2, r2, c2)
            ix, iy, iz = (num(x) for x in euler(f2.T))
            x0, y0, z0, x1, y1, z1 = bounds(2, r2, c2)
            out += [f"{pad}          - node: q{q}",
                    f"{pad}            use: tier2{suffix}",
                    f"{pad}            transform: {{ rotation: {rot(r1.T @ f2)} }}",
                    f"{pad}            args: {{ name: {name}_{q}, ix: \"{ix}\", iy: \"{iy}\", iz: \"{iz}\", "
                    f"x0: \"{x0}\", y0: \"{y0}\", z0: \"{z0}\", x1: \"{x1}\", y1: \"{y1}\", z1: \"{z1}\"{more} }}"]
        out += [f"{pad}      - error_m: {e1}",
                f"{pad}        nodes:",
                f"{pad}          - {{ node: t, use: tier_tile{suffix}, transform: {{ rotation: {rot(r1.T)} }}, "
                f"args: {{ lvl: \"1\", name: {name} }}{mat} }}",
                f"{pad}      - {{ error_m: {e0}, nodes: [{{ node: none, type: group }}] }}"]
    return "\n".join(out) + "\n"


def marker(line, suffix):
    """The begin or end line of the ladders with SUFFIX (# tiers_floor: begin)."""
    return line.replace("# tiers:", f"# tiers{suffix}:", 1)


def write_nodes(a):
    with open(a.doc, encoding="utf-8") as f:
        text = f.read()
    lines = text.splitlines(keepends=True)
    try:
        b = next(i for i, s in enumerate(lines) if s.strip() == marker(BEGIN, a.suffix))
        e = next(i for i, s in enumerate(lines) if s.strip() == marker(END, a.suffix))
    except StopIteration:
        sys.exit(f"make_tiles: {a.doc} has no '{marker(BEGIN, a.suffix)}' and '{marker(END, a.suffix)}' lines")
    indent = len(lines[b]) - len(lines[b].lstrip())
    body = nodes_text(indent, a.suffix, a.passed, a.tile_material)
    new = "".join(lines[:b + 1]) + body + "".join(lines[e:])
    if new != text:
        with open(a.doc, "w", encoding="utf-8") as f:
            f.write(new)
    log(f"{a.doc}: {len(tiles(1))} ladders of tier 1, {len(tiles(2))} of tier 2, "
        f"{len(tiles(3))} tiles of tier 3{'' if new != text else ' (unchanged)'}")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tiles", help="cut a tier's tiles")
    t.add_argument("--level", type=int, choices=sorted(SPAN), required=True)
    t.add_argument("src", help="the directory holding NASA's source images")
    t.add_argument("etopo", help="the tier's ETOPO 2022 GeoTIFF, or the directory holding it")
    t.add_argument("out", help="the directory the tiles go into")
    t.add_argument("--only", help="these tiles alone (names, comma-separated)")
    t.add_argument("--quality", type=int, default=87, help="JPEG quality (default 87, as the atlas)")
    n = sub.add_parser("nodes", help="write the quadtree's nodes into the document")
    n.add_argument("doc", nargs="?", default=DOC)
    n.add_argument("--suffix", default="", help="the ladders between '# tiers<SUFFIX>: begin' and its end, using "
                   "prototypes tier2<SUFFIX> and tier_tile<SUFFIX> (_floor: the sea floor's)")
    n.add_argument("--pass", dest="passed", action="append", default=[], metavar="ARG",
                   help="an arg of the prototype the ladders are in, handed on to each tier2<SUFFIX> "
                   "(repeatable; _glass: b)")
    n.add_argument("--tile-material", default="", metavar="KEYS",
                   help="a material tier 1's tiles wear over tier_tile<SUFFIX>'s, as a flow mapping's keys "
                   "(_glass: 'color: [1, 0.45, \"{b}\"]')")
    a = p.parse_args()
    if a.cmd == "tiles":
        make_tiles(a)
    else:
        write_nodes(a)


if __name__ == "__main__":
    main()
