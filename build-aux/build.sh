#!/usr/bin/env bash
# build.sh — native Meson build helper for Bottles Native+
# Mirrors what build-packages.sh does but keeps the build tree for
# incremental rebuilds and development use.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
BUILD_DIR="${PROJECT_DIR}/build"
PREFIX="${PREFIX:-/usr}"

# Prefer the project's local build tools when a development venv exists.
if [ -d "${PROJECT_DIR}/venv/bin" ]; then
    export PATH="${PROJECT_DIR}/venv/bin:${PATH}"
fi

echo "==> Configuring Bottles Native+"
echo "    Project : ${PROJECT_DIR}"
echo "    Build   : ${BUILD_DIR}"
echo "    Prefix  : ${PREFIX}"

meson setup "${BUILD_DIR}" "${PROJECT_DIR}" \
    --prefix="${PREFIX}" \
    --wipe 2>/dev/null || meson setup "${BUILD_DIR}" "${PROJECT_DIR}" --prefix="${PREFIX}"

echo "==> Building"
ninja -C "${BUILD_DIR}"

echo ""
echo "==> Build complete."
echo "    To install:  sudo ninja -C '${BUILD_DIR}' install"
echo "    To run without a system install, use a staged prefix:"
echo "      meson setup build-dev --prefix='${PROJECT_DIR}/build-dev/root'"
echo "      ninja -C build-dev install"
echo "      PATH='${PROJECT_DIR}/build-dev/root/bin:\$PATH' \\"
echo "      XDG_DATA_DIRS='${PROJECT_DIR}/build-dev/root/share:\$XDG_DATA_DIRS' \\"
echo "      GSETTINGS_SCHEMA_DIR='${PROJECT_DIR}/build-dev/root/share/glib-2.0/schemas' \\"
echo "      bottles"
