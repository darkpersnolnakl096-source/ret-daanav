import json, math, random, os, sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
import engine
from engine import Rm, faces_uv
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../src/main/resources/assets/retdaanav/')
FPS = 15
font = ImageFont.load_default(34)

def smooth(t):
    t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def K(t, *keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b: return va + (vb - va) * smooth((t - a) / (b - a))
    return keys[-1][1]

class Model:
    def __init__(s, name, glow):
        s.d = json.load(open(RES + f'rd_models/{name}.json'))
        s.tex = np.array(Image.open(RES + f'textures/entity/{name}.png').convert('RGBA'))
        r, g, b = [s.tex[..., i].astype(int) for i in range(3)]
        s.emi = (glow(r, g, b) & (s.tex[..., 3] > 0)).astype(np.float32)
    def use(s):
        engine.tex, engine.emi = s.tex, s.emi
    def pose(s, pose, move=(0, 0, 0), yaw=0.0, pitch=0.0, scale=1.0):
        M, quads, origin = [], [], {}
        for p in s.d['parts']:
            base = [-math.degrees(p['rot'][0]), -math.degrees(p['rot'][1]), math.degrees(p['rot'][2])]
            add = pose.get(p['name'], (0, 0, 0))
            R = Rm([base[k] + add[k] for k in range(3)])
            px, py, pz = p['pivot']
            off = np.array((-px, (24 - py) if p['parent'] < 0 else -py, pz), float)
            if p['parent'] < 0:
                R = Rm((0, yaw, 0)) @ Rm((pitch, 0, 0)) @ R; T = off + np.array(move, float)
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
                    quads.append((np.array([R @ np.array(q, float) + T for q in pts]) * scale,
                                  np.array([(ux, uy), (ux + fw, uy), (ux + fw, uy + fh), (ux, uy + fh)], float)))
        return quads, origin
    def point(s, origin, part, local=(0, 0, 0)):
        R, T = origin[part]; return T + R @ np.array(local, float)

class Parts:
    def __init__(s, seed=3): s.p = []; s.r = random.Random(seed)
    def add(s, pos, vel, life, size, ramp, grav=0.0, drag=.94, alpha=.8, grow=0.0):
        s.p.append([np.array(pos, float), np.array(vel, float), 0, life, size, ramp, grav, drag, alpha, grow])
    def step(s, dt):
        keep = []
        for q in s.p:
            q[2] += dt
            if q[2] >= q[3]: continue
            q[0] += q[1] * dt; q[1] *= q[7]; q[1][1] += q[6] * dt
            keep.append(q)
        s.p = keep
    def draw(s):
        out = []
        for pos, vel, age, life, size, ramp, grav, drag, alpha, grow in s.p:
            f = age / life; at = f * (len(ramp) - 1); i = min(int(at), len(ramp) - 2); k = at - i
            c = tuple(ramp[i][j] + (ramp[i + 1][j] - ramp[i][j]) * k for j in range(3))
            out.append((pos, size * (1 + grow * f), c, alpha * (1 - f * f)))
        return out
    def v(s, m):
        return np.array((s.r.uniform(-m, m), s.r.uniform(-m, m), s.r.uniform(-m, m)))
    def arc(s, a, b, ramp, size=5, jit=14, n=None, life=.07):
        """a jagged lightning stroke from a to b"""
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a); n = n or max(3, int(L / 30))
        pts = [a] + [a + (b - a) * (i / n) + s.v(jit) for i in range(1, n)] + [b]
        for p, q in zip(pts, pts[1:]):
            m = max(2, int(np.linalg.norm(q - p) / (size * .8)))
            for j in range(m):
                s.add(p + (q - p) * (j / m), (0, 0, 0), life, size, ramp, alpha=.95)
    def ring(s, c, rad, n, ramp, size, speed=80, up=20, life=.6):
        for i in range(n):
            a = 2 * math.pi * i / n + s.r.random() * .15
            d = np.array((math.cos(a), 0, math.sin(a)))
            s.add(np.array(c, float) + d * rad, d * speed + (0, s.r.uniform(0, up), 0), life * s.r.uniform(.7, 1.3), size * s.r.uniform(.7, 1.3), ramp)

def video(out, moves, render, warm=0.6):
    """moves: (label, fn, seconds); render(fn, t, fx, dt) -> (quads, camera dict)"""
    d = out + '_fr'; os.makedirs(d, exist_ok=True); n = 0
    sheet = []
    for name, fn, dur in moves:
        fx = Parts()
        for i in range(int(dur * FPS)):
            quads, cam = render(fn, i / FPS, fx, 1 / FPS)
            fx.step(1 / FPS)
            im = engine.render(quads, W=960, H=720, ss=1, parts=fx.draw(), **cam)
            ImageDraw.Draw(im).text((24, 720 - 58), name, font=font, fill=(235, 235, 255))
            im.save(f'{d}/{n:04d}.png'); n += 1
            if i in (int(dur * FPS * .35), int(dur * FPS * .7)): sheet.append(im.resize((480, 360)))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', d + '/%04d.png', '-c:v', 'libx264', '-crf', '22', '-pix_fmt', 'yuv420p', out + '.mp4'], check=True)
    g = Image.new('RGB', (1920, 360 * ((len(sheet) + 3) // 4)))
    for i, im in enumerate(sheet): g.paste(im, ((i % 4) * 480, (i // 4) * 360))
    g.save(out + '_sheet.png'); print('frames', n)
