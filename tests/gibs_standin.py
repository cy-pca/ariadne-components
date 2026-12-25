#!/usr/bin/env python3
"""tests/gibs_standin.py: a stand-in for NASA GIBS's WMS, for the today's-clouds tests.

    python3 tests/gibs_standin.py make OUT.png [--small]
    python3 tests/gibs_standin.py serve FILE [--fail] [--log LOG]

make writes a map as GIBS draws one, 2048 x 1024 in its cloud fraction colours (tools/make_textures.py's
GIBS_RUNS): cloud over the northern hemisphere (90-100%), clear sky over the southern (0-10%), each
pixel's value drawn at random from a fixed seed so the PNG is as large as a real day's, and a band
of no data (transparent) a swath gap wide down the middle. --small writes a 64 x 32 one instead, which
the earth must turn down.

serve answers every GET with FILE as image/png (with --fail, a 500 instead), on a free port of
127.0.0.1, which it prints on its first line; each request's path is appended to LOG.
"""
import argparse
import http.server
import os
import socketserver
import sys

import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(here, "..", "tools"))
from make_textures import gibs_runs_palette  # noqa: E402  (tools/ is not a package)


def make(out, small):
    w, h = (64, 32) if small else (2048, 1024)
    by_value = {round(v * 100): k for k, v in gibs_runs_palette().items()}
    rng = np.random.default_rng(1977)
    values = np.where(np.arange(h)[:, None] < h // 2,
                      rng.integers(90, 101, (h, w)), rng.integers(0, 11, (h, w)))
    lut = np.array([by_value[v] for v in range(101)], dtype=np.int64)
    rgb = lut[values]
    a = np.zeros((h, w, 4), np.uint8)
    a[..., 0], a[..., 1], a[..., 2], a[..., 3] = rgb >> 16, (rgb >> 8) & 255, rgb & 255, 255
    a[:, w // 2 - w // 80:w // 2 + w // 80, :] = 0  # a gap between swaths: no data
    Image.fromarray(a, "RGBA").save(out, format="PNG")  # the web test's is wms.cgi, by GIBS's path
    print(f"gibs_standin: {out}: {w} x {h}, {os.path.getsize(out)} bytes")


def serve(path, fail, log):
    data = open(path, "rb").read()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if log:
                with open(log, "a", encoding="utf-8") as f:
                    f.write(self.path + "\n")
            if fail:
                self.send_response(500)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with socketserver.ThreadingTCPServer(("127.0.0.1", 0), Handler) as server:
        print(server.server_address[1], flush=True)
        server.serve_forever()


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("out")
    m.add_argument("--small", action="store_true")
    s = sub.add_parser("serve")
    s.add_argument("file")
    s.add_argument("--fail", action="store_true")
    s.add_argument("--log")
    a = p.parse_args()
    if a.cmd == "make":
        make(a.out, a.small)
    else:
        serve(a.file, a.fail, a.log)


if __name__ == "__main__":
    main()
