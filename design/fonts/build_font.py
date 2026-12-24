#!/usr/bin/env python3
"""Sanguine — custom RadSim agent display typeface generator.

Builds every Sanguine artifact from one hand-drawn 5x8 pixel master:

  Sanguine.ttf    TrueType font (pure-Python writer, no third-party deps)
  Sanguine.woff2  web font (produced with woff2_compress when available)
  Sanguine.bdf    BDF bitmap font (X11 / emacs / bitmap consumers)
  Sanguine.psf    PSF2 console font (Linux VT / kbd)
  preview.txt        ASCII specimen + native Blood braille/block renders
  preview.png        Font specimen rendered from the real TTF (needs Pillow)

Design: Sanguine Blood Wraith theme. Every glyph lives on a 5-column x 8-row
grid (7 rows above the baseline + 1 descender row). On pixels are turned into
outlines whose convex corners are chamfered at 45 degrees ("faceted cuts"),
giving the angular, cut-glass look of the blood-drop hood. Dots on i/j, the
period, colon, semicolon and the Q tail read as hanging blood drops.

Usage:
  python3 design/fonts/build_font.py                 # build everything
  python3 design/fonts/build_font.py --print-blood-glyphs
  python3 design/fonts/build_font.py --out DIR

The TTF writer is intentionally dependency-free. preview.png is regenerated
only when Pillow is importable; otherwise the existing PNG is left untouched.
"""
from __future__ import annotations

import argparse
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

# ── Master grid & metrics ────────────────────────────────────────────────
COLS = 5
ROWS = 8
UPM = 1000
PX_W = 120            # horizontal units per grid pixel (5 * 120 = 600)
PX_H = 125            # vertical units per grid pixel (8 * 125 = 1000)
LEFT = 60             # left side bearing (units)
ADVANCE = 720         # monospace advance width (units)
CHAMFER_X = 46        # 45-degree corner cut, ~38% of a pixel
CHAMFER_Y = 48
ASCENT = 7 * PX_H     # 875 (rows 0..6 sit above the baseline)
DESCENT = PX_H        # 125 (row 7 hangs below the baseline)
LINE_GAP = 50
X_HEIGHT = 5 * PX_H   # 625

FAMILY = "Sanguine"
SUBFAMILY = "Regular"
FULL_NAME = "Sanguine Regular"
PS_NAME = "Sanguine-Regular"
VERSION_STR = "Version 1.000"
VENDOR = "RDSM"
COPYRIGHT = "Copyright (c) 2026 RadSim Blood project. Sanguine display typeface."

# Fixed timestamp for deterministic builds: 2026-12-24 00:00:00 UTC
# (seconds since 1904-01-01 00:00:00 UTC, the TrueType epoch).
FONT_EPOCH = 2082844800
BUILD_UNIX = 1798070400
CREATED = BUILD_UNIX + FONT_EPOCH

