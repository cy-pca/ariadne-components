#!/usr/bin/env python3
"""tools/make_sphere.py: the earth component's UV sphere, components/earth/sphere.ply.

    python3 tools/make_sphere.py [--lon 96] [--lat 48] [OUT]

A unit sphere about the origin, its poles on +z and -z, in binary little-endian PLY with
normals and equirectangular texture coordinates: u runs 0..1 from longitude -180 to +180
(eastward, +x at longitude 0, +y at 90 E), v runs 0..1 from the south pole to the north, so
UV (0, 0) is an equirectangular map's bottom-left corner, as Ariadne's `material: texture:`
expects. The seam column and the pole rows are duplicated so each has its own texture
coordinate. libcvc's `source: { sphere: }` primitive has no texture coordinates, which is why
the component draws this mesh instead.

Python's standard library only.
"""
import argparse
import math
import struct
import sys


def sphere(nlon, nlat):
    verts = []  # (x, y, z, u, v); the normal of a unit sphere is its point
    for j in range(nlat + 1):
        lat = math.pi / 2 - math.pi * j / nlat  # +90 (north) .. -90
        for i in range(nlon + 1):
            lon = -math.pi + 2 * math.pi * i / nlon  # -180 .. +180
            x, y, z = math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)
            verts.append((x, y, z, i / nlon, 1 - j / nlat))
    faces = []
    row = nlon + 1
    for j in range(nlat):
        for i in range(nlon):
            a = j * row + i
            b, c = a + 1, a + row
            d = c + 1
            if j != 0:  # counter-clockwise seen from outside, so the outside is the front
                faces.append((a, c, b))
            if j != nlat - 1:
                faces.append((b, c, d))
    return verts, faces


def write_ply(path, verts, faces):
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        "comment ariadne-components earth: unit UV sphere, tools/make_sphere.py\n"
        f"element vertex {len(verts)}\n"
        "property float x\nproperty float y\nproperty float z\n"
        "property float nx\nproperty float ny\nproperty float nz\n"
        "property float s\nproperty float t\n"
        f"element face {len(faces)}\n"
        "property list uchar int vertex_indices\nend_header\n"
    )
    with open(path, "wb") as f:
        f.write(header.encode("ascii"))
        for x, y, z, u, v in verts:
            f.write(struct.pack("<8f", x, y, z, x, y, z, u, v))
        for a, b, c in faces:
            f.write(struct.pack("<B3i", 3, a, b, c))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lon", type=int, default=96, help="segments around (default 96)")
    p.add_argument("--lat", type=int, default=48, help="segments pole to pole (default 48)")
    p.add_argument("out", nargs="?", default="components/earth/sphere.ply")
    a = p.parse_args()
    if a.lon < 3 or a.lat < 2:
        sys.exit("make_sphere: --lon must be at least 3 and --lat at least 2")
    verts, faces = sphere(a.lon, a.lat)
    write_ply(a.out, verts, faces)
    print(f"make_sphere: {a.out}: {len(verts)} vertices, {len(faces)} triangles")


if __name__ == "__main__":
    main()
