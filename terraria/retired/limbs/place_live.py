"""place_live.py SECONDS    live, presses nothing: my whole sense of place (movement + minimap + ground readings, game.py) against the truth,
every picture laid at full size on the first. Game forward first, frozen at the end. Tiles."""
import sys, time, numpy as np
from game import Game
import player as pl, windows as w, gamepad
print("in front:", w.bring_to_front(gamepad.hwnd())); time.sleep(.3)
g = Game(dry=True); s = g.s
def full():
    q = s.crop(0, (300, 260, 1150, 634))[::2, ::2].astype(np.int32).sum(2); q = np.log(q[:q.shape[0] // 8 * 8, :q.shape[1] // 8 * 8] + 12.0); n, m = q.shape
    return np.fft.rfft2((q - q.mean()) * np.hanning(n)[:, None] * np.hanning(m)), (n, m), 850 / m / pl.TILE
rows = []; key = None; t = time.time()
try:
    while time.time() < t + float(sys.argv[1]):
        st = g.sense()
        if g.cx is None: continue
        now, nm, k = full()
        if key is None: key, x0 = now, st.x
        q = key * np.conj(now); x, y, sure = pl.Feel.peak(np.fft.irfft2(q / (np.abs(q) + 1e-9), nm))
        rows.append((time.time() - t, x * k, st.x - x0, g.feel.x / pl.TILE, g.feel.shift[0] / pl.TILE, g.cx, getattr(g.map, "sure", 0)))
finally:
    print("frozen:", w.park())
for r in rows[::10]: print(f"{r[0]:5.1f} s  truth {r[1]:6.2f}  place {r[2]:6.2f}  | feel {r[3]:6.2f}  map moved feel {r[4]:6.2f}  cx {r[5]:5.2f}  map sure {r[6]:4.0f}")
e = np.array([abs(r[2] - r[1]) for r in rows]); print(f"end: truth {rows[-1][1]:.2f} place {rows[-1][2]:.2f}; worst error {e.max():.2f} tiles, median {np.median(e):.2f}")
