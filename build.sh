#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="$HOME/.blood/bin:$PATH"

# Optional local linker workaround (only used if it exists).
if [ -z "${BLOOD_CC:-}" ] && [ -x "$HOME/.blood/bin/blood-cc-lld" ]; then
    export BLOOD_CC="$HOME/.blood/bin/blood-cc-lld"
fi

mkdir -p "$ROOT_DIR/blood/bin"
OUT="$ROOT_DIR/blood/bin/radsim-blood"

cd "$ROOT_DIR/blood"
blood load .
blood build --release --opt z --lto thin radsim_blood.main -o "$OUT"

if command -v strip >/dev/null 2>&1; then
    strip -s "$OUT" || true
fi

ls -lh "$OUT"