# ── Glyph master: 5 columns x 8 rows, '.' off, '#' on ─────────────────────
# Rows 0..6 sit above the baseline (cap height 7, x-height 5: rows 2..6).
# Row 7 is the descender row (comma, semicolon, g, j, p, q, y, Q).
_ART = {
    # Uppercase ───────────────────────────────────────────────────────────
    "A": """
..#..
.#.#.
#...#
#####
#...#
#...#
#...#
.....
""",
    "B": """
####.
#...#
#...#
####.
#...#
#...#
####.
.....
""",
    "C": """
.###.
#...#
#....
#....
#....
#...#
.###.
.....
""",
    "D": """
####.
#...#
#...#
#...#
#...#
#...#
####.
.....
""",
    "E": """
#####
#....
#....
####.
#....
#....
#####
.....
""",
    "F": """
#####
#....
#....
####.
#....
#....
#....
.....
""",
    "G": """
.###.
#...#
#....
#.###
#...#
#...#
.###.
.....
""",
    "H": """
#...#
#...#
#...#
#####
#...#
#...#
#...#
.....
""",
    "I": """
.###.
..#..
..#..
..#..
..#..
..#..
.###.
.....
""",
    "J": """
..###
...#.
...#.
...#.
...#.
#..#.
.##..
.....
""",
    "K": """
#...#
#..#.
#.#..
##...
#.#..
#..#.
#...#
.....
""",
    "L": """
#....
#....
#....
#....
#....
#....
#####
.....
""",
    "M": """
#...#
##.##
#.#.#
#.#.#
#...#
#...#
#...#
.....
""",
    "N": """
#...#
##..#
#.#.#
#.#.#
#..##
#...#
#...#
.....
""",
    "O": """
.###.
#...#
#...#
#...#
#...#
#...#
.###.
.....
""",
    "P": """
####.
#...#
#...#
####.
#....
#....
#....
.....
""",
    "Q": """
.###.
#...#
#...#
#...#
#.#.#
#..#.
.##.#
....#
""",
    "R": """
####.
#...#
#...#
####.
#.#..
#..#.
#...#
.....
""",
    "S": """
.####
#....
#....
.###.
....#
....#
####.
.....
""",
    "T": """
#####
..#..
..#..
..#..
..#..
..#..
..#..
.....
""",
    "U": """
#...#
#...#
#...#
#...#
#...#
#...#
.###.
.....
""",
    "V": """
#...#
#...#
#...#
#...#
#...#
.#.#.
..#..
.....
""",
    "W": """
#...#
#...#
#...#
#.#.#
#.#.#
##.##
#...#
.....
""",
    "X": """
#...#
#...#
.#.#.
..#..
.#.#.
#...#
#...#
.....
""",
    "Y": """
#...#
#...#
.#.#.
..#..
..#..
..#..
..#..
.....
""",
    "Z": """
#####
....#
...#.
..#..
.#...
#....
#####
.....
""",
    # Lowercase ───────────────────────────────────────────────────────────
    "a": """
.....
.....
.###.
....#
.####
#...#
.####
.....
""",
    "b": """
#....
#....
####.
#...#
#...#
#...#
####.
.....
""",
    "c": """
.....
.....
.###.
#....
#....
#....
.###.
.....
""",
    "d": """
....#
....#
.####
#...#
#...#
#...#
.####
.....
""",
    "e": """
.....
.....
.###.
#...#
#####
#....
.###.
.....
""",
    "f": """
..##.
.#...
###..
.#...
.#...
.#...
.#...
.....
""",
    "g": """
.....
.....
.####
#...#
#...#
.####
....#
.###.
""",
    "h": """
#....
#....
####.
#...#
#...#
#...#
#...#
.....
""",
    "i": """
..#..
.....
.##..
..#..
..#..
..#..
.###.
.....
""",
    "j": """
...#.
.....
...#.
...#.
...#.
...#.
#..#.
.##..
""",
    "k": """
#....
#....
#..#.
#.#..
##...
#.#..
#..#.
.....
""",
    "l": """
.##..
..#..
..#..
..#..
..#..
..#..
.###.
.....
""",
    "m": """
.....
.....
#####
#.#.#
#.#.#
#.#.#
#.#.#
.....
""",
    "n": """
.....
.....
####.
#...#
#...#
#...#
#...#
.....
""",
    "o": """
.....
.....
.###.
#...#
#...#
#...#
.###.
.....
""",
    "p": """
.....
.....
####.
#...#
#...#
####.
#....
#....
""",
    "q": """
.....
.....
.####
#...#
#...#
.####
....#
....#
""",
    "r": """
.....
.....
#.##.
##...
#....
#....
#....
.....
""",
    "s": """
.....
.....
.####
#....
.###.
....#
####.
.....
""",
    "t": """
.....
.#...
###..
.#...
.#...
.#..#
..##.
.....
""",
    "u": """
.....
.....
#...#
#...#
#...#
#...#
.####
.....
""",
    "v": """
.....
.....
#...#
#...#
#...#
.#.#.
..#..
.....
""",
    "w": """
.....
.....
#...#
#...#
#.#.#
#.#.#
.#.#.
.....
""",
    "x": """
.....
.....
#...#
.#.#.
..#..
.#.#.
#...#
.....
""",
    "y": """
.....
.....
#...#
#...#
#...#
.####
....#
.###.
""",
    "z": """
.....
.....
#####
...#.
..#..
.#...
#####
.....
""",
    # Numerals ────────────────────────────────────────────────────────────
    "0": """
.###.
#...#
#..##
#.#.#
##..#
#...#
.###.
.....
""",
    "1": """
..#..
.##..
..#..
..#..
..#..
..#..
.###.
.....
""",
    "2": """
.###.
#...#
....#
...#.
..#..
.#...
#####
.....
""",
    "3": """
.###.
#...#
....#
..##.
....#
#...#
.###.
.....
""",
    "4": """
...#.
..##.
.#.#.
#..#.
#####
...#.
...#.
.....
""",
    "5": """
#####
#....
####.
....#
....#
#...#
.###.
.....
""",
    "6": """
.###.
#....
#....
####.
#...#
#...#
.###.
.....
""",
    "7": """
#####
....#
...#.
..#..
.#...
.#...
.#...
.....
""",
    "8": """
.###.
#...#
#...#
.###.
#...#
#...#
.###.
.....
""",
    "9": """
.###.
#...#
#...#
.####
....#
....#
.###.
.....
""",
    # Punctuation & symbols ───────────────────────────────────────────────
    " ": """
.....
.....
.....
.....
.....
.....
.....
.....
""",
    "!": """
..#..
..#..
..#..
..#..
..#..
.....
..#..
.....
""",
    '"': """
.#.#.
.#.#.
.#.#.
.....
.....
.....
.....
.....
""",
    "#": """
.#.#.
.#.#.
#####
.#.#.
#####
.#.#.
.#.#.
.....
""",
    "$": """
..#..
.####
#.#..
.###.
..#.#
####.
..#..
.....
""",
    "%": """
##..#
##.#.
...#.
..#..
.#...
.#.##
#..##
.....
""",
    "&": """
.##..
#..#.
#..#.
.##..
#.#.#
#..#.
.##.#
.....
""",
    "'": """
..#..
..#..
..#..
.....
.....
.....
.....
.....
""",
    "(": """
...#.
..#..
.#...
.#...
.#...
..#..
...#.
.....
""",
    ")": """
.#...
..#..
...#.
...#.
...#.
..#..
.#...
.....
""",
    "*": """
.....
..#..
#.#.#
.###.
#.#.#
..#..
.....
.....
""",
    "+": """
.....
..#..
..#..
#####
..#..
..#..
.....
.....
""",
    ",": """
.....
.....
.....
.....
.....
.....
..#..
.#...
""",
    "-": """
.....
.....
.....
#####
.....
.....
.....
.....
""",
    ".": """
.....
.....
.....
.....
.....
..#..
.###.
.....
""",
    "/": """
....#
....#
...#.
..#..
.#...
#....
#....
.....
""",
    ":": """
.....
.....
..#..
.###.
.....
..#..
.###.
.....
""",
    ";": """
.....
.....
..#..
.###.
.....
.....
..#..
.#...
""",
    "<": """
...#.
..#..
.#...
#....
.#...
..#..
...#.
.....
""",
    "=": """
.....
.....
#####
.....
#####
.....
.....
.....
""",
    ">": """
.#...
..#..
...#.
....#
...#.
..#..
.#...
.....
""",
    "?": """
.###.
#...#
....#
...#.
..#..
.....
..#..
.....
""",
    "@": """
.###.
#...#
#.###
#.#.#
#.###
#....
.###.
.....
""",
    "[": """
.###.
.#...
.#...
.#...
.#...
.#...
.###.
.....
""",
    "\\": """
#....
#....
.#...
..#..
...#.
....#
....#
.....
""",
    "]": """
.###.
...#.
...#.
...#.
...#.
...#.
.###.
.....
""",
    "^": """
..#..
.#.#.
#...#
.....
.....
.....
.....
.....
""",
    "_": """
.....
.....
.....
.....
.....
.....
.....
#####
""",
    "`": """
.#...
..#..
.....
.....
.....
.....
.....
.....
""",
    "{": """
...##
..#..
..#..
.#...
..#..
..#..
...##
.....
""",
    "|": """
..#..
..#..
..#..
..#..
..#..
..#..
..#..
.....
""",
    "}": """
##...
..#..
..#..
...#.
..#..
..#..
##...
.....
""",
    "~": """
.....
.....
.##.#
#.##.
.....
.....
.....
.....
""",
}

