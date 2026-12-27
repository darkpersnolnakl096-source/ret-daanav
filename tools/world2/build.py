"""Civilizations on the locked terrain. apply(G, ex) reshapes the ground under the settlements,
fills G['over'] with their blocks (grouped by chunk) and G['clear'] with where nothing wild may grow.
First one built: Suryagarh, the river kingdom - a walled capital, four villages, roads, bridges,
watchtowers and boundary stones."""
import math, heapq, sys
import numpy as np
from scipy import ndimage

H = W = OVER = CLEAR = B = None
HALF = 5000
SEA = 62

# ---------------------------------------------------------------- blocks and placing
DIRS = ["north", "east", "south", "west"]
STEP = {"north": (0, -1), "east": (1, 0), "south": (0, 1), "west": (-1, 0)}

def S(name, **p):
    return B(name, **p)

def put(x, y, z, state):
    OVER.setdefault((x >> 4, z >> 4), {})[(x, y, z)] = state

def get(x, y, z):
    return OVER.get((x >> 4, z >> 4), {}).get((x, y, z))

def ground(x, z):
    return int(H[z + HALF, x + HALF])

def wet(x, z):
    return H[z + HALF, x + HALF] < W[z + HALF, x + HALF]

def clear(x0, z0, x1, z1):
    CLEAR[max(0, z0 + HALF):z1 + HALF + 1, max(0, x0 + HALF):x1 + HALF + 1] = True

BE = {}
LANES = []
ROAD = set()
sys.modules.setdefault("build", sys.modules[__name__])
rng_trim = np.random.default_rng(77)

def off_road(box):
    x0, z0, x1, z1 = box
    return not any((x, z) in ROAD for x in range(x0, x1 + 1) for z in range(z0, z1 + 1))
import detail

def block_entity(x, y, z, data):
    BE.setdefault((x >> 4, z >> 4), []).append(dict(data, x=x, y=y, z=z, keepPacked=0))

def stair(kind, facing, half="bottom"):
    return S(kind + "_stairs", facing=facing, half=half, shape="straight", waterlogged="false")

def slab(kind, t="bottom"):
    return S(kind + "_slab", type=t, waterlogged="false")

def log_(name, axis="y"):
    return S(name, axis=axis)

def pane(a, b_):
    p = {d: "false" for d in DIRS}
    p[a] = p[b_] = "true"
    return S("glass_pane", waterlogged="false", **p)

def fence(kind, sides):
    return S(kind + "_fence", waterlogged="false", **{d: str(d in sides).lower() for d in DIRS})

def wall_block(kind, sides, up=True):
    return S(kind + "_wall", up=str(up).lower(), waterlogged="false", **{d: ("low" if d in sides else "none") for d in DIRS})

def lantern(hanging=False):
    return S("lantern", hanging=str(hanging).lower(), waterlogged="false")

def trapdoor(kind, facing, half="bottom", is_open=True):
    return S(kind + "_trapdoor", facing=facing, half=half, open=str(is_open).lower(), powered="false", waterlogged="false")

def leaves(kind="oak"):
    return S(kind + "_leaves", persistent="true", distance="7", waterlogged="false")

class Frame:
    """A building's own coordinates: u across the front, v from the front to the back, y up from the floor.
    'front' is the world direction the door faces."""
    def __init__(self, x, z, y, front, w, d):
        self.front, self.w, self.d, self.y = front, w, d, y
        f = STEP[front]
        self.back = (-f[0], -f[1])
        self.right = (-self.back[1], self.back[0])
        self.ox = x - (self.right[0] * (w - 1) + self.back[0] * (d - 1)) // 2
        self.oz = z - (self.right[1] * (w - 1) + self.back[1] * (d - 1)) // 2

    def world(self, u, v):
        return (self.ox + self.right[0] * u + self.back[0] * v, self.oz + self.right[1] * u + self.back[1] * v)

    def set(self, u, y, v, state):
        x, z = self.world(u, v)
        put(x, self.y + y, z, state)

    def dir(self, local):
        """'front', 'back', 'left', 'right' as world directions."""
        vec = {"front": (-self.back[0], -self.back[1]), "back": self.back, "right": self.right,
               "left": (-self.right[0], -self.right[1])}[local]
        return next(k for k, v in STEP.items() if v == vec)

    def box(self, m=0):
        xs, zs = zip(self.world(-m, -m), self.world(self.w - 1 + m, self.d - 1 + m))
        return min(xs), min(zs), max(xs), max(zs)

def level_pad(x0, z0, x1, z1, y, blend=6):
    """Cut and fill the ground to y inside the box and ease it back to nature around it."""
    for z in range(z0 - blend, z1 + blend + 1):
        for x in range(x0 - blend, x1 + blend + 1):
            if wet(x, z):
                continue
            d = max(x0 - x, x - x1, z0 - z, z - z1, 0)
            t = d / (blend + 1)
            H[z + HALF, x + HALF] = int(round(y * (1 - t) + ground(x, z) * t))

# ---------------------------------------------------------------- roofs and houses
ROOFS = {"oak": "dark_oak", "red": "mangrove", "brick": "brick", "slate": "deepslate_tile", "spruce": "spruce"}

def gable_roof(fr, u0, u1, v0, v1, y, kind, gable_fill, along="v"):
    """A steep roof over the box, ridge running front-to-back (along v) or side to side (along u).
    Overhangs one block on every side; the triangular ends are filled and framed."""
    span0, span1 = (u0, u1) if along == "v" else (v0, v1)
    run0, run1 = (v0, v1) if along == "v" else (u0, u1)
    lo, hi = span0 - 1, span1 + 1
    up_lo = fr.dir("right") if along == "v" else fr.dir("back")
    up_hi = fr.dir("left") if along == "v" else fr.dir("front")
    def at(s, r, yy, state):
        if along == "v":
            fr.set(s, yy, r, state)
        else:
            fr.set(r, yy, s, state)
    trim = "spruce" if kind in ("dark_oak", "deepslate_tile", "mangrove") else "dark_oak"
    level = 0
    while lo + level <= hi - level:
        a, c = lo + level, hi - level
        for r in range(run0 - 1, run1 + 2):
            end = r in (run0 - 1, run1 + 1)
            if a == c:
                at(a, r, y + level, slab(kind))
                at(a, r, y + level - 1, S(kind.replace("brick", "bricks").replace("tile", "tiles") if kind in ("brick", "deepslate_tile") else kind + "_planks"))
                continue
            at(a, r, y + level, stair(trim if end else kind, up_lo))
            at(c, r, y + level, stair(trim if end else kind, up_hi))
            if end:   # dark underside of the overhang
                at(a, r, y + level - 1, stair(kind, up_hi, "top"))
                at(c, r, y + level - 1, stair(kind, up_lo, "top"))
        if c - a >= 2:
            for r in (run0, run1):
                for s in range(a + 1, c):
                    at(s, r, y + level, gable_fill)
            for s in range(a + 1, c):
                for r in range(run0 + 1, run1):
                    at(s, r, y + level, 0)
        if c - a <= 1:          # ridge
            for r in range(run0 - 1, run1 + 2):
                at(a, r, y + level + 1, slab(trim))
                if c != a:
                    at(c, r, y + level + 1, slab(trim))
        level += 1
    # a beam and a small window in each gable
    mid = (span0 + span1) // 2
    for r, face in ((run0, "front" if along == "v" else "left"), (run1, "back" if along == "v" else "right")):
        if (span1 - span0) >= 5:
            for yy in (y, y + 1, y + 2):
                at(mid, r, yy, log_("stripped_dark_oak_log"))
            a_, b2 = (("left", "right") if along == "v" else ("front", "back"))
            at(mid - 1, r, y + 1, pane(fr.dir(a_), fr.dir(b2)))
            at(mid + 1, r, y + 1, pane(fr.dir(a_), fr.dir(b2)))

