import sys, math, numpy as np
import king, engine
ktex, kemi = engine.tex, engine.emi
from lib import *
B = {b.name: b for b in engine.walk(king.root)}
B['root'].kids = [k for k in B['root'].kids if k.name != 'player_scale']
REST = {n: list(b.rot) for n, b in B.items()}
VOID = [(255, 225, 255), (190, 80, 255), (70, 10, 130)]
FIRE = [(255, 245, 190), (255, 140, 20), (150, 30, 5)]
SAND = [(255, 225, 150), (200, 140, 60), (90, 55, 30)]
BOLT = [(255, 255, 255), (80, 250, 235), (20, 110, 160)]
DUST = [(110, 90, 130), (50, 40, 62)]
KR = [f'kraken{sx}{j}' for sx in (-1, 1) for j in (0, 1)]
TL = [f'tail{i}' for i in range(9)]

def setup(add):
    for n, b in B.items():
        a = add.get(n, (0, 0, 0)); b.rot = [REST[n][i] + a[i] for i in range(3)]
def quads_of(move, yaw):
    T = engine.transforms(king.root)
    out = []
    Y = engine.Rm((0, yaw, 0)); mv = np.array(move, float)
    for P, uv in engine.quads(king.root):
        out.append((P @ Y.T + mv, uv))
    def point(name, p):
        M, t = T[B[name].id]
        return Y @ (M @ np.array(p, float) + t) + mv
    return out, point

def add(A, n, x=0, y=0, z=0):
    a = A.get(n, (0, 0, 0)); A[n] = (a[0] + x, a[1] + y, a[2] + z)
def wings(A, up, sweep=0.0):
    for sx in (-1, 1): add(A, f'wing{sx}', y=sx * -sweep, z=sx * up)
def arm(A, sx, x=0, y=0, z=0, fore=0.0):
    add(A, f'arm{sx}', x, sx * y, sx * z); add(A, f'fore{sx}', fore)
def writhe(A, t, amp=1.0, speed=2.6, spread=0.0):
    for k, n in enumerate(KR):
        sx = -1 if n.startswith('kraken-1') else 1
        for i in range(7):
            add(A, f'{n}{i}', x=4 * amp * math.sin(t * speed * .8 - i * .7 + k), z=sx * (7 * amp * math.sin(t * speed - i * .8 + k * 1.7) - spread * (1 if i > 1 else .2)))
def tailwave(A, t, amp=5.0, speed=2.2):
    for i, n in enumerate(TL):
        add(A, n, x=amp * .35 * math.sin(t * speed * 1.3 - i * .5), y=amp * math.sin(t * speed - i * .6))
def base(A, t, fx, halo=40.0, amp=1.0):
    b = math.sin(t * 2.0)
    add(A, 'chest', x=2.2 * b); add(A, 'head', x=-2 * b, y=6 * math.sin(t * .9))
    add(A, 'halo', z=t * halo); writhe(A, t, amp); tailwave(A, t)
    return b

# moves return (added rotations, offset, yaw, effects)
def aura(fx, pt, n=8, rad=70):
    for _ in range(n):
        a = fx.r.uniform(0, 6.283); r = fx.r.uniform(rad * .35, rad)
        fx.add((math.cos(a) * r, fx.r.uniform(0, 26), math.sin(a) * r), (-math.sin(a) * 50, fx.r.uniform(30, 100), math.cos(a) * 50), fx.r.uniform(.6, 1.5), fx.r.uniform(2.5, 6), VOID, alpha=.6)
    for _ in range(3):
        fx.add(pt('core', (0, 84, -16)) + fx.v(16), fx.v(36) + (0, 30, 0), .5, fx.r.uniform(3, 6), VOID)

def idle(t, fx):
    A = {}; b = base(A, t, fx); wings(A, 4 * b, 3 * b); arm(A, -1, x=3 * b); arm(A, 1, x=-2 * b)
    return A, (0, 1.5 * b, 0), 0, lambda pt: aura(fx, pt, 9)
def flight(t, fx):
    A = {}; base(A, t, fx, 90, .7); w = t * 2 * math.pi / 1.2
    wings(A, -4 + 27 * math.sin(w), 16 * math.sin(w - 1.2))
    add(A, 'waist', x=-9)
    for sx in (-1, 1): add(A, f'leg{sx}', x=-18); add(A, f'shin{sx}', x=-16); add(A, f'ankle{sx}', x=-20)
    for i in (0, 1, 2): add(A, f'tail{i}', x=-7)
    y = 55 - 11 * math.sin(w - .2)
    def e(pt):
        aura(fx, pt, 2, 50)
        for sx in (-1, 1):
            for _ in range(6): fx.add(pt(f'wing{sx}', (sx * fx.r.uniform(70, 160), fx.r.uniform(60, 170), 14)), (0, -12, 70), .7, fx.r.uniform(3, 6), VOID)
    return A, (0, y, 0), 0, e