FIRST_CODE = 32
LAST_CODE = 126
PUA_BASE = 0xE3E4  # agent-only Sanguine glyph aliases (unclaimed by terminal/Nerd fonts)
PUA_STRIDE = LAST_CODE - FIRST_CODE + 1  # 95 glyphs per style
STYLE_NAMES = ["classic", "bold", "italic", "bolditalic", "shadow"]


def parse_art(raw: str) -> list[str]:
    rows = [ln.strip() for ln in raw.strip("\n").splitlines()]
    if len(rows) != ROWS:
        raise ValueError(f"expected {ROWS} rows, got {len(rows)}: {rows!r}")
    for r, row in enumerate(rows):
        if len(row) != COLS:
            raise ValueError(f"row {r} must be {COLS} chars wide, got {row!r}")
        if any(ch not in ".#" for ch in row):
            raise ValueError(f"row {r} must use only '.' and '#': {row!r}")
    return rows


def glyph_table() -> dict[int, list[str]]:
    """Return {codepoint: [8 rows of 5 chars]} for printable ASCII."""
    out: dict[int, list[str]] = {}
    for code in range(FIRST_CODE, LAST_CODE + 1):
        ch = chr(code)
        raw = _ART.get(ch)
        if raw is None:
            raise ValueError(f"missing glyph for {ch!r} (U+{code:04X})")
        rows = parse_art(raw)
        if code != 32 and all("#" not in r for r in rows):
            raise ValueError(f"empty glyph for {ch!r}")
        out[code] = rows
    extra = [ch for ch in _ART if not (FIRST_CODE <= ord(ch) <= LAST_CODE)]
    if extra:
        raise ValueError(f"glyphs outside printable ASCII: {extra!r}")
    return out


# ── Outline construction ─────────────────────────────────────────────────
def glyph_contours(rows: list[str], style: str = "classic") -> list[list[tuple[int, int]]]:
    """Turn a 5x8 pixel master into chamfered TrueType contours for one style.

    Each on pixel becomes a clockwise polygon. A corner of a pixel is chamfered
    at 45 degrees when both orthogonal neighbours on that corner are off, so
    convex corners of strokes become faceted cuts while neighbouring pixels
    keep shared edges intact (no overlaps, no gaps).

    Styles:
      classic     original faceted Sanguine
      bold        strokes expanded (heavier weight)
      italic      condensed + slanted right
      bolditalic  bold weight with italic slant
      shadow      block drop-shadow extrusion (3D blood-embossed look)
    """
    on = [[ch == "#" for ch in row] for row in rows]
    if style == "shadow":
        shadow = [row[:] for row in on]
        for r in range(ROWS):
            for c in range(COLS):
                if not on[r][c]:
                    continue
                if r + 1 < ROWS:
                    shadow[r + 1][c] = True
                if c + 1 < COLS:
                    shadow[r][c + 1] = True
                if r + 1 < ROWS and c + 1 < COLS:
                    shadow[r + 1][c + 1] = True
        on = shadow

    grow_x = 20 if style in ("bold", "bolditalic") else 0
    grow_y = 14 if style in ("bold", "bolditalic") else 0
    italic = style in ("italic", "bolditalic")

    contours: list[list[tuple[int, int]]] = []
    for r in range(ROWS):
        for c in range(COLS):
            if not on[r][c]:
                continue
            n_up = r > 0 and on[r - 1][c]
            n_down = r < ROWS - 1 and on[r + 1][c]
            n_left = c > 0 and on[r][c - 1]
            n_right = c < COLS - 1 and on[r][c + 1]
            tl = (not n_up) and (not n_left)
            tr = (not n_up) and (not n_right)
            bl = (not n_down) and (not n_left)
            br = (not n_down) and (not n_right)

            x0 = LEFT + c * PX_W - grow_x
            x1 = LEFT + (c + 1) * PX_W + grow_x
            ytop = (7 - r) * PX_H + grow_y
            ybot = (6 - r) * PX_H - grow_y
            cx, cy = CHAMFER_X, CHAMFER_Y

            pts: list[tuple[int, int]] = []
            pts.append((x0, ybot + (cy if bl else 0)))
            pts.append((x0, ytop - (cy if tl else 0)))
            if tl:
                pts.append((x0 + cx, ytop))
            pts.append((x1 - (cx if tr else 0), ytop))
            if tr:
                pts.append((x1, ytop - cy))
            pts.append((x1, ybot + (cy if br else 0)))
            if br:
                pts.append((x1 - cx, ybot))
            pts.append((x0 + (cx if bl else 0), ybot))

            clean: list[tuple[int, int]] = []
            for px, py in pts:
                if italic:
                    px2 = round(360 + (px - 360) * 0.82 + py * 0.09)
                    py2 = py
                else:
                    px2, py2 = px, py
                if not clean or clean[-1] != (px2, py2):
                    clean.append((px2, py2))
            if len(clean) > 1 and clean[0] == clean[-1]:
                clean.pop()
            contours.append(clean)
    return contours


