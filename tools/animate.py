"""Writes all animations into the converted models (run after convert.py).
Angles are degrees added to the rest pose, in the game's model space:
  forward pointing bones (neck, head, jaw): +x tips down.   backward bones (tail): +x tips up.
  legs: -x swings forward.   wings: see wing().   '@part' moves a part, in pixels (+y is down)."""
import json, math, os, glob
here = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(here, '..', 'src/main/resources/assets/retdaanav/rd_models/')
sin, cos, pi = math.sin, math.cos, math.pi
TAU = 2 * pi

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def ramp(t, a, b):
    return smooth((t - a) / (b - a))

def pulse(t, a, b, c, d):
    """0 up to a, rises to 1 at b, holds to c, falls to 0 at d."""
    return ramp(t, a, b) * (1 - ramp(t, c, d))

def mix(p, q, k):
    out = {}
    for key in set(p) | set(q):
        a, b = p.get(key, (0, 0, 0)), q.get(key, (0, 0, 0))
        out[key] = tuple(a[i] + (b[i] - a[i]) * k for i in range(3))
    return out

def add(*poses):
    out = {}
    for p in poses:
        for k, v in p.items():
            a = out.get(k, (0, 0, 0))
            out[k] = (a[0] + v[0], a[1] + v[1], a[2] + v[2])
    return out

class Model:
    def __init__(self, name):
        self.path = RES + name + '.json'
        self.data = json.load(open(self.path))
        self.data['anims'] = []
        self.parts = self.data['parts']
        self.index = {p['name']: i for i, p in enumerate(self.parts)}

    def rest(self, name):
        return [math.degrees(v) for v in self.parts[self.index[name]]['rot']]

    def anim(self, name, length, fn, loop=True, rate=12):
        n = max(8, int(length * rate))
        frames = [fn(i / n) for i in range(n + 1)]
        tracks, moves = [], []
        for key in sorted(set().union(*frames)):
            keys = [f.get(key, (0, 0, 0)) for f in frames]
            if all(abs(c) < 1e-3 for k in keys for c in k):
                continue
            if key.startswith('@'):
                moves.append(dict(part=self.index[key[1:]], keys=[[round(c, 3) for c in k] for k in keys]))
            else:
                tracks.append(dict(part=self.index[key], keys=[[round(math.radians(c), 4) for c in k] for k in keys]))
        self.data['anims'].append(dict(name=name, length=length, loop=loop, tracks=tracks, moves=moves))

    def save(self):
        json.dump(self.data, open(self.path, 'w'), separators=(',', ':'))
        print(f"{os.path.basename(self.path)[:-5]:18s}", ' '.join(a['name'] for a in self.data['anims']))

