"""The other civilizations: mountain, desert, forest, harbour, the drowned city and the first hamlet."""
import math
import numpy as np
from scipy import ndimage
import build as B
import detail as D

VIEWS, AREAS, PLACES = [], [], {}

def h(x, z):
    return max(B.ground(x, z), B.SEA)

def view(name, x, y, z, tx, ty, tz):
    yaw = math.degrees(math.atan2(-(tx - x), tz - z))
    pitch = math.degrees(math.atan2(y - ty, math.hypot(tx - x, tz - z)))
    VIEWS.append(f"{name} {x} {y} {z} {yaw:.0f} {pitch:.0f}")

def S(n, **p):
    return B.S(n, **p)

def put(x, y, z, s):
    B.put(x, y, z, s)

def chest(x, y, z, table, facing="south"):
    put(x, y, z, S("chest", facing=facing, type="single", waterlogged="false"))
    B.block_entity(x, y, z, {"id": "minecraft:chest", "LootTable": "minecraft:chests/" + table})

def pick(cx, cz, r, size=90, lo=64, hi=250, st=8):
    """The flattest dry spot near (cx, cz) with ground between lo and hi."""
    xs = np.arange(cx - r, cx + r + 1, st); zs = np.arange(cz - r, cz + r + 1, st)
    ix = np.clip(xs + B.HALF, 0, 9999); iz = np.clip(zs + B.HALF, 0, 9999)
    g = B.H[np.ix_(iz, ix)].astype(np.float32)
    wet = (B.H[np.ix_(iz, ix)] < B.W[np.ix_(iz, ix)]).astype(np.float32)
    k = max(3, size // st)
    rough = ndimage.maximum_filter(g, k) - ndimage.minimum_filter(g, k)
    share = ndimage.uniform_filter(wet, k)
    X, Z = np.meshgrid(xs, zs)
    score = -rough - share * 300 - np.hypot(X - cx, Z - cz) * .006
    score[(wet > 0) | (g < lo) | (g > hi)] = -1e9
    j, i = np.unravel_index(np.argmax(score), score.shape)
    return int(xs[i]), int(zs[j])

def smooth_ground(cx, cz, R, mix=.65):
    g = B.ground(cx, cz)
    sl = (slice(cz - R + B.HALF, cz + R + 1 + B.HALF), slice(cx - R + B.HALF, cx + R + 1 + B.HALF))
    sub = B.H[sl]; dry = sub >= B.W[sl]
    sm = ndimage.gaussian_filter(np.where(dry, sub, g).astype(np.float32), 9)
    yy, xx = np.ogrid[-R:R + 1, -R:R + 1]
    t = np.clip((R - np.hypot(xx, yy)) / 24, 0, 1)
    sub[dry] = np.round(sub * (1 - t) + (sm * mix + g * (1 - mix)) * t)[dry].astype(sub.dtype)

def lane(cx, cz, ang, half, bend=9, phase=0.0):
    ux, uz = math.cos(ang), math.sin(ang)
    out = []
    for t in range(-half, half + 1):
        k = math.sin(t / 24 + phase) * bend
        out.append((int(round(cx + ux * t - uz * k)), int(round(cz + uz * t + ux * k))))
    return out

def border(cx, cz, reach, rng, color, towers=4):
    for a in np.linspace(0, 2 * math.pi, int(reach * 6.28 / 120), endpoint=False):
        x, z = int(cx + reach * math.cos(a)), int(cz + reach * math.sin(a))
        if abs(x) < 4800 and abs(z) < 4800:
            B.boundary_stone(x, z, color)
    for a in np.linspace(.7, 2 * math.pi + .7, towers + 1)[:-1]:
        for r in np.arange(reach - 20, reach - 150, -15):
            x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
            if abs(x) < 4800 and abs(z) < 4800 and B.dry_and_flat((x - 6, z - 6, x + 6, z + 6), 7):
                B.watchtower(x, z, rng, color)
                break

def hamlet(cx, cz, rng, style, idx, houses=14, animals=("sheep", "chicken"), trees=20, crops=True):
    """A small village: two lanes, homes, a well, plots and people."""
    smooth_ground(cx, cz, 60, .8)
    a = rng.random() * 3.14
    main = lane(cx, cz, a, 48, 8, idx)
    side = lane(cx, cz, a + 1.57, 32, 5, idx + 2)
    B.road(main, rng, 2)
    B.road(side, rng, 1, lamps=False)
    boxes = []
    wx, wz = cx + 9, cz + 9
    B.well(wx, wz, rng); boxes.append((wx - 4, wz - 4, wx + 4, wz + 4))
    n = B.houses_along(main, boxes, rng, style, 2, .9, houses) + B.houses_along(side, boxes, rng, style, 1, .9, 6)
    n += D.infill(cx, cz, 48, rng, style, boxes, 700, 8)
    if crops:
        made = 0
        for _ in range(70):
            if made >= 5:
                break
            ang, r = rng.random() * 6.28, rng.uniform(45, 85)
            fw, fd = int(rng.integers(10, 18)), int(rng.integers(10, 18))
            x, z = int(cx + r * math.cos(ang)), int(cz + r * math.sin(ang))
            box = (x - 2, z - 2, x + fw + 2, z + fd + 2)
            if B.free(boxes, box) and B.off_road(box) and B.dry_and_flat(box, 6) and B.field(x, z, fw, fd, rng, ["wheat", "carrots", "potatoes"][rng.integers(3)]):
                boxes.append(box); made += 1
    D.pens(cx, cz, rng, boxes, animals, 22, 70)
    near = [c for c in B.ROAD if math.hypot(c[0] - cx, c[1] - cz) < 50]
    D.roadside(near, rng, 30)
    D.scatter_trees(cx, cz, 8, 70, rng, boxes, 300, trees)
    D.populate(near, rng, 12, (("cat", 2), ("chicken", 3)))
    return n

def mountain_site(st=10):
    """A shelf among high peaks: level enough to build on, with mountains standing over it."""
    xs = np.arange(-2600, 900, st); zs = np.arange(-3900, -2500, st)
    sl = np.ix_(zs + B.HALF, xs + B.HALF)
    g = B.H[sl].astype(np.float32); wet = (g < B.W[sl]).astype(np.float32)
    rough = ndimage.maximum_filter(g, 17) - ndimage.minimum_filter(g, 17)
    share = ndimage.uniform_filter(wet, 17)
    peaks = ndimage.maximum_filter(g, 71)
    score = np.minimum(peaks - g, 110) - rough * 2.2 - share * 250
    score[(wet > 0) | (g < 85) | (g > 165)] = -1e9
    j, i = np.unravel_index(np.argmax(score), score.shape)
    print("mountain site ground", g[j, i], "peaks", peaks[j, i], "rough", rough[j, i])
    return int(xs[i]), int(zs[j])

# ================================================================ Himgiri, the mountain kingdom
def himgiri(rng):
    cx, cz = mountain_site()
    stone = [S("stone_bricks"), S("cobblestone"), S("andesite"), S("cobbled_deepslate")]
    style = dict(fill=[S("spruce_planks"), S("stripped_spruce_wood", axis="y"), S("spruce_planks"), S("calcite")],
                 post="spruce_log", base=stone, floor="spruce_planks", roofs=["slate", "spruce", "slate"])
    smooth_ground(cx, cz, 110, .8)
    boxes = []
    # the hill fort: ring wall, four towers, the chief's hall
    fx, fz = cx, cz - 48
    fy = B.ground(fx, fz) + 9
    B.level_pad(fx - 27, fz - 25, fx + 27, fz + 25, fy, 14)
    B.clear(fx - 40, fz - 38, fx + 40, fz + 38)
    pts = [(fx - 25, fz - 23), (fx + 25, fz - 23), (fx + 25, fz + 23), (fx - 25, fz + 23)]
    B.curtain_wall(pts, rng, 6, [(fx, fz + 23)])
    for p in pts:
        B.round_tower(p[0], p[1], 4, fy, 13, rng, "deepslate_tile", "blue")
    B.gatehouse(fx, fz + 23, "south", rng, "blue")
    B.hall(fx, fz - 4, "south", 13, 23, rng, "spruce", "blue", 8)
    for i in range(0, 14):
        z = fz + 27 + i
        for a in range(-2, 3):
            y = max(fy - i, B.ground(fx + a, z))
            put(fx + a, y, z, B.stair("stone_brick", "north"))
            for yy in range(B.ground(fx + a, z), y):
                put(fx + a, yy, z, S("cobblestone"))
            for yy in range(y + 1, y + 4):
                put(fx + a, yy, z, 0)
    boxes.append((fx - 34, fz - 31, fx + 34, fz + 42))
    main = lane(cx, cz + 22, 0, 85, 10)
    low = lane(cx, cz + 62, .05, 70, 8, 2)
    link = [(cx, cz + t) for t in range(0, 66)]
    for p, w in ((main, 2), (low, 2), (link, 2)):
        B.road(p, rng, w, paved=True)
    B.well(cx + 10, cz + 36, rng); boxes.append((cx + 6, cz + 32, cx + 14, cz + 40))
    n = 0
    for p in (main, low):
        n += B.houses_along(p, boxes, rng, style, 2, .95, 30)
    n += D.infill(cx, cz + 40, 75, rng, style, boxes, 1500, 20)
    D.pens(cx, cz + 40, rng, boxes, ("sheep", "goat", "sheep"), 60, 110)
    near = [c for c in B.ROAD if math.hypot(c[0] - cx, c[1] - cz - 40) < 90]
    D.roadside(near, rng, 60)
    for p in (main, low):                       # lines of prayer flags
        D.festoon(p, rng, 26)
    D.scatter_trees(cx, cz + 30, 40, 110, rng, boxes, 500, 30)
    D.populate(near, rng, 30, (("goat", 6), ("cat", 2)))
    chest(fx, B.ground(fx, fz - 13) + 1, fz - 13, "stronghold_library")
    border(cx, cz, 330, rng, "blue")
    AREAS.append((cx, cz, 380))
    # look from the lowest side so the peaks stand behind the town
    a = min(np.linspace(0, 6.28, 16, endpoint=False), key=lambda a: max(h(int(cx + r * math.cos(a)), int(cz + r * math.sin(a))) for r in (60, 110, 160)))
    ex, ez = int(cx + 140 * math.cos(a)), int(cz + 140 * math.sin(a))
    view("himgiri_air", ex, max(h(cx, cz) + 55, h(ex, ez) + 30), ez, cx, h(cx, cz) + 14, cz)
    view("himgiri_lane", main[35][0], h(*main[35]) + 5, main[35][1], main[70][0], h(*main[70]) + 3, main[70][1])
    print("himgiri", (cx, cz), "houses", n, flush=True)
    return (cx, cz), (cx, cz + 100)

# ================================================================ Marusthal, the desert kingdom
def adobe(x, z, front, w, d, rng):
    """Flat-roofed sandstone house with a parapet, awning and roof garden."""
    fr = B.Frame(x, z, B.ground(x, z) + 1, front, w, d)
    B.level_pad(*fr.box(1), fr.y - 1, 3)
    B.clear(*fr.box(2))
    body = S(["sandstone", "cut_sandstone", "smooth_sandstone", "terracotta", "white_terracotta", "orange_terracotta"][rng.integers(6)])
    floors = 1 + int(rng.random() < .55)
    top = 4 * floors
    for u in range(w):
        for v in range(d):
            x_, z_ = fr.world(u, v)
            for y in range(B.ground(x_, z_), fr.y):
                put(x_, y, z_, S("sandstone"))
            edge = u in (0, w - 1) or v in (0, d - 1)
            corner = u in (0, w - 1) and v in (0, d - 1)
            for y in range(0, top + 4):
                st = 0
                if y < top and edge:
                    st = S("chiseled_sandstone") if corner and y == top - 1 else S("cut_sandstone") if corner else body
                elif y in (top - 1, 3):
                    st = S("spruce_planks") if y == 3 else S("smooth_sandstone")
                elif y == top and edge:
                    st = B.wall_block("sandstone", ()) if (u + v) % 2 == 0 else S("cut_sandstone")
                fr.set(u, y, v, st)
    for fl in range(floors):
        for u in range(2, w - 2, 2):
            for v in (0, d - 1):
                fr.set(u, fl * 4 + 1, v, B.fence("acacia", ()))
                if v == 0:
                    fr.set(u, fl * 4 + 2, -1, B.trapdoor("acacia", fr.dir("front"), "bottom", False))
        for v in range(2, d - 2, 3):
            for u in (0, w - 1):
                fr.set(u, fl * 4 + 1, v, B.fence("acacia", ()))
    if floors == 2:
        for v in range(1, d - 1):              # ladder to the upper floor
            pass
        for y in range(0, 7):
            fr.set(1, y, d - 2, S("ladder", facing=fr.dir("front"), waterlogged="false"))
    du = w // 2
    B.door(fr, du, 0, 0, "acacia")
    col = ["red", "orange", "yellow", "cyan", "white", "magenta"][rng.integers(6)]
    for u in range(du - 2, du + 3):            # striped awning
        x_, z_ = fr.world(u, -1)
        D.put_free(x_, fr.y + 3, z_, S((col if u % 2 else "white") + "_wool"))
        x_, z_ = fr.world(u, -2)
        D.put_free(x_, fr.y + 2, z_, S((col if u % 2 else "white") + "_carpet") if False else B.slab("acacia", "top"))
    for u in (du - 2, du + 2):
        x_, z_ = fr.world(u, -2)
        for y in (0, 1):
            D.put_free(x_, fr.y + y, z_, B.fence("acacia", ()))
    for u in (du - 2, du + 2, 1, w - 2):
        x_, z_ = fr.world(u, -1)
        D.put_free(x_, fr.y, z_, S(["decorated_pot", "barrel", "composter"][rng.integers(3)]))
    for _ in range(4):                         # roof clutter
        u, v = int(rng.integers(1, w - 1)), int(rng.integers(1, d - 1))
        fr.set(u, top, v, [S("decorated_pot"), B.leaves("azalea"), S("potted_cactus"), S("barrel", facing="up", open="false"), B.log_("hay_block")][rng.integers(5)])
    fr.set(du, 2, d // 2, B.lantern(True))
    B.bed(fr, w - 2, 1, 0, "orange")
    fr.set(1, 0, 1, S("barrel", facing="up", open="false"))

def dome(cx, y, cz, r, mat="cut_copper", cap=True):
    for dx in range(-r, r + 1):
        for dy in range(0, r + 1):
            for dz in range(-r, r + 1):
                q = math.sqrt(dx * dx + dy * dy + dz * dz)
                if q <= r + .45:
                    put(cx + dx, y + dy, cz + dz, S(mat) if q > r - .75 or dy == 0 and q > r - 1.5 else 0)
    if cap:
        put(cx, y + r + 1, cz, B.wall_block("sandstone", ()))
        put(cx, y + r + 2, cz, S("gold_block"))
        put(cx, y + r + 3, cz, B.fence("acacia", ()))

def minaret(x, z, base, height):
    B.clear(x - 4, z - 4, x + 4, z + 4)
    for y in range(B.ground(x, z), base + height):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if abs(dx) + abs(dz) <= 3:
                    band = (y - base) % 7 == 6
                    put(x + dx, y, z + dz, S("chiseled_sandstone" if band else "smooth_sandstone") if abs(dx) + abs(dz) >= 2 else 0)
    top = base + height
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if abs(dx) + abs(dz) <= 4:
                put(x + dx, top, z + dz, S("cut_sandstone"))
                if abs(dx) + abs(dz) == 4:
                    put(x + dx, top + 1, z + dz, B.wall_block("sandstone", ()))
    for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        for y in range(1, 4):
            put(x + dx, top + y, z + dz, B.fence("acacia", ()))
    dome(x, top + 4, z, 3)
    put(x, top + 3, z, B.lantern(True))

def palm(x, z, rng):
    g = B.ground(x, z)
    n = int(rng.integers(5, 9))
    for y in range(1, n + 1):
        put(x, g + y, z, B.log_("jungle_log"))
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in range(1, 5):
            put(x + dx * k, g + n + (1 if k < 3 else 0 if k == 3 else -1), z + dz * k, B.leaves("jungle"))
    put(x, g + n + 1, z, B.leaves("jungle"))

def marusthal(rng):
    cx, cz = pick(-3050, -300, 700, 220, 64, 110)
    smooth_ground(cx, cz, 140, .85)
    B.clear(cx - 120, cz - 120, cx + 120, cz + 120)
    boxes = []
    # oasis in the middle
    g = B.ground(cx, cz)
    B.level_pad(cx - 17, cz - 17, cx + 17, cz + 17, g, 10)
    for dx in range(-17, 18):
        for dz in range(-17, 18):
            q = math.hypot(dx, dz * 1.25) + math.sin(dx * .5) + math.cos(dz * .4)
            x, z = cx + dx, cz + dz
            if q < 11:
                depth = 3 if q < 6 else 2
                for y in range(g - depth + 1, g + 1):
                    put(x, y, z, S("water", level="0"))
                put(x, g - depth, z, S("clay"))
                put(x, g + 1, z, 0)
            elif q < 16:
                put(x, g, z, S("grass_block", snowy="false"))
                r = rng.random()
                put(x, g + 1, z, S("short_grass") if r < .35 else 0)
    for k in range(14):
        a = k * .449
        palm(int(cx + 14 * math.cos(a)), int(cz + 12 * math.sin(a)), rng)
    boxes.append((cx - 20, cz - 20, cx + 20, cz + 20))
    # the palace to the north
    px, pz = cx, cz - 62
    py = B.ground(px, pz) + 4
    B.level_pad(px - 30, pz - 22, px + 30, pz + 22, py, 8)
    for dx in range(-30, 31):
        for dz in range(-22, 23):
            edge = abs(dx) == 30 or abs(dz) == 22
            put(px + dx, py, pz + dz, S("cut_red_sandstone") if (dx // 3 + dz // 3) % 2 else S("smooth_sandstone"))
            for y in range(py - 5, py):
                put(px + dx, y, pz + dz, S("sandstone"))
            if edge and not (dz == 22 and abs(dx) <= 4):
                put(px + dx, py + 1, pz + dz, B.wall_block("sandstone", ()))
    for dx in range(-14, 15):
        for dz in range(-11, 12):
            edge = abs(dx) == 14 or abs(dz) == 11
            for y in range(1, 13):
                st = 0
                if edge:
                    st = S("smooth_sandstone")
                    if (dx + dz) % 4 == 0:
                        st = S("cut_sandstone")
                    elif 3 <= y <= 7 and (dx + dz) % 4 == 2:
                        st = S("orange_stained_glass")
                    if y in (10, 12):
                        st = S("chiseled_sandstone" if y == 12 else "cut_red_sandstone")
                if y == 12:
                    st = st or S("smooth_sandstone")
                put(px + dx, py + y, pz + dz, st)
            if edge and (dx + dz) % 2 == 0:
                put(px + dx, py + 13, pz + dz, B.wall_block("sandstone", ()))
    for y in range(1, 8):                        # the tall arch
        span = 4 if y <= 5 else 3 if y == 6 else 1
        for dx in range(-5, 6):
            if abs(dx) <= span:
                put(px + dx, py + y, pz + 11, 0)
            elif abs(dx) <= span + 1:
                put(px + dx, py + y, pz + 12, S("chiseled_red_sandstone"))
    dome(px, py + 13, pz, 9)
    for ox, oz in ((-10, -7), (10, -7), (-10, 7), (10, 7)):
        dome(px + ox, py + 13, pz + oz, 3)
    for ox, oz in ((-25, -18), (25, -18), (-25, 18), (25, 18)):
        minaret(px + ox, pz + oz, py, 26)
    for dz in range(-8, 9):
        put(px, py + 1, pz + dz, S("red_carpet"))
    for dx in (-8, 8):
        for dz in (-6, 0, 6):
            for y in range(1, 11):
                put(px + dx, py + y, pz + dz, S("chiseled_sandstone" if y in (1, 10) else "cut_sandstone"))
            put(px + dx + (1 if dx < 0 else -1), py + 5, pz + dz, S("wall_torch", facing="east" if dx < 0 else "west"))
    chest(px - 2, py + 1, pz - 9, "desert_pyramid"); chest(px + 2, py + 1, pz - 9, "desert_pyramid")
    for i in range(0, 8):
        for a in range(-4, 5):
            z = pz + 23 + i; y = py - i
            put(px + a, y, z, B.stair("sandstone", "north"))
            for yy in range(min(y, B.ground(px + a, z)), y):
                put(px + a, yy, z, S("sandstone"))
            for yy in range(y + 1, y + 4):
                put(px + a, yy, z, 0)
    boxes.append((px - 34, pz - 26, px + 34, pz + 33))

    def paving(x, z):
        n = math.sin(x * .41 + z * .17) + math.sin(z * .37 - x * .23)
        return S("smooth_sandstone" if n > .9 else "cut_sandstone" if n < -1.1 else "sandstone")
    streets = []
    for r, a0, a1 in ((26, 0, 6.28), (50, -.6, 3.75), (76, -.3, 3.45)):
        streets.append([(int(cx + r * math.cos(a)), int(cz + r * math.sin(a))) for a in np.linspace(a0, a1, int(r * (a1 - a0)))])
    for ang in (0, math.pi / 2, math.pi):
        streets.append([(int(cx + t * math.cos(ang)), int(cz + t * math.sin(ang))) for t in range(26, 112)])
    streets.append([(cx, cz - t) for t in range(20, 33)])
    for p in streets:
        B.road(p, rng, 2, lamps=False, paved=paving)
    for i, p in enumerate(streets[1:6]):
        D.festoon(p, rng, 30)
    n = 0
    for _ in range(5000):
        if n >= 70:
            break
        a, r = rng.random() * 6.28, rng.uniform(30, 98)
        x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
        w, d = int(rng.choice([7, 9, 9, 11])), int(rng.choice([7, 7, 9]))
        for front in ("north", "south", "east", "west"):
            sx, sz = B.STEP[front]
            if not any((x + sx * k, z + sz * k) in B.ROAD for k in range(d // 2 + 2, d // 2 + 10)):
                continue
            box = B.Frame(x, z, 0, front, w, d).box(1)
            if B.free(boxes, box, 0) and B.off_road(box) and B.dry_and_flat(box, 4):
                adobe(x, z, front, w, d, rng); boxes.append(box); n += 1
                break
    for k in range(10):                            # bazaar stalls round the water
        a = k * .628 + .3
        x, z = int(cx + 21 * math.cos(a)), int(cz + 21 * math.sin(a))
        if (x, z) not in B.ROAD:
            B.stall(x, z, rng)
    D.pens(cx, cz, rng, boxes, ("camel", "camel"), 90, 130)
    for _ in range(90):
        a, r = rng.random() * 6.28, rng.uniform(32, 115)
        x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
        if B.free(boxes, (x - 3, z - 3, x + 3, z + 3), 0) and B.off_road((x - 2, z - 2, x + 2, z + 2)):
            palm(x, z, rng); boxes.append((x - 2, z - 2, x + 2, z + 2))
    near = [c for c in B.ROAD if math.hypot(c[0] - cx, c[1] - cz) < 100]
    D.roadside(near, rng, 80)
    D.populate(near, rng, 45, (("camel", 6), ("cat", 5)))
    border(cx, cz, 310, rng, "orange")
    AREAS.append((cx, cz, 370))
    view("marusthal_air", cx + 75, g + 75, cz + 130, cx, g + 6, cz - 20)
    view("marusthal_palace", cx + 14, g + 14, cz + 12, px, py + 12, pz)
    view("marusthal_street", cx + 90, h(cx + 90, cz) + 5, cz + 1, cx + 40, g + 4, cz)
    print("marusthal", (cx, cz), "houses", n, flush=True)
    return (cx, cz), (cx + 112, cz)

# ================================================================ Vanvasi, the tree people
def great_tree(x, z, height, rng):
    g = B.ground(x, z)
    for y in range(-1, height + 1):
        rad = 2.6 if y < 3 else 1.7
        for dx in range(-3, 4):
            for dz in range(-3, 4):
                if math.hypot(dx, dz) <= rad:
                    put(x + dx, g + y, z + dz, S("oak_wood", axis="y"))
    for a in np.linspace(0, 6.28, 6, endpoint=False):     # roots
        for k in range(2, 6):
            rx, rz = int(round(x + k * math.cos(a))), int(round(z + k * math.sin(a)))
            for y in range(B.ground(rx, rz), g + max(0, 4 - k) + 1):
                put(rx, y, rz, S("oak_wood", axis="y"))
    blobs = [(0, height + 2, 0, 9)] + [(int(8 * math.cos(a)), height - 2 + int(rng.integers(-2, 3)), int(8 * math.sin(a)), 6) for a in np.linspace(0, 6.28, 5, endpoint=False)]
    for bx, by, bz, r in blobs:
        for k in range(1, 9):                          # the bough reaching to it
            put(x + bx * k // 8, g + height - 5 + (by - height + 5) * k // 8, z + bz * k // 8, S("oak_wood", axis="y"))
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                for dy in range(-r // 2, r // 2 + 2):
                    q = dx * dx + dz * dz + dy * dy * 3.2
                    if q <= r * r and (q < r * r * .7 or rng.random() < .6):
                        D.put_free(x + bx + dx, g + by + dy, z + bz + dz, B.leaves("oak" if rng.random() < .85 else "flowering_azalea"))
    for _ in range(14):                                # hanging moss
        dx, dz = int(rng.integers(-12, 13)), int(rng.integers(-12, 13))
        for y in range(g + height - 8, g + height + 6):
            if not D.empty(x + dx, y, z + dz) and D.empty(x + dx, y - 1, z + dz):
                for k in range(1, int(rng.integers(2, 5))):
                    put(x + dx, y - k, z + dz, S("vine", east="false", north="true", south="false", up="true", west="false") if False else B.leaves("jungle"))
                break

def platform(x, y, z, r, rng, hut=True):
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            q = math.hypot(dx, dz)
            if 2 <= q <= r + .3:
                put(x + dx, y, z + dz, S("spruce_planks") if (dx + dz) % 5 else S("dark_oak_planks"))
                for k in (1, 2, 3, 4, 5):
                    put(x + dx, y + k, z + dz, 0)
                if q > r - .8:
                    put(x + dx, y + 1, z + dz, B.fence("spruce", [d for d, (sx, sz) in B.STEP.items() if r - .8 < math.hypot(dx + sx, dz + sz) <= r + .3]))
                    if (dx * 3 + dz) % 9 == 0:
                        put(x + dx, y + 2, z + dz, B.lantern())
    for a in (0, 1.57, 3.14, 4.71):              # braces under the deck
        for k in range(2, r):
            put(x + int(round(k * math.cos(a))), y - (r - k), z + int(round(k * math.sin(a))), B.log_("stripped_spruce_log"))
    if not hut:
        return
    hx, hz = x + (r - 4), z
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            edge = max(abs(dx), abs(dz)) == 2
            for k in range(1, 4):
                st = 0
                if edge:
                    st = B.log_("stripped_oak_log") if abs(dx) == 2 and abs(dz) == 2 else S("oak_planks")
                    if k == 2 and 0 in (dx, dz):
                        st = S("glass_pane", east=str(dz != 0).lower(), west=str(dz != 0).lower(), north=str(dx != 0).lower(), south=str(dx != 0).lower(), waterlogged="false")
                    if dx == -2 and dz == 0 and k < 3:
                        st = 0
                put(hx + dx, y + k, hz + dz, st)
    for lvl, rr in enumerate((3, 2, 1)):
        for dx in range(-rr, rr + 1):
            for dz in range(-rr, rr + 1):
                if max(abs(dx), abs(dz)) == rr:
                    f = "east" if dx == -rr else "west" if dx == rr else "south" if dz == -rr else "north"
                    put(hx + dx, y + 4 + lvl, hz + dz, B.stair("dark_oak", f))
    put(hx, y + 7, hz, B.slab("dark_oak"))
    put(hx, y + 6, hz, S("dark_oak_planks"))
    put(hx, y + 5, hz, B.lantern(True))
    put(hx + 1, y + 1, hz + 1, S("barrel", facing="up", open="false"))
    put(hx + 1, y + 1, hz - 1, S("crafting_table"))

def rope_bridge(a, b_):
    n = int(max(abs(b_[0] - a[0]), abs(b_[2] - a[2]))) + 1
    across_x = abs(b_[2] - a[2]) > abs(b_[0] - a[0])
    for i in range(n + 1):
        t = i / n
        x, z = int(round(a[0] + (b_[0] - a[0]) * t)), int(round(a[2] + (b_[2] - a[2]) * t))
        y = int(round(a[1] + (b_[1] - a[1]) * t - math.sin(t * 3.14159) * 2.2))
        for o in (-1, 0, 1):
            px, pz = (x + o, z) if across_x else (x, z + o)
            put(px, y, pz, S("spruce_planks"))
            for k in (1, 2, 3):
                put(px, y + k, pz, 0)
        for o in (-2, 2):
            px, pz = (x + o, z) if across_x else (x, z + o)
            put(px, y, pz, S("stripped_spruce_wood", axis="y"))
            put(px, y + 1, pz, B.fence("spruce", ("north", "south") if across_x else ("east", "west")))
            if i % 8 == 4:
                put(px, y + 2, pz, B.lantern())

def vanvasi(rng):
    cx, cz = pick(3100, -250, 600, 140, 64, 140)
    smooth_ground(cx, cz, 70, .7)
    B.clear(cx - 75, cz - 75, cx + 75, cz + 75)
    g = B.ground(cx, cz)
    trees = [(cx, cz - 6, 30)] + [(int(cx + 40 * math.cos(a)), int(cz + 40 * math.sin(a)), int(rng.integers(22, 28))) for a in np.linspace(.3, 6.58, 7)[:-1]]
    decks = []
    for x, z, ht in trees:
        great_tree(x, z, ht, rng)
    for i, (x, z, ht) in enumerate(trees):
        y = g + (20 if i == 0 else 13 + int(rng.integers(-1, 3)))
        r = 11 if i == 0 else 8
        platform(x, y, z, r, rng)
        decks.append((x, y, z, r))
        for k in range(B.ground(x - 3, z) + 1, y + 1):      # ladder up the trunk
            put(x - 2, k, z, S("ladder", facing="west", waterlogged="false"))
            put(x - 1, k, z, S("oak_wood", axis="y"))
        put(x - 2, y + 1, z, 0)
        D.villager(x - 4, y + 1, z + 3, rng); D.villager(x, y + 1, z + 5, rng)
        chest(x + 1, y + 1, z + r - 3, "jungle_temple") if i in (0, 3) else None
    def edge(a, b_):
        x, y, z, r = a
        ang = math.atan2(b_[2] - z, b_[0] - x)
        return (int(round(x + (r - 1) * math.cos(ang))), y, int(round(z + (r - 1) * math.sin(ang))))
    ring = decks[1:]
    for i in range(6):
        rope_bridge(edge(ring[i], ring[(i + 1) % 6]), edge(ring[(i + 1) % 6], ring[i]))
    for i in (0, 2, 4):
        rope_bridge(edge(decks[0], ring[i]), edge(ring[i], decks[0]))
    # on the forest floor: fire circle, carved posts, gardens
    ground_ring = [(int(cx + 20 * math.cos(a)), int(cz + 20 * math.sin(a))) for a in np.linspace(0, 6.28, 130)]
    B.road(ground_ring, rng, 1, lamps=False)
    fx, fz = cx, cz + 14
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if 2.2 < math.hypot(dx, dz) < 3.5:
                put(fx + dx, B.ground(fx + dx, fz + dz) + 1, fz + dz, B.stair("spruce", "west" if dx < 0 else "east" if dx > 0 else "north"))
    put(fx, B.ground(fx, fz) + 1, fz, S("campfire", facing="north", lit="true", signal_fire="true", waterlogged="false"))
    for k in range(8):
        a = k * .785
        x, z = int(cx + 27 * math.cos(a)), int(cz + 27 * math.sin(a))
        gg = B.ground(x, z)
        for y, st in enumerate([S("stripped_dark_oak_log", axis="y"), S("carved_pumpkin", facing="south"), S("stripped_dark_oak_log", axis="y"), B.lantern()], 1):
            put(x, gg + y, z, st)
    boxes = []
    for _ in range(500):
        a, r = rng.random() * 6.28, rng.uniform(10, 62)
        x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
        box = (x - 3, z - 3, x + 3, z + 3)
        if B.free(boxes, box, 1) and B.off_road(box) and B.dry_and_flat(box, 3) and all(math.hypot(x - tx, z - tz) > 9 for tx, tz, _ in trees):
            D.garden(x, z, rng) if False else B.garden(x, z, rng)
            boxes.append(box)
            if len(boxes) >= 14:
                break
    near = [c for c in B.ROAD if math.hypot(c[0] - cx, c[1] - cz) < 30]
    D.roadside(near, rng, 25)
    D.populate(near, rng, 14, (("cat", 2), ("chicken", 5), ("pig", 3), ("parrot", 4)))
    for i, (dx, dz) in enumerate(((150, 60), (-60, 165))):
        vx, vz = pick(cx + dx, cz + dz, 80, 90, 64, 140)
        great_tree(vx, vz - 4, 22, rng)
        platform(vx, B.ground(vx, vz - 4) + 11, vz - 4, 8, rng)
        for k in range(B.ground(vx - 3, vz - 4) + 1, B.ground(vx, vz - 4) + 12):
            put(vx - 2, k, vz - 4, S("ladder", facing="west", waterlogged="false")); put(vx - 1, k, vz - 4, S("oak_wood", axis="y"))
        D.villager(vx - 4, B.ground(vx, vz - 4) + 12, vz - 1, rng)
        B.road([(int(cx + (vx - cx) * t), int(cz + (vz - cz) * t)) for t in np.linspace(.15, 1, 200)], rng, 1)
    border(cx, cz, 280, rng, "green", 3)
    AREAS.append((cx, cz, 340))
    view("vanvasi_air", cx + 55, g + 62, cz + 85, cx, g + 18, cz)
    view("vanvasi_deck", cx - 24, g + 20, cz + 30, cx + 6, g + 17, cz - 10)
    print("vanvasi", (cx, cz), "decks", len(decks), flush=True)
    return (cx, cz), (cx - 20, cz)

# ================================================================ Sagarpur, the harbour
def shore_site():
    st = 6
    xs = np.arange(-1600, 2600, st); zs = np.arange(1500, 3200, st)
    sl = np.ix_(zs + B.HALF, xs + B.HALF)
    g = B.H[sl].astype(np.float32); water = B.W[sl]
    sea = (g < water) & (water == B.SEA)
    sea = ndimage.binary_opening(sea, iterations=6)          # rivers and ponds do not count
    dist, (nj, ni) = ndimage.distance_transform_edt(~sea, return_indices=True)
    dist = dist * st
    rough = ndimage.maximum_filter(g, 15) - ndimage.minimum_filter(g, 15)
    wet = ndimage.uniform_filter((g < water).astype(np.float32), 15)
    X, Z = np.meshgrid(xs, zs)
    score = -rough * 2 - np.abs(wet - .25) * 60 - np.hypot(X - 300, Z - 2200) * .004
    score[(g < 63) | (g > 80) | (dist < 36) | (dist > 70)] = -1e9
    j, i = np.unravel_index(np.argmax(score), score.shape)
    return (int(xs[i]), int(zs[j])), (int(xs[ni[j, i]]), int(zs[nj[j, i]]))

def ship(x, z, ax, az, rng, sail):
    """A wooden ship lying along (ax, az)."""
    bx, bz = -az, ax
    def at(u, v, y, s):
        put(x + ax * u + bx * v, y, z + az * u + bz * v, s)
    for u in range(-11, 12):
        half = int(round(4 * math.sqrt(max(0, 1 - (u / 11.5) ** 2))))
        for y in range(B.SEA - 2, B.SEA + 3):
            wid = max(0, half - max(0, B.SEA - y))
            for v in range(-wid, wid + 1):
                shell = abs(v) == wid or y == B.SEA - 2
                at(u, v, y, S("dark_oak_planks") if shell else S("spruce_planks") if y == B.SEA + 1 else 0)
        for v in (-half, half):
            at(u, v, B.SEA + 3, B.fence("spruce", ()))
    for y in range(B.SEA + 2, B.SEA + 20):
        at(0, 0, y, B.log_("stripped_spruce_log"))
    for y in range(B.SEA + 7, B.SEA + 17):
        span = 6 if y < B.SEA + 15 else 5
        for v in range(-span, span + 1):
            at(1, v, y, S((sail if (y // 2) % 2 else "white") + "_wool"))
    for v in range(-7, 8):
        at(0, v, B.SEA + 17, B.fence("dark_oak", ()))
    at(0, 0, B.SEA + 20, S(sail + "_wool")); at(-1, 0, B.SEA + 20, S(sail + "_wool"))
    for u in (-9, 9):
        at(u, 0, B.SEA + 3, B.fence("spruce", ())); at(u, 0, B.SEA + 4, B.lantern())
    at(-6, 0, B.SEA + 2, S("barrel", facing="up", open="false")); at(5, 1, B.SEA + 2, S("barrel", facing="up", open="false"))
    chest(x - ax * 7, B.SEA + 2, z - az * 7, "shipwreck_supply")

def sagarpur(rng):
    (cx, cz), (sx, sz) = shore_site()
    dx, dz = sx - cx, sz - cz
    ax, az = ((1 if dx > 0 else -1), 0) if abs(dx) > abs(dz) else (0, (1 if dz > 0 else -1))
    bx, bz = -az, ax                                        # along the shore
    smooth_ground(cx, cz, 80, .85)
    style = dict(fill=[S("calcite"), S("white_terracotta"), S("light_blue_terracotta"), S("calcite")],
                 post="stripped_oak_log", base=[S("stone_bricks"), S("cobblestone"), S("andesite")],
                 floor="oak_planks", roofs=["brick", "red", "oak", "brick"])
    boxes = []
    def shore_u(v):
        for u in range(0, 160):
            x, z = cx + ax * u + bx * v, cz + az * u + bz * v
            if B.wet(x, z):
                return u
        return None
    # quay street, back street, lanes between
    quay = [(cx + ax * 8 + bx * t, cz + az * 8 + bz * t) for t in range(-75, 76)]
    back = [(cx - ax * 24 + bx * t + ax * int(6 * math.sin(t / 20)), cz - az * 24 + bz * t + az * int(6 * math.sin(t / 20))) for t in range(-65, 66)]
    for p in (quay, back):
        B.road(p, rng, 2, paved=True)
    for v in (-45, 0, 45):
        end = shore_u(v) or 40
        B.road([(cx + ax * u + bx * v, cz + az * u + bz * v) for u in range(-24, end)], rng, 2, lamps=False, paved=True)
    n = B.houses_along(quay, boxes, rng, style, 2, .95, 26) + B.houses_along(back, boxes, rng, style, 2, .95, 24)
    n += D.infill(cx - ax * 10, cz - az * 10, 70, rng, style, boxes, 1400, 16)
    # piers and ships
    piers = 0
    for v in (-45, 0, 45):
        u0 = shore_u(v)
        if u0 is None:
            continue
        length = 34
        for u in range(u0 - 2, u0 + length):
            for o in range(-2, 3):
                x, z = cx + ax * u + bx * (v + o), cz + az * u + bz * (v + o)
                put(x, B.SEA + 1, z, S("spruce_planks") if o else S("dark_oak_planks"))
                put(x, B.SEA + 2, z, 0); put(x, B.SEA + 3, z, 0)
                if abs(o) == 2 and u % 6 == 0:
                    for y in range(B.ground(x, z), B.SEA + 1):
                        put(x, y, z, B.log_("spruce_log"))
                    put(x, B.SEA + 2, z, B.fence("spruce", ()))
                    if u % 12 == 0:
                        put(x, B.SEA + 3, z, B.lantern())
            if u % 9 == 4:
                x, z = cx + ax * u + bx * (v + 1), cz + az * u + bz * (v + 1)
                put(x, B.SEA + 2, z, S("barrel", facing="up", open="false"))
        sx_, sz_ = cx + ax * (u0 + 22) + bx * (v + 10), cz + az * (u0 + 22) + bz * (v + 10)
        if B.wet(sx_, sz_) and B.ground(sx_, sz_) < B.SEA - 2:
            ship(sx_, sz_, ax, az, rng, ["red", "blue", "yellow"][piers % 3])
        D.villager(cx + ax * (u0 + 8) + bx * v, B.SEA + 2, cz + az * (u0 + 8) + bz * v, rng)
        piers += 1
    for t in (-36, -28, -18, 18, 28, 36):                  # fish market
        x, z = cx + ax * 15 + bx * t, cz + az * 15 + bz * t
        if not B.wet(x, z):
            B.stall(x, z, rng)
    # lighthouse at the end of the harbour
    lx, lz = pick(cx + bx * 95, cz + bz * 95, 30, 16, 63, 90, 2)
    base = B.ground(lx, lz)
    B.level_pad(lx - 6, lz - 6, lx + 6, lz + 6, base, 6)
    B.clear(lx - 8, lz - 8, lx + 8, lz + 8)
    for y in range(0, 34):
        r = 5.4 - y * .07
        for ox in range(-6, 7):
            for oz in range(-6, 7):
                q = math.hypot(ox, oz)
                if q <= r:
                    put(lx + ox, base + y, lz + oz, S("red_terracotta" if (y // 6) % 2 else "calcite") if q > r - 1.2 else 0)
    top = base + 34
    for ox in range(-5, 6):
        for oz in range(-5, 6):
            q = math.hypot(ox, oz)
            if q <= 5.2:
                put(lx + ox, top, lz + oz, S("stone_bricks"))
                if q > 4.2:
                    put(lx + ox, top + 1, lz + oz, B.wall_block("stone_brick", ()))
            if q <= 3.2:
                for y in range(1, 5):
                    put(lx + ox, top + y, lz + oz, S("glass") if q > 2.2 else 0)
                put(lx + ox, top + 5, lz + oz, S("dark_oak_planks"))
            if q <= 2.2:
                put(lx + ox, top + 6, lz + oz, B.slab("dark_oak"))
    for ox in (-1, 0, 1):
        for oz in (-1, 0, 1):
            put(lx + ox, top + 1, lz + oz, S("sea_lantern"))
            put(lx + ox, top + 2, lz + oz, S("sea_lantern") if ox == oz == 0 else 0)
    put(lx - 5, base + 1, lz, 0); put(lx - 5, base + 2, lz, 0); put(lx - 4, base + 1, lz, 0); put(lx - 4, base + 2, lz, 0)
    near = [c for c in B.ROAD if math.hypot(c[0] - cx, c[1] - cz) < 90]
    D.roadside(near, rng, 90)
    D.festoon(quay, rng, 28)
    D.pens(cx - ax * 55, cz - az * 55, rng, boxes, ("pig", "chicken"), 5, 40)
    D.scatter_trees(cx - ax * 30, cz - az * 30, 15, 80, rng, boxes, 300, 25)
    D.populate(near, rng, 40, (("cat", 8),))
    border(cx, cz, 290, rng, "light_blue", 3)
    AREAS.append((cx, cz, 360))
    view("sagarpur_air", cx + ax * 100 + bx * 60, B.SEA + 55, cz + az * 100 + bz * 60, cx, B.SEA + 6, cz)
    view("sagarpur_quay", cx + ax * 9 + bx * 40, h(cx + ax * 9 + bx * 40, cz + az * 9 + bz * 40) + 5, cz + az * 9 + bz * 40, cx + ax * 14, B.SEA + 5, cz + az * 14)
    print("sagarpur", (cx, cz), "sea", (ax, az), "houses", n, "piers", piers, flush=True)
    return (cx, cz), (cx - ax * 24, cz - az * 24)

# ================================================================ Jalnagari, the city under the sea
def jalnagari(rng):
    cx, cz = -300, 2720
    floor = max(30, min(B.ground(cx, cz) + 1, 40))
    domes = [(cx, cz, 14)] + [(int(cx + 34 * math.cos(a)), int(cz + 34 * math.sin(a)), int(r))
                              for a, r in zip(np.linspace(.3, 6.58, 7)[:-1], [9, 8, 10, 8, 9, 8])]
    inside = set()
    for x, z, r in domes:
        r = min(r, B.SEA - 4 - floor)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                for dy in range(0, r + 1):
                    if dx * dx + dy * dy + dz * dz <= (r - .5) ** 2:
                        inside.add((x + dx, floor + 1 + dy, z + dz))
    for i, (x, z, r) in enumerate(domes[1:]):           # glass tunnels: spokes and ring
        for bx_, bz_ in ((cx, cz), domes[1 + (i + 1) % 6][:2]):
            n = int(math.hypot(bx_ - x, bz_ - z)) + 1
            for k in range(n + 1):
                px, pz = int(round(x + (bx_ - x) * k / n)), int(round(z + (bz_ - z) * k / n))
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for dy in (0, 1, 2):
                            inside.add((px + dx, floor + 1 + dy, pz + dz))
    # the dry way down: a shaft that stands clear of the waves
    for y in range(floor + 1, B.SEA + 4):
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if dx * dx + dz * dz <= 5:
                    inside.add((cx + dx, y, cz + dz))
    shell = {(x + a, y + b_, z + c) for x, y, z in inside for a, b_, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))} - inside
    for x, y, z in shell:
        if y <= floor:
            st = S("sea_lantern") if x % 7 == 0 and z % 7 == 0 else S("dark_prismarine") if (x // 3 + z // 3) % 2 else S("prismarine_bricks")
        elif y > B.SEA - 1:
            if y > B.SEA + 3:
                continue
            st = S("prismarine_bricks")
        elif (x - cx) % 6 == 0 or (z - cz) % 6 == 0:
            st = S("dark_prismarine") if (y - floor) % 5 else S("sea_lantern")
        else:
            st = S("glass")
        put(x, y, z, st)
    for x, y, z in inside:
        put(x, y, z, 0)
    for x, y, z in list(shell):                          # solid footing down to the sea bed
        if y <= floor:
            for yy in range(B.ground(x, z), y):
                put(x, yy, z, S("prismarine"))
    for y in range(floor + 1, B.SEA + 2):
        put(cx, y, cz - 2, S("ladder", facing="south", waterlogged="false"))
        put(cx, y, cz - 3, S("dark_prismarine"))
    for dx in range(-6, 7):                              # landing deck on the surface
        for dz in range(-6, 7):
            if 2.3 < math.hypot(dx, dz) < 6.3:
                put(cx + dx, B.SEA + 1, cz + dz, S("spruce_planks"))
    for dx, dz in ((-5, 0), (5, 0), (0, -5), (0, 5)):
        put(cx + dx, B.SEA + 2, cz + dz, B.fence("spruce", ())); put(cx + dx, B.SEA + 3, cz + dz, B.lantern())
    # life inside
    for i, (x, z, r) in enumerate(domes):
        r = min(r, B.SEA - 4 - floor)
        for dx in range(-r + 2, r - 1):
            for dz in range(-r + 2, r - 1):
                q = math.hypot(dx, dz)
                if q > r - 2 or abs(dx) <= 1 or abs(dz) <= 1:
                    continue
                if i % 2 == 0 and rng.random() < .35:       # gardens
                    put(x + dx, floor, z + dz, S("moss_block"))
                    put(x + dx, floor + 1, z + dz, [S("short_grass"), S("flowering_azalea"), S("azalea"), S("moss_carpet")][rng.integers(4)])
        if i == 0:
            for k in range(8):
                a = k * .785 + .39
                px, pz = int(round(x + 9 * math.cos(a))), int(round(z + 9 * math.sin(a)))
                for y in range(floor + 1, floor + 7):
                    put(px, y, pz, S("prismarine_bricks") if y < floor + 6 else S("sea_lantern"))
        elif i % 2:
            for k, (ox, oz) in enumerate(((-4, -4), (4, -4), (-4, 4), (4, 4))):
                put(x + ox, floor + 1, z + oz, [S("barrel", facing="up", open="false"), S("crafting_table"), S("decorated_pot"), S("brewing_stand")][k])
                put(x + ox, floor + 2, z + oz, B.lantern() if k < 2 else 0)
        D.villager(x + 3, floor + 1, z + 1, rng); D.villager(x - 1, floor + 1, z + 3, rng)
    chest(domes[2][0] - 3, floor + 1, domes[2][1] - 3, "buried_treasure")
    chest(domes[5][0] + 3, floor + 1, domes[5][1] + 3, "shipwreck_treasure")
    # outside: drowned ruins, and a sealed vault under the biggest one
    for k in range(34):
        a, r = rng.random() * 6.28, rng.uniform(52, 100)
        x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
        g = B.ground(x, z)
        if g > B.SEA - 9:
            continue
        for y in range(g, g + int(rng.integers(2, 8))):
            put(x, y, z, S(["stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "prismarine"][rng.integers(4)]))
        if rng.random() < .3:
            put(x, g + 8, z, S("sea_lantern"))
    vx, vz = cx + 70, cz + 20
    g = B.ground(vx, vz)
    for dx in range(-7, 8):
        for dz in range(-7, 8):
            for dy in range(-7, 1):
                wall = max(abs(dx), abs(dz)) >= 4 or dy in (-7, -2, -1, 0)
                put(vx + dx, g + dy, vz + dz, S("mossy_stone_bricks" if (dx + dz + dy) % 3 else "stone_bricks") if wall else 0)
            if max(abs(dx), abs(dz)) == 7:
                for dy in range(1, 6 if (dx % 7 == 0 or dz % 7 == 0) else 2):
                    put(vx + dx, g + dy, vz + dz, S("stone_bricks"))
    put(vx, g - 6, vz, S("sea_lantern"))
    chest(vx + 2, g - 6, vz, "ancient_city"); chest(vx - 2, g - 6, vz, "stronghold_corridor")
    for _ in range(14):
        D.mob(cx + int(rng.integers(-60, 60)), int(rng.integers(floor + 14, B.SEA - 4)), cz + int(rng.integers(50, 80)), ["glow_squid", "turtle", "dolphin"][rng.integers(3)])
    AREAS.append((cx, cz, 180))
    view("jal_outside", cx + 46, floor + 22, cz + 52, cx, floor + 6, cz)
    view("jal_inside", cx - 9, floor + 5, cz + 7, cx + 8, floor + 3, cz - 6)
    print("jalnagari", (cx, cz), "floor", floor, "air cells", len(inside), flush=True)
    return (cx, cz), None

def aarambh(rng):
    cx, cz = pick(190, 1360, 140, 110, 64, 90)
    style = dict(fill=[S("oak_planks"), S("calcite"), S("mushroom_stem")], post="oak_log",
                 base=[S("cobblestone"), S("mossy_cobblestone")], floor="oak_planks", roofs=["spruce", "oak", "spruce"])
    n = hamlet(cx, cz, rng, style, 3, houses=12, animals=("sheep", "cow", "chicken"), trees=25)
    border(cx, cz, 190, rng, "white", 2)
    AREAS.append((cx, cz, 240))
    view("aarambh", cx + 48, h(cx, cz) + 34, cz + 66, cx, h(cx, cz) + 2, cz)
    print("aarambh", (cx, cz), "houses", n, flush=True)
    return (cx, cz), (cx, cz)

def build_all(suryagarh):
    VIEWS.clear(); AREAS.clear()
    rng = np.random.default_rng(4242)
    ends = {}
    for name, fn in (("aarambh", aarambh), ("himgiri", himgiri), ("marusthal", marusthal),
                     ("vanvasi", vanvasi), ("sagarpur", sagarpur), ("jalnagari", jalnagari)):
        PLACES[name], ends[name] = fn(rng)
    # trade roads from Suryagarh's gates to every land kingdom
    sx, sz = suryagarh
    gates = {"south": (sx, sz + 112), "west": (sx - 112, sz), "east": (sx + 112, sz)}
    for name, gate in (("aarambh", "south"), ("sagarpur", "south"), ("marusthal", "west"), ("vanvasi", "east"), ("himgiri", "west")):
        p = B.find_path(gates[gate], ends[name], 8)
        B.road(p, rng, 2)
        print("road", name, len(p), flush=True)
    return dict(places=PLACES, views=VIEWS, areas=AREAS)
