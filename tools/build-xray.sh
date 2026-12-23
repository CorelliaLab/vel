#!/bin/sh
# Run from a clean VEL checkout with the X-Ray repository as argument.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)
upstream=${1:?Pass the path to a CorelliaLab/xray checkout}
rev=50ac96170723e38a956e59a65880c56b6eec24b0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git -C "$upstream" archive "$rev" python/src web LICENSE > "$work/source.tar"
tar xf "$work/source.tar" -C "$work"
export PYTHONPATH="$work/python/src"
python3 -m xray.cli scan . --name VEL --out "$work/vel.xray.json" --xml "$work/vel.xray.xml"
cd "$work/web"
git apply "$root/tools/xray.patch"
cp "$work/vel.xray.json" src/demos/
cp "$root/tools/vel-notes.json" src/
npm ci --no-audit --no-fund
npm install --prefix "$work/fonts" --no-audit --no-fund @fontsource/ibm-plex-mono@5.3.2 @fontsource/ibm-plex-sans@5.3.1
node "$root/tools/prepare-fonts.mjs" "$work/web" "$work/fonts/node_modules"
npm run build
cp "$work/vel.xray.json" "$work/vel.xray.xml" dist/
rm -rf "$root/docs/xray/assets"
cp -R dist/. "$root/docs/xray/"