# ------------------------------------------------------------------ dragon
def dragon():
    m = Model('ajgar_dragon')
    necks = ['neck0', 'neck1', 'neck2', 'neck3']
    tails = [f'tail{i}' for i in range(7)]

    def wing(lift, sweep=0.0, tip_lift=0.0, tip_sweep=0.0):
        p = {}
        for s, n in ((1, '-1'), (-1, '1')):
            p['wing' + n] = (0, -s * sweep, -s * lift)
            p['wingtip' + n] = (0, -s * tip_sweep, -s * tip_lift)
        return p

    def neck(x, y=0.0, head=0.0, head_y=0.0, jaw=0.0):
        p = {n: (x, y, 0) for n in necks}
        p['head'] = (head, head_y, 0)
        p['jaw'] = (jaw, 0, 0)
        return p

    def tail(x, y, phase=0.0, wave=0.0, up=0.0):
        return {n: (x + up * sin(phase - i * .6), y + wave * sin(phase - i * .7), 0) for i, n in enumerate(tails)}

    def legs(front, front_low, back, back_low):
        p = {}
        for n in ('-1', '1'):
            p['front' + n] = (front, 0, 0); p['frontlow' + n] = (front_low, 0, 0)
            p['back' + n] = (back, 0, 0); p['backlow' + n] = (back_low, 0, 0)
        return p

    folded = wing(12, 62, -4, 96)
    tucked = legs(55, 30, 62, 10)

    def sleep(t):
        b = sin(TAU * t)
        p = add(wing(2 + 2 * b, 66, -10, 104), legs(-80, 4, -84, 140),
                {'neck0': (27, 26, 0), 'neck1': (15, 30, 0), 'neck2': (0, 32, 0), 'neck3': (-14, 30, 0),
                 'head': (-20 + b, 22, 0), 'jaw': (-18, 0, 0)},
                tail(3.2, -19))
        p['@body'] = (0, 6 - .8 * b, 0)
        p['body'] = (0, 0, 3)
        return p

    def sit_base(t, look=0.0):
        a = TAU * t
        p = add(folded, neck(-4, look * .25, -2 + 2 * sin(a), look * .5, -12), tail(-2, -9, a, 3))
        p['@body'] = (0, .5 * sin(a), 0)
        return p

    def look(t):
        turn = 70 * sin(TAU * t) * pulse(t, 0, .15, .85, 1)
        return add(sit_base(t, turn), neck(-6 * pulse(t, .1, .3, .7, .9)))

    def preen(t):
        k = pulse(t, 0, .2, .8, 1)
        nib = 9 * sin(TAU * t * 9) * k
        return add(sit_base(t), mix({}, add(neck(9, 38, 25 + nib, 30, 6 + nib), wing(22, -22, 4, -34)), k))

    def yawn(t):
        k = pulse(t, 0, .35, .7, 1)
        return add(sit_base(t), neck(-9 * k, 0, -18 * k, 6 * sin(TAU * t * 3) * k, 40 * k), wing(14 * k, -8 * k))

    def stretch(t):
        k = pulse(t, 0, .3, .7, 1)
        p = mix(sit_base(t), add(wing(42 + 5 * sin(TAU * t * 4), -4, 24, 2), neck(9, 0, -10, 0, 8), tail(2, 0),
                                 legs(-30, 20, 18, -10)), k)
        return p

    def fly(t):
        a = TAU * t
        up = sin(a)
        p = add(wing(8 + 36 * up, 4 * cos(a), 30 * sin(a - 1.1), 8 * max(0, -cos(a))), neck(5, 0, -6, 0, -14),
                tail(0, 0, a, 4, 4), tucked)
        p['@body'] = (0, 4 * sin(a + 1.6), 0)
        return p

    def glide(t):
        a = TAU * t
        p = add(wing(9 + 3 * sin(a), 0, 5 + 7 * sin(a * 2 - 1), 0), neck(6, 4 * sin(a), -6, 8 * sin(a), -16),
                tail(0, 0, a, 6, 2), tucked)
        p['body'] = (0, 0, 5 * sin(a))
        p['@body'] = (0, 1.5 * sin(a), 0)
        return p

    def takeoff(t):
        crouch = add(wing(64, -6, 28, 0), legs(-38, 62, -48, 84), neck(16, 0, 6, 0, -12), tail(6, 0))
        crouch['@body'] = (0, 13, 0); crouch['body'] = (9, 0, 0)
        roar = add(wing(72, -10, 34, -6), legs(-20, 38, -26, 48), neck(-11, 0, -26, 0, 42), tail(8, 0))
        roar['body'] = (-24, 0, 0); roar['@body'] = (0, 6, 0)
        if t < .28:
            return mix(sit_base(0), crouch, ramp(t, 0, .24))
        if t < .5:
            p = mix(crouch, roar, ramp(t, .28, .38))
            return add(p, neck(0, 0, 0, 4 * sin(t * 90), 0))
        beat = (t - .5) / .5 * 3 * TAU
        climb = add(wing(14 + 60 * cos(beat), -4, 36 * cos(beat - 1.2), 0), neck(-3, 0, -8, 0, 6), tail(-4, 0, beat, 3, 5),
                    legs(20, 40, 45, 20))
        climb['body'] = (-30, 0, 0); climb['@body'] = (0, -7 * cos(beat), 0)
        return mix(roar, climb, ramp(t, .5, .6))

    def display(t):
        """The great entrance: wings thrown wide against the sky, chest out, claws forward."""
        k = pulse(t, 0, .22, .84, 1)
        q = sin(TAU * t * 5) * k
        pose = add(wing(34 + 3 * q, -16, 26 + 4 * q, -14), neck(-12, 0, -22, 5 * q, 46), legs(-58, 36, -30, 46),
                   tail(-9, 0, TAU * t * 2, 6))
        pose['body'] = (-48, 0, 0)
        return mix(glide(0), pose, k)

    def dive(t):
        a = TAU * t
        p = add(wing(16 + 2 * sin(a * 3), 56, -2, 34), neck(6, 0, -10, 0, -16), tail(1, 0, a * 2, 3), legs(66, 26, 70, 0))
        return p

    def strike(t):
        k = pulse(t, 0, .35, .7, 1)
        bite = pulse(t, .2, .4, .45, .6)
        pose = add(wing(58, -20, 24, -10), legs(-80, 24, -66, 50), neck(8, 0, 6, 0, 48 * bite - 14), tail(-6, 0))
        pose['body'] = (-38, 0, 0)
        return mix(dive(t), pose, k)

    def breathe(t):
        a = TAU * t
        p = add(wing(18 + 40 * sin(a), -8, 26 * sin(a - 1.1), 0), neck(12, 0, 4 + 3 * sin(a * 6), 4 * sin(a * 5), 34),
                legs(10, 30, 30, 30), tail(-5, 0, a, 6))
        p['body'] = (-22, 0, 0); p['@body'] = (0, 4 * cos(a), 0)
        return p

    def gust(t):
        a = TAU * t
        f = sin(a)
        p = add(wing(16 + 52 * f, -26 * cos(a) - 8, 36 * sin(a - 1.0), -18 * cos(a)), neck(-2, 0, 10, 0, 14),
                legs(-44, 30, -20, 40), tail(-7, 0, a, 5))
        p['body'] = (-42, 0, 0); p['@body'] = (0, 6 * cos(a), 0)
        return p

    def roar(t):
        k = pulse(t, 0, .22, .78, 1)
        q = sin(TAU * t * 11) * k
        p = add(sit_base(t), mix({}, add(wing(36, -48, 30, -82), neck(-10, 0, -24, 6 * q, 50 + 3 * q),
                                         legs(-14, 10, 8, -6), tail(5, 0, TAU * t * 3, 8)), k))
        return p

    def wake(t):
        head_up = ramp(t, .1, .45)
        stand = ramp(t, .4, .75)
        neck_keys = ['neck0', 'neck1', 'neck2', 'neck3', 'head', 'jaw']
        s = sleep(0)
        target = sit_base(0)
        out = mix(s, target, stand)
        for n in neck_keys:
            out[n] = mix({n: s.get(n, (0, 0, 0))}, {n: target.get(n, (0, 0, 0))}, head_up)[n]
        shake = sin(TAU * t * 8) * pulse(t, .72, .8, .92, 1)
        return add(out, {'head': (0, 14 * shake, 0), 'neck3': (0, 8 * shake, 0)})

    def land(t):
        brake = add(wing(52 + 22 * sin(TAU * t * 5), -18, 26 * sin(TAU * t * 5 - 1), -6), legs(-52, 16, -40, 24),
                    neck(-4, 0, 4, 0, -10), tail(-6, 0))
        brake['body'] = (-34, 0, 0)
        squat = add(wing(30, 14, 8, 30), legs(-28, 44, -34, 62), neck(4, 0, 0, 0, -12))
        squat['@body'] = (0, 9, 0)
        if t < .5:
            return mix(glide(0), brake, ramp(t, 0, .2))
        if t < .72:
            return mix(brake, squat, ramp(t, .5, .72))
        return mix(squat, sit_base(0), ramp(t, .72, 1))

    for name, length, fn, loop in (
            ('sit', 4.0, sit_base, True), ('fly', 1.6, fly, True), ('glide', 3.0, glide, True), ('sleep', 4.5, sleep, True),
            ('dive', 1.0, dive, True), ('breathe', 1.1, breathe, True), ('gust', 1.0, gust, True),
            ('look', 5.0, look, False), ('preen', 4.0, preen, False), ('yawn', 3.0, yawn, False),
            ('stretch', 3.5, stretch, False), ('takeoff', 4.0, takeoff, False), ('display', 3.2, display, False),
            ('strike', 1.2, strike, False), ('roar', 2.4, roar, False), ('wake', 3.0, wake, False), ('land', 2.6, land, False)):
        m.anim(name, length, fn, loop)
    m.save()

