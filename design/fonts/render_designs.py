#!/usr/bin/env python3
"""Render Sanguine / RadSim Blood design renders with Pillow.

Usage: uv run --with pillow python design/fonts/render_designs.py
Writes PNGs under design/renders/.
"""
from __future__ import annotations
import math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "design" / "fonts"
OUT = ROOT / "design" / "renders"
OUT.mkdir(parents=True, exist_ok=True)

SANG = str(FONTS / "Sanguine.ttf")
MONO = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf"
MONO_B = "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Bold.ttf"
if not os.path.exists(MONO):
    MONO = "/usr/share/fonts/liberation/LiberationMono-Regular.ttf"
if not os.path.exists(MONO_B):
    MONO_B = "/usr/share/fonts/liberation/LiberationMono-Bold.ttf"

BG = (7, 2, 4)
PANEL = (16, 5, 9)
CRIMSON = (225, 29, 72)
EMBER = (255, 90, 60)
PLASMA = (255, 241, 242)
ROSE = (254, 205, 211)
ROSE_DIM = (253, 164, 175)
MUTED = (127, 29, 29)
CLOT = (63, 13, 22)
DIM = (120, 70, 80)

S = 2  # supersampling


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def fnt(path, size):
    return ImageFont.truetype(path, int(size * S))


def canvas(w, h, glow1=(0.12, 0.05), glow2=(0.88, 0.95)):
    img = Image.new("RGB", (w * S, h * S), BG)
    # radial glows
    for (gx, gy), col, rad, alpha in (
        (glow1, (120, 12, 36), 0.55, 130),
        (glow2, (220, 55, 38), 0.42, 70),
    ):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        cx, cy = gx * w * S, gy * h * S
        r = rad * max(w, h) * S
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col + (alpha,))
        layer = layer.filter(ImageFilter.GaussianBlur(r * 0.45))
        img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    # subtle grid dots
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    step = 36 * S
    for y in range(0, h * S, step):
        for x in range(0, w * S, step):
            od.point((x, y), fill=(255, 180, 190, 18))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return img


def gradient_mask_text(img, text, font, x, y, c0, c1, glow=None, anchor="la", grad_vertical=False, glow_radius=18, glow_alpha=110):
    """Draw text filled with a linear gradient, with optional soft glow. Coordinates in final px."""
    W, H = img.size
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.text((x * S, y * S), text, font=font, fill=255, anchor=anchor)
    bbox = mask.getbbox()
    if bbox is None:
        return
    grad = Image.new("RGB", (W, H), c0)
    gd = ImageDraw.Draw(grad)
    x0, y0, x1, y1 = bbox
    if grad_vertical:
        for yy in range(y0, y1 + 1):
            t = (yy - y0) / max(1, y1 - y0)
            gd.line([(x0, yy), (x1, yy)], fill=lerp(c0, c1, t))
    else:
        for xx in range(x0, x1 + 1):
            t = (xx - x0) / max(1, x1 - x0)
            gd.line([(xx, y0), (xx, y1)], fill=lerp(c0, c1, t))
    img.paste(grad, (0, 0), mask)
    if glow:
        gm = mask.filter(ImageFilter.GaussianBlur(glow_radius * S))
        gl = Image.new("RGB", (W, H), glow)
        gm2 = gm.point(lambda v: int(v * glow_alpha / 255))
        img.paste(Image.blend(img, gl, 0.75), (0, 0), gm2)
        img.paste(grad, (0, 0), mask)


def text(img, xy, s, font, fill, anchor="la"):
    d = ImageDraw.Draw(img)
    d.text((xy[0] * S, xy[1] * S), s, font=font, fill=fill, anchor=anchor)


def rounded(img, box, radius, fill=None, outline=None, width=1):
    d = ImageDraw.Draw(img)
    b = [v * S for v in box]
    d.rounded_rectangle(b, radius=radius * S, fill=fill, outline=outline, width=width * S)


def line(img, pts, fill, width=1):
    d = ImageDraw.Draw(img)
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=max(1, int(width * S)))


