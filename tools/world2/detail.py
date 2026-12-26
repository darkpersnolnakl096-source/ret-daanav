"""The second layer of the settlements: trims, props, greenery, animals and people."""
import math
import numpy as np
import build as B

ENTS = []
BANNER_PATTERN = [{"pattern": "minecraft:circle", "color": "yellow"}, {"pattern": "minecraft:border", "color": "black"}]

def empty(x, y, z):
    return not B.get(x, y, z)

def put_free(x, y, z, state):
    if empty(x, y, z):
        B.put(x, y, z, state)
        return True
    return False

def mob(x, y, z, kind, **extra):
    ENTS.append((x, y, z, kind, extra))

def villager(x, y, z, rng):
    jobs = ["farmer", "fisherman", "shepherd", "librarian", "toolsmith", "butcher", "cartographer", "mason", "none"]
    mob(x, y, z, "villager", VillagerData={"profession": "minecraft:" + jobs[rng.integers(len(jobs))], "type": "minecraft:plains", "level": 2})

def wall_banner(x, y, z, facing, color="red"):
    if put_free(x, y, z, B.S(color + "_wall_banner", facing=facing)):
        B.block_entity(x, y, z, {"id": "minecraft:banner", "patterns": BANNER_PATTERN})

FLOWERS = ["poppy", "dandelion", "cornflower", "azure_bluet", "oxeye_daisy", "allium", "orange_tulip", "pink_tulip"]

def bush(x, y, z, rng):
    put_free(x, y, z, B.leaves(["oak", "azalea", "flowering_azalea", "spruce"][rng.integers(4)]))

# ---------------------------------------------------------------- houses
def dress_house(fr, rng, two, top):
    """Porch, lean-to, planting and clutter round one house; only fills air."""
    w, d = fr.w, fr.d
    def p(u, y, v, state):
        x, z = fr.world(u, v)
        return put_free(x, fr.y + y, z, state)
    du = w // 2
    if rng.random() < .65:                       # porch over the door
        kind = ["spruce", "dark_oak", "brick", "cobblestone"][rng.integers(4)]
        for u in range(du - 2, du + 3):
            p(u, 2 if abs(u - du) == 2 else 3, -1, B.slab(kind, "bottom" if abs(u - du) == 2 else "bottom"))
        if rng.random() < .5:
            for u in (du - 2, du + 2):
                for y in (0, 1):
                    p(u, y, -1, B.fence("spruce", ()))
    for u in range(-1, w + 1):                   # planting along the front
        if abs(u - du) > 1 and rng.random() < .45:
            x, z = fr.world(u, -1)
            if rng.random() < .5:
                bush(x, fr.y, z, rng)
            else:
                p(u, 0, -1, B.S("potted_" + FLOWERS[rng.integers(6)]) if rng.random() < .4 else B.S("barrel", facing="up", open="false"))
    side, out = (w, 1) if rng.random() < .5 else (-1, -1)
    if rng.random() < .6:                        # lean-to with a woodpile
        roof = ["spruce", "dark_oak", "cobblestone"][rng.integers(3)]
        for v in range(1, d - 1):
            p(side, 3, v, B.stair(roof, fr.dir("left" if out > 0 else "right")))
            p(side + out, 2, v, B.slab(roof, "top"))
        for v in (1, d - 2):
            for y in (0, 1):
                p(side + out, y, v, B.fence("oak", ()))
        for v in range(2, d - 2):
            r = rng.random()
            if r < .45:
                p(side, 0, v, B.log_("oak_log", "x" if B.STEP[fr.dir("right")][0] else "z"))
                if r < .25:
                    p(side, 1, v, B.log_("oak_log", "x" if B.STEP[fr.dir("right")][0] else "z"))
            elif r < .7:
                p(side, 0, v, B.log_("hay_block"))
            elif r < .85:
                p(side, 0, v, B.S("cauldron"))
    else:                                        # flower strip and a climbing hedge
        for v in range(0, d):
            r = rng.random()
            if r < .35:
                x, z = fr.world(side, v)
                bush(x, fr.y, z, rng)
                if r < .15:
                    bush(x, fr.y + 1, z, rng)
            elif r < .6:
                p(side, 0, v, B.S("potted_" + FLOWERS[rng.integers(6)]))
    for v in range(d):                           # back wall
        if rng.random() < .35:
            x, z = fr.world(rng.integers(0, w), d)
            bush(x, fr.y, z, rng)