# ------------------------------------------------------------------ vulture
def giddh():
    m = Model('giddh')

    def wing(lift, sweep=0.0, tip_lift=0.0, tip_sweep=0.0):
        p = {}
        for s, n in ((1, '-1'), (-1, '1')):
            p['wing' + n] = (0, -s * sweep, -s * lift)
            p['wingtip' + n] = (0, -s * tip_sweep, -s * tip_lift)
        return p

    legs = lambda x: {'leg-1': (x, 0, 0), 'leg1': (x, 0, 0)}

    def fly(t):
        a = TAU * t
        p = add(wing(6 + 34 * sin(a), 0, 30 * sin(a - 1.1)), legs(62), {'neck': (10, 0, 0), 'head': (-10, 0, 0),
                                                                        'tail': (3 * sin(a), 0, 0)})
        p['@body'] = (0, 2 * sin(a + 1.6), 0)
        return p

    def glide(t):
        a = TAU * t
        p = add(wing(10 + 3 * sin(a), 0, 6 * sin(a * 2)), legs(62), {'neck': (12, 0, 0), 'head': (8 * sin(a), 22 * sin(a), 0)})
        p['body'] = (0, 0, 7 * sin(a))
        return p

    def swoop(t):
        return add(wing(34 + 4 * sin(TAU * t * 4), 38, -6, 30), legs(-55), {'neck': (20, 0, 0), 'head': (-28, 0, 0),
                                                                            'tail': (14, 0, 0)})

    def stand(t, look=0.0):
        a = TAU * t
        p = add(wing(-4, 72, -6, 104), {'neck': (-6 + 2 * sin(a), look * .5, 0), 'head': (4, look * .6, 0),
                                        'body': (-12, 0, 0)})
        return p

    perch = lambda t: stand(t, 45 * sin(TAU * t) )

    def peck(t):
        jab = max(0, sin(TAU * t * 3)) ** 2
        return add(stand(t), {'body': (26, 0, 0), 'neck': (30 + 26 * jab, 8 * sin(TAU * t), 0), 'head': (6 * jab, 0, 0),
                              'tail': (10, 0, 0)}, legs(-18))

    def screech(t):
        k = pulse(t, 0, .2, .75, 1)
        q = sin(TAU * t * 8) * k
        return add(stand(t), mix({}, add(wing(44, -58, 30, -92), {'neck': (-20, 0, 0), 'head': (-24, 8 * q, 0)}), k))

    for name, length, fn, loop in (('fly', 0.9, fly, True), ('glide', 3.0, glide, True), ('swoop', 1.0, swoop, True),
                                   ('perch', 4.0, perch, True), ('peck', 2.0, peck, True), ('screech', 1.6, screech, False)):
        m.anim(name, length, fn, loop)
    m.save()

