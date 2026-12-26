"""Second world: heights, rivers, lakes and regions for a 10,000 x 10,000 map.
python3 terrain.py outdir     writes terrain.npz (full resolution) and map.png

Mountains and valleys come from stream-power erosion (the same rule that shapes real
ranges), so ridges branch and rivers follow the valleys instead of being drawn on top."""
import sys, os, math, time, heapq
import numpy as np
from numba import njit
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if __name__ == "__main__" else "."
SEA = 62
SIZE, CELL = 10000, 5          # blocks across, blocks per erosion cell
M = SIZE // CELL
HALF = SIZE // 2
T0 = time.time()
def log(*a): print(f"{time.time()-T0:5.0f}s", *a, flush=True)

# ---------------------------------------------------------------- noise
_rng = {}
def vnoise(x, z, scale, seed):
    if seed not in _rng:
        _rng[seed] = np.random.default_rng(seed).random((1024, 1024)).astype(np.float32)
    t = _rng[seed]
    fx = np.asarray(x, np.float32) / scale + 2048
    fz = np.asarray(z, np.float32) / scale + 2048
    ix, iz = fx.astype(np.int32), fz.astype(np.int32)
    fx, fz = fx - ix, fz - iz
    fx = fx * fx * (3 - 2 * fx); fz = fz * fz * (3 - 2 * fz)
    ix &= 1023; iz &= 1023
    jx, jz = (ix + 1) & 1023, (iz + 1) & 1023
    return (t[iz, ix] * (1 - fx) + t[iz, jx] * fx) * (1 - fz) + (t[jz, ix] * (1 - fx) + t[jz, jx] * fx) * fz

def fbm(x, z, scale, seed, octs=4):
    s = 0; a = 1.0; tot = 0.0
    for i in range(octs):
        s = s + vnoise(x, z, scale / 2 ** i, seed + 101 * i) * a
        tot += a; a *= 0.5
    return (s / tot).astype(np.float32)

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return (t * t * (3 - 2 * t)).astype(np.float32)

def blob(x, z, cx, cz, rx, rz, soft=0.35):
    """1 inside an ellipse, fading to 0 at its edge."""
    d = np.hypot((x - cx) / rx, (z - cz) / rz)
    return ss(1 + soft, 1 - soft, d)

