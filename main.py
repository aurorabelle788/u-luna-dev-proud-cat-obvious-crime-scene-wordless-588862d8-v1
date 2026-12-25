#!/usr/bin/env python3
"""Wordless picture: a proud cat beside an overturned flowerpot.

Pure-stdlib supersampled rasterizer (2x) writing a 1024x1024 PNG.
No text or lettering appears anywhere in the image.
"""
import math, os, struct, zlib

SS = 2                 # supersampling factor
W = H = 1024
SW, SH = W * SS, H * SS

# palette (r, g, b)
WALL_T   = (250, 238, 210)
WALL_B   = (243, 222, 182)
FLOOR_T  = (196, 141, 92)
FLOOR_B  = (164, 108, 66)
PLANK    = (146, 94, 56)
BASEBD   = (255, 250, 238)
RUG      = (74, 138, 138)
RUG_D    = (55, 112, 112)
RUG_L    = (112, 172, 166)
INK      = (74, 45, 32)
CAT      = (240, 150, 62)
CAT_D    = (205, 108, 38)
CAT_L    = (252, 190, 110)
CREAM    = (255, 240, 214)
PINK     = (244, 150, 150)
NOSE     = (222, 104, 110)
IRIS     = (84, 148, 92)
POT      = (196, 96, 60)
POT_D    = (158, 70, 42)
POT_L    = (222, 128, 84)
SOIL     = (92, 60, 40)
SOIL_D   = (66, 42, 28)
LEAF     = (84, 158, 82)
LEAF_D   = (58, 122, 62)
LEAF_L   = (128, 196, 110)
FLOWER   = (236, 110, 140)
FLOWER_C = (252, 204, 84)
SHADOW   = (222, 196, 152)
SHADOW_F = (150, 98, 60)
LIGHT    = (252, 242, 216)

buf = [bytearray(SW * 3) for _ in range(SH)]