# ------------------------------------------------------------------ leviathan
def leviathan():
    m = Model('leviathan')
    necks = [f'neck{i}' for i in range(7)]
    body = [f'body{i}' for i in range(20)]
    # undo the coiled sculpt so that it lies straight, then every pose bends it from there
    straight = {n: tuple(-v for v in m.rest(n)) for n in necks + body + ['head']}
    gape = m.rest('jaw')[0]
    fins = lambda flap, sweep=0.0: {f'{n}flip{s}': (0, -int(s) * sweep, -int(s) * flap) for n in ('front', 'mid') for s in ('-1', '1')}
    tongue = lambda a, k=1.0: {'tongue1': (7 * sin(a * 2) * k, 9 * sin(a * 2) * k, 0), 'tongue2': (9 * sin(a * 2 - 1) * k, 14 * sin(a * 2 - 1) * k, 0)}
    jaw = lambda open_: {'jaw': (open_ - gape, 0, 0)}

    def wave(a, amp, grow, step=.52, pitch=2.0):
        p = {n: (pitch * sin(a - i * step), (amp + grow * i) * sin(a - i * step), 0) for i, n in enumerate(body)}
        for i, n in enumerate(necks):      # the head stays steadier than the tail
            p[n] = (pitch * .5 * sin(a + i * step), amp * .55 * sin(a + i * step + .4), 0)
        return p

    def neck_bend(x, y=0.0, n=4):
        return {k: (x, y, 0) for k in necks[:n]}

    def swim(t):
        a = TAU * t
        p = add(straight, wave(a, 5.0, .42), neck_bend(-6), {'head': (20, -6 * sin(a + 4), 0)}, jaw(9 + 5 * sin(a)),
                fins(16 * sin(a)), tongue(a, .6))
        p['chest'] = (0, 0, 4 * sin(a))
        return p

    def prowl(t):
        a = TAU * t
        k = sin(a)
        return add(straight, wave(a, 7.0, .5, .42, 4.0), neck_bend(-4, 8 * sin(a - .5)), {'head': (14, 18 * k, 0)},
                   jaw(6), fins(22 * sin(a)), tongue(a * 2))

    def lunge(t):
        a = TAU * t
        return add(straight, wave(a, 4.0, .5, .7, 1.0), neck_bend(-3), {'head': (-10, 0, 0)}, jaw(58 + 3 * sin(a * 3)),
                   fins(-4, 46), tongue(a * 2, .3))

    def chomp(t):
        open_ = pulse(t, 0, .2, .3, .42) * 62
        shake = sin(TAU * t * 5) * pulse(t, .4, .5, .8, 1)
        return add(straight, wave(TAU * t, 6, .5), neck_bend(0, 9 * shake), {'head': (4 - 14 * pulse(t, 0, .2, .3, .42), 20 * shake, 0)},
                   jaw(open_ + 2), fins(20 * sin(TAU * t)))

    def roar(t):
        k = pulse(t, 0, .25, .78, 1)
        q = sin(TAU * t * 13) * k
        rear = add({n: (x, 0, 0) for n, x in zip(necks, (-24, -20, -14, -8, 4, 12, 14))}, {'head': (8, 5 * q, 0)},
                   fins(34, -22))
        return add(straight, wave(TAU * t * 2, 6, .6), mix(jaw(10), jaw(68 + 3 * q), k), mix({}, rear, k), tongue(TAU * t * 6))

    def sweep(t):
        wind = pulse(t, 0, .3, .38, .55)
        lash = pulse(t, .4, .58, .7, 1)
        bend = 9.5 * wind - 13.0 * lash
        p = {n: (0, bend * (.4 + i / 14), 0) for i, n in enumerate(body)}
        return add(straight, p, neck_bend(-4, -bend * .9), {'head': (14, -bend, 0)}, jaw(26 * lash + 6), fins(26 * lash - 14 * wind))

    def vortex(t):
        a = TAU * t
        coil = {n: (3 * sin(a - i * .6), 17 + 3 * sin(a * 2 - i * .5), 0) for i, n in enumerate(body)}
        return add(straight, coil, neck_bend(-5, -6), {'head': (16, 10 * sin(a), 0)}, jaw(64 + 4 * sin(a * 2)),
                   fins(30 * sin(a * 2)), tongue(a * 3))

    def breach(t):
        a = TAU * t
        arch = 6.5 * sin(pi * min(1, t * 1.15)) - 3.0
        p = {n: (-arch * (.5 + i / 20), 8 * sin(a * 2 - i * .5), 0) for i, n in enumerate(body)}
        open_ = 66 * pulse(t, 0, .25, .55, .66) + 4
        return add(straight, p, {n: (arch * .7, 0, 0) for n in necks}, {'head': (6 - 18 * pulse(t, 0, .25, .55, .66), 0, 0)},
                   jaw(open_), fins(40 * sin(pi * t), -26 * sin(pi * t)))

    for name, length, fn, loop in (('swim', 3.2, swim, True), ('prowl', 6.0, prowl, True), ('lunge', 0.9, lunge, True),
                                   ('vortex', 1.6, vortex, True), ('chomp', 1.2, chomp, False), ('roar', 3.4, roar, False),
                                   ('sweep', 1.8, sweep, False), ('breach', 3.0, breach, False)):
        m.anim(name, length, fn, loop)
    m.save()

