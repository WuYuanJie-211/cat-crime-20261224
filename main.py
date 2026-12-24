#!/usr/bin/env python3
"""Cat Crime Scene: Wordless Comedy.

A proud orange tabby sits bolt upright, chin lifted and wide eyes
sliding away, beside the big terracotta pot it has plainly just
knocked over.  Near-black soil fans across the pale floor, muddy paw
prints trail back to its one dirt-caked front paw, a leaf is stuck
flat on its head and a soil smudge marks its cheek.  No words.

Pure standard library.  Hand rasterised at 2048x2048 (coordinates
below are in 1024-space), box-downsampled to 1024x1024, PNG-encoded
with zlib/struct.  Writes /output/entry.png when /output exists,
else ./entry.png (ENTRY_PNG_OUT overrides, for local previews).
"""
import math
import os
import struct
import zlib

SS = 2                 # supersample factor
W = H = 1024 * SS
buf = bytearray(W * H * 3)

INK = (58, 36, 24)         # thick dark-brown outline
WALL = (250, 236, 203)     # warm cream
FLOOR = (186, 226, 216)    # pale teal, light so the soil pops
FLOOR_LINE = (158, 203, 192)
CAT = (244, 150, 52)       # orange tabby
CAT_DARK = (205, 105, 28)  # tabby stripes
CREAM = (255, 244, 220)    # chest / muzzle / toes
PINK = (242, 140, 140)
POT = (186, 62, 34)        # deeper red-orange than the cat
POT_DARK = (146, 44, 24)
POT_LIGHT = (214, 96, 58)
SOIL = (34, 22, 16)        # near-black cold chocolate
SOIL_MID = (62, 42, 28)
SOIL_LIGHT = (104, 74, 48)
LEAF = (62, 160, 72)
LEAF_DARK = (40, 122, 52)
WHITE = (255, 255, 255)


def _set(x, y, c):
    i = (y * W + x) * 3
    buf[i:i + 3] = bytes(c)


def fill_rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0 * SS)), max(0, int(y0 * SS))
    x1, y1 = min(W, int(x1 * SS)), min(H, int(y1 * SS))
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def _span(y, xa, xb, c):
    if y < 0 or y >= H:
        return
    xa, xb = max(0, xa), min(W - 1, xb)
    if xb < xa:
        return
    i = (y * W + xa) * 3
    buf[i:i + (xb - xa + 1) * 3] = bytes(c) * (xb - xa + 1)


def poly(pts, c):
    """Filled polygon, scanline even-odd. pts in 1024-space."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            ax, ay = p[i]
            bx, by = p[(i + 1) % n]
            if (ay <= yc < by) or (by <= yc < ay):
                xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = max(0, int(cy - ry)), min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        t = (y + 0.5 - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(math.ceil(cx - dx)), int(math.floor(cx + dx)), c)


def rellipse(cx, cy, rx, ry, deg, c):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    poly(pts, c)
    return pts


def stroke(pts, width, c):
    """Thick polyline: disc stamps along each segment."""
    r = width / 2.0
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        steps = max(1, int(math.hypot(bx - ax, by - ay) / 2))
        for s in range(steps + 1):
            t = s / steps
            ellipse(ax + (bx - ax) * t, ay + (by - ay) * t, r, r, c)


def outline_poly(pts, width=7, c=INK):
    stroke(pts + [pts[0]], width, c)


def shape_poly(pts, c, width=7):
    poly(pts, c)
    outline_poly(pts, width)


def shape_ellipse(cx, cy, rx, ry, c, width=7):
    ellipse(cx, cy, rx + width / 2, ry + width / 2, INK)
    ellipse(cx, cy, rx, ry, c)


def shape_rellipse(cx, cy, rx, ry, deg, c, width=7):
    rellipse(cx, cy, rx + width / 2, ry + width / 2, deg, INK)
    rellipse(cx, cy, rx, ry, deg, c)


def bez(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return pts


def leaf(cx, cy, length, width, deg, c=LEAF):
    """Pointed leaf from base (cx,cy) toward deg (0=right, -90=up)."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(25):
        t = i / 24
        wdt = width * math.sin(math.pi * t) ** 0.8
        pts.append((cx + length * t * ca - wdt * sa,
                    cy + length * t * sa + wdt * ca))
    for i in range(24, -1, -1):
        t = i / 24
        wdt = width * math.sin(math.pi * t) ** 0.8
        pts.append((cx + length * t * ca + wdt * sa,
                    cy + length * t * sa - wdt * ca))
    shape_poly(pts, c, 6)
    tip = (cx + length * 0.92 * ca, cy + length * 0.92 * sa)
    stroke([(cx + 6 * ca, cy + 6 * sa), tip], 4, LEAF_DARK)


