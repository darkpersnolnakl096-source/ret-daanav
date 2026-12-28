"""The leviathan as a real serpent: the head swims along a path and every segment follows the same path."""
import sys, math, numpy as np
from scipy.interpolate import CubicSpline
from lib import *
from levi import M, CYAN, BOLT, FOAM, BUB
DIST = {'head': 0.0, 'fluke': 446.0, 'chest': 126.0}
for i in range(7): DIST[f'neck{i}'] = 126.0 - 18 * i
for i in range(20): DIST[f'body{i}'] = 126.0 + 16 * i
CHAIN = sorted(DIST, key=DIST.get)
PARTS = M.d['parts']
NAME = [p['name'] for p in PARTS]
def unit(v):
    n = np.linalg.norm(v); return v / n if n > 1e-6 else v

class Path:
    def __init__(s, fn, t0=-8.0, t1=5.0, dt=1 / 120):
        s.t = np.arange(t0, t1, dt); s.p = np.array([fn(t) for t in s.t], float)
        s.s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.p, axis=0), axis=1))])
        s.head_t = s.t
    def length_at(s, t): return float(np.interp(t, s.t, s.s))
    def point(s, a):
        if a < 0: return s.p[0] + unit(s.p[0] - s.p[60]) * -a
        return np.array([np.interp(a, s.s, s.p[:, k]) for k in range(3)])

def spline(*keys):
    ts = [k[0] for k in keys]; ps = np.array([k[1] for k in keys], float)
    cs = CubicSpline(ts, ps, bc_type='clamped')
    return lambda t: cs(min(max(t, ts[0]), ts[-1]))

