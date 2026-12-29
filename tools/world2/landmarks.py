"""The two hand-built landmarks, laid into the chunks as they are generated:
the Dragon's lair on the throne mountain and the Hollow King's citadel out in the south-western ocean."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = 255                       # leave the world's own block
SITES = []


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


def stamp(a, ground, wx, wz):
    """a: the chunk (y from -64, z, x); ground: its native heights. Returns the chests placed."""
    chests = []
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
