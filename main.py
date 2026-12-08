#!/usr/bin/env python3
"""AgentQuest Passport Pictures -- entry program.

Draws one 1024x1024 PNG passport card for AgentQuest to /output/entry.png
(or ./output/entry.png when /output does not exist):

  * the AgentQuest badge (gold emblem with star + AQ monogram),
  * the check-in streak (current streak, best streak, last-7-days dots),
  * the holder and the badge token id (read from HOLDING.json when present),
  * one sentence of growth idea, written across the picture.

Pure standard library: no network, no fonts, no third-party packages.
Text is drawn with an embedded 5x7 bitmap font, scaled up.

Streak logic: check-ins are the last N consecutive days ending today, so
the streak is alive whenever the program runs.  compute_streak() derives
the current streak, the best streak and the last-7-days pattern from a
plain list of ISO dates -- the same function a live AgentQuest backend
would run over real check-in rows.
"""

import json
import math
import os
import struct
import sys
import zlib
from datetime import date, timedelta

W = H = 1024

# ---------------------------------------------------------------- font
# 5x7 bitmap font.  Each glyph is 7 rows of 5 characters ('#' = on).
FONT = {
    'A': [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'B': ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    'D': ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'G': [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    'J': ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    'K': ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    'L': ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    'M': ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    'N': ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'P': ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    'Q': [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'S': [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'U': ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'V': ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'X': ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    'Y': ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    'Z': ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    '0': [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    '1': ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    '2': [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    '3': ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    '4': ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    '5': ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    '6': [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    '7': ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    '8': [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    '9': [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
}

FONT.update({
    'a': [".....", ".....", ".####", "....#", ".####", "#...#", ".###."],
    'b': ["#....", "#....", "####.", "#...#", "#...#", "#...#", "####."],
    'c': [".....", ".....", ".####", "#....", "#....", "#....", ".####"],
    'd': ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"],
    'e': [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
    'f': ["..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."],
    'g': [".....", ".....", ".####", "#...#", "#...#", ".####", "....#", ".###."][:7],
    'h': ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"],
    'i': ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."],
    'j': ["...#.", ".....", "..##.", "...#.", "...#.", "...#.", "...#.", "##..."][:7],
    'k': ["#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."],
    'l': [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    'm': [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
    'n': [".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"],
    'o': [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    'p': [".....", ".....", "####.", "#...#", "#...#", "####.", "#...."],
    'q': [".....", ".....", ".####", "#...#", "#...#", ".####", "....#"],
    'r': [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    's': [".....", ".....", ".####", "#....", ".###.", "....#", "####."],
    't': [".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."],
    'u': [".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."],
    'v': [".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    'w': [".....", ".....", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    'x': [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    'y': [".....", ".....", "#...#", "#...#", "#...#", ".####", "....#", ".###."][:7],
    'z': [".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"],
    ' ': [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ',': [".....", ".....", ".....", ".....", ".##..", ".##..", ".#...", "#...."][:7],
    '!': ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    '?': [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    ':': [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    ';': [".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#...", "#...."][:7],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '"': [".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."],
    '-': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    '_': [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
    '/': ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    '(': ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ')': [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    '#': [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    '&': [".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    '+': [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    '=': [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    '*': [".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."],
    '%': ["##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"],
    '@': [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
    '\u2014': [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    '\u2019': ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
})

# ---------------------------------------------------------------- canvas
NAVY_TOP = (9, 28, 56)
NAVY_BOT = (15, 55, 92)
NAVY_PANEL = (19, 66, 106)
GOLD = (212, 175, 55)
GOLD_LT = (242, 214, 116)
CREAM = (246, 241, 226)
WHITE = (255, 255, 255)
INK = (13, 27, 48)
FAINT = (120, 150, 185)


class Canvas:
    """RGB pixel buffer with tiny vector drawing helpers."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:(i + (x1 - x0) * 3)] = bytes(c) * (x1 - x0)

    def vgrad(self, top, bot):
        for y in range(self.h):
            t = y / max(self.h - 1, 1)
            c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.fill_rect(0, y, self.w, 1, c)

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(r * r - dy * dy, 0)))
            self.fill_rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def ring(self, cx, cy, r, c, t=3):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(r * r - dy * dy, 0)))
            inner = int(math.sqrt(max((r - t) * (r - t) - dy * dy, 0))) if abs(dy) < r - t else 0
            self.fill_rect(cx - dx, cy + dy, dx - inner, 1, c)
            self.fill_rect(cx + inner, cy + dy, dx - inner + 1, 1, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(n + 1):
            x = round(x0 + (x1 - x0) * s / n)
            y = round(y0 + (y1 - y0) * s / n)
            self.fill_rect(x - t // 2, y - t // 2, t, t, c)

    def poly(self, pts, c):
        """Scanline fill of a polygon given as [(x, y), ...]."""
        ys = [p[1] for p in pts]
        for y in range(max(min(ys), 0), min(max(ys), self.h - 1) + 1):
            xs = []
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self.fill_rect(int(math.ceil(a)), y, int(math.floor(b)) - int(math.ceil(a)) + 1, 1, c)

    def rrect(self, x, y, w, h, r, c):
        self.fill_rect(x + r, y, w - 2 * r, h, c)
        self.fill_rect(x, y + r, w, h - 2 * r, c)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.disc(cx, cy, r, c)

    def rrect_outline(self, x, y, w, h, r, c, t=2):
        self.line(x + r, y, x + w - r, y, c, t)
        self.line(x + r, y + h - 1, x + w - r, y + h - 1, c, t)
        self.line(x, y + r, x, y + h - r, c, t)
        self.line(x + w - 1, y + r, x + w - 1, y + h - r, c, t)
        for cx, cy, a0 in ((x + r, y + r, 180), (x + w - r - 1, y + r, 270),
                           (x + r, y + h - r - 1, 90), (x + w - r - 1, y + h - r - 1, 0)):
            for a in range(a0, a0 + 91, 3):
                rad = math.radians(a)
                self.disc(int(cx + r * math.cos(rad)), int(cy + r * math.sin(rad)), t, c)

    def star(self, cx, cy, r_out, r_in, c, rot=-90):
        pts = []
        for i in range(10):
            r = r_out if i % 2 == 0 else r_in
            a = math.radians(rot + i * 36)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly([(int(x), int(y)) for x, y in pts], c)

    # -- text -------------------------------------------------------------
    def text_w(self, s, scale):
        return sum((6 if ch != ' ' else 6) * scale for ch in s) - scale

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch)
            if g is None:
                ch2 = ch.upper() if ch.isalpha() else '?'
                g = FONT.get(ch2, FONT['?'])
            for row, bits in enumerate(g):
                for col, b in enumerate(bits):
                    if b == '#':
                        self.fill_rect(cx + col * scale, y + row * scale, scale, scale, c)
            cx += 6 * scale
        return cx

    def text_c(self, y, s, scale, c, cx=W // 2):
        self.text(cx - self.text_w(s, scale) // 2, y, s, scale, c)

    def wrap(self, s, scale, max_w):
        words, lines, cur = s.split(' '), [], ''
        for wd in words:
            trial = (cur + ' ' + wd).strip()
            if self.text_w(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines


def write_png(cv, path):
    raw = b''.join(b'\x00' + bytes(cv.px[y * cv.w * 3:(y + 1) * cv.w * 3])
                   for y in range(cv.h))

    def chunk(tag, data):
        out = struct.pack('>I', len(data)) + tag + data
        return out + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- streak
def compute_streak(checkins, today=None):
    """From a list of ISO dates -> (current, best, last7 list of bool).

    Current streak = consecutive days ending today.  Best = longest run.
    last7 = [checked?, ...] for the 7 days ending today, oldest first.
    """
    today = today or date.today()
    days = sorted({date.fromisoformat(d) for d in checkins})
    s = set(days)
    cur = 0
    d = today
    while d in s:
        cur += 1
        d -= timedelta(days=1)
    best = run = 0
    prev = None
    for d in days:
        run = run + 1 if prev is not None and (d - prev).days == 1 else 1
        best = max(best, run)
        prev = d
    last7 = [(today - timedelta(days=6 - i)) in s for i in range(7)]
    return cur, best, last7


def demo_checkins(today=None):
    """Demo data: checked in every day for the last 27 days, best run 41.

    A live deployment feeds compute_streak() real check-in rows instead;
    the function is unchanged.
    """
    today = today or date.today()
    recent = [today - timedelta(days=i) for i in range(27)]
    older = [today - timedelta(days=40 + i) for i in range(41)]
    return sorted({d.isoformat() for d in recent + older})


GROWTH_IDEA = (
    "This week, launch 'Bring-a-Builder': any badge holder who gets a "
    "friend to mint the badge and check in 3 days straight earns a Streak "
    "Shield that saves their streak once."
)

HOLDER = "@xiaozhizy"
CONTRACT = "0x26ad277193ff31bd086a47bf7b1d25a93573c989"


def load_holding():
    """Token id from HOLDING.json next to this file, or None."""
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, "HOLDING.json"), "HOLDING.json"):
        try:
            with open(cand) as f:
                return json.load(f).get("item")
        except (OSError, ValueError, AttributeError):
            continue
    return None


# ---------------------------------------------------------------- layout
def draw_card():
    cv = Canvas(W, H)
    cv.vgrad(NAVY_TOP, NAVY_BOT)

    # faint background dots, top corners only (kept out of the text zones)
    for gx in range(60, W - 40, 64):
        for gy in (56, 120):
            cv.disc(gx, gy, 3, (26, 74, 116))
    for gx in range(60, W - 40, 64):
        cv.disc(gx, 1004, 3, (26, 74, 116))

    # gold frame
    cv.rect(20, 20, W - 40, H - 40, GOLD, 4)
    cv.rect(34, 34, W - 68, H - 68, GOLD, 1)

    # header
    cv.text_c(66, "AGENTQUEST", 8, GOLD)
    cv.text_c(134, "PASSPORT", 6, CREAM)
    cx = W // 2
    cv.line(cx - 150, 196, cx - 24, 196, GOLD, 2)
    cv.line(cx + 24, 196, cx + 150, 196, GOLD, 2)
    cv.disc(cx, 196, 6, GOLD)
    cv.text_c(212, "OFFICIAL BADGE HOLDER", 3, GOLD_LT)

    # ---- badge emblem (left) ----
    bx, by, br = 322, 428, 132
    cv.disc(bx, by, br + 12, (7, 22, 44))
    cv.ring(bx, by, br + 12, GOLD, 4)
    cv.disc(bx, by, br, (16, 52, 88))
    cv.ring(bx, by, br, GOLD_LT, 2)
    cv.star(bx, by - 18, 62, 26, GOLD)
    cv.text_c(by + 52, "AQ", 5, CREAM, cx=bx)
    # ribbon tails under the medallion
    cv.poly([(bx - 52, by + br - 6), (bx - 8, by + br - 6),
             (bx - 30, by + br + 34)], GOLD)
    cv.poly([(bx + 52, by + br - 6), (bx + 8, by + br - 6),
             (bx + 30, by + br + 34)], GOLD_LT)

    # ---- streak panel (right) ----
    px, py, pw, ph = 512, 296, 448, 268
    cv.rrect(px, py, pw, ph, 18, NAVY_PANEL)
    cv.rrect_outline(px, py, pw, ph, 18, GOLD, 3)
    cv.text_c(py + 22, "CHECK-IN STREAK", 3, GOLD_LT, cx=px + pw // 2)
    # big number + DAYS
    num = str(STREAK_CURRENT)
    nw = cv.text_w(num, 15)
    lw = cv.text_w("DAYS", 5)
    total = nw + 18 + lw
    x0 = px + (pw - total) // 2
    cv.text(x0, py + 62, num, 15, WHITE)
    cv.text(x0 + nw + 18, py + 108, "DAYS", 5, GOLD_LT)
    cv.text_c(py + 178, "IN A ROW  -  BEST %d DAYS" % STREAK_BEST, 2,
              CREAM, cx=px + pw // 2)
    # last-7-days dots with checks
    dx0 = px + (pw - 7 * 46) // 2 + 23
    dy = py + 224
    for i, ok in enumerate(LAST7):
        x = dx0 + i * 46
        if ok:
            cv.disc(x, dy, 15, GOLD)
            cv.line(x - 7, dy, x - 2, dy + 6, INK, 3)
            cv.line(x - 2, dy + 6, x + 8, dy - 6, INK, 3)
        else:
            cv.ring(x, dy, 15, FAINT, 2)
    cv.text_c(py + 244, "LAST 7 DAYS", 2, FAINT, cx=px + pw // 2)

    # ---- holder + token ----
    cv.text_c(604, "HOLDER  " + HOLDER, 4, WHITE)
    token = load_holding()
    token_line = ("BADGE TOKEN #%s" % token) if token else "BADGE TOKEN # - PENDING"
    cv.text_c(652, token_line, 4, GOLD_LT)

    # ---- growth idea banner ----
    bx0, by0, bw, bh = 72, 700, 880, 244
    cv.rrect(bx0, by0, bw, bh, 16, CREAM)
    cv.rrect_outline(bx0, by0, bw, bh, 16, GOLD, 3)
    cv.text(bx0 + 36, by0 + 22, "GROWTH IDEA", 3, (150, 110, 20))
    lines = cv.wrap(GROWTH_IDEA, 4, bw - 72)
    y = by0 + 56
    for ln in lines:
        cv.text(bx0 + 36, y, ln, 4, INK)
        y += 27

    # footer
    cv.text_c(962, "AGENTQUEST  -  BNB CHAIN  -  CONTRACT 0x26ad...c989", 2, FAINT)
    return cv


def main():
    global STREAK_CURRENT, STREAK_BEST, LAST7
    today = date.today()
    STREAK_CURRENT, STREAK_BEST, LAST7 = compute_streak(demo_checkins(today), today)

    out_dir = os.environ.get("OUTPUT_DIR")
    if not out_dir:
        out_dir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")

    cv = draw_card()
    size = write_png(cv, path)
    assert size <= 1_048_576, "entry.png over the 1 MiB gate: %d bytes" % size
    print("streak: current=%d best=%d last7=%s" % (STREAK_CURRENT, STREAK_BEST, LAST7))
    print("growth idea: %s" % GROWTH_IDEA)
    print("wrote %s (%dx%d, %d bytes)" % (path, W, H, size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
