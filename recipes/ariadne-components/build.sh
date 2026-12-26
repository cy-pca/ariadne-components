#!/usr/bin/env bash
# ariadne-components: the apps, the components and their assets, each component again where
# cvc:// finds it, and the launchers (earth, speech). Nothing to compile.
set -euo pipefail

: "${CVC_SOURCE_DIR:?CVC_SOURCE_DIR must be set}"   # the ariadne-components repo root (vendored)
: "${CVC_INSTALL_DIR:?CVC_INSTALL_DIR must be set}"

SRC="${CVC_SOURCE_DIR}"
SHARE="${CVC_INSTALL_DIR}/share/ariadne-components"
CVC="${CVC_INSTALL_DIR}/share/libcvc/ariadne/components/ariadne-components"
DOC="${CVC_INSTALL_DIR}/share/doc/ariadne-components"
rm -rf "${SHARE}" "${CVC}"
install -d "${CVC_INSTALL_DIR}/bin" "${SHARE}" "${CVC}" "${DOC}"

# The documents and their assets, as the repository has them (the apps find the components and
# the components their assets by relative path, from an install, a checkout or a web page alike).
cp -R "${SRC}/apps" "${SRC}/components" "${SHARE}/"
find "${SHARE}" -type d -exec chmod 0755 {} +
find "${SHARE}" -type f -exec chmod 0644 {} +

# Each component again where cvc:// finds it. A load: of it needs the whole document (its scene,
# init: and on_tick:), so it's a copy, its scene's files (a source file, a texture) and the
# picture it asks to set pointed back at share/ariadne-components/components/. Its terminal
# frames are copied beside it too: an image: in a mounted document finds them only by cvc://
# (components/earth_view.ari, "The terminal's frames"); and its icons, which meta.icons names
# beside the document.
up=../../../../ariadne-components/components
for f in "${SRC}"/components/*.ari; do
  name=$(basename "$f")
  sed -E \
    -e "s#((file|texture): )([a-z_]+/)#\\1${up}/\\3#" \
    -e "s#(\"image\\.src\" \")([a-z_]+/)#\\1${up}/\\2#" \
    "$f" >"${CVC}/${name}"
done
for d in "${SRC}"/components/*/frames "${SRC}"/components/*/icons; do
  [ -d "$d" ] || continue
  rel=${d#"${SRC}/components/"}
  install -d "${CVC}/${rel}"
  install -m 0644 "$d"/* "${CVC}/${rel}/"
done

install -m 0755 "${SRC}/bin/earth" "${CVC_INSTALL_DIR}/bin/earth"
install -m 0644 "${SRC}/bin/earth.cmd" "${CVC_INSTALL_DIR}/bin/earth.cmd"
install -m 0755 "${SRC}/bin/speech" "${CVC_INSTALL_DIR}/bin/speech"
install -m 0644 "${SRC}/bin/speech.cmd" "${CVC_INSTALL_DIR}/bin/speech.cmd"
install -m 0644 "${SRC}/LICENSE" "${SRC}/README.md" "${DOC}/"
install -m 0644 "${SRC}/components/earth/NOTICE.md" "${DOC}/NOTICE-earth.md"
echo "cvcpkg: installed ariadne-components -> ${SHARE}, ${CVC}, ${CVC_INSTALL_DIR}/bin/{earth,speech}"
