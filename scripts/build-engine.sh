#!/bin/sh
# Builds the engine into one executable and puts it where the Mac app expects its sidecar.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root/engine/packaging"
"$root/engine/.venv/bin/pyinstaller" --noconfirm --clean \
  --distpath "$root/engine/dist" --workpath "$root/engine/build" openclips.spec
mkdir -p "$root/app/src-tauri/binaries"
cp "$root/engine/dist/openclips" "$root/app/src-tauri/binaries/openclips-aarch64-apple-darwin"
echo "Sidecar: app/src-tauri/binaries/openclips-aarch64-apple-darwin"
