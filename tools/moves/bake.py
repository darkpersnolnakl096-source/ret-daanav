"""Turns the approved preview moves into the mod's model files.
Run after tools/convert.py and tools/animate.py (animate.py starts every model's animations afresh).

The previews work in Blockbench space; the game's model space has x and y flipped, so an added rotation
(x, y, z) degrees becomes (-x, -y, z) and a shift (x, y, z) pixels becomes (-x, -y, z)."""
import json, math, os, sys
import numpy as np
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here)
import kingm, king, engine          # first: the king paints its texture while it is imported
KTEX, KEMI, KH = engine.tex.copy(), engine.emi.copy(), engine.shelf[1] + engine.shelf[2]
import dragon, small, levi

RES = os.path.join(here, '../../src/main/resources/assets/retdaanav/')
MODELS, TEX = RES + 'rd_models/', RES + 'textures/entity/'
sin, cos, pi = math.sin, math.cos, math.pi
K = dragon.K

def load(name):
    return json.load(open(MODELS + name + '.json'))

def save(name, data):
    json.dump(data, open(MODELS + name + '.json', 'w'), separators=(',', ':'))
    print(f'{name:18s}', ' '.join(a['name'] for a in data['anims']))

def bake(data, name, length, fn, loop=False):
    """fn(seconds) -> (rotations by part name, shift of the whole model or None, yaw, pitch)"""
    index = {p['name']: i for i, p in enumerate(data['parts'])}
    roots = [p['name'] for p in data['parts'] if p['parent'] < 0]
    n = max(2, round(length * 20))
    rot, mov = [], []
    for i in range(n + 1):
        pose, shift, yaw, pitch = fn(length * i / n)
        r = {k: (-math.radians(v[0]), -math.radians(v[1]), math.radians(v[2])) for k, v in pose.items() if k in index}
        for root in roots:
            a = r.get(root, (0, 0, 0))
            r[root] = (a[0] - math.radians(pitch), a[1] - math.radians(yaw), a[2])
        rot.append(r)
        s = (0, 0, 0) if shift is None else (-shift[0], -shift[1], shift[2])
        mov.append({root: s for root in roots})
    def tracks(frames, digits):
        out = []
        for key in sorted(set().union(*frames), key=index.get):
            keys = [f.get(key, (0, 0, 0)) for f in frames]
            if any(abs(c) > 1e-3 for k in keys for c in k):
                out.append(dict(part=index[key], keys=[[round(float(c), digits) for c in k] for k in keys]))
        return out
    data['anims'] = [a for a in data['anims'] if a['name'] != name]
    data['anims'].append(dict(name=name, length=length, loop=loop, tracks=tracks(rot, 4), moves=tracks(mov, 2)))

class NoFx:
    def __getattr__(s, name):
        return lambda *a, **k: None

# ------------------------------------------------------------------ dragon
def dragon_moves():
    data = load('ajgar_dragon')
    def ember(t):                                   # the preview's idle, with whole cycles so that it loops
        P, w = {}, 2 * pi * t / 5.712
        b = sin(2 * w)
        dragon.wings(P, 30 + 4 * b, -24, fold=.42)
        dragon.neck(P, [4 + 2 * b, 2, -1, -3], side=7 * sin(w), head=-2, jaw=4 + 3 * max(0, b))
        dragon.tail(P, wave=9, t=w, speed=2); dragon.legs(P)
        return P, (0, 1.5 * b, 0), 0, 0
    def flight(t):
        P, w = {}, 2 * pi * t / 1.3
        dragon.wings(P, 6 + 42 * sin(w), 34 * sin(w - 1.1))
        dragon.neck(P, [-14, 2, 8, 10], head=-8 + 4 * sin(w - .5), wave=3, t=w / 5)
        dragon.tail(P, up=-1, wave=7, t=w, speed=1); dragon.legs(P, tuck=1)
        return P, (0, -10 * sin(w - .2), 0), 0, 0
    def once(fn, shift):
        def f(t):
            P = {}
            res = fn(t, None, P)
            yaw = res[2] if len(res) > 2 else 0
            return P, shift(t, res[0]), yaw, 0
        return f
    def meteor_shift(t, move):                      # the game does the rise and the plunge itself
        return (0, -14 * K(t, (1.75, 0), (1.9, 1), (2.7, 1), (3.3, 0)), 0)
    bake(data, 'sit', 5.712, ember, True)
    bake(data, 'fly', 1.3, flight, True)
    bake(data, 'roar', 3.0, once(dragon.roar, lambda t, m: m))
    bake(data, 'display', 3.2, once(dragon.roar, lambda t, m: m))
    bake(data, 'breathe', 3.2, once(dragon.breath, lambda t, m: (0, m[1], 0)))
    bake(data, 'meteor', 3.3, once(dragon.meteor, meteor_shift))
    bake(data, 'smash', 3.0, once(dragon.tailsmash, lambda t, m: m))
    save('ajgar_dragon', data)

