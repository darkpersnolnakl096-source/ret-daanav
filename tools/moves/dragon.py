import os
import json, math, random, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
import engine
from engine import Rm, faces_uv
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../src/main/resources/assets/retdaanav/')
d = json.load(open(RES + 'rd_models/ajgar_dragon.json'))
tx = np.array(Image.open(RES + 'textures/entity/ajgar_dragon.png').convert('RGBA'))
engine.tex = tx
# the lava cracks and eyes glow
r, g, b = tx[..., 0].astype(int), tx[..., 1].astype(int), tx[..., 2].astype(int)
engine.emi = (((r > 215) & (g > 60) & (g < 160) & (b < 70) & (tx[..., 3] > 0))).astype(np.float32)
N = {p['name']: i for i, p in enumerate(d['parts'])}
FEET = 37

def smooth(t):
    t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def K(t, *keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b_, vb) in zip(keys, keys[1:]):
        if t <= b_: return va + (vb - va) * smooth((t - a) / (b_ - a))
    return keys[-1][1]

def model(pose, move=(0, 0, 0), yaw=0.0):
    M, quads, origin = [], [], {}
    for i, p in enumerate(d['parts']):
        base = [-math.degrees(p['rot'][0]), -math.degrees(p['rot'][1]), math.degrees(p['rot'][2])]
        add = pose.get(p['name'], (0, 0, 0))
        R = Rm([base[k] + add[k] for k in range(3)])
        px, py, pz = p['pivot']
        off = np.array((-px, (24 - py) if p['parent'] < 0 else -py, pz), float)
        if p['parent'] < 0:
            Y = Rm((0, yaw, 0)); R = Y @ R; T = off + np.array(move, float) + (0, FEET, 0)
        else:
            PR, PT = M[p['parent']]; R = PR @ R; T = PR @ off + PT
        M.append((R, T)); origin[p['name']] = (R, T)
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

NECK = ['neck0', 'neck1', 'neck2', 'neck3']; TAIL = [f'tail{i}' for i in range(7)]
def wings(P, up, tip, fold=0.0, sweep=0.0):
    """up: degrees the wing is raised; tip: extra bend of the outer half; fold 0..1 tucks it along the body"""
    for sx, n in ((1, '1'), (-1, '-1')):
        P['wing' + n] = (0, sx * (-62 * fold - sweep), sx * (up + 8 * fold))
        P['wingtip' + n] = (0, sx * (-95 * fold), sx * (tip - 14 * fold))
def neck(P, lift, side=0.0, head=0.0, jaw=0.0, wave=0.0, t=0.0):
    for i, n in enumerate(NECK):
        P[n] = (lift[i] + wave * math.sin(t * 5 - i * .7), side, 0)
    P['head'] = (head, side * .6, 0); P['jaw'] = (-jaw, 0, 0)
def tail(P, side=0.0, up=0.0, wave=8.0, t=0.0, speed=4.0, curl=0.0):
    for i, n in enumerate(TAIL):
        P[n] = (up, side + curl * i + wave * math.sin(t * speed - i * .65), 0)
def legs(P, tuck=0.0, crouch=0.0):
    for n in ('-1', '1'):
        P['front' + n] = (-48 * tuck + 22 * crouch, 0, 0); P['frontlow' + n] = (70 * tuck - 38 * crouch, 0, 0)
        P['back' + n] = (-55 * tuck - 18 * crouch, 0, 0); P['backlow' + n] = (25 * tuck + 36 * crouch, 0, 0)

class Parts:
    """little fire particles with their own lives"""
    def __init__(s): s.p = []; s.r = random.Random(3)
    def add(s, pos, vel, life, size, kind='fire'):
        s.p.append([np.array(pos, float), np.array(vel, float), 0, life, size, kind])
    def step(s, dt):
        out = []
        for q in s.p:
            q[2] += dt
            if q[2] >= q[3]: continue
            q[0] += q[1] * dt
            if q[5] != 'spark': q[1] *= .94; q[1][1] += 40 * dt
            else: q[1][1] -= 260 * dt
            if q[0][1] < 2: q[0][1] = 2; q[1][1] = abs(q[1][1]) * .3
            out.append(q)
        s.p = out
    def draw(s):
        res = []
        for pos, vel, age, life, size, kind in s.p:
            f = age / life
            if kind == 'smoke':
                res.append((pos, size * .7 * (1 + f * 1.6), (46, 30, 34), .3 * (1 - f)))
            else:
                c = (255, int(236 - 190 * f), int(150 * max(0, .5 - f))) if f < .7 else (int(255 - 300 * (f - .7)), 40, 10)
                res.append((pos, size * .62 * (1 + (1.1 * f if kind == 'fire' else 0)), c, .72 * (1 - f * f)))
        return res

