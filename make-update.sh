#!/bin/bash
# make-update.sh <version> <folder> [notes]: packs rootfs/ into a live update (update.json + update.tar.gz).
set -euo pipefail
cd "$(dirname "$0")"; V=$1; O=$2; N=${3:-}
[[ $V =~ ^[0-9][0-9A-Za-z.]*$ ]] || { echo "Bad version"; exit 1; }
[ -z "$(find rootfs -type l)" ] || { echo "rootfs may not contain links"; exit 1; }
mkdir -p "$O"; T=$(mktemp -d); trap 'rm -rf "${T:?}"' EXIT
cp -r rootfs "$T/files"; cp packages.txt "$T/"
chmod -R u=rwX,go=rX "$T"; chmod 755 "$T"/files/usr/local/{bin,sbin}/*   # browser uploads to GitHub drop the run flag
( cd "$T/files" && find . -type f -printf '%P\0' | sort -z | xargs -0 sha256sum ) > "$T/manifest"
tar -C "$T" --owner=0 --group=0 --numeric-owner --sort=name -czf "$O/update.tar.gz" manifest packages.txt files
cp "$T/manifest" "$O/manifest"
V="$V" N="$N" S="$(sha256sum "$O/update.tar.gz" | cut -d' ' -f1)" python3 -c 'import json,os; print(json.dumps({"version":os.environ["V"],"sha256":os.environ["S"],"notes":os.environ["N"][:300]}))' > "$O/update.json"