# ------------------------------------------------------------------ shark
def shark():
    m = Model('shark')
    tails = ['tail1', 'tail2', 'tail3']
    gape = m.rest('jaw')[0]
    jaw = lambda o: {'jaw': (o - gape, 0, 0)}

    def beat(a, amp):
        p = {n: (0, amp * (i + 1) * .6 * sin(a - i * .8), 0) for i, n in enumerate(tails)}
        p['head'] = (0, -amp * .45 * sin(a + .7), 0)
        return p

    swim = lambda t: add(beat(TAU * t, 10), jaw(8), {'body': (0, 3 * sin(TAU * t + 1), 0)})

    def stalk(t):       # slow circling, body curved towards the prey, mouth half open
        a = TAU * t
        return add(beat(a, 7), jaw(16 + 8 * sin(a * 2)), {'head': (0, 14, 0), 'tail1': (0, 7, 0), 'tail2': (0, 9, 0),
                                                          'body': (0, 0, 12)})

    charge = lambda t: add(beat(TAU * t, 17), jaw(52), {'head': (-12, 0, 0), 'dorsal': (8, 0, 0)})

    def bite(t):
        k = pulse(t, 0, .1, .8, 1)
        shake = sin(TAU * t * 5) * k
        snap = 56 * pulse(t, 0, .12, .18, .3) + 14 * k * abs(sin(TAU * t * 5))
        return add(beat(TAU * t * 3, 14), jaw(snap), {'head': (0, 30 * shake, 0), 'body': (0, -10 * shake, 14 * shake)})

    def leap(t):
        arch = 26 * sin(pi * t)
        return add(beat(TAU * t * 3, 12), jaw(54 * pulse(t, 0, .2, .6, .75)), {n: (-arch + 8, 0, 0) for n in tails},
                   {'head': (-arch * .5, 0, 0), 'body': (0, 0, 40 * sin(pi * t))})

    for name, length, fn, loop in (('swim', 1.3, swim, True), ('stalk', 2.6, stalk, True), ('charge', 0.6, charge, True),
                                   ('bite', 1.2, bite, False), ('leap', 1.8, leap, False)):
        m.anim(name, length, fn, loop, 20)
    m.save()

