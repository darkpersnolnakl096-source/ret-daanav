"""box model in Blockbench space (y up, front -z, 16 px = 1 block): painter, bbmodel writer, software renderer"""
import numpy as np, math, json, uuid, base64, io, random
from PIL import Image, ImageDraw, ImageFilter
rng = np.random.default_rng(11)
TW = TH = 1024
tex = np.zeros((TH, TW, 4), np.uint8); emi = np.zeros((TH, TW), np.float32)
shelf = [0, 0, 0]; cache = {}

# hue shifted ramps, dark -> light
RAMP = dict(
 obsid=['0d0a16','171126','231a38','30264c','443866','61558a','8a80ad'],
 armor=['0b0814','150f24','201837','2e244c','423866','625b88','9995b4'],
 bone =['3b2a2a','6a5046','97795f','bfa37c','dcc79c','efe2bc','fbf5da'],
 gold =['33190f','5a2f14','87511a','b57b22','d9a536','f2cd5c','fdeea0'],
 skin =['14060f','280a18','401024','5c1830','7a2038','9c3040','c0484a'],
 sea  =['04141e','08262f','0e3c46','175a5c','257e74','3fa68e','78d0ac'],
 sand =['22140e','3c2414','5c3a1c','825428','a87236','c8944a','e4bc72'],
 flesh=['1c040c','35081a','571028','7d1a34','a42c40','c8504c','e68a70'],
 cloth=['0b0610','150a1c','22102a','32183a','46244c','603260','80467a'],
 violet=['4a0e7a','7418b8','9c2ee8','bc55ff','d68aff','ecc2ff','ffffff'],
 teal =['06505a','0a8088','12b4b0','2ee0d0','76f5e2','bffff2','ffffff'],
 fire =['6a1400','a82c00','e24e00','ff7a0a','ffa82a','ffd66a','fff6c8'],
 acid =['4a5200','7c8a00','aec400','d8f01a','eeff66','faffb0','ffffff'])
RAMP = {k: np.array([[int(c[i:i+2], 16) for i in (0, 2, 4)] for c in v], np.uint8) for k, v in RAMP.items()}
GLOW = {'violet', 'teal', 'fire', 'acid'}

