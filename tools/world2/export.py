"""Paints the terrain with blocks, plants it, and writes Minecraft 1.21.11 region files.
python3 export.py outdir [x,z,radius ...]      without areas the whole 10,000 map is written"""
import sys, os, io, struct, zlib, gzip, time, math, json
import numpy as np
from scipy import ndimage
from multiprocessing import Pool
import landmarks
from terrain import vnoise, fbm, ss, blob, SEA, SIZE, HALF, THRONE, design

OUT = sys.argv[1]
NAME = "Panch Pradesh II"

# ---------------------------------------------------------------- blocks
BLOCKS = [("air", {})]
_ids = {}
def b(name, **p):
    key = (name, tuple(sorted(p.items())))
    if key not in _ids:
        _ids[key] = len(BLOCKS); BLOCKS.append((name, p))
    return _ids[key]

STONE, DIRT, BED, WATER, DEEP = b("stone"), b("dirt"), b("bedrock"), b("water", level="0"), b("deepslate", axis="y")
GRASS, SAND, SANDSTONE, GRAVEL, COBBLE = b("grass_block", snowy="false"), b("sand"), b("sandstone"), b("gravel"), b("cobblestone")
ANDESITE, TUFF, MOSSC, MOSS, COARSE = b("andesite"), b("tuff", ), b("mossy_cobblestone"), b("moss_block"), b("coarse_dirt")
PODZOL, ROOTED, CLAY, MUD = b("podzol", snowy="false"), b("rooted_dirt"), b("clay"), b("mud")
SNOWB, CALCITE, PACKED = b("snow_block"), b("calcite"), b("packed_ice")
BLACK, BASALT, SMOOTHB, MAGMA, LAVA = b("blackstone"), b("basalt", axis="y"), b("smooth_basalt"), b("magma_block"), b("lava", level="0")
RSAND, RSANDSTONE = b("red_sand"), b("red_sandstone")
SCULK, PRISM, DPRISM = b("sculk"), b("prismarine"), b("dark_prismarine")
BANDS = [b(n) for n in ("terracotta", "orange_terracotta", "terracotta", "red_terracotta", "orange_terracotta",
                         "yellow_terracotta", "terracotta", "brown_terracotta", "white_terracotta", "terracotta")]
SNOW = b("snow", layers="1")

def leaf(n): return b(n + "_leaves", persistent="true", distance="7", waterlogged="false")
def log_block(n, axis="y"): return b(n + "_log", axis=axis)

BIOMES = ["plains", "meadow", "forest", "flower_forest", "birch_forest", "dark_forest", "old_growth_pine_taiga", "taiga",
          "desert", "badlands", "savanna", "grove", "snowy_slopes", "jagged_peaks", "stony_peaks", "windswept_hills",
          "river", "ocean", "deep_ocean", "lukewarm_ocean", "warm_ocean", "deep_cold_ocean", "beach", "swamp", "frozen_river"]
BI = {n: i for i, n in enumerate(BIOMES)}

# ---------------------------------------------------------------- trees and rocks
def voxels(d):
    k = np.array(list(d.keys()), np.int32)
    return k, np.array(list(d.values()), np.uint16)

def clump(d, cx, cy, cz, rx, ry, block, rng, ragged=.35):
    for x in range(int(cx - rx - 1), int(cx + rx + 2)):
        for y in range(int(cy - ry - 1), int(cy + ry + 2)):
            for z in range(int(cz - rx - 1), int(cz + rx + 2)):
                q = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rx) ** 2
                if q < 1 - ragged * rng.random():
                    d.setdefault((x, y, z), block)

def limb(d, a, c, block_name):
    n = int(max(abs(c[i] - a[i]) for i in range(3))) + 1
    axis = "xyz"[int(np.argmax([abs(c[i] - a[i]) for i in range(3)]))]
    for i in range(n + 1):
        p = tuple(int(round(a[j] + (c[j] - a[j]) * i / n)) for j in range(3))
        d[p] = log_block(block_name, axis)

def oak(rng, big=False):
    d = {}
    h = int(rng.integers(9, 14)) if big else int(rng.integers(4, 7))
    for y in range(h):
        d[(0, y, 0)] = log_block("oak")
        if big and y < h - 3:
            for p in ((1, y, 0), (0, y, 1), (1, y, 1)):
                d[p] = log_block("oak")
    lv = leaf("oak")
    if big:
        for p in ((-1, 0, 0), (2, 0, 1), (0, 0, -1), (1, 0, 2)):
            d[p] = log_block("oak")
        for k in range(5):
            a = k * 1.3 + rng.random()
            end = (int(round(math.cos(a) * rng.integers(3, 6))), h - 3 + int(rng.integers(0, 3)), int(round(math.sin(a) * rng.integers(3, 6))))
            limb(d, (0, h - 5 + int(rng.integers(0, 2)), 0), end, "oak")
            clump(d, end[0], end[1] + 1, end[2], 3.4, 2.4, lv, rng)
        clump(d, 0, h + 1, 0, 4.2, 3, lv, rng)
    else:
        clump(d, 0, h, 0, 2.6, 2.1, lv, rng)
        clump(d, int(rng.integers(-1, 2)), h - 1, int(rng.integers(-1, 2)), 2.2, 1.6, lv, rng)
    return voxels(d)

