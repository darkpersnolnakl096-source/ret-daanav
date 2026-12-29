"""The two hand-built landmarks, laid into the chunks as they are generated:
the Dragon's lair on the throne mountain and the Hollow King's citadel out in the south-western ocean."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = 255                       # leave the world's own block
SITES = []
# one natural cave mine outside every settlement: (name, x, ground height, z, theme)
CAVES = [("aarambh", 384, 69, 1468, "green"), ("suryagarh", 2, 70, -728, "green"), ("himgiri", -848, 103, -3470, "green"),
         ("marusthal", -3468, 75, 404, "desert"), ("vanvasi", 3462, 70, 2, "green"), ("sagarpur", 58, 63, 2632, "green"),
         ("jalnagari", -306, 65, 2824, "islet")]
CAVE = {}


def load(b):
    """b: the exporter's block registry. Call before the worker processes start."""
    for name in ("dragon", "citadel"):
        f = np.load(f"{HERE}/landmarks/{name}.npz")
        names = [str(n) for n in f["names"]]
        used = set(np.unique(f["a"]).tolist()) - {KEEP}
        lut = np.zeros(256, np.uint16)
        for i in used:
            lut[i] = 0 if names[i] == "air" else b(names[i])
        a = f["a"].transpose(1, 2, 0)          # to y, z, x like a chunk
        chest = names.index("chest")
        SITES.append(dict(name=name, a=a, lut=lut, chest=chest, origin=tuple(int(v) for v in f["origin"])))
    # the citadel stands in deep water: its rocks have to reach the sea bed
    s = SITES[1]
    low = s["a"][:10] != KEEP
    s["foot"] = np.where(low.any(0), s["origin"][1] + low.argmax(0), 0)        # world height, 0 = none
    s["stone"] = (b("blackstone"), b("basalt"), b("cobbled_deepslate"))
    load_cave(b)


def state(b, text):
    """'vine[side=east]' and friends, as block states"""
    if text == "air":
        return 0
    if text.startswith("vine["):
        return b("vine", **{text[text.index("=") + 1:-1]: "true"})
    if text == "spruce_leaves":
        return b(text, persistent="true")
    if text == "stripped_spruce_log":
        return b(text, axis="z")
    if text in ("water", "lava"):
        return b(text, level="0")
    return b(text)


def load_cave(b):
    f = np.load(f"{HERE}/landmarks/cave.npz")
    names = [str(n) for n in f["names"]]
    a = f["a"].transpose(1, 2, 0)                      # y, z, x
    used = [i for i in np.unique(a).tolist() if i != KEEP]
    plain = np.zeros(256, np.uint16)
    for i in used:
        plain[i] = state(b, names[i])
    # in the desert the hill is sandstone and nothing grows on it
    swap = {"grass_block": "sandstone", "moss_block": "sandstone", "dirt": "sandstone", "stone": "sandstone",
            "andesite": "smooth_sandstone", "tuff": "sandstone", "cobblestone": "sandstone",
            "mossy_cobblestone": "smooth_sandstone", "coarse_dirt": "sand", "dirt_path": "smooth_sandstone",
            "spruce_log": "air", "spruce_leaves": "air"}
    desert = plain.copy()
    for i in used:
        if names[i].split("[")[0] in ("vine",):
            desert[i] = 0
        elif names[i] in swap:
            desert[i] = state(b, swap[names[i]])
    CAVE.update(a=a, y0=int(f["y0"]), dist=f["dist"].T, lut=dict(green=plain, islet=plain, desert=desert))
    CAVE.update(dirt=b("dirt"), stone=b("stone"), gravel=b("gravel"), water=b("water", level="0"),
                grass=b("grass_block", snowy="false"), sand=b("sand"), sandstone=b("sandstone"))


def cave_stamp(a, ground, wx, wz):
    """the ground round each mine is levelled gently, then the hill and the way down are laid in"""
    cx, cz = wx * 16, wz * 16
    for name, sx, g, sz, theme in CAVES:
        if cx > sx + 90 or cx + 15 < sx - 90 or cz > sz + 90 or cz + 15 < sz - 90:
            continue
        slope = 1.5 if theme == "islet" else 0.7
        for z in range(16):
            for x in range(16):
                i, k = cx + x - (sx - 90), cz + z - (sz - 90)
                if not (0 <= i <= 180 and 0 <= k <= 180):
                    continue
                d = float(CAVE["dist"][k, i])
                hh = int(ground[z, x])
                lim = int(d * slope)
                new = max(g - lim, min(g + lim, hh))
                near = d <= 8                  # no trees crowding the mouth, no crowns left hanging
                if new == hh and not near:
                    continue
                col = a[:, z, x]
                top = int(col[hh + 64])
                if top in (0, CAVE["water"]):
                    top = CAVE["gravel"]
                if theme == "desert":
                    top, fill = CAVE["sand"], CAVE["sandstone"]
                else:
                    if theme == "islet" and new >= 63:
                        top = CAVE["grass"]
                    fill = CAVE["dirt"] if top == CAVE["grass"] else CAVE["stone"]
                if new > hh:
                    col[hh + 64:new + 64] = fill
                col[new + 64] = top
                col[new + 65:max(hh, new) + 64 + (40 if near else 24)] = 0
        # the design itself
        x0, z0, y0 = sx - 46, sz - 46, g + CAVE["y0"]
        h, dd, w = CAVE["a"].shape
        i0, i1 = max(cx, x0), min(cx + 16, x0 + w)
        k0, k1 = max(cz, z0), min(cz + 16, z0 + dd)
        if i0 >= i1 or k0 >= k1:
            continue
        low = max(0, -62 - y0)                         # never into the bedrock
        src = CAVE["a"][low:, k0 - z0:k1 - z0, i0 - x0:i1 - x0]
        view = a[y0 + low + 64:y0 + h + 64, k0 - cz:k1 - cz, i0 - cx:i1 - cx]
        src = src[:view.shape[0]]
        mine = src != KEEP
        view[mine] = CAVE["lut"][theme][src[mine]]

def stamp(a, ground, wx, wz):
    """a: the chunk (y from -64, z, x); ground: its native heights. Returns the chests placed."""
    chests = []
    cave_stamp(a, ground, wx, wz)
    cx, cz = wx * 16, wz * 16
    for s in SITES:
        x0, y0, z0 = s["origin"]
        h, d, w = s["a"].shape
        i0, i1 = max(cx, x0), min(cx + 16, x0 + w)
        k0, k1 = max(cz, z0), min(cz + 16, z0 + d)
        if i0 >= i1 or k0 >= k1:
            continue
        src = s["a"][:, k0 - z0:k1 - z0, i0 - x0:i1 - x0]
        view = a[y0 + 64:y0 + 64 + h, k0 - cz:k1 - cz, i0 - cx:i1 - cx]
        mine = src != KEEP
        view[mine] = s["lut"][src[mine]]
        for y, z, x in zip(*np.nonzero(src == s["chest"])):
            chests.append((i0 + int(x), y0 + int(y), k0 + int(z)))
        if "foot" in s:
            foot = s["foot"][k0 - z0:k1 - z0, i0 - x0:i1 - x0]
            for z, x in zip(*np.nonzero(foot)):
                bed = int(ground[k0 - cz + z, i0 - cx + x])
                for y in range(bed + 1, int(foot[z, x])):
                    a[y + 64, k0 - cz + z, i0 - cx + x] = s["stone"][(x * 7 + y * 3 + z * 5) % 3]
    return chests