# ── TrueType writer ──────────────────────────────────────────────────────
def _pad4(data: bytes) -> bytes:
    rem = len(data) % 4
    return data if rem == 0 else data + b"\0" * (4 - rem)


def _table_checksum(data: bytes) -> int:
    padded = _pad4(data)
    return sum(struct.unpack(f">{len(padded) // 4}I", padded)) & 0xFFFFFFFF


def _pack_name_strings() -> bytes:
    names = {
        0: COPYRIGHT,
        1: FAMILY,
        2: SUBFAMILY,
        3: f"1.000;{VENDOR};{PS_NAME}",
        4: FULL_NAME,
        5: VERSION_STR,
        6: PS_NAME,
        16: FAMILY,
        17: SUBFAMILY,
    }
    records = bytearray()
    strings = bytearray()
    ids = sorted(names)
    for nid in ids:
        encoded = names[nid].encode("utf-16-be")
        records += struct.pack(">HHHHHH", 3, 1, 0x0409, nid, len(encoded), len(strings))
        strings += encoded
    header = struct.pack(">HHH", 0, len(ids), 6 + 12 * len(ids))
    return bytes(header + records + strings)


def build_ttf(table: dict[int, list[str]]) -> tuple[bytes, dict]:
    glyph_ids = list(range(FIRST_CODE, LAST_CODE + 1))
    num_glyphs = len(glyph_ids) + 1  # + .notdef at gid 0

    all_contours: list[list[list[tuple[int, int]]]] = [[]]  # gid 0 = .notdef (empty)
    for code in glyph_ids:
        all_contours.append(glyph_contours(table[code], "classic"))
    # Extra style blocks: gid start for styles 1..4 (style 0 aliases classic gids 1..95)
    style_gid_start: dict[int, int] = {0: 1}
    for si in range(1, len(STYLE_NAMES)):
        style_gid_start[si] = len(all_contours)
        for code in glyph_ids:
            all_contours.append(glyph_contours(table[code], STYLE_NAMES[si]))
    num_glyphs = len(all_contours)

    glyf = bytearray()
    loca = [0]
    max_points = 0
    max_contours = 0
    x_min = y_min = 10**9
    x_max = y_max = -(10**9)
    glyph_xmin: list[int] = []  # hmtx lsb must match each glyph's xMin

    for contours in all_contours:
        if not contours:
            glyph_xmin.append(0)
            loca.append(len(glyf))
            continue
        flat: list[tuple[int, int]] = []
        ends: list[int] = []
        for contour in contours:
            flat.extend(contour)
            ends.append(len(flat) - 1)
        xs = [p[0] for p in flat]
        ys = [p[1] for p in flat]
        gx0, gy0, gx1, gy1 = min(xs), min(ys), max(xs), max(ys)
        glyph_xmin.append(gx0)
        x_min, y_min = min(x_min, gx0), min(y_min, gy0)
        x_max, y_max = max(x_max, gx1), max(y_max, gy1)
        max_points = max(max_points, len(flat))
        max_contours = max(max_contours, len(contours))

        data = bytearray()
        data += struct.pack(">hhhhh", len(contours), gx0, gy0, gx1, gy1)
        for end in ends:
            data += struct.pack(">H", end)
        data += struct.pack(">H", 0)  # no instructions
        data += bytes([0x01]) * len(flat)  # on-curve, 16-bit deltas
        px = 0
        for x, _ in flat:
            data += struct.pack(">h", x - px)
            px = x
        py = 0
        for _, y in flat:
            data += struct.pack(">h", y - py)
            py = y
        glyf += _pad4(bytes(data))
        loca.append(len(glyf))

    # hmtx: monospace advance; lsb equals the glyph's own xMin so FreeType,
    # CoreText and DirectWrite all place the outline on the shared 5-pixel grid.
    hmtx = bytearray()
    num_hmetrics = num_glyphs
    lsbs = list(glyph_xmin)
    for gid in range(num_glyphs):
        hmtx += struct.pack(">Hh", ADVANCE, lsbs[gid])

    # loca (long format: uint32 offsets)
    loca_bytes = b"".join(struct.pack(">I", off) for off in loca)

    # cmap format 4: ASCII 32..126 plus a Private Use Area alias range
    # U+EA00..U+EA5E mapped to the same Sanguine glyphs. The PUA aliases let a
    # terminal font fallback (e.g. Ghostty via fontconfig) render agent-only
    # text in Sanguine while the user's typed ASCII stays in their terminal font.
    end_codes = [LAST_CODE]
    start_codes = [FIRST_CODE]
    id_deltas = [(1 - FIRST_CODE) & 0xFFFF]
    id_range_offsets = [0]
    for si in range(len(STYLE_NAMES)):
        seg_start = PUA_BASE + si * PUA_STRIDE
        seg_end = seg_start + PUA_STRIDE - 1
        gid_start = style_gid_start[si]
        start_codes.append(seg_start)
        end_codes.append(seg_end)
        id_deltas.append((gid_start - seg_start) & 0xFFFF)
        id_range_offsets.append(0)
    end_codes.append(0xFFFF)
    start_codes.append(0xFFFF)
    id_deltas.append(1)
    id_range_offsets.append(0)
    seg_count = len(end_codes)
    es = seg_count.bit_length() - 1
    search_range = (1 << es) * 2
    entry_selector = es
    range_shift = seg_count * 2 - search_range
    sub = struct.pack(">HHHHHHH", 4, 16 + 8 * seg_count, 0, seg_count * 2, search_range, entry_selector, range_shift)
    sub += b"".join(struct.pack(">H", e) for e in end_codes)
    sub += struct.pack(">H", 0)
    sub += b"".join(struct.pack(">H", s) for s in start_codes)
    sub += b"".join(struct.pack(">H", d) for d in id_deltas)
    sub += b"".join(struct.pack(">H", o) for o in id_range_offsets)
    cmap = struct.pack(">HH", 0, 1) + struct.pack(">HHI", 3, 1, 12) + sub

    # head
    flags = 0x000B  # baseline at y=0, lsb at x=0, integer ppem
    head = struct.pack(
        ">IIIIHHQQhhhhHHhhh",
        0x00010000, 0x00010000, 0, 0x5F0F3CF5, flags, UPM,
        CREATED, CREATED,
        x_min, y_min, x_max, y_max,
        0, 8, 2, 1, 0,
    )
    assert len(head) == 54

    # hhea
    hhea = struct.pack(
        ">IhhhH" + "h" * 11 + "H",
        0x00010000,
        ASCENT, -DESCENT, LINE_GAP,
        ADVANCE,
        min(lsbs),  # minLeftSideBearing
        ADVANCE - x_max,  # minRightSideBearing (widest glyph ends at x_max)
        x_max,  # xMaxExtent
        1, 0, 0,  # caret slope rise/run/offset
        0, 0, 0, 0,  # reserved
        0,  # metricDataFormat
        num_hmetrics,
    )
    assert len(hhea) == 36

    # maxp
    maxp = struct.pack(
        ">I" + "H" * 14,
        0x00010000,
        num_glyphs, max_points, max_contours,
        0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0,
    )
    assert len(maxp) == 32

    # OS/2 (version 4)
    os2 = bytearray()
    os2 += struct.pack(">H", 4)             # version
    os2 += struct.pack(">h", ADVANCE)       # xAvgCharWidth
    os2 += struct.pack(">HH", 400, 5)       # usWeightClass, usWidthClass
    os2 += struct.pack(">H", 0)             # fsType
    os2 += struct.pack(">hhhhhhhhhhh", 650, 600, 0, 75, 650, 600, 0, 350, 50, 300, 0)
    os2 += bytes([2, 0, 5, 9, 0, 0, 0, 0, 0, 0])  # PANOSE
    os2 += struct.pack(">IIII", 1, 0, 0, 0)  # ulUnicodeRange1..4 (Basic Latin)
    os2 += VENDOR.encode("ascii")
    os2 += struct.pack(">H", 0x0040)        # fsSelection: REGULAR
    os2 += struct.pack(">HH", FIRST_CODE, LAST_CODE)
    os2 += struct.pack(">hhh", ASCENT, -DESCENT, LINE_GAP)
    os2 += struct.pack(">HH", ASCENT, DESCENT)  # usWinAscent, usWinDescent
    os2 += struct.pack(">II", 1, 0)         # ulCodePageRange1..2 (Latin 1)
    os2 += struct.pack(">hh", X_HEIGHT, ASCENT)  # sxHeight, sCapHeight
    os2 += struct.pack(">HHH", 0, 32, 0)    # usDefaultChar, usBreakChar, usMaxContext
    assert len(os2) == 96, len(os2)

    # post (format 3.0: no glyph names)
    post = struct.pack(">IihhIIIII", 0x00030000, 0, -100, 50, 1, 0, 0, 0, 0)

    name = _pack_name_strings()

    tables = {
        b"OS/2": bytes(os2),
        b"cmap": cmap,
        b"glyf": bytes(glyf),
        b"head": head,
        b"hhea": hhea,
        b"hmtx": bytes(hmtx),
        b"loca": loca_bytes,
        b"maxp": maxp,
        b"name": name,
        b"post": post,
    }

    tags = sorted(tables)
    num_tables = len(tags)
    entry_selector = num_tables.bit_length() - 1
    search_range = (1 << entry_selector) * 16
    range_shift = num_tables * 16 - search_range

    def assemble(head_bytes: bytes) -> tuple[bytes, int]:
        tabs = dict(tables)
        tabs[b"head"] = head_bytes
        offset = 12 + 16 * num_tables
        directory = bytearray(struct.pack(">IHHHH", 0x00010000, num_tables, search_range, entry_selector, range_shift))
        body = bytearray()
        head_file_offset = -1
        for tag in tags:
            data = tabs[tag]
            directory += struct.pack(">4sIII", tag, _table_checksum(data), offset, len(data))
            if tag == b"head":
                head_file_offset = offset
            padded = _pad4(data)
            body += padded
            offset += len(padded)
        return bytes(directory + body), head_file_offset

    font, head_off = assemble(head)
    total = _table_checksum(font)  # head.checkSumAdjustment is 0 here
    adjustment = (0xB1B0AFBA - total) & 0xFFFFFFFF
    font = bytearray(font)
    font[head_off + 8:head_off + 12] = struct.pack(">I", adjustment)
    font = bytes(font)

    info = {
        "numGlyphs": num_glyphs,
        "maxPoints": max_points,
        "maxContours": max_contours,
        "bbox": (x_min, y_min, x_max, y_max),
        "bytes": len(font),
    }
    return font, info


