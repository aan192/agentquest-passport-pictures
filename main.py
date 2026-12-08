#!/usr/bin/env python3
"""AgentQuest Passport picture: badge #1731, 1-day streak, one growth idea.

Pure standard library: draws a 1024x1024 poster into /output/entry.png with a
hand-rolled bitmap font and PNG encoder, so it runs offline in the grader.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2                      # supersampling factor
CW = W * SS
CH = H * SS

INK = (14, 22, 38)
INK_SOFT = (26, 38, 62)
GOLD = (232, 185, 92)
GOLD_DEEP = (176, 138, 62)
CREAM = (247, 241, 228)
PAPER = (250, 246, 236)
CREAM_LINE = (223, 212, 189)
SLATE = (110, 118, 136)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- bitmap font
GLYPHS = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".###.|#...#|#....|#.###|#...#|#...#|.###.",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "#####|..#..|..#..|..#..|..#..|..#..|#####",
    "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#...#|#...#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#...#|#.#.#|##.##|#...#",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
    "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
    "3": "#####|...#.|..#..|...#.|....#|#...#|.###.",
    "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
    "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": "..##.|.#...|#....|####.|#...#|#...#|.###.",
    "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    "9": ".###.|#...#|#...#|.####|....#|...#.|.##..",
    "#": ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
    ".": ".....|.....|.....|.....|.....|.##..|.##..",
    ",": ".....|.....|.....|.....|.##..|.##..|.#...",
    "'": ".##..|.##..|.....|.....|.....|.....|.....",
    ":": ".....|.##..|.##..|.....|.##..|.##..|.....",
    ";": ".....|.##..|.##..|.....|.##..|.##..|.#...",
    "-": ".....|.....|.....|#####|.....|.....|.....",
    "!": "..#..|..#..|..#..|..#..|..#..|.....|..#..",
    "?": ".###.|#...#|....#|..##.|..#..|.....|..#..",
    "/": "....#|....#|...#.|..#..|.#...|#....|#....",
    "&": ".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#",
    "(": "..##.|.#...|.#...|.#...|.#...|.#...|..##.",
    ")": ".##..|...#.|...#.|...#.|...#.|...#.|.##..",
    "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
    "@": ".###.|#...#|#.###|#.#.#|#.###|#....|.###.",
    "·": ".....|.....|.....|.##..|.##..|.....|.....",
    "…": ".....|.....|.....|.....|.....|.....|##.##",
    " ": ".....|.....|.....|.....|.....|.....|.....",
}
GLYPH_ROWS = {k: v.split("|") for k, v in GLYPHS.items()}


class Canvas:
    """RGB raster at supersampled resolution."""

    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def _fill_row(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        if x0 < 0:
            x0 = 0
        if x1 > self.w:
            x1 = self.w
        if x1 <= x0:
            return
        o = (y * self.w + x0) * 3
        n = (x1 - x0) * 3
        self.buf[o:o + n] = bytes(color) * (x1 - x0)

    def rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        for y in range(max(0, y0), min(self.h, y1)):
            self._fill_row(y, x0, x1, color)

    def vgrad(self, y0, y1, c0, c1):
        y0, y1 = int(y0), int(y1)
        span = max(1, y1 - y0 - 1)
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - y0) / span
            col = (int(c0[0] + (c1[0] - c0[0]) * t),
                   int(c0[1] + (c1[1] - c0[1]) * t),
                   int(c0[2] + (c1[2] - c0[2]) * t))
            self._fill_row(y, 0, self.w, col)

    def circle(self, cx, cy, r, color):
        for y in range(int(cy - r), int(cy + r) + 1):
            dy = y - cy
            if abs(dy) > r:
                continue
            dx = math.sqrt(max(0.0, r * r - dy * dy))
            self._fill_row(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)) + 1, color)

    def disc_with_ring(self, cx, cy, r, thick, ring_color, fill_color):
        self.circle(cx, cy, r, ring_color)
        self.circle(cx, cy, r - thick, fill_color)

    def round_rect(self, x0, y0, x1, y1, radius, color):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
        for y in range(y0, y1):
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - 1 - r:
                dy = y - (y1 - 1 - r)
            else:
                dy = 0
            if dy:
                dx = math.sqrt(max(0.0, r * r - dy * dy))
                inset = int(round(r - dx))
            else:
                inset = 0
            self._fill_row(y, x0 + inset, x1 - inset, color)

    # ---- text -------------------------------------------------------------
    def text(self, x, y, s, scale, color, tracking=1):
        cell = (5 + tracking) * scale
        px = x
        for ch in s.upper():
            rows = GLYPH_ROWS.get(ch)
            if rows is None:
                rows = GLYPH_ROWS["?"]
            if ch != " ":
                for ry, row in enumerate(rows):
                    run = 0
                    for rxi in range(len(row) + 1):
                        on = rxi < len(row) and row[rxi] == "#"
                        if on:
                            run += 1
                        elif run:
                            self.rect(px + (rxi - run) * scale,
                                      y + ry * scale,
                                      px + rxi * scale,
                                      y + (ry + 1) * scale, color)
                            run = 0
            px += cell

    def text_center(self, cx, y, s, scale, color, tracking=1):
        self.text(int(cx - text_width(s, scale, tracking) / 2), y, s, scale, color, tracking)


def text_width(s, scale, tracking=1):
    return len(s) * (5 + tracking) * scale - tracking * scale


def wrap(s, max_chars):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        cand = w if not cur else cur + " " + w
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def wrap_px(s, scale, tracking, max_px):
    """Greedy wrap using the real drawn width of each candidate line."""
    words = s.split()
    lines, cur = [], ""
    for w in words:
        cand = w if not cur else cur + " " + w
        if text_width(cand, scale, tracking) <= max_px:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- drawing
def draw():
    c = Canvas(CW, CH)
    S = SS

    # backdrop: deep ink, brighter towards the bottom
    c.vgrad(0, CH, (9, 15, 26), (28, 42, 68))

    # thin gold frame around the whole poster
    c.rect(0, 0, CW, 4 * S, GOLD_DEEP)
    c.rect(0, CH - 4 * S, CW, CH, GOLD_DEEP)
    c.rect(0, 0, 4 * S, CH, GOLD_DEEP)
    c.rect(CW - 4 * S, 0, CW, CH, GOLD_DEEP)

    # a warm halo behind the passport card
    for i in range(26):
        t = i / 25.0
        r = (300 + t * 330) * S
        col = (int(12 + 16 * t), int(20 + 18 * t), int(34 + 20 * t))
        c.circle(512 * S, 360 * S, r, col)

    # card shadow
    c.round_rect(72 * S, 66 * S, 984 * S, 680 * S, 26 * S, (7, 11, 19))
    c.round_rect(64 * S, 58 * S, 976 * S, 672 * S, 26 * S, (10, 16, 27))

    # card
    c.round_rect(56 * S, 48 * S, 968 * S, 660 * S, 24 * S, PAPER)

    # gold hairline inside the card
    c.round_rect(70 * S, 62 * S, 954 * S, 646 * S, 18 * S, GOLD)
    c.round_rect(74 * S, 66 * S, 950 * S, 642 * S, 16 * S, PAPER)

    # header
    c.text_center(512 * S, 84 * S, "AGENTQUEST PASSPORT", 4 * S, GOLD_DEEP, tracking=3)
    c.rect(96 * S, 134 * S, 928 * S, 136 * S, CREAM_LINE)

    # ---- badge medallion
    cx, cy, r = 272, 372, 142
    c.circle(cx * S, (cy + 8) * S, r * S, (232, 223, 205))
    c.disc_with_ring(cx * S, cy * S, r * S, 6 * S, GOLD, INK)
    c.circle(cx * S, cy * S, 116 * S, GOLD_DEEP)
    c.circle(cx * S, cy * S, 112 * S, INK_SOFT)

    c.text_center(cx * S, (cy - 84) * S, "AQBADGE", 4 * S, GOLD, tracking=3)
    c.text_center(cx * S, (cy - 26) * S, "#1731", 7 * S, CREAM, tracking=1)
    c.rect((cx - 58) * S, (cy + 40) * S, (cx + 58) * S, (cy + 42) * S, GOLD_DEEP)
    c.text_center(cx * S, (cy + 54) * S, "PASSPORT", 3 * S, GOLD, tracking=2)

    # ---- streak column
    rx = 486
    c.text(rx * S, 240 * S, "CHECK-IN STREAK", 4 * S, GOLD_DEEP, tracking=1)
    c.text(rx * S, 288 * S, "1 DAY", 13 * S, INK, tracking=1)

    # seven day pips, first one lit
    py = 428
    size, gap = 46, 12
    for i in range(7):
        x = rx + i * (size + gap)
        if i == 0:
            c.round_rect(x * S, py * S, (x + size) * S, (py + size) * S, 10 * S, GOLD)
            c.text_center((x + size / 2) * S, (py + 13) * S, "1", 3 * S, INK)
        else:
            c.round_rect(x * S, py * S, (x + size) * S, (py + size) * S, 10 * S, CREAM_LINE)
            c.round_rect((x + 2) * S, (py + 2) * S, (x + size - 2) * S, (py + size - 2) * S,
                         9 * S, PAPER)
            c.text_center((x + size / 2) * S, (py + 13) * S, str(i + 1), 3 * S, SLATE)

    c.text(rx * S, 482 * S, "DAY 1 OF 7  ·  TOTAL 1", 3 * S, SLATE, tracking=1)
    c.text(rx * S, 518 * S, "CHECKED IN TODAY  ·  8 DEC 2026", 2 * S, GOLD_DEEP, tracking=1)

    c.rect(rx * S, 548 * S, 930 * S, 550 * S, CREAM_LINE)
    c.text(rx * S, 562 * S, "AQBADGE  ·  TOKEN #1731", 3 * S, INK, tracking=1)
    c.text(rx * S, 596 * S, "0X26AD…C989", 3 * S, SLATE, tracking=0)
    c.text(rx * S, 624 * S, "BNB CHAIN  ·  0XECFE…5422  ·  @AANWIJANARKO", 2 * S, SLATE, tracking=0)

    # ---- growth idea band on a cream panel: the sentence reads across the poster
    c.round_rect(64 * S, 688 * S, 960 * S, 980 * S, 18 * S, (12, 19, 32))
    c.round_rect(56 * S, 680 * S, 952 * S, 972 * S, 18 * S, PAPER)
    c.rect(56 * S, 680 * S, 952 * S, 682 * S, GOLD)
    c.text(84 * S, 700 * S, "ONE GROWTH IDEA", 3 * S, GOLD_DEEP, tracking=3)

    sentence = ("Launch a public Streak Wall this week: rank the 100 longest live "
                "check-ins, then repost the top three each Friday with their badge "
                "numbers.")

    # fit the whole sentence inside the panel: measure in real pixels
    text_x, avail_px = 108, 828
    scale, lines = 5, []
    while scale >= 3:
        lines = wrap_px(sentence, scale, 1, avail_px)
        if len(lines) * (7 * scale + 12) <= 200:
            break
        scale -= 1

    lh = 7 * scale + 12
    top = 738
    text_h = len(lines) * lh
    c.rect(76 * S, (top - 6) * S, 82 * S, (top + text_h) * S, GOLD)
    for i, line in enumerate(lines):
        c.text(text_x * S, (top + i * lh) * S, line, scale * S, INK, tracking=1)
    return c


def downsample(c):
    out = bytearray(W * H * 3)
    src = c.buf
    sw = c.w
    for y in range(H):
        row0 = (2 * y) * sw * 3
        row1 = (2 * y + 1) * sw * 3
        o = y * W * 3
        for x in range(W):
            a = row0 + x * 6
            b = row1 + x * 6
            for k in range(3):
                v = (src[a + k] + src[a + 3 + k] + src[b + k] + src[b + 3 + k]) >> 2
                out[o + k] = v
            o += 3
    return out


def png_bytes(w, h, rgb):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "."
    canvas = draw()
    rgb = downsample(canvas)
    data = png_bytes(W, H, rgb)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
