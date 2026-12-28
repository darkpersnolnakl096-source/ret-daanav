from lib import *
M = Model('leviathan', lambda r, g, b: (g > 225) & (b > 200) & (r < 170))
CYAN = [(225, 255, 255), (60, 245, 230), (20, 110, 200)]
BOLT = [(255, 255, 255), (140, 220, 255)]
FOAM = [(200, 245, 255), (70, 150, 190)]
BUB = [(120, 200, 215), (40, 100, 130)]
NECK = [f'neck{i}' for i in range(7)]; BODY = [f'body{i}' for i in range(20)]
def swim(P, t, amp, speed, wave=.45):
    for i, n in enumerate(BODY):
        P[n] = (0, amp * math.sin(t * speed - i * wave), 0)
    P['fluke'] = (0, amp * 1.8 * math.sin(t * speed - 21 * wave), 0)
def neck(P, lift=0.0, side=0.0, head=0.0, jaw=0.0, t=0.0, wave=1.5):
    for i, n in enumerate(NECK):
        P[n] = (lift * (1 if i < 4 else .4) + wave * math.sin(t * 2.4 + i * .8), side, 0)
    P['head'] = (head, side * .7, 0); P['jaw'] = (-jaw, 0, 0)
    P['tongue1'] = (6 * math.sin(t * 7), 0, 0); P['tongue2'] = (10 * math.sin(t * 9 - 1), 8 * math.sin(t * 6), 0)
def aura(fx, o, strokes=2, bubbles=8):
    names = BODY[:16] + NECK + ['head']
    for _ in range(strokes):
        a = fx.r.randrange(len(names) - 3)
        p = M.point(o, names[a], fx.v(22)); q = M.point(o, names[a + fx.r.randint(1, 3)], fx.v(26))
        fx.arc(p, q, BOLT, size=5.5, jit=20, life=.1)
    for _ in range(bubbles):
        p = M.point(o, fx.r.choice(names), fx.v(34))
        fx.add(p, (fx.r.uniform(-8, 8), fx.r.uniform(18, 60), fx.r.uniform(-8, 8)), fx.r.uniform(.8, 1.8), fx.r.uniform(3, 7), BUB if fx.r.random() < .6 else CYAN, alpha=.7)
def mouth(o):
    R, T = o['head']; f = R @ np.array((0, 0, -1.0))
    return T + R @ np.array((0, -6, -52)), f / np.linalg.norm(f)

# every move returns pose, offset, yaw, pitch, effects
def idle(t, fx):
    P = {}; swim(P, t, 4.5, 2.2); neck(P, side=3.5 * math.sin(t * 1.3), jaw=4 + 4 * math.sin(t * 2.4), t=t)
    return P, (0, 8 * math.sin(t * 1.7), 0), 0, 0, lambda o: aura(fx, o, 4, 10)
def hunt(t, fx):
    P = {}; swim(P, t, 11, 8.0, .55); neck(P, lift=-1.5, side=6 * math.sin(t * 4), jaw=8, t=t, wave=2.5)
    def e(o):
        aura(fx, o, 1, 3)
        for n in ('fluke', 'body14', 'body7'):
            for _ in range(4): fx.add(M.point(o, n, fx.v(18)), (0, 12, 240), .8, fx.r.uniform(3, 7), FOAM)
    return P, (6 * math.sin(t * 4), 14 * math.sin(t * 2.6), 0), 0, 0, e
def roar(t, fx):
    up = K(t, (0, 0), (.8, 1), (2.3, 1), (3.0, 0)); crouch = K(t, (0, 0), (.45, 1), (.8, 0))
    shake = up * math.sin(t * 50) * 1.6
    P = {}; swim(P, t, 5 + 5 * up, 3 + 4 * up)
    neck(P, lift=-5 * crouch + 5.5 * up + shake * .4, head=14 * up + shake, jaw=34 * up, t=t)
    def e(o):
        aura(fx, o, 2 + int(7 * up), 6)
        m, f = mouth(o)
        if .8 < t < 2.3 and int(t * FPS) % 4 == 0:
            c = m + f * 30
            side = np.cross(f, (0, 1, 0)); side /= np.linalg.norm(side); top = np.cross(side, f)
            for i in range(46):
                a = 2 * math.pi * i / 46
                d = side * math.cos(a) + top * math.sin(a)
                fx.add(c + d * 18, d * 140 + f * 100, .6, 7, CYAN, drag=.97)
    return P, (0, 14 * up, 8 * crouch - 6 * up), 0, 0, e
