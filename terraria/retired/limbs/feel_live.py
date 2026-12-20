"""feel_live.py SECONDS [OLD_PLAYER_PY]    live, presses nothing: my sense of movement (new, and old if given) against the truth, every picture
laid at full size on the first one. Brings the game forward first and freezes it again at the end. Units: screen points; a tile is 12.14."""
import sys, time, importlib.util, numpy as np
import game
import player as pl, windows as w, gamepad
old = None
if len(sys.argv) > 2:
    spec = importlib.util.spec_from_file_location("before", sys.argv[2]); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
s = pl.Screen(); A = pl.Feel(); B = old.Feel() if old else None; kx = None
def full():
    g = s.crop(0, (300, 260, 1150, 634))[::2, ::2].astype(np.int32).sum(2); g = np.log(g[:g.shape[0] // 8 * 8, :g.shape[1] // 8 * 8] + 12.0); n, m = g.shape
    return np.fft.rfft2((g - g.mean()) * np.hanning(n)[:, None] * np.hanning(m)), (n, m), 850 / m
print("in front:", w.bring_to_front(gamepad.hwnd())); time.sleep(.3)
s.look(); key, nm, kx = full(); A.look(s); B and B.look(s); rows = []; t = time.time(); same = 0; last = None
try:
    while time.time() < t + float(sys.argv[1]):
        s.look(); same += last is not None and np.array_equal(s.all[300:700:9, 500:1500:9], last); last = s.all[300:700:9, 500:1500:9].copy()
        A.look(s); B and B.look(s); now, _, _ = full(); q = key * np.conj(now); x, y, sure = pl.Feel.peak(np.fft.irfft2(q / (np.abs(q) + 1e-9), nm))
        rows.append((time.time() - t, x * kx, A.x, B.x if B else 0, sure))
finally:
    print("frozen:", w.park())
print(f"{len(rows)} looks in {rows[-1][0]:.1f} s, {same} the same picture as before")
for r in rows[::20]: print(f"{r[0]:5.1f} s  truth {r[1]:7.1f}  new {r[2]:7.1f}  old {r[3]:7.1f}  (truth sure {r[4]:.0f})")
e = np.array([[abs(r[2] - r[1]), abs(r[3] - r[1])] for r in rows]); print(f"end: truth {rows[-1][1]:.1f} new {rows[-1][2]:.1f} old {rows[-1][3]:.1f}; worst error new {e[:, 0].max():.1f}, old {e[:, 1].max():.1f}")