def birch(rng):
    d = {}
    h = int(rng.integers(7, 11))
    for y in range(h):
        d[(0, y, 0)] = log_block("birch")
    clump(d, 0, h - 1, 0, 2.2, 3.4, leaf("birch"), rng)
    return voxels(d)

def conifer(rng, kind="spruce", giant=False):
    d = {}
    h = int(rng.integers(30, 44)) if giant else int(rng.integers(9, 17))
    lv = leaf(kind if kind != "pine" else "spruce")
    for y in range(h):
        d[(0, y, 0)] = log_block("spruce")
        if giant and y < h - 6:
            for p in ((1, y, 0), (0, y, 1), (1, y, 1)):
                d[p] = log_block("spruce")
    if giant:
        for p in ((-1, 0, 0), (-1, 1, 0), (2, 0, 1), (0, 0, -1), (1, 0, 2), (2, 1, 0)):
            d[p] = log_block("spruce")
    start = int(h * (.45 if giant or kind == "pine" else .2))
    wide = 6.0 if giant else 3.4
    cx = cz = .5 if giant else 0
    for y in range(start, h + 2):
        f = (y - start) / (h + 1 - start)
        r = wide * (1 - f) + .8
        if (y - start) % 3 == 2:
            r *= .55
        for x in range(-7, 9):
            for z in range(-7, 9):
                q = math.hypot(x - cx, z - cz)
                if q <= r and not (q > r - .8 and rng.random() < .4):
                    d.setdefault((x, y, z), lv)
    return voxels(d)