def tempest(t, fx):
    charge = K(t, (0, 0), (1.1, 1), (1.35, 0)); fire = K(t, (1.2, 0), (1.35, 1), (2.8, 1), (3.2, 0))
    sweep = 3.6 * math.sin((t - 1.35) * 3.2) * fire
    P = {}; swim(P, t, 4 + 3 * fire, 3)
    neck(P, lift=3.5 * charge - 1.2 * fire, side=sweep, head=8 * charge - 2 * fire, jaw=14 * charge + 32 * fire, t=t, wave=.6)
    def e(o):
        aura(fx, o, 2 + int(5 * charge), 5)
        m, f = mouth(o)
        if t < 1.3:
            for _ in range(int(2 + 8 * charge)): fx.arc(m + fx.v(90 * (1.2 - charge * .7)), m, CYAN, size=4, jit=9)
            for _ in range(int(14 * charge)): fx.add(m + fx.v(7), (0, 0, 0), .09, 8 + 10 * charge, CYAN)
        elif t < 2.85:
            end = m + f * 520
            for k in range(3): fx.arc(m, end + fx.v(30), BOLT if k else CYAN, size=9 if k == 0 else 5, jit=6 if k == 0 else 26)
            for _ in range(30): fx.add(m + f * fx.r.uniform(0, 500) + fx.v(12), fx.v(60), .2, fx.r.uniform(5, 12), CYAN)
            for _ in range(8): fx.arc(m + fx.v(8), m + f * fx.r.uniform(20, 90) + fx.v(55), BOLT, size=3, jit=10)
    return P, (0, 0, 10 * fire * math.sin(t * 40) * .2), 0, 0, e
def whirlpool(t, fx):
    coil = K(t, (0, 0), (.9, 1), (2.9, 1), (3.6, 0))
    spin = 360 * K(t, (.5, 0), (3.6, 1))
    P = {}
    for i, n in enumerate(BODY): P[n] = (0, coil * (16 - .2 * i) + 4 * math.sin(t * 8 - i * .5) * (1 - coil), 0)
    neck(P, lift=1.5 * coil, side=3 * coil, jaw=22 * coil, t=t)
    def e(o):
        c = M.point(o, 'body8')
        for i in range(int(46 * coil)):
            a = t * 7 + i * 2.4; rad = 60 + (i * 37 + t * 140) % 190
            p = np.array((math.cos(a) * rad, -60 + rad * .38 + fx.r.uniform(-8, 8), math.sin(a) * rad))
            fx.add(p, (-math.sin(a) * 170, 20, math.cos(a) * 170), .3, fx.r.uniform(4, 9), FOAM if i % 3 else CYAN)
        aura(fx, o, 1 + int(3 * coil), 4)
    return P, (0, 0, 0), spin, 0, e
def lunge(t, fx):
    back = K(t, (0, 0), (.8, 1), (1.05, 0)); go = K(t, (.85, 0), (1.25, 1), (1.9, 1), (2.8, 0))
    snap = K(t, (1.15, 0), (1.3, 1), (2.0, 1), (2.4, 0))
    P = {}; swim(P, t, 6 + 10 * go * (1 - snap), 9)
    neck(P, lift=3 * back - 2 * go, head=8 * back - 5 * go, jaw=38 * max(back, go) * (1 - snap) - 22 * snap, t=t, wave=.8)
    def e(o):
        aura(fx, o, 2, 3)
        m, f = mouth(o)
        if .9 < t < 1.3:
            for n in ('body4', 'body12', 'fluke', 'neck3'):
                for _ in range(8): fx.add(M.point(o, n, fx.v(24)), (0, 0, 420), .35, fx.r.uniform(4, 9), FOAM)
        if 1.28 <= t < 1.35:
            for _ in range(140): fx.add(m, fx.v(330), fx.r.uniform(.3, .8), fx.r.uniform(4, 10), CYAN, drag=.9)
            for _ in range(10): fx.arc(m, m + fx.v(150), BOLT, size=5, jit=20, life=.14)
    shake = math.sin(t * 55) * 7 * max(0, 1 - (t - 1.3) * 3) if t >= 1.3 else 0
    return P, (shake, 0, 55 * back - 80 * go), 0, 0, e

M.use()
CAM = dict(eye=(-600, 160, -260), target=(0, 25, 0), fov=41, floor=False, bg=((2, 12, 26), (12, 66, 92)))
def render(fn, t, fx, dt):
    P, move, yaw, pitch, emit = fn(t, fx)
    q, o = M.pose(P, move, yaw, pitch)
    for _ in range(3):   # drifting sea snow
        fx.add((fx.r.uniform(-420, 420), fx.r.uniform(-200, 230), fx.r.uniform(-320, 420)), (6, -8, 0), 1.6, 2.6, BUB, alpha=.5, drag=1.0)
    emit(o)
    return q, CAM
MOVES = [('1  Storm Aura', idle, 3.0), ('2  Hunt', hunt, 2.4), ('3  Tidal Roar', roar, 3.1), ('4  Tempest Beam', tempest, 3.3),
         ('5  Maelstrom', whirlpool, 3.7), ('6  Abyss Lunge', lunge, 2.9)]
if __name__ == '__main__':
    video('leviathan-moves', MOVES, render)