# ── BDF writer ───────────────────────────────────────────────────────────
def build_bdf(table: dict[int, list[str]]) -> str:
    lines: list[str] = []
    lines += [
        "STARTFONT 2.1",
        "COMMENT Sanguine - Sanguine display typeface (5x8 master, 5x7 caps)",
        "FONT -Sanguine-Regular-Medium-R-Normal--8-80-75-75-C-60-ISO10646-1",
        "SIZE 8 75 75",
        "FONTBOUNDINGBOX 5 8 0 -1",
        "STARTPROPERTIES 6",
        "FONT_ASCENT 7",
        "FONT_DESCENT 1",
        "DEFAULT_CHAR 32",
        "COPYRIGHT \"Copyright (c) 2026 RadSim Blood project\"",
        "FAMILY_NAME \"Sanguine\"",
        "WEIGHT_NAME \"Medium\"",
        "ENDPROPERTIES",
        f"CHARS {LAST_CODE - FIRST_CODE + 1}",
    ]
    for code in range(FIRST_CODE, LAST_CODE + 1):
        rows = table[code]
        lines += [
            f"STARTCHAR U+{code:04X}",
            f"ENCODING {code}",
            "SWIDTH 720 0",
            "DWIDTH 6 0",
            "BBX 5 8 0 -1",
            "BITMAP",
        ]
        for row in rows:
            bits = 0
            for c, ch in enumerate(row):
                if ch == "#":
                    bits |= 1 << (7 - c)
            lines.append(f"{bits:02X}")
        lines.append("ENDCHAR")
    lines.append("ENDFONT")
    return "\n".join(lines) + "\n"


