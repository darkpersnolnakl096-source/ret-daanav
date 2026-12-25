"""Draws a model in a given animation pose (same transforms as the game).
python3 tools/preview.py model anim out.png [times] [yaw] [pitch]"""
import json, math, sys, os
import numpy as np
from PIL import Image, ImageDraw
here = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(here, '..', 'src/main/resources/assets/retdaanav/')

def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])

def quads(d, tex, anim, t):
    rot = [list(p['rot']) for p in d['parts']]; off = [list(p['pivot']) for p in d['parts']]
    a = next(a for a in d['anims'] if a['name'] == anim)
    for tracks, target in ((a['tracks'], rot), (a.get('moves', []), off)):
        for tr in tracks:
            k = tr['keys']; at = t * (len(k) - 1); i = min(len(k) - 2, int(at)); f = at - i
            for c in range(3):
                target[tr['part']][c] += k[i][c] + (k[i + 1][c] - k[i][c]) * f
    M, out = [], []
    for n, p in enumerate(d['parts']):
        R = rz(rot[n][2]) @ ry(rot[n][1]) @ rx(rot[n][0]); T = np.array(off[n], float)
        if p['parent'] >= 0:
            PR, PT = M[p['parent']]; R, T = PR @ R, PR @ T + PT
        M.append((R, T))
        for u, v, x, y, z, w, h, l in p['boxes']:
            C = [np.array([x + w * i, y + h * j, z + l * k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
            C = [R @ c + T for c in C]
            col = tex[min(tex.shape[0] - 1, v + int(l) + int(h) // 2), min(tex.shape[1] - 1, u + int(l) + int(w) // 2)][:3]
            for face in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                out.append(([C[i] for i in face], col))
    return out

def draw(model, anim, times, yaw, pitch, size=420):
    d = json.load(open(f'{RES}rd_models/{model}.json'))
    tex = np.array(Image.open(f'{RES}textures/entity/{model}.png').convert('RGBA'))
    V = rx(math.radians(pitch)) @ ry(math.radians(yaw))
    frames = [[(np.array([V @ p for p in q]), c) for q, c in quads(d, tex, anim, t)] for t in times]
    pts = np.concatenate([q for f in frames for q, _ in f])
    lo, hi = pts.min(0), pts.max(0); s = (size - 16) / max(hi[0] - lo[0], hi[1] - lo[1])
    sheet = Image.new('RGB', (size * len(times), size), (140, 180, 225))
    for n, f in enumerate(frames):
        im = Image.new('RGB', (size, size), (140, 180, 225)); g = ImageDraw.Draw(im)
        for q, c in sorted(f, key=lambda qc: -qc[0][:, 2].mean()):
            nrm = np.cross(q[1] - q[0], q[2] - q[0]); ln = np.linalg.norm(nrm)
            light = .55 + .45 * abs(nrm[1] / ln) if ln else 1
            g.polygon([((p[0] - (lo[0] + hi[0]) / 2) * s + size / 2, (p[1] - (lo[1] + hi[1]) / 2) * s + size / 2) for p in q],
                      fill=tuple(int(v * light) for v in c))
        g.text((4, 4), f'{anim} {times[n]:.2f}', fill=(0, 0, 0))
        sheet.paste(im, (n * size, 0))
    return sheet

if __name__ == '__main__':
    a = sys.argv
    draw(a[1], a[2], [float(v) for v in (a[4] if len(a) > 4 else '0,0.25,0.5,0.75').split(',')],
         float(a[5]) if len(a) > 5 else 60, float(a[6]) if len(a) > 6 else 15).save(a[3])
