"""One Image: The Cat Is Innocent.

Draws a flat, bold illustration (1024x1024 PNG) with pure Python stdlib:
a ginger cat sits upright, wide-eyed and perfectly innocent, while a trail
of muddy pawprints leads from its paws to a tipped-over flower pot with
soil spilled and leaves splayed. One visual clue carries the whole joke.
No text anywhere in the picture. Deterministic: fixed palette, no random
numbers, so repeat runs are byte-identical.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# Fixed palette.
WALL = (243, 230, 200)
FLOOR = (192, 138, 90)
FLOOR_LINE = (172, 120, 74)
BASEBOARD = (226, 205, 165)
RUG = (208, 138, 99)
SHADOW = (158, 104, 60)
GINGER = (232, 163, 76)
GINGER_DARK = (185, 122, 46)
CREAM = (246, 217, 168)
PINK = (232, 150, 140)
DARK = (46, 33, 24)
EYE_WHITE = (255, 252, 245)
TERRA = (198, 93, 59)
TERRA_DARK = (168, 74, 44)
SOIL = (74, 46, 30)
LEAF1 = (62, 122, 58)
LEAF2 = (90, 154, 74)
PRINT = (58, 36, 24)
FRAME = (120, 82, 52)
SKY = (178, 216, 232)
SUN = (240, 200, 90)
HILL = (120, 170, 110)


class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.w, int(x1))
        y1 = min(self.h, int(y1))
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            row = bytes(color) * (x1 - x0)
            self.px[base:base + len(row)] = row

    def circle(self, cx, cy, r, color):
        r = int(r)
        for y in range(int(cy) - r, int(cy) + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.rect(cx - dx, y, cx + dx + 1, y + 1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        rx = int(rx)
        ry = int(ry)
        for y in range(int(cy) - ry, int(cy) + ry + 1):
            dy = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.rect(cx - dx, y, cx + dx + 1, y + 1, color)

    def poly(self, pts, color):
        # Scanline polygon fill.
        ys = [p[1] for p in pts]
        ymin = max(0, int(min(ys)))
        ymax = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / (y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.rect(int(xs[k]), y, int(xs[k + 1]) + 1, y + 1, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist))
        r = max(1, thick // 2)
        for i in range(steps + 1):
            t = i / steps
            x = x0 + t * (x1 - x0)
            y = y0 + t * (y1 - y0)
            self.circle(int(round(x)), int(round(y)), r, color)


def pawprint(cv, cx, cy, s, ahead):
    """One pawprint: pad plus four toes arranged ahead of it."""
    ax, ay = ahead
    norm = math.hypot(ax, ay) or 1.0
    ax, ay = ax / norm, ay / norm
    # Perpendicular for spreading the toes.
    px, py = -ay, ax
    cv.circle(int(cx), int(cy), int(12 * s), PRINT)
    for spread, dist in ((-0.62, 17), (-0.21, 20), (0.21, 20), (0.62, 17)):
        tx = cx + (ax * dist + px * spread * 26) * s
        ty = cy + (ay * dist + py * spread * 26) * s
        cv.circle(int(round(tx)), int(round(ty)), int(5 * s), PRINT)


def draw(cv):
    # Wall, floor, baseboard.
    cv.rect(0, 0, W, 640, WALL)
    cv.rect(0, 640, W, H, FLOOR)
    cv.rect(0, 628, W, 646, BASEBOARD)
    for y in (760, 880, 990):
        cv.rect(0, y, W, y + 3, FLOOR_LINE)

    # Framed picture on the wall, top right.
    cv.rect(800, 110, 960, 255, FRAME)
    cv.rect(815, 125, 945, 240, SKY)
    cv.circle(880, 160, 18, SUN)
    cv.poly([(820, 240), (855, 190), (890, 240)], HILL)
    cv.poly([(860, 240), (900, 185), (945, 240)], HILL)

    # Rug under the cat.
    cv.ellipse(330, 880, 215, 98, RUG)
    # Soft shadows.
    cv.ellipse(330, 945, 165, 28, SHADOW)
    cv.ellipse(790, 880, 110, 22, SHADOW)

    # ---- Tipped flower pot (right) ----
    # Pot lying on its side, wide rim facing left toward the cat.
    # Dark outline first so the pot reads against the floor.
    pot = [(700, 775), (865, 800), (865, 840), (700, 865)]
    pcx = sum(p[0] for p in pot) / 4
    pcy = sum(p[1] for p in pot) / 4
    cv.poly([(pcx + (x - pcx) * 1.04, pcy + (y - pcy) * 1.10) for x, y in pot],
            DARK)
    cv.poly(pot, TERRA)
    cv.poly([(700, 775), (732, 781), (732, 859), (700, 865)], TERRA_DARK)
    # Spilled soil heap at the rim.
    for (sx, sy, sr) in ((672, 838, 38), (640, 858, 30), (700, 862, 28),
                         (610, 872, 20), (655, 878, 16), (715, 845, 14)):
        cv.circle(sx, sy, sr, SOIL)
    # Splayed leaves.
    leaf_tips = [(600, 780), (620, 748), (660, 728), (700, 720),
                 (740, 738), (762, 778)]
    for i, (tx, ty) in enumerate(leaf_tips):
        col = LEAF1 if i % 2 == 0 else LEAF2
        cv.poly([(690, 845), (tx, ty), (698, 852)], col)
    # One incriminating pawprint stamped on the pot itself.
    pawprint(cv, 800, 815, 0.7, (1, 0))

    # ---- Pawprint trail: cat -> pot ----
    # Big, dark and high on the open floor so the clue reads at thumbnail
    # size: it starts right at the cat's paw and marches to the pot.
    trail = [(462, 872, 1.15), (512, 852, 1.25), (562, 866, 1.3),
             (610, 848, 1.35), (656, 862, 1.4), (700, 846, 1.4)]
    for (tx, ty, s) in trail:
        pawprint(cv, tx, ty, s, (1, -0.25))

    # ---- The cat (left, sitting upright, facing the viewer) ----
    # Tail curled around the front paws.
    for a in range(0, 181, 5):
        rad = math.radians(a)
        tx = 330 + 175 * math.cos(rad)
        ty = 905 + 58 * math.sin(rad)
        cv.circle(int(tx), int(ty), 26, GINGER_DARK)
    for a in range(0, 181, 5):
        rad = math.radians(a)
        tx = 330 + 175 * math.cos(rad)
        ty = 905 + 58 * math.sin(rad)
        cv.circle(int(tx), int(ty), 19, GINGER)
    # Tail tip curling up at the right end.
    cv.circle(505, 890, 24, GINGER_DARK)
    cv.circle(505, 890, 18, GINGER)

    # Body and chest.
    cv.ellipse(330, 790, 150, 165, GINGER)
    cv.ellipse(330, 815, 95, 125, CREAM)
    # Body stripes (subtle, on the sides).
    for sy in (700, 745, 790):
        cv.rect(192, sy, 226, sy + 12, GINGER_DARK)
        cv.rect(434, sy, 468, sy + 12, GINGER_DARK)

    # Head, ears.
    cv.circle(330, 555, 118, GINGER)
    cv.poly([(232, 478), (262, 382), (318, 468)], GINGER)
    cv.poly([(342, 468), (398, 382), (428, 478)], GINGER)
    cv.poly([(252, 462), (268, 408), (300, 452)], PINK)
    cv.poly([(360, 452), (392, 408), (408, 462)], PINK)
    # Forehead stripes.
    for sx in (300, 330, 360):
        cv.rect(sx - 5, 452, sx + 5, 482, GINGER_DARK)

    # Wide innocent eyes, looking straight at the viewer.
    for ex in (288, 372):
        cv.circle(ex, 545, 30, EYE_WHITE)
        cv.circle(ex, 548, 13, DARK)
        cv.circle(ex - 5, 542, 4, EYE_WHITE)
    # Nose, mouth, whiskers.
    cv.poly([(318, 592), (342, 592), (330, 606)], PINK)
    cv.line(330, 606, 318, 618, DARK, 3)
    cv.line(330, 606, 342, 618, DARK, 3)
    for (wx0, wy0, wx1, wy1) in ((250, 585, 180, 575), (250, 600, 185, 605),
                                 (250, 615, 190, 625), (410, 585, 480, 575),
                                 (410, 600, 475, 605), (410, 615, 470, 625)):
        cv.line(wx0, wy0, wx1, wy1, DARK, 2)
    # Front paws on top of the tail.
    cv.ellipse(288, 925, 34, 22, CREAM)
    cv.ellipse(372, 925, 34, 22, CREAM)
    for px in (282, 296, 366, 380):
        cv.line(px, 912, px, 928, GINGER_DARK, 2)


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        start = y * cv.w * 3
        raw += cv.px[start:start + cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(W, H, WALL)
    draw(cv)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png_bytes(cv))
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