# ------------------------------------------------------------------ whale
def whale():
    m = Model('whale')
    tails = ['tail0', 'tail1', 'tail2', 'tail3', 'fluke']
    flips = lambda f, s=0.0: {f'flip{n}': (0, -int(n) * s, -int(n) * f) for n in ('-1', '1')}

    def beat(a, amp):
        return add({n: (amp * (.4 + i * .22) * sin(a - i * .7), 0, 0) for i, n in enumerate(tails)},
                   {'head': (-amp * .3 * sin(a + .8), 0, 0)}, flips(14 * sin(a - 1)))

    swim = lambda t: beat(TAU * t, 9)

    def rest(t):
        a = TAU * t
        return add(beat(a, 3), flips(10 + 8 * sin(a)), {'body': (0, 0, 9 * sin(a)), 'jaw': (3 + 3 * sin(a), 0, 0)})

    def sing(t):
        a = TAU * t
        return add(beat(a, 4), flips(22 + 6 * sin(a * 2)), {'jaw': (17 + 7 * sin(a * 3), 0, 0), 'head': (-10, 0, 0),
                                                            'body': (-12, 0, 20 * sin(a))})

    def spout(t):
        k = pulse(t, 0, .25, .75, 1)
        return add(beat(TAU * t * 2, 4), {'head': (-9 * k, 0, 0), 'body': (-8 * k, 0, 0)}, flips(20 * k))

    def fluke(t):       # the tail lifts high before a deep dive
        k = pulse(t, .1, .45, .65, 1)
        p = add(beat(TAU * t, 5), {'body': (20 * k, 0, 0)})
        return add(p, {n: (a * k, 0, 0) for n, a in zip(tails, (14, 16, 18, 16, 14))})

    def breach(t):
        k = sin(pi * t)
        return add({n: (-12 * k, 0, 0) for n in tails}, flips(60 * k, -20 * k), {'body': (0, 0, 150 * ramp(t, .25, .9)),
                                                                                 'jaw': (14 * k, 0, 0)})

    for name, length, fn, loop in (('swim', 4.0, swim, True), ('rest', 6.0, rest, True), ('sing', 6.0, sing, False),
                                   ('spout', 3.0, spout, False), ('fluke', 4.0, fluke, False), ('breach', 3.0, breach, False)):
        m.anim(name, length, fn, loop, 8)
    m.save()