def dead(rng):
    d = {}
    h = int(rng.integers(4, 9))
    for y in range(h):
        d[(0, y, 0)] = log_block("stripped_spruce") if False else log_block("dark_oak")
    for _ in range(3):
        a = rng.random() * 6.28; y = int(rng.integers(h // 2, h))
        limb(d, (0, y, 0), (int(round(math.cos(a) * 3)), y + 2, int(round(math.sin(a) * 3))), "dark_oak")
    return voxels(d)

def cactus(rng):
    return voxels({(0, y, 0): b("cactus", age="0") for y in range(int(rng.integers(2, 5)))})

def palm(rng):
    d = {}
    h = int(rng.integers(6, 10)); lean = rng.random() * 6.28
    for y in range(h):
        f = (y / h) ** 2 * 2.5
        d[(int(round(math.cos(lean) * f)), y, int(round(math.sin(lean) * f)))] = log_block("jungle")
    tx, tz = int(round(math.cos(lean) * 2.5)), int(round(math.sin(lean) * 2.5))
    lv = leaf("jungle")
    d[(tx, h, tz)] = lv
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        for i in range(1, 5 if dx == 0 or dz == 0 else 3):
            d[(tx + dx * i, h - (i > 2) - (i > 3), tz + dz * i)] = lv
    return voxels(d)

def bush(rng, kind="oak"):
    d = {(0, 0, 0): log_block(kind)}
    clump(d, 0, 1, 0, 1.8, 1.3, leaf(kind), rng)
    return voxels(d)

def rock(rng, mats):
    d = {}
    r = float(rng.uniform(1.2, 3.6))
    for x in range(-4, 5):
        for y in range(-2, 4):
            for z in range(-4, 5):
                if (x / r) ** 2 + (y / (r * .75)) ** 2 + (z / r) ** 2 < 1 - .35 * rng.random():
                    d[(x, y, z)] = int(mats[rng.integers(len(mats))])
    return voxels(d)

def spire(rng, mats):
    d = {}
    h = int(rng.integers(8, 24))
    for y in range(-2, h):
        r = 2.8 * (1 - y / h) + .5
        for x in range(-3, 4):
            for z in range(-3, 4):
                if math.hypot(x, z) < r:
                    d[(x, y, z)] = int(mats[rng.integers(len(mats))])
    return voxels(d)

def build_prefabs():
    rng = np.random.default_rng(77)
    many = lambda f, n=8: [f(rng) for _ in range(n)]
    return {
        "oak": many(oak), "bigoak": many(lambda r: oak(r, True), 6), "birch": many(birch), "spruce": many(conifer),
        "pine": many(lambda r: conifer(r, "pine")), "giant": many(lambda r: conifer(r, giant=True), 6),
        "dead": many(dead), "cactus": many(cactus), "palm": many(palm), "bush": many(bush),
        "bushd": many(lambda r: bush(r, "dark_oak")),
        "rock": many(lambda r: rock(r, [STONE, ANDESITE, MOSSC, COBBLE])),
        "srock": many(lambda r: rock(r, [SANDSTONE, b("smooth_sandstone")]), 6),
        "spire": many(lambda r: spire(r, [BLACK, BASALT, SMOOTHB, BLACK]), 8),
    }

# ---------------------------------------------------------------- the painted map
G = {}
def load():
    t = np.load(f"{OUT}/terrain.npz")
    for k in t.files:
        G[k] = t[k]
    G["PRE"] = build_prefabs()

def region_field(name, x, z):
    a = G[name].astype(np.float32)
    n = a.shape[0]
    cx = (x + HALF) / SIZE * n - .5; cz = (z + HALF) / SIZE * n - .5
    return ndimage.map_coordinates(a, [cz, cx], order=1, mode="nearest")

def paint(x0, z0, w):
    """Everything about a w x w window of columns whose north-west corner is world (x0, z0)."""
    pad = 24
    n = w + pad * 2
    ix = np.clip(np.arange(x0 - pad, x0 + w + pad) + HALF, 0, SIZE - 1)
    iz = np.clip(np.arange(z0 - pad, z0 + w + pad) + HALF, 0, SIZE - 1)
    H = G["H"][np.ix_(iz, ix)].astype(np.int32)
    W = G["water"][np.ix_(iz, ix)].astype(np.int32)
    R = G["river"][np.ix_(iz, ix)]
    x, z = np.meshgrid((ix - HALF).astype(np.float32), (iz - HALF).astype(np.float32))
    f = {k: region_field(k, x, z) for k in ("desert", "forest", "valley", "kingdom", "highland", "throne")}
    sm = ndimage.gaussian_filter(H.astype(np.float32), 1.5)
    gz, gx = np.gradient(sm)
    slope = np.hypot(gx, gz)
    # how far this column stands above its lowest neighbour (the height of the face you would see)
    drop = H - ndimage.minimum_filter(H, 3)
    n1 = fbm(x, z, 23, 51, 3); n2 = fbm(x, z, 90, 52, 3); n3 = fbm(x, z, 7, 53, 2); wood = fbm(x, z, 260, 54, 4)
    jit = (fbm(x, z, 31, 55, 3) - .5) * 22
    top = np.full(H.shape, GRASS, np.uint16)
    sub = np.full(H.shape, DIRT, np.uint16)
    bio = np.full(H.shape, BI["plains"], np.uint8)
    def put(mask, t, s=None):
        top[mask] = t
        if s is not None:
            sub[mask] = s
    wet = H < W
    d, fo, th = f["desert"] > .5 + (n1 - .5) * .5, f["forest"] > .45 + (n1 - .5) * .4, f["throne"] > .35 + (n1 - .5) * .35

    # ----- green country
    bio[wood > .52] = BI["forest"]
    bio[(wood > .52) & (n2 > .6)] = BI["birch_forest"]
    bio[f["valley"] > .5] = BI["meadow"]
    bio[(f["valley"] > .5) & (wood > .56)] = BI["flower_forest"]
    put((n2 > .66) & (n3 > .5), MOSS)
    put((n1 > .7) & (n3 > .52), COARSE)
    bio[fo] = BI["old_growth_pine_taiga"]
    bio[fo & (n2 > .58)] = BI["dark_forest"]
    put(fo & (n1 > .5), PODZOL)
    put(fo & (n2 > .62) & (n1 <= .5), MOSS)
    put(fo & (n3 > .66), ROOTED)
    bio[f["highland"] > .5] = BI["taiga"]
    # ----- heights
    high = H + jit
    bio[high > 128] = BI["windswept_hills"]
    bio[high > 158] = BI["grove"]
    bio[high > 186] = BI["snowy_slopes"]
    bio[high > 215] = BI["jagged_peaks"]
    put((high > 142) & (n1 > .48), PODZOL, DIRT)
    put((high > 160) & (n2 > .5), COARSE)
    # bare rock where it is steep
    rocky = (slope > .95 + (n1 - .5) * .7) | (drop >= 3)
    strata = np.where((((H + (n2 * 14).astype(np.int32)) // 3) % 5 == 0), ANDESITE, STONE)
    strata = np.where((((H + (n2 * 14).astype(np.int32)) // 4) % 6 == 3), TUFF, strata)
    put(rocky, 0)
    top[rocky] = strata[rocky]; sub[rocky] = strata[rocky]
    put(rocky & (n3 > .68) & (H < 140), MOSSC)
    put(rocky & (n3 < .3), COBBLE)
    put((slope > .6) & ~rocky & (high > 135) & (n3 > .55), GRAVEL)
    snowy = (high > 188) & (slope < 1.5 + (n1 - .5))
    put(snowy, SNOWB, SNOWB)
    put((high > 210) & (slope < 2.4) & (n2 > .45), SNOWB, SNOWB)
    put((high > 225) & (slope > 1.5) & (n3 > .6), CALCITE)

    # ----- desert
    put(d, SAND, SANDSTONE)
    bio[d] = BI["desert"]
    mesa = d & ((drop >= 3) | (slope > 1.2))
    band = np.array(BANDS, np.uint16)[((H + (n2 * 5).astype(np.int32)) // 3) % len(BANDS)]
    top[mesa] = band[mesa]; sub[mesa] = 1
    butte = d & (H > SEA + 30) & ~mesa
    put(butte, RSAND, RSANDSTONE)
    bio[mesa | butte] = BI["badlands"]
    edge = (f["desert"] > .2) & ~d
    bio[edge] = BI["savanna"]
    put(edge & (n1 > .55), COARSE)

    # ----- the dragon's throne
    put(th, 0)
    black = np.where(n1 > .56, BASALT, np.where(n1 < .4, TUFF, BLACK))
    black = np.where(n2 > .66, DEEP, black)
    black = np.where((n3 > .72) & (n2 < .5), SMOOTHB, black)
    top[th] = black[th]; sub[th] = black[th]
    bio[th] = BI["stony_peaks"]
    r = np.hypot(x - THRONE[0], z - THRONE[1])
    put(th & (np.abs(vnoise(x, z, 17, 56) - .5) < .018) & (r < 700), MAGMA)

    # ----- water's edge
    near_water = ndimage.maximum_filter((wet).astype(np.uint8), 5).astype(bool) & ~wet & (H <= W.max())
    lap = near_water & (H <= ndimage.maximum_filter(np.where(wet, W, -999), 7) + 1) & ~th & ~d & ~rocky
    put(lap & (n3 > .46), GRAVEL)
    put(lap & (n3 < .4), SAND)
    put(lap & (n2 > .6), MOSS)
    open_sea = ndimage.binary_opening(wet & (W == SEA) & ~R, iterations=5)      # ponds get no beach
    by_sea = ndimage.distance_transform_edt(~open_sea) <= 16
    shore = ~wet & (H <= SEA + 2) & ~th & (W <= SEA) & ~rocky & by_sea
    put(shore, SAND, SAND)
    bio[shore] = BI["beach"]
    # beds
    put(wet & R, GRAVEL, DIRT)
    put(wet & R & (n1 > .55), SAND)
    put(wet & R & (n1 < .38), CLAY)
    put(wet & R & (n3 > .7), MOSSC)
    bio[R] = BI["river"]
    bio[R & (H > 165)] = BI["frozen_river"]
    lake = wet & ~R & (W > SEA)
    put(lake, CLAY, DIRT); put(lake & (n1 > .5), SAND); put(lake & (n3 > .62), GRAVEL)
    sea = wet & (W == SEA) & ~R
    put(sea, SAND, SANDSTONE)
    put(sea & (H < 45) & (n2 > .48), GRAVEL, STONE)
    put(sea & (H < 34) & (n1 > .55), CLAY)
    abyss = sea & (H < 10)
    put(abyss, DEEP, DEEP)
    put(abyss & (n1 > .55), BLACK)
    put(abyss & (n2 > .62) & (n3 > .45), SCULK)
    put(abyss & (np.abs(vnoise(x, z, 29, 57) - .5) < .012), MAGMA)
    bio[sea] = BI["ocean"]
    bio[sea & (H < 25)] = BI["deep_ocean"]
    bio[sea & (H < 5)] = BI["deep_cold_ocean"]
    bio[sea & (H >= 25) & (x < -1500)] = BI["lukewarm_ocean"]
    reef = sea & (blob(x, z, 3100, 3000, 1100, 1000) > .5)
    bio[reef] = BI["warm_ocean"]

    cut = slice(pad, pad + w)
    info = dict(H=H, W=W, R=R, top=top, sub=sub, bio=bio, slope=slope, n1=n1, n2=n2, n3=n3, wood=wood,
                desert=d, forest=fo, throne=th, reef=reef, valley=f["valley"], wet=wet, rocky=rocky)
    return {k: v[cut, cut] for k, v in info.items()}

# ---------------------------------------------------------------- what grows where
def place_things(m, x0, z0, rng_seed):
    """Trees and rocks for one 512 x 512 region (plus a margin so crowns can cross its edges)."""
    size = m["H"].shape[0]
    out = {}
    def scatter(kind, step, chance, layer):
        rng = np.random.default_rng(abs(hash((x0, z0, layer))) % (2 ** 32))
        gx, gz = np.meshgrid(np.arange(0, size, step), np.arange(0, size, step))
        gx = (gx + rng.integers(0, step, gx.shape)).ravel(); gz = (gz + rng.integers(0, step, gz.shape)).ravel()
        keep = (gx < size) & (gz < size)
        gx, gz = gx[keep], gz[keep]
        p = chance[gz, gx]
        ok = rng.random(gx.size) < p
        var = rng.integers(0, 100, gx.size)
        for x, z, v in zip(gx[ok].tolist(), gz[ok].tolist(), var[ok].tolist()):
            out.setdefault((x // 16, z // 16), []).append((x, int(m["H"][z, x]) + 1, z, kind, v % len(G["PRE"][kind])))
    H, wet, slope, wood, n1, n2 = m["H"], m["wet"], m["slope"], m["wood"], m["n1"], m["n2"]
    d, fo, th, top = m["desert"], m["forest"], m["throne"], m["top"]
    soil = np.isin(top, [GRASS, MOSS, PODZOL, COARSE, ROOTED, DIRT]) & ~wet & (slope < 1.3)
    green = soil & ~d & ~th & ~fo
    low = H < 150
    # woods have thick middles, ragged edges and open country between them
    grove = ss(.49, .60, wood)
    scatter("oak", 6, green * low * grove * .75 * (n2 < .62), 1)
    scatter("birch", 6, green * low * grove * .7 * (n2 >= .58), 2)
    scatter("bigoak", 19, green * low * (grove * .55 + .035), 3)
    scatter("oak", 23, green * low * (1 - grove) * .22, 4)
    scatter("bush", 8, green * low * (ss(.42, .5, wood) - grove * .7) * .5, 5)
    scatter("spruce", 6, soil * ~fo * ~th * ~d * (H >= 112) * (H < 178) * ss(.40, .55, wood) * .7, 6)
    scatter("pine", 9, soil * ~fo * ~th * ~d * (H >= 90) * (H < 165) * ss(.45, .56, n2) * .45, 7)
    # the old forest
    scatter("giant", 13, (fo & soil & low) * ss(.40, .52, wood) * .8, 8)
    scatter("spruce", 8, (fo & soil) * .45, 9)
    scatter("bigoak", 17, (fo & soil & low) * ss(.45, .6, n1) * .6, 10)
    scatter("bushd", 7, (fo & soil) * .35, 11)
    scatter("dead", 26, (fo & soil) * .12, 12)
    # dry places
    sand = d & ~wet & (slope < .8)
    scatter("cactus", 17, sand * np.where(top == SAND, .16, .08), 13)
    scatter("srock", 47, sand * .22, 14)
    scatter("dead", 41, ((top == COARSE) & ~d & ~wet) * .3, 15)
    scatter("palm", 13, ((top == SAND) & ~wet & (H <= SEA + 3) & ~d & (m["W"] <= SEA)) * ss(.5, .62, n2) * .5, 16)
    scatter("rock", 29, (~wet & ~d & ~th & (slope > .35) & (slope < 1.2)) * np.where(H > 115, .35, .09), 17)
    scatter("spire", 27, (th & ~wet & (slope < 1.6)) * .22, 18)
    scatter("dead", 17, (th & ~wet & (H < 140)) * .2, 19)
    return out

FLOWERS = [["dandelion", "poppy"], ["cornflower", "oxeye_daisy"], ["azure_bluet", "allium"], ["red_tulip", "orange_tulip"], ["lily_of_the_valley", "oxeye_daisy"]]
def plant_tables():
    return (b("short_grass"), b("fern"), [[b(n) for n in g] for g in FLOWERS],
            b("dead_bush"), b("seagrass"), b("kelp_plant"), b("kelp", age="20"),
            [b(n + "_coral_block") for n in ("tube", "brain", "bubble", "fire", "horn")],
            b("tall_grass", half="lower"), b("tall_grass", half="upper"), b("lily_pad"),
            b("short_dry_grass"), b("firefly_bush"))
PLANTS = plant_tables()

# ---------------------------------------------------------------- NBT
class Byte(int): pass
class Long(int): pass
class Float(float): pass
def nbt_str(s):
    e = s.encode(); return struct.pack(">H", len(e)) + e
def tag_of(v):
    if isinstance(v, Byte): return 1
    if isinstance(v, Long): return 4
    if isinstance(v, int): return 3
    if isinstance(v, Float): return 5
    if isinstance(v, float): return 6
    if isinstance(v, str): return 8
    if isinstance(v, list): return 9
    if isinstance(v, dict): return 10
    if isinstance(v, np.ndarray): return 12 if v.dtype.itemsize == 8 else 11
def payload(v, o):
    t = tag_of(v)
    if t == 1: o.write(struct.pack(">b", v))
    elif t == 3: o.write(struct.pack(">i", v))
    elif t == 4: o.write(struct.pack(">q", v))
    elif t == 5: o.write(struct.pack(">f", v))
    elif t == 6: o.write(struct.pack(">d", v))
    elif t == 8: o.write(nbt_str(v))
    elif t == 9:
        o.write(struct.pack(">bi", tag_of(v[0]) if v else 0, len(v)))
        for x in v: payload(x, o)
    elif t == 10:
        for k, x in v.items():
            o.write(bytes([tag_of(x)]) + nbt_str(k)); payload(x, o)
        o.write(b"\0")
    elif t == 11:
        o.write(struct.pack(">i", v.size)); o.write(v.astype(">i4").tobytes())
    elif t == 12:
        o.write(struct.pack(">i", v.size)); o.write(v.astype(">i8").tobytes())
def nbt(root):
    o = io.BytesIO(); o.write(b"\x0a\0\0"); payload(root, o); return o.getvalue()
def pack(idx, bits):
    per = 64 // bits
    n = (idx.size + per - 1) // per
    a = np.zeros(n * per, np.uint64); a[:idx.size] = idx
    a = a.reshape(n, per) << (np.arange(per, dtype=np.uint64) * np.uint64(bits))
    return np.bitwise_or.reduce(a, axis=1).view(np.int64)

# ---------------------------------------------------------------- chunks
YS = np.arange(-64, 320)[:, None, None]
ORES = [("coal_ore", 0, 160, 14), ("iron_ore", -30, 80, 11), ("copper_ore", 0, 90, 6), ("gold_ore", -60, 30, 3),
        ("redstone_ore", -62, 16, 5), ("lapis_ore", -40, 30, 2), ("diamond_ore", -62, 0, 2)]
ORE_IDS = [(b(n), lo, hi, c) for n, lo, hi, c in ORES]

def chunk(m, things, li, lj, wx, wz):
    """li, lj: chunk inside the region window; wx, wz: its world chunk position."""
    sl = (slice(lj * 16, lj * 16 + 16), slice(li * 16, li * 16 + 16))
    hh = m["H"][sl]; ww = m["W"][sl]; top = m["top"][sl]; sub = m["sub"][sl]; bio = m["bio"][sl]
    cr = np.random.default_rng((wx + 1000) * 4000 + wz + 1000)
    a = np.zeros((384, 16, 16), np.uint16)
    a[:64] = DEEP
    a[64:] = STONE
    for ore, lo, hi, cnt in ORE_IDS:
        for _ in range(cnt):
            y, z, x = cr.integers(lo + 64, hi + 64), cr.integers(0, 14), cr.integers(0, 14)
            v = a[y:y + 2, z:z + 3, x:x + 2]
            v[cr.random(v.shape) < .6] = ore
    a[YS > hh] = 0
    a = np.where((YS <= hh) & (YS > hh - 4), sub, a)
    # banded cliffs in the desert (marked with sub == 1)
    banded = sub == 1
    if banded.any():
        lut = np.array([BANDS[(y // 3) % len(BANDS)] for y in range(-64, 320)], np.uint16)[:, None, None]
        a = np.where((YS <= hh) & (YS > hh - 40) & banded, lut, a)
    a = np.where(YS == hh, top, a)
    a[0] = BED
    a = np.where((YS > hh) & (YS <= ww), WATER, a).astype(np.uint16)
    # the lava heart of the throne
    wxs = wx * 16 + np.arange(16)[None, :]; wzs = wz * 16 + np.arange(16)[:, None]
    lava = np.hypot(wxs - THRONE[0], wzs - THRONE[1]) < 165
    if lava.any():
        rim = int(G["lava_level"])
        a = np.where((YS > hh) & (YS <= rim) & lava, LAVA, a).astype(np.uint16)

    zz, xx = np.indices((16, 16))
    short, fern, flowers, dry, seagrass, kelp, kelp_top, coral, tall_lo, tall_hi, pad, drygrass, firefly = PLANTS
    roll = cr.random((16, 16)); pick = cr.integers(0, 1000, (16, 16))
    yi = hh + 65
    n1, n2, n3 = m["n1"][sl], m["n2"][sl], m["n3"][sl]
    wet = m["wet"][sl]
    keep_off = G.get("clear")
    free = ~wet & (yi < 383) & ~m["keep_off"][sl]
    def plant(mask, choices):
        ch = np.array(choices, np.uint16)
        a[yi[mask], zz[mask], xx[mask]] = ch[pick[mask] % len(ch)]
    grassy = free & (top == GRASS)
    forest = m["forest"][sl]
    valley = m["valley"][sl] > .5
    plant(grassy & ~forest & (roll < np.where(n2 > .5, .34, .10)), [short])
    tall = grassy & ~forest & (roll < .09) & (n1 > .56)
    a[yi[tall], zz[tall], xx[tall]] = tall_lo
    a[np.minimum(yi[tall] + 1, 383), zz[tall], xx[tall]] = tall_hi
    patch = (n1 > np.where(valley, .56, .66))
    group = flowers[(wx * 7 + wz * 13) // 5 % len(flowers)]
    plant(grassy & patch & (roll > .34) & (roll < .52), group)
    plant(free & forest & np.isin(top, [GRASS, PODZOL, MOSS]) & (roll < .30), [fern, fern, fern, short])
    plant(free & (top == MOSS) & ~forest & (roll < .12), [short, fern])
    plant(free & m["desert"][sl] & np.isin(top, [SAND, RSAND]) & (roll < .008), [dry, drygrass])
    plant(free & (top == COARSE) & (roll < .10), [drygrass, dry])
    plant(grassy & (ww > SEA) & (roll > .97), [firefly])
    plant(free & (top == SNOWB), [SNOW])
    # in the water
    depth = ww - hh
    swim = wet & (depth >= 2) & (hh > -40)
    plant_w = swim & (roll < np.where(n2 > .5, .22, .05))
    a[yi[plant_w], zz[plant_w], xx[plant_w]] = seagrass
    weed = wet & (depth >= 8) & (ww == SEA) & (hh > 8) & (n1 > .6) & (roll > .9)
    for z_, x_ in zip(*np.nonzero(weed)):
        h_ = int(hh[z_, x_]); tall_ = int(min(depth[z_, x_] - 2, 4 + pick[z_, x_] % 14))
        a[h_ + 65:h_ + 64 + tall_, z_, x_] = kelp
        a[h_ + 64 + tall_, z_, x_] = kelp_top
    reef = m["reef"][sl] & wet & (depth >= 3)
    cor = reef & (n3 > .62) & (roll < .5)
    a[yi[cor], zz[cor], xx[cor]] = np.array(coral, np.uint16)[(pick[cor] // 7) % 5]
    lily = wet & (depth <= 3) & (ww > SEA) & (ww < 100) & (n2 > .6) & (roll > .9)
    a[np.minimum(ww[lily] + 65, 383), zz[lily], xx[lily]] = pad

    # trees, rocks: any whose crown reaches into this chunk
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            for tx, ty, tz, kind, v in things.get((li + di, lj + dj), ()):
                keys, vals = G["PRE"][kind][v]
                x = keys[:, 0] + tx - li * 16; y = keys[:, 1] + ty + 64; z = keys[:, 2] + tz - lj * 16
                ok = (x >= 0) & (x < 16) & (z >= 0) & (z < 16) & (y > 0) & (y < 384)
                if not ok.any():
                    continue
                x, y, z, vv = x[ok], y[ok], z[ok], vals[ok]
                cur = a[y, z, x]
                solid = kind in ("rock", "srock", "spire")
                w = (cur == 0) | np.isin(cur, [short, fern, SNOW, tall_lo, tall_hi]) | (solid & (cur != WATER))
                a[y[w], z[w], x[w]] = vv[w]
    for (x_, y_, z_), state in G.get("over", {}).get((wx, wz), {}).items():
        if -64 <= y_ < 320:
            a[y_ + 64, z_ & 15, x_ & 15] = state
    if keep_off is not None:
        # meadow plants back over the settlement ground
        yy_ = np.minimum(yi, 383)
        lawn = m["keep_off"][sl] & ~wet & (top == GRASS) & (a[yy_, zz, xx] == 0) & (a[yy_ - 1, zz, xx] == GRASS)
        r2 = cr.random((16, 16))
        plant(lawn & (r2 < .24), [short])
        plant(lawn & (r2 >= .24) & (r2 < .31), flowers[(wx + wz) % len(flowers)])
        tl = lawn & (r2 >= .31) & (r2 < .34) & (a[np.minimum(yi + 1, 383), zz, xx] == 0)
        a[yi[tl], zz[tl], xx[tl]] = tall_lo
        a[np.minimum(yi[tl] + 1, 383), zz[tl], xx[tl]] = tall_hi
    chests = landmarks.stamp(a, hh, wx, wz)
    bes = list(G.get("be", {}).get((wx, wz), [])) + [
        {"id": "minecraft:chest", "x": x_, "y": y_, "z": z_, "LootTable": "minecraft:chests/end_city_treasure"} for x_, y_, z_ in chests]
    bc = bio[2::4, 2::4]
    u, inv = np.unique(np.broadcast_to(bc, (4, 4, 4)), return_inverse=True)
    biomes = {"palette": ["minecraft:" + BIOMES[i] for i in u.tolist()]}
    if len(u) > 1:
        biomes["data"] = pack(inv.ravel(), max(1, (len(u) - 1).bit_length()))
    secs = []
    for s in range(24):
        v = a[s * 16:s * 16 + 16].ravel()
        if (v == v[0]).all():
            u, inv = v[:1], None
        else:
            u, inv = np.unique(v, return_inverse=True)
        pal = []
        for i in u.tolist():
            name, props = BLOCKS[i]
            e = {"Name": "minecraft:" + name}
            if props:
                e["Properties"] = dict(props)
            pal.append(e)
        bs = {"palette": pal}
        if inv is not None:
            bs["data"] = pack(inv.ravel(), max(4, (len(u) - 1).bit_length()))
        secs.append({"Y": Byte(s - 4), "block_states": bs, "biomes": biomes})
    return nbt({"DataVersion": 4671, "xPos": wx, "yPos": -4, "zPos": wz, "Status": "minecraft:full",
                "LastUpdate": Long(0), "InhabitedTime": Long(0), "isLightOn": Byte(0), "sections": secs, "block_entities": bes})

def window(a, x0, z0):
    ix = np.clip(np.arange(x0, x0 + 512) + HALF, 0, SIZE - 1)
    iz = np.clip(np.arange(z0, z0 + 512) + HALF, 0, SIZE - 1)
    return a[np.ix_(iz, ix)]

def region(job):
    rx, rz = job
    x0, z0 = rx * 512, rz * 512
    m = paint(x0, z0, 512)
    things = place_things(m, x0, z0, 0)
    keep_off = G.get("clear")
    if keep_off is not None:
        for key, items in things.items():
            things[key] = [t for t in items if not keep_off[min(max(t[2] + z0 + HALF, 0), SIZE - 1), min(max(t[0] + x0 + HALF, 0), SIZE - 1)]]
    m["keep_off"] = np.zeros((512, 512), bool) if keep_off is None else window(keep_off, x0, z0)
    loc = bytearray(4096); ts = bytearray(4096); body = bytearray(); sector = 2; n = 0
    for lz in range(32):
        for lx in range(32):
            wx, wz = rx * 32 + lx, rz * 32 + lz
            if not (-313 <= wx < 313 and -313 <= wz < 313):
                continue
            data = zlib.compress(chunk(m, things, lx, lz, wx, wz), 6)
            rec = struct.pack(">iB", len(data) + 1, 2) + data
            cnt = (len(rec) + 4095) // 4096
            body += rec + b"\0" * (cnt * 4096 - len(rec))
            i = 4 * (lx + lz * 32)
            loc[i:i + 4] = struct.pack(">I", (sector << 8) | cnt)
            ts[i:i + 4] = struct.pack(">I", int(time.time()))
            sector += cnt; n += 1
    with open(f"{OUT}/world/region/r.{rx}.{rz}.mca", "wb") as f:
        f.write(loc + ts + body)
    return n

def write_entities(world):
    """People and animals, in the separate entity region files."""
    chunks = {}
    ids = np.random.default_rng(99)
    for x, y, z, kind, extra in G.get("ents", []):
        ent = {"id": "minecraft:" + kind, "Pos": [x + .5, float(y), z + .5], "Motion": [0.0, 0.0, 0.0],
               "Rotation": [Float(ids.uniform(-180, 180)), Float(0)], "OnGround": Byte(1), "PersistenceRequired": Byte(1),
               "UUID": ids.integers(-2**31, 2**31 - 1, 4).astype(np.int32)}
        ent.update(extra)
        chunks.setdefault((x >> 4, z >> 4), []).append(ent)
    regions = {}
    for c, ents in chunks.items():
        regions.setdefault((c[0] >> 5, c[1] >> 5), {})[c] = ents
    os.makedirs(f"{world}/entities", exist_ok=True)
    for (rx, rz), cs in regions.items():
        loc = bytearray(4096); ts = bytearray(4096); body = bytearray(); sector = 2
        for (cx, cz), ents in cs.items():
            data = zlib.compress(nbt({"DataVersion": 4671, "Position": np.array([cx, cz], np.int32), "Entities": ents}))
            rec = struct.pack(">iB", len(data) + 1, 2) + data
            cnt = (len(rec) + 4095) // 4096
            body += rec + b"\0" * (cnt * 4096 - len(rec))
            i = 4 * ((cx & 31) + (cz & 31) * 32)
            loc[i:i + 4] = struct.pack(">I", (sector << 8) | cnt)
            ts[i:i + 4] = struct.pack(">I", int(time.time()))
            sector += cnt
        with open(f"{world}/entities/r.{rx}.{rz}.mca", "wb") as f:
            f.write(loc + ts + body)

def level_dat(world, spawn):
    flat = {"type": "minecraft:flat", "settings": {"biome": "minecraft:the_void", "features": Byte(0), "lakes": Byte(0),
            "layers": [{"block": "minecraft:air", "height": 1}], "structure_overrides": []}}
    noise = lambda dim, src: {"type": dim, "generator": {"type": "minecraft:noise", "settings": src[0], "biome_source": src[1]}}
    data = {"DataVersion": 4671, "version": 19133, "LevelName": NAME,
            "Version": {"Id": 4671, "Name": "1.21.11", "Series": "main", "Snapshot": Byte(0)},
            "GameType": 1, "Difficulty": Byte(2), "hardcore": Byte(0), "allowCommands": Byte(1), "initialized": Byte(1),
            "Time": Long(1000), "DayTime": Long(1000), "LastPlayed": Long(int(time.time() * 1000)),
            "spawn": {"dimension": "minecraft:overworld", "pos": np.array(spawn, np.int32), "yaw": Float(180), "pitch": Float(0)},
            "DataPacks": {"Enabled": ["vanilla", "file/world_border"], "Disabled": []},
            "WorldGenSettings": {"seed": Long(2212), "generate_features": Byte(0), "bonus_chest": Byte(0), "dimensions": {
                "minecraft:overworld": {"type": "minecraft:overworld", "generator": flat},
                "minecraft:the_nether": noise("minecraft:the_nether", ("minecraft:nether", {"type": "minecraft:multi_noise", "preset": "minecraft:nether"})),
                "minecraft:the_end": noise("minecraft:the_end", ("minecraft:end", {"type": "minecraft:the_end"}))}}}
    with gzip.open(f"{world}/level.dat", "wb") as f:
        f.write(nbt({"Data": data}))
    dp = f"{world}/datapacks/world_border"
    os.makedirs(f"{dp}/data/panch/function", exist_ok=True)
    os.makedirs(f"{dp}/data/minecraft/tags/function", exist_ok=True)
    json.dump({"pack": {"description": "10000 border", "min_format": [94, 1], "max_format": [94, 1]}}, open(f"{dp}/pack.mcmeta", "w"))
    open(f"{dp}/data/panch/function/load.mcfunction", "w").write("worldborder center 0 0\nworldborder set 10000\n")
    json.dump({"values": ["panch:load"]}, open(f"{dp}/data/minecraft/tags/function/load.json", "w"))

def start_point():
    """A dry, level, grassy spot in the first valley."""
    H, W = G["H"], G["water"]
    for r in range(0, 600, 12):
        for k in range(24):
            x = int(150 + r * math.cos(k * .262)); z = int(1450 + r * math.sin(k * .262))
            win = H[z + HALF - 6:z + HALF + 7, x + HALF - 6:x + HALF + 7]
            if (win >= W[z + HALF, x + HALF]).all() and int(win.max()) - int(win.min()) <= 2:
                return [x, int(H[z + HALF, x + HALF]) + 1, z]
    return [150, int(H[1450 + HALF, 150 + HALF]) + 2, 1450]

if __name__ == "__main__":
    load()
    # lava fills the throne's hollow to just under its lowest rim
    ang = np.linspace(0, 6.283, 200)
    ring = [G["H"][int(THRONE[1] + 165 * math.sin(a)) + HALF, int(THRONE[0] + 165 * math.cos(a)) + HALF] for a in ang]
    G["lava_level"] = int(min(ring)) - 1
    import build, views
    sites = build.apply(G, sys.modules[__name__])
    json.dump(sites, open(f"{OUT}/sites.json", "w"))
    landmarks.load(b)
    os.makedirs(f"{OUT}/world/region", exist_ok=True)
    areas = [tuple(int(v) for v in s.split(",")) for s in sys.argv[2:]]
    if os.environ.get("PHOTOS"):
        areas = views.settlement_views(G["H"], sites, f"{OUT}/views.txt")
    if areas:
        jobs = sorted({(rx, rz) for x, z, r in areas
                       for rx in range((x - r) // 512, (x + r) // 512 + 1) for rz in range((z - r) // 512, (z + r) // 512 + 1)
                       if -10 <= rx < 10 and -10 <= rz < 10})
    else:
        jobs = [(rx, rz) for rx in range(-10, 10) for rz in range(-10, 10)]
    t = time.time(); total = 0
    with Pool(os.cpu_count()) as p:
        for i, n in enumerate(p.imap_unordered(region, jobs)):
            total += n
            if i % 10 == 9 or i == len(jobs) - 1:
                print(i + 1, "/", len(jobs), "regions", total, "chunks", int(time.time() - t), "s", flush=True)
    spawn = start_point()
    print("over", len(G["over"]), "chunks")
    level_dat(f"{OUT}/world", spawn)
    write_entities(f"{OUT}/world")
    print("spawn", spawn)
