#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy.

A proud orange tabby sits beside the flowerpot it has clearly just
knocked over.  Pure standard library: the picture is rasterised by
hand at 2048x2048, box-downsampled to 1024x1024 and encoded as PNG
with zlib/struct.  No words anywhere in the image.
"""

import math
import os
import struct
import zlib

SS = 2                      # supersample factor
SIZE = 1024
W = SIZE * SS
H = SIZE * SS

# palette -------------------------------------------------------------
INK = (58, 36, 24)          # dark brown outline
CREAM_WALL = (247, 232, 200)
WALL_SHADE = (238, 218, 178)
FLOOR = (46, 139, 122)
FLOOR_DARK = (37, 116, 102)
FLOOR_LINE = (34, 105, 92)
WINDOW_GLASS = (191, 227, 232)
WINDOW_FRAME = (122, 79, 50)
CAT = (242, 145, 52)        # orange tabby
CAT_DARK = (199, 102, 30)   # stripes
CAT_LIGHT = (255, 183, 92)
CREAM = (255, 243, 219)     # muzzle / chest / paws
PINK = (244, 141, 155)
PINK_DARK = (222, 104, 124)
WHITE = (255, 255, 250)
POT = (198, 93, 51)         # terracotta
POT_LIGHT = (217, 119, 66)
POT_DARK = (158, 66, 36)
SOIL = (107, 68, 41)
SOIL_DARK = (62, 38, 22)
SOIL_PRINT = (43, 25, 13)
LEAF = (62, 156, 74)
LEAF_DARK = (40, 116, 54)
LEAF_LIGHT = (96, 188, 96)
TAPE_YELLOW = (250, 199, 44)
BLACK = (30, 26, 24)


class Canvas:
    """Tiny RGB rasteriser working in logical 1024-space."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    # -- low level -----------------------------------------------------
    def span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.buf[start:start + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, col):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(y, x0 * SS, x1 * SS - 1, col)

    # -- filled shapes ---------------------------------------------------
    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0 = max(0, int(cy - ry))
        y1 = min(H - 1, int(cy + ry))
        for y in range(y0, y1 + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self.span(y, cx - dx, cx + dx, col)

    def poly(self, pts, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        edges = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if y0 == y1:
                continue
            if y0 > y1:
                x0, y0, x1, y1 = x1, y1, x0, y0
            edges.append((y0, y1, x0, (x1 - x0) / (y1 - y0)))
        if not edges:
            return
        ymin = max(0, int(math.ceil(min(e[0] for e in edges))))
        ymax = min(H - 1, int(math.floor(max(e[1] for e in edges))))
        buckets = {}
        for e in edges:
            buckets.setdefault(max(ymin, int(math.ceil(e[0]))), []).append(e)
        active = []
        for y in range(ymin, ymax + 1):
            active.extend(buckets.get(y, ()))
            active = [e for e in active if e[1] > y]
            xs = sorted(e[2] + e[3] * (y + 0.5 - e[0]) for e in active)
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col)

    def rot_ellipse(self, cx, cy, rx, ry, deg, col, seg=56):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(seg):
            t = 2.0 * math.pi * i / seg
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.poly(pts, col)

    # -- strokes ---------------------------------------------------------
    def line(self, p1, p2, width, col):
        x1, y1 = p1
        x2, y2 = p2
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col)
        self.ellipse(x1, y1, width / 2.0, width / 2.0, col)
        self.ellipse(x2, y2, width / 2.0, width / 2.0, col)

    def curve(self, pts, width, col):
        for i in range(len(pts) - 1):
            self.line(pts[i], pts[i + 1], width, col)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, steps=28):
        pts = []
        for i in range(steps + 1):
            t = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
        self.curve(pts, width, col)

    def outline_poly(self, pts, width, col=INK):
        for i in range(len(pts)):
            self.line(pts[i], pts[(i + 1) % len(pts)], width, col)

    # -- composite helpers ----------------------------------------------
    def blob(self, cx, cy, rx, ry, col, outline=7):
        """Ellipse with a dark outline (larger dark ellipse behind)."""
        if outline:
            self.ellipse(cx, cy, rx + outline, ry + outline, INK)
        self.ellipse(cx, cy, rx, ry, col)

    def rot_blob(self, cx, cy, rx, ry, deg, col, outline=7):
        if outline:
            self.rot_ellipse(cx, cy, rx + outline, ry + outline, deg, INK)
        self.rot_ellipse(cx, cy, rx, ry, deg, col)

    def leaf(self, cx, cy, length, width, deg, col=LEAF, outline=7):
        a = math.radians(deg)
        ux, uy = math.cos(a), math.sin(a)
        vx, vy = -uy, ux

        def shape(ln, wd):
            pts = []
            steps = 22
            for i in range(steps + 1):
                t = i / steps
                s = (t - 0.5) * ln
                half = wd / 2.0 * (math.sin(math.pi * t) ** 0.75)
                pts.append((cx + ux * s + vx * half, cy + uy * s + vy * half))
            for i in range(steps, -1, -1):
                t = i / steps
                s = (t - 0.5) * ln
                half = wd / 2.0 * (math.sin(math.pi * t) ** 0.75)
                pts.append((cx + ux * s - vx * half, cy + uy * s - vy * half))
            return pts

        if outline:
            self.poly(shape(length + outline * 2, width + outline * 2), INK)
        self.poly(shape(length, width), col)
        base = (cx - ux * length * 0.46, cy - uy * length * 0.46)
        tip = (cx + ux * length * 0.46, cy + uy * length * 0.46)
        self.line(base, tip, 6, LEAF_DARK)


