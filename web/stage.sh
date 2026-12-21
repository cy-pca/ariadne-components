#!/usr/bin/env bash
# web/stage.sh: the earth as a web page: arigl-web's page beside this repository's documents.
#
#   web/stage.sh ARIGL_WEB_SHARE OUT      # ARIGL_WEB_SHARE: <prefix>/share/arigl-web
#
# ARIGL_WEB_SHARE is the arigl-web package's page (`cvcpkg install arigl-web --platform wasm
# --prefix P`: P/share/arigl-web). OUT gets the page (index.html, arigl-web.js and .css, arigl.js
# and .wasm, and ari.html and its files, the terminal page), web/ariadne.config.json beside it,
# and apps/ and components/. Serve OUT as a directory (`python3 -m http.server -d OUT`) and open
# it: index.html runs apps/earth/main.ari (the globe as the main screen), and ari.html the same
# in a terminal page. The config's preload lists the files the page fetches beside the document:
# the component the app mounts, its mesh, its textures and the terminal's frames (a copy in
# cvc/, which --component-path names).
set -euo pipefail

[[ $# -eq 2 ]] || { echo "usage: $0 ARIGL_WEB_SHARE OUT" >&2; exit 2; }
page=$(cd "$1" && pwd)
[ -f "$page/index.html" ] && [ -f "$page/arigl.wasm" ] || { echo "stage: $page is not arigl-web's page" >&2; exit 2; }
here=$(cd "$(dirname "$0")/.." && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
cp -R "$page"/. "$out/"
cp "$here/web/ariadne.config.json" "$out/ariadne.config.json"
rm -rf "$out/apps" "$out/components"
cp -R "$here/apps" "$here/components" "$out/"
# The terminal's frames as cvc://components/ariadne-components/earth/frames/ finds them: the app
# mounts the component, and a mounted document's pictures are named by cvc:// (the config's
# --component-path, ../../cvc from the app's directory, is where the page looks first).
rm -rf "$out/cvc"
mkdir -p "$out/cvc/components/ariadne-components/earth"
cp -R "$here/components/earth/frames" "$out/cvc/components/ariadne-components/earth/"
echo "stage: $out (serve it, open index.html; ari.html for the terminal page)"