# ------------------------------------------------------------------ octopus
def octopus():
    m = Model('octopus')
    arms = [[f'arm{i}_{j}' for j in range(7)] for i in range(8)]

    def each(fn):
        return {name: fn(i, j) for i, arm in enumerate(arms) for j, name in enumerate(arm)}

    def drift(t):
        a = TAU * t
        p = each(lambda i, j: (7 * sin(a - j * .8 + i * 1.3), 6 * sin(a * 2 - j * .6 + i * 2.1), 0))
        p['head'] = (5 * sin(a), 0, 3 * sin(a + 1))
        p['@root'] = (0, 2 * sin(a), 0)
        return p

    def jet(t):         # arms gather behind and snap shut to shoot forward
        squeeze = pulse(t, 0, .25, .5, 1)
        # rest: arms start low and curl up; gathered: all of them stream downwards
        p = each(lambda i, j: ((-48 - m.rest(arms[i][j])[0]) * squeeze if j == 0 else -m.rest(arms[i][j])[0] * squeeze * .95,
                               -m.rest(arms[i][j])[1] * squeeze * .5, 0))
        p['head'] = (10 * squeeze, 0, 0)
        return p

    def grab(t):
        a = TAU * t
        reach = pulse(t, 0, .3, .7, 1)
        snap = ramp(t, .45, .65)
        p = each(lambda i, j: (reach * (22 if j == 0 else 7 - 26 * snap) + 4 * sin(a * 4 - j), reach * 5 * sin(a * 3 + i), 0))
        p['head'] = (-14 * reach, 0, 0)
        return p

    def flare(t):       # threat: every arm thrown out and lashing
        a = TAU * t
        k = pulse(t, 0, .2, .75, 1)
        p = each(lambda i, j: (k * ((34 if j == 0 else 1) + 17 * sin(a * 4 - j * 1.1 + i)), k * 13 * sin(a * 5 - j + i * 2), 0))
        p['head'] = (-10 * k, 12 * sin(a * 6) * k, 0)
        return p

    for name, length, fn, loop in (('swim', 3.0, drift, True), ('jet', 1.3, jet, True), ('grab', 2.0, grab, False),
                                   ('flare', 2.0, flare, False)):
        m.anim(name, length, fn, loop)
    m.save()

# ------------------------------------------------------------------ small fish
def fish(name):
    m = Model(name)
    fins = lambda f: {f'fin{n}': (0, int(n) * f, 0) for n in ('-1', '1')}

    def beat(a, amp):
        return add({'tail': (0, amp * sin(a), 0), 'tailfin': (0, amp * 1.3 * sin(a - 1), 0), 'body': (0, -amp * .3 * sin(a + .5), 0)},
                   fins(14 * sin(a * .5 + 1)))

    m.anim('swim', 1.0, lambda t: beat(TAU * t * 2, 13), True, 20)
    m.anim('idle', 2.5, lambda t: add(beat(TAU * t, 7), fins(30 * sin(TAU * t * 3)), {'body': (7 * sin(TAU * t), 0, 0)}), True, 14)
    m.anim('dart', 0.4, lambda t: add(beat(TAU * t, 32), fins(-20)), True, 30)
    m.anim('puff', 1.0, lambda t: add(beat(TAU * t, 5), fins(45 * sin(TAU * t * 5))), True, 30)
    m.save()

dragon(); giddh(); leviathan(); shark(); whale(); octopus()
for n in ('narangi', 'neeli', 'pari', 'gubbara', 'lalten'):
    fish(n + '_machhli')
