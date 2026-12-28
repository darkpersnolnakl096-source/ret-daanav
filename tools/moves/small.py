import sys, math, numpy as np
from lib import *
cyan = lambda r, g, b: (g > 200) & (b > 190) & (r < 170)
V = Model('giddh', lambda r, g, b: (r > 230) & (g > 120) & (b < 60))
SH = Model('shark', lambda r, g, b: (r > 230) & (g < 60) & (b < 60))
WH = Model('whale', cyan)
OC = Model('octopus', lambda r, g, b: (r > 230) & (g > 200) & (b < 120))
FI = {n: Model(f'{n}_machhli', lambda r, g, b: (g > 200) & (b > 190) & (r < 170)) for n in ('narangi', 'neeli', 'pari', 'gubbara', 'lalten')}
ROT = [(215, 255, 120), (110, 170, 40), (30, 50, 20)]
BLOOD = [(255, 120, 120), (200, 20, 30), (70, 0, 10)]
GLOW = [(230, 255, 255), (90, 220, 250), (20, 90, 170)]
INK = [(150, 80, 200), (60, 20, 90), (15, 5, 25)]
BUB = [(150, 215, 230), (50, 110, 140)]
GOLD = [(255, 250, 200), (255, 190, 60), (160, 80, 10)]
SEA = ((2, 12, 26), (12, 66, 92))

