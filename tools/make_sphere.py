#!/usr/bin/env python3
"""tools/make_sphere.py: the earth component's UV sphere (components/earth/sphere.ply) and its
WGS 84 globe (components/earth/globe.ply) and its cirrus (shell.ply).

    python3 tools/make_sphere.py [--lon 96] [--lat 48] [OUT]
    python3 tools/make_sphere.py --wgs84 --lon 180 --lat 90 components/earth/globe.ply
    python3 tools/make_sphere.py --wgs84 --lon 96 --lat 48 components/earth/shell.ply

A unit sphere about the origin, its poles on +z and -z, in binary little-endian PLY with
normals and equirectangular texture coordinates: u runs 0..1 from longitude -180 to +180
(eastward, +x at longitude 0, +y at 90 E), v runs 0..1 from the south pole to the north, so
UV (0, 0) is an equirectangular map's bottom-left corner, as Ariadne's `material: texture:`
expects. The seam column and the pole rows are duplicated so each has its own texture
coordinate. libcvc's `source: { sphere: }` primitive has no texture coordinates, which is why
the component draws this mesh instead.

With --wgs84 it is the WGS 84 ellipsoid instead, its equatorial radius 1 (6378.137 km) and its
polar radius 1 - f (f = 1 / 298.257223563, 6356.752 km): each point is at its geodetic latitude
and longitude, the normal is the ellipsoid's there (the direction an elevation is measured along),
and u, v are that latitude and longitude, as every map the earth wears is gridded. So a map's
texel lands where its latitude says on the ellipsoid, not on a sphere's parametric latitude.

Python's standard library only.
"""
import argparse
import math
import struct
import sys


WGS84_F = 1 / 298.257223563
WGS84_E2 = WGS84_F * (2 - WGS84_F)  # the first eccentricity, squared


def sphere(nlon, nlat, wgs84=False):
    verts = []  # (x, y, z, nx, ny, nz, u, v)
    for j in range(nlat + 1):
        lat = math.pi / 2 - math.pi * j / nlat  # +90 (north) .. -90
        for i in range(nlon + 1):
            lon = -math.pi + 2 * math.pi * i / nlon  # -180 .. +180
            nx, ny, nz = math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)
            if wgs84:  # the prime vertical radius of curvature, N, at this geodetic latitude
                n = 1 / math.sqrt(1 - WGS84_E2 * math.sin(lat) ** 2)
                x, y, z = n * nx, n * ny, n * (1 - WGS84_E2) * nz
            else:  # the normal of a unit sphere is its point
                x, y, z = nx, ny, nz
            verts.append((x, y, z, nx, ny, nz, i / nlon, 1 - j / nlat))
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


def write_ply(path, verts, faces, kind):
    header = (
        "ply\nformat binary_little_endian 1.0\n"
        f"comment ariadne-components earth: {kind}, tools/make_sphere.py\n"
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


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--lon", type=int, default=96, help="segments around (default 96)")
    p.add_argument("--lat", type=int, default=48, help="segments pole to pole (default 48)")
    p.add_argument("--wgs84", action="store_true",
                   help="the WGS 84 ellipsoid (equatorial radius 1) at geodetic latitudes")
    p.add_argument("out", nargs="?", default="components/earth/sphere.ply")
    a = p.parse_args()
    if a.lon < 3 or a.lat < 2:
        sys.exit("make_sphere: --lon must be at least 3 and --lat at least 2")
    verts, faces = sphere(a.lon, a.lat, a.wgs84)
    write_ply(a.out, verts, faces, "WGS 84 ellipsoid, equatorial radius 1" if a.wgs84 else "unit UV sphere")
    print(f"make_sphere: {a.out}: {len(verts)} vertices, {len(faces)} triangles")


if __name__ == "__main__":
    main()