def paw_print(cx, cy, deg):
    """One unmistakable print: a wide pad and four toe beans held
    clear of it and of each other by bare floor, so the silhouette
    can never be mistaken for a soil clod.  Toes point along -y in
    local space, rotated by deg toward the cat."""
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)

    def place(dx, dy, rx, ry, splay=0):
        rellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                 rx, ry, deg + splay, SOIL)

    place(0, 10, 26, 20)                      # main pad
    for dx, dy, splay in ((-34, -27, -20), (-11, -36, -7),
                          (11, -36, 7), (34, -27, 20)):
        place(dx, dy, 9, 13.5, splay)         # four separated beans


# ---------------------------------------------------------------- scene
def room():
    fill_rect(0, 0, 1024, 648, WALL)
    fill_rect(0, 648, 1024, 1024, FLOOR)
    fill_rect(0, 636, 1024, 652, (232, 210, 170))     # skirting board
    stroke([(0, 648), (1024, 648)], 5, INK)
    for y in (742, 842, 946):                          # faint floor boards
        stroke([(0, y), (1024, y)], 4, FLOOR_LINE)
    for x, y in ((180, 648), (520, 742), (860, 648), (330, 842), (700, 946)):
        stroke([(x, y), (x, y + 94)], 4, FLOOR_LINE)


def soil_and_mess():
    # Broad near-black fan spilling from the pot mouth toward the cat,
    # stopping short so a strip of bare pale floor frames the cat.
    fan = [(664, 556), (650, 620), (648, 692), (654, 764), (642, 834),
           (676, 892), (758, 908), (850, 900), (922, 864),
           (954, 800), (938, 724), (884, 656), (806, 602), (724, 566),
           (690, 550)]
    poly(fan, SOIL)
    for cx, cy, r in ((652, 664, 28), (654, 758, 30), (664, 846, 28),
                      (764, 896, 32), (884, 876, 28), (934, 764, 26),
                      (800, 608, 26)):
        ellipse(cx, cy, r, r * 0.6, SOIL)     # scalloped spill edge
    # lighter clods + stray leaves inside the spill
    for cx, cy, rx, ry, c in (
            (706, 706, 30, 18, SOIL_MID), (770, 772, 38, 22, SOIL_MID),
            (846, 706, 28, 16, SOIL_LIGHT), (712, 830, 34, 19, SOIL_LIGHT),
            (676, 772, 22, 13, SOIL_MID), (824, 834, 30, 17, SOIL_MID),
            (724, 664, 24, 14, SOIL_LIGHT)):
        ellipse(cx, cy, rx, ry, c)
    leaf(724, 826, 78, 21, 158)
    leaf(838, 772, 70, 19, 28)
    # No loose clods and no shards on the bare floor: the soil
    # spill carries the mess, and the only dark marks out there
    # are the paw prints, which must read as prints alone.


def plant_and_pot():
    # Pot body on its side: mouth left, narrower base right,
    # deep red-orange so it separates from the orange cat.
    body = [(664, 486), (884, 538), (884, 710), (664, 736)]
    shape_poly(body, POT, 8)
    poly([(664, 676), (884, 664), (884, 710), (664, 736)], POT_DARK)
    stroke([(706, 542), (852, 574)], 16, POT_LIGHT)
    # flat base end (right)
    shape_rellipse(884, 624, 24, 88, 0, POT_DARK, 7)
    ellipse(884, 624, 11, 62, POT)
    # rim band at the mouth
    shape_rellipse(662, 610, 52, 132, 0, POT_LIGHT, 8)
    # dark mouth opening with soil heaped in it
    ellipse(650, 610, 36, 108, SOIL)
    ellipse(642, 656, 26, 58, SOIL_MID)
    ellipse(652, 560, 20, 34, SOIL_MID)
    # One bold leaf spray flopped out of the mouth, in front of the
    # soil: three large leaves, no tangle.
    leaf(646, 586, 206, 48, 154)
    leaf(652, 632, 190, 44, 122)
    leaf(640, 556, 178, 42, 178)


