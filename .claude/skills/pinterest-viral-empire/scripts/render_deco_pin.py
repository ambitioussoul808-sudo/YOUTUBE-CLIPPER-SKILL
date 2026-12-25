#!/usr/bin/env python3
"""Render "Sovereign Deco Glow" pins: the Intentional Empire hybrid house style.

It fuses two existing house methods:
  * Launch plates (deco): gold double hairline frame with fan corners, letter-spaced
    wordmark, one engraved gold line-art motif per pin, CTA asset name at the foot.
  * Carousel slides (glow): midnight-to-emerald glow field, ivory Fraunces headline with
    two contrast accent words, a supporting line, a ghost numeral, a series counter,
    and a gold letter-spaced tagline over the handle.

Usage:
  python3 render_deco_pin.py specs.json --out ./pins

Spec (one object or a list):
  {
    "name": "loop-1",
    "counter": "1/3",            # top-right series counter
    "ghost": "1",                # big faint numeral (optional)
    "headline": "The forecast never gets *written* _down._",
                                 # *word* = Antique Gold italic, _word_ = Emerald Mint
    "sub": "Question 1: ...",    # supporting line (optional; "" keeps the pure launch look)
    "motif": "receipt",          # see MOTIFS below
    "tagline": "THE LOOP RECEIPT"  # CTA asset name, set in gold caps at the foot
  }
Colors come from ../brand.json; fonts from ../assets/fonts (Fraunces + Arimo, SIL OFL).
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
BRAND = json.load(open(os.path.join(ROOT, "brand.json"), encoding="utf-8"))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = BRAND["rules"]["pin_size"]
S = 2                      # supersample factor (drawn at 2x, downsampled for smooth line art)
MX = 96                    # content margin (1x)


def rgb(name, a=255):
    h = BRAND["colors"][name].lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


C = {
    "night": rgb("midnight_navy"), "navy": (11, 30, 63, 255), "sapphire": rgb("deep_sapphire"),
    "ivory": rgb("ivory"), "mist": rgb("mist_blue"), "slate": rgb("slate"),
    "champ": rgb("champagne_gold"), "antique": rgb("antique_gold"), "olive": rgb("olive_gold"),
    "mint": rgb("emerald_mint"),
}


def F(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size * S))


# ---------------------------------------------------------------- field (glow method)
def field():
    w, h = W * S, H * S
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    top = np.array(C["night"][:3], float)
    mid = np.array(C["navy"][:3], float)
    t = np.clip(y * 1.3, 0, 1)
    base = top * (1 - t)[..., None] + mid * t[..., None]
    base = np.broadcast_to(base, (h, w, 3)).copy()
    # emerald glow rising from the lower left (carousel method)
    gx, gy, r = 0.30, 0.86, 0.62
    d = np.sqrt(((x - gx) * (w / h)) ** 2 + (y - gy) ** 2) / r
    g = np.clip(1 - d, 0, 1) ** 2.2
    glow = np.array([16, 138, 108], float)
    base = base * (1 - 0.78 * g[..., None]) + glow * (0.78 * g[..., None])
    # faint second sapphire bloom upper right for depth
    d2 = np.sqrt(((x - 0.92) * (w / h)) ** 2 + (y - 0.12) ** 2) / 0.45
    g2 = np.clip(1 - d2, 0, 1) ** 2
    base = base * (1 - 0.25 * g2[..., None]) + np.array([18, 36, 84], float) * (0.25 * g2[..., None])
    # fine grain
    rng = np.random.default_rng(7)
    base += rng.normal(0, 2.2, base.shape)
    return Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB").convert("RGBA")


# ---------------------------------------------------------------- frame (deco method)
def fan_corner(d, x, y, sx, sy, col):
    """Art-deco fan in a corner. sx, sy = +1/-1 pointing inward."""
    u = S
    r = 46
    for k in range(6):
        a = math.radians(8 + k * 14.8)
        x2 = x + sx * r * math.cos(a)
        y2 = y + sy * r * math.sin(a)
        d.line([(x * u, y * u), (x2 * u, y2 * u)], fill=col, width=int(1.2 * u))
    bbox = [(x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u]
    start = {(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}[(sx, sy)]
    d.arc(bbox, start, start + 90, fill=col, width=int(1.4 * u))
    # stepped notch
    for i, off in enumerate((58, 66)):
        d.line([((x + sx * off) * u, y * u), ((x + sx * off) * u, (y + sy * 8 * (i + 1)) * u)], fill=col, width=int(1.2 * u))
        d.line([(x * u, (y + sy * off) * u), ((x + sx * 8 * (i + 1)) * u, (y + sy * off) * u)], fill=col, width=int(1.2 * u))


def frame(d):
    col = C["olive"][:3] + (190,)
    for inset, wdt in ((26, 1.6), (36, 1.0)):
        d.rectangle([inset * S, inset * S, (W - inset) * S, (H - inset) * S], outline=col, width=int(wdt * S))
    i = 36
    for (x, y, sx, sy) in ((i, i, 1, 1), (W - i, i, -1, 1), (i, H - i, 1, -1), (W - i, H - i, -1, -1)):
        fan_corner(d, x, y, sx, sy, col)


# ---------------------------------------------------------------- type helpers
def tracked(d, xy, text, font, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + track * S
    return x


def tracked_len(d, text, font, track):
    return sum(d.textlength(ch, font=font) for ch in text) + track * S * (len(text) - 1)


def tokens(text):
    """*x* = gold italic, _x_ = emerald; punctuation glued to its word."""
    out = []
    for m in re.finditer(r"\*([^*]+)\*|_([^_]+)_|([^*_]+)", text):
        style = "gold" if m.group(1) else "mint" if m.group(2) else "plain"
        for w in (m.group(1) or m.group(2) or m.group(3)).split():
            if out and re.fullmatch(r"[^\w'\"(]+", w):
                out[-1] = (out[-1][0] + w, out[-1][1])
            else:
                out.append((w, style))
    return out


def headline_fonts(size):
    return {"plain": F("Fraunces-Bold.ttf", size), "mint": F("Fraunces-Bold.ttf", size),
            "gold": F("Fraunces-BoldItalic.ttf", size)}


def wrap(d, toks, fonts, maxw):
    lines, cur = [], []
    sp = d.textlength(" ", font=fonts["plain"])
    for t in toks:
        trial = cur + [t]
        wdt = sum(d.textlength(w, font=fonts[s]) for w, s in trial) + sp * (len(trial) - 1)
        if cur and wdt > maxw:
            lines.append(cur)
            cur = [t]
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def wrap_plain(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=font) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])


# ---------------------------------------------------------------- motifs (engraved gold line art)
class Pen:
    def __init__(self, d, cx, cy):
        self.d, self.cx, self.cy = d, cx, cy
        self.line_c = C["champ"][:3] + (235,)
        self.soft = C["olive"][:3] + (150,)
        self.fill = C["antique"]

    def p(self, x, y):
        return ((self.cx + x) * S, (self.cy + y) * S)

    def line(self, pts, w=2.2, col=None):
        self.d.line([self.p(*q) for q in pts], fill=col or self.line_c, width=max(1, int(w * S)), joint="curve")

    def rect(self, x0, y0, x1, y1, w=2.2, col=None, fill=None, r=0):
        a, b = self.p(x0, y0), self.p(x1, y1)
        if r:
            self.d.rounded_rectangle([a, b], radius=r * S, outline=col or self.line_c, width=int(w * S), fill=fill)
        else:
            self.d.rectangle([a, b], outline=col or self.line_c, width=int(w * S), fill=fill)

    def circle(self, x, y, r, w=2.2, col=None, fill=None):
        self.d.ellipse([self.p(x - r, y - r), self.p(x + r, y + r)], outline=col or self.line_c, width=int(w * S), fill=fill)

    def arc(self, x, y, r, a0, a1, w=2.2, col=None):
        self.d.arc([self.p(x - r, y - r), self.p(x + r, y + r)], a0, a1, fill=col or self.line_c, width=int(w * S))

    def poly(self, pts, fill=None, col=None, w=2.2):
        self.d.polygon([self.p(*q) for q in pts], fill=fill, outline=col or self.line_c, width=int(w * S))

    def text(self, x, y, s, size, col=None, font="Fraunces-Regular.ttf", anchor="mm"):
        self.d.text(self.p(x, y), s, font=F(font, size), fill=col or self.line_c, anchor=anchor)

    def star(self, x, y, r, fill=None):
        pts = []
        for k in range(8):
            rr = r if k % 2 == 0 else r * 0.32
            a = math.radians(k * 45 - 90)
            pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        self.poly(pts, fill=fill or self.fill, col=fill or self.fill, w=1)


def bezier(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n
        a = (1 - t) ** 3
        b = 3 * (1 - t) ** 2 * t
        c = 3 * (1 - t) * t ** 2
        e = t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
    return out


def m_receipt(p):  # Loop Q1: the prediction, filed with a certainty dial
    w, h = 150, 205
    zig = [(-w + i * 25, h + (12 if i % 2 else 0)) for i in range(13)]
    p.line([(-w, h), (-w, -h + 40), (w, -h + 40), (w, h)])
    p.line(zig)
    p.text(0, -h + 78, "LOOP  RECEIPT", 17, font="Arimo-SemiBold.ttf")
    p.line([(-w + 30, -h + 104), (w - 30, -h + 104)], 1.2, p.soft)
    # certainty dial
    p.arc(0, -10, 80, 180, 360, 2.4)
    for k in range(11):
        a = math.radians(180 + k * 18)
        p.line([(72 * math.cos(a), -10 + 72 * math.sin(a)), (82 * math.cos(a), -10 + 82 * math.sin(a))], 1.4)
    pts = [(0, -10)] + [(80 * math.cos(math.radians(a)), -10 + 80 * math.sin(math.radians(a))) for a in range(180, 307, 3)]
    p.poly(pts, fill=p.fill, col=p.fill, w=1)
    a = math.radians(306)
    p.line([(0, -10), (88 * math.cos(a), -10 + 88 * math.sin(a))], 2.6, C["ivory"])
    p.circle(0, -10, 6, fill=p.fill, col=p.fill)
    p.text(-80, 16, "0", 18)
    p.text(80, 16, "100%", 18)
    for i, yy in enumerate((70, 108, 146)):
        p.line([(-w + 30, yy), (w - 30 - (60 if i == 2 else 0), yy)], 1.3, p.soft)
    p.line([(-w + 30, 182), (-w + 120, 182)], 2.2)


def m_hourglass(p):  # Loop Q2: the delay pays out
    t, b, wd = -190, 190, 120
    p.line([(-wd - 20, t), (wd + 20, t)], 3)
    p.line([(-wd - 20, b), (wd + 20, b)], 3)
    for sx in (-1, 1):
        p.line([(sx * (wd + 8), t), (sx * (wd + 8), b)], 1.6, p.soft)
    left = bezier((-wd, t + 10), (-wd, -40), (-10, -30), (-10, 0))
    right = [(-x, y) for x, y in left]
    p.line(left, 2.4)
    p.line(right, 2.4)
    p.line([(x, -y) for x, y in left], 2.4)
    p.line([(x, -y) for x, y in right], 2.4)
    # little sand left above, gold pile below (the payoff accumulating)
    p.poly([(-28, -52), (28, -52), (0, -12)], fill=p.fill, col=p.fill, w=1)
    p.line([(0, -10), (0, 118)], 1.4, p.fill)
    pile = [(-102, b - 12)] + bezier((-102, b - 12), (-60, 120), (60, 120), (102, b - 12)) + [(102, b - 12)]
    p.poly(pile, fill=p.fill, col=p.fill, w=1)
    # coin dropping out to the side
    p.circle(178, 40, 28, 2.4)
    p.star(178, 40, 15)
    p.line([(178, -40), (178, 4)], 1, p.soft)


def m_steps(p):  # Loop Q3: one step small enough to test
    sw, sh = 78, 62
    x0, y0 = -195, 190
    pts = [(x0, y0)]
    for k in range(5):
        pts += [(x0 + k * sw, y0 - (k + 1) * sh), (x0 + (k + 1) * sw, y0 - (k + 1) * sh)]
    pts += [(x0 + 5 * sw, y0)]
    p.line(pts + [(x0, y0)], 2.4)
    p.poly([(x0, y0), (x0, y0 - sh), (x0 + sw, y0 - sh), (x0 + sw, y0)], fill=p.fill, col=p.fill)
    for k in range(1, 5):
        p.line([(x0 + k * sw, y0 - k * sh), (x0 + k * sw, y0)], 1.2, p.soft)
    p.circle(x0 + sw / 2, y0 - sh - 34, 14, 2.4)
    p.line([(x0 + sw / 2, y0 - sh - 20), (x0 + sw / 2, y0 - sh)], 2.4)
    for k in range(1, 5):
        p.text(x0 + k * sw + sw / 2, y0 - (k + 1) * sh - 22, "?", 26, p.soft)


def m_thread(p):  # 01 attention returns
    pts = bezier((-260, 40), (-120, -150), (60, 120), (0, 0)) + bezier((0, 0), (-70, -90), (220, -170), (150, 40)) \
        + bezier((150, 40), (90, 190), (-80, 120), (0, 0)) + bezier((0, 0), (120, 60), (180, 160), (270, 120))
    p.line(pts, 2.4)
    for r in (40, 80, 120, 160):
        p.circle(0, 0, r, 1, p.soft[:3] + (60,))
    p.circle(0, 0, 13, fill=p.fill, col=p.fill)
    p.star(0, 0, 8, fill=C["ivory"])


def m_tally(p):  # 02 keep the record
    for k in range(7):
        x = -186 + k * 62
        p.circle(x, -170, 6, fill=p.fill, col=p.fill)
        p.rect(x - 7, -140, x + 7, 170, 2, r=7)
        p.line([(x, -130), (x, 160)], 4, p.fill if k == 6 else p.soft)


def m_nib(p):  # 03 one line a day
    for y in range(-60, 200, 34):
        p.line([(-260, y), (260, y)], 1, p.soft[:3] + (70,))
    body = [(-48, -190), (48, -190), (58, -40), (0, 120), (-58, -40)]
    p.poly(body, col=p.line_c, w=2.6)
    p.rect(-52, -230, 52, -190, 2.4, r=6)
    for k in range(5):
        p.line([(-44 + k * 22, -226), (-44 + k * 22, -194)], 1, p.soft)
    p.line([(0, -60), (0, 118)], 2)
    p.circle(0, -70, 11, 2.2)
    p.line([(-36, -150), (-20, -60)], 1.2, p.soft)
    p.line([(36, -150), (20, -60)], 1.2, p.soft)
    p.line([(0, 122), (-40, 150), (-260, 152)], 2.6, p.fill)
    p.line([(0, 122), (260, 124)], 1.4, p.soft)


def m_watch(p):  # 04 ten minutes
    r = 165
    p.circle(0, 20, r + 14, 2.4)
    p.circle(0, 20, r, 1.6)
    p.rect(-18, -r - 52, 18, -r - 6, 2.4, r=4)
    p.circle(0, -r - 72, 20, 2.4)
    pts = [(0, 20)] + [(r * 0.92 * math.cos(math.radians(a)), 20 + r * 0.92 * math.sin(math.radians(a))) for a in range(-90, -29, 2)]
    p.poly(pts, fill=p.fill, col=p.fill, w=1)
    for k in range(60):
        a = math.radians(k * 6 - 90)
        ln = 18 if k % 5 == 0 else 8
        p.line([((r - ln) * math.cos(a), 20 + (r - ln) * math.sin(a)), (r * math.cos(a), 20 + r * math.sin(a))], 2 if k % 5 == 0 else 1)
    for k, s in enumerate(("XII", "III", "VI", "IX")):
        a = math.radians(k * 90 - 90)
        p.text((r - 42) * math.cos(a), 20 + (r - 42) * math.sin(a), s, 24)
    p.line([(0, 20), (0, 20 - r * 0.7)], 3, C["ivory"])
    p.line([(0, 20), (r * 0.45 * math.cos(math.radians(-30)), 20 + r * 0.45 * math.sin(math.radians(-30)))], 3, C["ivory"])
    p.circle(0, 20, 7, fill=p.fill, col=p.fill)


def m_fields(p):  # 05 four fields
    for k in range(4):
        y = -200 + k * 104
        p.rect(-230, y, 230, y + 76, 2.2, r=10)
        p.rect(-222, y + 8, 222, y + 68, 1, p.soft, r=6)
        p.text(-190, y + 38, f"0{k + 1}", 34, p.fill)
        p.line([(-140, y + 52), (60 if k != 3 else -20, y + 52)], 1.2, p.soft)


def m_page(p):  # 06 read the whole page
    p.rect(-170, -210, 130, 200, 2.4)
    p.rect(-160, -200, 120, 190, 1, p.soft)
    p.text(-20, -160, "$25,347.18", 34, p.line_c, "Fraunces-SemiBold.ttf")
    p.line([(-120, -150), (85, -172)], 3, C["ivory"])
    for k in range(9):
        y = -110 + k * 30
        p.line([(-140, y), (100 - (k % 3) * 40, y)], 1.3, p.soft)
    p.circle(80, 60, 78, 4)
    p.circle(80, 60, 66, 1.2, p.soft)
    p.line([(136, 116), (226, 206)], 14, p.fill)
    p.line([(136, 116), (226, 206)], 2, C["night"])


def m_ledger(p):  # 07 four numbers per debt
    for k in range(4):
        x = -216 + k * 112
        p.text(x + 46, -205, f"0{k + 1}", 32, p.fill)
        p.line([(x, 190), (x, -120)], 2.2)
        p.line([(x + 92, 190), (x + 92, -120)], 2.2)
        p.arc(x + 46, -120, 46, 180, 360, 2.2)
        for j in range(5):
            a = math.radians(200 + j * 35)
            p.line([(x + 46, -122), (x + 46 + 32 * math.cos(a), -122 + 32 * math.sin(a))], 1, p.soft)
        p.line([(x, 190), (x + 92, 190)], 2.2)
        for j in range(8):
            p.line([(x + 10, -80 + j * 32), (x + 82, -80 + j * 32)], 1, p.soft)


def m_months(p):  # 08 price it yearly
    for k in range(12):
        r, c = divmod(k, 6)
        x, y = -225 + c * 76, -110 + r * 86
        p.rect(x, y, x + 58, y + 58, 2.2, fill=p.fill if k == 11 else None)
        p.text(x + 29, y + 29, "JFMAMJJASOND"[k], 22, C["night"] if k == 11 else p.soft)
    p.line([(-225, 100), (225, 100)], 1.2, p.soft)
    p.text(0, 150, "× 12", 46, p.line_c, "Fraunces-SemiBold.ttf")


def m_magic(p):  # 09 check by hand
    nums = [4, 9, 2, 3, 5, 7, 8, 1, 6]
    s = 110
    for k, n in enumerate(nums):
        r, c = divmod(k, 3)
        x, y = -s * 1.5 + c * s, -s * 1.5 + r * s
        p.rect(x, y, x + s, y + s, 2)
        p.text(x + s / 2, y + s / 2, str(n), 54, p.line_c)
    cx6 = cy6 = s  # centre of the bottom-right cell (the 6)
    p.d.ellipse([p.p(cx6 - 46, cy6 - 42), p.p(cx6 + 50, cy6 + 46)], outline=p.fill, width=int(3.2 * S))


def m_astrolabe(p):  # 10 a lens for the season
    for r, w in ((190, 2.4), (176, 1), (120, 1.4), (60, 1.2)):
        p.circle(-20, 0, r, w, p.line_c if w > 1.3 else p.soft)
    for k in range(72):
        a = math.radians(k * 5)
        p.line([(-20 + 176 * math.cos(a), 176 * math.sin(a)), (-20 + (176 + (10 if k % 6 == 0 else 5)) * math.cos(a), (176 + (10 if k % 6 == 0 else 5)) * math.sin(a))], 1)
    p.line([(-210, 0), (170, 0)], 1, p.soft)
    p.line([(-20, -190), (-20, 190)], 1, p.soft)
    p.star(-20, 0, 34)
    p.circle(-110, -90, 16, 1.6)  # sun
    for k in range(8):
        a = math.radians(k * 45)
        p.line([(-110 + 22 * math.cos(a), -90 + 22 * math.sin(a)), (-110 + 32 * math.cos(a), -90 + 32 * math.sin(a))], 1.4)
    for k in range(3):  # snowflake
        a = math.radians(k * 60)
        p.line([(70 - 24 * math.cos(a), 90 - 24 * math.sin(a)), (70 + 24 * math.cos(a), 90 + 24 * math.sin(a))], 1.6)
    p.d.ellipse([p.p(-140, 60), p.p(-90, 120)], outline=p.line_c, width=int(1.6 * S))  # leaf
    p.line([(-140, 120), (-90, 60)], 1.2)
    p.line([(70, -60), (70, -120)], 1.6)  # sprout
    p.arc(56, -110, 14, 270, 90, 1.6)
    p.circle(130, 30, 84, 3, p.fill)
    p.circle(130, 30, 74, 1, p.fill)


def m_lines(p):  # 11 one line each
    for k in range(3):
        y = -110 + k * 110
        p.text(-200, y, f"0{k + 1}", 46, p.line_c)
        p.line([(-150, y + 14), (230, y + 14)], 1.6)
        p.circle(232, y + 14, 4, fill=p.fill, col=p.fill)
    p.d.ellipse([p.p(-262, 70), p.p(-130, 150)], outline=p.fill, width=int(3 * S))


MOTIFS = {k[2:]: v for k, v in globals().items() if k.startswith("m_")}


# ---------------------------------------------------------------- compose
def render(spec, out_dir):
    img = field()
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    # ghost numeral (glow method)
    if spec.get("ghost"):
        gf = F("Fraunces-Regular.ttf", 640)
        d.text(((W + 70) * S, 210 * S), spec["ghost"], font=gf, fill=C["ivory"][:3] + (14,), anchor="ra")

    # faint guilloche rings behind the motif (deco method)
    mcx, mcy = W / 2, 1010
    for r in range(70, 420, 26):
        d.ellipse([(mcx - r) * S, (mcy - r) * S, (mcx + r) * S, (mcy + r) * S], outline=C["olive"][:3] + (16,), width=S)

    frame(d)

    # top row: wordmark (deco) + counter (glow)
    wf = F("Arimo-SemiBold.ttf", 19)
    Pen(d, MX + 9, 115).star(0, 0, 10, fill=C["champ"])
    tracked(d, ((MX + 30) * S, 104 * S), "INTENTIONAL EMPIRE", wf, C["champ"][:3] + (225,), 7.2)
    if spec.get("counter"):
        d.text(((W - MX) * S, 92 * S), spec["counter"], font=F("Fraunces-Regular.ttf", 46), fill=C["olive"][:3] + (175,), anchor="ra")

    # headline (glow method type, deco gold accents)
    toks = tokens(spec["headline"])
    maxw = (W - 2 * MX) * S
    size = 92
    while size > 54:
        fonts = headline_fonts(size)
        lines = wrap(d, toks, fonts, maxw)
        if len(lines) <= 3:
            break
        size -= 4
    y = 236 * S
    sp = d.textlength(" ", font=fonts["plain"])
    colors = {"plain": C["ivory"], "gold": C["antique"], "mint": C["mint"]}
    for ln in lines:
        x = MX * S
        for w, s in ln:
            d.text((x, y), w, font=fonts[s], fill=colors[s])
            x += d.textlength(w, font=fonts[s]) + sp
        y += int(size * 1.12 * S)

    # supporting line
    if spec.get("sub"):
        y += 26 * S
        sf = F("Arimo-Regular.ttf", 31)
        for ln in wrap_plain(d, spec["sub"], sf, (W - 2 * MX - 60) * S):
            d.text((MX * S, y), ln, font=sf, fill=C["mist"][:3] + (235,))
            y += int(31 * 1.6 * S)

    # motif, centred in the remaining space above the foot
    top = y / S + 40
    bottom = 1270
    cy = max(top + 235, (top + bottom) / 2)
    scale_box = min(1.18, (bottom - top) / 470)
    mot = Image.new("RGBA", img.size, (0, 0, 0, 0))
    MOTIFS[spec["motif"]](Pen(ImageDraw.Draw(mot), W / 2, 760))
    if abs(scale_box - 1.0) > 0.01:
        mw, mh = mot.size
        mot = mot.resize((int(mw * scale_box), int(mh * scale_box)), Image.LANCZOS)
        canvas = Image.new("RGBA", img.size, (0, 0, 0, 0))
        canvas.alpha_composite(mot, (int((mw - mot.size[0]) / 2), int((cy - 760 * scale_box) * S))) if mot.size[0] <= mw \
            else canvas.alpha_composite(mot.crop(((mot.size[0] - mw) // 2, int((760 * scale_box - cy) * S),
                                                  (mot.size[0] + mw) // 2, int((760 * scale_box - cy) * S) + mh)))
        mot = canvas
    else:
        mot = mot.transform(mot.size, Image.AFFINE, (1, 0, 0, 0, 1, -(cy - 760) * S))
    # soft gold halo for an engraved, metallic feel
    halo = mot.filter(ImageFilter.GaussianBlur(6 * S))
    halo.putalpha(halo.getchannel("A").point(lambda a: int(a * 0.35)))
    lay.alpha_composite(halo)
    lay.alpha_composite(mot)

    # foot: fading gold rule, tagline (CTA asset), handle
    ry = 1322
    for i in range(int((W - 2 * MX) * S)):
        t = i / ((W - 2 * MX) * S)
        a = int(200 * math.sin(math.pi * t) ** 0.8)
        lay.putpixel((MX * S + i, ry * S), C["antique"][:3] + (a,))
        lay.putpixel((MX * S + i, ry * S + 1), C["antique"][:3] + (a,))
    tf = F("Fraunces-Regular.ttf", 38)
    tag = spec.get("tagline", "").upper()
    tracked(d, (MX * S, 1344 * S), tag, tf, C["champ"], 6.5)
    hf = F("Arimo-Regular.ttf", 19)
    d.ellipse([MX * S, 1410 * S, (MX + 30) * S, 1440 * S], outline=C["olive"][:3] + (220,), width=int(1.4 * S))
    Pen(d, MX + 15, 1425).star(0, 0, 9, fill=C["champ"])
    tracked(d, ((MX + 44) * S, 1415 * S), BRAND["handle"].upper(), hf, C["mist"][:3] + (200,), 5.5)

    img.alpha_composite(lay)
    final = img.convert("RGB").resize((W, H), Image.LANCZOS)
    path = os.path.join(out_dir, f"{spec['name']}.png")
    final.save(path, optimize=True)
    return path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--out", default="./pins")
    ap.add_argument("--only", help="render just this spec name")
    a = ap.parse_args()
    specs = json.load(open(a.spec, encoding="utf-8"))
    specs = specs if isinstance(specs, list) else [specs]
    os.makedirs(a.out, exist_ok=True)
    for s in specs:
        if a.only and s["name"] != a.only:
            continue
        if s.get("motif") not in MOTIFS:
            sys.exit(f"Unknown motif {s.get('motif')!r}; choose from {sorted(MOTIFS)}")
        print(render(s, a.out))


if __name__ == "__main__":
    main()
