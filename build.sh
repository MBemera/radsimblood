#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="/home/box/.blood/bin:$PATH"
export BLOOD_CC="${BLOOD_CC:-/home/box/.blood/bin/blood-cc-lld}"

mkdir -p "$ROOT_DIR/blood/bin"
OUT="$ROOT_DIR/blood/bin/radsim-blood"

cd "$ROOT_DIR/blood"
blood load .
blood build --release --opt z --lto thin radsim_blood.main -o "$OUT"

if command -v strip >/dev/null 2>&1; then
    strip -s "$OUT" || true
fi

ls -lh "$OUT"
