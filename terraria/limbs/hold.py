"""hold.py SECONDS    stand here and let only the reflexes act (fall, breath, life, fight): for waiting out a night at home. No skill, no walking."""
import sys, time
from game import Game
from body import Body, Book
from world import Intent
import little_hands
g = Game(dry=False, life=100); little_hands.busy(); b = Body(g, Book()); b.begun = False; b.end = None
def nothing():
    while True: yield Intent()
gen = nothing(); end = time.time() + float(sys.argv[1]); last = 0
try:
    while time.time() < end:
        b.tick(gen)
        if time.time() > last + 15: last = time.time(); print(time.strftime("%H:%M:%S"), f"life {b.s.life:.0f} foes {len(b.s.foes)}", flush=True)
finally:
    g.keys.hold(set()); g.close()
