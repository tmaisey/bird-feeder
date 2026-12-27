#!/bin/sh
# Zips the project for sharing: every tracked file plus the generated STLs.
# Build the STLs first. The zip is git-ignored and never contains itself.
set -eu
cd "$(dirname "$0")/.."
name=bird-feeder
ls models/*.stl >/dev/null
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir "$work/$name"
{ git ls-files; ls models/*.stl; } | grep -v '\.zip$' | rsync -a --files-from=- ./ "$work/$name/"
rm -f "$name.zip"
(cd "$work" && zip -qr -X "$name.zip" "$name")
mv "$work/$name.zip" "$name.zip"
echo "$name.zip: $(du -h "$name.zip" | cut -f1)"