def segment(x, z, pts, width):
    """1 on a polyline, fading to 0 'width' blocks away (for mountain ranges)."""
    best = np.full(x.shape, 1e9, np.float32)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        vx, vz = bx - ax, bz - az
        t = np.clip(((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * vx, z - az - t * vz))
    return ss(width, width * 0.15, best)

# ---------------------------------------------------------------- the design
THRONE = (2900, -3000)        # the dragon's mountain
def design(x, z):
    """Macro layout: where land is, what rises, and which region each point belongs to."""
    wx = x + (fbm(x, z, 1500, 1) - .5) * 1100 + (fbm(x, z, 420, 3) - .5) * 260
    wz = z + (fbm(x, z, 1500, 2) - .5) * 1100 + (fbm(x, z, 420, 4) - .5) * 260
    wx = wx + (fbm(x, z, 750, 6) - .5) * 420
    wz = wz + (fbm(x, z, 750, 7) - .5) * 420
    # one big continent with bays, plus islands
    land = np.maximum.reduce([
        blob(wx, wz, -300, -1400, 4300, 3300, .08),
        blob(wx, wz, 2600, -1500, 2200, 2900, .10),
        blob(wx, wz, -2900, -300, 1900, 2300, .10),
        blob(wx, wz, 700, 900, 2300, 1700, .12),
    ])
    for cx, cz, r in [(-3900, 3300, 420), (-2500, 4300, 260), (3500, 3600, 520), (4300, 2300, 230), (2300, 4500, 200), (-4300, 2100, 250)]:
        land = np.maximum(land, blob(wx, wz, cx, cz, r, r * .8, .3))
    land = np.minimum(land, ss(4950, 4600, np.maximum(np.abs(x), np.abs(z))))

    north = segment(wx, wz, [(-4200, -2500), (-2600, -3400), (-900, -2900), (600, -3600), (1700, -3100)], 1150)
    west = segment(wx, wz, [(-1900, -2700), (-1500, -1300), (-1900, -100), (-1600, 900)], 620)     # desert wall
    east = segment(wx, wz, [(2000, -2500), (1500, -1100), (2100, 200), (3100, 700)], 520)
    start = segment(wx, wz, [(-900, 1150), (-250, 700), (600, 750), (1300, 1250)], 430)            # hides the first valley
    throne = blob(wx, wz, *THRONE, 1100, 1000, .8)

    desert = blob(wx, wz, -3150, -350, 1350, 1800, .22)
    forest = blob(wx, wz, 3150, -200, 1300, 1700, .22)
    valley = blob(wx, wz, 150, 1450, 850, 620, .3)          # where the player wakes up
    kingdom = blob(wx, wz, 100, -900, 1500, 1200, .3)       # river kingdom
    highland = blob(wx, wz, -700, -3900, 1700, 750, .3)     # northern kingdom beyond the range

    uplift = 0.06 + 0.55 * np.clip(fbm(wx, wz, 800, 5) - .34, 0, 1) ** 1.4 + .08 * fbm(wx, wz, 260, 8)
    uplift += north * 1.00 + west * .55 + east * .45 + start * .50 * (.35 + 1.3 * fbm(x, z, 520, 10)) + throne * .9
    calm = np.maximum.reduce([valley * .85, kingdom * .9, desert * .8, highland * .55])
    uplift = uplift * (1 - calm * (1 - np.maximum(north, throne))) + .02
    return dict(wx=wx, wz=wz, land=land, uplift=uplift.astype(np.float32), desert=desert, forest=forest,
                valley=valley, kingdom=kingdom, highland=highland, north=north, throne=throne)

# ---------------------------------------------------------------- erosion
NB = np.array([(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)], np.int64)

@njit(cache=True)
def flood(z, sea):
    """Priority flood: a surface with no pits, each cell's downhill neighbour, and a downstream-first order."""
    n, m = z.shape
    filled = z.copy().ravel()
    recv = np.full(n * m, -1, np.int64)
    order = np.empty(n * m, np.int64)
    seen = np.zeros(n * m, np.bool_)
    heap = [(0.0, 0)]
    heap.pop()
    for i in range(n):
        for j in range(m):
            k = i * m + j
            if sea[i, j] or i == 0 or j == 0 or i == n - 1 or j == m - 1:
                seen[k] = True
                heapq.heappush(heap, (float(filled[k]), k))
    count = 0
    while len(heap) > 0:
        h, k = heapq.heappop(heap)
        order[count] = k
        count += 1
        i, j = k // m, k % m
        for d in range(8):
            a, b = i + NB[d, 0], j + NB[d, 1]
            if a < 0 or b < 0 or a >= n or b >= m:
                continue
            q = a * m + b
            if not seen[q]:
                seen[q] = True
                recv[q] = k
                if filled[q] <= h:
                    filled[q] = h + 1e-3
                heapq.heappush(heap, (float(filled[q]), q))
    return filled.reshape(n, m), recv, order

@njit(cache=True)
def scatter_flow(filled, recv, seed):
    """Pick each cell's way down at random, favouring the steeper ones, so valleys wander instead of running at 45 degrees."""
    np.random.seed(seed)
    n, m = filled.shape
    F = filled.ravel()
    for k in range(n * m):
        if recv[k] < 0:
            continue
        i, j = k // m, k % m
        best = -1.0
        for d in range(8):
            a, b = i + NB[d, 0], j + NB[d, 1]
            if a < 0 or b < 0 or a >= n or b >= m:
                continue
            drop = (F[k] - F[a * m + b]) / (1.41421356 if d in (0, 2, 5, 7) else 1.0)
            if drop > 0:
                score = drop * np.random.random() ** 0.6
                if score > best:
                    best = score
                    recv[k] = a * m + b
    return recv, np.argsort(F, kind="mergesort")

@njit(cache=True)
def accumulate(recv, order, rain):
    area = rain.copy().ravel()
    for n in range(order.size - 1, -1, -1):
        k = order[n]
        if recv[k] >= 0:
            area[recv[k]] += area[k]
    return area

@njit(cache=True)
def incise(z, recv, order, area, uplift, k_erode, dt, m):
    """Implicit stream-power step (Braun & Willett): stable for any time step."""
    h = z.ravel().copy()
    u = uplift.ravel()
    for n in range(order.size):
        k = order[n]
        r = recv[k]
        if r < 0:
            continue
        dist = 1.41421356 if (k // m != r // m and k % m != r % m) else 1.0
        f = k_erode * dt * area[k] ** 0.5 / dist
        h[k] = (h[k] + u[k] * dt + f * h[r]) / (1 + f)
    return h.reshape(z.shape)

@njit(cache=True)
def talus(z, limit, passes):
    """Rock slides: nothing may stand much steeper than 'limit' (height per cell)."""
    n, m = z.shape
    for _ in range(passes):
        for i in range(1, n - 1):
            for j in range(1, m - 1):
                for d in range(8):
                    a, b = i + NB[d, 0], j + NB[d, 1]
                    far = 1.41421356 if d in (0, 2, 5, 7) else 1.0
                    over = z[i, j] - z[a, b] - limit[i, j] * far
                    if over > 0:
                        z[i, j] -= over * 0.25
                        z[a, b] += over * 0.25
    return z

def erode():
    ax = (np.arange(M) + .5) * CELL - HALF
    x, z_ = np.meshgrid(ax.astype(np.float32), ax.astype(np.float32))
    D = design(x, z_)
    sea = D['land'] < .5
    h = np.where(sea, 0.0, 1.0 + fbm(x, z_, 300, 9) * 3).astype(np.float64)
    rain = np.ones((M, M))
    uplift = D['uplift'].astype(np.float64) * ss(.5, .95, D['land'])
    # erodibility varies: harder bands give waterfalls, gorges and shoulders
    k = 0.06 * (0.55 + 0.9 * fbm(x, z_, 700, 11))
    limit = (CELL * (0.45 + 1.1 * ss(.2, .9, D['uplift']))).astype(np.float64)
    steps = 90
    for it in range(steps):
        filled, recv, order = flood(h, sea)
        recv, order = scatter_flow(filled, recv, it // 6)
        area = accumulate(recv, order, rain)
        h = incise(filled, recv, order, area, uplift, float(k.mean()), 9.0, M)
        h[sea] = 0
        h = talus(h, limit, 1)
        if it % 30 == 29:
            log("erosion", it + 1, "max", round(float(h.max()), 1), "mean", round(float(h[~sea].mean()), 1))
    return D, sea, h

# ---------------------------------------------------------------- shaping to Minecraft heights
def shape(D, sea, h):
    ax = (np.arange(M) + .5) * CELL - HALF
    x, z = np.meshgrid(ax.astype(np.float32), ax.astype(np.float32))
    wx, wz = D['wx'], D['wz']
    # scale the eroded relief so the big range tops out near y 235
    rel = h / np.percentile(h[~sea], 99.85)
    rel = np.where(rel > 1, 1 + (rel - 1) * .25, rel)
    y = SEA + 2 + np.power(np.clip(rel, 0, None), 1.12) * 172
    y += (fbm(x, z, 260, 13) - .5) * 9
    # the homes of the creatures
    d = D['desert']
    dune = np.abs(np.sin((wx * .82 + wz * .38) / 52 + fbm(x, z, 340, 14) * 11))
    dunes = SEA + 8 + dune ** 1.7 * 17 * ss(.25, .6, fbm(x, z, 700, 15)) + (fbm(x, z, 600, 16) - .5) * 12
    mm = fbm(x, z, 420, 17, 5)
    mesa = dunes + ss(.55, .565, mm) * 19 + ss(.62, .632, mm) * 16 + ss(.69, .70, mm) * 14
    rim = blob(wx, wz, -3150, -350, 850, 1150, .3)          # deep inside: open sand for the worm
    dy = mesa * (1 - rim) + dunes * rim
    y = y * (1 - d) + np.minimum(dy, y * .25 + dy * .85) * d
    # the dragon's throne: a broken crown of black rock around a hollow
    r = np.hypot(wx - THRONE[0], wz - THRONE[1])
    cone = SEA + 20 + 190 * np.clip(1 - r / 1150, 0, 1) ** 1.7
    ang = np.arctan2(wz - THRONE[1], wx - THRONE[0])
    spikes = np.clip(np.sin(ang * 9 + fbm(x, z, 180, 18) * 6), 0, 1) ** 3 * 42 * np.exp(-((r - 200) / 75) ** 2)
    ridges = (1 - np.abs(fbm(x, z, 210, 19, 5) * 2 - 1)) ** 2 * 34 * ss(1000, 250, r) * ss(150, 300, r)
    crown = cone + spikes + ridges - ss(175, 70, r) * 62
    t = ss(1150, 700, r)
    y = np.maximum(y, crown) * t + y * (1 - t)
    # first valley and kingdoms: gentle, fertile, buildable
    for name, level, keep in [('valley', SEA + 8, .22), ('kingdom', SEA + 10, .28), ('highland', SEA + 58, .4)]:
        w = D[name] * (1 - ss(.55, .95, D['uplift']))
        soft = level + (y - level) * keep + (fbm(x, z, 190, 20) - .5) * 9
        y = y * (1 - w) + soft * w
    # coast and sea floor
    off = ndimage.distance_transform_edt(sea) * CELL
    inland = ndimage.distance_transform_edt(~sea) * CELL
    cliffy = ss(.52, .66, fbm(x, z, 900, 21))
    shore = SEA + 1 + (y - SEA - 1) * np.maximum(ss(0, 130, inland), cliffy * ss(0, 30, inland))
    y = np.where(sea, y, shore)
    floor = SEA - 3 - 20 * ss(20, 420, off) - 34 * ss(420, 1300, off) + (fbm(x, z, 230, 22) - .5) * 14
    # the abyss: a long trench where the Leviathan rules, and a shelf above it with drowned ruins
    trench = np.maximum(segment(wx, wz, [(-3200, 3900), (-1500, 3150), (-700, 3500), (100, 3300), (1000, 3900), (2100, 3500)], 560),
                        segment(wx, wz, [(-700, 3500), (-1000, 4400), (-400, 4900)], 380)) * ss(100, 500, off)
    floor = floor - trench * 52 + trench * (fbm(x, z, 120, 23) - .5) * 18
    shelf = blob(wx, wz, -300, 2720, 420, 230, .25) * ss(60, 200, off)
    floor = floor * (1 - shelf) + (SEA - 27) * shelf
    reef = blob(wx, wz, 3100, 3000, 900, 800, .3) * ss(0, 80, off)
    floor = floor + reef * np.clip(fbm(x, z, 90, 24) - .42, 0, 1) * 46
    y = np.where(sea, np.clip(floor, -52, SEA - 2), y)
    return y.astype(np.float32), trench

# ---------------------------------------------------------------- rivers and lakes
def smooth_path(p, sigma):
    return np.stack([ndimage.gaussian_filter1d(p[:, 0], sigma, mode='nearest'),
                     ndimage.gaussian_filter1d(p[:, 1], sigma, mode='nearest')], 1)

def rivers(D, sea, y):
    wet = sea | (y <= SEA)
    filled, recv, order = flood(y.astype(np.float64) + fbm(np.arange(M)[None, :] * np.ones((M, 1)), np.arange(M)[:, None] * np.ones((1, M)), 9, 41, 3) * 1.6, wet)
    recv, order = scatter_flow(filled, recv, 7)
    ax = (np.arange(M) + .5) * CELL - HALF
    x, z = np.meshgrid(ax.astype(np.float32), ax.astype(np.float32))
    rain = (1.0 - .92 * D['desert']) * (0.8 + 0.5 * D['forest'])
    rain *= 1 - .9 * ss(700, 300, np.hypot(D['wx'] - THRONE[0], D['wz'] - THRONE[1]))
    area = accumulate(recv, order, rain.astype(np.float64)).reshape(M, M)
    # lakes: real hollows, big enough to matter
    deep = ndimage.binary_opening((filled - y > 3.0) & ~wet, iterations=2)
    lab, n = ndimage.label(deep)
    lake = np.full((M, M), -999, np.int16)
    if n:
        sizes = ndimage.sum(deep, lab, range(1, n + 1))
        keep = np.isin(lab, 1 + np.nonzero((sizes > 100) & (sizes < 2600))[0]) & (D['desert'] < .3) & (D['throne'] < .3)
        lake[keep] = np.floor(filled[keep]).astype(np.int16)
    THRESH = 1700                                  # cells of catchment before water shows
    isr = (area > THRESH) & ~wet & (D['desert'] < .6) & (D['throne'] < .3)
    flat = isr.ravel()
    fed = np.zeros(M * M, bool)
    r = recv[flat]; fed[r[r >= 0]] = True
    heads = np.nonzero(flat & ~fed)[0]
    heads = heads[np.argsort(-filled.ravel()[heads])]
    done = np.zeros(M * M, bool)
    sand = ((D['desert'] > .45) | (D['throne'] > .3)).ravel()
    paths = []
    for k in heads:
        path = []
        while k >= 0:
            path.append(k)
            if done[k] or wet.ravel()[k] or sand[k]:
                break
            done[k] = True
            k = recv[k]
        if len(path) > 12:
            paths.append(np.array(path))
    log("rivers:", len(paths), "reaches")
    out = []
    F = filled.ravel(); A = area.ravel(); Y = y.ravel()
    for n_, p in enumerate(paths):
        pts = np.stack([(p % M + .5) * CELL - HALF, (p // M + .5) * CELL - HALF], 1).astype(np.float64)
        level = np.minimum(Y[p], F[p]) - 1.2
        level = np.minimum.accumulate(level)
        level = np.maximum(level, SEA)
        flow = A[p]
        # resample every 2 blocks, smooth the staircase of the grid, then meander where the land is flat
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        q = np.arange(0, s[-1], 2.0)
        px = np.stack([np.interp(q, s, pts[:, 0]), np.interp(q, s, pts[:, 1])], 1)
        lv = np.interp(q, s, level); fl = np.interp(q, s, flow)
        px = smooth_path(px, 7)
        slope = -np.gradient(ndimage.gaussian_filter1d(lv, 25, mode='nearest')) / 2.0
        width = np.clip(np.sqrt(fl / THRESH) * 5.5, 3.5, 28.0)       # half widths, blocks
        width = np.minimum(width, 3 + q / 25)                         # springs start thin
        bend = np.clip(1 - slope / .05, 0, 1) * np.minimum(width * 3.2, 55)
        tang = np.gradient(px, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None] + 1e-9
        rng = np.random.default_rng(n_)
        wave = 70 + width.mean() * 13
        phase = 2 * np.pi * q / wave + 3 * ndimage.gaussian_filter1d(rng.standard_normal(q.size), 40) * 3 + rng.random() * 6
        ends = np.minimum(1, np.minimum(q, q[-1] - q) / 90)
        off = np.sin(phase) * bend * ends
        px = px + np.stack([-tang[:, 1], tang[:, 0]], 1) * off[:, None]
        width = width * (1 + .28 * ndimage.gaussian_filter1d(rng.standard_normal(q.size), 12) * 3)
        out.append((px.astype(np.float32), np.floor(lv).astype(np.float32), width.astype(np.float32)))
    return out, lake

@njit(cache=True)
def stamp(dist, level, half, px, lv, w):
    """For every block near a river keep the signed distance to its bank and that reach's water level."""
    n = dist.shape[0]
    for k in range(px.shape[0]):
        cx, cz = px[k, 0] + n / 2, px[k, 1] + n / 2
        R = w[k] + 46
        for i in range(max(0, int(cz - R)), min(n, int(cz + R) + 1)):
            for j in range(max(0, int(cx - R)), min(n, int(cx + R) + 1)):
                d = math.sqrt((j + .5 - cx) ** 2 + (i + .5 - cz) ** 2) - w[k]
                if d < dist[i, j]:
                    dist[i, j] = d
                    level[i, j] = lv[k]
                    half[i, j] = w[k]

# ---------------------------------------------------------------- full resolution
def full(D, sea, y, trench, paths, lake):
    Z = SIZE / M
    big = ndimage.zoom(y, Z, order=3, output=np.float32, grid_mode=True, mode='nearest')
    log("upsampled")
    steep = np.hypot(*np.gradient(y)) / CELL
    rough = ndimage.zoom((ss(.15, .9, steep) * (~sea)).astype(np.float32), Z, order=1, grid_mode=True, mode='nearest')
    ax = np.arange(SIZE, dtype=np.float32) - HALF + .5
    for i0 in range(0, SIZE, 1000):
        x, z = np.meshgrid(ax, ax[i0:i0 + 1000])
        crag = (1 - np.abs(fbm(x, z, 46, 31, 3) * 2 - 1)) ** 2
        rg = rough[i0:i0 + 1000]
        big[i0:i0 + 1000] += (crag - .55) * 15 * rg + (fbm(x, z, 17, 32, 2) - .5) * (1.6 + 4 * rg)
    log("detail")
    dist = np.full((SIZE, SIZE), 999, np.float32)
    level = np.zeros((SIZE, SIZE), np.float32)
    half = np.zeros((SIZE, SIZE), np.float32)
    for px, lv, w in paths:
        stamp(dist, level, half, px, lv, w)
    log("stamped rivers")
    water = np.full((SIZE, SIZE), SEA, np.int16)
    river = np.zeros((SIZE, SIZE), bool)
    for i0 in range(0, SIZE, 1000):
        s = slice(i0, i0 + 1000)
        d, lv, hw, h = dist[s], level[s], half[s], big[s]
        inside = d <= 0
        depth = np.clip(1.5 + hw * .22, 2, 7) * np.sqrt(np.clip(-d / np.maximum(hw, 1), 0, 1))
        bed = lv - 0.6 - depth
        x, z = np.meshgrid(ax, ax[i0:i0 + 1000])
        # flood plain and valley sides: gentle near the water, untouched further out
        bank = lv + 1.0 + np.maximum(d - 3, 0) * .10 + (fbm(x, z, 40, 33, 2) - .5) * 2.5 * ss(3, 12, d)
        t = ss(4, 44, d)
        near = bank * (1 - t) + h * t
        near = np.where(d < 3, np.maximum(near, lv + 1.0), near)
        sel = (d < 44) & (h > SEA - 1)
        h = np.where(sel & ~inside, near, h)
        h = np.where(inside & (big[s] > SEA - 6), np.minimum(bed, h), h)
        big[s] = h
        w = water[s]
        wr = inside & (lv > SEA)
        w[wr] = lv[wr].astype(np.int16)
        river[s] = inside
    del dist, level, half
    lk = ndimage.zoom(lake, Z, order=0, grid_mode=True, mode='nearest')
    in_lake = (lk > -999) & (big < lk) & ~river
    water[in_lake] = lk[in_lake]
    H = np.clip(np.floor(big + .5), -56, 300).astype(np.int16)
    np.minimum(H, np.where(river, water - 1, 300), out=H, casting='unsafe')
    for _ in range(2):
        level = np.where(H < water, water, -999).astype(np.int16)
        near = ndimage.maximum_filter(level, 3)
        spill = (H >= water) | (level == -999)
        spill &= (near > H) & (near > SEA)
        H[spill] = near[spill]
        water[spill] = SEA
    return H, water, river

def overview(H, water, path, regions):
    st = 5
    h = H[::st, ::st].astype(np.float32); w = water[::st, ::st]
    n = h.shape[0]
    im = np.zeros((n, n, 3), np.float32)
    stops = [(62, (96, 140, 62)), (90, (110, 150, 66)), (125, (92, 118, 62)), (160, (120, 112, 96)), (195, (140, 136, 130)), (215, (235, 238, 242))]
    for c in range(3):
        im[..., c] = np.interp(h, [s[0] for s in stops], [s[1][c] for s in stops])
    d, f, t = regions['desert'][::1, ::1], regions['forest'], regions['throne']
    z = n / d.shape[0]
    big = lambda a: ndimage.zoom(a, z, order=1)
    d, f, t = big(d)[..., None], big(f)[..., None], big(t)[..., None]
    sand = np.where((h < 82)[..., None], (214, 190, 128), (170, 96, 58))
    im = im * (1 - d) + sand * d
    im = im * (1 - f * .65 * (h < 160)[..., None]) + np.array((38, 78, 46)) * (f * .65 * (h < 160)[..., None])
    im = im * (1 - t * .8) + np.array((52, 40, 42)) * (t * .8) + ((h > 205)[..., None] * t * 70)
    gy, gx = np.gradient(ndimage.gaussian_filter(h, .7))
    im *= np.clip(1 + (gx + gy) * .11, .45, 1.45)[..., None]
    wet = h < w
    deep = np.clip((w - h) / 85, 0, 1)[..., None]
    sea = np.array((72, 140, 190)) * (1 - deep) + np.array((10, 24, 66)) * deep
    im = np.where(wet[..., None], sea, im)
    Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(path)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    D, sea, h = erode()
    y, trench = shape(D, sea, h)
    paths, lake = rivers(D, sea, y)
    H, water, river = full(D, sea, y, trench, paths, lake)
    log("heights", int(H.min()), int(H.max()))
    np.savez(f"{OUT}/terrain.npz", H=H, water=water, river=river,
             **{k: D[k].astype(np.float16) for k in ('desert', 'forest', 'valley', 'kingdom', 'highland', 'throne')})
    overview(H, water, f"{OUT}/map.png", D)
    log("done")