def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    buf[y][x0 * 3:(x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, x * SS, (x + w) * SS - 1, col)


def vgrad(y0, y1, c0, c1):
    for yy in range(int(y0 * SS), int(y1 * SS)):
        t = (yy / SS - y0) / max(1.0, (y1 - y0))
        col = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
        _span(yy, 0, SW - 1, col)


def poly(pts, col):
    """Scanline polygon fill. pts in design coords."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(SH - 1, int(max(ys)))):
        yc = yy + 0.5
        xs = []
        n = len(p)
        for i in range(n):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % n]
            if (y1 <= yc < y2) or (y2 <= yc < y1):
                xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i], xs[i + 1], col)


def ellipse(cx, cy, rx, ry, col, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = ((yy + 0.5) / SS - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, col)
    else:
        pts = []
        for i in range(48):
            a = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        poly(pts, col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def bez(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def stroke(pts, width, col, closed=False):
    """Thick polyline: stamp circles along segments."""
    r = width / 2
    seq = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(seq) - 1):
        (x1, y1), (x2, y2) = seq[i], seq[i + 1]
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.55)))
        for s in range(steps + 1):
            t = s / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col)


def line(x1, y1, x2, y2, width, col):
    stroke([(x1, y1), (x2, y2)], width, col)


def arc(cx, cy, rx, ry, a0, a1, width, col, rot=0.0):
    pts = []
    n = max(8, int(abs(a1 - a0) * 28))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                    cy + ex * math.sin(rot) + ey * math.cos(rot)))
    stroke(pts, width, col)


def leaf(cx, cy, length, width, ang, col):
    """Pointed leaf from base (cx,cy) toward angle ang (radians)."""
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    tip = (cx + dx * length, cy + dy * length)
    left = bez((cx, cy),
               (cx + dx * length * 0.3 + px * width, cy + dy * length * 0.3 + py * width),
               (cx + dx * length * 0.75 + px * width * 0.72, cy + dy * length * 0.75 + py * width * 0.72),
               tip, 18)
    right = bez(tip,
                (cx + dx * length * 0.75 - px * width * 0.72, cy + dy * length * 0.75 - py * width * 0.72),
                (cx + dx * length * 0.3 - px * width, cy + dy * length * 0.3 - py * width),
                (cx, cy), 18)
    poly(left + right, col)
    line(cx, cy, tip[0], tip[1], 3.5, LEAF_D)


def pawprint(cx, cy, s, ang, col):
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    ellipse(cx, cy, 16 * s, 12 * s, col, rot=ang)
    for off, fwd in ((-19, 15), (-7, 22), (7, 22), (19, 15)):
        ellipse(cx + px * off * s + dx * fwd * s,
                cy + py * off * s + dy * fwd * s, 6.5 * s, 8.5 * s, col, rot=ang)


def speckle(cx, cy, rx, ry, count, cols, seed=7, rmax=5):
    v = seed
    for _ in range(count):
        v = (v * 1103515245 + 12345) % (2 ** 31)
        a = (v % 628) / 100.0
        v = (v * 1103515245 + 12345) % (2 ** 31)
        d = math.sqrt((v % 1000) / 1000.0)
        v = (v * 1103515245 + 12345) % (2 ** 31)
        r = 1.6 + (v % 100) / 100.0 * rmax
        circle(cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d, r,
               cols[v % len(cols)])


def draw():
    # ---- room ----------------------------------------------------------
    vgrad(0, 712, WALL_T, WALL_B)
    vgrad(712, 1024, FLOOR_T, FLOOR_B)
    # window light patch on wall (left) + floor
    poly([(60, 60), (330, 60), (430, 712), (150, 712)], LIGHT)
    poly([(150, 712), (430, 712), (560, 1024), (240, 1024)], (205, 152, 100))
    # floor planks
    for i, y in enumerate((770, 838, 916)):
        line(0, y, 1024, y, 4, PLANK)
    for x, y0, y1 in ((210, 712, 770), (640, 712, 770), (430, 770, 838),
                      (880, 770, 838), (160, 838, 916), (590, 838, 916),
                      (350, 916, 1024), (800, 916, 1024)):
        line(x, y0, x - 14, y1, 4, PLANK)
    rect(0, 684, 1024, 30, BASEBD)
    line(0, 684, 1024, 684, 4, (226, 205, 170))

    # crooked picture frame (also knocked, of course) — simple flower motif
    fc = (822, 205); ang = 0.16
    def rotp(x, y):
        return (fc[0] + x * math.cos(ang) - y * math.sin(ang),
                fc[1] + x * math.sin(ang) + y * math.cos(ang))
    poly([rotp(-105, -82), rotp(105, -82), rotp(105, 82), rotp(-105, 82)], (146, 96, 58))
    poly([rotp(-88, -65), rotp(88, -65), rotp(88, 65), rotp(-88, 65)], (255, 248, 230))
    sx, sy = rotp(0, 58)
    line(sx, sy, *rotp(0, -2), 6, LEAF_D)
    lx, ly = rotp(-4, 34); leaf(lx, ly, 42, 13, math.pi + 0.5 + ang, LEAF)
    hx, hy = rotp(0, -26)
    for k in range(6):
        a = k * math.pi / 3 + ang
        ellipse(hx + 26 * math.cos(a), hy + 26 * math.sin(a), 20, 13, FLOWER, rot=a)
    circle(hx, hy, 15, FLOWER_C)

    # ---- rug ------------------------------------------------------------
    ellipse(512, 884, 478, 128, RUG_D)
    ellipse(512, 876, 478, 128, RUG)
    ellipse(512, 876, 428, 104, RUG_L)
    ellipse(512, 876, 402, 92, RUG)
    for k in range(26):
        a = k * 2 * math.pi / 26
        circle(512 + 452 * math.cos(a), 876 + 116 * math.sin(a), 6, RUG_L)

    # soft shadows
    ellipse(392, 902, 238, 42, RUG_D)
    ellipse(790, 898, 212, 38, RUG_D)

    # ---- spilled soil (under pot, spreading toward the cat) -------------
    poly(bez((612, 892), (640, 838), (730, 822), (812, 844), 24) +
         bez((812, 844), (884, 862), (896, 902), (852, 922), 18) +
         bez((852, 922), (760, 944), (640, 936), (612, 892), 18), SOIL)
    ellipse(700, 884, 118, 40, SOIL)
    ellipse(640, 900, 74, 26, SOIL_D)
    speckle(742, 884, 150, 42, 90, [SOIL_D, (122, 86, 56), (150, 110, 72)], seed=11)
    for cx, cy, r in ((596, 862, 9), (576, 896, 7), (618, 926, 8), (902, 880, 8), (880, 922, 6)):
        circle(cx, cy, r, SOIL)

    # paw-print trail: from the soil straight to the prime suspect
    pawprint(632, 948, 1.15, math.pi + 0.3, SOIL_D)
    pawprint(548, 968, 1.15, math.pi - 0.2, SOIL_D)

    # ---- overturned flowerpot (on its side, mouth facing the cat) ------
    # body: tapered shape lying sideways, base to the right
    body = (bez((716, 700), (800, 688), (880, 700), (918, 736), 20) +
            bez((918, 736), (934, 790), (928, 846), (898, 876), 16) +
            bez((898, 876), (820, 896), (756, 892), (716, 872), 20) +
            bez((716, 872), (700, 812), (702, 748), (716, 700), 16))
    poly(body, POT)
    stroke(body, 7, INK, closed=True)
    # shading band + highlight
    arc(812, 790, 104, 88, -1.15, 0.9, 26, POT_D)
    arc(806, 782, 96, 80, math.pi * 0.72, math.pi * 1.28, 20, POT_L)
    # base ring at right end
    ellipse(910, 792, 30, 76, POT_D, rot=0.1)
    ellipse(910, 792, 30, 76, POT)
    arc(910, 792, 30, 76, -math.pi / 2, math.pi / 2, 6, INK, rot=0.1)
    # rim + dark mouth at left end
    ellipse(714, 786, 44, 96, POT_L)
    ellipse(714, 786, 44, 96, POT)
    stroke(bez((714, 690), (758, 712), (758, 860), (714, 882), 24), 6, INK)
    ellipse(706, 786, 30, 78, SOIL_D)
    ellipse(700, 786, 20, 62, (48, 32, 22))
    speckle(702, 786, 16, 58, 26, [SOIL, (122, 86, 56)], seed=23, rmax=4)
    # crack lines on the pot
    stroke([(792, 724), (810, 758), (798, 790)], 4.5, POT_D)
    stroke([(810, 758), (838, 766)], 4, POT_D)
    # broken shard in front
    shard = [(648, 928), (714, 940), (676, 966)]
    poly(shard, POT_L); stroke(shard, 5, INK, closed=True)
    line(668, 936, 696, 946, 4, POT_D)

    # ---- the plant, sprawled out of the mouth ---------------------------
    stems = [((700, 742), (760, 664), (838, 628), (906, 646)),
             ((694, 800), (620, 838), (566, 884), (540, 932)),
             ((702, 842), (676, 902), (640, 936), (596, 950)),
             ((706, 716), (668, 640), (640, 590), (596, 566))]
    for st in stems:
        stroke(bez(*st, 26), 8, LEAF_D)
    leaf(906, 646, 92, 30, 0.55, LEAF)
    leaf(848, 640, 78, 26, 1.25, LEAF_L)
    leaf(792, 642, 66, 22, 0.95, LEAF_D)
    leaf(596, 566, 84, 27, math.pi - 0.75, LEAF_L)
    leaf(648, 612, 70, 23, 2.45, LEAF)
    leaf(540, 932, 82, 27, math.pi - 0.35, LEAF)
    leaf(596, 950, 74, 25, math.pi + 0.3, LEAF_L)
    leaf(618, 892, 66, 22, 2.55, LEAF_D)
    # one pink flower, face-down in front of the soil
    for k in range(6):
        a = k * math.pi / 3 + 0.4
        ellipse(700 + 25 * math.cos(a), 936 + 15 * math.sin(a), 20, 12, FLOWER, rot=a)
    circle(700, 936, 13, FLOWER_C)

    # ---- THE CAT (sitting tall, chin up, innocent) ----------------------
    cx = 372
    # tail curled around the base, tip flicking up at the right
    tail = bez((cx - 150, 852), (cx - 236, 896), (cx - 120, 948), (cx + 40, 946), 30) + \
           bez((cx + 40, 946), (cx + 196, 944), (cx + 252, 896), (cx + 226, 826), 30)
    stroke(tail, 56, INK)
    stroke(tail, 44, CAT)
    for t in (0.18, 0.34, 0.52, 0.7, 0.86):
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        circle(x, y, 15, CAT_D)
    stroke(tail, 44, CAT)  # restore, stripes redrawn softer below
    for t in (0.22, 0.4, 0.6, 0.8):
        i = int(t * (len(tail) - 1))
        x, y = tail[i]; x2, y2 = tail[min(i + 3, len(tail) - 1)]
        line(x - (y2 - y) * 0.4, y + (x2 - x) * 0.4,
             x + (y2 - y) * 0.4, y - (x2 - x) * 0.4, 13, CAT_D)

    # haunches
    ellipse(cx - 128, 806, 92, 108, CAT, rot=0.35)
    ellipse(cx + 128, 806, 92, 108, CAT, rot=-0.35)
    arc(cx - 128, 806, 92, 108, math.pi * 0.45, math.pi * 1.25, 7, INK, rot=0.35)
    arc(cx + 128, 806, 92, 108, -math.pi * 0.25, math.pi * 0.55, 7, INK, rot=-0.35)

    # body: proud pear, chest pushed out
    body_c = (bez((cx - 96, 486), (cx - 168, 590), (cx - 176, 760), (cx - 150, 878), 26) +
              bez((cx - 150, 878), (cx - 60, 916), (cx + 60, 916), (cx + 150, 878), 20) +
              bez((cx + 150, 878), (cx + 176, 760), (cx + 168, 590), (cx + 96, 486), 26) +
              bez((cx + 96, 486), (cx + 40, 452), (cx - 40, 452), (cx - 96, 486), 16))
    poly(body_c, CAT)
    # cream chest bib
    bib = (bez((cx - 74, 512), (cx - 96, 640), (cx - 78, 800), (cx - 44, 884), 22) +
           bez((cx - 44, 884), (cx, 900), (cx + 44, 884), (cx + 44, 884), 10) +
           bez((cx + 44, 884), (cx + 78, 800), (cx + 96, 640), (cx + 74, 512), 22) +
           bez((cx + 74, 512), (cx + 30, 486), (cx - 30, 486), (cx - 74, 512), 14))
    poly(bib, CREAM)
    stroke(body_c, 7, INK, closed=True)
    # red collar with a gold bell: a house cat, and proud of it
    arc(cx, 478, 96, 46, math.pi * 0.12, math.pi * 0.88, 24, (206, 64, 64))
    arc(cx, 478, 96, 46, math.pi * 0.12, math.pi * 0.88, 24, (206, 64, 64))
    circle(cx, 536, 21, FLOWER_C)
    arc(cx, 536, 21, 21, 0, 2 * math.pi, 5, INK)
    line(cx - 15, 544, cx + 15, 544, 4.5, INK)
    circle(cx, 553, 4.5, INK)
    circle(cx - 7, 527, 5, (255, 240, 190))
    # body side stripes
    for sgn in (-1, 1):
        for sy in (648, 730):
            stroke(bez((cx + sgn * 142, sy - 14), (cx + sgn * 118, sy - 4),
                       (cx + sgn * 112, sy + 12), (cx + sgn * 128, sy + 26), 14),
                   12, CAT_D)

    # front legs: straight, neat, together — a model citizen
    for lx in (cx - 52, cx + 52):
        leg = (bez((lx - 34, 736), (lx - 38, 810), (lx - 36, 866), (lx - 30, 896), 16) +
               bez((lx - 30, 896), (lx, 910), (lx + 30, 896), (lx + 30, 896), 10) +
               bez((lx + 30, 896), (lx + 36, 866), (lx + 38, 810), (lx + 34, 736), 16) +
               bez((lx + 34, 736), (lx + 20, 700), (lx - 20, 700), (lx - 34, 736), 14))
        poly(leg, CAT_L)
        stroke(leg, 6, INK, closed=True)
        ellipse(lx, 894, 46, 25, CREAM)
        arc(lx, 894, 46, 25, 0.1, math.pi - 0.1, 6, INK)
        line(lx - 13, 884, lx - 13, 902, 4.5, INK)
        line(lx + 13, 884, lx + 13, 902, 4.5, INK)
    # soil smudge on the right paw — the smoking gun it ignores
    ellipse(cx + 66, 892, 17, 10, SOIL, rot=-0.4)
    circle(cx + 48, 902, 6, SOIL_D)

    # ears
    for sgn in (-1, 1):
        ear = [(cx + sgn * 52, 262), (cx + sgn * 128, 128), (cx + sgn * 158, 282)]
        # slight outward bow
        ear_pts = (bez(ear[0], (cx + sgn * 92, 190), (cx + sgn * 116, 150), ear[1], 14) +
                   bez(ear[1], (cx + sgn * 152, 196), (cx + sgn * 160, 240), ear[2], 14) +
                   bez(ear[2], (cx + sgn * 104, 292), (cx + sgn * 76, 282), ear[0], 12))
        poly(ear_pts, CAT)
        stroke(ear_pts, 7, INK, closed=True)
        inner = [(cx + sgn * 82, 256), (cx + sgn * 122, 168), (cx + sgn * 138, 268)]
        poly(inner, PINK)

    # head
    ellipse(cx, 356, 158, 140, CAT)
    arc(cx, 356, 158, 140, 0, 2 * math.pi, 7, INK)
    # forehead stripes
    for off, ln in ((-52, 44), (0, 52), (52, 44)):
        line(cx + off, 232, cx + off * 0.82, 232 + ln, 13, CAT_D)
    # cheek stripes
    for sgn in (-1, 1):
        line(cx + sgn * 148, 372, cx + sgn * 112, 384, 11, CAT_D)
        line(cx + sgn * 144, 414, cx + sgn * 110, 420, 11, CAT_D)
    # muzzle
    ellipse(cx, 438, 84, 56, CREAM)
    ellipse(cx - 104, 420, 30, 19, (248, 178, 150))   # blush
    ellipse(cx + 104, 420, 30, 19, (248, 178, 150))

    # eyes: half-lidded, glancing AWAY from the mess (to the left)
    for ex in (cx - 66, cx + 66):
        ellipse(ex, 352, 34, 40, (255, 255, 255))
        circle(ex - 15, 360, 21, IRIS)
        ellipse(ex - 15, 360, 8, 17, (38, 30, 26))
        circle(ex - 21, 350, 6, (255, 255, 255))
        # heavy upper lid = unbothered
        lid = (bez((ex - 38, 344), (ex - 22, 300), (ex + 22, 300), (ex + 38, 344), 18) +
               bez((ex + 38, 344), (ex + 12, 330), (ex - 12, 330), (ex - 38, 344), 14))
        poly(lid, CAT)
        stroke(bez((ex - 38, 344), (ex - 12, 328), (ex + 12, 328), (ex + 38, 344), 18), 8, INK)
        arc(ex, 352, 34, 40, math.pi * 0.08, math.pi * 0.92, 5, INK)
    # raised, innocent brows
    arc(cx - 66, 300, 34, 16, math.pi * 1.12, math.pi * 1.88, 7, CAT_D)
    arc(cx + 66, 300, 34, 16, math.pi * 1.12, math.pi * 1.88, 7, CAT_D)

    # nose + smug little mouth, chin held high
    poly([(cx - 17, 418), (cx + 17, 418), (cx, 438)], NOSE)
    stroke([(cx - 17, 418), (cx + 17, 418), (cx, 438)], 4.5, INK, closed=True)
    line(cx, 438, cx, 450, 5, INK)
    arc(cx - 17, 446, 18, 13, 0.15, math.pi * 0.95, 6, INK)
    arc(cx + 19, 444, 19, 14, 0.05, math.pi * 0.85, 6, INK)  # smirk side lifts
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
            line(cx + sgn * 62, 436 + dy, cx + sgn * 176, 436 + dy + tilt, 4.5,
                 (150, 104, 72))
    # soil dot on the cheek, utterly ignored
    circle(cx + 96, 452, 7, SOIL)
    circle(cx + 110, 442, 4.5, SOIL_D)

    # a leaf perched on its head — evidence it has not noticed
    leaf(cx + 58, 238, 104, 34, -0.62, LEAF)
    leaf(cx + 66, 244, 72, 24, -1.25, LEAF_L)


def write_png(path):
    # box-downsample SSxSS -> 1024x1024
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        rows = buf[y * SS:(y + 1) * SS]
        for x in range(W):
            for c in range(3):
                s = 0
                for r in rows:
                    base = x * SS * 3 + c
                    for k in range(SS):
                        s += r[base + k * 3]
                raw.append(s // (SS * SS))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = "entry.png"
    try:
        write_png(out)
    except OSError:
        write_png("entry.png")


if __name__ == "__main__":
    main()