# ── PSF2 writer (Linux console) ──────────────────────────────────────────
def build_psf(table: dict[int, list[str]]) -> bytes:
    glyph_count = 256
    charsize = ROWS  # 8 rows x 1 byte
    header = struct.pack(
        "<4sIIIIIII",
        bytes([0x72, 0xB5, 0x4A, 0x86]),  # PSF2 magic
        0,  # version
        32,  # header size
        0,  # flags (no unicode table)
        glyph_count,
        charsize,
        ROWS,
        8,  # width
    )
    assert len(header) == 32
    body = bytearray()
    for code in range(glyph_count):
        rows = table.get(code)
        for r in range(ROWS):
            byte = 0
            if rows is not None:
                for c, ch in enumerate(rows[r]):
                    if ch == "#":
                        byte |= 1 << (6 - c)  # glyph sits in columns 1..5
            body.append(byte)
    return header + bytes(body)


# ── Braille / block previews (mirrors blood/app/font.blood) ──────────────
BRAILLE_BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))


def braille_row(rows: list[str], top: int) -> str:
    out = []
    for cell_col in range(3):
        bits = 0
        for dr in range(4):
            for dc in range(2):
                col = cell_col * 2 + dc
                if col < COLS and rows[top + dr][col] == "#":
                    bits |= BRAILLE_BITS[dr][dc]
        out.append(chr(0x2800 + bits))
    return "".join(out)


def render_braille(text: str, table: dict[int, list[str]]) -> str:
    top_row = "".join(braille_row(table[ord(ch)], 0) for ch in text)
    bot_row = "".join(braille_row(table[ord(ch)], 4) for ch in text)
    return top_row + "\n" + bot_row


def render_block(text: str, table: dict[int, list[str]]) -> str:
    out = []
    for r in range(ROWS):
        out.append(" ".join("".join("█" if ch == "#" else " " for ch in table[ord(ch)][r]) for ch in text))
    return "\n".join(out)