# ------------------------------------------------------------------ the small ones
def small_moves():
    def fit(m):
        return small.fit(m)[1]
    def of(fn, r, t0=0.0, shift=True, still=False):
        def f(t):
            P, off, pitch, _ = fn(t0 + (0 if still else t), r)
            return P, off if shift else None, 0, pitch
        return f

    V, r = load('giddh'), fit(small.V)
    def vfly(t):
        P, w = {}, 2 * pi * 2 * t / 2.513
        small.vwings(P, 8 + 30 * sin(w), 26 * sin(w - 1.1))
        P['neck'] = (-8, 14 * sin(w / 2), 0); P['head'] = (-10, 18 * sin(w / 2 - .5), 0); P['tail'] = (6 * sin(w), 0, 0)
        return P, (0, -.07 * r * sin(w), 0), 0, 0
    def vswoop(t):
        P, _, pitch, _ = small.v_dive(1.4, r)
        w = 2 * pi * t / .5
        P['wingtip1'] = (0, 0, P['wingtip1'][2] + 6 * sin(w)); P['wingtip-1'] = (0, 0, P['wingtip-1'][2] - 6 * sin(w))
        return P, None, 0, pitch * .4                # the body already points where it is flying
    bake(V, 'fly', 2.513, vfly, True)
    bake(V, 'swoop', .5, vswoop, True)
    bake(V, 'screech', .9, of(small.v_dive, r, shift=False))
    bake(V, 'strike', 1.0, of(small.v_dive, r, t0=1.6, shift=False))
    save('giddh', V)

    S, r = load('shark'), fit(small.SH)
    def stalk(t):
        P = {}; small.sharkpose(P, t, 3, 9, jaw=4)
        return P, (0, .05 * r * sin(3 * t), 0), 0, 0
    def charge(t):
        P = {}; small.sharkpose(P, 2 * pi * t / .4, 1, 20, jaw=22, head=8)
        return P, None, 0, 0
    bake(S, 'stalk', 2 * pi / 3, stalk, True)
    bake(S, 'charge', .4, charge, True)
    bake(S, 'bite', 1.6, of(small.s_frenzy, r, t0=.9, shift=False))
    save('shark', S)

    W, r = load('whale'), fit(small.WH)
    bake(W, 'sing', 3.1, of(small.w_song, r))
    bake(W, 'breach', 3.0, of(small.w_breach, r, shift=False))
    save('whale', W)

    O, r = load('octopus'), fit(small.OC)
    def drift(t):
        P = {}; w = 2 * pi * t / 2.417
        small.arms(P, t, lambda a, i: small.radial(a, i, 8 * sin(w - i * .8 + a * .8))); P['head'] = (4 * sin(w), 0, 0)
        return P, (0, .06 * r * sin(w), 0), 0, 0
    bake(O, 'swim', 2.417, drift, True)
    bake(O, 'flare', 2.9, of(small.o_ink, r))
    save('octopus', O)

    for n in ('narangi', 'neeli', 'pari', 'gubbara', 'lalten'):
        F = load(n + '_machhli')
        def fish(length, amp, fins):
            def f(t):
                w = 2 * pi * t / length
                return ({'tail': (0, 22 * amp * sin(w), 0), 'tailfin': (0, 26 * amp * sin(w - 1), 0), 'body': (0, -7 * amp * sin(w + .5), 0),
                         'fin-1': (0, 0, -20 * fins * sin(w)), 'fin1': (0, 0, 20 * fins * sin(w))}, None, 0, 0)
            return f
        bake(F, 'swim', .571, fish(.571, 1, 1), True)
        bake(F, 'dart', .286, fish(.286, 1.5, .4), True)
        save(n + '_machhli', F)

