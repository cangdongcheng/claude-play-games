"""feel_film.py FILM FROM SECONDS    my sense of movement on a film, old (look on look, whole points) and new (key picture), against the truth:
every picture laid at full size on the first one. Presses nothing. Units: screen points (1456 wide); a tile is 12.14."""
import sys, importlib.util, numpy as np
from game import Film
import player as new
spec = importlib.util.spec_from_file_location("before", sys.argv[4]) if len(sys.argv) > 4 else None
old = None
if spec: old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
f = Film(sys.argv[1], float(sys.argv[2]), every=1); A = new.Feel(); B = old.Feel() if old else None
def full():
    g = f.crop(0, (300, 260, 1150, 634)).astype(np.int32).sum(2); g = np.log(g[:g.shape[0] // 8 * 8, :g.shape[1] // 8 * 8] + 12.0); n, m = g.shape
    return np.fft.rfft2((g - g.mean()) * np.hanning(n)[:, None] * np.hanning(m)), (n, m)
f.look(); key, nm = full(); A.look(f); B and B.look(f); kx = 1456 / 1280; worst = [0, 0]; rows = []
while f.time < float(sys.argv[2]) + float(sys.argv[3]):
    f.look()
    if getattr(f, "over", False): break
    A.look(f); B and B.look(f); now, _ = full(); q = key * np.conj(now); x, y, sure = new.Feel.peak(np.fft.irfft2(q / (np.abs(q) + 1e-9), nm)); tx, ty = x * kx, y * kx
    worst = [max(worst[0], abs(A.x - tx)), max(worst[1], abs(B.x - tx) if B else 0)]; rows.append((f.time, tx, A.x, B.x if B else 0, sure))
for r in rows[::15]: print(f"{r[0]:6.1f} s  truth {r[1]:7.1f}  new {r[2]:7.1f}  old {r[3]:7.1f}  (truth sure {r[4]:.0f})")
print(f"end: truth {rows[-1][1]:.1f}  new {rows[-1][2]:.1f}  old {rows[-1][3]:.1f};  worst error new {worst[0]:.1f}, old {worst[1]:.1f} points")
