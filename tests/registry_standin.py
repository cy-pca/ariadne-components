#!/usr/bin/env python3
"""tests/registry_standin.py: a stand-in for the cvcpkg registry (cvcpkg.org), for the relief tiers'
tests: it serves data packages as the registry does, so the tests reach no network.

    python3 tests/registry_standin.py pack DIR ORG/NAME@VERSION TREE
    python3 tests/registry_standin.py fixture DIR VERSION ATLAS     # the tests' three tiers
    python3 tests/registry_standin.py serve DIR [--log LOG] [--fail NAME,...]

pack puts TREE's files (share/... as an installed package has them) into a gzipped tar under
DIR/v1/download/ (the registry's are zstd; libcvc's data store reads either) and writes the registry's answer for the package, as libcvc's data store asks for it
(GET /v1/packages/NAME/latest?org=ORG&platform=any&arch=noarch&...), at DIR/v1/packages/NAME/latest:
its name, org, version, size, sha256 and archive_url.

fixture packs the three tiers the component's quadtree names (cvcpkg://cy-pca/earth-relief-l<N>@
VERSION), cut not from NASA's and NOAA's data but from the committed atlas, ATLAS, enlarged (so the
test needs neither), every tile's day map tinted: tier 1 magenta, tier 2 red, tier 3 green
(TINT; tests/tier_tint.py measures them). A snapshot tells which tier drew where by its colour.

serve answers GETs from DIR on a free port of 127.0.0.1, which it prints on its first line (the query
is left out, as the registry's own static files would be); each request's path, query and all, is
appended to LOG. --fail answers 404 for those packages, as the registry does for one it has not got.
"""
import argparse
import hashlib
import http.server
import io
import json
import os
import socketserver
import sys
import tarfile
import urllib.parse

import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "tools"))
import make_tiles  # noqa: E402  (tools/ is not a package)

# hues NASA's maps have none of, saturated: tier 1 magenta, tier 2 red, tier 3 spring green
TINT = {1: (1.0, 0.25, 1.0), 2: (1.0, 0.25, 0.25), 3: (0.2, 1.0, 0.55)}


def pack(root, ref, tree):
    org, rest = ref.split("/", 1)
    name, version = rest.split("@", 1)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=1) as tar:
        for d, _, files in sorted(os.walk(tree, followlinks=True)):
            for f in sorted(files):
                path = os.path.join(d, f)
                info = tar.gettarinfo(os.path.realpath(path), os.path.relpath(path, tree))
                info.mtime, info.uid, info.gid, info.uname, info.gname = 0, 0, 0, "", ""
                with open(path, "rb") as fh:
                    tar.addfile(info, fh)
    data = buf.getvalue()
    archive = f"/v1/download/{name}-{version}-any-noarch-none-none.tar.gz"
    os.makedirs(os.path.join(root, "v1", "download"), exist_ok=True)
    with open(os.path.join(root, archive.lstrip("/")), "wb") as f:
        f.write(data)
    meta = {"name": name, "org": org, "version": version, "platform": "any", "arch": "noarch",
            "build_type": "none", "link": "none", "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data), "archive_url": archive}
    os.makedirs(os.path.join(root, "v1", "packages", name), exist_ok=True)
    with open(os.path.join(root, "v1", "packages", name, "latest"), "w", encoding="utf-8") as f:
        json.dump(meta, f)
    print(f"registry_standin: {org}/{name}@{version}: {len(data)} bytes")


def fixture(root, version, atlas_path):
    atlas = Image.open(atlas_path).convert("RGB")
    w, h = atlas.size
    day = make_tiles.Map(atlas.crop((0, 0, w, h // 2)))
    aux = make_tiles.Map(atlas.crop((0, h // 2, w, h)))
    size = (make_tiles.TILE_SIZE // 4, make_tiles.TILE_SIZE // 4)  # small: the test packs 672
    for level in sorted(make_tiles.SPAN):
        tree = os.path.join(root, "trees", f"l{level}")
        out = os.path.join(tree, "share", make_tiles.PACKAGE.format(level=level))
        os.makedirs(out, exist_ok=True)
        tint = np.array(TINT[level], np.float32)
        for name, row, col in make_tiles.tiles(level):
            box = make_tiles.tile_box(level, row, col)
            top = np.asarray(day.sample(box, size, Image.BILINEAR)).astype(np.float32)
            top = (np.clip(top * 0.4 + 150.0 * tint, 0, 255) + 0.5).astype(np.uint8)
            pic = Image.new("RGB", (size[0], 2 * size[1]))
            pic.paste(Image.fromarray(top), (0, 0))
            pic.paste(aux.sample(box, size, Image.BILINEAR), (0, size[1]))
            pic.save(os.path.join(out, name + ".jpg"), quality=80)
            verts, faces = make_tiles.patch(level, row, col)
            make_tiles.write_ply(os.path.join(out, name + ".ply"), verts, faces, f"test tier {level}")
        pack(root, f"cy-pca/{make_tiles.PACKAGE.format(level=level)}@{version}", tree)


def serve(root, log, fail):
    fail = set(filter(None, (fail or "").split(",")))

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kw):
            super().__init__(*args, directory=root, **kw)

        def do_GET(self):
            if log:
                with open(log, "a", encoding="utf-8") as f:
                    f.write(self.path + "\n")
            parts = urllib.parse.urlsplit(self.path).path.split("/")
            if len(parts) > 3 and parts[1:3] == ["v1", "packages"] and parts[3] in fail:
                self.send_error(404)
                return
            super().do_GET()

        def end_headers(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            super().end_headers()

        def log_message(self, *args):
            pass

    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler) as server:
        print(server.server_address[1], flush=True)
        server.serve_forever()


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("pack")
    k.add_argument("dir")
    k.add_argument("ref", help="ORG/NAME@VERSION")
    k.add_argument("tree")
    x = sub.add_parser("fixture")
    x.add_argument("dir")
    x.add_argument("version")
    x.add_argument("atlas")
    s = sub.add_parser("serve")
    s.add_argument("dir")
    s.add_argument("--log")
    s.add_argument("--fail", help="packages to answer 404 for, comma-separated")
    a = p.parse_args()
    if a.cmd == "pack":
        pack(a.dir, a.ref, a.tree)
    elif a.cmd == "fixture":
        fixture(a.dir, a.version, a.atlas)
    else:
        serve(a.dir, a.log, a.fail)


if __name__ == "__main__":
    main()