# ------------------------------------------------------------------ the Hollow King
def king_model():
    parts, index = [], {}
    used = (KH + 63) // 64 * 64
    def go(b, parent):
        if b.name == 'player_scale':
            return
        P = np.array(b.pivot, float)
        d = P - (np.array(parent.pivot, float) if parent else 0)
        pivot = (-d[0], (24 - d[1]) if parent is None else -d[1], d[2])
        boxes = []
        for c in b.cubes:
            x, y, z = c['fr']; w, h, l = c['size']; u, v = c['uv']
            boxes.append([u, v, round(float(-(x - P[0] + w)), 3), round(float(-(y - P[1] + h)), 3), round(float(z - P[2]), 3), w, h, l])
        index[b.name] = len(parts)
        parts.append(dict(name=b.name, parent=index[parent.name] if parent else -1, pivot=[round(float(v), 3) for v in pivot],
                          rot=[round(-math.radians(b.rot[0]), 5), round(-math.radians(b.rot[1]), 5), round(math.radians(b.rot[2]), 5)], boxes=boxes))
        for k in b.kids:
            go(k, b)
    kingm.setup({})
    go(king.root, None)
    Image.fromarray(KTEX[:used]).save(TEX + 'hollow_king.png')
    glow = KTEX[:used].copy()
    glow[..., 3] = (np.clip(KEMI[:used], 0, 1) * glow[..., 3]).astype(np.uint8)
    glow[glow[..., 3] == 0] = 0
    Image.fromarray(glow).save(TEX + 'hollow_king_glow.png')
    return dict(tw=1024, th=used, parts=parts, anims=[])

def king_moves():
    data = king_model()
    base, writhe, tail = kingm.base, kingm.writhe, kingm.tailwave
    def once(fn):
        def f(t):
            A, move, yaw, _ = fn(t, NoFx())
            A = dict(A); A.pop('halo', None)        # the halo is spun by the game, without a seam
            return A, move, yaw, 0
        return f
    def idle(t):
        A, w = {}, 2 * pi * t / 6.283
        b = sin(2 * w)
        kingm.add(A, 'chest', x=2.2 * b); kingm.add(A, 'head', x=-2 * b, y=6 * sin(w))
        writhe(A, w, 1.0, 3); tail(A, w, speed=2)
        kingm.wings(A, 4 * b, 3 * b); kingm.arm(A, -1, x=3 * b); kingm.arm(A, 1, x=-2 * b)
        return A, (0, 1.5 * b, 0), 0, 0
    def flight(t):
        A, w = {}, 2 * pi * t / 1.2
        writhe(A, w, .7, 1); tail(A, w, speed=1)
        kingm.wings(A, -4 + 27 * sin(w), 16 * sin(w - 1.2))
        kingm.add(A, 'waist', x=-9)
        for sx in (-1, 1):
            kingm.add(A, f'leg{sx}', x=-18); kingm.add(A, f'shin{sx}', x=-16); kingm.add(A, f'ankle{sx}', x=-20)
        for i in (0, 1, 2):
            kingm.add(A, f'tail{i}', x=-7)
        return A, (0, -11 * sin(w - .2), 0), 0, 0
    bake(data, 'idle', 6.283, idle, True)
    bake(data, 'fly', 1.2, flight, True)
    bake(data, 'trident', 3.5, once(kingm.trident))
    bake(data, 'cannon', 3.4, once(kingm.cannon))
    bake(data, 'kraken', 2.9, once(kingm.kraken))
    bake(data, 'nova', 4.0, once(kingm.nova))
    save('hollow_king', data)

def glow_maps():
    for name, m in (('ajgar_dragon', None), ('leviathan', levi.M), ('giddh', small.V), ('shark', small.SH), ('whale', small.WH),
                    ('octopus', small.OC), *((n + '_machhli', f) for n, f in small.FI.items())):
        tex = np.array(Image.open(TEX + name + '.png').convert('RGBA'))
        r, g, b = [tex[..., i].astype(int) for i in range(3)]
        if m is None:
            on = (r > 215) & (g > 60) & (g < 160) & (b < 70) & (tex[..., 3] > 0)
        else:
            on = m.emi > 0
        out = tex.copy(); out[~on] = 0
        Image.fromarray(out).save(TEX + name + '_glow.png')
        print(name, 'glowing pixels', int(on.sum()))

if __name__ == '__main__':
    dragon_moves(); small_moves(); king_moves(); glow_maps()
