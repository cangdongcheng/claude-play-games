"""Makes practice_land.npz for exam.py "true": the shape of real caves, nothing else.
My own hearts, chests and ores are taken out and nothing is printed or drawn: from this file I may learn how caves are shaped, not where treasures lie."""
import sys
import numpy as np
D = "E:/Claude Play Games/ground/"; z = np.load(D + "world.npz"); kind, wall, wet = z["kind"], z["wall"], z["wet"]
sys.path.insert(0, "C:/Users/CANG_DONGCHENG/project/claude-play-games/terraria/ground_lab")
src = open("C:/Users/CANG_DONGCHENG/project/claude-play-games/terraria/ground_lab/data.py", encoding="utf8").read().split("def truth")[0]; G_ = {"__file__": "C:/Users/CANG_DONGCHENG/project/claude-play-games/terraria/ground_lab/data.py"}; exec(src, G_); SOLID = G_["SOLID"]
s = (kind >= 0) & SOLID[np.maximum(kind, 0)]; k = np.zeros(kind.shape, np.int8); k[(wet > 120) & (kind < 0)] = 3; k[s] = 1
band = slice(330, 950); np.savez_compressed(D + "practice_land.npz", k=k[:, band], wall=wall[:, band] > 0); print("made", k[:, band].shape, f"air {(k[:, band] == 0).mean():.0%}")