def value_noise(h, w, s):
    g = rng.random((h // s + 2, w // s + 2))
    return np.array(Image.fromarray((g * 255).astype(np.uint8)).resize(((w // s + 2) * s, (h // s + 2) * s), Image.BILINEAR))[:h, :w] / 255.

def paint_face(h, w, ramp, face, style, mask=None):
    """returns (rgb, alpha, emission)"""
    if h == 0 or w == 0: return None
    yy, xx = np.mgrid[0:h, 0:w]
    fy = yy / max(h - 1, 1); fx = xx / max(w - 1, 1)
    base = dict(top=4.1, bottom=1.4, front=3.1, back=2.5, side=2.7)[face]
    v = np.full((h, w), base, float)
    if face not in ('top', 'bottom'): v += .9 - 1.8 * fy
    v += (value_noise(h, w, 3) - .5) * .7
    e = np.zeros((h, w), np.float32); r = ramp
    if style == 'glow':
        d = np.abs(fx - .5) + np.abs(fy - .5)
        v = 5.6 - d * 4.2 + (value_noise(h, w, 2) - .5) * 1.2
        e[:] = 1
    elif style in ('plate', 'gold'):
        if h > 3 and w > 3:
            v[0, :] += 1.6; v[:, 0] += .8; v[-1, :] -= 1.5; v[:, -1] -= .9
            v[1, 1:-1] += .5
            if h > 8 and w > 8:
                v[2, 2:-2] -= .9; v[-3, 2:-2] += .8          # inset panel
                for cy in (3, h - 4):
                    for cx in (3, w - 4): v[cy, cx] += 2.2; v[cy + 1, cx] -= 1.2
        d = (xx * 1.0 + yy * .7) % 13
        v += np.where(d < 1.2, .6, 0)
    elif style == 'scale':
        row = yy // 3; col = (xx + (row % 2) * 2) % 4
        ly = yy % 3
        v += np.where(ly == 0, .9, 0) - np.where(ly == 2, 1.0, 0) - np.where((col == 0) & (ly > 0), .7, 0)
    elif style == 'ridge':
        v += np.where(xx % 4 == 0, .8, 0) - np.where(xx % 4 == 3, .7, 0) - np.where(yy % 7 == 6, 1.2, 0)
    elif style == 'bone':
        v = base + .5 + (1.2 - 2.4 * fy if face not in ('top', 'bottom') else 0) + (value_noise(h, w, 2) - .5) * .8
        v += np.where((xx % 3 == 1) & (yy > h // 2), -.6, 0)
    elif style == 'cloth':
        v += np.sin(xx * .9) * .7 - fy * .6
    rgb = r[np.clip(np.round(v), 0, 6).astype(int)]
    a = np.full((h, w), 255, np.uint8)
    if mask is not None:
        a = np.where(mask > 0, 255, 0).astype(np.uint8)
    return rgb, a, e

def alloc(W, H):
    if shelf[0] + W > TW: shelf[0] = 0; shelf[1] += shelf[2]; shelf[2] = 0
    u, v = shelf[0], shelf[1]; assert v + H <= TH, ('texture full', W, H, v)
    shelf[0] += W; shelf[2] = max(shelf[2], H); return u, v

def faces_uv(u, v, w, h, d):
    """box uv: name -> (x, y, width, height)"""
    return dict(top=(u + d, v, w, d), bottom=(u + d + w, v, w, d), west=(u, v + d, d, h), north=(u + d, v + d, w, h),
                east=(u + d + w, v + d, d, h), south=(u + d + w + d, v + d, w, h))

def paint_box(w, h, d, mat, style, deco, mask):
    key = (w, h, d, mat, style, deco)
    if mask is None and key in cache: return cache[key]
    u, v = alloc(2 * (w + d) or 1, h + d or 1)
    for nm, (x, y, fw, fh) in faces_uv(u, v, w, h, d).items():
        face = dict(north='front', south='back', east='side', west='side').get(nm, nm)
        m = None
        if mask is not None and nm in ('north', 'south'):
            m = mask if nm == 'north' else mask[:, ::-1]
        res = paint_face(fh, fw, RAMP[mat], face, style, m)
        if res is None: continue
        rgb, a, e = res
        if mask is not None and nm not in ('north', 'south'): a = np.zeros_like(a)
        if deco and nm in ('north', 'south', 'east', 'west', 'top') and fw >= 4 and fh >= 4:
            col, kind = deco
            line = Image.new('L', (fw, fh), 0); dr = ImageDraw.Draw(line)
            if kind == 'crack':
                for _ in range(max(1, fw * fh // 130)):
                    px, py = random.randrange(fw), random.randrange(fh)
                    for _s in range(random.randint(3, 7)):
                        nx, ny = px + random.randint(-2, 2), py + random.randint(1, 3)
                        dr.line((px, py, nx, ny), fill=255); px, py = nx, ny
            elif kind == 'trim':
                dr.rectangle((0, fh - 2, fw - 1, fh - 1), fill=255)
            elif kind == 'stripe':
                for yy_ in range(2, fh - 1, 5): dr.line((1, yy_, fw - 2, yy_), fill=255)
            L = np.array(line) > 0
            rr = RAMP[col]
            if col in GLOW:
                rgb[L] = rr[3]; e[L] = 1
            else:
                rgb[L] = rr[4]
                if kind == 'trim': rgb[fh - 2] = rr[5]; rgb[fh - 1] = rr[2]
        tex[y:y + fh, x:x + fw, :3] = rgb; tex[y:y + fh, x:x + fw, 3] = a; emi[y:y + fh, x:x + fw] = e
    if mask is None: cache[key] = (u, v)
    return u, v

class Bone:
    def __init__(s, name, pivot, rot=(0, 0, 0), parent=None):
        s.name, s.raw, s.rot = name, [float(a) for a in pivot], [float(a) for a in rot]
        s.k, s.o = (parent.k, parent.o) if parent else (1.0, (0, 0, 0))
        s.pivot = s.sc(s.raw)
        s.kids, s.cubes, s.id = [], [], str(uuid.uuid4())
        if parent: parent.kids.append(s)
    def sc(s, p):
        return [s.o[i] + (p[i] - s.o[i]) * s.k for i in range(3)]
    def grow(s, k):
        s.k, s.o = k, tuple(s.pivot); return s
    def box(s, mat, x, y, z, w, h, d, style='plate', deco=None, inflate=0, mask=None):
        x, y, z = s.sc((x, y, z))
        w, h, d = int(round(w * s.k)), int(round(h * s.k)), int(round(d * s.k))
        if mat in GLOW: style = 'glow'
        uv = paint_box(w, h, d, mat, style, deco, mask)
        s.cubes.append(dict(fr=[x, y, z], size=(w, h, d), uv=uv, inflate=inflate, mat=mat))
        return s
    def cbox(s, mat, cx, y, z, w, h, d, **kw):   # centred on x
        return s.box(mat, cx - w / 2, y, z, w, h, d, **kw)

def walk(b):
    yield b
    for k in b.kids: yield from walk(k)

def Rm(r):
    a, b, c = [math.radians(v) for v in r]
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X

def transforms(root):
    out = {}
    def go(b, M, T):
        R = Rm(b.rot); P = np.array(b.pivot)
        M2 = M @ R; T2 = M @ (P - R @ P) + T
        out[b.id] = (M2, T2)
        for k in b.kids: go(k, M2, T2)
    go(root, np.eye(3), np.zeros(3))
    return out

def quads(root):
    TR = transforms(root)
    for b in walk(root):
        M, T = TR[b.id]
        for c in b.cubes:
            x, y, z = c['fr']; w, h, d = c['size']; i = c['inflate']
            x0, y0, z0, x1, y1, z1 = x - i, y - i, z - i, x + w + i, y + h + i, z + d + i
            F = faces_uv(*c['uv'], w, h, d)
            # corners: top-left, top-right, bottom-right, bottom-left as seen from outside
            C = dict(north=[(x1, y1, z0), (x0, y1, z0), (x0, y0, z0), (x1, y0, z0)],
                     south=[(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)],
                     east=[(x1, y1, z1), (x1, y1, z0), (x1, y0, z0), (x1, y0, z1)],
                     west=[(x0, y1, z0), (x0, y1, z1), (x0, y0, z1), (x0, y0, z0)],
                     top=[(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
                     bottom=[(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)])
            for nm, pts in C.items():
                ux, uy, fw, fh = F[nm]
                if fw == 0 or fh == 0: continue
                P = np.array([M @ np.array(p, float) + T for p in pts])
                uv = np.array([(ux, uy), (ux + fw, uy), (ux + fw, uy + fh), (ux, uy + fh)], float)
                yield P, uv

def render(root, eye, target, fov, W, H, ss=2, floor=True, parts=(), bg=((10, 7, 18), (84, 58, 108))):
    W2, H2 = W * ss, H * ss
    eye, target = np.array(eye, float), np.array(target, float)
    f = target - eye; f /= np.linalg.norm(f); r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
    focal = H2 / 2 / math.tan(math.radians(fov) / 2)
    yy, xx = np.mgrid[0:H2, 0:W2]
    gy = yy / H2
    rad = np.hypot((xx - W2 / 2) / W2, (yy - H2 * .42) / H2)
    col = np.zeros((H2, W2, 3), np.float32)
    col[:] = np.array(bg[0]) + np.clip(1 - rad * 1.7, 0, 1)[..., None] ** 1.6 * np.array(bg[1])
    zbuf = np.zeros((H2, W2), np.float32); glow = np.zeros((H2, W2, 3), np.float32)
    if floor:   # dim ground so the feet read
        dirx = (xx - W2 / 2) / focal; diry = -(yy - H2 / 2) / focal
        ray = f[None, None] + dirx[..., None] * r + diry[..., None] * u
        t = np.where(ray[..., 1] < -1e-4, -eye[1] / ray[..., 1], 0)
        P = eye + ray * t[..., None]
        on = (t > 0) & (np.hypot(P[..., 0], P[..., 2]) < 900)
        tile = ((np.floor(P[..., 0] / 16) + np.floor(P[..., 2] / 16)) % 2)
        dist = np.hypot(P[..., 0], P[..., 2])
        fl = (np.array((22, 17, 32)) + tile[..., None] * 6 + np.clip(1 - dist / 90, 0, 1)[..., None] * np.array((40, 14, 62))
              ) * (1 - .55 * np.clip(1 - np.hypot(P[..., 0], P[..., 2] - 6) / 34, 0, 1))[..., None]
        fade = np.clip((dist - 180) / 620, 0, 1)[..., None]
        col[on] = (fl * (1 - fade) + col * fade)[on]
    key = np.array((-.45, .75, -.6)); key /= np.linalg.norm(key)
    rim = np.array((.8, .25, .55)); rim /= np.linalg.norm(rim)
    for P, uv in (root if isinstance(root, list) else quads(root)):
        n = np.cross(P[3] - P[0], P[1] - P[0]); ln = np.linalg.norm(n)
        if ln == 0: continue
        n /= ln
        if np.dot(n, P[0] - eye) > 0: continue
        cam = np.stack([(P - eye) @ r, (P - eye) @ u, (P - eye) @ f], 1)
        if (cam[:, 2] < 4).any(): continue
        sx = W2 / 2 + cam[:, 0] / cam[:, 2] * focal; sy = H2 / 2 - cam[:, 1] / cam[:, 2] * focal
        k = max(np.dot(n, key), 0); kr = max(np.dot(n, rim), 0)
        light = np.array((.50, .47, .58)) + k * np.array((.72, .68, .66)) + kr * np.array((.45, .12, .75))
        if n[1] < -.5: light *= .75
        for tri in ((0, 1, 2), (0, 2, 3)):
            X, Y = sx[list(tri)], sy[list(tri)]
            x0, x1 = max(int(X.min()), 0), min(int(X.max()) + 2, W2); y0, y1 = max(int(Y.min()), 0), min(int(Y.max()) + 2, H2)
            if x0 >= x1 or y0 >= y1: continue
            den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(den) < 1e-6: continue
            gx_, gy_ = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5)
            l0 = ((Y[1] - Y[2]) * (gx_ - X[2]) + (X[2] - X[1]) * (gy_ - Y[2])) / den
            l1 = ((Y[2] - Y[0]) * (gx_ - X[2]) + (X[0] - X[2]) * (gy_ - Y[2])) / den
            l2 = 1 - l0 - l1
            inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
            if not inside.any(): continue
            iz = 1 / cam[list(tri), 2]
            z = l0 * iz[0] + l1 * iz[1] + l2 * iz[2]
            T = uv[list(tri)]
            U = (l0 * T[0, 0] * iz[0] + l1 * T[1, 0] * iz[1] + l2 * T[2, 0] * iz[2]) / z
            V = (l0 * T[0, 1] * iz[0] + l1 * T[1, 1] * iz[1] + l2 * T[2, 1] * iz[2]) / z
            lo = uv.min(0); hi = uv.max(0)
            U = np.clip(U.astype(int), int(lo[0]), int(hi[0]) - 1); V = np.clip(V.astype(int), int(lo[1]), int(hi[1]) - 1)
            px = tex[V, U]
            sub = zbuf[y0:y1, x0:x1]
            ok = inside & (z > sub) & (px[..., 3] > 0)
            if not ok.any(): continue
            e = emi[V, U][..., None]
            c = px[..., :3] * light
            c = c * (1 - e) + px[..., :3] * 1.12 * e
            col[y0:y1, x0:x1][ok] = c[ok]; sub[ok] = z[ok]
            glow[y0:y1, x0:x1][ok] = (px[..., :3] * e)[ok]
    # particles: glowing squares that hide behind the model
    for pos, size, c, a in parts:
        d = np.array(pos) - eye; cz = d @ f
        if cz < 8: continue
        px = W2 / 2 + (d @ r) / cz * focal; py = H2 / 2 - (d @ u) / cz * focal; h = max(size / cz * focal / 2, 1)
        x0, x1 = max(int(px - h), 0), min(int(px + h) + 1, W2); y0, y1 = max(int(py - h), 0), min(int(py + h) + 1, H2)
        if x0 >= x1 or y0 >= y1: continue
        vis = (zbuf[y0:y1, x0:x1] <= 1 / cz)[..., None] * a
        col[y0:y1, x0:x1] = col[y0:y1, x0:x1] * (1 - vis) + np.array(c) * vis
        glow[y0:y1, x0:x1] = glow[y0:y1, x0:x1] * (1 - vis) + np.array(c) * vis * .8
    g = Image.fromarray(np.clip(glow, 0, 255).astype(np.uint8))
    bloom = sum(np.array(g.filter(ImageFilter.GaussianBlur(s * ss)), np.float32) * k for s, k in ((3, .9), (10, .8), (30, .7)))
    col += bloom
    vig = 1 - np.clip(np.hypot((xx - W2 / 2) / W2, (yy - H2 / 2) / H2) - .32, 0, 1) * .9
    col *= vig[..., None]
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)

def save_bbmodel(root, path, name):
    els = []
    def node(b):
        ch = []
        for c in b.cubes:
            eid = str(uuid.uuid4()); x, y, z = c['fr']; w, h, d = c['size']
            els.append(dict(name=c['mat'], uuid=eid, type='cube', box_uv=True, origin=b.pivot, **{'from': [x, y, z]}, to=[x + w, y + h, z + d],
                            uv_offset=list(c['uv']), inflate=c['inflate'], faces={}))
            for fn, (ux, uy, fw, fh) in faces_uv(*c['uv'], w, h, d).items():
                k = dict(top='up', bottom='down').get(fn, fn)
                els[-1]['faces'][k] = dict(uv=[ux, uy, ux + fw, uy + fh], texture=0)
            ch.append(eid)
        return dict(name=b.name, uuid=b.id, origin=b.pivot, rotation=b.rot, isOpen=False, children=ch + [node(k) for k in b.kids])
    out = [node(root)]
    def uri(a):
        bio = io.BytesIO(); Image.fromarray(a).save(bio, 'PNG'); return 'data:image/png;base64,' + base64.b64encode(bio.getvalue()).decode()
    json.dump(dict(meta=dict(format_version='4.10', model_format='modded_entity', box_uv=True), name=name,
                   resolution=dict(width=TW, height=TH), elements=els, outliner=out,
                   textures=[dict(name=name + '.png', id='0', uuid=str(uuid.uuid4()), source=uri(tex), width=TW, height=TH, uv_width=TW, uv_height=TH)]), open(path, 'w'))
