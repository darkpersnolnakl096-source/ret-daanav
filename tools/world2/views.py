"""Camera spots for the in-game photographs of the settlements."""
import math, os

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
    add("capital_air", cx + 62, cz + 105, 68, cx, cz - 10, 0)
    add("capital_gate", cx + 12, cz + 138, 11, cx, cz + 90, 10)
    add("market", cx + 15, cz + 17, 8, cx - 3, cz - 4, 2)
    add("keep", cx - 26, cz - 2, 30, cx, cz - 58, 16)
    add("street", cx + 2, cz + 62, 5, cx, cz + 10, 4)
    add("lane_close", cx + 40, cz + 8, 7, cx + 22, cz + 34, 2)
    add("wall_close", cx + 45, cz + 128, 9, cx + 8, cz + 98, 7)
    for i, (vx, vz) in enumerate(sites["villages"][:2]):
        add(f"village_{i + 1}", vx + 55, vz + 75, 42, vx, vz, 2)
        areas.append(f"{vx},{vz},300")
    vx, vz = sites["villages"][0]
    lane = sites["lanes"][0]
    add("village_lane", lane[40][0], lane[40][1], 4, lane[62][0], lane[62][1], 3)
    add("village_close", lane[58][0] + 2, lane[58][1] + 2, 6, lane[74][0], lane[74][1], 2)
    if sites["towers"]:
        tx, tz = sites["towers"][0]
        add("watchtower", tx + 30, tz + 40, 24, tx, tz, 16)
        areas.append(f"{tx},{tz},250")
    out += sites["more"]["views"]
    areas += [f"{x},{z},{r}" for x, z, r in sites["more"]["areas"]]
    if os.environ.get("ONLY_NEW"):
        out = [v for v in sites["more"]["views"] if v.startswith(os.environ.get("VIEW_PREFIX", ""))]
    open(path, "w").write("\n".join(out) + "\n")
    return [tuple(int(v) for v in a.split(",")) for a in areas]
