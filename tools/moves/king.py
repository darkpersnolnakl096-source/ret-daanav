import sys, math, random
from engine import *
random.seed(7)
root = Bone('root', (0, 0, 0))
hips = Bone('hips', (0, 58, 0), parent=root)
waist = Bone('waist', (0, 62, 0), (6, 0, 0), hips)
chest = Bone('chest', (0, 74, 0), (7, 0, 0), waist)
# ---- pelvis, belt, tabard
hips.cbox('obsid', 0, 55, -6, 18, 9, 12, style='scale')
hips.cbox('gold', 0, 61, -7, 20, 4, 14, style='gold')
hips.cbox('bone', 0, 58, -9, 8, 8, 3, style='bone'); hips.cbox('violet', 0, 60, -10, 4, 4, 1)
def tatter(w, h, seed, depth=.45):
    rr = random.Random(seed); m = np.ones((h, w), np.uint8); x = 0
    while x < w:
        sw = rr.randint(2, 4); cut = rr.randint(0, int(h * depth))
        for i in range(sw):
            if x + i < w: m[h - cut + abs(i - sw // 2) * 2:, x + i] = 0
        x += sw
    for _ in range(w * h // 160):
        a, b = rr.randrange(w), rr.randrange(h // 3, h); m[b:b + rr.randint(2, 5), a:a + rr.randint(1, 2)] = 0
    return m
tab = Bone('tabard', (0, 60, -7), (7, 0, 0), hips)
tab.cbox('cloth', 0, 24, -7.5, 14, 36, 0, style='cloth', mask=tatter(14, 36, 1), deco=None)
tab.cbox('gold', 0, 50, -8, 10, 3, 1, style='gold'); tab.cbox('violet', 0, 44, -8, 2, 5, 1)
for sx in (-1, 1):
    fa = Bone(f'fauld{sx}', (sx * 8, 62, 0), (0, 0, sx * 16), hips)
    fa.cbox('armor', sx * 11, 47, -7, 6, 16, 14, deco=('gold', 'trim'))
    fa.cbox('armor', sx * 13, 52, -6, 3, 11, 12, deco=('gold', 'trim'))
bk = Bone('back_cloth', (0, 60, 7), (-10, 0, 0), hips)
bk.cbox('cloth', 0, 18, 7.5, 20, 42, 0, style='cloth', mask=tatter(20, 42, 2))
# ---- waist: ribbed, glowing spine
waist.cbox('obsid', 0, 63, -5, 13, 13, 10, style='scale')
for i in range(3):
    waist.cbox('armor', 0, 64 + i * 4, -6, 11 - (2 - i), 3, 2)
waist.cbox('violet', 0, 64, -6.5, 2, 11, 1)
# ---- chest
chest.cbox('obsid', 0, 74, -7, 24, 8, 15, style='scale')
chest.cbox('armor', 0, 80, -9, 30, 16, 18, deco=('violet', 'crack'))
chest.cbox('gold', 0, 94, -10, 32, 3, 19, style='gold')
for sx in (-1, 1):
    pl = Bone(f'pec{sx}', (sx * 8, 88, -9), (0, sx * -12, sx * 7), chest)
    pl.cbox('armor', sx * 9, 82, -12, 14, 12, 4, deco=('gold', 'trim'))
    for i in range(3):                              # ribs of bone holding the core
        rb = Bone(f'rib{sx}{i}', (sx * 5, 84 - i * 4, -12), (0, 0, sx * (24 - i * 22)), chest)
        rb.cbox('bone', sx * 9, 83 - i * 4, -13.5, 9, 2, 2, style='bone')
        rb.cbox('bone', sx * 5, 83 - i * 4, -14.5, 2, 2, 2, style='bone')
core = Bone('core', (0, 84, -12), (0, 0, 45), chest)
core.cbox('gold', 0, 79, -12, 10, 10, 2, style='gold'); core.cbox('violet', 0, 80.5, -14, 7, 7, 3)
chest.cbox('armor', 0, 95, -7, 18, 5, 14)
# ---- head
neck = Bone('neck', (0, 98, -1), (-4, 0, 0), chest)
neck.cbox('obsid', 0, 97, -4, 8, 7, 8, style='scale')
head = Bone('head', (0, 103, -2), (-6, 0, 0), neck).grow(1.28)
head.cbox('obsid', 0, 102, -8, 12, 13, 12, style='scale')
head.cbox('armor', 0, 112, -9, 14, 5, 14)                       # helm crown
head.cbox('armor', 0, 101, 1, 14, 13, 4)
head.cbox('gold', 0, 111, -9.5, 14, 2, 1, style='gold')
head.cbox('armor', 0, 108, -9, 2, 6, 1); head.cbox('violet', 0, 113, -10.5, 2, 3, 1)
head.cbox('obsid', 0, 106, -8.5, 10, 4, 1, style='scale')
for sx in (-1, 1):
    ey = Bone(f'eye{sx}', (sx * 3, 108, -9), (0, 0, sx * 16), head)
    ey.cbox('fire', sx * 3.4, 107, -9.6, 5, 3, 1)
    head.cbox('armor', sx * 6, 101, -9, 3, 9, 6, deco=('gold', 'trim'))
    for k in range(3): head.cbox('bone', sx * (1.2 + k * 1.7), 102.5 - k * .2, -9.2, 1, 3, 1, style='bone')
    head.cbox('bone', sx * 3, 99, -9, 1, 3, 1, style='bone')
head.cbox('armor', 0, 99, -8, 9, 3, 7)
def chain(parent, name, start, specs, mat, style='bone', deco=None):
    """segments along -y..: specs of (length, thickness, rotation) growing upward from start"""
    b = parent; y = start[1]; out = []
    for i, (ln, th, rot) in enumerate(specs):
        b = Bone(f'{name}{i}', (start[0], y, start[2]), rot, b)
        b.box(mat, start[0] - th / 2, y - th / 3, start[2] - th / 2, th, ln + th / 2, th, style=style, deco=deco)
        y += ln; out.append(b)
    return out, y
for sx in (-1, 1):      # great ram-dragon horns
    ch, y = chain(head, f'horn{sx}', (sx * 6, 112, -2), [(12, 7, (-8, 0, sx * -66)), (12, 6, (-6, 0, sx * 28)), (11, 5, (-4, 0, sx * 24)), (10, 3, (0, 0, sx * 18))], 'bone', 'ridge')
    for j, b in enumerate(ch[:2]): b.box('gold', sx * 6 - (7 - j) / 2, b.raw[1] + 2, -2 - (7 - j) / 2, 7 - j, 2, 7 - j, style='gold')
    chain(head, f'hornb{sx}', (sx * 6, 106, 0), [(8, 4, (-50, 0, sx * -70)), (7, 3, (-6, 0, sx * 30)), (5, 2, (0, 0, sx * 30))], 'bone', 'ridge')
    head.cbox('bone', sx * 3, 116, -7, 2, 5, 2, style='bone')
head.cbox('bone', 0, 116, -8, 2, 9, 2, style='bone')
halo = Bone('halo', (0, 126, 4), parent=head)
for k in range(9):
    a = -110 + k * 27.5
    s = Bone(f'shard{k}', (0, 112, 5), (0, 0, a), halo)
    ln = 8 if k % 2 == 0 else 5
    s.cbox('violet', 0, 133, 4, 2, ln, 2); s.cbox('obsid', 0, 131, 3.5, 3, 3, 3)
# ---- shoulders: dragon-skull pauldrons
def pauldron(sx):
    p = Bone(f'pauldron{sx}', (sx * 17, 94, 0), (0, 0, sx * -10), chest)
    c = sx * 22
    p.cbox('armor', c, 90, -10, 16, 11, 19, deco=('violet', 'crack'))
    p.cbox('armor', c + sx * 3, 100, -8, 12, 5, 15, deco=('gold', 'trim'))
    p.cbox('gold', c, 89, -11, 18, 2, 21, style='gold')
    p.cbox('armor', c + sx * 2, 83, -9, 13, 6, 17, deco=('gold', 'trim'))
    for k in range(4): p.cbox('bone', c - 6 + k * 4, 86, -11, 2, 4, 2, style='bone')
    p.cbox('fire', c + sx * 1, 95, -10.6, 4, 2, 1)
    for k, (dx, ln, rz) in enumerate(((0, 9, 20), (5, 13, 42), (8, 9, 70))):
        chain(p, f'spk{sx}{k}', (c + sx * dx - sx * 2, 103 - k * 2, -1), [(ln, 4, (0, 0, -sx * rz)), (ln * .6, 2, (0, 0, -sx * 6))], 'bone', 'ridge')
for sx in (-1, 1): pauldron(sx)
def feathers(w, h, seed):
    rr = random.Random(seed); m = np.zeros((h, w), np.uint8)
    for x in range(0, w, 4):
        ln = rr.randint(int(h * .55), h)
        for yy in range(ln):
            half = 2 if yy < ln - 5 else max(0, (ln - yy) // 2)
            m[yy, max(0, x + 2 - half):x + 2 + half] = 1
    return m
for i, (yy, z, rx, w, h) in enumerate(((99, 10, -20, 44, 20), (96, 12, -30, 36, 26))):     # vulture mantle
    mb = Bone(f'mantle{i}', (0, yy, z), (rx, 0, 0), chest)
    mb.cbox('obsid', 0, yy - h, z, w, h, 0, style='ridge', mask=feathers(w, h, 5 + i))
# ---- arms
def arm(sx):
    sh = Bone(f'arm{sx}', (sx * 19, 92, 0), (8, 0, sx * (16 if sx > 0 else 30)), chest)
    c = sx * 21
    sh.cbox('obsid', c, 72, -4, 9, 20, 9, style='scale')
    sh.cbox('armor', c, 76, -5, 11, 8, 11, deco=('gold', 'trim'))
    fo = Bone(f'fore{sx}', (c, 72, 0), (28, 0, sx * -4), sh)
    return fo, c
# right hand (viewer left): leviathan trident
fo, c = arm(1)
fo.cbox('armor', c, 56, -6, 12, 17, 12, deco=('teal', 'stripe'))
fo.cbox('gold', c, 55, -7, 14, 3, 14, style='gold')
fin = Bone('elbow_fin', (c + 6, 70, 2), (0, 0, -30), fo)
fin.box('sea', c + 6, 58, 1, 10, 18, 0, style='ridge', mask=tatter(10, 18, 9, .6))
fo.cbox('obsid', c, 48, -4, 9, 8, 9, style='scale')
for k in range(4): fo.cbox('bone', c - 3.4 + k * 2.3, 44, -6, 2, 6, 2, style='bone')
tri = Bone('trident', (c, 51, -1), (-34, 0, -13), fo)
tri.cbox('sea', c, 2, -2.5, 3, 104, 3, style='ridge', deco=('teal', 'stripe'))
for y in (16, 62, 98): tri.cbox('gold', c, y, -3.5, 5, 3, 5, style='gold')
tri.cbox('gold', c, 104, -3.5, 18, 4, 5, style='gold'); tri.cbox('teal', c, 108, -3, 4, 4, 4)
tri.cbox('sea', c, 108, -2, 3, 24, 2, style='scale'); tri.cbox('teal', c, 132, -2, 3, 8, 2); tri.cbox('teal', c, 139, -1.5, 1, 5, 1)
for s2 in (-1, 1):
    tri.cbox('sea', c + s2 * 8, 108, -2, 3, 18, 2, style='scale'); tri.cbox('teal', c + s2 * 8, 126, -2, 3, 6, 2)
    tri.cbox('bone', c + s2 * 11, 116, -1.5, 3, 3, 1, style='bone'); tri.cbox('teal', c + s2 * 5.5, 116, -1.5, 2, 2, 1)
tri.cbox('teal', c, -4, -2.5, 3, 6, 3)
# left arm: the sandworm maw
fo, c = arm(-1)
fo.cbox('sand', c, 62, -6, 13, 12, 13, style='scale')
fo.cbox('gold', c, 68, -7, 15, 3, 15, style='gold')
worm = Bone('worm_maw', (c, 62, 0), (10, 0, 0), fo)
worm.cbox('sand', c, 52, -8, 17, 11, 17, style='ridge')
worm.cbox('sand', c, 42, -9, 19, 11, 19, style='ridge', deco=('fire', 'crack'))
worm.cbox('flesh', c, 40, -7, 15, 3, 15, style='scale')
worm.cbox('fire', c, 39, -3, 7, 2, 7)
for i in range(5):
    t = -6 + i * 3
    for px, pz in ((t, -7), (t, 7), (-7, t), (7, t)):
        worm.cbox('bone', c + px - .0, 36 - (i % 2) * 2, pz - 1, 2, 6, 2, style='bone')
for nm, px, pz, rot in (('f', 0, -9, (-26, 0, 0)), ('b', 0, 9, (26, 0, 0)), ('r', 9.5, 0, (0, 0, 26)), ('l', -9.5, 0, (0, 0, -26))):
    j = Bone(f'mandible_{nm}', (c + px, 43, pz), rot, worm)
    ww, dd = (9, 3) if px == 0 else (3, 9)
    j.cbox('sand', c + px, 30, pz - dd / 2, ww, 14, dd, style='scale')
    k2 = Bone(f'mandible_{nm}_tip', (c + px, 30, pz), (-rot[0] * 1.7, 0, -rot[2] * 1.7), j)
    k2.cbox('bone', c + px, 22, pz - 1.5, 3 if px else 4, 9, 4 if px else 3, style='bone')
# ---- legs, digitigrade
for sx in (-1, 1):
    th = Bone(f'leg{sx}', (sx * 7, 58, 0), (26, sx * -10, sx * 13), hips)
    c = sx * 8
    th.cbox('obsid', c, 33, -7, 13, 27, 14, style='scale')
    th.cbox('armor', c, 40, -9, 15, 16, 7, deco=('gold', 'trim'))
    sh = Bone(f'shin{sx}', (c, 36, -1), (-58, 0, 0), th)
    sh.cbox('obsid', c, 14, -5, 9, 24, 9, style='scale')
    sh.cbox('armor', c, 16, -8, 13, 19, 8, deco=('violet', 'crack'))
    sh.cbox('gold', c, 33, -8, 8, 6, 4, style='gold'); sh.cbox('bone', c, 38, -9, 3, 7, 3, style='bone')
    an = Bone(f'ankle{sx}', (c, 15, 0), (32, 0, sx * -13), sh)
    an.cbox('armor', c, 1, -4, 7, 16, 7)
    ft = Bone(f'foot{sx}', (c, 4, 0), (0, sx * -4, 0), an)
    ft.cbox('armor', c, -1, -10, 12, 6, 14, deco=('gold', 'trim'))
    for k in (-1, 0, 1): ft.cbox('bone', c + k * 4, -1, -17, 3, 4, 8, style='bone')
    ft.cbox('bone', c, -1, 3, 3, 3, 7, style='bone')
# ---- the tail: leviathan
prev = hips; z = 5; y = 57
TAIL = [(19, 14, (36, -6, 0)), (19, 13, (10, -18, 0)), (18, 12, (-12, -28, 0)), (18, 11, (-14, -32, 0)), (17, 10, (-6, -32, 0)),
        (17, 9, (-4, -30, 0)), (16, 8, (-10, -24, 0)), (15, 6, (-18, -14, 0)), (14, 5, (-14, -4, 0))]
for i, (ln, th, rot) in enumerate(TAIL):
    t = Bone(f'tail{i}', (0, y, z), rot, prev); prev = t
    t.cbox('obsid' if i % 2 == 0 else 'sea', 0, y - th / 2, z - 1, th, th, ln + 2, style='scale', deco=('teal', 'stripe') if i % 2 else None)
    t.cbox('armor', 0, y + th / 2 - 1, z + 2, max(2, th - 5), 3, ln - 4)
    sp = Bone(f'tailspike{i}', (0, y + th / 2, z + ln / 2), (30, 0, 0), t)
    sp.cbox('bone', 0, y + th / 2, z + ln / 2 - 1, 2, max(3, th - 3), 3, style='bone')
    z += ln
def blade(w, h):
    img = Image.new('L', (w, h), 0); d = ImageDraw.Draw(img)
    d.polygon([(w * .5, 0), (w * .72, h * .35), (w, h * .25), (w * .8, h * .62), (w * .95, h * .72), (w * .56, h - 1),
               (w * .44, h - 1), (w * .05, h * .72), (w * .2, h * .62), (0, h * .25), (w * .28, h * .35)], fill=1)
    return np.array(img)
tip = Bone('tail_blade', (0, y, z), (-30, -30, 0), prev)
tip.cbox('sea', 0, y - 1, z, 30, 34, 0, style='ridge', mask=blade(30, 34))
tip.box('sea', -15, y - 1, z, 30, 34, 0, style='ridge', mask=blade(30, 34)) if False else None
tip.cbox('teal', 0, y, z - 1, 3, 26, 2); tip.cbox('obsid', 0, y - 4, z - 3, 7, 8, 7)
# ---- wings
def membrane(w, h, tips, joint, scallop, seed, holes=True):
    """tips: finger ends in mask coords; membrane between joint and tips, scalloped edge"""
    rr = random.Random(seed)
    pts = [joint]
    for i, t in enumerate(tips):
        pts.append(t)
        if i + 1 < len(tips):
            n = tips[i + 1]
            for s in range(1, 10):
                f = s / 10
                x = t[0] + (n[0] - t[0]) * f; y = t[1] + (n[1] - t[1]) * f
                k = math.sin(math.pi * f) * scallop
                pts.append((x + (joint[0] - x) * k, y + (joint[1] - y) * k))
    img = Image.new('L', (w, h), 0); d = ImageDraw.Draw(img); d.polygon(pts, fill=1)
    if holes:
        for _ in range(5):
            t = rr.choice(tips); f = rr.uniform(.5, .82)
            x = joint[0] + (t[0] - joint[0]) * f + rr.uniform(-8, 8); y = joint[1] + (t[1] - joint[1]) * f + rr.uniform(-6, 6)
            d.polygon([(x, y - rr.randint(3, 7)), (x + rr.randint(1, 4), y), (x, y + rr.randint(3, 8)), (x - rr.randint(1, 4), y)], fill=0)
    return np.array(img)
def limb(parent, name, a, b, th, mat='obsid', style='scale', z=0.0):
    """a box from point a to point b in the wing plane (pivot at a)"""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    bn = Bone(name, (a[0], a[1], z), (0, 0, math.degrees(math.atan2(dy, dx))), parent)
    bn.box(mat, a[0] - 1, a[1] - th / 2, z - th / 2, L + 2, th, th, style=style)
    return bn
def paint_skin(mask_sheet, x0, y0, w, h, sx, tips, joint):
    pass
def wing(sx):
    ZW = 12
    shoulder = (sx * 10, 92); elbow = (sx * 44, 124); wrist = (sx * 72, 160)
    fingers = [(sx * 164, 178), (sx * 156, 122), (sx * 128, 76), (sx * 82, 50)]
    w = Bone(f'wing{sx}', (shoulder[0], shoulder[1], ZW), (0, sx * -22, 0), chest)
    def sheet(bn, name, pts, joint, z, seed, scallop=.2, order=None):
        xs = [p[0] for p in pts + [joint]]; ys = [p[1] for p in pts + [joint]]
        x0, x1, y0, y1 = math.floor(min(xs)), math.ceil(max(xs)), math.floor(min(ys)), math.ceil(max(ys))
        W_, H_ = x1 - x0, y1 - y0
        # mask coords: seen from the front (north), image x grows towards -x
        M = lambda p: (x1 - p[0], y1 - p[1])
        m = membrane(W_, H_, [M(p) for p in pts], M(joint), scallop, seed)
        bn.box('skin', x0, y0, z, W_, H_, 0, style='cloth', mask=m)
        # veins painted into the membrane
        u, v = bn.cubes[-1]['uv']
        for nm in ('north', 'south'):
            fx, fy, fw, fh = faces_uv(u, v, W_, H_, 0)[nm]
            line = Image.new('L', (fw, fh), 0); d = ImageDraw.Draw(line); rr = random.Random(seed + 5)
            for t in pts:
                for off in (-.14, .14):
                    a = M(joint); b = M(t); px, py = a
                    for s in range(1, 8):
                        f = s / 9
                        nx = a[0] + (b[0] - a[0]) * f - (b[1] - a[1]) * off * f + rr.uniform(-2, 2)
                        ny = a[1] + (b[1] - a[1]) * f + (b[0] - a[0]) * off * f + rr.uniform(-2, 2)
                        d.line((px, py, nx, ny), fill=255); px, py = nx, ny
            L = np.array(line) > 0
            if nm == 'south': L = L[:, ::-1]
            reg = tex[fy:fy + fh, fx:fx + fw]; L &= reg[..., 3] > 0
            jx, jy = M(joint)
            if nm == 'south': jx = fw - jx
            gy_, gx_ = np.mgrid[0:fh, 0:fw]; dist = np.hypot(gx_ - jx, gy_ - jy) / max(fw, fh)
            shade = np.clip(np.round(1.4 + dist * 3.6 + (value_noise(fh, fw, 5) - .5) * 1.1), 0, 6).astype(int)
            reg[..., :3] = RAMP['skin'][shade]
            reg[L, :3] = RAMP['violet'][1]; emi[fy:fy + fh, fx:fx + fw][L] = .75
    sheet(w, 'inner', [wrist, fingers[3], (sx * 40, 58), (sx * 12, 74)], shoulder, ZW + .6, 3 + sx, .1)
    sheet(w, 'hand', fingers, wrist, ZW, 9 + sx, .24)
    limb(w, f'wa{sx}', shoulder, elbow, 8, z=ZW); limb(w, f'wb{sx}', elbow, wrist, 6, z=ZW)
    limb(w, f'waa{sx}', (sx * 14, 99), (sx * 42, 127), 4, 'armor', 'plate', ZW - 3)
    for i, f in enumerate(fingers):
        mid = (wrist[0] + (f[0] - wrist[0]) * .55, wrist[1] + (f[1] - wrist[1]) * .55 + 3)
        limb(w, f'f{sx}{i}a', wrist, mid, 4, z=ZW - .5); limb(w, f'f{sx}{i}b', mid, f, 3, z=ZW - .5)
        dx, dy = f[0] - mid[0], f[1] - mid[1]; L = math.hypot(dx, dy)
        cl = (f[0] + dx / L * 9, f[1] + dy / L * 9 - 4)
        limb(w, f'f{sx}{i}c', f, cl, 2, 'bone', 'bone', ZW - .5)
    thumb = (wrist[0] + sx * 4, wrist[1] + 16)
    limb(w, f'th{sx}', wrist, thumb, 5, 'bone', 'bone', ZW); limb(w, f'th2{sx}', thumb, (thumb[0] + sx * 9, thumb[1] + 3), 3, 'bone', 'bone', ZW)
    jt = Bone(f'wjoint{sx}', (wrist[0], wrist[1], ZW), (0, 0, 45), w)
    jt.box('armor', wrist[0] - 5, wrist[1] - 5, ZW - 5, 10, 10, 10); jt.box('violet', wrist[0] - 2, wrist[1] - 2, ZW - 6, 4, 4, 1)
    el = Bone(f'wspur{sx}', (elbow[0], elbow[1], ZW), (0, 0, sx * -30), w)
    el.box('bone', elbow[0] - 1.5, elbow[1], ZW - 1.5, 3, 13, 3, style='bone')
for sx in (-1, 1): wing(sx)
# kraken arms from the back
for sx in (-1, 1):
    for j, (y0, rots) in enumerate(((86, [(0, 0, -sx * 70), (-8, 0, -sx * 6), (-10, 0, sx * 8), (-8, 0, sx * 20), (-6, 0, sx * 28), (0, 0, sx * 38), (0, 0, sx * 46)]),
                                    (68, [(0, 0, -sx * 112), (-14, 0, -sx * 14), (-12, 0, sx * 2), (-10, 0, sx * 18), (-8, 0, sx * 30), (0, 0, sx * 42), (0, 0, sx * 52)]))):
        b = chest if j == 0 else waist; y = y0
        for i, rot in enumerate(rots):
            ln = 18 - i; th = max(2, 10 - i - j)
            b = Bone(f'kraken{sx}{j}{i}', (sx * 6, y, 7), rot, b)
            b.box('flesh', sx * 6 - th / 2, y - 1, 7 - th / 2, th, ln + 2, th, style='scale')
            if i < 6:
                for k in (3, 9): b.box('bone', sx * 6 - 1, y + k, 7 - th / 2 - 1, 2, 2, 1, style='bone')
            y += ln
        b.box('violet', sx * 6 - 1.5, y, 5.5, 3, 4, 3)
def shark_fin(w, h):
    img = Image.new('L', (w, h), 0); d = ImageDraw.Draw(img)
    d.polygon([(0, h), (w * .15, h * .45), (w - 1, 0), (w * .72, h * .5), (w * .9, h)], fill=1)
    return np.array(img)
fin_b = Bone('shark_fin', (0, 92, 9), (0, -90, 0), chest)
fin_b.box('sea', 0, 80, 9, 26, 30, 0, style='ridge', mask=shark_fin(26, 30))
# a player, for scale
def player(px, pz):
    p = Bone('player_scale', (0, 0, 0), parent=root)
    p.box('sea', px - 4, 0, pz - 2, 4, 12, 4, style='cloth'); p.box('sea', px, 0, pz - 2, 4, 12, 4, style='cloth')
    p.box('teal', px - 4, 12, pz - 2, 8, 12, 4) if False else p.box('flesh', px - 4, 12, pz - 2, 8, 12, 4, style='cloth')
    p.box('sand', px - 8, 12, pz - 2, 4, 12, 4, style='cloth'); p.box('sand', px + 4, 12, pz - 2, 4, 12, 4, style='cloth')
    p.box('sand', px - 4, 24, pz - 4, 8, 8, 8, style='cloth')
    p.box('bone', px + 6, 10, pz - 7, 1, 18, 2, style='bone')
player(78, -40)