def walls(fr, u0, u1, v0, v1, y0, height, fill, post, windows=True, rng=None):
    """Timber framing: posts at the corners and every few blocks, a beam on top, glass in alternate bays."""
    for side, a0, a1, fixed, along_u in (("front", u0, u1, v0, True), ("back", u0, u1, v1, True),
                                          ("left", v0, v1, u0, False), ("right", v0, v1, u1, False)):
        length = a1 - a0
        bays = max(1, round(length / 3))
        posts = {a0 + round(length * i / bays) for i in range(bays + 1)}
        for a in range(a0, a1 + 1):
            u, v = (a, fixed) if along_u else (fixed, a)
            for yy in range(y0, y0 + height):
                if a in posts:
                    st = log_(post)
                elif yy == y0 + height - 1:
                    axis = "x" if (STEP[fr.dir("right" if along_u else "back")][0] != 0) else "z"
                    st = log_(post, axis)
                else:
                    st = fill if not isinstance(fill, list) else fill[rng.integers(len(fill))]
                fr.set(u, yy, v, st)
            if windows and a not in posts and (a - 1 in posts) and height >= 3:
                sides = ("left", "right") if along_u else ("front", "back")
                wy = y0 + 1
                fr.set(u, wy, v, pane(fr.dir(sides[0]), fr.dir(sides[1])))
                ou, ov = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}[side]
                opposite = {"front": "back", "back": "front", "left": "right", "right": "left"}[side]
                fr.set(u + ou, wy + 1, v + ov, stair("spruce", fr.dir(opposite), "top"))
                for na in (a - 1, a + 1):
                    if na in posts and rng is not None:
                        su, sv = (na, fixed) if along_u else (fixed, na)
                        fr.set(su + ou, wy, sv + ov, trapdoor("dark_oak", fr.dir(side)))
                if rng is not None and rng.random() < .7:
                    du, dv = {"front": (0, -1), "back": (0, 1), "left": (-1, 0), "right": (1, 0)}[side]
                    fr.set(u + du, wy - 1, v + dv, trapdoor("spruce", fr.dir(side), "top", False))
                    fr.set(u + du, wy, v + dv, S(["potted_poppy", "potted_dandelion", "potted_cornflower", "potted_fern", "potted_azure_bluet"][rng.integers(5)]))

def door(fr, u, v, y, wood="spruce"):
    for half, yy in (("lower", y), ("upper", y + 1)):
        fr.set(u, yy, v, S(wood + "_door", facing=fr.dir("back"), half=half, hinge="left", open="false", powered="false"))

def bed(fr, u, v, y, color="red"):
    fr.set(u, y, v, S(color + "_bed", facing=fr.dir("back"), part="foot", occupied="false"))
    fr.set(u, y, v + 1, S(color + "_bed", facing=fr.dir("back"), part="head", occupied="false"))
    for dv in (0, 1):
        x, z = fr.world(u, v + dv)
        block_entity(x, fr.y + y, z, {"id": "minecraft:bed"})

def chimney(fr, u, v, y0, y1, kind="bricks"):
    for y in range(y0, y1):
        fr.set(u, y, v, S(kind))
    fr.set(u, y1, v, S("campfire", facing="north", lit="true", signal_fire="false", waterlogged="false"))

def foundation(fr, m=0, depth=4, rng=None):
    for u in range(-m, fr.w + m):
        for v in range(-m, fr.d + m):
            x, z = fr.world(u, v)
            for y in range(min(ground(x, z), fr.y - 1), fr.y):
                fr.set(u, y - fr.y, v, S(["cobblestone", "stone_bricks", "mossy_cobblestone", "andesite"][(x * 7 + y * 3 + z * 5) % 4]))