def trident(t, fx):
    up = K(t, (0, 0), (.9, 1), (2.3, 1), (2.45, 0)); slam = K(t, (2.2, 0), (2.4, 1), (2.9, 1), (3.4, 0))
    A = {}; base(A, t, fx, 40 + 200 * up)
    arm(A, 1, x=112 * up - 6 * slam, z=16 * up, fore=14 * up - 8 * slam); add(A, 'trident', x=-122 * up + 6 * slam, z=10 * up)
    wings(A, 24 * up - 16 * slam); add(A, 'head', x=14 * up - 12 * slam); add(A, 'waist', x=4 * up - 14 * slam)
    def e(pt):
        aura(fx, pt, 4)
        tip = pt('trident', (21, 141, -1))
        if .5 < t < 2.3:
            for _ in range(int(2 + 4 * up)): fx.arc(tip, tip + fx.v(70), BOLT, size=4, jit=12)
            fx.add(tip, (0, 0, 0), .1, 14 + 10 * up, BOLT)
        if 1.2 < t < 2.3 and int(t * FPS) % 4 == 0:
            fx.arc(tip + (fx.r.uniform(-60, 60), 300, fx.r.uniform(-60, 60)), tip, BOLT, size=7, jit=26, life=.14)
        if 2.38 <= t < 2.46:
            for k in range(6):
                a = k * 1.047 + .4; g = np.array((math.cos(a) * 150, 2, math.sin(a) * 150))
                fx.arc(g + (0, 320, 0), g, BOLT, size=9, jit=24, life=.3); fx.ring(g, 6, 22, BOLT, 7, 90, 60, .5)
            fx.ring((0, 4, 0), 40, 80, BOLT, 9, 260, 30, .6)
    shake = math.sin(t * 60) * 4 * max(0, 1 - (t - 2.4) * 3) if t >= 2.4 else 0
    return A, (shake, 0, 0), 0, e
def cannon(t, fx):
    aim = K(t, (0, 0), (.7, 1), (2.7, 1), (3.3, 0)); fire = K(t, (1.45, 0), (1.55, 1), (2.6, 1), (2.75, 0))
    A = {}; base(A, t, fx, 40, 1 - .5 * fire)
    arm(A, -1, x=32 * aim + 3 * fire * math.sin(t * 46), z=-18 * aim, fore=-4 * aim)
    add(A, 'waist', y=-10 * aim, x=3 * fire); add(A, 'head', y=8 * aim); wings(A, -8 * aim, 14 * fire)
    for n, v in (('f', (-42, 0, 0)), ('b', (42, 0, 0)), ('r', (0, 0, 42)), ('l', (0, 0, -42))):
        add(A, f'mandible_{n}', *[c * aim for c in v])
    def e(pt):
        aura(fx, pt, 3)
        m = pt('worm_maw', (-21, 34, 0)); f = m - pt('worm_maw', (-21, 60, 0)); f = f / np.linalg.norm(f)
        if .7 < t < 1.5:
            for _ in range(int(20 * (t - .5))): o = fx.v(60); fx.add(m + o, -o * 5, .2, 5, FIRE)
            fx.add(m, (0, 0, 0), .09, 10 + 18 * (t - .7), FIRE)
        if 1.5 <= t < 2.65:
            for _ in range(60):
                fx.add(m + f * fx.r.uniform(0, 30), f * fx.r.uniform(420, 620) + fx.v(55), fx.r.uniform(.3, .6), fx.r.uniform(5, 11), FIRE if fx.r.random() < .5 else SAND, drag=.97)
            for _ in range(14): fx.add(m + f * fx.r.uniform(0, 400) + fx.v(10), fx.v(20), .12, fx.r.uniform(10, 17), FIRE)
    return A, (0, 0, 9 * fire), 0, e
