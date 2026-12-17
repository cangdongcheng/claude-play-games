"""live_look.py    the real camera, no key: how fast do I look, and does every eye give an answer?"""
import sys, time; from game import *; from atlas import Atlas
g = Game(dry=True); t = time.time(); n = r = 0; s = None; at = Atlas()
while time.time() < t + 8:
    s = g.sense(); n += 1; r += s.grid is not None; at.see(s); g.act(Intent())
print(f"{n / 8:.0f} looks a second, {r / 8:.1f} readings a second; life {s.life:.0f}, slot {s.slot}, air {s.air}, place {s.x:.2f} {s.y:.2f}, foes {len(s.foes)}, known tiles {(at.lit > 0).sum()}, keys sent {len(g.keys.log)}, map lost {g.map.lost}")
