"""Makes final_land.npz, the locked final test, from a world nobody has played (docs/test_sets.md).  final_land.py WORLD_FILE
Like real_land.py: only the shape of the caves, hearts, chests and ores taken out; nothing is printed or drawn but its size."""
import os, shutil, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ground_lab"))
import world_file
D = "E:/Claude Play Games/final/"; os.makedirs(D, exist_ok=True); copy = D + os.path.basename(sys.argv[1]); shutil.copy2(sys.argv[1], copy)     # a copy: the game's own file is never touched again
G = {"__file__": os.path.join(os.path.dirname(world_file.__file__), "data.py")}; exec(open(G["__file__"], encoding="utf8").read().split("def truth")[0], G); SOLID = G["SOLID"]
z = world_file.load(copy); kind, wall, wet = z["kind"], z["wall"], z["wet"]
s = (kind >= 0) & SOLID[np.maximum(kind, 0)]; k = np.zeros(kind.shape, np.int8); k[(wet > 120) & (kind < 0)] = 3; k[s] = 1
band = slice(330, 950); np.savez_compressed(D + "final_land.npz", k=k[:, band], wall=wall[:, band] > 0); print("final land", k[:, band].shape, f"air {(k[:, band] == 0).mean():.0%}")