def kraken(t, fx):
    rise = K(t, (0, 0), (.9, 1), (1.15, 0)); strike = K(t, (1.0, 0), (1.25, 1), (2.1, 1), (2.8, 0))
    A = {}; base(A, t, fx, 40 + 120 * rise, 1.6)
    for n in KR:
        sx = -1 if n.startswith('kraken-1') else 1
        for i in range(7):
            add(A, f'{n}{i}', x=(6 * rise - (13 if i < 5 else 3) * strike) , z=sx * (-5 * rise * (i > 1) + 2 * strike))
    wings(A, 20 * rise - 14 * strike, -14 * strike); arm(A, 1, z=18 * rise); arm(A, -1, z=20 * rise)
    add(A, 'waist', x=8 * rise - 14 * strike); add(A, 'head', x=8 * rise - 6 * strike)
    def e(pt):
        aura(fx, pt, 4)
        for n in KR:
            sx = -1 if n.startswith('kraken-1') else 1
            y = 0
            tip = pt(n + '6', (sx * 6, B[n + '6'].raw[1] + 10, 7))
            fx.add(tip, fx.v(14), .35 if strike > .1 else .2, 7, VOID)
            if 1.23 <= t < 1.3:
                g = np.array((tip[0], 3, tip[2])); fx.ring(g, 8, 22, VOID, 6, 140, 70, .6)
                for _ in range(14): fx.add(g + fx.v(12), (fx.r.uniform(-60, 60), fx.r.uniform(120, 320), fx.r.uniform(-60, 60)), .9, fx.r.uniform(4, 9), DUST, grav=-420, drag=.99)
    shake = math.sin(t * 60) * 5 * max(0, 1 - (t - 1.25) * 3) if t >= 1.25 else 0
    return A, (shake, 0, 0), 0, e
def nova(t, fx):
    rise = K(t, (0, 0), (1.4, 1), (3.1, 1), (3.9, 0)); gather = K(t, (.3, 0), (2.4, 1), (2.5, 0)); burst = K(t, (2.4, 0), (2.55, 1), (3.2, 1), (3.8, 0))
    A = {}; base(A, t, fx, 40 + 420 * gather, 1 + gather)
    curl = gather * (1 - burst)
    wings(A, -18 * curl + 30 * burst, -34 * curl + 8 * burst)
    for sx in (-1, 1):
        arm(A, sx, x=30 * curl, z=-14 * curl + 58 * burst)
        add(A, f'leg{sx}', x=16 * rise); add(A, f'shin{sx}', x=-30 * rise)
    add(A, 'waist', x=-10 * curl + 10 * burst); add(A, 'head', x=-18 * curl + 22 * burst)
    writhe(A, t, 0, spread=9 * burst)
    def e(pt):
        aura(fx, pt, 6, 90)
        c = pt('core', (0, 84, -18))
        if .4 < t < 2.4:
            for _ in range(int(40 * gather) + 4): o = fx.v(1); o = o / np.linalg.norm(o) * fx.r.uniform(120, 240); fx.add(c + o, -o * 2.6, .36, fx.r.uniform(4, 8), VOID, drag=1.0)
            fx.add(c, (0, 0, 0), .09, 10 + 30 * gather, VOID, alpha=.8)
        if 2.46 <= t < 2.54:
            for _ in range(230):
                o = fx.v(1); o = o / np.linalg.norm(o)
                fx.add(c + o * 20, o * fx.r.uniform(380, 650), fx.r.uniform(.5, 1.0), fx.r.uniform(4, 9), VOID, drag=.95, alpha=.6)
            fx.ring((0, 5, 0), 30, 90, VOID, 8, 480, 20, .8)
            for k in range(10):
                o = fx.v(1); o[1] = abs(o[1]); fx.arc(c, c + o / np.linalg.norm(o) * 170, VOID, size=5, jit=30, life=.3)
    shake = math.sin(t * 60) * 6 * max(0, 1 - (t - 2.5) * 2) if t >= 2.5 else gather * math.sin(t * 40) * 1.5
    return A, (shake, 62 * rise, 0), 0, e

MOVES = [('1  Void Aura', idle, 3.0), ('2  Flight', flight, 2.4), ('3  Storm Trident', trident, 3.5),
         ('4  Devourer Cannon', cannon, 3.4), ('5  Kraken Slam', kraken, 2.9), ('6  Hollow Nova', nova, 4.0)]
CAM = dict(eye=(-215, 100, -430), target=(0, 112, 0), fov=40, bg=((9, 4, 18), (66, 34, 100)))
def render(fn, t, fx, dt):
    A, move, yaw, emit = fn(t, fx)
    setup(A); q, pt = quads_of(move, yaw); emit(pt)
    return q, CAM
if __name__ == '__main__':
    engine.tex, engine.emi = ktex, kemi
    if len(sys.argv) > 1:
        sheet = Image.new('RGB', (1920, 960))
        for i, ((name, fn, dur), at) in enumerate(zip(MOVES, (1.0, .9, 1.8, 2.0, 1.4, 2.6))):
            fx = Parts()
            for k in range(int(at * FPS) + 1):
                q, cam = render(fn, k / FPS, fx, 1 / FPS); fx.step(1 / FPS)
            sheet.paste(engine.render(q, W=640, H=480, ss=1, parts=fx.draw(), **cam), ((i % 3) * 640, (i // 3) * 480))
        sheet.save('king_test.png')
    else:
        video('hollow-king-moves', MOVES, render)
