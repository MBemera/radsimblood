#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="$HOME/.blood/bin:$PATH"

# Optional local Clang driver (Blood 0.0.25 LTO requires a clang* basename).
if [ -z "${BLOOD_CC:-}" ]; then
    if command -v clang >/dev/null 2>&1; then
        export BLOOD_CC="$(command -v clang)"
    elif [ -x "$HOME/.blood/bin/blood-cc-lld" ]; then
        TARGET_CLANG="$(awk '/^exec /{print $2; exit}' "$HOME/.blood/bin/blood-cc-lld" 2>/dev/null || true)"
        if [ -n "$TARGET_CLANG" ] && [ -x "$TARGET_CLANG" ]; then
            export BLOOD_CC="$TARGET_CLANG"
        else
            export BLOOD_CC="$HOME/.blood/bin/blood-cc-lld"
        fi
    fi
fi
export BLOOD_CPU="${BLOOD_CPU:-native}"

mkdir -p "$ROOT_DIR/blood/bin"
OUT="$ROOT_DIR/blood/bin/radsim-blood"
OUT_TMP="$OUT.tmp.$$"
BBB_TMP=""
BBB_WORK=""
trap 'rm -f "$OUT_TMP" "$BBB_TMP"; [ -n "$BBB_WORK" ] && rm -rf "$BBB_WORK"' EXIT

cd "$ROOT_DIR/blood"
blood build --release --opt 3 --lto full radsim_blood.main -o "$OUT_TMP"

if command -v strip >/dev/null 2>&1; then
    strip -s "$OUT_TMP" || true
fi
mv -f "$OUT_TMP" "$OUT"
ls -lh "$OUT"

# Build the vendored Blood Brain Barrier memory binary alongside RadSim Blood.
# Shared libraries (http, regex, schedule, tls, tls_io) are not duplicated in vendor/;
# the staging workspace copies them from blood/lib so both projects use one source.
BBB_DIR="$ROOT_DIR/vendor/blood-brain-barrier"
BBB_OUT="$ROOT_DIR/blood/bin/bbb"
if [ -d "$BBB_DIR" ]; then
    NEED_BBB=0
    if [ ! -x "$BBB_OUT" ]; then
        NEED_BBB=1
    elif [ -n "$(find "$BBB_DIR/app" "$BBB_DIR/lib" "$BBB_DIR/workspace.blood" "$BBB_DIR/build.sh" "$ROOT_DIR/blood/lib" -type f -newer "$BBB_OUT" -print -quit 2>/dev/null)" ]; then
        NEED_BBB=1
    fi
    if [ "$NEED_BBB" = "1" ]; then
        echo "[build] Building vendored Blood Brain Barrier -> $BBB_OUT"
        BBB_WORK="$(mktemp -d "${TMPDIR:-/tmp}/radsim-bbb.XXXXXX")"
        cp -a "$BBB_DIR/app" "$BBB_DIR/lib" "$BBB_DIR/workspace.blood" "$BBB_DIR/build.sh" "$BBB_WORK/"
        for shared in http regex schedule tls tls_io; do
            mkdir -p "$BBB_WORK/lib/$shared"
            cp -a "$ROOT_DIR/blood/lib/$shared/." "$BBB_WORK/lib/$shared/"
        done
        BBB_TMP="$BBB_OUT.tmp.$$"
        (cd "$BBB_WORK" && blood load . && blood build --release --opt z --lto thin bbb.main -o "$BBB_TMP")
        if command -v strip >/dev/null 2>&1; then
            strip -s "$BBB_TMP" || true
        fi
        mv -f "$BBB_TMP" "$BBB_OUT"
        BBB_TMP=""
        rm -rf "$BBB_WORK"
        BBB_WORK=""
        ls -lh "$BBB_OUT"
    fi
fi