# ----------------------------------------------------------------------
# scene pieces
# ----------------------------------------------------------------------

def draw_room(c):
    c.rect(0, 0, SIZE, 640, CREAM_WALL)
    c.rect(0, 640, SIZE, SIZE, FLOOR)
    # skirting board
    c.rect(0, 622, SIZE, 648, WALL_SHADE)
    c.rect(0, 644, SIZE, 650, INK)
    # floor boards, gentle perspective
    for i in range(-2, 9):
        c.line((i * 160, 650), (i * 160 - 130, SIZE), 5, FLOOR_LINE)
    c.line((0, 790), (SIZE, 790), 5, FLOOR_LINE)
    c.line((0, 925), (SIZE, 925), 5, FLOOR_LINE)
    # round window, upper right, plain and quiet
    c.blob(838, 172, 104, 104, WINDOW_GLASS, outline=10)
    c.line((838, 74), (838, 270), 13, WINDOW_FRAME)
    c.line((740, 172), (936, 172), 13, WINDOW_FRAME)
    c.rot_ellipse(796, 124, 30, 13, -32, WHITE)  # glass glint
    c.rect(748, 272, 928, 290, WINDOW_FRAME)    # sill
    # contact shadows
    c.ellipse(360, 938, 265, 40, FLOOR_DARK)
    c.ellipse(812, 858, 235, 44, FLOOR_DARK)


