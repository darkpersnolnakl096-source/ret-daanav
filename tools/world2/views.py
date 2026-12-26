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
# the highest summit of the northern range, seen from the valley in front of it
ax = np.arange(-3800, 1700, 10)
az = np.arange(-4000, -2200, 10)
tops = H[np.ix_(az + HALF, ax + HALF)]
i, j = np.unravel_index(np.argmax(tops), tops.shape)
VIEWS.insert(2, ("snow_peaks", int(ax[j]) + 60, int(az[i]) + 420, 172, 0, -1))
views, areas = [], []
for name, x, z, yaw, pitch, up in VIEWS:
    around = H[z + HALF - 40:z + HALF + 41, x + HALF - 40:x + HALF + 41]
    y = max(int(around.max()), 62) + up if up >= 0 else max(int(around.max()) + 20, int(tops.max()) - 55)
    views.append(f"{name} {x} {min(y, 315)} {z} {yaw} {pitch}")
    ax = int(x - math.sin(math.radians(yaw)) * 230); az = int(z + math.cos(math.radians(yaw)) * 230)
    areas.append(f"{ax},{az},420")
open(f"{out}/views.txt", "w").write("\n".join(views) + "\n")
print(" ".join(areas))