def aura(fx, origin, amount=5):
    rr = fx.r
    for _ in range(amount):
        n = rr.choice(['body', 'body', 'neck1', 'neck3', 'tail1', 'tail3', 'club', 'wing1', 'wing-1'])
        R, T = origin[n]
        pos = T + R @ np.array((rr.uniform(-14, 14), rr.uniform(-6, 14), rr.uniform(-12, 12)))
        fx.add(pos, (rr.uniform(-10, 10), rr.uniform(20, 70), rr.uniform(-10, 10)), rr.uniform(.8, 1.7), rr.uniform(4, 9))
    if amount >= 6:     # a ring of small flames circling its feet
        s_ = len(fx.p) * .7
        for k in range(7):
            a = s_ * .13 + k * 2 * math.pi / 7 + rr.uniform(-.15, .15)
            fx.add((math.cos(a) * 85, rr.uniform(2, 8), math.sin(a) * 85), (-math.sin(a) * 45, rr.uniform(20, 60), math.cos(a) * 45), rr.uniform(.4, .9), rr.uniform(4, 9))

def mouth(origin):
    R, T = origin['head']
    v = R @ np.array((0, 0, -1.0)); v[1] = -.1; return T + R @ np.array((0, -4, -34)), v / np.linalg.norm(v)

def ground_ring(fx, rad, count, size, spread=1.0):
    rr = fx.r
    for i in range(count):
        a = 2 * math.pi * i / count + rr.random() * .2
        fx.add((math.cos(a) * rad, rr.uniform(2, 10), math.sin(a) * rad), (math.cos(a) * 90 * spread, rr.uniform(20, 90), math.sin(a) * 90 * spread),
               rr.uniform(.35, .8), size * rr.uniform(.7, 1.4))

# ---------------------------------------------------------------- the moves: t in seconds
def idle(t, fx, P):
    b = math.sin(t * 2.2)
    wings(P, 30 + 4 * b, -24, fold=.42)
    neck(P, [4 + 2 * b, 2, -1, -3], side=7 * math.sin(t * 1.4), head=-2, jaw=4 + 3 * max(0, b))
    tail(P, wave=9, t=t, speed=2.2); legs(P)
    return (0, 1.5 * b, 0), None

def fly(t, fx, P):
    w = t * 2 * math.pi / 1.3
    wings(P, 6 + 42 * math.sin(w), 34 * math.sin(w - 1.1))
    neck(P, [-14, 2, 8, 10], head=-8 + 4 * math.sin(w - .5), wave=3, t=t)
    tail(P, up=-1, wave=7, t=t, speed=4.8); legs(P, tuck=1)
    return (0, 85 - 16 * math.sin(w - .2), 0), lambda o: [fx.add(o['club'][1], (0, fx.r.uniform(-6, 20), fx.r.uniform(60, 130)), .7, fx.r.uniform(3, 6)) for _ in range(5)]

def roar(t, fx, P):
    crouch = K(t, (0, 0), (.55, 1), (.9, 0))
    rear = K(t, (.55, 0), (1.0, 1), (2.4, 1), (3.0, 0))
    shake = rear * math.sin(t * 46) * 2.2
    wings(P, 26 - 16 * crouch + 34 * rear + shake, -22 + 30 * rear, fold=.4 * (1 - rear))
    neck(P, [-12 * crouch + 17 * rear, -5 * crouch + 12 * rear, 3 * rear, -6 * rear], head=-6 * crouch + 14 * rear + shake, jaw=34 * rear)
    tail(P, up=-7 * rear, wave=10, t=t, speed=3 + 4 * rear); legs(P, crouch=crouch)
    P['body'] = (13 * rear - 5 * crouch, 0, 0)
    def emit(o):
        if .95 < t < 1.05: ground_ring(fx, 60, 90, 10, 2.6)
        if .95 < t < 2.3:
            m, fwd = mouth(o)
            for _ in range(6):
                fx.add(m, fwd * 40 + np.array((fx.r.uniform(-40, 40), fx.r.uniform(40, 130), fx.r.uniform(-40, 40))), 1.0, fx.r.uniform(3, 7), 'spark')
    return (0, -10 * crouch + 5 * rear, 0), emit