def draw_spill(c):
    """Soil fan, paw-print trail and sprawled plant.

    Drawn AFTER the pot so the spill pours over the rim lip and
    spreads across the open floor between pot and cat, where the
    print trail can actually be seen at thumbnail size.
    """
    # wide soil fan: from the rim mouth down-left across the floor
    fan = [(742, 762), (806, 838), (772, 934), (646, 972),
           (528, 946), (540, 856), (626, 788)]
    c.poly(fan, SOIL)
    c.outline_poly(fan, 10)
    # soil mounding over the lower rim lip
    c.ellipse(726, 806, 58, 40, SOIL)
    c.ellipse(690, 838, 44, 30, SOIL_DARK)
    for cx, cy, r in [(756, 876, 24), (600, 876, 17), (724, 842, 18)]:
        c.ellipse(cx, cy, r, r * 0.72, SOIL_DARK)
    for cx, cy, r in [(672, 862, 12), (612, 934, 10), (756, 868, 10)]:
        c.ellipse(cx, cy, r, r * 0.7, (140, 96, 58))
    # loose clumps scattered beyond the fan edge
    for cx, cy, r in [(520, 968, 13), (486, 938, 10), (806, 958, 12),
                      (556, 826, 10)]:
        c.blob(cx, cy, r, r * 0.75, SOIL_DARK, outline=4)
    # paw-print trail: big dark prints marching from pot to cat,
    # toes pointing back at the pot it came from
    prints = [(722, 852, 38), (656, 896, 38), (598, 934, 38)]
    for cx, cy, deg in prints:
        c.rot_ellipse(cx, cy, 22, 28, deg, SOIL_PRINT)
        a = math.radians(deg)
        for off in (-30, 0, 30):
            tx = cx + math.cos(a) * off + math.sin(a) * 44
            ty = cy + math.sin(a) * off - math.cos(a) * 44
            c.ellipse(tx, ty, 10, 12, SOIL_PRINT)
    # broken terracotta shard on the open floor below the spill
    shard = [(548, 968), (616, 986), (584, 1018), (532, 1000)]
    c.poly(shard, POT_LIGHT)
    c.outline_poly(shard, 8)
    c.line((556, 980), (590, 1006), 6, POT_DARK)
    # sprawled plant kept to the right so it never covers the trail:
    # stems trail out of the mouth, leaves flop on the floor
    c.curve([(716, 724), (806, 796), (892, 836)], 13, LEAF_DARK)
    c.curve([(724, 706), (818, 728), (902, 730)], 13, LEAF_DARK)
    c.leaf(928, 762, 200, 94, -18)
    c.leaf(906, 862, 214, 98, 14)
    c.leaf(846, 940, 176, 84, -4, LEAF_LIGHT)
    c.leaf(788, 820, 138, 70, 58, LEAF_LIGHT)


def draw_pot(c):
    # overturned terracotta pot, rim facing lower-left toward the cat
    body = [(630, 585), (862, 504), (968, 686), (780, 845)]
    c.poly(body, POT)
    # shading band along the lower side
    c.poly([(700, 760), (968, 686), (780, 845)], POT_DARK)
    c.poly([(630, 585), (862, 504), (900, 570), (672, 656)], POT_LIGHT)
    c.outline_poly(body, 12)
    # decorative grooves across the body
    c.line((706, 558), (838, 786), 10, POT_DARK)
    c.line((786, 530), (906, 738), 10, POT_DARK)
    # base disc (upper right end)
    c.rot_blob(915, 595, 104, 38, 60, POT_DARK, outline=9)
    c.rot_ellipse(915, 595, 72, 24, 60, POT)
    # rim ring + dark soil mouth
    c.rot_blob(705, 715, 152, 60, 60, POT_LIGHT, outline=10)
    c.rot_ellipse(705, 715, 126, 44, 60, SOIL_DARK)
    c.ellipse(676, 700, 34, 24, SOIL)
    c.ellipse(724, 736, 30, 21, SOIL)
    c.ellipse(700, 716, 22, 16, SOIL_DARK)
    # motion arcs above the pot body: it has *just* toppled
    c.arc(815, 648, 238, 205, 230, 278, 12, INK)
    c.arc(815, 648, 282, 248, 238, 276, 12, INK)