# ---------------------------------------------------------------- street furniture
def cart(x, z, rng):
    g = B.ground(x, z)
    cells = [(x, z), (x + 1, z), (x + 2, z)]
    if any(not empty(cx, g + 1, cz) or B.ground(cx, cz) != g for cx, cz in cells):
        return
    B.put(x, g + 1, z, B.trapdoor("spruce", "south", "top", False))
    B.put(x + 1, g + 1, z, B.S("barrel", facing="up", open="false"))
    B.put(x + 2, g + 1, z, B.fence("oak", ("west",)))
    for cx in (x, x + 1):
        for dz, f in ((-1, "north"), (1, "south")):
            put_free(cx, g + 1, z + dz, B.trapdoor("dark_oak", f))
    put_free(x, g + 2, z, B.log_("hay_block"))

def bench(x, z, rng):
    g = B.ground(x, z)
    f = ["north", "south"][rng.integers(2)]
    if put_free(x, g + 1, z, B.stair("spruce", f)) and put_free(x + 1, g + 1, z, B.stair("spruce", f)):
        put_free(x - 1, g + 1, z, B.trapdoor("spruce", "west"))
        put_free(x + 2, g + 1, z, B.trapdoor("spruce", "east"))

def crates(x, z, rng):
    for dx, dz in ((0, 0), (1, 0), (0, 1)):
        g = B.ground(x + dx, z + dz)
        item = [B.S("barrel", facing="up", open="false"), B.S("barrel", facing="north", open="false"), B.S("composter", level="7"), B.log_("hay_block"), B.S("pumpkin")][rng.integers(5)]
        if put_free(x + dx, g + 1, z + dz, item) and dx == dz == 0 and rng.random() < .5:
            put_free(x, g + 2, z, B.S("barrel", facing="up", open="false"))

def planter(x, z, rng):
    g = B.ground(x, z)
    if put_free(x, g + 1, z, B.leaves("flowering_azalea")):
        for dx, dz, f in ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north")):
            put_free(x + dx, g + 1, z + dz, B.trapdoor("spruce", f))

def roadside(cells, rng, count):
    """Props on the verge: beside a road cell, never on it."""
    cells = sorted(cells)
    made = 0
    for k in rng.permutation(len(cells)):
        if made >= count:
            break
        x, z = cells[k]
        dx, dz = [(1, 0), (-1, 0), (0, 1), (0, -1)][rng.integers(4)]
        px, pz = x + dx, z + dz
        if (px, pz) in B.ROAD or B.wet(px, pz) or not empty(px, B.ground(px, pz) + 1, pz):
            continue
        [cart, bench, crates, planter, planter, crates][rng.integers(6)](px, pz, rng)
        made += 1
    return made

def festoon(path, rng, every=22, half=4):
    """Posts on both sides of a street with a line of lanterns between."""
    for i in range(11, len(path) - 3, every):
        x, z = path[i]
        tx, tz = path[i + 3][0] - path[i - 3][0], path[i + 3][1] - path[i - 3][1]
        across_x = abs(tz) >= abs(tx)
        ends = [(x - half, z), (x + half, z)] if across_x else [(x, z - half), (x, z + half)]
        if any(e in B.ROAD or B.wet(*e) for e in ends):
            continue
        top = max(B.ground(*e) for e in ends) + 6
        if any(not empty(e[0], y, e[1]) for e in ends for y in range(B.ground(*e) + 1, top + 1)):
            continue
        for e in ends:
            for y in range(B.ground(*e) + 1, top + 1):
                B.put(e[0], y, e[1], B.fence("spruce", ()))
        for a in range(-half + 1, half):
            px, pz = (x + a, z) if across_x else (x, z + a)
            put_free(px, top, pz, B.fence("dark_oak", ("east", "west") if across_x else ("north", "south")))
            if a % 2 == 0:
                put_free(px, top - 1, pz, B.lantern(True) if a == 0 else B.S(["red", "yellow", "white"][rng.integers(3)] + "_wool"))