def breath(t, fx, P):
    pull = K(t, (0, 0), (.8, 1), (1.05, 0))
    blow = K(t, (.8, 0), (1.05, 1), (2.7, 1), (3.2, 0))
    sweep = 17 * math.sin((t - 1.05) * 2.7) * blow
    wings(P, 26 + 22 * pull + 14 * blow + 2 * blow * math.sin(t * 30), -20, fold=.3 * (1 - max(pull, blow)))
    neck(P, [14 * pull - 4 * blow, 10 * pull - 2 * blow, -4 * pull + 4 * blow, -16 * pull + 8 * blow], side=sweep, head=-10 * pull + 6 * blow, jaw=8 * pull + 36 * blow)
    tail(P, up=-6 * blow, wave=9, t=t); legs(P, crouch=.35 * blow)
    def emit(o):
        m, fwd = mouth(o)
        if t < 1.0:     # fire gathering in the throat
            for _ in range(int(3 + 14 * pull)):
                off = np.array((fx.r.uniform(-30, 30), fx.r.uniform(-30, 30), fx.r.uniform(-30, 30)))
                fx.add(m + off, -off * 4, .24, 3.5, 'spark')
        elif t < 2.75:
            for _ in range(70):
                v = fwd * fx.r.uniform(230, 420) + np.array((fx.r.uniform(-60, 60), fx.r.uniform(-60, 30), fx.r.uniform(-60, 60)))
                fx.add(m + fwd * fx.r.uniform(0, 14), v, fx.r.uniform(.3, .7), fx.r.uniform(4, 9))
            for _ in range(4):
                fx.add(m + fwd * 120, fwd * 90 + (0, 30, 0), 1.0, 9, 'smoke')
    return (0, -3 * blow, 6 * pull - 8 * blow), emit

def meteor(t, fx, P):
    up = K(t, (0, 0), (1.0, 1))
    dive = K(t, (1.3, 0), (1.75, 1))
    land = 1.0 if t >= 1.75 else 0.0
    after = K(t, (1.75, 0), (1.9, 1), (2.7, 1), (3.3, 0))
    y = 150 * up * (1 - dive)
    z = 40 * up * (1 - dive) - 40 * dive
    flap = math.sin(t * 8) * (1 - dive) * (1 if t < 1.3 else 0)
    wings(P, 26 + 30 * up + 30 * flap - 40 * dive * (1 - land) + 16 * after, -20 + 30 * flap - 10 * dive + 34 * after, fold=.75 * dive * (1 - land) + .3 * (1 - up) * (1 - land))
    neck(P, [13 * up - 36 * dive * (1 - land) + 4 * after, 4 * up - 6 * dive * (1 - land), 2 * up, -4 * up], head=6 * up - 14 * dive * (1 - land), jaw=30 * dive)
    tail(P, up=-4 * up + 6 * dive * (1 - land) - 8 * after, wave=8, t=t); legs(P, tuck=up * (1 - land), crouch=1.2 * after)
    P['body'] = (16 * up * (1 - dive) - 30 * dive * (1 - land) + 4 * after, 0, 0)
    def emit(o):
        if 1.25 < t < 1.75:
            for _ in range(40):
                R, T = o[fx.r.choice(['body', 'neck2', 'tail2', 'wing1', 'wing-1'])]
                fx.add(T + (fx.r.uniform(-18, 18), fx.r.uniform(0, 30), fx.r.uniform(-18, 18)), (0, 170, 60), fx.r.uniform(.25, .5), fx.r.uniform(6, 12))
        if 1.75 <= t < 1.82:
            ground_ring(fx, 55, 90, 11, 3.6); ground_ring(fx, 95, 60, 8, 2.2)
            for _ in range(120):
                fx.add((fx.r.uniform(-60, 60), 4, fx.r.uniform(-70, 40)), (fx.r.uniform(-140, 140), fx.r.uniform(90, 300), fx.r.uniform(-140, 140)), 1.2, fx.r.uniform(3, 7), 'spark')
            for _ in range(30):
                fx.add((fx.r.uniform(-90, 90), 8, fx.r.uniform(-90, 70)), (fx.r.uniform(-40, 40), 30, fx.r.uniform(-40, 40)), 1.4, 16, 'smoke')
    shake = math.sin(t * 60) * 5 * max(0, 1 - (t - 1.75) * 3) if t >= 1.75 else 0
    return (0, y - 14 * after + shake, z), emit

