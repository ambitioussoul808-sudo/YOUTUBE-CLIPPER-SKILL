#!/usr/bin/env python3
"""Render IntentionalEmpire pins to the locked Brand Law (Amendment 1, 2026-12-15).

Gold is structure. Smoke is energy.
  * Ground: vertical gradient Navy #1B355D -> Midnight #0B1129 (58%) -> Void #06070C,
    cobalt bloom behind the hero. Never flat.
  * Double hairline frame: sigil gold 32% at inset 26px, mist 16% at inset 33px.
  * Gold constellations in the corners (never behind type), diamonds as punctuation,
    a gradient divider under the headline.
  * Headline: Cormorant Garamond 500 in ink #F0E8D6, ONE italic accent word in
    champagne gold #E9DCAF (mark it *like this*).
  * Hero: one teal line icon (6px-class stroke, round caps) lit by a teal / violet /
    cobalt smoke aura. Smoke is never type, frames or rules.
  * One CTA: green pill #7DFFB3 with #04160B text (Decode My Map | Run The Recode |
    Log My Evidence | Open The Codex). The handle is the only other green.
  * Footer: monogram in a gold ring + handle in green caps. Labels in DM Sans caps.
  * No numerals on the image, no giant 8, no third font, no em dashes.

Usage:
  python3 render_law_pin.py specs.json --out ./pins [--only NAME]

Spec:
  {"name": "B01-P1", "label": "SELF-SABOTAGE LOOPS",
   "headline": "The mistake isn't the problem. The *loop* is.",
   "icon": "thread", "cta": "Log My Evidence"}     # cta "" = no pill
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_deco_pin as deco  # noqa: E402  (reuses the motif drawings)

FONTS = os.path.join(HERE, "..", "assets", "fonts")
W, H, S = 1000, 1500, 2
HANDLE = "@INTENTIONAL_EMPIRE"
CTAS = {"Decode My Map", "Run The Recode", "Log My Evidence", "Open The Codex"}

NAVY, MIDNIGHT, VOID = (27, 53, 93), (11, 17, 41), (6, 7, 12)
INK, MIST = (240, 232, 214), (169, 179, 199)
GOLD, CHAMP = (216, 185, 106), (233, 220, 175)
TEAL, VIOLET, COBALT = (33, 202, 218), (156, 111, 216), (58, 91, 217)
GREEN, CTA_INK = (125, 255, 179), (4, 22, 11)

# Re-point the motif palette at Brand Law colours (no sapphire, no mint, no ivory).
deco.C.update({"sapphire": MIDNIGHT + (255,), "ivory": INK + (255,), "night": VOID + (255,),
               "mint": TEAL + (255,), "champ": GOLD + (255,), "navy": MIDNIGHT + (255,)})
deco.W, deco.H, deco.S = W, H, S


def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size * S))


_FAMILY = {"Arimo-SemiBold.ttf": "DMSans-SemiBold.ttf", "Arimo-Regular.ttf": "DMSans-Regular.ttf",
           "Fraunces-SemiBold.ttf": "CormorantGaramond-Medium.ttf", "Fraunces-Bold.ttf": "CormorantGaramond-Medium.ttf",
           "Fraunces-Regular.ttf": "CormorantGaramond-Medium.ttf"}
deco.F = lambda name, size: F(_FAMILY.get(name, name), size)  # two families only


def blank(mode="RGBA"):
    return Image.new(mode, (W * S, H * S), 0 if mode == "L" else (0, 0, 0, 0))


def solid(rgb, alpha_mask):
    im = Image.new("RGBA", alpha_mask.size, rgb + (0,))
    im.putalpha(alpha_mask)
    return im


# ---------------------------------------------------------------- ground
def ground(seed, hero_cy):
    w, h = W * S, H * S
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    a, b, c = (np.array(v, float) for v in (NAVY, MIDNIGHT, VOID))
    t1 = np.clip(y / 0.58, 0, 1)[..., None]
    t2 = np.clip((y - 0.58) / 0.42, 0, 1)[..., None]
    col = np.where(y[..., None] < 0.58, a * (1 - t1) + b * t1, b * (1 - t2) + c * t2)
    col = np.broadcast_to(col, (h, w, 3)).copy()
    asp = w / h
    d = np.sqrt(((x - 0.5) * asp) ** 2 + (y - hero_cy / H) ** 2) / 0.42
    g = (np.clip(1 - d, 0, 1) ** 1.8)[..., None] * 0.22  # cobalt bloom rgba(58,91,217,.22)
    col = col * (1 - g) + np.array(COBALT, float) * g
    col += np.random.default_rng(seed).normal(0, 1.6, col.shape)
    return Image.fromarray(np.clip(col, 0, 255).astype("uint8"), "RGB").convert("RGBA")


def smoke(img, cx, cy, r, seed):
    """Teal, violet and cobalt radial smoke behind the hero icon."""
    rng = np.random.default_rng(seed)
    for rgb, amt, sc, dx, dy in ((COBALT, 0.38, 1.25, 0, 30), (VIOLET, 0.27, 0.95, -0.28, -0.12),
                                 (TEAL, 0.24, 0.80, 0.26, 0.10)):
        m = blank("L")
        dd = ImageDraw.Draw(m)
        for _ in range(7):  # lumpy blob so it reads as smoke, not a disc
            ox = cx + (dx + rng.uniform(-0.12, 0.12)) * r
            oy = cy + (dy + rng.uniform(-0.12, 0.12)) * r
            rr = r * sc * rng.uniform(0.45, 0.7)
            dd.ellipse([(ox - rr) * S, (oy - rr * 0.85) * S, (ox + rr) * S, (oy + rr * 0.85) * S], fill=int(255 * amt))
        img.alpha_composite(solid(rgb, m.filter(ImageFilter.GaussianBlur(r * 0.32 * S))))


# ---------------------------------------------------------------- structure (gold)
def frame(d):
    d.rectangle([26 * S, 26 * S, (W - 26) * S, (H - 26) * S], outline=GOLD + (82,), width=S)
    d.rectangle([33 * S, 33 * S, (W - 33) * S, (H - 33) * S], outline=MIST + (41,), width=S)


def diamond(d, x, y, r, fill=GOLD + (255,)):
    d.polygon([(x * S, (y - r) * S), ((x + r) * S, y * S), (x * S, (y + r) * S), ((x - r) * S, y * S)], fill=fill)


def divider(d, cx, y, width=316):
    half = width / 2
    for i in range(int((half - 14) * S)):
        a = int(200 * (i / ((half - 14) * S)))
        d.point(((cx - half) * S + i, y * S), fill=GOLD + (a,))
        d.point(((cx + half) * S - i, y * S), fill=GOLD + (a,))
    diamond(d, cx, y, 4.5)


def constellations(d, seed):
    """12-14 gold nodes across the corners, top-weighted, kept clear of type."""
    rng = np.random.default_rng(seed)
    groups = [((52, 52, 210, 138), 4), ((W - 210, 52, W - 52, 138), 4),
              ((52, H - 128, 190, H - 54), 3), ((W - 190, H - 128, W - 52, H - 54), 3)]
    for (x0, y0, x1, y1), n in groups:
        pts = sorted([(rng.uniform(x0, x1), rng.uniform(y0, y1)) for _ in range(n)])
        d.line([(x * S, y * S) for x, y in pts], fill=GOLD + (46,), width=S)
        for x, y in pts:
            r = rng.choice([1.6, 2.2, 2.8])
            d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=GOLD + (150,))


def tracked(d, x, y, text, font, fill, track, center=True):
    wd = sum(d.textlength(ch, font=font) for ch in text) + track * S * (len(text) - 1)
    if center:
        x = x * S - wd / 2
    else:
        x = x * S
    for ch in text:
        d.text((x, y * S), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + track * S
    return wd / S


# ---------------------------------------------------------------- headline
def tokens(text):
    out = []
    for m in re.finditer(r"\*([^*]+)\*|([^*]+)", text):
        acc = bool(m.group(1))
        for w in (m.group(1) or m.group(2)).split():
            if out and re.fullmatch(r"[.,;:!?)\u2019\u201d]+", w):
                out[-1] = (out[-1][0] + w, out[-1][1])
            else:
                out.append((w, acc))
    return out


def layout_headline(d, toks, maxw, max_lines=4):
    size = 100
    while True:
        fr, fi = F("CormorantGaramond-Medium.ttf", size), F("CormorantGaramond-MediumItalic.ttf", size)
        sp = d.textlength(" ", font=fr)
        lines, cur = [], []
        for t in toks:
            trial = cur + [t]
            wd = sum(d.textlength(w, font=fi if a else fr) for w, a in trial) + sp * (len(trial) - 1)
            if cur and wd > maxw * S:
                lines.append(cur)
                cur = [t]
            else:
                cur = trial
        lines += [cur] if cur else []
        if len(lines) <= max_lines or size <= 64:
            return size, fr, fi, sp, lines
        size -= 4


# ---------------------------------------------------------------- icon pen (teal)
class IconPen(deco.Pen):
    """Motif drawings re-weighted as Brand Law icons: thicker round strokes."""

    def _w(self, w):
        w = w * 2.0 if w >= 1.6 else w * 1.3
        return max(1, int(w * S * max(self.k, 0.75)))


def i_funnel(p):  # the filter
    for k in range(14):
        p.circle(-150 + (k % 7) * 50, -200 + (k // 7) * 34, 6, 0, fill="soft")
    p.line([(-220, -130), (220, -130), (40, 40), (40, 180), (-40, 210), (-40, 40), (-220, -130)], 2.6)
    p.line([(-170, -100), (170, -100)], 1, "soft")
    p.circle(0, 250, 14, 0, fill="gold")
    p.line([(0, 214), (0, 232)], 2)


def i_envelope(p):
    p.rect(-220, -130, 220, 150, 2.6, r=10)
    p.line([(-220, -130), (0, 30), (220, -130)], 2.6)
    p.line([(-220, 150), (-60, -10)], 1.2, "soft")
    p.line([(220, 150), (60, -10)], 1.2, "soft")
    p.circle(0, 30, 22, 2.2)
    p.line([(-8, 30), (8, 30)], 2)


def i_moon(p):
    p.circle(-10, 0, 165, 0, fill="gold")
    p.circle(70, -36, 150, 0, fill=deco.C["night"])  # knock out: a solid crescent
    p.arc(-10, 0, 186, 100, 260, 1, "soft")
    for x, y, r in ((150, -150, 14), (210, -30, 9), (130, 110, 11)):
        p.star(x, y, r)


def i_candle(p):
    p.rect(-60, -20, 60, 220, 2.6, r=8)
    p.line([(0, -20), (0, -60)], 2)
    p.poly(deco.bez((0, -170), (40, -110), (30, -70), (0, -62), 30) + deco.bez((0, -62), (-30, -70), (-40, -110), (0, -170), 30))
    for r in (110, 150):
        p.arc(0, -100, r, 200, 340, 1, "faint")
    p.line([(-140, 220), (140, 220)], 2.2)


def i_scale(p):
    p.line([(0, -200), (0, 190)], 2.8)
    p.line([(-90, 190), (90, 190)], 2.8)
    p.line([(-200, -120), (200, -160)], 2.8)
    p.circle(0, -200, 10, 0, fill="gold")
    for x, y, drop in ((-200, -120, 0), (200, -160, -30)):
        p.line([(x, y), (x - 60, y + 120 + drop)], 1.4)
        p.line([(x, y), (x + 60, y + 120 + drop)], 1.4)
        p.arc(x, y + 120 + drop, 64, 0, 180, 2.6)
    p.line([(-264, 0), (-136, 0)], 2.6)
    p.line([(136, -30), (264, -30)], 2.6)


def i_compass(p):
    p.circle(0, 0, 190, 2.8)
    p.circle(0, 0, 172, 1, "soft")
    for k in range(16):
        a = math.radians(k * 22.5)
        ln = 22 if k % 4 == 0 else 10
        p.line([((172 - ln) * math.cos(a), (172 - ln) * math.sin(a)), (172 * math.cos(a), 172 * math.sin(a))], 1.6)
    p.poly([(0, -140), (26, 0), (0, 18), (-26, 0)])
    p.outline([(0, 140), (26, 0), (0, -18), (-26, 0)], 2)
    p.circle(0, 0, 8, 0, fill=deco.C["night"])


def i_pulse(p):
    p.line([(-250, 40), (-140, 40), (-110, -40), (-80, 120), (-50, -150), (-20, 100), (10, 20), (40, 40)]
           + deco.bez((40, 40), (110, 40), (150, 0), (250, 10), 40), 2.8)
    p.line(deco.bez((-250, 130), (-100, 110), (100, 150), (250, 120), 50), 1.2, "soft")
    p.line(deco.bez((-250, 180), (-100, 160), (100, 200), (250, 170), 50), 1, "faint")
    p.circle(250, 10, 8, 0, fill="gold")


ICONS = dict(deco.MOTIFS)
ICONS.update({k[2:]: v for k, v in globals().items() if k.startswith("i_")})


# ---------------------------------------------------------------- compose
def render(spec, out_dir, seed=7):
    label = spec.get("label", "").upper()
    toks = tokens(spec["headline"])
    probe = ImageDraw.Draw(blank())
    size, fr, fi, sp, lines = layout_headline(probe, toks, W - 2 * 96)
    lh = int(size * 1.12 * S)
    head_top = 178
    head_bot = head_top + len(lines) * lh / S
    div_y = head_bot + 30
    cta = spec.get("cta", "")
    hero_top, hero_bot = div_y + 40, (1168 if cta else 1268)
    hero_cy = (hero_top + hero_bot) / 2

    img = ground(seed, hero_cy)
    smoke(img, W / 2, hero_cy, min(330, (hero_bot - hero_top) * 0.62), seed)

    gold = blank()
    g = ImageDraw.Draw(gold)
    frame(g)
    constellations(g, seed)

    # label tier: DM Sans caps, sigil gold, flanked by diamonds
    lf = F("DMSans-SemiBold.ttf", 19)
    lw = tracked(g, W / 2, 98, label, lf, GOLD + (255,), 19 * 0.32)
    diamond(g, W / 2 - lw / 2 - 22, 109, 4.5)
    diamond(g, W / 2 + lw / 2 + 22, 109, 4.5)

    # headline
    txt = blank()
    t = ImageDraw.Draw(txt)
    y = head_top * S
    for ln in lines:
        lw2 = sum(t.textlength(w, font=fi if a else fr) for w, a in ln) + sp * (len(ln) - 1)
        x = (W * S - lw2) / 2
        for w, a in ln:
            t.text((x, y), w, font=fi if a else fr, fill=(CHAMP if a else INK) + (255,))
            x += t.textlength(w, font=fi if a else fr) + sp
        y += lh
    divider(g, W / 2, div_y)

    # hero icon: teal line drawing with a soft teal glow
    k = min(1.18, (hero_bot - hero_top - 30) / 500, (W - 200) / 560)
    imask, icol = blank("L"), blank()
    ICONS[spec["icon"]](IconPen(imask, icol, W / 2, hero_cy, k))
    img.alpha_composite(icol)
    img.alpha_composite(solid(TEAL, imask.filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: int(v * 0.6))))
    img.alpha_composite(solid(TEAL, imask))

    # CTA pill (the brightest green on the image)
    over = blank()
    o = ImageDraw.Draw(over)
    if cta:
        cf = F("DMSans-Bold.ttf", 31)
        cw = o.textlength(cta, font=cf) / S + 31 * 0.04 * len(cta)
        pw, ph, py = cw + 104, 74, 1206
        box = [(W / 2 - pw / 2) * S, py * S, (W / 2 + pw / 2) * S, (py + ph) * S]
        glow = blank("L")
        ImageDraw.Draw(glow).rounded_rectangle(box, radius=ph * S, fill=150)
        img.alpha_composite(solid(GREEN, glow.filter(ImageFilter.GaussianBlur(14 * S))))
        o.rounded_rectangle(box, radius=ph * S, fill=GREEN + (255,), outline=GREEN + (230,), width=S)
        tracked(o, W / 2, py + 18, cta, cf, CTA_INK + (255,), 31 * 0.04)

    # footer: monogram in a gold ring + handle in green caps
    hf = F("DMSans-SemiBold.ttf", 18)
    hw = sum(o.textlength(ch, font=hf) for ch in HANDLE) / S + 18 * 0.2 * (len(HANDLE) - 1)
    fy = 1330 if cta else 1340
    gx = W / 2 - (hw + 64) / 2
    g.ellipse([gx * S, fy * S, (gx + 46) * S, (fy + 46) * S], outline=GOLD + (230,), width=int(1.6 * S))
    g.text(((gx + 23) * S, (fy + 22) * S), "M", font=F("CormorantGaramond-Medium.ttf", 30), fill=GOLD + (255,), anchor="mm")
    tracked(o, gx + 64, fy + 13, HANDLE, hf, GREEN + (255,), 18 * 0.2, center=False)

    for layer in (gold, txt, over):
        img.alpha_composite(layer)
    path = os.path.join(out_dir, f"{spec['name']}.png")
    img.convert("RGB").resize((W, H), Image.LANCZOS).save(path, optimize=True)
    return path


def lint(s):
    issues = []
    copy = s.get("headline", "") + s.get("label", "")
    if re.search(r"\d", copy):
        issues.append("numeral on image")
    if "—" in copy:
        issues.append("em dash")
    if s.get("headline", "").count("*") != 2:
        issues.append("needs exactly one *accent* word")
    if s.get("cta") and s["cta"] not in CTAS:
        issues.append(f"CTA must be one of {sorted(CTAS)}")
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", default="./pins")
    ap.add_argument("--only")
    a = ap.parse_args()
    specs = json.load(open(a.spec, encoding="utf-8"))
    specs = specs if isinstance(specs, list) else [specs]
    os.makedirs(a.out, exist_ok=True)
    for i, s in enumerate(specs):
        if a.only and s["name"] != a.only:
            continue
        if s.get("icon") not in ICONS:
            sys.exit(f"Unknown icon {s.get('icon')!r}; choose from {sorted(ICONS)}")
        for issue in lint(s):
            print(f"WARNING: '{s['name']}': {issue}", file=sys.stderr)
        print(render(s, a.out, seed=7 + i))


if __name__ == "__main__":
    main()
