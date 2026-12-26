"""Camera spots for the in-game photographs of the settlements."""
import math

def look(x, z, y, tx, ty, tz):
    yaw = math.degrees(math.atan2(-(tx - x), tz - z))
    pitch = math.degrees(math.atan2(y - ty, math.hypot(tx - x, tz - z)))
    return f"{x} {y} {z} {yaw:.0f} {pitch:.0f}"

def settlement_views(H, sites, path):
    h = lambda x, z: max(int(H[z + 5000, x + 5000]), 62)
    cx, cz = sites["capital"]
    g = h(cx, cz)
    out, areas = [], [f"{cx},{cz},420"]
    def add(name, x, z, up, tx, tz, tup):
        out.append(f"{name} " + look(x, z, h(x, z) + up, tx, h(tx, tz) + tup, tz))
    add("capital_air", cx + 120, cz + 190, 105, cx, cz - 20, 5)
    add("capital_gate", cx + 14, cz + 150, 14, cx, cz + 80, 10)
    add("market", cx + 30, cz + 34, 17, cx - 4, cz - 10, 4)
    add("keep", cx - 26, cz - 2, 30, cx, cz - 58, 16)
    add("street", cx + 2, cz + 62, 5, cx, cz + 10, 4)
    for i, (vx, vz) in enumerate(sites["villages"][:2]):
        add(f"village_{i + 1}", vx + 55, vz + 75, 42, vx, vz, 2)
        areas.append(f"{vx},{vz},300")
    vx, vz = sites["villages"][0]
    add("village_lane", vx + 22, vz + 26, 9, vx - 6, vz - 8, 3)
    if sites["towers"]:
        tx, tz = sites["towers"][0]
        add("watchtower", tx + 30, tz + 40, 24, tx, tz, 16)
        areas.append(f"{tx},{tz},250")
    open(path, "w").write("\n".join(out) + "\n")
    return [tuple(int(v) for v in a.split(",")) for a in areas]