def draw_cat(c):
    # haunches and body: a proud pear-shaped statue
    c.blob(198, 792, 104, 146, CAT, outline=10)
    c.blob(518, 792, 104, 146, CAT, outline=10)
    c.blob(358, 632, 214, 296, CAT, outline=11)
    # bold diagonal stripes on the haunches
    for x, y in [(168, 726), (156, 800), (176, 868)]:
        c.line((x, y), (x + 52, y + 30), 17, CAT_DARK)
    for x, y in [(548, 726), (560, 800), (540, 868)]:
        c.line((x, y), (x - 52, y + 30), 17, CAT_DARK)
    # cream chest, puffed out
    c.ellipse(358, 648, 116, 214, CREAM)
    c.ellipse(358, 520, 92, 96, CREAM)

    # tail wrapped across the front of the base, tip curling up on
    # the left with bold stripes so it reads as a tail, not a rug
    tail = []
    for i in range(25):
        t = math.radians(196 - 178 * i / 24)
        tail.append((358 + 252 * math.cos(t), 856 + 88 * math.sin(t)))
    c.curve(tail, 92, INK)
    c.curve(tail, 72, CAT)
    for i in (3, 7, 11, 15, 19, 22):
        x, y = tail[i]
        c.line((x - 6, y - 32), (x + 10, y + 32), 16, CAT_DARK)
    c.line((tail[0][0] - 4, tail[0][1] - 30),
           (tail[0][0] + 12, tail[0][1] + 28), 16, CAT_DARK)

    # left front leg planted straight down, paw resting on the tail
    c.line((296, 668), (296, 862), 98, INK)
    c.line((296, 668), (296, 862), 80, CAT)
    c.blob(296, 884, 58, 40, CREAM, outline=9)
    c.line((278, 856), (278, 880), 7, INK)      # toe separations
    c.line((314, 856), (314, 880), 7, INK)

    # right front leg raised toward the pot, pad to the viewer,
    # caked in soil: the smoking gun
    c.line((452, 648), (602, 556), 102, INK)
    c.line((452, 648), (602, 556), 84, CAT)
    c.rot_blob(628, 532, 56, 68, -28, CREAM, outline=9)
    c.ellipse(628, 548, 27, 31, PINK)                       # main pad
    for dx, dy in [(-34, -34), (0, -44), (34, -34)]:       # toe beans
        c.ellipse(628 + dx, 532 + dy, 13, 16, PINK)
    for cx, cy, r in [(612, 560, 17), (644, 538, 14), (626, 578, 13),
                      (600, 528, 11), (656, 566, 10)]:      # soil caked on
        c.ellipse(cx, cy, r, r * 0.8, SOIL_DARK)
    for cx, cy, r in [(618, 628, 9), (646, 664, 7), (600, 686, 6)]:
        c.ellipse(cx, cy, r, r, SOIL_DARK)                  # falling crumbs

    # ears
    for ear, inner in [([(196, 224), (232, 58), (338, 142)],
                        [(232, 196), (252, 104), (306, 150)]),
                       ([(392, 140), (502, 54), (532, 220)],
                        [(424, 148), (484, 100), (500, 192)])]:
        c.poly(ear, CAT)
        c.outline_poly(ear, 11)
        c.poly(inner, PINK)
    # head, chin high
    c.blob(360, 300, 208, 178, CAT, outline=11)
    # forehead stripes
    for x, tilt in [(300, -14), (360, 0), (420, 14)]:
        c.line((x - tilt, 140), (x + tilt, 196), 16, CAT_DARK)
    c.line((196, 268), (248, 282), 14, CAT_DARK)            # cheek stripes
    c.line((524, 268), (472, 282), 14, CAT_DARK)

    # cream muzzle carried high: the chin is lifted, nose in the air
    c.ellipse(300, 356, 82, 54, CREAM)
    c.ellipse(420, 356, 82, 54, CREAM)
    c.ellipse(360, 396, 74, 44, CREAM)

    # smug half-closed eyes: big pupils sliding up-left, away from
    # the mess, under heavy lids that cover only the top third
    for cx in (270, 450):
        c.blob(cx, 282, 46, 38, WHITE, outline=8)
        c.ellipse(cx - 16, 276, 20, 23, INK)                # pupil, up-left
        c.ellipse(cx - 23, 266, 7, 7, WHITE)
        c.ellipse(cx, 246, 50, 26, CAT)                    # heavy lid
        c.arc(cx, 284, 48, 36, 202, 338, 11, INK)           # lid line
        c.arc(cx, 226, 42, 24, 208, 332, 9, CAT_DARK)       # raised brow

    # small pink nose and a one-sided smug mouth, higher on the face
    c.poly([(332, 316), (388, 316), (360, 348)], PINK)
    c.outline_poly([(332, 316), (388, 316), (360, 348)], 7)
    c.line((360, 348), (360, 366), 7, INK)
    c.arc(332, 362, 27, 20, 18, 128, 8, INK)
    c.arc(394, 358, 32, 23, 24, 152, 8, INK)

    # whiskers sweeping up with the lifted chin
    for (x1, y1, x2, y2) in [(266, 344, 132, 306), (262, 370, 134, 372),
                             (454, 344, 588, 306), (458, 370, 586, 372)]:
        c.line((x1, y1), (x2, y2), 6, INK)

    # evidence on the cat itself: leaf hat + soil smudge on the cheek
    c.line((360, 138), (348, 104), 9, LEAF_DARK)
    c.leaf(372, 96, 196, 78, -20)
    # soil smudged high on the cheek, clear of mouth and whiskers
    c.ellipse(496, 338, 24, 19, SOIL_DARK)
    c.ellipse(520, 362, 17, 13, SOIL)
    c.ellipse(474, 362, 12, 10, SOIL_DARK)