def house(x, z, front, w, d, rng, style, big=False, tight=False):
    """A two storey timber house (one storey for cottages): stone base, jettied upper floor, steep roof."""
    two = big or rng.random() < .6
    fr = Frame(x, z, ground(x, z) + 1, front, w, d)
    level_pad(*fr.box(1), fr.y - 1, 2 if tight else 6)
    clear(*fr.box(3))
    foundation(fr, rng=rng)
    fill, post, roof = style["fill"], style["post"], ROOFS[style["roofs"][rng.integers(len(style["roofs"]))]]
    for u in range(w):
        for v in range(d):
            fr.set(u, -1, v, S(style["floor"]))
            for y in range(0, 16):
                fr.set(u, y, v, 0)
    ground_fill = style["base"] if rng.random() < .55 else fill
    walls(fr, 0, w - 1, 0, d - 1, 0, 4 if not two else 3, ground_fill, post, rng=rng)
    top = 4 if not two else 3
    j = 0
    if two:
        j = 1   # the upper floor juts out over the street
        for u in range(-1, w + 1):
            axis = "x" if STEP[fr.dir("back")][0] else "z"
            fr.set(u, top, -1, log_("stripped_dark_oak_log", "x" if STEP[fr.dir("right")][0] else "z"))
        for u in (0, w - 1):
            fr.set(u, top - 1, -1, stair("dark_oak", fr.dir("back"), "top"))
        for u in range(w):
            for v in range(d):
                fr.set(u, top, v, S("spruce_planks"))
        walls(fr, 0, w - 1, -1, d - 1, top + 1, 3, fill, post, rng=rng)
        top += 4
        for y in range(0, top - 4):   # ladder up
            fr.set(1, y, d - 2, S("ladder", facing=fr.dir("front"), waterlogged="false"))
        fr.set(1, 3, d - 2, S("ladder", facing=fr.dir("front"), waterlogged="false"))
    gable_fill = fill[0] if isinstance(fill, list) else fill
    along = "v" if w <= d + 1 else "u"
    gable_roof(fr, 0, w - 1, -j, d - 1, top, roof, gable_fill, along)
    du = w // 2
    door(fr, du, 0, 0)
    fr.set(du, -1, -1, stair("cobblestone", fr.dir("back")))
    fr.set(du, 0, -1, 0); fr.set(du, 1, -1, 0)
    fr.set(du - 1, 1, -1, S("wall_torch", facing=fr.dir("front")))
    if not two:
        fr.set(du + 1, 1, -1, S("wall_torch", facing=fr.dir("front")))
    else:
        fr.set(du + 1, top - 5, -1, lantern(True))
    ch = chimney
    ch(fr, w - 2 if along == "v" else w - 1, d - 2, 0, top + min(w, d) // 2 + 2, "bricks" if rng.random() < .5 else "stone_bricks")
    # inside
    bed(fr, w - 2, d - 4 if d > 5 else 1, 0, ["red", "green", "blue", "brown"][rng.integers(4)])
    fr.set(1, 0, 1, S("crafting_table"))
    fr.set(1, 0, 2, S("barrel", facing="up", open="false"))
    fr.set(du, top - 5 if two else 3, d // 2, lantern(True))
    detail.dress_house(fr, rng, two, top)

# ---------------------------------------------------------------- public buildings
def stone_mix(rng):
    return [S("stone_bricks"), S("stone_bricks"), S("stone_bricks"), S("cracked_stone_bricks"), S("mossy_stone_bricks"), S("andesite")][rng.integers(6)]

def round_tower(cx, cz, r, base, height, rng, roof="deepslate_tile", banner="red"):
    clear(cx - r - 3, cz - r - 3, cx + r + 3, cz + r + 3)
    def disk(rad):
        return [(x, z) for x in range(-rad - 1, rad + 2) for z in range(-rad - 1, rad + 2) if math.hypot(x, z) <= rad + .35]
    inner = set(disk(r - 1))
    for dx, dz in disk(r):
        x, z = cx + dx, cz + dz
        for y in range(min(ground(x, z), base), base + height):
            if (dx, dz) not in inner or y <= base:
                put(x, y, z, stone_mix(rng))
            else:
                put(x, y, z, S("spruce_planks") if (y - base) % 6 == 0 else 0)
    top = base + height
    for dx, dz in disk(r + 1):          # overhanging fighting top
        q = math.hypot(dx, dz)
        put(cx + dx, top, cz + dz, S("stone_bricks"))
        if q > r + .35 - .99 + 1:
            put(cx + dx, top - 1, cz + dz, stair("stone_brick", "west" if dx > 0 else "east", "top") if abs(dx) > abs(dz) else stair("stone_brick", "north" if dz > 0 else "south", "top"))
            put(cx + dx, top + 1, cz + dz, S("stone_bricks"))
            if (dx + dz) % 2 == 0:
                put(cx + dx, top + 2, cz + dz, S("stone_bricks"))
    for k in range(4):                   # posts, then a tall cone roof
        dx, dz = [(r - 1, r - 1), (-r + 1, r - 1), (r - 1, -r + 1), (-r + 1, -r + 1)][k]
        for y in range(top + 1, top + 5):
            put(cx + dx, y, cz + dz, log_("dark_oak_log"))
    y, rad = top + 5, r + 1
    while rad >= 0:
        for dx, dz in disk(rad):
            q = math.hypot(dx, dz)
            if q > rad - 1.3:
                inward = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
                put(cx + dx, y, cz + dz, S(roof + "s" if roof == "deepslate_tile" else roof + "_planks"))
                put(cx + dx, y + 1, cz + dz, stair(roof, inward) if rad > 0 else slab(roof))
        y += 2 if rad > 1 else 1
        rad -= 1
    for i in range(4):
        put(cx, y + i, cz, fence("dark_oak", ()))
    put(cx, y + 3, cz, S(banner + "_wool")); put(cx + 1, y + 3, cz, S(banner + "_wool")); put(cx + 2, y + 3, cz, S(banner + "_wool"))
    put(cx + 1, y + 2, cz, S(banner + "_wool"))
    for y in range(base + 4, base + height - 2, 6):   # arrow slits
        for dx, dz in ((r, 0), (-r, 0), (0, r), (0, -r)):
            put(cx + dx, y, cz + dz, 0)
            put(cx + dx, y + 1, cz + dz, 0)
    put(cx, base + 1, cz, lantern())
    for dx, dz, f, side_f in ((r, 0, "east", "z"), (-r, 0, "west", "z"), (0, r, "south", "x"), (0, -r, "north", "x")):
        ox, oz = STEP[f]
        for y in range(base + 4, base + height - 2, 6):     # sill and hood round every slit
            detail.put_free(cx + dx + ox, y - 1, cz + dz + oz, stair("stone_brick", {"east": "west", "west": "east", "north": "south", "south": "north"}[f], "top"))
            detail.put_free(cx + dx + ox, y + 2, cz + dz + oz, slab("stone_brick"))
        if rng.random() < .5:
            detail.wall_banner(cx + dx + ox, base + height - 4, cz + dz + oz, f, banner)
    for dx, dz in disk(r + 1):                              # plinth and string courses
        q = math.hypot(dx, dz)
        if q > r + .35:
            f = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
            detail.put_free(cx + dx, ground(cx + dx, cz + dz) + 1, cz + dz, stair("cobblestone", f))
            detail.put_free(cx + dx, base + height // 2, cz + dz, slab("stone_brick", "top"))

def curtain_wall(points, rng, height=9, gates=()):
    """A thick crenellated wall through the points, stepping with the ground."""
    cells = {}
    for (ax, az), (bx_, bz) in zip(points, points[1:] + points[:1]):
        n = int(max(abs(bx_ - ax), abs(bz - az))) * 2 + 1
        for i in range(n + 1):
            x = ax + (bx_ - ax) * i / n; z = az + (bz - az) * i / n
            tx, tz = bx_ - ax, bz - az
            L = math.hypot(tx, tz) or 1
            nx, nz = -tz / L, tx / L
            for k in (-1, 0, 1):
                c = (int(round(x + nx * k)), int(round(z + nz * k)))
                if c not in cells or abs(k) < abs(cells[c][0]):
                    cells[c] = (k, nx, nz)
    for (x, z), (k, nx, nz) in cells.items():
        clear(x - 4, z - 4, x + 4, z + 4)
        if any(math.hypot(x - gx, z - gz) < 4.5 for gx, gz in gates):
            continue
        g = ground(x, z)
        base = min(g, W[z + HALF, x + HALF]) if not wet(x, z) else g
        top = max(g, int(W[z + HALF, x + HALF])) + height
        for y in range(base, top):
            put(x, y, z, stone_mix(rng))
        put(x, top, z, S("stone_bricks"))
        if k != 0:
            put(x, top + 1, z, S("stone_bricks") if (x + z) % 3 else wall_block("stone_brick", ()))
            if (x + z) % 3 == 0:
                put(x, top, z, S("chiseled_stone_bricks"))
    wall_trim(points, cells, height, gates)

def wall_trim(points, cells, height, gates):
    """Buttresses and banners on the outer face, stairs at the foot."""
    mx = sum(p[0] for p in points) / len(points); mz = sum(p[1] for p in points) / len(points)
    n = 0
    for (x, z), (k, nx, nz) in sorted(cells.items(), key=lambda c: math.atan2(c[0][1] - mz, c[0][0] - mx)):
        if abs(k) != 1 or any(math.hypot(x - gx, z - gz) < 8 for gx, gz in gates):
            continue
        ox, oz = x - mx, z - mz
        f = ("east" if ox > 0 else "west") if abs(ox) > abs(oz) else ("south" if oz > 0 else "north")
        px, pz = x + STEP[f][0], z + STEP[f][1]
        if (px, pz) in cells or math.hypot(px - mx, pz - mz) < math.hypot(x - mx, z - mz) or wet(px, pz):
            continue
        back = {"east": "west", "west": "east", "north": "south", "south": "north"}[f]
        g = ground(px, pz)
        n += 1
        if n % 9 == 0:
            for y in range(g + 1, g + height - 2):
                detail.put_free(px, y, pz, stone_mix(rng_trim))
            detail.put_free(px, g + height - 2, pz, stair("stone_brick", back))
        else:
            detail.put_free(px, g + 1, pz, stair("cobblestone", back))
            detail.put_free(px, g + height - 1, pz, stair("stone_brick", back, "top"))
            if n % 27 == 13:
                detail.wall_banner(px, g + height - 3, pz, f)

def gatehouse(x, z, outward, rng, banner):
    """Two towers and an arch with a portcullis, the road passing through."""
    ox, oz = STEP[outward]
    sx, sz = -oz, ox
    g = ground(x, z)
    for s in (-1, 1):
        round_tower(x + sx * 6 * s, z + sz * 6 * s, 3, g, 15, rng, "deepslate_tile", banner)
    for a in range(-4, 5):
        for t in (-2, -1, 0, 1, 2):
            px, pz = x + sx * a + ox * t, z + sz * a + oz * t
            arch = 5 if abs(a) <= 1 else (4 if abs(a) == 2 else 0)
            for y in range(g + 1, g + 12):
                if abs(a) <= 2 and y <= g + arch:
                    put(px, y, pz, 0)
                elif y < g + 11 or (a % 2 == 0 and abs(t) == 2):
                    put(px, y, pz, stone_mix(rng))
    for a in range(-2, 3):               # raised portcullis
        put(x + sx * a + ox * 2, g + 5, z + sz * a + oz * 2, S("iron_bars", waterlogged="false", **{d: str(d in (("east", "west") if sx else ("north", "south"))).lower() for d in DIRS}))
    for a in (-3, 3):
        put(x + sx * a + ox * 3, g + 4, z + sz * a + oz * 3, S("wall_torch", facing=outward))

def hall(x, z, front, w, d, rng, roof, banner, wall_h=8):
    """A great stone hall: buttresses, tall windows, steep roof. Used for the keep and the temple."""
    fr = Frame(x, z, ground(x, z) + 2, front, w, d)
    level_pad(*fr.box(2), fr.y - 1)
    clear(*fr.box(5))
    foundation(fr, 1)
    for u in range(w):
        for v in range(d):
            fr.set(u, -1, v, S("polished_andesite") if (u + v) % 2 else S("stone_bricks"))
            for y in range(0, wall_h + w // 2 + 4):
                fr.set(u, y, v, 0)
            if u in (0, w - 1) or v in (0, d - 1):
                for y in range(wall_h):
                    fr.set(u, y, v, stone_mix(rng))
    for v in range(2, d - 2, 4):
        for u, out, side in ((0, -1, "left"), (w - 1, w, "right")):
            for y in range(wall_h - 2):
                fr.set(out, y, v + 2 if v + 2 < d else v, S("stone_bricks"))
            fr.set(out, wall_h - 2, v + 2 if v + 2 < d else v, stair("stone_brick", fr.dir("right" if side == "left" else "left")))
            for y in range(2, wall_h - 2):
                fr.set(u, y, v, S(banner + "_stained_glass"))
                fr.set(u, y, v + 1, S("yellow_stained_glass"))
    gable_roof(fr, 0, w - 1, 0, d - 1, wall_h, roof, S("stone_bricks"), "v")
    m = w // 2
    for a in (-1, 0, 1):
        for y in range(0, 4 if a == 0 else 3):
            fr.set(m + a, y, 0, 0)
        fr.set(m + a, -1, -1, stair("stone_brick", fr.dir("back")))
    for a in (-2, 2):
        for y in range(0, 4):
            fr.set(m + a, y, -1, S("chiseled_stone_bricks") if y == 3 else wall_block("stone_brick", ()))
        fr.set(m + a, 4, -1, lantern())
    for v in range(3, d - 2, 5):
        fr.set(m, wall_h - 1, v, fence("dark_oak", ()))
        fr.set(m, wall_h - 2, v, lantern(True))
    for v in range(1, d - 4):
        fr.set(m, 0, v, S(banner + "_carpet"))
    for a in (-1, 0, 1):
        fr.set(m + a, 0, d - 3, stair("dark_oak", fr.dir("front")) if a == 0 else S("chiseled_stone_bricks"))
    return fr

def keep(x, z, front, rng, banner):
    fr = hall(x, z, front, 15, 27, rng, "deepslate_tile", banner, 11)
    for u, v in ((-1, -1), (15, -1), (-1, 27), (15, 27)):
        tx, tz = fr.world(u, v)
        round_tower(tx, tz, 4, fr.y - 1, 24, rng, "deepslate_tile", banner)

def temple(x, z, front, rng, banner):
    fr = hall(x, z, front, 11, 21, rng, "dark_oak", banner, 9)
    tx, tz = fr.world(5, 23)
    round_tower(tx, tz, 3, fr.y - 1, 28, rng, "dark_oak", banner)

def well(x, z, rng):
    g = ground(x, z)
    clear(x - 4, z - 4, x + 4, z + 4)
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            edge = max(abs(dx), abs(dz)) == 2
            if edge:
                put(x + dx, g + 1, z + dz, S("stone_bricks"))
            else:
                put(x + dx, g + 1, z + dz, S("water", level="0"))
                put(x + dx, g, z + dz, S("water", level="0"))
                put(x + dx, g - 1, z + dz, S("cobblestone"))
    for dx, dz in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        for y in (2, 3, 4):
            put(x + dx, g + y, z + dz, fence("spruce", ()))
    for r, y in ((3, 5), (2, 6), (1, 7)):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if max(abs(dx), abs(dz)) == r:
                    f = "east" if dx == -r else "west" if dx == r else "south" if dz == -r else "north"
                    put(x + dx, g + y, z + dz, stair("dark_oak", f))
    put(x, g + 8, z, slab("dark_oak"))
    put(x, g + 7, z, S("dark_oak_planks")); put(x, g + 6, z, lantern(True))

def stall(x, z, rng):
    g = ground(x, z)
    cols = ["red", "yellow", "blue", "green", "orange", "white"]
    c = cols[rng.integers(5)]
    for dx in (-2, 2):
        for dz in (-1, 1):
            for y in (1, 2, 3):
                put(x + dx, g + y, z + dz, fence("oak", ()))
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            put(x + dx, g + 4 - (abs(dz) == 2), z + dz, S((c if (dx + 2) % 2 == 0 else "white") + "_wool"))
    goods = [log_("hay_block"), S("melon"), S("pumpkin"), S("barrel", facing="up", open="false"), S("composter", level="6"), S("decorated_pot", facing="north", cracked="false", waterlogged="false")]
    for dx in range(-1, 2):
        put(x + dx, g + 1, z + 1, goods[rng.integers(5)])

def lamp(x, z):
    if wet(x, z):
        return
    g = ground(x, z)
    put(x, g + 1, z, wall_block("cobblestone", ()))
    put(x, g + 2, z, fence("spruce", ()))
    put(x, g + 3, z, fence("spruce", ()))
    put(x, g + 4, z, lantern())
    clear(x, z, x, z)

def tree(x, z, rng):
    g = ground(x, z)
    h = int(rng.integers(4, 7))
    kind = "oak" if rng.random() < .8 else "flowering_azalea"
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            for dy in range(-2, 3):
                if dx * dx + dz * dz + dy * dy * 2 <= 8 + rng.integers(-1, 2):
                    put(x + dx, g + h + dy, z + dz, leaves(kind))
    for y in range(1, h + 1):
        put(x, g + y, z, log_("oak_log"))

def garden(x, z, rng):
    crop = [("wheat", 7), ("carrots", 7), ("beetroots", 3)][rng.integers(3)]
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            px, pz = x + dx, z + dz
            g = ground(px, pz)
            if abs(dx) == 2 or abs(dz) == 2:
                if not (dx == 0 and dz == 2):
                    put(px, g + 1, pz, leaves("oak"))
            elif dx == 0:
                put(px, g, pz, S("dirt_path"))
            else:
                put(px, g, pz, S("farmland", moisture="7"))
                put(px, g + 1, pz, S(crop[0], age=str(crop[1])))

def field(x, z, w, d, rng, crop):
    """A fenced, ploughed strip with water channels."""
    ys = [ground(x + i, z + j) for i in range(0, w, 3) for j in range(0, d, 3)]
    if any(wet(x + i, z + j) for i in range(-1, w + 1, 2) for j in range(-1, d + 1, 2)):
        return False
    y = int(np.median(ys))
    level_pad(x - 1, z - 1, x + w, z + d, y, 5)
    clear(x - 3, z - 3, x + w + 2, z + d + 2)
    ages = {"wheat": 7, "carrots": 7, "potatoes": 7, "beetroots": 3}
    for i in range(-1, w + 1):
        for j in range(-1, d + 1):
            px, pz = x + i, z + j
            if i in (-1, w) or j in (-1, d):
                sides = set()
                if j in (-1, d): sides |= {d_ for d_, c in (("west", i > -1), ("east", i < w)) if c}
                if i in (-1, w): sides |= {d_ for d_, c in (("north", j > -1), ("south", j < d)) if c}
                put(px, y + 1, pz, fence("oak", sides))
                if i in (-1, w) and j in (-1, d):
                    put(px, y + 2, pz, lantern())
                continue
            for yy in range(y + 1, y + 4):
                put(px, yy, pz, 0)
            if i % 5 == 2:
                put(px, y, pz, S("water", level="0"))
            else:
                put(px, y, pz, S("farmland", moisture="7"))
                put(px, y + 1, pz, S(crop, age=str(ages[crop])))
    if rng.random() < .6:                # scarecrow
        sx, sz = x + w // 2, z + d // 2
        for yy in (1, 2):
            put(sx, y + yy, sz, fence("oak", ()))
        put(sx, y + 3, sz, log_("hay_block")); put(sx, y + 4, sz, S("carved_pumpkin", facing="south"))
    return True

def windmill(x, z, front, rng):
    g = ground(x, z)
    level_pad(x - 7, z - 7, x + 7, z + 7, g)
    clear(x - 12, z - 12, x + 12, z + 12)
    for y in range(0, 18):
        r = 5.2 - y * .11
        for dx in range(-6, 7):
            for dz in range(-6, 7):
                q = math.hypot(dx, dz)
                if q <= r:
                    shell = q > r - 1.15 or y == 0
                    put(x + dx, g + 1 + y, z + dz, (stone_mix(rng) if y < 5 else S("calcite")) if shell else 0)
    for i, r in enumerate((5, 4, 3, 2, 1, 0)):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if math.hypot(dx, dz) <= r + .4:
                    put(x + dx, g + 19 + i, z + dz, S("dark_oak_planks"))
    fx, fz = STEP[front]
    sx, sz = -fz, fx
    hx, hy, hz = x + fx * 6, g + 15, z + fz * 6
    for k in (4, 5):
        put(x + fx * k, hy, z + fz * k, log_("stripped_spruce_log", "x" if fx else "z"))
    for du, dv in ((1, 1), (-1, 1), (-1, -1), (1, -1)):   # four sails on the diagonals
        for i in range(0, 11):
            put(hx + sx * du * i, hy + dv * i, hz + sz * du * i, log_("stripped_spruce_log"))
            if i > 1:
                for j in (1, 2, 3):
                    ou, ov = (-du * j, 0) if du * dv > 0 else (0, -dv * j)
                    put(hx + sx * (du * i + ou), hy + dv * i + ov, hz + sz * (du * i + ou), S("white_wool"))
    for y in (1, 2):
        put(x + fx * 5, g + y, z + fz * 5, 0)
        put(x + fx * 4, g + y, z + fz * 4, 0)

def watchtower(x, z, rng, banner):
    g = ground(x, z)
    level_pad(x - 6, z - 6, x + 6, z + 6, g)
    round_tower(x, z, 4, g, 20, rng, "deepslate_tile", banner)
    for y in (1, 2):
        put(x, g + y, z + 4, 0)

def boundary_stone(x, z, banner):
    if wet(x, z) or ground(x, z) > 150:
        return
    g = ground(x, z)
    clear(x - 2, z - 2, x + 2, z + 2)
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            put(x + dx, g, z + dz, S("cobblestone"))
    for y in (1, 2, 3):
        put(x, g + y, z, S("chiseled_stone_bricks") if y == 3 else wall_block("mossy_stone_brick", ()))
    put(x, g + 4, z, S(banner + "_banner", rotation="0"))
    block_entity(x, g + 4, z, {"id": "minecraft:banner", "patterns": [{"pattern": "minecraft:circle", "color": "yellow"},
                                                                      {"pattern": "minecraft:border", "color": "black"}]})

# ---------------------------------------------------------------- roads and bridges
def find_path(a, b_, step=5):
    """A* over a coarse grid: prefers flat ground, crosses water only where it has to."""
    def cost(p, q):
        x, z = q[0] * step, q[1] * step
        if abs(x) > 4900 or abs(z) > 4900:
            return 1e9
        rise = abs(ground(x, z) - ground(p[0] * step, p[1] * step))
        c = math.hypot(q[0] - p[0], q[1] - p[1])
        return c * (1 + (rise / 2) ** 2 + (9 if wet(x, z) else 0))
    s, t = (a[0] // step, a[1] // step), (b_[0] // step, b_[1] // step)
    best = {s: 0}; came = {}
    heap = [(0, s)]
    while heap:
        _, p = heapq.heappop(heap)
        if p == t:
            break
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            q = (p[0] + dx, p[1] + dz)
            c = best[p] + cost(p, q)
            if c < best.get(q, 1e18):
                best[q] = c; came[q] = p
                heapq.heappush(heap, (c + math.hypot(q[0] - t[0], q[1] - t[1]), q))
    path = [t]
    while path[-1] != s:
        path.append(came[path[-1]])
    pts = np.array([(x * step, z * step) for x, z in path[::-1]], float)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    q = np.arange(0, d[-1], 1.0)
    px = ndimage.gaussian_filter1d(np.interp(q, d, pts[:, 0]), 5, mode="nearest")
    pz = ndimage.gaussian_filter1d(np.interp(q, d, pts[:, 1]), 5, mode="nearest")
    return [(int(round(x)), int(round(z))) for x, z in zip(px, pz)]

def bridge(pts, rng):
    """Stone bridge over a run of wet points (with a few dry ones on each bank)."""
    deck = max(int(W[z + HALF, x + HALF]) for x, z in pts) + 3
    n = len(pts)
    for i, (x, z) in enumerate(pts):
        a, c = pts[max(0, i - 3)], pts[min(n - 1, i + 3)]
        L = math.hypot(c[0] - a[0], c[1] - a[1]) or 1
        nx, nz = -(c[1] - a[1]) / L, (c[0] - a[0]) / L
        y = min(deck, ground(*pts[0]) + i // 2 + 1, ground(*pts[-1]) + (n - 1 - i) // 2 + 1)
        for k in (-3, -2.5, -2, -1, 0, 1, 2, 2.5, 3):
            px, pz = int(round(x + nx * k)), int(round(z + nz * k))
            put(px, y, pz, S("stone_bricks") if abs(k) >= 2.5 else S("cobblestone"))
            put(px, y - 1, pz, S("stone_bricks"))
            for yy in range(y + 1, y + 4):
                if abs(k) < 2.5:
                    put(px, yy, pz, 0)
            if abs(k) == 3:
                put(px, y + 1, pz, wall_block("stone_brick", ()))
                if i % 9 == 4:
                    put(px, y + 2, pz, wall_block("stone_brick", ())); put(px, y + 3, pz, lantern())
            if i % 11 < 3 and wet(px, pz):                 # piers
                for yy in range(ground(px, pz), y - 1):
                    put(px, yy, pz, stone_mix(rng))
        clear(x - 4, z - 4, x + 4, z + 4)

def road_surface(px, pz, paved):
    """Calm, patchy road paint: one main block with soft blotches, not a chequerboard."""
    n = math.sin(px * .41 + pz * .17) + math.sin(pz * .37 - px * .23) + math.sin((px + pz) * .11)
    if paved:
        return S("cobblestone" if n > .9 else "andesite" if n < -1.1 else "gravel" if (px * 7 + pz * 13) % 29 == 0 else "stone_bricks" if (px * 3 + pz * 5) % 17 == 0 else "cobblestone")
    return S("coarse_dirt" if n > 1.3 else "packed_mud" if n < -1.8 else "dirt_path")

def road(path, rng, width=2, lamps=True, paved=False):
    done = set()
    i = 0
    n = len(path)
    while i < n:
        x, z = path[i]
        if wet(x, z):
            j = i
            while j < n - 1 and (wet(*path[j]) or any(wet(*path[min(n - 1, j + k)]) for k in range(1, 6))):
                j += 1
            bridge(path[max(0, i - 5):min(n, j + 5)], rng)
            i = j + 1
            continue
        for dx in range(-width, width + 1):
            for dz in range(-width, width + 1):
                px, pz = x + dx, z + dz
                if dx * dx + dz * dz > width * width + 1 or (px, pz) in done or wet(px, pz):
                    continue
                done.add((px, pz)); ROAD.add((px, pz))
                if get(px, ground(px, pz) + 1, pz) is None:
                    put(px, ground(px, pz), pz, paved(px, pz) if callable(paved) else road_surface(px, pz, paved))
                    put(px, ground(px, pz) + 1, pz, 0)
        clear(x - width - 2, z - width - 2, x + width + 2, z + width + 2)
        if lamps and i % 28 == 14 and i + 1 < n:
            tx, tz = path[i + 1][0] - x, path[i + 1][1] - z
            L = math.hypot(tx, tz) or 1
            lx, lz = int(round(x - tz / L * (width + 2))), int(round(z + tx / L * (width + 2)))
            if get(lx, ground(lx, lz) + 1, lz) is None:
                lamp(lx, lz)
        i += 1

# ---------------------------------------------------------------- settlements
def free(boxes, box, gap=2):
    x0, z0, x1, z1 = box
    return all(x1 + gap < a or x0 - gap > c or z1 + gap < b_ or z0 - gap > d for a, b_, c, d in boxes)

def dry_and_flat(box, slack=5):
    x0, z0, x1, z1 = box
    hs = []
    for x in range(x0 - 1, x1 + 2, 2):
        for z in range(z0 - 1, z1 + 2, 2):
            if wet(x, z):
                return False
            hs.append(ground(x, z))
    return max(hs) - min(hs) <= slack

def houses_along(path, boxes, rng, style, road_w, chance=.9, limit=999, inside=None, big=False, tight=False):
    count = 0
    for side in (1, -1):
        i = int(rng.integers(2, 8))
        while i < len(path) - 2 and count < limit:
            x, z = path[i]
            tx, tz = path[min(len(path) - 1, i + 3)][0] - path[max(0, i - 3)][0], path[min(len(path) - 1, i + 3)][1] - path[max(0, i - 3)][1]
            nx, nz = (-tz, tx) if side > 0 else (tz, -tx)
            front = ("west" if nx > 0 else "east") if abs(nx) > abs(nz) else ("north" if nz > 0 else "south")
            w, d = int(rng.choice([7, 7, 9])), int(rng.choice([7, 8, 9, 11]))
            back = STEP[front]
            if tight:
                w = 7; d = int(rng.choice([7, 7, 9]))
            off = road_w + (1 if tight else 3) + max(w, d) // 2 + int(rng.integers(0, 2 if tight else 3))
            cx, cz = x - back[0] * off, z - back[1] * off
            fr = Frame(cx, cz, 0, front, w, d)
            box = fr.box(0 if tight else 1)
            if (rng.random() < chance and free(boxes, box, 0 if tight else 1) and off_road(box) and dry_and_flat(box)
                    and (inside is None or inside(box))):
                house(cx, cz, front, w, d, rng, style, big and rng.random() < .5, tight)
                boxes.append(box)
                count += 1
                i += w + 1
            else:
                i += 4
    return count

def pick_sites(n_villages=4):
    """Flat, dry ground near (but not on) water inside the kingdom: a capital and its villages."""
    st = 10
    h = H[::st, ::st].astype(np.float32)
    w = (H < W)[::st, ::st]
    rough = ndimage.maximum_filter(h, 15) - ndimage.minimum_filter(h, 15)
    water = ndimage.distance_transform_edt(~w) * st
    share = ndimage.uniform_filter(w.astype(np.float32), 19)
    n = h.shape[0]
    ax = np.arange(n) * st - HALF
    x, z = np.meshgrid(ax, ax)
    in_k = ((x - 100) / 1400.0) ** 2 + ((z + 900) / 1100.0) ** 2 < 1
    score = in_k * (water > 40) / (2 + rough) * np.clip(1 - share * 5, 0, 1) * np.where(water < 260, 1.0, .4)
    score = score * np.exp(-(((x - 100) / 900.0) ** 2 + ((z + 900) / 800.0) ** 2))
    cz, cx = np.unravel_index(np.argmax(score), score.shape)
    cap = (int(cx * st - HALF), int(cz * st - HALF))
    base = in_k * (water > 30) / (2 + rough) * np.clip(1 - share * 4, 0, 1)
    villages = []
    dist = np.hypot(x - cap[0], z - cap[1])
    base = base * ((dist > 420) & (dist < 850))
    for _ in range(n_villages):
        vz, vx = np.unravel_index(np.argmax(base), base.shape)
        v = (int(vx * st - HALF), int(vz * st - HALF))
        villages.append(v)
        ang = np.arctan2(z - cap[1], x - cap[0]); va = math.atan2(v[1] - cap[1], v[0] - cap[0])
        off = np.abs(np.angle(np.exp(1j * (ang - va))))
        base = base * (np.hypot(x - v[0], z - v[1]) > 420) * (off > 1.0)
    return cap, villages

BANNER = "red"
R_WALL = 100

def capital(cx, cz, rng, style):
    g = ground(cx, cz)
    # even out the ground inside the walls so streets are walkable
    R = R_WALL + 14
    sub = H[cz - R + HALF:cz + R + 1 + HALF, cx - R + HALF:cx + R + 1 + HALF]
    wsub = W[cz - R + HALF:cz + R + 1 + HALF, cx - R + HALF:cx + R + 1 + HALF]
    dry = sub >= wsub
    smooth = ndimage.gaussian_filter(np.where(dry, sub, g).astype(np.float32), 9)
    yy, xx = np.ogrid[-R:R + 1, -R:R + 1]
    t = np.clip((R - np.hypot(xx, yy)) / 22, 0, 1)
    sub[dry] = np.round(sub * (1 - t) + (smooth * .7 + g * .3) * t)[dry].astype(sub.dtype)
    clear(cx - R, cz - R, cx + R, cz + R)

    boxes = []
    pts = [(int(cx + (R_WALL + rng.integers(-7, 8)) * math.cos(a)), int(cz + (R_WALL + rng.integers(-7, 8)) * math.sin(a)))
           for a in np.linspace(0, 2 * math.pi, 13)[:-1] + .26]
    def on_ring(a):
        ang = [math.atan2(p[1] - cz, p[0] - cx) % (2 * math.pi) for p in pts]
        for i in range(len(pts)):
            a0, a1 = ang[i], ang[(i + 1) % len(pts)]
            span = (a1 - a0) % (2 * math.pi)
            if (a - a0) % (2 * math.pi) <= span:
                f = ((a - a0) % (2 * math.pi)) / span
                p, q = pts[i], pts[(i + 1) % len(pts)]
                return (int(p[0] + (q[0] - p[0]) * f), int(p[1] + (q[1] - p[1]) * f))
    gates = [(on_ring(math.pi * .5), "south"), (on_ring(math.pi), "west"), (on_ring(0.02), "east")]
    curtain_wall(pts, rng, 9, [p for p, _ in gates])
    for p in pts:
        if all(math.hypot(p[0] - q[0], p[1] - q[1]) > 16 for q, _ in gates):
            round_tower(p[0], p[1], 4, ground(*p), 15, rng, "deepslate_tile", BANNER)
    for (gx, gz), out in gates:
        gatehouse(gx, gz, out, rng, BANNER)
        boxes.append((gx - 10, gz - 10, gx + 10, gz + 10))

    # market square
    for x in range(cx - 17, cx + 18):
        for z in range(cz - 17, cz + 18):
            if not wet(x, z) and math.hypot(x - cx, z - cz) < 17.5:
                put(x, ground(x, z), z, S(["stone_bricks", "cobblestone", "andesite", "gravel", "cracked_stone_bricks"][(x * 13 + z * 7 + x * z) % 5]))
                put(x, ground(x, z) + 1, z, 0)
    well(cx, cz, rng)
    for sx, sz in ((-10, -6), (-10, 6), (10, -6), (10, 6), (-4, 12), (5, -12)):
        stall(cx + sx, cz + sz, rng)
    boxes.append((cx - 17, cz - 17, cx + 17, cz + 17))

    # the keep to the north, on its own raised court
    kx, kz = cx, cz - 58
    ky = ground(kx, kz) + 7
    level_pad(kx - 17, kz - 22, kx + 17, kz + 20, ky, 7)
    for x in range(kx - 18, kx + 19):
        for z in range(kz - 23, kz + 22):
            if x in (kx - 18, kx + 18) or z in (kz - 23, kz + 21):
                for y in range(ky - 8, ky + 1):
                    put(x, y, z, stone_mix(rng))
                if not (z == kz + 21 and abs(x - kx) <= 3):
                    put(x, ky + 1, z, S("stone_bricks"))
                    if (x + z) % 2:
                        put(x, ky + 2, z, wall_block("stone_brick", ()))
    keep(kx, kz - 1, "south", rng, BANNER)
    for i in range(0, 9):                     # the great stair
        for a in range(-3, 4):
            z = kz + 22 + i
            y = ky - i
            put(kx + a, y, z, stair("stone_brick", "north"))
            for yy in range(ground(kx + a, z), y):
                put(kx + a, yy, z, S("stone_bricks"))
            for yy in range(y + 1, y + 5):
                put(kx + a, yy, z, 0)
    boxes.append((kx - 24, kz - 29, kx + 24, kz + 32))
    temple(cx + 52, cz - 24, "west", rng, BANNER)
    boxes.append((cx + 36, cz - 35, cx + 72, cz - 13))

    streets = []
    def street(a, b_, w=3):
        p = find_path(a, b_, 4)
        road(p, rng, w, lamps=True, paved=True)
        streets.append(p)
    for (gx, gz), out in gates:
        ox, oz = STEP[out]
        street((cx + ox * 17, cz + oz * 17), (gx - ox * 2, gz - oz * 2))
    street((cx, cz - 16), (cx, cz - 27))
    for r, a0, a1 in ((40, .05, math.pi * .95), (68, .0, math.pi * 1.0), (42, math.pi * 1.02, math.pi * 1.3),
                       (70, math.pi * .98, math.pi * 1.32), (70, -math.pi * .32, .02),
                      (55, .1, math.pi * .9), (84, .15, math.pi * .85), (55, math.pi * 1.04, math.pi * 1.28), (84, math.pi * 1.02, math.pi * 1.25)):
        arc = [(int(cx + r * math.cos(a)), int(cz + r * math.sin(a))) for a in np.linspace(a0, a1, int(r * abs(a1 - a0)))]
        road(arc, rng, 2, lamps=False, paved=r < 60)
        streets.append(arc)
    inside = lambda bx: all(math.hypot(x - cx, z - cz) < R_WALL - 12 for x in (bx[0], bx[2]) for z in (bx[1], bx[3]))
    total = 0
    for p in streets:
        total += houses_along(p, boxes, rng, style, 3, 1.0, inside=inside, big=True, tight=True)
    total += detail.infill(cx, cz, R_WALL - 12, rng, style, boxes, 2500, 45)
    for p in streets[:4]:
        detail.festoon(p, rng)
    inside_road = [c for c in ROAD if math.hypot(c[0] - cx, c[1] - cz) < R_WALL - 8]
    detail.roadside(inside_road, rng, 170)
    for k in range(7):
        a = k * .9 + .4
        stall(int(cx + 12.5 * math.cos(a)), int(cz + 12.5 * math.sin(a)), rng)
    detail.populate(inside_road, rng, 55, (("cat", 8), ("chicken", 6)))
    detail.populate([c for c in inside_road if math.hypot(c[0] - cx, c[1] - cz) < 18], rng, 18, (("iron_golem", 1),))
    # kitchen gardens and shade trees in the gaps behind the houses
    for _ in range(1400):
        ang = rng.random() * 6.28; r = R_WALL * math.sqrt(rng.random()) * .9
        x, z = int(cx + r * math.cos(ang)), int(cz + r * math.sin(ang))
        box = (x - 3, z - 3, x + 3, z + 3)
        if free(boxes, box, 0) and off_road(box) and dry_and_flat(box, 3):
            if rng.random() < .6:
                tree(x, z, rng)
            else:
                garden(x, z, rng)
            boxes.append(box)
    return gates, total

def village(vx, vz, toward, rng, style, index):
    """A lane with houses, a well green, fields round the edge and a mill."""
    a = math.atan2(toward[1] - vz, toward[0] - vx)
    ux, uz = math.cos(a), math.sin(a)
    lane = []
    for t in range(-62, 63):
        bend = math.sin(t / 26 + index) * 11
        lane.append((int(round(vx + ux * t - uz * bend)), int(round(vz + uz * t + ux * bend))))
    mid = lane[62]
    cross = [(int(round(mid[0] - uz * t + ux * math.sin(t / 17) * 6)), int(round(mid[1] + ux * t + uz * math.sin(t / 17) * 6))) for t in range(-45, 46)]
    road(lane, rng, 2)
    road(cross, rng, 1, lamps=False)
    boxes = []
    wx, wz = mid[0] + 9, mid[1] + 9
    well(wx, wz, rng); boxes.append((wx - 4, wz - 4, wx + 4, wz + 4))
    n = houses_along(lane, boxes, rng, style, 2, .85, 13) + houses_along(cross, boxes, rng, style, 1, .8, 7)
    crops = ["wheat", "wheat", "carrots", "potatoes", "beetroots"]
    made = 0
    for k in range(90):
        if made >= 9:
            break
        ang = rng.random() * 6.28; r = rng.uniform(48, 105)
        fw, fd = int(rng.integers(12, 24)), int(rng.integers(12, 24))
        x, z = int(vx + r * math.cos(ang) - fw / 2), int(vz + r * math.sin(ang) - fd / 2)
        box = (x - 2, z - 2, x + fw + 2, z + fd + 2)
        if free(boxes, box) and off_road(box) and dry_and_flat(box, 6) and field(x, z, fw, fd, rng, crops[rng.integers(5)]):
            boxes.append(box); made += 1
    for k in range(60):
        ang = rng.random() * 6.28; r = rng.uniform(55, 100)
        x, z = int(vx + r * math.cos(ang)), int(vz + r * math.sin(ang))
        box = (x - 12, z - 12, x + 12, z + 12)
        if free(boxes, box) and off_road(box) and dry_and_flat(box, 5):
            windmill(x, z, "south", rng); boxes.append(box)
            break
    n += detail.infill(vx, vz, 62, rng, style, boxes, 900, 12)
    detail.pens(vx, vz, rng, boxes, ("cow", "sheep", "pig", "chicken"), 24, 80)
    near = [c for c in ROAD if math.hypot(c[0] - vx, c[1] - vz) < 62]
    detail.roadside(near, rng, 45)
    detail.scatter_trees(vx, vz, 8, 75, rng, boxes, 500, 40)
    detail.populate(near, rng, 16, (("cat", 2), ("horse", 2), ("chicken", 4)))
    LANES.append(lane)
    return n, made

def apply(G, ex):
    global H, W, OVER, CLEAR, B
    H, W, B = G["H"], G["water"], ex.b
    OVER = {}; BE.clear(); ROAD.clear(); detail.ENTS.clear(); LANES.clear()
    CLEAR = np.zeros(H.shape, bool)
    rng = np.random.default_rng(1500)
    style = dict(fill=[S("calcite"), S("calcite"), S("calcite"), S("white_terracotta")],
                 post="stripped_dark_oak_log", base=[S("stone_bricks"), S("cobblestone"), S("stone_bricks"), S("andesite")],
                 floor="spruce_planks", roofs=["oak", "brick", "slate", "oak", "red"])
    thatch = dict(style, post="stripped_spruce_log", fill=[S("mushroom_stem"), S("calcite"), S("calcite")],
                  roofs=["spruce", "oak", "spruce"])
    cap, villages = pick_sites()
    gates, houses = capital(*cap, rng, style)
    print("capital", cap, "houses", houses, flush=True)
    towers = []
    for i, v in enumerate(villages):
        n, f = village(*v, cap, rng, thatch, i)
        # road from the nearest gate, stopping at the end of the village lane
        (gx, gz), out = min(gates, key=lambda q: math.hypot(q[0][0] - v[0], q[0][1] - v[1]))
        ox, oz = STEP[out]
        d = math.hypot(cap[0] - v[0], cap[1] - v[1])
        end = (int(v[0] + (cap[0] - v[0]) / d * 62), int(v[1] + (cap[1] - v[1]) / d * 62))
        p = find_path((gx + ox * 9, gz + oz * 9), end)
        road(p, rng, 2)
        road([(gx + ox * t, gz + oz * t) for t in range(-3, 10)], rng, 2, lamps=False)
        print("village", v, "houses", n, "fields", f, "road", len(p), flush=True)
    # open ground round the walls, then the capital's own farms
    cx, cz = cap
    yy, xx = np.ogrid[-150:151, -150:151]
    CLEAR[cz - 150 + HALF:cz + 151 + HALF, cx - 150 + HALF:cx + 151 + HALF] |= np.hypot(xx, yy) < 150
    boxes, made = [], 0
    for _ in range(500):
        if made >= 22:
            break
        ang = rng.random() * 6.28; r = rng.uniform(128, 190)
        fw, fd = int(rng.integers(14, 26)), int(rng.integers(14, 26))
        x, z = int(cx + r * math.cos(ang) - fw / 2), int(cz + r * math.sin(ang) - fd / 2)
        box = (x - 2, z - 2, x + fw + 2, z + fd + 2)
        if free(boxes, box) and off_road(box) and dry_and_flat(box, 6) and field(x, z, fw, fd, rng, ["wheat", "wheat", "carrots", "potatoes", "beetroots"][rng.integers(5)]):
            boxes.append(box); made += 1
    print("capital fields", made, flush=True)
    detail.pens(cx, cz, rng, boxes, ("cow", "sheep", "horse", "pig"), 125, 180)
    print("orchard trees", detail.scatter_trees(cx, cz, 122, 190, rng, boxes, 2500, 130), flush=True)
    # territory: boundary stones all round and watchtowers looking outward
    reach = max(math.hypot(v[0] - cap[0], v[1] - cap[1]) for v in villages) + 230
    for k, a in enumerate(np.linspace(0, 2 * math.pi, int(reach * 6.28 / 110), endpoint=False)):
        x, z = int(cap[0] + reach * math.cos(a)), int(cap[1] + reach * math.sin(a))
        if abs(x) < 4800 and abs(z) < 4800:
            boundary_stone(x, z, BANNER)
    for a in np.linspace(.4, 2 * math.pi + .4, 7)[:-1]:
        for r in np.arange(reach - 20, reach - 140, -15):
            x, z = int(cap[0] + r * math.cos(a)), int(cap[1] + r * math.sin(a))
            if dry_and_flat((x - 6, z - 6, x + 6, z + 6), 6):
                watchtower(x, z, rng, BANNER); towers.append((x, z))
                break
    import kingdoms
    more = kingdoms.build_all(cap)
    G["ents"] = list(detail.ENTS)
    print("people and animals", len(detail.ENTS), flush=True)
    G["over"] = {k: v for k, v in OVER.items()}
    G["be"] = dict(BE)
    G["clear"] = CLEAR
    print("blocks placed", sum(len(v) for v in OVER.values()), "towers", len(towers), flush=True)
    return dict(more=more, lanes=LANES, capital=cap, villages=villages, towers=towers, reach=reach)