def cat():
    # Tail curled around the left of the base, tip tucked flat
    # under the front paws -- no upturned stub on the pot side.
    tail = bez((150, 806), (162, 908), (300, 930)) + \
        bez((300, 930), (348, 934), (384, 930))[1:]
    stroke(tail, 62, INK)
    stroke(tail, 48, CAT)
    for t in (0.16, 0.36, 0.56, 0.76):        # tail stripes
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        stroke([(x - 4, y - 22), (x + 6, y + 22)], 13, CAT_DARK)
    # Haunches: one big sitting mass, ~60% of frame width with tail.
    shape_ellipse(322, 692, 252, 238, CAT, 8)
    # side stripes on the haunches
    for pts in (bez((104, 640), (150, 660), (158, 716)),
                bez((112, 726), (156, 742), (166, 792)),
                bez((540, 640), (496, 662), (490, 716)),
                bez((532, 726), (490, 744), (482, 792))):
        stroke(pts, 15, CAT_DARK)
    # Puffed cream chest.
    shape_ellipse(322, 646, 138, 196, CREAM, 6)
    # Hind feet tucked behind the sitting mass: only the two front
    # paws read at the bottom of the cat.
    # Both front legs straight, side by side, rounded at the shoulder;
    # the pot-side leg is dirt-caked from toes to wrist.
    for cx, dirty in ((262, False), (382, True)):
        shape_rellipse(cx, 716, 44, 158, 0, CAT, 7)
        if dirty:
            poly([(cx - 42, 758), (cx - 16, 742), (cx + 14, 754),
                  (cx + 42, 736), (cx + 40, 864), (cx - 40, 864)], SOIL)
            stroke([(cx - 43, 758), (cx - 41, 862)], 6, INK)
            stroke([(cx + 43, 730), (cx + 41, 862)], 6, INK)
        else:
            stroke([(cx - 30, 702), (cx + 30, 702)], 12, CAT_DARK)
            stroke([(cx - 32, 776), (cx + 32, 776)], 12, CAT_DARK)
        # paw with toes forward; the dirt-caked paw gets a thin
        # pale halo so its dark mass never merges with the soil
        if dirty:
            ellipse(cx, 868, 61, 45, CREAM)
        shape_ellipse(cx, 868, 52, 36, SOIL if dirty else CREAM, 7)
        for dx in (-26, 0, 26):
            stroke([(cx + dx, 848), (cx + dx, 886)], 6,
                   SOIL_LIGHT if dirty else INK)

    # ---- head, chin lifted: muzzle high, face in the top third ----
    # ears
    shape_poly([(196, 252), (176, 92), (300, 168)], CAT, 8)
    shape_poly([(448, 252), (468, 92), (344, 168)], CAT, 8)
    poly([(212, 222), (202, 132), (268, 178)], PINK)
    poly([(432, 222), (442, 132), (376, 178)], PINK)
    # skull
    shape_ellipse(322, 322, 186, 168, CAT, 8)
    # forehead tabby stripes
    for dx in (-64, 0, 64):
        stroke(bez((322 + dx, 168), (322 + dx * 1.1, 206),
                   (322 + dx, 240)), 14, CAT_DARK)
    # cheek stripes
    stroke(bez((146, 352), (196, 362), (222, 392)), 13, CAT_DARK)
    stroke(bez((498, 352), (448, 362), (422, 392)), 13, CAT_DARK)
    # raised brows, high and fairly flat (aloof, not sleepy/worried)
    stroke(bez((198, 226), (242, 204), (288, 220)), 11, INK)
    stroke(bez((356, 220), (402, 204), (446, 226)), 11, INK)
    # wide-open eyes high in the face, small pupils sliding up-left,
    # away from the pot
    for cx in (242, 402):
        shape_ellipse(cx, 278, 42, 50, WHITE, 7)
        ellipse(cx - 16, 260, 13, 17, INK)
        ellipse(cx - 20, 252, 4.5, 6, WHITE)
    # cream throat under the lifted chin, then the muzzle held high
    shape_ellipse(322, 442, 84, 44, CREAM, 6)
    shape_ellipse(322, 374, 104, 62, CREAM, 6)
    shape_poly([(300, 340), (344, 340), (322, 368)], PINK, 5)
    # closed-mouth innocent smile
    stroke(bez((322, 368), (322, 388), (322, 396)), 7, INK)
    stroke(bez((322, 396), (292, 418), (258, 404)), 8, INK)
    stroke(bez((322, 396), (352, 418), (386, 404)), 8, INK)
    # whiskers swept back and slightly up with the chin
    for dy, tilt in ((-8, -20), (14, -4), (36, 12)):
        stroke([(228, 374 + dy), (126, 374 + dy + tilt)], 5, INK)
        stroke([(416, 374 + dy), (518, 374 + dy + tilt)], 5, INK)
    # soil smudge on the pot-side cheek, below the whisker line
    ellipse(458, 424, 30, 21, SOIL)
    ellipse(482, 406, 15, 11, SOIL)
    ellipse(436, 444, 14, 10, SOIL_MID)
    # one big leaf stuck flat on top of the head, between the ears
    leaf(300, 176, 168, 44, -58)


def render():
    room()
    soil_and_mess()
    plant_and_pot()
    cat()
    # Three muddy paw prints, evenly spaced in one foreground row
    # from the soil edge across bare floor to just below the
    # dirt-caked paw.  Near-upright, toes tipped toward the cat,
    # so each pad-and-beans silhouette reads even at thumbnail
    # size instead of dissolving into a dotted diagonal.
    paw_print(612, 934, -20)
    paw_print(530, 952, -20)
    paw_print(448, 960, -20)


def png_bytes():
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for k in range(3):
                raw.append((buf[i0 + k] + buf[i0 + 3 + k] +
                            buf[i1 + k] + buf[i1 + 3 + k] + 2) // 4)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    render()
    out = os.environ.get("ENTRY_PNG_OUT")
    if not out:
        out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    with open(out, "wb") as fh:
        fh.write(png_bytes())
    os.chmod(out, 0o644)


if __name__ == "__main__":
    main()