def draw_tape(c):
    """Yellow/black crime-scene tape across the bottom corners only."""
    bands = [[(0, 936), (216, 1024), (96, 1024), (0, 982)],
             [(1024, 936), (808, 1024), (928, 1024), (1024, 982)]]
    for band in bands:
        c.poly(band, TAPE_YELLOW)
        c.outline_poly(band, 9)
    # black diagonal stripes kept strictly inside each band: each
    # stripe joins a point on the band's top edge to the matching
    # point on its bottom edge
    for i in range(4):
        t = 0.14 + i * 0.24
        for top, bot in [((216 * t, 936 + 88 * t), (96 * t, 982 + 42 * t)),
                         ((1024 - 216 * t, 936 + 88 * t),
                          (1024 - 96 * t, 982 + 42 * t))]:
            p1 = (top[0] + (bot[0] - top[0]) * 0.20,
                  top[1] + (bot[1] - top[1]) * 0.20)
            p2 = (top[0] + (bot[0] - top[0]) * 0.80,
                  top[1] + (bot[1] - top[1]) * 0.80)
            c.line(p1, p2, 21, BLACK)
    for band in bands:                      # redraw edges over stripes
        c.outline_poly(band, 9)


def render():
    c = Canvas()
    draw_room(c)
    draw_pot(c)
    draw_spill(c)
    draw_cat(c)
    draw_tape(c)
    return c.buf


def downsample(buf):
    """2x2 box filter from 2048x2048 to 1024x1024."""
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    for y in range(SIZE):
        top = (2 * y) * row
        bot = top + row
        dst = y * SIZE * 3
        for x in range(SIZE):
            s = x * 6
            d = dst + x * 3
            out[d] = (buf[top + s] + buf[top + s + 3] +
                      buf[bot + s] + buf[bot + s + 3] + 2) >> 2
            out[d + 1] = (buf[top + s + 1] + buf[top + s + 4] +
                          buf[bot + s + 1] + buf[bot + s + 4] + 2) >> 2
            out[d + 2] = (buf[top + s + 2] + buf[top + s + 5] +
                          buf[bot + s + 2] + buf[bot + s + 5] + 2) >> 2
    return out


def encode_png(pixels):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)                       # filter: none
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    png = encode_png(downsample(render()))
    if os.path.isdir("/output") and os.access("/output", os.W_OK):
        path = "/output/entry.png"
    else:
        path = os.path.join(os.getcwd(), "entry.png")
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    print(path, len(png))


if __name__ == "__main__":
    main()