def tailsmash(t, fx, P):
    wind = K(t, (0, 0), (.8, 1), (1.05, 0))
    whip = K(t, (.8, 0), (1.3, 1), (2.1, 1), (2.8, 0))
    yaw = -30 * wind + 165 * whip - 0 * t
    yaw = K(t, (0, 0), (.8, -28), (1.35, 168), (2.1, 172), (3.0, 0))
    wings(P, 28 + 20 * wind + 10 * whip, -18, fold=.45)
    neck(P, [3, 2, 0, -4], side=18 * wind - 16 * whip, head=-2, jaw=20 * whip)
    tail(P, up=-7 * wind, wave=2, t=t, curl=8 * wind - 10 * K(t, (.8, 0), (1.15, 1), (1.6, 0)))
    legs(P, crouch=.6 * max(wind, whip * .5))
    def emit(o):
        if .9 < t < 1.55:
            R, T = o['club']
            for _ in range(45):
                fx.add(T + R @ np.array((fx.r.uniform(-12, 12), fx.r.uniform(-12, 12), fx.r.uniform(0, 26))), (fx.r.uniform(-20, 20), fx.r.uniform(0, 40), fx.r.uniform(-20, 20)), fx.r.uniform(.3, .65), fx.r.uniform(6, 12))
        if 1.3 < t < 1.37: ground_ring(fx, 110, 110, 11, 1.6)
    return (0, -5 * wind, 0), emit, yaw

MOVES = [('1  Angaar Aura (khada)', idle, 2.8), ('2  Udaan', fly, 2.6), ('3  Dahaad', roar, 3.0),
         ('4  Inferno Breath', breath, 3.2), ('5  Meteor Slam', meteor, 3.3), ('6  Tail Smash', tailsmash, 3.0)]
MOVES = [('1  Ember Aura', idle, 2.8), ('2  Flight', fly, 2.6), ('3  War Roar', roar, 3.0),
         ('4  Inferno Breath', breath, 3.2), ('5  Meteor Slam', meteor, 3.3), ('6  Tail Smash', tailsmash, 3.0)]
EYE, TGT, FOV = (-460, 150, -345), (0, 90, -35), 36
FPS = 15
font = ImageFont.load_default(34)

def frame(name, fn, t, fx, dt, W=960, H=720, ss=1):
    P = {}
    res = fn(t, fx, P)
    move, emit = res[0], res[1]
    yaw = res[2] if len(res) > 2 else 0
    quads, origin = model(P, move, yaw)
    aura(fx, origin, 4 if fn is not idle else 12)
    if emit: emit(origin)
    fx.step(dt)
    im = engine.render(quads, EYE, TGT, FOV, W, H, ss=ss, parts=fx.draw())
    ImageDraw.Draw(im).text((24, H - 58), name, font=font, fill=(255, 206, 150))
    return im

if __name__ == '__main__':
    import os
    if sys.argv[1] == 'test':
        sheet = []
        for (name, fn, dur), at in zip(MOVES, (1.0, .4, 1.6, 1.9, 1.95, 1.2)):
            fx = Parts()
            for i in range(int(at * FPS) + 1):
                P = {}; res = fn(i / FPS, fx, P)
                q, o = model(P, res[0], res[2] if len(res) > 2 else 0)
                aura(fx, o, 3)
                if res[1]: res[1](o)
                fx.step(1 / FPS)
            sheet.append(engine.render(q, EYE, TGT, FOV, 640, 480, ss=1, parts=fx.draw()))
        out = Image.new('RGB', (1280, 1440))
        for i, im in enumerate(sheet): out.paste(im, ((i % 2) * 640, (i // 2) * 480))
        out.save('test.png')
    elif sys.argv[1] == 'idle':
        fx = Parts(); name, fn, dur = MOVES[0]
        for i in range(-12, int(dur * FPS)):
            im = frame(name, fn, i / FPS, fx, 1 / FPS)
            if i >= 0: im.save(f'fr/{i:04d}.png')
    else:
        os.makedirs('fr', exist_ok=True); n = 0
        for name, fn, dur in MOVES:
            fx = Parts()
            for i in range(int(dur * FPS)):
                frame(name, fn, i / FPS, fx, 1 / FPS).save(f'fr/{n:04d}.png'); n += 1