def build_preview_text(table: dict[int, list[str]]) -> str:
    def alpha_range(a: str, b: str) -> str:
        return "".join(chr(c) for c in range(ord(a), ord(b) + 1))

    up1, up2 = "ABCDEFGHIJKLM", "NOPQRSTUVWXYZ"
    lo1, lo2 = "abcdefghijklm", "nopqrstuvwxyz"
    digits = "0123456789"
    punct1 = "!\"#$%&'()*+,-./:;<=>?@"
    punct2 = "[\\]^_`{|}~"
    out: list[str] = []
    out.append("SANGUINE — custom RadSim agent display typeface (5x8 master, 95 glyphs, printable ASCII)")
    out.append("Sanguine Blood Wraith palette: crimson #e11d48 · ember #ff5a3c · plasma #fff1f2")
    out.append("")
    out.append("══ BLOCK WORDMARK (8 rows) ═══════════════════════════════════════════════════")
    out.append(render_block("RADSIM", table))
    out.append("")
    out.append("══ BRAILLE WORDMARK (2 rows, 3 cells/glyph) ═══════════════════════════════════")
    out.append(render_braille("RADSIM BLOOD", table))
    out.append("")
    out.append("══ BRAILLE SAMPLE ═════════════════════════════════════════════════════════════")
    out.append(render_braille("BLOOD REMEMBERS. BLOOD LEARNS. 0123456789", table))
    out.append("")
    out.append("══ RADSIM BLOOD (BLOCK) ═══════════════════════════════════════════════════════")
    out.append(render_block("RADSIM BLOOD", table))
    out.append("")
    out.append("══ RAW MASTER SPECIMEN (8 px per glyph) ═══════════════════════════════════════")
    def spaced(chars: str) -> list[str]:
        return [" ".join(table[ord(ch)][r] for ch in chars) for r in range(ROWS)]

    out.append("uppercase A-M:")
    out += spaced(up1)
    out.append("uppercase N-Z:")
    out += spaced(up2)
    out.append("lowercase a-m:")
    out += spaced(lo1)
    out.append("lowercase n-z:")
    out += spaced(lo2)
    out.append("digits 0-9:")
    out += spaced(digits)
    out.append("punctuation !\"#$%&'()*+,-./:;<=>?@:")
    out += spaced(punct1)
    out.append("punctuation [\\]^_`{|}~ :")
    out += spaced(punct2)
    out.append("")
    out.append("Sanguine.ttf · Sanguine.woff2 · Sanguine.bdf · Sanguine.psf")
    return "\n".join(out) + "\n"


# ── TTF specimen PNG (Pillow, optional) ──────────────────────────────────
def render_preview_png(ttf_path: Path, png_path: Path) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception as exc:  # Pillow not installed
        print(f"[preview.png] skipped ({exc}); install Pillow to regenerate", file=sys.stderr)
        return False

    W, H = 1600, 1000
    BG = (8, 2, 3)
    CRIMSON = (225, 29, 72)
    EMBER = (255, 90, 60)
    PLASMA = (255, 241, 242)
    ROSE = (253, 164, 175)
    MUTED = (120, 32, 54)
    DIM = (86, 24, 42)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # backdrop: faint radial glow + top sheen
    for y in range(0, 260):
        t = 1.0 - y / 260.0
        draw.line([(0, y), (W, y)], fill=(int(8 + 26 * t), int(2 + 3 * t), int(3 + 8 * t)))

    f_hero = ImageFont.truetype(str(ttf_path), 152)
    f_h2 = ImageFont.truetype(str(ttf_path), 52)
    f_h3 = ImageFont.truetype(str(ttf_path), 38)
    try:
        f_mono = ImageFont.load_default(size=21)
        f_mono_sm = ImageFont.load_default(size=16)
    except TypeError:  # older Pillow
        f_mono = ImageFont.load_default()
        f_mono_sm = f_mono

    def lerp(a, b, t):
        return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))

    def gradient_text(xy, text, font, c0=CRIMSON, c1=EMBER):
        bbox = draw.textbbox(xy, text, font=font)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).text(xy, text, font=font, fill=255)
        grad = Image.new("RGB", (W, H), BG)
        gd = ImageDraw.Draw(grad)
        x0, x1 = bbox[0], max(bbox[2], bbox[0] + 1)
        for x in range(x0, x1 + 1):
            gd.line([(x, bbox[1]), (x, bbox[3])], fill=lerp(c0, c1, (x - x0) / max(1, x1 - x0)))
        img.paste(grad, (0, 0), mask)
        return bbox

    # Top rail
    draw.rectangle([(70, 44), (W - 70, 45)], fill=MUTED)
    draw.text((70, 60), "SANGUINE DISPLAY TYPEFACE  //  CUSTOM RADSIM AGENT FACE  //  5x8 GRID  //  95 GLYPHS", font=f_mono, fill=ROSE)
    draw.text((W - 70, 60), "v1.000", font=f_mono, fill=CRIMSON, anchor="ra")

    # Hero wordmark rendered from the actual TTF
    gradient_text((66, 104), "SANGUINE", f_hero, CRIMSON, EMBER)
    draw.text((74, 286), "Sanguine Regular  ·  custom RadSim agent display typeface  ·  UPM 1000  ·  advance 720", font=f_mono, fill=ROSE)

    # Divider with hanging drips
    y = 338
    draw.rectangle([(70, y), (W - 70, y + 1)], fill=CRIMSON)
    for dx, dh in ((120, 26), (430, 14), (760, 34), (1120, 18), (1470, 24)):
        draw.rectangle([(dx, y), (dx + 3, y + dh)], fill=CRIMSON if dh > 20 else MUTED)

    # Uppercase
    draw.text((70, 392), "UPPERCASE  A-Z", font=f_mono, fill=CRIMSON)
    draw.text((70, 418), "ABCDEFGHIJKLM", font=f_h3, fill=PLASMA)
    draw.text((70, 464), "NOPQRSTUVWXYZ", font=f_h3, fill=PLASMA)

    # Lowercase
    draw.text((880, 392), "LOWERCASE  a-z", font=f_mono, fill=CRIMSON)
    draw.text((880, 418), "abcdefghijklm", font=f_h3, fill=ROSE)
    draw.text((880, 464), "nopqrstuvwxyz", font=f_h3, fill=ROSE)

    # Numerals + punctuation
    draw.text((70, 534), "NUMERALS  0-9", font=f_mono, fill=CRIMSON)
    draw.text((70, 560), "0123456789", font=f_h2, fill=EMBER)
    draw.text((880, 534), "PUNCTUATION", font=f_mono, fill=CRIMSON)
    draw.text((880, 566), "!\"#$%&'()*+,-./:;<=>?@", font=f_h3, fill=PLASMA)
    draw.text((880, 610), "[\\]^_`{|}~", font=f_h3, fill=PLASMA)

    # Specimen lines
    draw.text((70, 664), "SPECIMEN", font=f_mono, fill=CRIMSON)
    draw.text((70, 690), "blood remembers. blood learns.", font=f_h3, fill=PLASMA)
    draw.text((70, 736), "radsim> invoke sanguine agent", font=f_h3, fill=PLASMA)
    draw.text((70, 782), "SANGUINE WRAITH // RADSIM BLOOD // 800-555-0199", font=f_h3, fill=EMBER)

    # Palette strip
    draw.rectangle([(70, 858), (W - 70, 859)], fill=MUTED)
    swatches = [
        ("CRIMSON", "#e11d48", CRIMSON),
        ("EMBER", "#ff5a3c", EMBER),
        ("PLASMA", "#fff1f2", PLASMA),
        ("CLOT", "#3f0d16", (63, 13, 22)),
    ]
    x = 70
    for name, hexv, col in swatches:
        draw.rectangle([(x, 884), (x + 44, 928)], fill=col, outline=MUTED)
        draw.text((x + 58, 884), name, font=f_mono, fill=PLASMA)
        draw.text((x + 58, 908), hexv, font=f_mono_sm, fill=ROSE)
        x += 240
    draw.text((W - 70, 884), "Sanguine.ttf · .woff2 · .bdf", font=f_mono, fill=ROSE, anchor="ra")
    draw.text((W - 70, 910), "built by design/fonts/build_font.py", font=f_mono_sm, fill=MUTED, anchor="ra")

    img.save(png_path, "PNG", optimize=True)
    print(f"[preview.png] wrote {png_path}")
    return True