def drips(img, x0, x1, y, seed=0, count=7):
    """Thin crimson hairline with hanging blood drips."""
    line(img, [(x0, y), (x1, y)], MUTED, 1)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    span = x1 - x0
    for i in range(count):
        t = (i + 0.37 + 0.11 * math.sin(seed + i * 2.3)) / count
        x = x0 + span * t
        h = 8 + (i * 37 + seed * 13) % 30
        w = 2 + (i % 2)
        d.rounded_rectangle((x * S, y * S, (x + w) * S, (y + h) * S), radius=w * S, fill=CRIMSON + (210,))
        d.ellipse(((x - 1.5) * S, (y + h - 2) * S, (x + w + 1.5) * S, (y + h + 3) * S), fill=EMBER + (210,))
    layer = layer.filter(ImageFilter.GaussianBlur(0.6 * S))
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"))


def save(img, name):
    out = img.resize((img.width // S, img.height // S), Image.LANCZOS)
    path = OUT / name
    out.save(path, "PNG", optimize=True)
    print("wrote", path, out.size)


# ── 1. Specimen ───────────────────────────────────────────────────────────
def render_specimen():
    W, H = 1800, 1240
    img = canvas(W, H)
    f_eye = fnt(MONO_B, 15)
    f_label = fnt(MONO_B, 14)
    f_mono = fnt(MONO, 16)
    f_mono_sm = fnt(MONO, 13)
    f_hero = fnt(SANG, 188)
    f_h1 = fnt(SANG, 58)
    f_h2 = fnt(SANG, 46)
    f_h3 = fnt(SANG, 34)
    f_tag = fnt(MONO, 17)

    rounded(img, (48, 40, W - 48, H - 40), 24, fill=(9, 3, 5), outline=(70, 14, 24), width=1)
    line(img, [(78, 76), (W - 78, 76)], MUTED, 1)
    text(img, (78, 88), "SANGUINE  //  CUSTOM RADSIM AGENT TYPEFACE", f_eye, ROSE_DIM)
    text(img, (W - 78, 88), "5×8 MASTER  ·  95 GLYPHS  ·  v1.0", f_mono_sm, CRIMSON, anchor="ra")

    gradient_mask_text(img, "SANGUINE", f_hero, 70, 118, CRIMSON, EMBER, glow=CRIMSON, glow_radius=14, glow_alpha=90)
    text(img, (82, 330), "SANGVINE  /  RADSIM BLOOD  /  AGENT VOICE DISPLAY FACE", f_tag, ROSE)
    text(img, (82, 360), "Sanguine Regular  ·  display / branding / headers  ·  UPM 1000  ·  advance 720  ·  monospace", f_mono, DIM)

    drips(img, 78, W - 78, 404, seed=3, count=11)

    # columns
    text(img, (82, 452), "UPPERCASE  A–Z", f_label, CRIMSON)
    text(img, (82, 476), "ABCDEFGHIJKLM", f_h2, PLASMA)
    text(img, (82, 530), "NOPQRSTUVWXYZ", f_h2, PLASMA)

    text(img, (940, 452), "LOWERCASE  a–z", f_label, CRIMSON)
    text(img, (940, 476), "abcdefghijklm", f_h2, ROSE)
    text(img, (940, 530), "nopqrstuvwxyz", f_h2, ROSE)

    text(img, (82, 610), "NUMERALS  0–9", f_label, CRIMSON)
    text(img, (82, 634), "0123456789", f_h2, EMBER)

    text(img, (940, 610), "PUNCTUATION", f_label, CRIMSON)
    text(img, (940, 634), "!\"#$%&'()*+,-./:;<=>?@", f_h3, PLASMA)
    text(img, (940, 680), "[\\]^_`{|}~", f_h3, PLASMA)

    text(img, (82, 752), "SPECIMEN", f_label, CRIMSON)
    text(img, (82, 776), "blood remembers. blood learns.", f_h3, PLASMA)
    text(img, (82, 820), "radsim> invoke sanguine agent", f_h3, PLASMA)
    gradient_mask_text(img, "SANGUINE WRAITH // RADSIM BLOOD", f_h3, 82, 864, EMBER, CRIMSON)

    line(img, [(78, 972), (W - 78, 972)], MUTED, 1)
    swatches = [("CRIMSON", "#e11d48", CRIMSON), ("EMBER", "#ff5a3c", EMBER), ("PLASMA", "#fff1f2", PLASMA), ("ROSE", "#fecdd3", ROSE), ("CLOT", "#3f0d16", CLOT)]
    x = 82
    for name, hx, col in swatches:
        rounded(img, (x, 998, x + 46, 1040), 8, fill=col, outline=(90, 30, 40), width=1)
        text(img, (x + 60, 1000), name, f_label, PLASMA)
        text(img, (x + 60, 1022), hx, f_mono_sm, ROSE_DIM)
        x += 252
    text(img, (W - 78, 1002), "design/fonts/Sanguine.ttf", f_mono, ROSE, anchor="ra")
    text(img, (W - 78, 1028), "Sanguine.woff2  ·  Sanguine.bdf  ·  Sanguine.psf", f_mono_sm, DIM, anchor="ra")
    text(img, (82, 1094), "built by design/fonts/build_font.py  ·  rendered with Pillow", f_mono_sm, DIM)
    text(img, (W - 78, 1094), "SANGUINE // RADSIM BLOOD", f_label, CRIMSON, anchor="ra")
    save(img, "sanguine-specimen.png")


# ── 2. Agent terminal mockup ──────────────────────────────────────────────
def render_terminal():
    W, H = 1800, 1030
    img = canvas(W, H, glow1=(0.15, 0.03), glow2=(0.9, 0.95))
    f_win = fnt(MONO, 14)
    f_mono = fnt(MONO, 18)
    f_mono_b = fnt(MONO_B, 18)
    f_sm = fnt(MONO, 14)
    f_word = fnt(SANG, 86)
    f_tag = fnt(MONO, 17)

    # window
    rounded(img, (46, 42, W - 46, H - 42), 24, fill=(10, 4, 6), outline=(86, 20, 32), width=1)
    rounded(img, (46, 42, W - 46, 94), 24, fill=(20, 7, 11), outline=(86, 20, 32), width=1)
    for i, col in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        ImageDraw.Draw(img).ellipse(((72 + i * 26) * S, 60 * S, (88 + i * 26) * S, 76 * S), fill=col)
    text(img, (W // 2, 60), "RADSIM BLOOD  ·  SANGUINE  ·  openrouter/z-ai/glm-5.3-flash", f_win, DIM, anchor="ma")

    # previous user prompt
    d = ImageDraw.Draw(img)
    text(img, (96, 132), "❯", f_mono_b, CRIMSON)
    text(img, (126, 132), "radsim>", f_mono_b, PLASMA)
    text(img, (236, 132), "memories?", f_mono, PLASMA)

    # custom font wordmark header
    gradient_mask_text(img, "RADSIM", f_word, 96, 190, CRIMSON, EMBER, glow=CRIMSON, glow_radius=10, glow_alpha=70)
    drips(img, 96, 96 + 420, 286, seed=7, count=8)
    text(img, (96, 314), "SANGUINE", fnt(MONO_B, 16), EMBER)
    text(img, (232, 314), "·", fnt(MONO, 16), ROSE_DIM)
    text(img, (256, 314), "openrouter/z-ai/glm-5.3-flash", fnt(MONO, 16), PLASMA)
    text(img, (584, 314), "❯", fnt(MONO_B, 16), EMBER)
    text(img, (610, 314), "sanguine agent", fnt(MONO, 16), ROSE_DIM)

    # tool call rows
    text(img, (96, 382), "❯", f_mono_b, CRIMSON)
    text(img, (126, 382), "memory", f_mono_b, PLASMA)
    text(img, (236, 382), '{"action":"stats"}', f_sm, DIM)
    text(img, (126, 416), "✓", f_mono_b, (74, 222, 128))
    text(img, (156, 416), '{"total_records":9,"semantic_count":9,"merkle_root":"71dd5d0d…"}', f_sm, DIM)

    # assistant answer in rose
    text(img, (96, 470), "BBB currently holds 9 records, all semantic, 4 graph nodes / 1 edge.", f_mono, ROSE)
    text(img, (96, 506), "Merkle root 71dd5d0d….", f_mono, ROSE)
    text(img, (96, 570), "What's stored:", f_mono_b, ROSE)
    for i, ln in enumerate([
        "- You want plain formatting: short and direct, hyphen lists, backticks for code.",
        "- BBB is recalled automatically before tool calls; one cached spawn per turn.",
        "- Sanguine wordmark headers and rose-tinted agent output distinguish RadSim's voice.",
        "- The custom Sanguine typeface ships as TTF / WOFF2 / BDF / PSF + native Blood renderer.",
    ]):
        text(img, (96, 606 + i * 34), ln, f_sm, ROSE)

    # usage meter
    y = 760
    text(img, (96, y), "12k tok", f_mono_b, PLASMA)
    text(img, (174, y), "· in 11.6k · out 437", f_sm, DIM)
    text(img, (390, y), "97.2 tok/s", f_mono_b, EMBER)
    rounded(img, (518, y + 8, 760, y + 20), 6, fill=(45, 14, 22))
    for i in range(18):
        c = lerp(CRIMSON, EMBER, i / 17)
        rounded(img, (518 + i * 13, y + 8, 518 + i * 13 + 11, y + 20), 4, fill=c)
    text(img, (778, y), "9%", f_sm, DIM)

    # next prompt
    text(img, (96, 844), "❯", f_mono_b, CRIMSON)
    text(img, (126, 844), "radsim>", f_mono_b, PLASMA)
    rounded(img, (232, 848, 246, 872), 2, fill=ROSE)
    text(img, (W // 2, 918), "blood remembers. blood learns.", f_sm, DIM, anchor="ma")

    # callouts panel right side
    rounded(img, (1040, 190, W - 96, 840), 20, fill=(14, 5, 8), outline=(80, 20, 30), width=1)
    text(img, (1076, 222), "AGENT VOICE  ·  SANGUINE", fnt(MONO_B, 15), CRIMSON)
    gradient_mask_text(img, "RADSIM", fnt(SANG, 110), 1072, 268, CRIMSON, EMBER, glow=CRIMSON, glow_radius=10, glow_alpha=55)
    drips(img, 1076, 1400, 376, seed=11, count=6)
    text(img, (1076, 402), "SANGUINE  ·  openrouter/z-ai/glm-5.3-flash", fnt(MONO_B, 15), EMBER)
    text(img, (1076, 430), "❯ sanguine agent", fnt(MONO, 15), ROSE_DIM)
    text(img, (1076, 482), "user chat", fnt(MONO_B, 15), PLASMA)
    text(img, (1076, 510), "system mono, default colour", fnt(MONO, 15), DIM)
    text(img, (1076, 560), "RadSim output", fnt(MONO_B, 15), ROSE)
    text(img, (1076, 588), "Sanguine wordmark + rose body", fnt(MONO, 15), ROSE_DIM)
    text(img, (1076, 638), "The agent's replies read in the", fnt(MONO, 15), ROSE)
    text(img, (1076, 664), "custom Sanguine display face for", fnt(MONO, 15), ROSE)
    text(img, (1076, 690), "identity and a rose-tinted voice", fnt(MONO, 15), ROSE)
    text(img, (1076, 716), "for body text, clearly apart from", fnt(MONO, 15), ROSE)
    text(img, (1076, 742), "the plain mono the user types.", fnt(MONO, 15), ROSE)
    save(img, "sanguine-agent-terminal.png")


# ── 3. Hero card with Baku Blood Wraith ───────────────────────────────────
def render_hero():
    W, H = 1800, 1080
    img = canvas(W, H, glow1=(0.72, 0.36), glow2=(0.18, 0.85))
    rounded(img, (46, 42, W - 46, H - 42), 28, fill=(9, 3, 5), outline=(80, 18, 28), width=1)

    # blood wraith render on the right, blended with screen
    wraith_path = ROOT / "design" / "baku-blood-wraith.png"
    if wraith_path.exists():
        wimg = Image.open(wraith_path).convert("RGB")
        size = 700 * S
        wimg = wimg.resize((size, size), Image.LANCZOS)
        # mask circular vignette
        m = Image.new("L", (size, size), 0)
        md = ImageDraw.Draw(m)
        md.ellipse((size * 0.04, size * 0.04, size * 0.96, size * 0.96), fill=255)
        m = m.filter(ImageFilter.GaussianBlur(36 * S))
        px, py = int(W * 0.53 * S), int(190 * S)
        base = img.crop((px, py, px + size, py + size))
        screened = ImageChops.screen(base, wimg)
        img.paste(Image.composite(screened, base, m), (px, py))

    f_eye = fnt(MONO_B, 15)
    f_hero = fnt(SANG, 128)
    f_h2 = fnt(SANG, 52)
    f_mono = fnt(MONO, 18)
    f_sm = fnt(MONO, 15)

    text(img, (96, 96), "RADSIM BLOOD  //  SANGUINE", f_eye, ROSE_DIM)
    line(img, [(96, 128), (800, 128)], MUTED, 1)
    gradient_mask_text(img, "RADSIM", fnt(SANG, 118), 90, 160, PLASMA, ROSE, glow=CRIMSON, glow_radius=14, glow_alpha=50)
    gradient_mask_text(img, "SANGUINE", fnt(SANG, 132), 90, 286, CRIMSON, EMBER, glow=CRIMSON, glow_radius=18, glow_alpha=100)
    drips(img, 96, 800, 444, seed=5, count=10)
    text(img, (96, 486), "The RadSim Blood agent typeface", fnt(MONO_B, 24), PLASMA)
    gradient_mask_text(img, "blood remembers.", f_h2, 96, 526, ROSE, ROSE_DIM)
    gradient_mask_text(img, "blood learns.", f_h2, 96, 588, ROSE, ROSE_DIM)
    text(img, (96, 668), "A faceted, droplet-studded display face drawn from scratch as a 5×8", f_sm, ROSE_DIM)
    text(img, (96, 694), "pixel master, then shipped as TrueType, WOFF2, BDF and PSF.", f_sm, ROSE_DIM)
    text(img, (96, 720), "Rendered natively in the terminal with braille / half-block cells", f_sm, ROSE_DIM)
    text(img, (96, 746), "for the custom-font agent wordmark and header.", f_sm, ROSE_DIM)

    x = 96
    for title, sub in [("95 GLYPHS", "printable ASCII"), ("UPM 1000", "monospace 720 adv"), ("4 FORMATS", "TTF · WOFF2 · BDF · PSF")]:
        rounded(img, (x, 820, x + 230, 900), 14, fill=(15, 5, 9), outline=(86, 20, 32), width=1)
        text(img, (x + 18, 836), title, f_eye, EMBER if title == "4 FORMATS" else PLASMA)
        text(img, (x + 18, 864), sub, f_sm, DIM)
        x += 250
    text(img, (W - 96, 900), "DESIGN/FONTS/SANGUINE.TTF", f_eye, CRIMSON, anchor="ra")
    text(img, (96, 984), "SANGUINE WRAITH · Baku/Blender render + Sanguine typography", f_sm, DIM)
    save(img, "sanguine-hero.png")


# ── 4. Lockup card ────────────────────────────────────────────────────────
def render_lockup():
    W, H = 1600, 900
    img = canvas(W, H, glow1=(0.5, 0.35), glow2=(0.5, 0.85))
    rounded(img, (44, 40, W - 44, H - 40), 28, fill=(9, 3, 5), outline=(80, 18, 28), width=1)
    f_eye = fnt(MONO_B, 15)
    f_sm = fnt(MONO, 15)
    text(img, (W // 2, 92), "RADSIM BLOOD PRESENTS", fnt(MONO_B, 17), ROSE_DIM, anchor="ma")
    gradient_mask_text(img, "SANGUINE", fnt(SANG, 210), W // 2, 140, CRIMSON, EMBER, glow=CRIMSON, glow_radius=18, glow_alpha=100, anchor="ma")
    drips(img, 240, W - 240, 470, seed=9, count=12)
    text(img, (W // 2, 508), "THE CUSTOM AGENT DISPLAY TYPEFACE", fnt(MONO_B, 22), PLASMA, anchor="ma")
    text(img, (W // 2, 552), "blood remembers. blood learns.", fnt(SANG, 46), ROSE, anchor="ma")
    text(img, (W // 2, 690), "Sanguine.ttf  ·  Sanguine.woff2  ·  Sanguine.bdf  ·  Sanguine.psf", f_sm, DIM, anchor="ma")
    text(img, (W // 2, 724), "native Blood renderer  ·  agent header wordmark  ·  design/fonts/build_font.py", f_sm, DIM, anchor="ma")
    text(img, (W // 2, 800), "SANGUINE  //  RADSIM BLOOD  //  v1.0", f_eye, CRIMSON, anchor="ma")
    save(img, "sanguine-lockup.png")


# ── 5. Five agent chat font style options ─────────────────────────────────
def render_agent_font_options():
    W, H = 1800, 1540
    img = canvas(W, H, glow1=(0.12, 0.08), glow2=(0.9, 0.92))
    rounded(img, (48, 40, W - 48, H - 40), 24, fill=(9, 3, 5), outline=(80, 18, 28), width=1)
    f_eye = fnt(MONO_B, 15)
    f_sm = fnt(MONO, 14)
    f_label = fnt(MONO_B, 21)
    f_sample = fnt(SANG, 40)
    f_sample_sm = fnt(SANG, 24)

    text(img, (84, 78), "SANGUINE AGENT FONT", f_eye, CRIMSON)
    text(img, (W - 84, 78), "5 STYLES  ·  PUA FALLBACK  ·  /font agent 1-5", f_eye, ROSE_DIM, anchor="ra")
    gradient_mask_text(img, "PICK YOUR AGENT VOICE", fnt(SANG, 74), 80, 104, CRIMSON, EMBER, glow=CRIMSON, glow_radius=10, glow_alpha=60)
    text(img, (84, 206), "Agent chat text maps to Sanguine PUA glyphs — user input stays in your terminal's normal font. /font agent <1-5|off>.", f_sm, ROSE_DIM)
    drips(img, 84, W - 84, 242, seed=4, count=10)

    BASE, STRIDE = 0xE3E4, 95
    def pua(s, i):
        return "".join(chr(BASE + i * STRIDE + ord(c) - 32) if 32 <= ord(c) <= 126 else c for c in s)
    styles = [
        ("1", "CLASSIC", "Sanguine Classic", "The original faceted 5×8 master.", "blood remembers. blood learns.", "BBB holds 9 records, 4 graph nodes."),
        ("2", "BOLD", "Sanguine Bold", "Heavier strokes for stronger contrast.", "blood remembers. blood learns.", "BBB holds 9 records, 4 graph nodes."),
        ("3", "ITALIC", "Sanguine Italic", "Slanted, condensed, fast-looking.", "blood remembers. blood learns.", "BBB holds 9 records, 4 graph nodes."),
        ("4", "BOLD ITALIC", "Sanguine Bold Italic", "Weight + slant — the loudest agent voice.", "blood remembers. blood learns.", "BBB holds 9 records, 4 graph nodes."),
        ("5", "SHADOW", "Sanguine Shadow", "Extruded drop-shadow, blood-embossed 3D.", "blood remembers. blood learns.", "BBB holds 9 records, 4 graph nodes."),
    ]
    y = 286
    card_h = 206
    for i, (num, nm, lbl, desc, s1, s2) in enumerate(styles):
        rounded(img, (84, y, W - 84, y + card_h), 16, fill=(14, 5, 8), outline=(72, 18, 28) if i != 0 else (150, 36, 56), width=1)
        # number badge
        rounded(img, (108, y + 26, 166, y + 84), 14, fill=(30, 8, 14), outline=CRIMSON, width=1)
        text(img, (137, y + 40), num, f_label, EMBER if i == 4 else CRIMSON, anchor="ma")
        text(img, (190, y + 26), nm, f_label, PLASMA)
        text(img, (190, y + 56), lbl, f_sm, ROSE_DIM)
        text(img, (190, y + 80), desc, f_sm, DIM)
        # sample text using the actual PUA glyph block
        gradient_mask_text(img, pua(s1, i), f_sample, 190, y + 104, CRIMSON, EMBER) if i in (1, 3) else text(img, (190, y + 104), pua(s1, i), f_sample, ROSE)
        text(img, (190, y + 154), pua(s2, i), f_sample_sm, PLASMA)
        y += card_h + 16

    text(img, (W // 2, H - 78), "Selected in RadSim with /font agent 1-5  ·  plain system mono: /font agent off  ·  /copy preserves the raw ASCII reply", f_sm, DIM, anchor="ma")
    save(img, "sanguine-agent-font-options.png")


if __name__ == "__main__":
    render_specimen()
    render_terminal()
    render_hero()
    render_lockup()
    render_agent_font_options()
