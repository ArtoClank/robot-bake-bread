#!/usr/bin/env python3
"""One Image: A Friendly Robot Trying to Bake Bread.

A tiny, earnest kitchen robot, dusted head to toe in flour, hoists a
hilariously lopsided sourdough loaf overhead on a tray like a trophy.
The loaf leans hard one way; the robot leans hard the other way to
counterbalance, up on tiptoe, beaming at its creation.

Original editorial-cartoon scene drawn with a tiny stdlib scanline
rasteriser at 2x and box-downscaled: deterministic, byte-identical
1024x1024 PNG on every run. Writes /output/entry.png (or argv[1]).
"""

import math
import struct
import sys
import zlib

SS = 2
W = H = 1024 * SS
OUT = 1024
buf = bytearray(W * H * 3)
LEAN = 0.0          # horizontal shear per unit above the feet (robot lean)
FEET_Y = 848.0


def _tx(x, y):
    return x + LEAN * (FEET_Y - y), y


# ---------------------------------------------------------------- raster core
def fill_poly(pts, rgb):
    p = []
    for x, y in pts:
        x, y = _tx(x, y)
        p.append((x * SS, y * SS))
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
    n = len(p)
    row = bytes(rgb)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        base = y * W * 3
        for i in range(0, len(xs) - 1, 2):
            a = max(0, int(xs[i]))
            b = min(W - 1, int(xs[i + 1]))
            if b >= a:
                buf[base + a * 3:base + (b + 1) * 3] = row * (b - a + 1)


def blend_poly(pts, rgb, alpha):
    p = []
    for x, y in pts:
        x, y = _tx(x, y)
        p.append((x * SS, y * SS))
    ys = [q[1] for q in p]
    y0, y1 = max(0, int(min(ys))), min(H - 1, int(max(ys)) + 1)
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        base = y * W * 3
        for i in range(0, len(xs) - 1, 2):
            a = max(0, int(xs[i]))
            b = min(W - 1, int(xs[i + 1]))
            for x in range(a, b + 1):
                j = base + x * 3
                for c in range(3):
                    buf[j + c] = int(buf[j + c] * (1 - alpha) + rgb[c] * alpha)


