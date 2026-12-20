#!/usr/bin/env python3
"""World's Worst Guard Dog: The Snack Heist.
One original, completely wordless comedy image, drawn with the stdlib only.
A huge, beaming guard dog (cap + star badge) proudly boosts a tiny raccoon
onto the kitchen counter so it can raid the cookie jar.
Writes /output/entry.png (1024x1024, under the 1 MiB gate)."""
import math, os, random, struct, zlib

W = H = 1024
px = bytearray(W * H * 3)
rng = random.Random(20261220)

# ---------- palette ----------
INK      = (43, 30, 38)
WALL_T   = (255, 214, 165)
WALL_B   = (244, 164, 116)
TILE     = (94, 178, 172)
TILE_D   = (62, 138, 138)
CAB      = (48, 116, 122)
CAB_D    = (34, 86, 96)
WOOD     = (176, 108, 62)
WOOD_D   = (128, 72, 40)
FLOOR_A  = (238, 205, 168)
FLOOR_B  = (196, 120, 92)
NIGHT    = (34, 48, 96)
NIGHT_D  = (20, 30, 66)
MOON     = (255, 240, 190)
DOG      = (232, 164, 92)     # warm golden fur
DOG_D    = (186, 116, 60)
DOG_L    = (255, 224, 176)    # muzzle / belly cream
EAR      = (122, 72, 44)
CAP      = (44, 84, 168)      # guard blue
CAP_D    = (30, 58, 122)
GOLD     = (255, 196, 52)
RED      = (214, 62, 72)
PINK     = (255, 138, 152)
TONGUE   = (244, 110, 138)
WHITE    = (255, 252, 244)
RAC      = (150, 152, 162)    # raccoon grey
RAC_D    = (74, 76, 92)       # mask / stripes
RAC_L    = (226, 228, 232)
COOKIE   = (206, 142, 74)
COOKIE_D = (150, 94, 44)
CHOC     = (84, 48, 32)
GLASS    = (196, 232, 238)
SACK     = (140, 102, 66)
CHEESE   = (255, 204, 72)

def clamp(v): return 0 if v < 0 else 255 if v > 255 else v

def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i], px[i+1], px[i+2] = c

def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i]   = clamp(int(px[i]   * (1-a) + c[0] * a))
        px[i+1] = clamp(int(px[i+1] * (1-a) + c[1] * a))
        px[i+2] = clamp(int(px[i+2] * (1-a) + c[2] * a))

def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W, int(x1))
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, int(y0)), min(H, int(y1))):
        i = (y * W + x0) * 3
        px[i:i+len(row)] = row

def ellipse(cx, cy, rx, ry, c, rot=0.0):
    if rx <= 0 or ry <= 0: return
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry) + 2
    for y in range(max(0, int(cy-R)), min(H, int(cy+R+1))):
        dy = y - cy
        # scanline extent of a rotated ellipse, solved per row
        # (u/rx)^2+(v/ry)^2<=1 with u=dx*cr+dy*sr, v=-dx*sr+dy*cr
        A = (cr/rx)**2 + (sr/ry)**2
        B = 2*dy*cr*sr*(1/rx**2 - 1/ry**2)
        C = dy*dy*((sr/rx)**2 + (cr/ry)**2) - 1
        disc = B*B - 4*A*C
        if disc < 0: continue
        s = math.sqrt(disc)
        xa = int(cx + (-B - s) / (2*A)); xb = int(cx + (-B + s) / (2*A))
        xa, xb = max(0, xa), min(W-1, xb)
        if xb < xa: continue
        row = bytes(c) * (xb - xa + 1)
        i = (y * W + xa) * 3
        px[i:i+len(row)] = row

def disc(cx, cy, r, c): ellipse(cx, cy, r, r, c)

def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys))+1)):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i+1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs)-1, 2):
            xa, xb = max(0, int(xs[i])), min(W-1, int(xs[i+1]))
            if xb >= xa:
                row = bytes(c) * (xb - xa + 1)
                j = (y * W + xa) * 3
                px[j:j+len(row)] = row

