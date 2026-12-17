"""Tests what ../player.py does with an answer of place.py, without the game: only the classes Feel, Map, Track and the method whereami are
taken out of its text, because importing player.py looks for the game and a Player presses keys.    place_player_test.py"""
import ast, os, sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
from types import SimpleNamespace as Thing
import numpy as np
import place

tree = ast.parse(open(os.path.join(HERE, "..", "player.py"), encoding="utf8").read()); log = []
space = {"np": np, "place": place, "TILE": 12.14, "ME": (728, 405), "say": lambda *t: log.append(" ".join(map(str, t)))}
part = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name in ("Feel", "Map", "Track")]
part += [n for c in tree.body if isinstance(c, ast.ClassDef) and c.name == "Player" for n in c.body if isinstance(n, ast.FunctionDef) and n.name == "whereami"]
exec(compile(ast.Module(part, []), "player.py", "exec"), space); TILE = space["TILE"]


class Memory:
    def __init__(self, *answers): self.answers = list(answers); self.asked = 0
    def where(self, picture): self.asked += 1; return self.answers.pop(0)


def player(order, *answers):
    f, m = space["Feel"](), space["Map"](); m.kx = m.ky = 0
    return Thing(map=m, feel=f, s=Thing(all=None), place=Memory(*answers), known=False, lastly=None, ask=0, wait=2, friend=None, eyes=Thing(loot=[(100.0, 5)]), harmless=[[10.0, 20.0, 9, False]], order=(order, order.split(), 0))


ask = space["whereami"]
# started 100 tiles west of the bed, "home" order: the fences stay at the bed, I move
p = player("patrol -38 20 home", (-100, 3, 900)); ask(p, 10); assert round(p.feel.x / TILE) == -100 and round(p.feel.y / TILE) == 3 and p.order[2] == 0 and p.known and not p.map.lost
assert p.map.kx == p.feel.x and p.feel.fix == (p.feel.x, p.feel.y) and p.feel.shift == [p.feel.x, p.feel.y] and round(p.eyes.loot[0][0] - 100) == round(p.feel.x) and round(p.harmless[0][0] - 10) == round(p.feel.x)
ask(p, 11); assert p.place.asked == 1                        # the track holds: no more questions
# an order that counts from where it began moves along, but only the first time
p = player("go D 30", (-100, 0, 900), (-90, 0, 900)); ask(p, 10); assert round(p.order[2] / TILE) == -100; p.map.lost = True; ask(p, 12); assert round(p.order[2] / TILE) == -100 and round(p.feel.x / TILE) == -90
# no answer: nothing changes, and the questions become rarer
p = player("patrol -38 20 home", None, None, (5, 0, 900)); ask(p, 10); ask(p, 11); assert p.place.asked == 1 and p.feel.x == 0 and p.map.lost and p.feel.fix == (0, 0) and not p.known; ask(p, 12.1); ask(p, 14); assert p.place.asked == 2; ask(p, 17); assert round(p.feel.x / TILE) == 5
# restarted far from home without a landmark: go on from where I stopped, once
p = player("go A 300", None, None, None); p.lastly = (-600, -60); ask(p, 10); assert round(p.feel.x / TILE) == -600 and round(p.feel.y / TILE) == -60 and round(p.order[2] / TILE) == -600 and p.known; ask(p, 20); assert round(p.feel.x / TILE) == -600
# one tile beside is rounding
p = player("", (1, -1, 900)); ask(p, 10); assert p.feel.x == 0 and p.known and not p.map.lost
print(*log, sep="\n"); print("all good")

# the real Map: two live pictures 26.7 tiles apart
if os.path.exists("E:/Claude Play Games/ground/live/live_113432.png"):
    from PIL import Image
    class Screen:
        def __init__(self, n): self.all = np.asarray(Image.open(f"E:/Claude Play Games/ground/live/{n}.png").convert("RGB"))
        def crop(self, _, b): k = 1920 / 1456; return self.all[int(b[1] * k):int(b[3] * k), int(b[0] * k):int(b[2] * k)]
    f, m = space["Feel"](), space["Map"](); m.look(Screen("live_113432"), f); a = Screen("live_113459")
    for _ in range(12):
        m.look(a, f)
    print(f"Map: moved {f.x / TILE:.1f} {f.y / TILE:.1f} tiles, true -26.7 2.7, sure {m.sure:.0f}")
