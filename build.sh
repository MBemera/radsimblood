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
OUT_TMP="$OUT.tmp.$$"
trap 'rm -f "$OUT_TMP" "${BBB_TMP:-}"' EXIT

cd "$ROOT_DIR/blood"
blood load .
blood build --release --opt z --lto thin radsim_blood.main -o "$OUT_TMP"

if command -v strip >/dev/null 2>&1; then
    strip -s "$OUT_TMP" || true
fi
mv -f "$OUT_TMP" "$OUT"
ls -lh "$OUT"

# Build the vendored Blood Brain Barrier memory binary alongside RadSim Blood.
BBB_DIR="$ROOT_DIR/vendor/blood-brain-barrier"
BBB_OUT="$ROOT_DIR/blood/bin/bbb"
if [ -d "$BBB_DIR" ]; then
    NEED_BBB=0
    if [ ! -x "$BBB_OUT" ]; then
        NEED_BBB=1
    elif [ -n "$(find "$BBB_DIR/app" "$BBB_DIR/lib" "$BBB_DIR/workspace.blood" "$BBB_DIR/build.sh" -type f -newer "$BBB_OUT" -print -quit 2>/dev/null)" ]; then
        NEED_BBB=1
    fi
    if [ "$NEED_BBB" = "1" ]; then
        echo "[build] Building vendored Blood Brain Barrier -> $BBB_OUT"
        BBB_TMP="$BBB_OUT.tmp.$$"
        (cd "$BBB_DIR" && blood load . && blood build --release --opt z --lto thin bbb.main -o "$BBB_TMP")
        if command -v strip >/dev/null 2>&1; then
            strip -s "$BBB_TMP" || true
        fi
        mv -f "$BBB_TMP" "$BBB_OUT"
        ls -lh "$BBB_OUT"
    fi
fi