# ---------------------------------------------------------------- yards, pens, orchards
def pen(x, z, animal, rng, boxes):
    box = (x - 1, z - 1, x + 10, z + 9)
    if not (B.free(boxes, box) and B.off_road(box) and B.dry_and_flat(box, 3)):
        return False
    y = B.ground(x + 4, z + 4)
    B.level_pad(x, z, x + 9, z + 8, y, 4)
    B.clear(x - 2, z - 2, x + 11, z + 10)
    for i in range(10):
        for j in range(9):
            if i in (0, 9) or j in (0, 8):
                sides = set()
                if j in (0, 8): sides |= {s for s, c in (("west", i > 0), ("east", i < 9)) if c}
                if i in (0, 9): sides |= {s for s, c in (("north", j > 0), ("south", j < 8)) if c}
                B.put(x + i, y + 1, z + j, B.fence("spruce", sides))
            else:
                B.put(x + i, y, z + j, B.S("coarse_dirt") if rng.random() < .4 else B.S("grass_block", snowy="false"))
    for i in (1, 2):
        B.put(x + i, y + 1, z + 1, B.log_("hay_block"))
    B.put(x + 4, y + 1, z + 1, B.S("water_cauldron", level="3"))
    B.put(x, y + 2, z, B.lantern())
    for _ in range(int(rng.integers(5, 8))):
        mob(x + int(rng.integers(2, 8)), y + 1, z + int(rng.integers(3, 7)), animal)
    boxes.append(box)
    return True

def pens(cx, cz, rng, boxes, kinds, r0=30, r1=90):
    for animal in kinds:
        for _ in range(80):
            a, r = rng.random() * 6.28, rng.uniform(r0, r1)
            if pen(int(cx + r * math.cos(a)), int(cz + r * math.sin(a)), animal, rng, boxes):
                break

def scatter_trees(cx, cz, r0, r1, rng, boxes, tries, limit):
    made = 0
    for _ in range(tries):
        if made >= limit:
            break
        a, r = rng.random() * 6.28, math.sqrt(rng.uniform(r0 * r0, r1 * r1))
        x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
        box = (x - 3, z - 3, x + 3, z + 3)
        if B.free(boxes, box, 0) and B.off_road(box) and B.dry_and_flat(box, 4):
            B.tree(x, z, rng); boxes.append(box); made += 1
    return made

def infill(cx, cz, radius, rng, style, boxes, tries, limit):
    """More homes: any gap with a street a few steps away gets a house facing it."""
    made = 0
    for _ in range(tries):
        if made >= limit:
            break
        a, r = rng.random() * 6.28, radius * math.sqrt(rng.random())
        x, z = int(cx + r * math.cos(a)), int(cz + r * math.sin(a))
        w, d = int(rng.choice([5, 7, 7])), int(rng.choice([5, 6, 7]))
        for front in ("north", "south", "east", "west"):
            sx, sz = B.STEP[front]
            reach = next((k for k in range(d // 2 + 2, d // 2 + 9) if (x + sx * k, z + sz * k) in B.ROAD), None)
            if reach is None:
                continue
            fr = B.Frame(x, z, 0, front, w, d)
            box = fr.box(0)
            if B.free(boxes, box, 1) and B.off_road(fr.box(1)) and B.dry_and_flat(box, 3):
                B.house(x, z, front, w, d, rng, style, False, True)
                boxes.append(box); made += 1
                break
    return made

def populate(cells, rng, villagers, others=()):
    cells = sorted(cells)
    def spot():
        for _ in range(50):
            x, z = cells[rng.integers(len(cells))]
            g = B.ground(x, z)
            if empty(x, g + 1, z) and empty(x, g + 2, z):
                return x, g + 1, z
    for _ in range(villagers):
        s = spot()
        if s: villager(*s, rng)
    for kind, n in others:
        for _ in range(n):
            s = spot()
            if s: mob(*s, kind)