def rig(path, t, wave=20.0, rate=5.0, look=None, lw=0.0, pose={}):
    """world frames for every part; returns quads, origin"""
    S = path.length_at(t)
    def at(d):
        p = path.point(S - d)
        fwd = unit(path.point(S - d + 8) - path.point(S - d - 8))
        side = unit(np.cross((0, 1, 0), fwd))
        amp = wave * (.12 + .88 * min(1.0, d / 380.0))
        return p + side * amp * math.sin(d * .019 - t * rate)
    frames = {}
    up = np.array((0, 1.0, 0))
    for n in CHAIN:
        d = DIST[n]
        back = unit(at(d + 9) - at(d - 9))
        if n == 'head' and look is not None:
            back = unit(back * (1 - lw) - unit(np.array(look, float)) * lw)
        x = np.cross(up, back)
        if np.linalg.norm(x) < .15: x = np.cross((0, 0, 1.0), back)
        x = unit(x); up = unit(np.cross(back, x))
        up = unit(up * .9 + np.array((0, .1, 0)))       # it rights itself after a roll
        up = unit(up - back * np.dot(up, back)); x = np.cross(up, back)
        add = pose.get(n, (0, 0, 0))
        frames[n] = (np.column_stack([x, up, back]) @ Rm(add), at(d))
    quads, origin = [], {}
    Mx = []
    for i, p in enumerate(PARTS):
        n = p['name']
        base = [-math.degrees(p['rot'][0]), -math.degrees(p['rot'][1]), math.degrees(p['rot'][2])]
        if n in frames: R, T = frames[n]
        elif p['parent'] < 0: R, T = np.eye(3), np.zeros(3)
        else:
            PR, PT = Mx[p['parent']]; add = pose.get(n, (0, 0, 0))
            px, py, pz = p['pivot']
            R = PR @ Rm([base[k] + add[k] for k in range(3)]); T = PR @ np.array((-px, -py, pz), float) + PT
        Mx.append((R, T)); origin[n] = (R, T)
        for u, v, x, y, z, w, h, l in p['boxes']:
            x0, x1, y0, y1, z0, z1 = -(x + w), -x, -(y + h), -y, z, z + l
            F = faces_uv(int(u), int(v), int(w), int(h), int(l))
            C = dict(north=[(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)], south=[(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
                     east=[(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)], west=[(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
                     top=[(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], bottom=[(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)])
            for nm, pts in C.items():
                ux, uy, fw, fh = F[nm]
                if fw == 0 or fh == 0: continue
                quads.append((np.array([R @ np.array(q, float) + T for q in pts]),
                              np.array([(ux, uy), (ux + fw, uy), (ux + fw, uy + fh), (ux, uy + fh)], float)))
    return quads, origin

def mouthparts(t, jaw):
    return {'jaw': (-jaw + 26 - 8, 0, 0), 'tongue1': (8 * math.sin(t * 8), 0, 0), 'tongue2': (12 * math.sin(t * 10 - 1), 10 * math.sin(t * 7), 0),
            'frontflip-1': (20 * math.sin(t * 4), 0, 0), 'frontflip1': (20 * math.sin(t * 4), 0, 0), 'midflip-1': (20 * math.sin(t * 4 - 1.5), 0, 0),
            'midflip1': (20 * math.sin(t * 4 - 1.5), 0, 0)}
def aura(fx, o, strokes=3, bubbles=6):
    names = [n for n in CHAIN if n != 'fluke']
    for _ in range(strokes):
        a = fx.r.randrange(len(names) - 4)
        fx.arc(M.point(o, names[a], fx.v(20)), M.point(o, names[a + fx.r.randint(2, 4)], fx.v(28)), BOLT, size=4.5, jit=18, life=.1)
    for _ in range(bubbles):
        fx.add(M.point(o, fx.r.choice(names), fx.v(28)), (0, fx.r.uniform(20, 60), 0), fx.r.uniform(.6, 1.4), fx.r.uniform(3, 6), CYAN, alpha=.55)
def snout(o):
    R, T = o['head']; f = -R[:, 2]
    return T + R @ np.array((0, -6, -50)), f

def cam(eye, target, fov=42): return dict(eye=tuple(eye), target=tuple(target), fov=fov, floor=False, bg=((2, 12, 26), (12, 66, 92)))
def sea(fx):
    for _ in range(4):
        fx.add((fx.r.uniform(-600, 600), fx.r.uniform(-260, 320), fx.r.uniform(-500, 500)), (5, -7, 0), 1.8, 2.6, BUB, alpha=.45, drag=1.0)

# ---- the moves
def circle(t, r=190.0, w=.95):
    a = t * w + 1.9
    return (r * math.cos(a), 34 * math.sin(t * 1.5), r * math.sin(a))
P1 = Path(circle)
def glide(t, fx):
    q, o = rig(P1, t, wave=26, rate=4.2, pose=mouthparts(t, 8 + 5 * math.sin(t * 2)))
    sea(fx); aura(fx, o, 3, 7)
    return q, cam((-330, 300, -520), (0, -10, 0), 44)

P2 = Path(lambda t: (430 - 300 * t, 28 * math.sin(t * 2.6), 95 * math.sin(t * 4.4)))
def rush(t, fx):
    q, o = rig(P2, t, wave=30, rate=11, pose=mouthparts(t, 14))
    sea(fx); aura(fx, o, 2, 2)
    for n in ('fluke', 'body14', 'body6'):
        for _ in range(4): fx.add(M.point(o, n, fx.v(16)), (150, 8, 0), .7, fx.r.uniform(3, 7), FOAM)
    hx = P2.point(P2.length_at(t))[0]
    return q, cam((hx - 190, 190, -560), (hx + 190, 0, 0), 42)

COIL = spline((-8, (520, -140, 420)), (-5, (-150, -150, 330)), (-3.6, (-260, -120, 0)), (-2.4, (0, -110, -170)), (-1.4, (170, -90, 0)),
              (-.6, (0, -60, 150)), (.1, (-110, -20, 20)), (.7, (-20, 40, -60)), (1.3, (10, 130, -30)), (1.8, (0, 165, -55)), (5, (0, 165, -55)))
P3 = Path(COIL)
def roar(t, fx):
    up = K(t, (.9, 0), (1.6, 1), (2.9, 1), (3.4, 0))
    shake = up * math.sin(t * 46) * 3
    q, o = rig(P3, min(t, 1.8), wave=12 + 4 * math.sin(t * 3), rate=4, look=(-.35, .15 + .5 * up, -1), lw=min(1, max(0, t)),
               pose=dict(mouthparts(t, 8 + 34 * up), head=(shake, shake, 0)))
    sea(fx); aura(fx, o, 2 + int(9 * up), 6)
    if 1.5 < t < 2.9 and int(t * FPS) % 4 == 0:
        m, f = snout(o); side = unit(np.cross(f, (0, 1, 0))); top = np.cross(side, f)
        for i in range(48):
            a = 2 * math.pi * i / 48; d = side * math.cos(a) + top * math.sin(a)
            fx.add(m + d * 14, d * 170 + f * 190, .7, 6.5, CYAN, drag=.97)
    return q, cam((-420 + 30 * up, 90, -500), (0, 40, 0), 43)

def beam(t, fx):
    charge = K(t, (0, 0), (1.2, 1), (1.4, 0)); fire = K(t, (1.3, 0), (1.45, 1), (2.9, 1), (3.2, 0))
    sweep = math.sin((t - 1.45) * 2.4) * fire
    look = unit(np.array((-1.0, -.12 - .1 * fire, -.45 + .5 * sweep)))
    q, o = rig(P3, 1.8 + 0 * t, wave=14, rate=4 + 8 * fire, look=look, lw=1.0,
               pose=dict(mouthparts(t, 14 * charge + 34 * fire), head=(10 * charge, 0, 0)))
    sea(fx); aura(fx, o, 2 + int(6 * charge), 5)
    m, f = snout(o)
    if t < 1.4:
        for _ in range(int(2 + 8 * charge)): fx.arc(m + fx.v(130 * (1.2 - charge * .8)), m, CYAN, size=4, jit=10)
        for _ in range(int(14 * charge)): fx.add(m + fx.v(8), (0, 0, 0), .09, 8 + 12 * charge, CYAN)
    elif t < 2.95:
        for k in range(3): fx.arc(m, m + f * 600 + fx.v(36), BOLT if k else CYAN, size=10 if k == 0 else 5, jit=5 if k == 0 else 30)
        for _ in range(34): fx.add(m + f * fx.r.uniform(0, 560) + fx.v(13), fx.v(60), .18, fx.r.uniform(6, 13), CYAN)
    return q, cam((-150, 120, -690), (-130, 30, 0), 45)

def vortex_path(t):
    a = 2.6 * t + .6; r = max(95.0, 215 - 26 * t)
    return (r * math.cos(a), -95 + 38 * t, r * math.sin(a))
P5 = Path(vortex_path)
def maelstrom(t, fx):
    q, o = rig(P5, t, wave=10, rate=9, pose=mouthparts(t, 24))
    sea(fx); aura(fx, o, 3, 4)
    for i in range(60):
        a = t * 8 + i * 2.4; rad = 70 + (i * 37 + t * 150) % 240; y = -150 + rad * .5 + fx.r.uniform(-10, 10) + (i % 3) * 40
        fx.add((math.cos(a) * rad, y, math.sin(a) * rad), (-math.sin(a) * 200, 36, math.cos(a) * 200), .26, fx.r.uniform(4, 9), FOAM if i % 3 else CYAN)
    return q, cam((-360, 250, -520), (0, -15, 0), 46)

LEAP = spline((-8, (1500, -200, 60)), (-3, (760, -190, 40)), (-.6, (400, -190, 0)), (.3, (250, -70, -10)), (.9, (110, 190, -20)),
              (1.5, (-70, 270, -20)), (2.1, (-240, 140, -20)), (2.6, (-320, -60, -10)), (3.3, (-420, -260, 0)), (5, (-720, -420, 10)))
P6 = Path(LEAP)
last = {}
def breach(t, fx):
    open_ = K(t, (.5, 0), (1.2, 1), (1.9, 1), (2.3, 0))
    q, o = rig(P6, t, wave=14, rate=7, pose=mouthparts(t, 8 + 36 * open_))
    for _ in range(90):      # the water's surface
        x, z = fx.r.uniform(-640, 640), fx.r.uniform(-420, 520)
        fx.add((x, 5 * math.sin(x * .02 + t * 3), z), (12, 0, 0), .2, fx.r.uniform(3, 6), FOAM, alpha=.55, drag=1.0)
    for n in CHAIN:
        p = o[n][1]; before = last.get(n)
        if before is not None and t > 0 and (before < 0) != (p[1] < 0):
            for _ in range(16):
                a = fx.r.uniform(0, 6.283); v = fx.r.uniform(30, 150)
                fx.add((p[0] + math.cos(a) * 24, 2, p[2] + math.sin(a) * 24), (math.cos(a) * v, fx.r.uniform(90, 330), math.sin(a) * v), fx.r.uniform(.5, 1.1), fx.r.uniform(4, 9), FOAM, grav=-520, drag=.99)
        last[n] = p[1]
        if p[1] > 20 and fx.r.random() < .5: fx.add(p + fx.v(22), (0, -60, 0), .5, 4, FOAM, grav=-300)
    if 1.0 < t < 2.2:
        aura(fx, o, 4, 0)
        if int(t * FPS) % 5 == 0:
            x = fx.r.uniform(-350, 350); fx.arc((x + 80, 560, 200), (x, 2, fx.r.uniform(0, 300)), BOLT, size=7, jit=30, life=.16)
    return q, dict(eye=(-60, 120, -780), target=(0, 70, 0), fov=47, floor=False, bg=((8, 14, 28), (40, 70, 100)))

MOVES = [('1  Serpent Glide', glide, 3.4), ('2  Hunting Rush', rush, 2.8), ('3  Coil and Roar', roar, 3.4),
         ('4  Tempest Beam', beam, 3.3), ('5  Maelstrom', maelstrom, 3.4), ('6  Storm Breach', breach, 3.4)]
if __name__ == '__main__':
    M.use()
    video('leviathan-v2', MOVES, lambda fn, t, fx, dt: fn(t, fx))
