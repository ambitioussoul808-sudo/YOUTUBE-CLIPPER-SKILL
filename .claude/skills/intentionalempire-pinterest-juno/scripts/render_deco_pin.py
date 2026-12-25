#!/usr/bin/env python3
"""Render "Sovereign Deco Glow" pins (v2): the Intentional Empire house style.

Fuses the two house methods:
  * Launch plates (deco): gold double frame with stepped fan corners, letter-spaced
    wordmark, one engraved gold motif per pin, CTA asset name at the foot.
  * Carousel slides (glow): midnight-to-emerald glow field, ivory Fraunces headline with
    two contrast accent words, a supporting line, a gold tagline over the handle.
v2 adds metallic gold foil with bloom, a deco arch window with a sunburst behind each
motif, a guilloche rosette, gold dust and sparkles. No numerals are drawn on the image.

Usage:
  python3 render_deco_pin.py specs.json --out ./pins [--only NAME]

Spec (one object or a list):
  {
    "name": "loop-1",
    "headline": "The forecast never gets *written* _down._",
                                   # *word* = gold-foil italic, _word_ = Emerald Mint
    "sub": "Supporting line",      # optional ("" for the pure launch-plate look)
    "motif": "receipt",            # see MOTIFS
    "tagline": "THE LOOP RECEIPT"  # CTA asset name in gold caps at the foot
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
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
BRAND = json.load(open(os.path.join(ROOT, "brand.json"), encoding="utf-8"))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = BRAND["rules"]["pin_size"]
S = 2          # supersample factor
MX = 92        # content margin (1x)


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


def blank(mode="RGBA"):
    return Image.new(mode, (W * S, H * S), 0 if mode == "L" else (0, 0, 0, 0))


# ---------------------------------------------------------------- field
def field(seed):
    w, h = W * S, H * S
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    top, mid = np.array(C["night"][:3], float), np.array(C["navy"][:3], float)
    t = np.clip(y * 1.25, 0, 1)
    base = np.broadcast_to(top * (1 - t)[..., None] + mid * t[..., None], (h, w, 3)).copy()
    asp = w / h
    for gx, gy, r, amt, col in ((0.28, 0.90, 0.66, 0.80, (16, 140, 110)), (0.85, 1.02, 0.45, 0.35, (12, 96, 92)),
                                (0.90, 0.10, 0.48, 0.25, (20, 40, 92))):
        d = np.sqrt(((x - gx) * asp) ** 2 + (y - gy) ** 2) / r
        g = (np.clip(1 - d, 0, 1) ** 2.1)[..., None] * amt
        base = base * (1 - g) + np.array(col, float) * g
    v = np.sqrt(((x - 0.5) * 1.1) ** 2 + ((y - 0.5) * 0.9) ** 2)
    base *= (1 - 0.35 * np.clip(v - 0.35, 0, 1) ** 1.4)[..., None]
    base += np.random.default_rng(seed).normal(0, 2.0, base.shape)
    return Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB").convert("RGBA")


def foil_texture(seed=3):
    """Brushed metallic gold: diagonal light bands between deep and pale gold."""
    w, h = W * S, H * S
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(0, 1, w)[None, :]
    t = y * 3.1 + x * 1.2
    band = 0.5 + 0.5 * np.sin(t * math.tau) * 0.75 + 0.25 * np.sin(t * math.tau * 2.7 + 1.3)
    band = np.clip(band, 0, 1)[..., None]
    dark, mid, light = np.array([150, 112, 40.]), np.array([227, 192, 98.]), np.array([252, 238, 180.])
    col = np.where(band < 0.5, dark + (mid - dark) * (band / 0.5), mid + (light - mid) * ((band - 0.5) / 0.5))
    rng = np.random.default_rng(seed)
    streak = rng.normal(0, 1, (h, 1)) * 6
    col = col + streak[..., None] * 0.6 + rng.normal(0, 3, col.shape)
    return Image.fromarray(np.clip(col, 0, 255).astype("uint8"), "RGB").convert("RGBA")


FOIL = None


def foil_onto(img, mask, bloom=0.55, blur=7):
    """Composite gold foil through an L mask, with a soft bloom underneath."""
    global FOIL
    if FOIL is None:
        FOIL = foil_texture()
    if bloom:
        glow = Image.new("RGBA", img.size, C["antique"][:3] + (0,))
        glow.putalpha(mask.filter(ImageFilter.GaussianBlur(blur * S)).point(lambda a: int(a * bloom)))
        img.alpha_composite(glow)
    f = FOIL.copy()
    f.putalpha(mask)
    img.alpha_composite(f)


# ---------------------------------------------------------------- ornaments
def rosette(mask, cx, cy, R, amp, k, n=16, inten=26):
    d = ImageDraw.Draw(mask)
    for j in range(n):
        ph = j * math.tau / n / k
        pts = []
        for i in range(721):
            a = i * math.tau / 720
            r = R + amp * math.sin(k * a + ph * k)
            pts.append(((cx + r * math.cos(a)) * S, (cy + r * math.sin(a)) * S))
        d.line(pts, fill=inten, width=S)


def sparkle(mask, x, y, r, inten=255):
    d = ImageDraw.Draw(mask)
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * 0.16
        a = math.radians(k * 45 - 90)
        pts.append(((x + rr * math.cos(a)) * S, (y + rr * math.sin(a)) * S))
    d.polygon(pts, fill=inten)


def dust(layer, seed):
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(layer)
    for _ in range(420):
        x = rng.uniform(40, W - 40)
        y = rng.uniform(150, H - 60)
        if rng.random() > 0.25 + 0.75 * (y / H):
            continue
        r = rng.choice([0.6, 0.9, 1.2, 1.6, 2.4], p=[0.35, 0.3, 0.2, 0.1, 0.05])
        a = int(rng.uniform(40, 170))
        d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=C["champ"][:3] + (a,))


def frame(mask):
    d = ImageDraw.Draw(mask)
    for inset, wdt, it in ((24, 1.8, 210), (34, 1.0, 150)):
        d.rectangle([inset * S, inset * S, (W - inset) * S, (H - inset) * S], outline=it, width=int(wdt * S))
    for (x, y, sx, sy) in ((34, 34, 1, 1), (W - 34, 34, -1, 1), (34, H - 34, 1, -1), (W - 34, H - 34, -1, -1)):
        r = 52
        for k in range(7):
            a = math.radians(6 + k * 13)
            d.line([(x * S, y * S), ((x + sx * r * math.cos(a)) * S, (y + sy * r * math.sin(a)) * S)], fill=190, width=int(1.1 * S))
        start = {(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}[(sx, sy)]
        for rr in (r, r - 12):
            d.arc([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S], start, start + 90, fill=200, width=int(1.3 * S))
        for i, off in enumerate((64, 74, 84)):
            ln = 10 + i * 8
            d.line([((x + sx * off) * S, y * S), ((x + sx * off) * S, (y + sy * ln) * S)], fill=180, width=int(1.1 * S))
            d.line([(x * S, (y + sy * off) * S), ((x + sx * ln) * S, (y + sy * off) * S)], fill=180, width=int(1.1 * S))
    for (x, y) in ((W / 2, 24), (W / 2, H - 24), (24, H / 2), (W - 24, H / 2)):
        r = 7
        d.polygon([(x * S, (y - r) * S), ((x + r) * S, y * S), (x * S, (y + r) * S), ((x - r) * S, y * S)], fill=230)


# ---------------------------------------------------------------- type
def tracked(d, xy, text, font, fill, track, anchor_center=False):
    x, y = xy
    if anchor_center:
        x -= tracked_len(d, text, font, track) / 2
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + track * S
    return x


def tracked_len(d, text, font, track):
    return sum(d.textlength(ch, font=font) for ch in text) + track * S * (len(text) - 1)


def tokens(text):
    out = []
    for m in re.finditer(r"\*([^*]+)\*|_([^_]+)_|([^*_]+)", text):
        style = "gold" if m.group(1) else "mint" if m.group(2) else "plain"
        for w in (m.group(1) or m.group(2) or m.group(3)).split():
            if out and re.fullmatch(r"[^\w'\"(]+", w):
                out[-1] = (out[-1][0] + w, out[-1][1])
            else:
                out.append((w, style))
    return out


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


# ---------------------------------------------------------------- motif pen
class Pen:
    """Gold goes to the foil mask ("gold" strong, "soft"/"faint" engraving);
    RGBA tuples go to the colour layer. k scales the whole motif."""

    def __init__(self, foil, col, cx, cy, k=1.0):
        self.f, self.c = ImageDraw.Draw(foil), ImageDraw.Draw(col)
        self.cx, self.cy, self.k = cx, cy, k

    def p(self, x, y):
        return ((self.cx + x * self.k) * S, (self.cy + y * self.k) * S)

    def _w(self, w):
        return max(1, int(w * S * max(self.k, 0.75)))

    def _tgt(self, col):
        if col in (None, "gold"):
            return self.f, 255
        if col == "soft":
            return self.f, 100
        if col == "faint":
            return self.f, 48
        if col == C["night"]:  # dark detail on gold: cut out of the foil
            return self.f, 0
        return self.c, col

    def line(self, pts, w=2.2, col=None):
        d, c = self._tgt(col)
        d.line([self.p(*q) for q in pts], fill=c, width=self._w(w), joint="curve")

    def rect(self, x0, y0, x1, y1, w=2.2, col=None, fill=None, r=0):
        a, b = self.p(x0, y0), self.p(x1, y1)
        if fill is not None:
            d, c = self._tgt(fill)
            if r:
                d.rounded_rectangle([a, b], radius=r * S * self.k, fill=c)
            else:
                d.rectangle([a, b], fill=c)
        if w:
            d, c = self._tgt(col)
            if r:
                d.rounded_rectangle([a, b], radius=r * S * self.k, outline=c, width=self._w(w))
            else:
                d.rectangle([a, b], outline=c, width=self._w(w))

    def panel(self, x0, y0, x1, y1, alpha=215):
        self.rect(x0, y0, x1, y1, 0, fill=C["sapphire"][:3] + (alpha,))

    def circle(self, x, y, r, w=2.2, col=None, fill=None):
        box = [self.p(x - r, y - r), self.p(x + r, y + r)]
        if fill is not None:
            d, c = self._tgt(fill)
            d.ellipse(box, fill=c)
        if w:
            d, c = self._tgt(col)
            d.ellipse(box, outline=c, width=self._w(w))

    def ellipse(self, x0, y0, x1, y1, w=2.2, col=None, fill=None):
        box = [self.p(x0, y0), self.p(x1, y1)]
        if fill is not None:
            d, c = self._tgt(fill)
            d.ellipse(box, fill=c)
        if w:
            d, c = self._tgt(col)
            d.ellipse(box, outline=c, width=self._w(w))

    def arc(self, x, y, r, a0, a1, w=2.2, col=None):
        d, c = self._tgt(col)
        d.arc([self.p(x - r, y - r), self.p(x + r, y + r)], a0, a1, fill=c, width=self._w(w))

    def poly(self, pts, fill="gold"):
        d, c = self._tgt(fill)
        d.polygon([self.p(*q) for q in pts], fill=c)

    def outline(self, pts, w=2.2, col=None):
        self.line(list(pts) + [pts[0]], w, col)

    def text(self, x, y, s, size, col=None, font="Arimo-SemiBold.ttf"):
        d, c = self._tgt(col)
        d.text(self.p(x, y), s, font=F(font, size * self.k), fill=c, anchor="mm")

    def star(self, x, y, r, col=None, thin=0.3):
        pts = []
        for k in range(8):
            rr = r if k % 2 == 0 else r * thin
            a = math.radians(k * 45 - 90)
            pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        self.poly(pts, fill=col or "gold")

    def hatch(self, x0, y0, x1, y1, step=9, col="faint", ang=45):
        t = math.tan(math.radians(ang))
        hgt = y1 - y0
        x = x0 - hgt / t
        while x < x1:
            ax = max(x, x0)
            bx = min(x + hgt / t, x1)
            self.line([(ax, y0 + (ax - x) * t), (bx, y0 + (bx - x) * t)], 0.8, col)
            x += step


def bez(p0, p1, p2, p3, n=60):
    return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0] + 3 * (1 - t) * t ** 2 * p2[0] + t ** 3 * p3[0],
             (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1] + 3 * (1 - t) * t ** 2 * p2[1] + t ** 3 * p3[1])
            for t in (i / n for i in range(n + 1))]


def diamond(p, x, y, r, col="gold"):
    p.poly([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=col)


# ---------------------------------------------------------------- motifs (all numeral-free)
def m_receipt(p):
    w, top, bot = 140, -205, 200
    p.rect(-w + 10, top + 12, w + 10, bot + 8, 0, fill=(0, 0, 0, 80))
    p.panel(-w, top, w, bot, 240)
    p.line([(-w, bot), (-w, top), (w, top), (w, bot)], 2.6)
    p.line([(-w + i * (2 * w / 12), bot + (14 if i % 2 else 0)) for i in range(13)], 2.6)
    p.text(0, top + 32, "L O O P   R E C E I P T", 15)
    p.line([(-w + 24, top + 56), (w - 24, top + 56)], 1.2, "soft")
    p.line([(-w + 24, top + 62), (w - 24, top + 62)], 0.8, "faint")
    cy = -40
    p.arc(0, cy, 92, 180, 360, 2.6)
    p.arc(0, cy, 80, 180, 360, 1, "soft")
    for i in range(21):
        a = math.radians(180 + i * 9)
        ln = 12 if i % 5 == 0 else 6
        p.line([((80 - ln) * math.cos(a), cy + (80 - ln) * math.sin(a)), (80 * math.cos(a), cy + 80 * math.sin(a))], 1.4 if i % 5 == 0 else 0.9)
    p.poly([(0, cy)] + [(66 * math.cos(math.radians(a)), cy + 66 * math.sin(math.radians(a))) for a in range(180, 307, 3)])
    a = math.radians(306)
    p.line([(0, cy), (96 * math.cos(a), cy + 96 * math.sin(a))], 3, C["ivory"])
    p.circle(0, cy, 8, 0, fill="gold")
    p.circle(0, cy, 3, 0, fill=C["night"])
    for i, yy in enumerate((30, 62, 94, 126)):
        p.line([(-w + 30, yy), (w - 26 - (70 if i == 3 else 0), yy)], 1.1, "soft")
        diamond(p, -w + 18, yy, 3, "soft")
    p.circle(78, 162, 30, 2.2)
    p.circle(78, 162, 24, 0.9, "soft")
    p.star(78, 162, 14)


def m_hourglass(p):
    t, b, wd = -200, 200, 118
    p.rect(-wd - 32, t - 12, wd + 32, t + 2, 2.4)
    p.rect(-wd - 32, b - 2, wd + 32, b + 12, 2.4)
    for x in (-wd - 22, wd + 22):
        p.circle(x, t - 26, 9, 2)
        p.circle(x, b + 26, 9, 2)
    for sx in (-1, 1):
        p.line([(sx * (wd + 22), t + 2), (sx * (wd + 22), b - 2)], 3)
        for yy in range(t + 30, b - 10, 46):
            p.circle(sx * (wd + 22), yy, 5, 1.6)
    left = bez((-wd, t + 14), (-wd, -60), (-12, -36), (-10, 0))
    glass = left + [(x, -y) for x, y in reversed(left)]
    p.line(glass, 2.6)
    p.line([(-x, y) for x, y in glass], 2.6)
    p.line(bez((-wd + 22, t + 40), (-wd + 20, -90), (-40, -60), (-30, -30), 30), 1.2, C["ivory"][:3] + (120,))
    p.poly([(-34, -64), (34, -64), (0, -14)])
    p.line([(0, -12), (0, 120)], 1.6)
    for yy in (40, 72, 100):
        p.circle(0, yy, 1.8, 0, fill="gold")
    p.poly([(-104, b - 14)] + bez((-104, b - 14), (-60, 112), (60, 112), (104, b - 14)) + [(104, b - 14)])
    p.circle(196, 30, 34, 2.6)
    p.circle(196, 30, 27, 1, "soft")
    p.star(196, 30, 17)
    p.line([(196, -70), (196, -8)], 1, "soft")


def m_steps(p):
    sw, sh = 84, 66
    x0, y0 = -210, 200
    p.poly([(x0, y0), (x0, y0 - sh), (x0 + sw, y0 - sh), (x0 + sw, y0)])
    p.hatch(x0, y0 - sh, x0 + sw, y0, 10, C["night"][:3] + (90,), 60)
    for k in range(1, 5):
        xa, ya = x0 + k * sw, y0 - (k + 1) * sh
        for (a, b) in (((xa, y0 - k * sh), (xa, ya)), ((xa, ya), (xa + sw, ya)), ((xa + sw, ya), (xa + sw, y0))):
            n = 7
            for i in range(0, n, 2):
                q0 = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                q1 = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
                p.line([q0, q1], 1.8, C["champ"][:3] + (150,))
    p.line([(x0 - 20, y0), (x0 + 5 * sw + 20, y0)], 2.6)
    dx, dy = x0 + 4 * sw + 10, y0 - 5 * sh
    for k in range(7):
        a = math.radians(196 + k * 25)
        p.line([(dx + 32, dy - 60), (dx + 32 + 96 * math.cos(a), dy - 60 + 96 * math.sin(a))], 0.9, "faint")
    p.rect(dx + 2, dy - 110, dx + 62, dy, 0, fill=C["mint"][:3] + (70,))
    p.circle(dx + 32, dy - 110, 30, 0, fill=C["mint"][:3] + (70,))
    p.line([(dx, dy), (dx, dy - 110)], 2)
    p.arc(dx + 32, dy - 110, 32, 180, 360, 2)
    p.line([(dx + 64, dy - 110), (dx + 64, dy)], 2)
    fx = x0 + sw / 2
    p.circle(fx, y0 - sh - 60, 12, 2.4)
    p.line([(fx, y0 - sh - 46), (fx, y0 - sh - 14)], 2.6)
    p.line([(fx - 14, y0 - sh), (fx, y0 - sh - 14), (fx + 14, y0 - sh)], 2.4)
    p.line([(fx - 16, y0 - sh - 36), (fx + 18, y0 - sh - 30)], 2.4)
    p.star(fx + 44, y0 - sh - 76, 13)


def m_thread(p):
    for r in (50, 95, 140, 185):
        p.circle(0, 0, r, 0.9, "faint")
    for k in range(24):
        a = math.radians(k * 15)
        p.line([(60 * math.cos(a), 60 * math.sin(a)), (70 * math.cos(a), 70 * math.sin(a))], 0.9, "soft")
    pts = bez((-250, 70), (-150, -170), (60, 140), (0, 0)) + bez((0, 0), (-80, -110), (230, -190), (160, 30)) \
        + bez((160, 30), (100, 200), (-90, 130), (0, 0)) + bez((0, 0), (130, 70), (190, 170), (250, 110))
    p.line([(x + 4, y + 5) for x, y in pts], 0.9, "faint")
    p.line(pts, 2.8)
    p.circle(0, 0, 18, 0, fill="gold")
    p.circle(0, 0, 26, 1.2, "soft")
    p.star(0, 0, 10, C["night"])
    p.circle(-250, 70, 5, 0, fill="gold")
    p.circle(250, 110, 5, 0, fill="gold")


def m_tally(p):
    p.panel(-232, -190, 232, 190)
    p.rect(-232, -190, 232, 190, 2.4, r=6)
    p.rect(-220, -178, 220, 178, 0.9, "soft", r=4)
    for yy in range(-130, 170, 40):
        p.line([(-200, yy), (200, yy)], 0.7, "faint")
    for i in range(4):
        x = -170 + i * 36
        p.line([(x, -110), (x + 4, 110)], 4)
    p.line([(-192, 80), (-40, -80)], 4)
    for i in range(3):
        x = 40 + i * 36
        p.line([(x, -110), (x + 4, 110)], 3, "soft")
    p.star(170, -120, 16)
    p.circle(170, -120, 26, 1, "soft")


def m_nib(p):
    p.rect(-250, -40, 250, 200, 0, fill=(250, 248, 242, 22))
    for y in range(-10, 200, 30):
        p.line([(-240, y), (240, y)], 0.9, "faint")
    p.line([(-210, -40), (-210, 200)], 0.9, C["mint"][:3] + (90,))
    body = [(-52, -200), (52, -200), (64, -50), (0, 128), (-64, -50)]
    p.poly(body, fill=C["sapphire"])
    p.outline(body, 2.8)
    p.hatch(-40, -195, 0, -60, 8, "faint", 70)
    p.rect(-58, -246, 58, -200, 2.4, r=6)
    for k in range(7):
        p.line([(-48 + k * 16, -242), (-48 + k * 16, -204)], 1, "soft")
    p.line([(0, -70), (0, 126)], 2.2)
    p.circle(0, -82, 12, 2.4)
    p.line([(-40, -170), (-22, -66)], 1.1, "soft")
    p.line([(40, -170), (22, -66)], 1.1, "soft")
    p.line(bez((0, 130), (-60, 170), (-140, 120), (-240, 150), 40), 3)
    p.line(bez((0, 130), (60, 150), (140, 140), (240, 132), 40), 1.2, "soft")
    p.star(-240, 150, 9)


def m_watch(p):
    r = 150
    cy = 40
    p.circle(0, cy, r + 26, 3)
    p.circle(0, cy, r + 16, 1, "soft")
    p.circle(0, cy, r, 1.6)
    p.rect(-20, cy - r - 44, 20, cy - r - 6, 2.4, r=4)
    p.circle(0, cy - r - 66, 22, 2.6)
    p.circle(0, cy - r - 66, 12, 1, "soft")
    for i in range(5):
        p.ellipse(-56 - i * 30, cy - r - 96 - i * 6, -30 - i * 30, cy - r - 80 - i * 6, 1.6, "soft")
    p.poly([(0, cy)] + [(r * 0.9 * math.cos(math.radians(a)), cy + r * 0.9 * math.sin(math.radians(a))) for a in range(-90, -29, 2)])
    for k in range(60):
        a = math.radians(k * 6 - 90)
        major = k % 5 == 0
        ln = 20 if major else 8
        p.line([((r - ln) * math.cos(a), cy + (r - ln) * math.sin(a)), (r * math.cos(a), cy + r * math.sin(a))], 2.2 if major else 1)
        if major:
            diamond(p, (r - 34) * math.cos(a), cy + (r - 34) * math.sin(a), 5, "soft")
    p.circle(0, cy, 52, 0.9, "faint")
    p.line([(0, cy), (0, cy - r * 0.72)], 3.4, C["ivory"])
    p.line([(0, cy), (r * 0.5 * math.cos(math.radians(-30)), cy + r * 0.5 * math.sin(math.radians(-30)))], 3.4, C["ivory"])
    p.circle(0, cy, 9, 0, fill="gold")


def m_fields(p):
    for k in range(4):
        y = -200 + k * 104
        p.panel(-236, y, 236, y + 78, 200)
        p.rect(-236, y, 236, y + 78, 2.4, r=10)
        p.rect(-228, y + 8, 228, y + 70, 0.9, "soft", r=7)
        diamond(p, -196, y + 39, 10, None if k == 0 else "soft")
        p.line([(-160, y + 52), (60 if k % 2 == 0 else 120, y + 52)], 1.1, "soft")
        p.line([(-160, y + 30), (-60, y + 30)], 1.1, "faint")
    p.line([(150, -164), (170, -144), (210, -186)], 4)


def m_page(p):
    p.panel(-170, -214, 140, 206, 240)
    p.rect(-170, -214, 140, 206, 2.4)
    p.rect(-160, -204, 130, 196, 0.9, "soft")
    p.rect(-120, -182, 90, -150, 0, fill="soft")
    p.line([(-136, -150), (106, -184)], 3.2, C["ivory"])
    for k in range(11):
        y = -118 + k * 26
        p.line([(-140, y), (110 - (k % 3) * 46, y)], 1.1, "soft")
    p.circle(70, 70, 70, 0, fill=(255, 255, 255, 18))
    p.circle(70, 70, 82, 4.4)
    p.circle(70, 70, 70, 1.2, "soft")
    for k in range(4):
        p.line([(20, 40 + k * 22), (120 - k * 12, 40 + k * 22)], 2.2)
    p.line(bez((30, 18), (40, 8), (60, 4), (80, 8), 12), 1.4, C["ivory"][:3] + (150,))
    p.line([(130, 130), (232, 232)], 16)
    p.line([(130, 130), (232, 232)], 2, C["night"])


def m_ledger(p):
    for k in range(4):
        x = -224 + k * 116
        p.panel(x, -120, x + 96, 200, 190)
        p.line([(x, 200), (x, -120)], 2.4)
        p.line([(x + 96, 200), (x + 96, -120)], 2.4)
        p.arc(x + 48, -120, 48, 180, 360, 2.4)
        p.arc(x + 48, -120, 38, 180, 360, 0.9, "soft")
        for j in range(7):
            a = math.radians(196 + j * 25)
            p.line([(x + 48, -120), (x + 48 + 34 * math.cos(a), -120 + 34 * math.sin(a))], 0.9, "soft")
        diamond(p, x + 48, -186, 7, None if k == 3 else "soft")
        p.line([(x, 200), (x + 96, 200)], 2.4)
        for j in range(9):
            p.line([(x + 12, -92 + j * 30), (x + 84 - (j % 2) * 20, -92 + j * 30)], 0.9, "soft")


def m_months(p):
    p.rect(-250, -230, 250, 120, 0, fill=(0, 0, 0, 70))
    p.panel(-244, -236, 244, 112, 225)
    p.rect(-244, -236, 244, 112, 2.6, r=10)
    for x in (-180, -60, 60, 180):  # binder rings
        p.circle(x, -236, 9, 2.2)
        p.line([(x, -252), (x, -226)], 2.6)
    p.line([(-224, -196), (224, -196)], 1, "soft")
    for k in range(12):
        r, c = divmod(k, 6)
        x, y = -222 + c * 76, -176 + r * 132
        last = k == 11
        if last:
            p.rect(x, y, x + 62, y + 108, 0, fill="gold", r=6)
        else:
            p.rect(x, y, x + 62, y + 108, 1.8, "soft", r=6)
            for j in range(3):
                p.line([(x + 12, y + 70 + j * 12), (x + 50 - j * 10, y + 70 + j * 12)], 0.9, "faint")
        p.text(x + 31, y + 30, "JFMAMJJASOND"[k], 26, C["night"] if last else None, "Fraunces-SemiBold.ttf")
    # ribbon banner: the yearly view
    rib = [(-230, 150), (230, 150), (250, 178), (230, 206), (-230, 206), (-250, 178)]
    p.poly(rib, fill="gold")
    p.text(0, 178, "THE  YEARLY  TOTAL", 20, C["night"], "Arimo-SemiBold.ttf")
    for sx in (-1, 1):
        p.poly([(sx * 236, 160), (sx * 290, 168), (sx * 272, 196), (sx * 290, 226), (sx * 236, 216)], fill="soft")
    p.star(0, 246, 12)
    p.line([(-120, 246), (-30, 246)], 1, "soft")
    p.line([(30, 246), (120, 246)], 1, "soft")


def m_abacus(p):  # "A result you can check by hand"
    p.panel(-230, -180, 230, 170, 200)
    p.rect(-230, -180, 230, 170, 3, r=10)
    p.rect(-216, -166, 216, 156, 0.9, "soft", r=6)
    p.line([(-216, -64), (216, -64)], 2.4)
    counts = [3, 1, 4, 2, 5]
    for i, c in enumerate(counts):
        x = -170 + i * 85
        p.line([(x, -166), (x, 156)], 1.4, "soft")
        p.ellipse(x - 28, -126, x + 28, -100, 2.2)
        for j in range(c):  # counted beads, pushed down
            y = 134 - j * 30
            gold = i == 4 and j == 0
            p.ellipse(x - 28, y - 13, x + 28, y + 13, 0 if gold else 2.2, fill="gold" if gold else None)
        for j in range(5 - c):  # resting beads, under the beam
            y = -40 + j * 30
            p.ellipse(x - 28, y - 13, x + 28, y + 13, 1.2, "soft")
    p.line([(130, 196), (160, 228), (236, 146)], 4.4)


def m_astrolabe(p):
    cx = -20
    for r, w, c in ((196, 2.8, None), (184, 1, "soft"), (130, 1.6, None), (70, 1.2, "soft")):
        p.circle(cx, 0, r, w, c)
    for k in range(72):
        a = math.radians(k * 5)
        ln = 12 if k % 6 == 0 else 5
        p.line([(cx + 184 * math.cos(a), 184 * math.sin(a)), (cx + (184 - ln) * math.cos(a), (184 - ln) * math.sin(a))], 1)
    for k in range(8):
        a = math.radians(k * 45)
        p.line([(cx + 70 * math.cos(a), 70 * math.sin(a)), (cx + 130 * math.cos(a), 130 * math.sin(a))], 0.9, "faint")
    p.star(cx, 0, 44, thin=0.22)
    p.circle(cx, 0, 7, 0, fill=C["night"])
    sx, sy = cx - 92, -92
    p.circle(sx, sy, 15, 1.8)
    for k in range(10):
        a = math.radians(k * 36)
        p.line([(sx + 21 * math.cos(a), sy + 21 * math.sin(a)), (sx + 31 * math.cos(a), sy + 31 * math.sin(a))], 1.4)
    for k in range(3):
        a = math.radians(k * 60)
        p.line([(cx + 92 - 24 * math.cos(a), 92 - 24 * math.sin(a)), (cx + 92 + 24 * math.cos(a), 92 + 24 * math.sin(a))], 1.8)
    p.ellipse(cx - 122, 64, cx - 68, 120, 1.8)
    p.line([(cx - 124, 122), (cx - 66, 62)], 1.2)
    p.line([(cx + 92, -64), (cx + 92, -124)], 1.8)
    p.arc(cx + 78, -112, 14, 270, 90, 1.8)
    p.arc(cx + 106, -100, 14, 90, 270, 1.8)
    p.circle(140, 40, 78, 0, fill=(255, 255, 255, 16))
    p.circle(140, 40, 88, 3.4)
    p.circle(140, 40, 78, 1, "soft")
    p.line(bez((90, -10), (100, -30), (130, -40), (160, -36), 12), 1.4, C["ivory"][:3] + (140,))


def m_lines(p):
    p.rect(-250, -170, 250, 170, 0, fill=(250, 248, 242, 18))
    for k in range(3):
        y = -100 + k * 100
        diamond(p, -200, y, 12, None if k == 2 else "soft")
        p.line([(-160, y + 12), (220, y + 12)], 1.8)
        p.line([(-160, y + 18), (220, y + 18)], 0.8, "faint")
        p.circle(224, y + 12, 4, 0, fill="gold")
    p.line(bez((-150, 96), (-80, 70), (40, 104), (150, 86), 30), 2.6)
    p.ellipse(-248, 66, -152, 134, 3.2)
    p.star(190, 40, 14)


MOTIFS = {k[2:]: v for k, v in globals().items() if k.startswith("m_")}


# ---------------------------------------------------------------- compose
def arch_masks(cx, top, bot, w):
    r = w / 2
    inner = blank("L")
    d = ImageDraw.Draw(inner)
    d.rectangle([(cx - r) * S, (top + r) * S, (cx + r) * S, bot * S], fill=255)
    d.ellipse([(cx - r) * S, top * S, (cx + r) * S, (top + 2 * r) * S], fill=255)
    out = blank("L")
    o = ImageDraw.Draw(out)
    for off, wd, it in ((0, 2.4, 230), (10, 1.0, 150), (-12, 0.9, 90)):
        rr = r + off
        o.arc([(cx - rr) * S, (top - off) * S, (cx + rr) * S, (top + 2 * r + off) * S], 180, 360, fill=it, width=int(wd * S))
        for sx in (-1, 1):
            o.line([((cx + sx * rr) * S, (top + r) * S), ((cx + sx * rr) * S, (bot + max(off, 0)) * S)], fill=it, width=int(wd * S))
    for i, (ext, hh) in enumerate(((18, 0), (34, 12), (50, 24))):
        o.line([((cx - r - ext) * S, (bot + 10 + hh) * S), ((cx + r + ext) * S, (bot + 10 + hh) * S)], fill=210 - i * 40, width=int(1.6 * S))
    k = 12
    o.polygon([(cx * S, (top - 24) * S), ((cx + k) * S, (top - 12) * S), (cx * S, top * S), ((cx - k) * S, (top - 12) * S)], fill=240)
    return out, inner


def render(spec, out_dir, seed=11):
    img = field(seed)
    col = blank()
    foil = blank("L")
    d = ImageDraw.Draw(col)
    fd = ImageDraw.Draw(foil)

    frame(foil)

    # centred wordmark with sparkles and a diamond rule
    wf = F("Arimo-SemiBold.ttf", 18)
    wm = "INTENTIONAL EMPIRE"
    wl = tracked_len(d, wm, wf, 7.5)
    tracked(fd, ((W * S - wl) / 2, 86 * S), wm, wf, 255, 7.5)
    sparkle(foil, W / 2 - wl / S / 2 - 22, 97, 9)
    sparkle(foil, W / 2 + wl / S / 2 + 22, 97, 9)
    fd.line([((W / 2 - 60) * S, 128 * S), ((W / 2 - 12) * S, 128 * S)], fill=200, width=int(1.2 * S))
    fd.line([((W / 2 + 12) * S, 128 * S), ((W / 2 + 60) * S, 128 * S)], fill=200, width=int(1.2 * S))
    fd.polygon([(W / 2 * S, 122 * S), ((W / 2 + 6) * S, 128 * S), (W / 2 * S, 134 * S), ((W / 2 - 6) * S, 128 * S)], fill=255)

    # centred headline: ivory, gold-foil italic accent, emerald accent
    toks = tokens(spec["headline"])
    maxw = (W - 2 * MX - 20) * S
    size = 88
    while True:
        fonts = {"plain": F("Fraunces-Bold.ttf", size), "mint": F("Fraunces-Bold.ttf", size),
                 "gold": F("Fraunces-BoldItalic.ttf", size)}
        lines = wrap(d, toks, fonts, maxw)
        if len(lines) <= 3 or size <= 56:
            break
        size -= 4
    y = 170 * S
    sp = d.textlength(" ", font=fonts["plain"])
    mint_mask = blank("L")
    md = ImageDraw.Draw(mint_mask)
    for ln in lines:
        lw = sum(d.textlength(w, font=fonts[s]) for w, s in ln) + sp * (len(ln) - 1)
        x = (W * S - lw) / 2
        for w, s in ln:
            if s == "gold":
                fd.text((x, y), w, font=fonts[s], fill=255)
            elif s == "mint":
                md.text((x, y), w, font=fonts[s], fill=255)
            else:
                d.text((x + 2 * S, y + 3 * S), w, font=fonts[s], fill=(0, 0, 0, 90))
                d.text((x, y), w, font=fonts[s], fill=C["ivory"])
            x += d.textlength(w, font=fonts[s]) + sp
        y += int(size * 1.1 * S)

    if spec.get("sub"):
        y += 22 * S
        sf = F("Arimo-Regular.ttf", 29)
        for ln in wrap_plain(d, spec["sub"], sf, (W - 2 * MX - 90) * S):
            d.text((W * S / 2, y), ln, font=sf, fill=C["mist"][:3] + (235,), anchor="ma")
            y += int(29 * 1.55 * S)

    # arch window
    top = y / S + 50
    bot = 1236
    aw = 650
    a_out, a_in = arch_masks(W / 2, top, bot, aw)
    interior = Image.new("RGBA", img.size, C["night"][:3] + (0,))
    interior.putalpha(a_in.point(lambda a: int(a * 0.55)))
    img.alpha_composite(interior)
    mcy = top + (bot - top) / 2 + 26
    rays = blank("L")
    rd = ImageDraw.Draw(rays)
    ox, oy = W / 2, bot + 40
    for k in range(37):
        a = math.radians(180 + k * 5)
        rd.line([(ox * S, oy * S), ((ox + 900 * math.cos(a)) * S, (oy + 900 * math.sin(a)) * S)], fill=34 if k % 2 else 18, width=int(1.2 * S))
    rosette(rays, W / 2, mcy, 200, 14, 9, inten=30)
    rosette(rays, W / 2, mcy, 126, 10, 7, n=10, inten=24)
    foil_onto(img, ImageChops.multiply(rays, a_in), bloom=0)
    light = blank("L")
    ImageDraw.Draw(light).ellipse([(W / 2 - 260) * S, (bot - 120) * S, (W / 2 + 260) * S, (bot + 60) * S], fill=90)
    lg = Image.new("RGBA", img.size, C["mint"][:3] + (0,))
    lg.putalpha(ImageChops.multiply(light.filter(ImageFilter.GaussianBlur(40 * S)), a_in))
    img.alpha_composite(lg)

    # motif, scaled to the window
    k = min(1.12, (aw - 70) / 520, (bot - top - 80) / 470)
    mfoil, mcol = blank("L"), blank()
    MOTIFS[spec["motif"]](Pen(mfoil, mcol, W / 2, mcy, k))
    img.alpha_composite(mcol)
    foil_onto(img, mfoil, bloom=0.5, blur=8)
    foil = ImageChops.lighter(foil, a_out)
    fd = ImageDraw.Draw(foil)

    for (sx, sy, sr) in ((W / 2 - aw / 2 - 28, top + 70, 16), (W / 2 + aw / 2 + 30, top + 160, 11),
                         (W / 2 + aw / 2 - 40, bot - 36, 9), (W / 2 - aw / 2 + 46, bot - 130, 7)):
        sparkle(foil, sx, sy, sr)
    dust(col, seed)

    # foot
    ry = 1310
    for i in range(int((W - 2 * MX) * S)):
        t = i / ((W - 2 * MX) * S)
        a = int(220 * math.sin(math.pi * t) ** 0.8)
        fd.point((MX * S + i, ry * S), fill=a)
        fd.point((MX * S + i, ry * S + 1), fill=a)
    tag, tsize, track = spec.get("tagline", "").upper(), 36, 6.5
    while True:  # shrink long product names to fit inside the frame
        tf = F("Fraunces-SemiBold.ttf", tsize)
        if tracked_len(d, tag, tf, track) <= (W - 2 * MX - 20) * S or tsize <= 22:
            break
        tsize -= 1
        track = max(3.0, track - 0.25)
    tracked(fd, (W * S / 2, (1332 + (36 - tsize) * 0.5) * S), tag, tf, 255, track, anchor_center=True)
    hf = F("Arimo-Regular.ttf", 18)
    handle = BRAND["handle"].upper()
    hl = tracked_len(d, handle, hf, 5.5) / S
    hx = W / 2 - (hl + 40) / 2
    fd.ellipse([hx * S, 1394 * S, (hx + 28) * S, 1422 * S], outline=230, width=int(1.4 * S))
    sparkle(foil, hx + 14, 1408, 9)
    tracked(d, ((hx + 40) * S, 1398 * S), handle, hf, C["mist"][:3] + (210,), 5.5)

    mg = Image.new("RGBA", img.size, C["mint"][:3] + (0,))
    mg.putalpha(mint_mask.filter(ImageFilter.GaussianBlur(10 * S)).point(lambda a: int(a * 0.45)))
    img.alpha_composite(mg)
    mt = Image.new("RGBA", img.size, C["mint"])
    mt.putalpha(mint_mask)
    img.alpha_composite(mt)
    img.alpha_composite(col)
    foil_onto(img, foil, bloom=0.4, blur=6)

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
    for i, s in enumerate(specs):
        if a.only and s["name"] != a.only:
            continue
        if s.get("motif") not in MOTIFS:
            sys.exit(f"Unknown motif {s.get('motif')!r}; choose from {sorted(MOTIFS)}")
        if re.search(r"\d", s.get("headline", "") + s.get("sub", "") + s.get("tagline", "")):
            print(f"WARNING: '{s['name']}' has numerals in its copy; the house style is numeral-free.", file=sys.stderr)
        print(render(s, a.out, seed=11 + i))


if __name__ == "__main__":
    main()