def fit(m, yaw=0, k=2.9, up=.16, side=-.9):
    """a camera that frames this model at rest"""
    q, _ = m.pose({}, yaw=yaw)
    P = np.concatenate([p for p, _ in q]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2; r = float(np.linalg.norm(hi - lo)) / 2
    d = np.array((side, up, -.55)); d /= np.linalg.norm(d)
    return c, r, tuple(c + d * r * k)
CAMS = {}
def cam(m, bg, **kw):
    c, r, eye = fit(m, **kw)
    return dict(eye=eye, target=tuple(c), fov=42, floor=False, bg=bg), r

def around(fx, c, r, n, ramp, up=20, size=None):
    for _ in range(n):
        o = fx.v(1); o = o / np.linalg.norm(o) * r * fx.r.uniform(.3, .9)
        fx.add(c + o, (fx.r.uniform(-.1, .1) * r, fx.r.uniform(.1, .5) * up, fx.r.uniform(-.1, .1) * r), fx.r.uniform(.7, 1.5), size or r * .035, ramp, alpha=.65)

def creature(m, fn, bg, **kw):
    C, r = cam(m, bg, **kw); c = np.array(C['target'])
    def move(t, fx):
        m.use()
        P, off, pitch, emit = fn(t, r)
        q, o = m.pose(P, off, 0, pitch)
        emit(fx, o, c + np.array(off), r)
        return q, C
    return move

def vwings(P, a, b):
    for sx, n in ((1, '1'), (-1, '-1')): P['wing' + n] = (0, 0, sx * a); P['wingtip' + n] = (0, 0, sx * b)
def v_circle(t, r):
    w = t * 5; P = {}; vwings(P, 8 + 30 * math.sin(w), 26 * math.sin(w - 1.1)); P['neck'] = (-8, 14 * math.sin(t * 2), 0); P['head'] = (-10, 18 * math.sin(t * 2 - .5), 0); P['tail'] = (6 * math.sin(w), 0, 0)
    return P, (0, -.07 * r * math.sin(w), 0), 0, lambda fx, o, c, r: around(fx, c, r, 3, ROT)
def v_dive(t, r):
    cry = K(t, (0, 0), (.4, 1), (.9, 0)); fold = K(t, (.8, 0), (1.2, 1), (1.8, 1), (2.0, 0)); strike = K(t, (1.6, 0), (1.95, 1), (2.6, 0))
    P = {}; vwings(P, 45 * cry + 62 * fold - 10 * strike, 35 * cry - 75 * fold + 20 * strike)
    P['neck'] = (22 * cry - 16 * fold, 0, 0); P['head'] = (16 * cry - 6 * fold - 20 * strike, 0, 0)
    for n in ('leg-1', 'leg1'): P[n] = (-40 * fold + 55 * strike, 0, 0)
    off = (0, r * (.3 * cry - .4 * fold), -.35 * r * fold)
    def e(fx, o, c, r):
        around(fx, c, r * .8, 3, ROT)
        if .35 < t < .9:
            p = V.point(o, 'head', (0, 0, -10))
            for _ in range(8): fx.add(p, (fx.r.uniform(-.4, .4) * r, fx.r.uniform(-.2, .6) * r, -r * fx.r.uniform(.8, 1.8)), .6, r * .04, ROT)
        if 1.8 < t < 2.1:
            p = V.point(o, 'leg1', (0, -14, -6))
            for _ in range(14): fx.add(p + fx.v(r * .12), fx.v(r * 1.4), .5, r * .04, BLOOD, grav=-r * 2)
    return P, off, -30 * fold + 14 * strike, e

def sharkpose(P, t, speed, amp, jaw=0, head=0):
    for i, n in enumerate(('tail1', 'tail2', 'tail3')): P[n] = (0, amp * (1 + .5 * i) * math.sin(t * speed - i * .9), 0)
    P['body'] = (0, -amp * .35 * math.sin(t * speed + .6), 0); P['jaw'] = (-jaw, 0, 0); P['head'] = (head, 0, 0)
def s_stalk(t, r):
    P = {}; sharkpose(P, t, 3, 9, jaw=4)
    return P, (0, .05 * r * math.sin(t * 2), 0), 0, lambda fx, o, c, r: around(fx, c, r, 4, BLOOD)
def s_frenzy(t, r):
    tense = K(t, (0, 0), (.6, 1), (.85, 0)); go = K(t, (.7, 0), (1.05, 1), (2.3, 1), (2.8, 0))
    shake = math.sin(t * 34) * K(t, (1.2, 0), (1.3, 1), (2.2, 1), (2.4, 0))
    jaw = 46 * K(t, (.5, 0), (.95, 1), (1.15, 1), (1.25, 0))
    P = {}; sharkpose(P, t, 4 + 12 * go, 8 + 12 * go, jaw=jaw, head=12 * tense + 14 * jaw / 46 - 4 * shake)
    P['body'] = (0, 16 * shake, 0)
    def e(fx, o, c, r):
        around(fx, c, r, 3, BLOOD)
        if .8 < t < 1.2:
            for _ in range(10): fx.add(SH.point(o, 'tail3') + fx.v(r * .1), (0, 0, r * 2), .4, r * .03, BUB)
        if 1.18 <= t < 1.26:
            p = SH.point(o, 'head', (0, -4, -18))
            for _ in range(80): fx.add(p, fx.v(r * 1.1), fx.r.uniform(.4, 1.0), r * fx.r.uniform(.03, .08), BLOOD, drag=.9)
    return P, (0, 0, .2 * r * tense - .4 * r * go), 0, e

def whalepose(P, t, speed, amp, jaw=0, flip=10):
    for i, n in enumerate(('tail0', 'tail1', 'tail2', 'tail3', 'fluke')): P[n] = (amp * (1 + .35 * i) * math.sin(t * speed - i * .7), 0, 0)
    P['jaw'] = (-jaw, 0, 0)
    for sx, n in ((1, '1'), (-1, '-1')): P['flip' + n] = (0, 0, sx * flip * math.sin(t * speed * .9))
def w_song(t, r):
    s = K(t, (0, 0), (.6, 1), (2.6, 1), (3.0, 0))
    P = {}; whalepose(P, t, 1.8, 4, jaw=14 * s, flip=14); P['head'] = (7 * s, 0, 0)
    def e(fx, o, c, r):
        around(fx, c, r, 4, GLOW)
        if .5 < t < 2.6 and int(t * FPS) % 6 == 0:
            p = WH.point(o, 'head', (0, 0, -r * .35))
            for i in range(40):
                a = 2 * math.pi * i / 40
                fx.add(p + np.array((0, math.cos(a), math.sin(a))) * r * .1, np.array((-.35, math.cos(a), math.sin(a) - .3)) * r * .8, .9, r * .028, GLOW, drag=.97)
    return P, (0, .04 * r * math.sin(t * 1.6), 0), 6 * s, e
def w_breach(t, r):
    load = K(t, (0, 0), (.7, 1), (1.0, 0)); leap = K(t, (.8, 0), (1.5, 1), (2.0, 1), (2.8, 0))
    P = {}; whalepose(P, t, 3 + 6 * load, 6 + 6 * leap, jaw=20 * leap, flip=30)
    def e(fx, o, c, r):
        around(fx, c, r, 2, GLOW)
        if .9 < t < 1.8:
            for _ in range(20): fx.add(WH.point(o, 'fluke') + fx.v(r * .15), (0, -r * .8, r * .3), .6, r * .03, BUB)
        if 2.5 <= t < 2.6:
            for i in range(70):
                a = 2 * math.pi * i / 70
                fx.add(c + np.array((math.cos(a), -.3, math.sin(a))) * r * .5, np.array((math.cos(a), .1, math.sin(a))) * r * 1.4, .7, r * .04, GLOW)
    return P, (0, -.2 * r * load + .3 * r * leap, 0), -16 * load + 32 * leap, e

def arms(P, t, fn):
    for a in range(8):
        for i in range(7): P[f'arm{a}_{i}'] = fn(a, i)
def radial(a, i, amount):
    """curl an arm outward or inward, whichever way it points"""
    d = OC.d['parts']; k = next(j for j, p in enumerate(d) if p['name'] == f'arm{a}_0'); px, py, pz = d[k]['pivot']
    x, z = -px, pz; L = math.hypot(x, z) or 1
    return (-amount * z / L, 0, amount * x / L)
def o_drift(t, r):
    P = {}; arms(P, t, lambda a, i: radial(a, i, 8 * math.sin(t * 2.6 - i * .8 + a * .8))); P['head'] = (4 * math.sin(t * 2), 0, 0)
    return P, (0, .06 * r * math.sin(t * 2.6), 0), 0, lambda fx, o, c, r: around(fx, c, r, 4, INK)
def o_ink(t, r):
    flare = K(t, (0, 0), (.8, 1), (1.05, 0)); snap = K(t, (.9, 0), (1.1, 1), (2.2, 1), (2.8, 0))
    P = {}; arms(P, t, lambda a, i: radial(a, i, 13 * flare - 9 * snap + 3 * math.sin(t * 9 - i + a)))
    def e(fx, o, c, r):
        around(fx, c, r, 2, INK)
        if 1.0 <= t < 1.6:
            for _ in range(26):
                d = fx.v(1); fx.add(c + d * r * .15, d * r * .9, fx.r.uniform(.8, 1.6), r * fx.r.uniform(.07, .14), INK, drag=.9, alpha=.45, grow=.7)
    return P, (0, -.1 * r * flare + .28 * r * snap, 0), 0, e

# one shoal shot with all five fish
def shoal(t, fx):
    quads = []
    for k, (name, m) in enumerate(FI.items()):
        m.use(); w = t * 11 + k * 1.7
        P = {'tail': (0, 22 * math.sin(w), 0), 'tailfin': (0, 26 * math.sin(w - 1), 0), 'body': (0, -7 * math.sin(w + .5), 0),
             'fin-1': (0, 0, -20 * math.sin(w * .5)), 'fin1': (0, 0, 20 * math.sin(w * .5))}
        dart = K(t, (1.4, 0), (1.7, 1), (2.6, 1), (3.2, 0))
        pos = np.array((0, (k - 2) * 15 + 4 * math.sin(t * 3 + k), (k % 2) * 34 + (k - 2) * 12 - 40 * dart * (1 + .2 * k)))
        q, o = m.pose(P, pos, 0, 0)
        u0, v0 = k * 204, 0
        quads.append((m, q))
        ramp = [GOLD, GLOW, [(255, 220, 250), (240, 100, 200), (100, 20, 90)], GOLD, ROT][k]
        for _ in range(2): fx.add(pos + (0, 0, 14) + fx.v(5), (0, 3, 30 + 120 * dart), .8, 2.0, ramp, alpha=.85)
    return quads

def render_shoal(fn, t, fx, dt):
    groups = shoal(t, fx)
    atlas = np.zeros((1024, 1024, 4), np.uint8); em = np.zeros((1024, 1024), np.float32); out = []; x = y = row = 0
    for m, q in groups:      # pack the five textures into one
        h, w = m.tex.shape[:2]
        if x + w > 1024: x, y, row = 0, y + row, 0
        atlas[y:y + h, x:x + w] = m.tex; em[y:y + h, x:x + w] = m.emi
        out += [(p, uv + (x, y)) for p, uv in q]; x += w; row = max(row, h)
    engine.tex, engine.emi = atlas, em
    return out, dict(eye=(-150, 25, -55), target=(0, 0, -4), fov=44, floor=False, bg=SEA)

MOVES = [('Vulture - Plague Circle', creature(V, v_circle, ((14, 14, 8), (80, 78, 40))), 2.4), ('Vulture - Death Dive', creature(V, v_dive, ((14, 14, 8), (80, 78, 40))), 2.8),
         ('Shark - Blood Stalk', creature(SH, s_stalk, SEA), 2.4), ('Shark - Frenzy Bite', creature(SH, s_frenzy, SEA, k=3.2), 2.9),
         ('Whale - Ancient Song', creature(WH, w_song, SEA), 3.1), ('Whale - Breach', creature(WH, w_breach, SEA, k=3.4), 3.0),
         ('Octopus - Drift', creature(OC, o_drift, SEA), 2.4), ('Octopus - Ink Storm', creature(OC, o_ink, SEA, k=3.2), 2.9)]
if __name__ == '__main__':
    video('small-moves', MOVES, lambda fn, t, fx, dt: fn(t, fx))
    video('fish-moves', [('Glow Fish - Shoal and Dart', None, 3.4)], render_shoal)
    open('list.txt', 'w').write("file 'small-moves.mp4'\nfile 'fish-moves.mp4'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-i', 'list.txt', '-c', 'copy', 'sea-and-sky-moves.mp4'], check=True)