# ── Blood table emitter ──────────────────────────────────────────────────
def emit_blood_glyphs(table: dict[int, list[str]]) -> str:
    lines = ["const GLYPHS: [str; 95] = ["]
    for code in range(FIRST_CODE, LAST_CODE + 1):
        packed = "/".join(table[code])
        packed_escaped = packed.replace("\\", "\\\\").replace('"', '\\"')
        ch = chr(code)
        label = "space" if ch == " " else ch
        lines.append(f'    "{packed_escaped}", // {code} {label!r}')
    lines.append("]")
    return "\n".join(lines)


# ── Main ─────────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    default_out = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="Build the Sanguine display typeface")
    ap.add_argument("--out", type=Path, default=default_out, help="output directory (default: script directory)")
    ap.add_argument("--print-blood-glyphs", action="store_true", help="print the Blood [str; 95] table and exit")
    ap.add_argument("--no-png", action="store_true", help="skip preview.png regeneration")
    ap.add_argument("--no-woff2", action="store_true", help="skip woff2 conversion")
    args = ap.parse_args(argv)

    table = glyph_table()
    assert len(table) == LAST_CODE - FIRST_CODE + 1

    if args.print_blood_glyphs:
        sys.stdout.write(emit_blood_glyphs(table) + "\n")
        return 0

    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)

    ttf, info = build_ttf(table)
    ttf_path = out / "Sanguine.ttf"
    ttf_path.write_bytes(ttf)
    print(f"[ttf] {ttf_path} ({info['bytes']} bytes, {info['numGlyphs']} glyphs, maxPoints={info['maxPoints']}, bbox={info['bbox']})")

    bdf_path = out / "Sanguine.bdf"
    bdf_path.write_text(build_bdf(table), encoding="utf-8")
    print(f"[bdf] {bdf_path} ({bdf_path.stat().st_size} bytes)")

    psf_path = out / "Sanguine.psf"
    psf_path.write_bytes(build_psf(table))
    print(f"[psf] {psf_path} ({psf_path.stat().st_size} bytes)")

    preview_txt = out / "preview.txt"
    preview_txt.write_text(build_preview_text(table), encoding="utf-8")
    print(f"[preview.txt] {preview_txt} ({preview_txt.stat().st_size} bytes)")

    if not args.no_woff2:
        woff2 = shutil.which("woff2_compress")
        if woff2:
            res = subprocess.run([woff2, str(ttf_path)], cwd=str(out), capture_output=True, text=True)
            produced = out / "Sanguine.woff2"
            if res.returncode == 0 and produced.exists():
                print(f"[woff2] {produced} ({produced.stat().st_size} bytes)")
            else:
                print(f"[woff2] woff2_compress failed: {res.stderr.strip()}", file=sys.stderr)
        else:
            print("[woff2] woff2_compress not found; skipped", file=sys.stderr)

    if not args.no_png:
        render_preview_png(ttf_path, out / "preview.png")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