def line(x1, y1, x2, y2, w, c):
    """Thick round-capped line by stamping discs along it."""
    d = math.hypot(x2-x1, y2-y1)
    steps = max(1, int(d / max(1.0, w * 0.35)))
    r = w / 2
    for i in range(steps + 1):
        t = i / steps
        disc(x1 + (x2-x1)*t, y1 + (y2-y1)*t, r, c)

def curve(pts, w, c):
    """Smooth thick curve through points (Catmull-Rom sampling)."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    prev = None
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i-1], P[i], P[i+1], P[i+2]
        for s in range(17):
            t = s / 16; t2, t3 = t*t, t*t*t
            x = 0.5*((2*p1[0]) + (-p0[0]+p2[0])*t + (2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2 + (-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3)
            y = 0.5*((2*p1[1]) + (-p0[1]+p2[1])*t + (2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2 + (-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3)
            if prev: line(prev[0], prev[1], x, y, w, c)
            prev = (x, y)

def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(8, int(abs(a1-a0) * max(rx, ry) / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1-a0) * i / steps
        p = (cx + rx*math.cos(a), cy + ry*math.sin(a))
        if prev: line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p

def outlined_ellipse(cx, cy, rx, ry, fill, rot=0.0, ow=7):
    ellipse(cx, cy, rx+ow, ry+ow, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)

def star(cx, cy, r, c, rot=-math.pi/2):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = rot + i * math.pi / 5
        pts.append((cx + rr*math.cos(a), cy + rr*math.sin(a)))
    poly(pts, c)

def heart(cx, cy, s, c):
    disc(cx - s*0.45, cy - s*0.25, s*0.52, c)
    disc(cx + s*0.45, cy - s*0.25, s*0.52, c)
    poly([(cx-s*0.92, cy-s*0.05), (cx+s*0.92, cy-s*0.05), (cx, cy+s)], c)

def cookie(cx, cy, r, rot=0.0):
    outlined_ellipse(cx, cy, r, r*0.92, COOKIE, rot, 4)
    ellipse(cx-r*0.25, cy-r*0.3, r*0.55, r*0.4, (224, 166, 96), rot)
    for _ in range(7):
        a = rng.uniform(0, 6.28); d = rng.uniform(0, r*0.68)
        disc(cx + d*math.cos(a), cy + d*math.sin(a)*0.9, max(2.5, r*0.14), CHOC)

# ================= background: warm kitchen at night =================
for y in range(H):                      # wall gradient
    t = y / H
    c = tuple(clamp(int(WALL_T[i]*(1-t) + WALL_B[i]*t)) for i in range(3))
    rect(0, y, W, y+1, c)
# subtle wallpaper dots
for gy in range(24, 700, 46):
    for gx in range(24 + (gy//46 % 2)*23, W, 46):
        disc(gx, gy, 4, (250, 190, 138))

# window, top right: night sky, moon, stars, open sash (the way in!)
rect(726, 34, 986, 322, INK)
for y in range(46, 310):
    t = (y-46)/264
    c = tuple(clamp(int(NIGHT[i]*(1-t) + NIGHT_D[i]*t)) for i in range(3))
    rect(738, y, 974, y+1, c)
for _ in range(70):
    sx, sy = rng.uniform(748, 964), rng.uniform(56, 300)
    disc(sx, sy, rng.uniform(1.5, 3.5), (255, 246, 205))
disc(905, 112, 42, MOON); disc(888, 100, 38, NIGHT)      # crescent
rect(848, 46, 862, 310, WOOD_D); rect(738, 168, 974, 182, WOOD_D)
poly([(738, 310), (860, 310), (800, 200), (738, 226)], (86, 60, 44))  # open sash shadow
# curtains
for side, x0 in ((0, 700), (1, 958)):
    for i in range(5):
        ellipse(x0 + i*13, 170, 15, 150, (196, 74, 92) if i % 2 else (172, 56, 78))
rect(694, 22, 1010, 40, WOOD_D)
disc(694, 31, 13, GOLD); disc(1010, 31, 13, GOLD)
# moonlight spill toward the counter, kept close to the wall tone
poly([(760, 322), (970, 322), (1024, 560), (640, 520)], (250, 222, 178))

# clock with hands only (no numerals), top centre-left
disc(560, 118, 66, INK); disc(560, 118, 57, WHITE)
for i in range(12):
    a = i * math.pi / 6
    disc(560 + 46*math.cos(a), 118 + 46*math.sin(a), 4, INK)
line(560, 118, 560, 78, 8, INK); line(560, 118, 592, 134, 8, INK); disc(560, 118, 8, RED)

# shelf top-left with snack jars (blank glass, no labels)
rect(36, 196, 372, 216, WOOD_D); rect(36, 188, 372, 198, WOOD)
for jx, jr, fill in ((96, 40, COOKIE), (196, 34, (232, 120, 110)), (286, 44, CHEESE)):
    rect(jx-jr, 196-jr*2.1, jx+jr, 196, INK)
    rect(jx-jr+5, 196-jr*2.1+5, jx+jr-5, 191, GLASS)
    for _ in range(16):
        disc(rng.uniform(jx-jr+12, jx+jr-12), rng.uniform(196-jr*1.5, 182), jr*0.3, fill)
    rect(jx-jr-4, 196-jr*2.1-16, jx+jr+4, 196-jr*2.1, RED)
    disc(jx, 196-jr*2.1-22, 9, GOLD)

# tile backsplash behind the counter
rect(452, 322, W, 452, TILE_D)
for ty in range(330, 448, 42):
    for tx in range(460 + ((ty//42) % 2)*42, W, 84):
        rect(tx, ty, tx+76, ty+34, TILE)
        rect(tx, ty, tx+76, ty+7, (140, 214, 204))

# hanging utensils on the backsplash (shapes only)
for ux in (520, 592):
    line(ux, 336, ux, 392, 7, (90, 90, 100))
    ellipse(ux, 414, 20, 26, (170, 178, 188)); ellipse(ux, 414, 12, 18, (120, 128, 140))

# ================= counter + cabinets (right half) =================
rect(452, 452, W, 500, INK)
rect(460, 458, W, 494, WOOD)
for i in range(26):                     # wood grain
    gy = rng.uniform(462, 490)
    curve([(470, gy), (650, gy+rng.uniform(-4, 4)), (850, gy+rng.uniform(-4, 4)), (1016, gy)], 2.5, WOOD_D)
rect(492, 500, W, 838, CAB_D)
for dx in (512, 700, 888):              # cabinet doors
    rect(dx, 524, dx+168, 812, INK)
    rect(dx+8, 532, dx+160, 804, CAB)
    rect(dx+26, 552, dx+142, 784, CAB_D)
    rect(dx+34, 560, dx+134, 776, CAB)
    disc(dx+142, 668, 11, GOLD)
rect(492, 838, W, 862, INK)             # kick plate

# floor: big warm checkerboard in perspective-ish rows
rect(0, 838, W, H, FLOOR_A)
for row in range(4):
    y0 = 838 + row*48; hh = 48
    off = (row % 2) * 86
    for fx in range(-1, 8):
        if (fx + row) % 2 == 0:
            rect(fx*172 + off, y0, fx*172 + off + 172, y0+hh, FLOOR_B)
rect(0, 838, W, 848, WOOD_D)
# rug under the dog
ellipse(320, 962, 300, 58, (172, 56, 78))
ellipse(320, 962, 262, 44, (196, 74, 92))
ellipse(320, 962, 210, 32, (222, 110, 118))

# dog bed, empty and ignored, bottom right; food bowl beside it
ellipse(848, 948, 150, 52, INK); ellipse(848, 940, 142, 46, CAP)
ellipse(848, 936, 104, 32, CAP_D); ellipse(848, 932, 88, 24, (86, 130, 200))
poly([(612, 936), (700, 936), (682, 982), (630, 982)], INK)
poly([(620, 940), (692, 940), (678, 974), (634, 974)], RED)
ellipse(656, 938, 38, 10, COOKIE_D)
for _ in range(10):
    disc(rng.uniform(628, 686), rng.uniform(932, 944), 6, COOKIE)

# paw-print trail from window side across counter to the jar
for (fx, fy, fr) in ((952, 470, .9), (900, 478, .8), (660, 486, .7), (600, 928, 1.0), (520, 962, 1.1)):
    ellipse(fx, fy, 13*fr, 10*fr, (120, 78, 52))
    for k in (-1, 0, 1):
        disc(fx + k*13*fr, fy - 14*fr, 5.5*fr, (120, 78, 52))

# ================= snacks on the counter =================
# cupcake stand far right
line(958, 452, 958, 404, 9, INK); ellipse(958, 452, 44, 10, (170, 178, 188))
ellipse(958, 398, 58, 14, INK); ellipse(958, 394, 54, 12, WHITE)
for cxp, frost in ((922, PINK), (958, (150, 210, 240)), (994, (190, 160, 230))):
    poly([(cxp-24, 394), (cxp+24, 394), (cxp+15, 362), (cxp-15, 362)], (240, 200, 120))
    disc(cxp, 356, 24, frost); disc(cxp-14, 366, 15, frost); disc(cxp+14, 366, 15, frost)
    disc(cxp, 334, 8, RED)
# cheese wedge + donut stack, left end of counter
poly([(500, 452), (586, 452), (586, 404)], INK)
poly([(508, 446), (578, 446), (578, 414)], CHEESE)
for hx, hy, hr in ((548, 434, 9), (566, 422, 6), (530, 440, 5)):
    disc(hx, hy, hr, (232, 172, 48))
for i, icing in enumerate((PINK, (150, 210, 240), (140, 96, 60))):
    dy = 440 - i*26
    outlined_ellipse(640, dy, 42, 20, (232, 180, 110), 0, 4)
    ellipse(640, dy-6, 40, 16, icing); ellipse(640, dy-6, 13, 7, (232, 180, 110))
    for _ in range(12):
        disc(rng.uniform(606, 674), dy + rng.uniform(-16, 2), 3,
             rng.choice([RED, GOLD, TILE, WHITE]))

# tipped cookie jar on the counter, mouth toward the raccoon
jar_cx, jar_cy, jar_rot = 858, 398, -0.5
outlined_ellipse(jar_cx, jar_cy, 78, 62, GLASS, jar_rot, 6)
for _ in range(22):                     # cookies visible through glass
    a = rng.uniform(0, 6.28); d = rng.uniform(0, 46)
    cookie(jar_cx + d*math.cos(a), jar_cy + d*math.sin(a)*0.75, rng.uniform(15, 22), rng.uniform(0, 3))
ellipse(jar_cx-58, jar_cy+34, 30, 44, INK, jar_rot)          # jar mouth rim
ellipse(jar_cx-58, jar_cy+34, 22, 36, (70, 44, 34), jar_rot)
cookie(jar_cx-66, jar_cy+40, 20, 0.6)                        # one escaping
# jar lid spun away on the counter
outlined_ellipse(972, 478, 34, 13, RED, 0.15, 4); disc(972, 466, 8, GOLD)
# milk bottle knocked but upright-ish
rect(770, 372, 806, 452, INK); rect(776, 378, 800, 446, WHITE)
rect(782, 348, 794, 376, INK); rect(786, 352, 790, 372, WHITE); rect(778, 340, 798, 354, RED)

def ellipse_alpha(cx, cy, rx, ry, c, a):
    for y in range(max(0, int(cy-ry)), min(H, int(cy+ry+1))):
        t = (y-cy)/ry
        if abs(t) >= 1: continue
        dx = rx * math.sqrt(1-t*t)
        for x in range(max(0, int(cx-dx)), min(W, int(cx+dx+1))):
            blend(x, y, c, a)

# soft contact shadows so the pair sit in the room
ellipse_alpha(340, 972, 290, 44, (90, 44, 40), 0.35)
ellipse_alpha(712, 470, 130, 20, (90, 44, 40), 0.30)
ellipse_alpha(866, 466, 96, 16, (90, 44, 40), 0.28)

# the guard's flashlight, dropped and forgotten, beam pointing at the snacks
poly([(118, 884), (470, 800), (500, 884), (150, 936)], (255, 246, 200))
ellipse_alpha(320, 868, 190, 52, (255, 246, 196), 0.45)
curve([(66, 928), (116, 906), (158, 894)], 40, INK)
curve([(66, 928), (116, 906), (158, 894)], 28, CAP_D)
outlined_ellipse(166, 892, 26, 34, GOLD, 0.9, 5)
ellipse(170, 890, 15, 23, (255, 250, 214), 0.9)

# ================= THE DOG: huge, proud, helping =================
# wagging tail, far left, with motion arcs
curve([(150, 760), (66, 700), (44, 596), (86, 516)], 54, INK)
curve([(150, 760), (66, 700), (44, 596), (86, 516)], 40, DOG)
curve([(86, 516), (96, 478), (124, 452)], 40, DOG_L)
for r in (86, 122, 158):
    arc(120, 640, r, r*1.15, math.radians(150), math.radians(232), 9, (255, 240, 210))
# hind legs + big feet planted on the rug
for lx, fx in ((238, 214), (428, 462)):
    curve([(lx, 760), (lx-6, 856), (fx, 922)], 92, INK)
    curve([(lx, 760), (lx-6, 856), (fx, 922)], 74, DOG)
    outlined_ellipse(fx, 946, 74, 34, DOG_L, 0, 6)
    for tx in (-38, 0, 38):
        arc(fx+tx, 940, 15, 20, math.radians(200), math.radians(340), 6, INK)
# body: big friendly barrel, leaning toward the counter
outlined_ellipse(336, 664, 216, 252, DOG, -0.10, 8)
ellipse(372, 716, 140, 178, DOG_L, -0.08)                    # belly
for _ in range(240):                    # fur strokes on the body
    a = rng.uniform(0, 6.28); d = math.sqrt(rng.uniform(0, 1))
    fx = 336 + 200*d*math.cos(a); fy = 664 + 236*d*math.sin(a)
    line(fx, fy, fx + rng.uniform(-6, 10), fy + rng.uniform(10, 24), 3.5,
         DOG_D if rng.random() < 0.6 else (244, 190, 122))
ellipse(372, 716, 128, 164, DOG_L, -0.08)                    # re-clean belly
# boosting arm: shoulder -> paw held flat under the raccoon's feet
curve([(478, 574), (566, 516), (646, 452)], 96, INK)
curve([(478, 574), (566, 516), (646, 452)], 78, DOG)
for _ in range(60):
    t = rng.random()
    fx = 478 + 168*t + rng.uniform(-26, 26); fy = 574 - 122*t + rng.uniform(-24, 24)
    line(fx, fy, fx+8, fy+14, 3.5, DOG_D)
outlined_ellipse(676, 442, 66, 34, DOG_L, -0.12, 6)          # the boost paw
for tx in (-36, 0, 36):
    arc(676+tx, 436, 14, 17, math.radians(190), math.radians(350), 6, INK)
# other arm: enthusiastic thumbs-up to the viewer
curve([(196, 586), (116, 548), (92, 470)], 88, INK)
curve([(196, 586), (116, 548), (92, 470)], 70, DOG)
outlined_ellipse(92, 448, 52, 56, DOG_L, 0.1, 6)             # fist
outlined_ellipse(118, 382, 24, 52, DOG_L, -0.25, 6)         # thumb up!
for tx in (-26, 2, 30):
    arc(92+tx, 452, 13, 18, math.radians(200), math.radians(340), 6, INK)

# collar with a gold star badge + dangling keys (he handed over the keys!)
arc(336, 470, 168, 96, math.radians(18), math.radians(162), 40, INK)
arc(336, 470, 168, 96, math.radians(18), math.radians(162), 28, RED)
disc(336, 566, 40, INK); disc(336, 566, 33, GOLD); star(336, 566, 25, (255, 226, 120))
line(438, 528, 462, 574, 7, (150, 156, 168))                 # key ring
disc(466, 582, 15, (170, 178, 188)); disc(466, 582, 8, DOG_L)
line(466, 596, 466, 634, 9, GOLD); line(466, 622, 484, 622, 8, GOLD); line(466, 634, 482, 634, 8, GOLD)

# head: enormous, beaming, eyes up at his new best friend
outlined_ellipse(322, 292, 196, 182, DOG, 0.04, 8)
for _ in range(170):                    # head fur
    a = rng.uniform(0, 6.28); d = math.sqrt(rng.uniform(0.35, 1))
    fx = 322 + 184*d*math.cos(a); fy = 292 + 170*d*math.sin(a)
    if fy > 400: continue
    line(fx, fy, fx + rng.uniform(-5, 8), fy + rng.uniform(8, 18), 3.5,
         DOG_D if rng.random() < 0.55 else (244, 190, 122))
# floppy ears, flying with excitement
outlined_ellipse(140, 300, 58, 128, EAR, 0.38, 7)
outlined_ellipse(506, 286, 54, 118, EAR, -0.42, 7)
ellipse(148, 316, 32, 92, (150, 94, 58), 0.38)
ellipse(498, 300, 29, 84, (150, 94, 58), -0.42)
# guard cap, tilted at a jaunty, unprofessional angle
ellipse(318, 140, 158, 74, INK, -0.10)
ellipse(318, 132, 150, 68, CAP, -0.10)
ellipse(318, 112, 104, 44, (70, 116, 196), -0.10)
poly([(452, 158), (576, 196), (566, 226), (440, 196)], INK)  # brim toward raccoon
poly([(450, 164), (562, 198), (554, 218), (442, 192)], CAP_D)
disc(318, 66, 17, GOLD)
disc(428, 128, 30, INK); disc(428, 128, 24, GOLD); star(428, 128, 17, (255, 226, 120))
# muzzle, huge grin, tongue lolling
outlined_ellipse(352, 388, 122, 86, DOG_L, 0.03, 6)
ellipse(352, 420, 84, 52, (122, 44, 52))                     # open happy mouth
ellipse(352, 448, 46, 34, TONGUE)                            # tongue
line(352, 424, 352, 468, 5, (214, 80, 108))
for tx in (-52, -18, 18, 52):                                # goofy front teeth
    rect(352+tx-13, 384, 352+tx+13, 414, WHITE)
    rect(352+tx-13, 384, 352+tx+13, 390, INK)
arc(352, 402, 88, 56, math.radians(8), math.radians(172), 9, INK)
outlined_ellipse(352, 332, 52, 36, INK, 0, 0)                # big nose
ellipse(334, 320, 17, 11, (120, 104, 112), -0.4)
for nx in (-20, 20):
    disc(352+nx, 340, 8, (18, 12, 16))
# eyes: huge, sparkling, looking up-right at the raccoon in adoration
for ex in (246, 408):
    outlined_ellipse(ex, 252, 47, 58, WHITE, 0, 6)
    disc(ex+17, 238, 27, (70, 44, 30))
    disc(ex+17, 238, 15, INK)
    disc(ex+26, 228, 9, WHITE); disc(ex+8, 248, 5, WHITE)
    arc(ex, 196, 52, 26, math.radians(195), math.radians(345), 11, EAR)   # raised brows
# rosy proud cheeks + freckles
for cxp in (196, 478):
    ellipse(cxp, 372, 44, 28, PINK)
for _ in range(26):
    disc(rng.uniform(268, 436), rng.uniform(352, 386), 3.5, DOG_D)
# redraw the thumbs-up in front of the ear so the gesture reads
outlined_ellipse(92, 448, 52, 56, DOG_L, 0.1, 6)
outlined_ellipse(66, 378, 25, 54, DOG_L, 0.22, 6)
for tx in (-26, 2, 30):
    arc(92+tx, 452, 13, 18, math.radians(200), math.radians(340), 6, INK)
# hearts + sparkles of pure pride around his head
heart(122, 128, 30, RED); heart(548, 84, 24, PINK); heart(84, 232, 20, PINK)
for sx, sy, ss in ((574, 262, 20), (96, 360, 16), (512, 392, 15)):
    star(sx, sy, ss, GOLD, 0)
    star(sx, sy, ss*0.55, (255, 240, 190), 0)

# ================= THE RACCOON: tiny, smug, mid-heist =================
# striped tail curling low behind him, so the tipped jar stays visible
curve([(742, 412), (812, 448), (856, 424), (852, 372)], 58, INK)
curve([(742, 412), (812, 448), (856, 424), (852, 372)], 44, RAC)
for tx, ty, tr in ((782, 438, 22), (826, 440, 21), (854, 410, 20), (852, 376, 18)):
    disc(tx, ty, tr, RAC_D)
curve([(742, 412), (790, 440), (824, 442)], 20, RAC_L)
# body perched on the dog's paw at the counter edge
outlined_ellipse(702, 384, 86, 76, RAC, -0.18, 7)
ellipse(688, 404, 50, 46, RAC_L, -0.15)
for _ in range(90):
    a = rng.uniform(0, 6.28); d = math.sqrt(rng.uniform(0.3, 1))
    fx = 702 + 78*d*math.cos(a); fy = 384 + 68*d*math.sin(a)
    line(fx, fy, fx+5, fy+11, 3, RAC_D if rng.random() < 0.5 else (186, 188, 198))
ellipse(688, 404, 44, 40, RAC_L, -0.15)
# little feet gripping the paw / counter edge
outlined_ellipse(652, 452, 30, 17, RAC_D, -0.2, 5)
outlined_ellipse(726, 456, 30, 17, RAC_D, 0.15, 5)
# loot sack bulging with cookies, held tight
outlined_ellipse(614, 384, 56, 66, SACK, 0.25, 6)
poly([(592, 330), (640, 318), (632, 348), (600, 352)], INK)
poly([(598, 334), (634, 324), (628, 344), (604, 346)], (112, 78, 48))
cookie(606, 316, 21, 0.4); cookie(640, 306, 17, 1.2)
arc(616, 352, 34, 16, math.radians(10), math.radians(170), 8, (96, 64, 38))
curve([(656, 366), (628, 352), (610, 340)], 30, INK)         # arm clutching sack
curve([(656, 366), (628, 352), (610, 340)], 20, RAC)
disc(606, 338, 15, RAC_D)
# reaching arm deep toward the jar mouth
curve([(756, 356), (792, 382), (798, 418)], 32, INK)
curve([(756, 356), (792, 382), (798, 418)], 22, RAC)
disc(800, 424, 17, RAC_D)
cookie(806, 438, 19, 0.9)                                    # just grabbed one!
# head: mask, pointy ears, cheeks stuffed to bursting
for ex, rot in ((652, -0.35), (768, 0.35)):
    poly([(ex-30, 262), (ex+26, 248), (ex+6, 196)], INK)
    poly([(ex-20, 256), (ex+17, 246), (ex+4, 212)], RAC)
    poly([(ex-9, 250), (ex+9, 244), (ex+3, 224)], PINK)
outlined_ellipse(710, 292, 82, 72, RAC, 0.05, 7)
ellipse(710, 268, 56, 34, RAC_L)                             # pale brow blaze
ellipse(710, 300, 84, 34, RAC_D, 0.03)                       # bandit mask
ellipse(710, 300, 84, 34, RAC_D, 0.03)
# smug half-lidded eyes glancing at the viewer
for ex in (676, 744):
    ellipse(ex, 298, 21, 17, WHITE)
    disc(ex-6, 302, 10, INK); disc(ex-9, 297, 4, WHITE)
    arc(ex, 292, 23, 15, math.radians(180), math.radians(360), 9, RAC_D)  # heavy lids
    arc(ex, 272, 24, 12, math.radians(200), math.radians(335), 7, RAC_D)  # smug brows
# stuffed cheeks + muzzle with a cookie sticking out sideways
outlined_ellipse(664, 344, 40, 34, RAC_L, 0, 5)
outlined_ellipse(756, 344, 40, 34, RAC_L, 0, 5)
outlined_ellipse(710, 342, 42, 32, RAC_L, 0, 5)
cookie(742, 356, 24, 0.5)                                    # cookie in mouth
arc(710, 348, 30, 18, math.radians(15), math.radians(150), 7, INK)  # smirk
disc(710, 328, 13, INK); ellipse(705, 323, 5, 4, (130, 130, 140))
for sx in (-1, 1):                                           # whiskers
    for k in range(3):
        line(710 + sx*30, 338 + k*8, 710 + sx*88, 326 + k*14, 3.5, WHITE)
for cxp in (648, 772):
    ellipse(cxp, 330, 20, 13, PINK)

# cookies raining / bouncing everywhere: the glorious mess
for (cxp, cyp, cr) in ((540, 560, 26), (612, 640, 30), (716, 580, 24),
                       (806, 668, 32), (902, 592, 26), (962, 716, 30),
                       (556, 786, 24), (876, 806, 26), (760, 872, 28),
                       (486, 470, 20), (1002, 470, 18)):
    cookie(cxp, cyp, cr, rng.uniform(0, 3))
    arc(cxp, cyp-cr-16, cr*0.8, 12, math.radians(200), math.radians(340), 5, (255, 240, 210))
for _ in range(160):                    # crumbs
    disc(rng.uniform(440, 1010), rng.uniform(470, 990), rng.uniform(2, 6),
         rng.choice([COOKIE, COOKIE_D, CHOC]))
# a donut has landed on the dog's ear; he has not noticed. He is thrilled.
outlined_ellipse(512, 196, 40, 24, (232, 180, 110), -0.4, 4)
ellipse(512, 190, 38, 20, PINK, -0.4); ellipse(512, 190, 12, 7, DOG, -0.4)

# ================= finish: grain, vignette, PNG =================
# rich paper grain in 3x3 blocks: dense printed texture, but the PNG
# still compresses well under the 1 MiB gate (per-pixel grain would not)
state = 987654321
for by in range(0, H, 3):
    for bx in range(0, W, 3):
        state = (state * 1103515245 + 12345) & 0x7fffffff
        n = ((state >> 9) % 19) - 9
        state = (state * 1103515245 + 12345) & 0x7fffffff
        m = ((state >> 9) % 11) - 5
        for yy in range(by, min(H, by+3)):
            base = (yy * W + bx) * 3
            for xx in range(min(3, W-bx)):
                i = base + xx*3
                px[i]   = clamp(px[i] + n)
                px[i+1] = clamp(px[i+1] + m)
                px[i+2] = clamp(px[i+2] + n - m)
# soft vignette
for y in range(H):
    dy = (y - 512) / 512
    for x in range(0, W, 2):
        dx = (x - 512) / 512
        d2 = dx*dx + dy*dy
        if d2 > 0.85:
            f = max(0.72, 1 - 0.20 * (d2 - 0.85))
            for xx in (x, x+1):
                i = (y * W + xx) * 3
                px[i] = int(px[i]*f); px[i+1] = int(px[i+1]*f); px[i+2] = int(px[i+2]*f)

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

raw = bytearray()
for y in range(H):                      # PNG "Sub" filter: flat/gradient
    raw.append(1)                       # areas become near-zero runs
    row = px[y*W*3:(y+1)*W*3]
    filt = bytearray(len(row))
    filt[0:3] = row[0:3]
    for i in range(3, len(row)):
        filt[i] = (row[i] - row[i-3]) & 0xff
    raw += filt
png = (b"\x89PNG\r\n\x1a\n" +
       chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
       chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
       chunk(b"IEND", b""))
os.makedirs("/output", exist_ok=True)
with open("/output/entry.png", "wb") as f:
    f.write(png)
print("wrote /output/entry.png", W, "x", H, len(png), "bytes")