def disc(cx, cy, r, rgb):
    cx, cy = _tx(cx, cy)
    cx, cy, r = cx * SS, cy * SS, r * SS
    row = bytes(rgb)
    for y in range(max(0, int(cy - r)), min(H - 1, int(cy + r) + 1) + 1):
        dy = y + 0.5 - cy
        if abs(dy) >= r:
            continue
        dx = math.sqrt(r * r - dy * dy)
        a = max(0, int(cx - dx))
        b = min(W - 1, int(cx + dx))
        base = y * W * 3
        buf[base + a * 3:base + (b + 1) * 3] = row * (b - a + 1)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=56):
    ca, sa = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def bez(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def stroke(pts, width, rgb, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    r = width / 2.0
    for (x1, y1), (x2, y2) in zip(seq, seq[1:]):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * r, dx / ln * r
        fill_poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb)
    for x, y in seq:
        disc(x, y, r, rgb)


def shape(pts, fill, outline=None, ow=6.0):
    fill_poly(pts, fill)
    if outline is not None:
        stroke(pts, ow, outline, closed=True)


def blob(cx, cy, rx, ry, fill, outline=None, ow=6.0, rot=0.0):
    shape(ellipse_pts(cx, cy, rx, ry, rot), fill, outline, ow)


def rrect(x0, y0, x1, y1, r, fill, outline=None, ow=6.0):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(10):
            a = math.radians(a0 + i * 10)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    shape(pts, fill, outline, ow)


def splotch(cx, cy, r, rgb, alpha=0.9, seed=0):
    """Irregular flour-dust splat: polar blob with wobbly radii."""
    wob = [1.0, 0.88, 1.06, 0.92, 1.03, 0.86, 1.08, 0.94, 0.98, 0.89, 1.05, 0.93, 1.0, 0.9, 1.04, 0.95]
    pts = []
    for i in range(16):
        a = 2 * math.pi * i / 16 + seed
        rr = r * wob[(i + seed * 3) % 16]
        pts.append((cx + rr * math.cos(a), cy + rr * 0.72 * math.sin(a)))
    if alpha >= 1.0:
        fill_poly(pts, rgb)
    else:
        blend_poly(pts, rgb, alpha)


def sparkle(cx, cy, r, rgb):
    pts = []
    for i in range(8):
        a = math.pi * i / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    fill_poly(pts, rgb)


def arc(cx, cy, rx, ry, a0, a1, width, rgb):
    pts = []
    for i in range(25):
        a = a0 + (a1 - a0) * i / 24
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    stroke(pts, width, rgb)


# ------------------------------------------------------------------- palette
INK = (43, 32, 28)
WALL_T, WALL_B = (28, 84, 94), (17, 56, 70)
TILE = (36, 98, 108)
GLOW1, GLOW2, GLOW3 = (214, 138, 78), (238, 176, 104), (250, 208, 144)
WOOD, WOOD_D, WOOD_L = (172, 116, 66), (138, 88, 46), (196, 140, 84)
CREAM, CREAM_D = (250, 240, 220), (222, 204, 172)
ENAMEL, ENAMEL_D = (244, 238, 226), (206, 198, 180)
TEAL, TEAL_D = (38, 140, 140), (24, 102, 108)
FACE = (22, 44, 54)
EYE = (255, 196, 84)
RED, RED_D = (214, 64, 56), (172, 42, 40)
PINK = (246, 150, 140)
CRUST, CRUST_D, CRUST_L = (196, 120, 52), (146, 80, 32), (226, 158, 80)
CRUMB = (250, 228, 182)
FLOUR, FLOUR_S = (255, 252, 244), (232, 222, 200)
SILVER, SILVER_D = (196, 206, 212), (138, 152, 160)
SACK, SACK_D = (236, 220, 190), (198, 176, 140)
YEL = (252, 204, 76)
WHITE = (255, 255, 255)


# ------------------------------------------------------------------ kitchen
def kitchen():
    for y in range(0, 848, 4):                    # teal wall gradient
        t = y / 848.0
        c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        fill_poly([(0, y), (1024, y), (1024, y + 4), (0, y + 4)], c)
    for y in range(106, 848, 106):                # subtle tile grid
        stroke([(0, y), (1024, y)], 3, TILE)
    for x in range(64, 1024, 128):
        stroke([(x, 0), (x, 848)], 3, TILE)
    # warm arched oven-glow halo behind the hero (spotlight): an arch,
    # flat at the counter, so it reads as oven light, not a giant egg
    for rx, top, col in ((398, 44, GLOW1), (354, 86, GLOW2), (306, 130, GLOW3)):
        arch = [(512 - rx, 848), (512 - rx, top + rx * 0.72)]
        arch += [(512 + rx * math.cos(a), top + rx * 0.72 + rx * 0.72 * math.sin(a))
                 for a in [math.pi + math.pi * i / 24 for i in range(25)]]
        arch += [(512 + rx, 848)]
        fill_poly(arch, col)
    # shelf with jars, top left (muted, out of the hero's way)
    rrect(36, 196, 308, 216, 8, WOOD_D, INK, 5)
    for jx, jw, jh, jc in ((62, 52, 74, (200, 120, 70)), (132, 44, 58, (150, 170, 120)),
                           (192, 56, 86, (210, 170, 90)), (258, 40, 52, (170, 110, 110))):
        rrect(jx, 196 - jh, jx + jw, 196, 10, jc, INK, 5)
        rrect(jx + 4, 196 - jh - 14, jx + jw - 4, 196 - jh + 4, 6, WOOD_D, INK, 4)
    # hanging utensils, top right silhouettes
    stroke([(742, 84), (990, 84)], 7, WOOD_D)
    for ux, kind in ((776, "ladle"), (848, "whisk"), (922, "spatula")):
        stroke([(ux, 84), (ux, 128)], 6, SILVER_D)
        if kind == "ladle":
            blob(ux, 156, 30, 34, SILVER, INK, 5)
            blob(ux, 152, 20, 24, SILVER_D)
        elif kind == "whisk":
            for dx in (-20, -10, 0, 10, 20):
                stroke(bez((ux, 128), (ux + dx * 1.4, 168), (ux + dx * 1.4, 196),
                           (ux, 216)), 5, SILVER)
        else:
            rrect(ux - 26, 128, ux + 26, 196, 12, SILVER, INK, 5)
            for dx in (-13, 0, 13):
                stroke([(ux + dx, 142), (ux + dx, 182)], 5, SILVER_D)
    # counter: top surface + front edge
    fill_poly([(0, 848), (1024, 848), (1024, 1024), (0, 1024)], WOOD)
    fill_poly([(0, 848), (1024, 848), (1024, 892), (0, 892)], WOOD_L)
    stroke([(0, 848), (1024, 848)], 7, WOOD_D)
    stroke([(0, 892), (1024, 892)], 6, WOOD_D)
    # cabinet doors on the counter front + a hanging towel
    for dx in (70, 392, 714):
        rrect(dx, 916, dx + 252, 1006, 14, (156, 102, 56), WOOD_D, 6)
        rrect(dx + 22, 934, dx + 230, 990, 10, WOOD, WOOD_D, 4)
        disc(dx + 126, 928, 9, YEL)
    shape([(652, 892), (712, 892), (718, 982), (658, 988)], CREAM, INK, 5)
    stroke([(660, 936), (714, 934)], 8, RED)
    stroke([(662, 958), (716, 956)], 8, RED)


def flour_sack():
    """Giant flour sack left of the robot: the tiny-scale cue."""
    pts = (bez((128, 848), (104, 760), (112, 680), (150, 622)) +
           bez((150, 622), (196, 596), (262, 596), (292, 628)) +
           bez((292, 628), (318, 700), (312, 790), (300, 848)))
    shape(pts, SACK, INK, 7)
    blob(220, 624, 78, 30, FLOUR, INK, 6)          # flour mound in the mouth
    blob(196, 612, 42, 22, WHITE)
    shape([(146, 648), (298, 648), (306, 692), (140, 692)], SACK_D, INK, 6)
    # wheat emblem on the sack
    stroke([(222, 826), (222, 724)], 7, CRUST_D)
    for i in range(4):
        gy = 812 - i * 24
        blob(202, gy, 20, 11, CRUST, INK, 4, rot=-0.7)
        blob(242, gy, 20, 11, CRUST, INK, 4, rot=0.7)
    blob(222, 714, 13, 22, CRUST, INK, 4)
    splotch(158, 860, 34, FLOUR, 0.95, seed=2)     # spilled flour at its feet
    splotch(296, 864, 26, FLOUR, 0.9, seed=5)


def rolling_pin():
    """Oversized rolling pin lying on the counter, right foreground."""
    # barrel: a fat cylinder with round end caps, handles both ends
    rrect(724, 796, 944, 852, 27, WOOD_L, INK, 6)
    blob(834, 812, 104, 15, (216, 168, 110))
    blob(724, 824, 17, 28, (196, 140, 84), INK, 5)
    blob(944, 824, 17, 28, (196, 140, 84), INK, 5)
    stroke([(712, 824), (668, 824)], 20, WOOD_D)
    disc(664, 824, 15, WOOD_D)
    stroke([(956, 824), (998, 824)], 20, WOOD_D)
    disc(1002, 824, 15, WOOD_D)
    splotch(792, 814, 28, FLOUR, 0.85, seed=3)     # flour on the pin too
    splotch(884, 826, 22, FLOUR, 0.8, seed=7)


def footprints():
    """Flour footprint trail: sack -> robot, the story of the morning."""
    for fx, fy, rot in ((336, 866, 0.5), (378, 878, -0.4), (420, 864, 0.5)):
        blob(fx, fy, 13, 19, FLOUR, None, rot=rot)
        for dx in (-10, -3, 4, 10):
            disc(fx + dx, fy - 22, 5, FLOUR)


# --------------------------------------------------------------------- loaf
def loaf():
    """Hilariously lopsided sourdough: collapsed left, ballooned right."""
    pts = []
    pts += bez((322, 316), (296, 286), (300, 238), (348, 216))      # sad left
    pts += bez((348, 216), (392, 196), (428, 210), (470, 192))      # sag dip
    pts += bez((470, 192), (528, 104), (618, 62), (698, 94))         # balloon
    pts += bez((698, 94), (792, 126), (820, 212), (790, 284))       # bulge
    pts += bez((790, 284), (778, 308), (752, 316), (720, 318))
    pts += [(360, 318)]
    shape(pts, CRUST, INK, 8)
    # golden top light on the ballooned side
    top = (bez((500, 172), (568, 104), (640, 82), (696, 108)) +
           bez((696, 108), (756, 134), (782, 196), (772, 252)) +
           bez((772, 252), (700, 214), (580, 196), (500, 172)))
    fill_poly(top, CRUST_L)
    # collapsed left: darker, wrinkled
    left = (bez((322, 310), (308, 260), (330, 220), (384, 204)) +
            bez((384, 204), (420, 196), (448, 206), (470, 196)) +
            bez((470, 196), (452, 252), (420, 296), (392, 312)) +
            [(322, 310)])
    fill_poly(left, (172, 98, 44))
    for wy in (238, 264, 288):                    # collapse wrinkles
        stroke(bez((336, wy), (372, wy - 12), (410, wy + 8), (444, wy - 6)),
               6, CRUST_D)
    # the score: pale slash sweeping up the balloon, with its ear ridge
    slash = (bez((540, 196), (612, 138), (676, 116), (730, 140)) +
             bez((730, 140), (676, 150), (606, 176), (556, 214)) +
             [(540, 196)])
    shape(slash, CRUMB, CRUST_D, 5)
    stroke(bez((548, 188), (618, 128), (680, 106), (736, 132)), 13, CRUST_D)
    stroke(bez((548, 188), (618, 128), (680, 106), (736, 132)), 6, (238, 182, 104))
    # sag fold where the heavy side slumps over the tray edge
    stroke(bez((724, 268), (762, 282), (782, 300), (780, 318)), 9, CRUST_D)
    stroke(bez((706, 292), (740, 302), (758, 312), (756, 320)), 7, CRUST_D)
    # flour dusting on top + a few cracks
    splotch(636, 104, 44, FLOUR, 0.75, seed=1)
    splotch(724, 168, 30, FLOUR, 0.6, seed=4)
    splotch(420, 214, 26, FLOUR, 0.55, seed=6)
    stroke(bez((596, 252), (628, 238), (652, 250), (686, 240)), 5, CRUST_D)
    stroke(bez((664, 286), (694, 274), (716, 284), (742, 276)), 5, CRUST_D)
    # tiny summit flag planted on the peak: pure pride
    stroke([(648, 92), (644, 26)], 7, WOOD_D)
    shape([(644, 26), (716, 42), (646, 62)], RED, INK, 5)
    disc(644, 24, 8, YEL)


def tray():
    blob(552, 330, 316, 40, SILVER_D, INK, 7)
    blob(552, 322, 300, 34, SILVER)
    blob(552, 318, 252, 25, (222, 230, 234))
    splotch(360, 322, 30, FLOUR, 0.8, seed=8)      # flour spilled on tray
    splotch(742, 326, 24, FLOUR, 0.7, seed=2)


# -------------------------------------------------------------------- robot
def arm(side):
    """Segmented arm reaching up to grip the tray. side=-1 left, +1 right."""
    sx, sy = 500 + side * 118, 652                 # shoulder
    ex, ey = 500 + side * 238, 520                 # elbow, bowed out
    hx, hy = 552 + side * 268, 344                 # hand under tray rim
    stroke(bez((sx, sy), (ex, sy - 40), (ex, ey + 60), (ex, ey)), 52, INK)
    stroke(bez((sx, sy), (ex, sy - 40), (ex, ey + 60), (ex, ey)), 40, ENAMEL)
    stroke(bez((ex, ey), (ex + side * 26, ey - 90), (hx - side * 30, hy + 70),
               (hx, hy)), 48, INK)
    stroke(bez((ex, ey), (ex + side * 26, ey - 90), (hx - side * 30, hy + 70),
               (hx, hy)), 36, ENAMEL)
    blob(ex, ey, 29, 29, TEAL, INK, 6)              # elbow joint
    blob(sx, sy, 34, 34, TEAL, INK, 6)              # shoulder joint
    # mitten hand gripping the rim, fingers curled over the top
    blob(hx, hy + 6, 36, 30, RED, INK, 6)
    for i in range(3):
        blob(hx + side * (i * 22 - 22), hy - 16, 13, 17, RED, INK, 5)
    splotch(sx + side * 30, sy - 66, 24, FLOUR, 0.85, seed=side + 3)


def robot():
    global LEAN
    LEAN = -0.088                                  # counter-lean, away from loaf
    # legs: left planted, right up on tiptoe (effort + earnestness)
    stroke([(452, 786), (438, 832)], 44, INK)
    stroke([(452, 786), (438, 832)], 32, TEAL_D)
    stroke([(548, 786), (600, 806)], 44, INK)
    stroke([(548, 786), (600, 806)], 32, TEAL_D)
    blob(430, 840, 52, 24, RED, INK, 6)            # planted boot
    blob(430, 832, 44, 16, (232, 96, 84))
    blob(622, 812, 48, 22, RED, INK, 6, rot=-0.7)   # tiptoe boot, heel up
    # body: small rounded enamel torso
    blob(500, 692, 132, 118, ENAMEL, INK, 8)
    blob(500, 716, 104, 88, ENAMEL_D)
    blob(500, 700, 104, 92, ENAMEL)
    # apron with pocket + flour handprints
    apron = (bez((428, 640), (420, 730), (436, 788), (470, 800)) +
             [(536, 800)] +
             bez((566, 788), (582, 724), (576, 656), (564, 638)) +
             bez((564, 638), (520, 622), (468, 622), (428, 640)))
    shape(apron, (206, 224, 226), INK, 6)           # pale blue-grey apron
    stroke([(434, 664), (572, 664)], 6, (168, 192, 198))
    rrect(472, 736, 534, 784, 12, (186, 206, 210), INK, 5)  # pocket
    shape([(486, 738), (520, 738), (503, 716)], RED, INK, 4)  # hanky corner
    for hx, hy, rot in ((462, 706, -0.4), (542, 698, 0.5)):
        blob(hx + 3, hy + 4, 16, 20, FLOUR_S, None, rot=rot)
        blob(hx, hy, 15, 19, FLOUR, None, rot=rot)  # flour handprint
        for i in range(4):
            disc(hx - 21 + i * 14, hy - 32 - (6 if i in (1, 2) else 0), 8, FLOUR)
    # red neckerchief, big enough to read
    shape([(438, 600), (566, 600), (502, 682)], RED, INK, 6)
    disc(502, 608, 19, RED_D)
    disc(502, 608, 10, RED)
    arm(-1)
    arm(1)
    # head: big dome, dark face screen, glowing eyes looking UP at the loaf
    blob(500, 500, 162, 140, ENAMEL, INK, 8)
    blob(500, 468, 138, 104, WHITE)                 # dome light
    blob(500, 500, 162, 140, ENAMEL, INK, 8)
    rrect(382, 428, 618, 584, 66, FACE, INK, 7)     # face screen
    # ears / side dials
    blob(338, 512, 26, 40, TEAL, INK, 6)
    blob(662, 512, 26, 40, TEAL, INK, 6)
    disc(338, 512, 11, YEL)
    disc(662, 512, 11, YEL)
    # eyes: tall ovals, pupils high (gazing up at the trophy)
    for ex in (452, 548):
        blob(ex, 494, 34, 44, EYE)
        blob(ex + 8, 468, 14, 18, INK)              # pupils high: gazing up
        disc(ex + 13, 460, 6, WHITE)
    arc(452, 456, 34, 18, math.pi * 1.15, math.pi * 1.85, 9, EYE)   # brows up
    arc(548, 456, 34, 18, math.pi * 1.15, math.pi * 1.85, 9, EYE)
    # beaming open smile
    smile = bez((456, 538), (478, 578), (524, 578), (546, 536)) + \
        bez((546, 536), (520, 552), (482, 552), (456, 538))
    shape(smile, (255, 240, 214), INK, 5)
    blob(404, 540, 24, 15, PINK)                    # rosy cheek lights
    blob(596, 540, 24, 15, PINK)
    # chef hat knocked askew on the left side of the head (clear of the tray)
    def rot_pts(pts, cx, cy, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        return [(cx + (x - cx) * ca - (y - cy) * sa,
                 cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]
    hat = (bez((330, 452), (292, 404), (306, 348), (360, 340)) +
           bez((360, 340), (382, 308), (440, 308), (458, 344)) +
           bez((458, 344), (500, 356), (504, 408), (474, 448)) +
           bez((474, 448), (426, 468), (368, 468), (330, 452)))
    shape(rot_pts(hat, 402, 410, -0.42), WHITE, INK, 7)
    band = [(338, 446), (478, 438), (482, 474), (344, 482)]
    shape(rot_pts(band, 402, 410, -0.42), CREAM, INK, 6)
    splotch(356, 392, 30, FLOUR_S, 0.9, seed=4)
    splotch(420, 352, 20, FLOUR_S, 0.8, seed=9)
    # antenna poking out beside the hat, bulb glowing clear of the tray
    stroke([(596, 414), (644, 388)], 9, TEAL_D)
    disc(654, 384, 17, YEL)
    stroke(ellipse_pts(654, 384, 17, 17), 5, INK, closed=True)
    disc(648, 378, 6, WHITE)
    # flour dusting all over the hero
    splotch(392, 452, 36, FLOUR, 0.9, seed=1)
    splotch(614, 452, 28, FLOUR, 0.85, seed=6)
    splotch(500, 606, 30, FLOUR, 0.8, seed=3)
    splotch(398, 700, 26, FLOUR, 0.75, seed=8)
    # tray + loaf ride on top, inside the same lean
    tray()
    loaf()
    LEAN = 0.0


def atmosphere():
    # sparkles of pride around the loaf
    for sx, sy, r in ((252, 150, 26), (856, 120, 30), (884, 268, 22),
                      (214, 300, 20), (770, 52, 20)):
        sparkle(sx, sy, r, YEL)
        disc(sx, sy, 6, WHITE)
    # drifting flour dust puffs, soft and small
    for cx, cy, s in ((248, 478, 26), (808, 478, 28), (296, 648, 20),
                      (764, 648, 22)):
        splotch(cx, cy, s, FLOUR, 0.75, seed=int(cx) % 7)
def render():
    kitchen()
    # soft shadow under the hero on the counter, under everything else
    blend_poly(ellipse_pts(512, 862, 250, 30), (90, 52, 26), 0.35)
    flour_sack()
    rolling_pin()
    footprints()
    atmosphere()          # sparkles behind the loaf edges is fine
    robot()


# ------------------------------------------------------------------ PNG out
def downscale():
    rows = []
    for y in range(OUT):
        row = bytearray(OUT * 3)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        for x in range(OUT):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            for c in range(3):
                row[3 * x + c] = (buf[i0 + c] + buf[i0 + 3 + c] +
                                  buf[i1 + c] + buf[i1 + 3 + c] + 2) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    render()
    data = png_bytes(downscale())
    with open(out, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
