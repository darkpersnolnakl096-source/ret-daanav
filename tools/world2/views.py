"""Camera spots for the in-game photographs. python3 views.py outdir"""
import sys, math
import numpy as np
from terrain import HALF
out = sys.argv[1]
H = np.load(f"{out}/terrain.npz")["H"]
# name, camera x, z, yaw (180 looks north, 90 west, -90 east, 0 south), pitch, height above the ground around
VIEWS = [("valley", 150, 1750, 180, 16, 45), ("kingdom_rivers", 100, -200, 180, 24, 75),
         ("mountains", -500, -1850, 180, 8, 45), ("mountain_river", -1100, -2350, 200, 24, 70),
         ("dragon_throne", 2900, -2250, 180, 4, 55), ("desert", -2700, 350, 130, 18, 55),
         ("giant_forest", 3050, 250, 180, 24, 60), ("coast_sea", 300, 2650, 160, 22, 65)]
views, areas = [], []
for name, x, z, yaw, pitch, up in VIEWS:
    around = H[z + HALF - 40:z + HALF + 41, x + HALF - 40:x + HALF + 41]
    y = max(int(around.max()), 62) + up
    views.append(f"{name} {x} {min(y, 315)} {z} {yaw} {pitch}")
    ax = int(x - math.sin(math.radians(yaw)) * 230); az = int(z + math.cos(math.radians(yaw)) * 230)
    areas.append(f"{ax},{az},420")
open(f"{out}/views.txt", "w").write("\n".join(views) + "\n")
print(" ".join(areas))
