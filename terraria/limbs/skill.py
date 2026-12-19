"""skill.py: what every skill shares since the player's rule of 19 Dec (after quiz 3's first night):

  "if you dont get your objective done ... not achieving on time also means something is wrong. for not chopping down trees under like
   5 seconds after you hold axe and long click, it could very well be something has knock you off position or you are not using
   autocursor just now. and not able to kill a slime under 30 seconds on flat land definitely means sth wrong."

- Budget: a skill names its outcome and its time budget. Progress = the outcome moving (the land slides, the bar fills, a target's life
  falls). No progress for `stall` seconds, or the budget used up = something is wrong: the skill checks the obvious causes once and,
  if that does not help, stops and says why (exit code 3), so the planner (me) thinks instead of retrying.
- Every run is written to skills.log (skill, budget, seconds used, result): the planner reads real times from there (`times()`), not
  guesses. A plan step that keeps going over budget means a wrong strategy or a wrong estimate, not bad luck.
- Loot: things picked up show as a changed count on the bar.
- Smart cursor (the player: "you really have to learn autocursor, because it allow you to fuzzy control and allow higher level
  abstraction"): `smart(on)` makes sure of its state from the yellow box it draws; `far(dx, dy)` points far along a direction."""
import json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
import day, gamepad, windows as w, player as pl, terra_io as t
from day import ME, TILE, say
LOG = os.path.join(HERE, "skills.log")


class Stop(Exception):
    pass


class Budget:
    def __init__(self, name, seconds, stall, outcome):
        self.name, self.seconds, self.stall, self.outcome = name, seconds, stall, outcome
        self.start = self.last = time.time(); self.checked = 0; self.result = None

    def progress(self, what=""):
        self.last = time.time()

    def used(self): return time.time() - self.start

    def late(self):
        """None while all is well; else why not: 'over budget' or 'no progress'."""
        now = time.time()
        if now - self.start > self.seconds: return f"over budget ({self.seconds:.0f} s) for {self.outcome}"
        if now - self.last > self.stall: return f"no {self.outcome} for {self.stall:.0f} s"
        return None

    def end(self, result, ok, **extra):
        self.result = result
        row = dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), skill=self.name, budget=self.seconds, used=round(self.used(), 1), ok=ok, result=result, **extra)
        with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(row) + "\n")
        say(f"{self.name}: {'OK' if ok else 'NOT DONE'} in {self.used():.1f} s of {self.seconds:.0f}: {result}")
        return ok


def times(skill=None):
    """Real seconds per skill from skills.log: {skill: (runs, done, median seconds when done)}. For the planner's estimates."""
    rows = [json.loads(l) for l in open(LOG, encoding="utf-8")] if os.path.exists(LOG) else []
    out = {}
    for name in sorted({r["skill"] for r in rows if skill in (None, r["skill"])}):
        rs = [r for r in rows if r["skill"] == name]; ok = [r["used"] for r in rs if r["ok"]]
        out[name] = (len(rs), len(ok), float(np.median(ok)) if ok else None)
    return out


class Loot:
    """The bar's counts: a slot whose lower half changes (the number) while it is not the lit one = something came in."""
    def __init__(self, s):
        self.lit = day.lit_slot(s); self.old = self.cut(s)

    def cut(self, s):
        g = s.crop(0, (0, 0, 380, 60)).astype(np.int16); out = {}; q = g.shape[1] / 380      # crop takes reference points, gives real pixels
        lit = self.lit or 1
        for n in range(1, 11):
            if n == lit: continue
            x0 = 19 + 32.3 * (n - 1) + (8 if n > lit else 0)                      # the lit box is bigger and pushes the rest along
            out[n] = g[int(30 * q):int(52 * q), int(x0 * q):int((x0 + 26) * q)]
        return out

    def changed(self, s):
        """Slots whose count changed since the last call."""
        new = self.cut(s); hit = [n for n in new if n in self.old and (np.abs(new[n] - self.old[n]).max(axis=2) > 60).sum() >= 4]
        self.old = new; return hit


def front():
    return t.is_foreground(gamepad.hwnd())


def hold(h, n, s, tries=3):
    """Take item n in hand and check it is lit. False if it will not light. An open bag is closed first (I key), and said."""
    s.look()
    if bag_open(s):
        say("the bag is open: closing it"); day.key(0x49, True); time.sleep(.1); day.key(0x49, False); time.sleep(.3)
    for i in range(tries):
        h.slot(n); time.sleep(.18); s.look()
        if day.lit_slot(s) == n: return True
    return False


def yellowness(s):
    """min(red, green) - blue round me (real pixels). The smart cursor box is see-through yellow: in a dark shaft it is only (45, 45, 15)
    over (13, 9, 6), which no fixed colour test saw (day.yellow: "came 0, went 0" twice, 19 Dec); its rise against the picture
    before is plain."""
    g = s.crop(0, (ME[0] - 90, ME[1] - 70, ME[0] + 90, ME[1] + 70)).astype(np.int16)
    return np.minimum(g[..., 0], g[..., 1]) - g[..., 2]


def smart(h, s, on=True, dx=0, dy=1):
    """Smart cursor to the wanted state (Ctrl toggles it here). Needs the tool in hand already (the box shows only with a tool).
    Point FAR toward the work first: the box only shows when the pointer is in the world, not on the bar.
    Read the CHANGE across one tap, never a yellow count: the box is dim in the dark ((45, 45, 15) over (13, 9, 6)), and
    torch-lit dirt is yellowish too (a count said "box 11606" in a lit tunnel, 19 Dec). The change is there at once (128 points
    at 0.15 s; the player: "its immediate"). Box came = on now; went = off now; neither = cannot tell: tap back so nothing is
    changed blindly and return None (the skill's outcome decides then)."""
    h.use(False); far(h, dx, dy); time.sleep(.2); s.look(); a = yellowness(s)
    day.key(day.CTRL, True); time.sleep(.1); day.key(day.CTRL, False); time.sleep(.2); s.look(); b = yellowness(s)
    came, went = int((b - a > 15).sum()), int((a - b > 15).sum())
    say(f"smart cursor: yellow came {came}, went {went}")
    if max(came, went) < 40:
        day.key(day.CTRL, True); time.sleep(.1); day.key(day.CTRL, False); time.sleep(.1); return None
    if (came > went) != on: day.key(day.CTRL, True); time.sleep(.1); day.key(day.CTRL, False); time.sleep(.1)
    return on


def far(h, dx, dy, reach=20):
    """Point far along a direction from me (dx, dy any size): with smart cursor the game picks the next block or trunk on that line."""
    d = max(1e-6, float(np.hypot(dx, dy))); h.aim(ME[0] + dx / d * reach * TILE, ME[1] + dy / d * reach * TILE)


def hearts(s):
    """Bright heart pixels (real points): 800 at full life with 5 hearts, 19 Dec. day.life() also counted dark red, and the sky
    showing behind the hearts made it fall from .69 to .56 with nothing hurting me (a false "hit" stopped the dig). None = no hearts
    (a menu or the map)."""
    g = s.crop(0, (1225, 8, 1425, 54)).astype(np.int16)
    n = int(((g[..., 0] > 170) & (g[..., 1] < 80) & (g[..., 2] < 120)).sum())
    return n if n > 30 else None


def life_ok(s, base, drop=.08):
    """base: the best heart count seen this run (pass 0 at the start; update with max). False when life fell by `drop` of it."""
    n = hearts(s)
    return n is None or not base or n >= base * (1 - drop), (n or 0)


def walk(h, s, f, goal, near=1.8, name="walk"):
    """Walk until the goal (world x, Feel frame) is within `near` tiles. Budget 1 s per 6 tiles + 2 s; progress = the land
    slides; a jump when it stops. Returns None when there, else why not."""
    dist = abs(goal - f.x) / TILE; b = Budget(name, dist / 6 + 2, 2.0, "movement"); px = f.x; L0 = hearts(s) or 0
    while True:
        s.look(); f.look(s); rel = goal - f.x
        if not front(): h.free(); return "game not in front"
        ok, L = life_ok(s, L0); L0 = max(L0, L) if ok else L0
        if not ok: h.free(); b.end("hit on the way", False); return "hit"
        if abs(rel) < near * TILE: h.keys(set()); b.end("there", True); return None
        if abs(f.x - px) > .25 * TILE: px = f.x; b.progress()
        late = b.late()
        if late: h.free(); b.end(late, False); return late
        stuck = time.time() - b.last > .3
        h.keys({day.D if rel > 0 else day.A} | ({0x20} if stuck and int(time.time() * 4) % 2 else set()))


def daytime(s):
    """The hour from the sun or the moon, which cross the sky left to right with time: the sun from 4:30 to 19:30, the moon from
    19:30 to 4:30. Returns (hour, 'day'|'night', real seconds of this half left) or None when neither is seen (underground, clouds).
    One game hour is one real minute.
    19 Dec: the first version looked for a WHITE moon; this game's moon is golden, and the white it found was the hotbar label
    ("Dirt Block"), 12 % from the left: it said 20:36 at about 1 AM. Now: the UI is cut out, and the body is the 16-point cell with
    the most bright points (stars are single points), whatever its colour. Day or night from the sky's own brightness.
    UNTESTED on a frame with the sun or moon in view."""
    g = s.crop(0, (0, 0, 1456, 300)).astype(np.int16); q = g.shape[1] / 1456
    g[:int(100 * q), :int(480 * q)] = 0; g[:, int(1220 * q):] = 0                     # item bar and its label; hearts and minimap
    bright = g.max(2) > 180; c = max(2, int(16 * q)); H, W = bright.shape[0] // c, bright.shape[1] // c
    cells = bright[:H * c, :W * c].reshape(H, c, W, c).sum((1, 3))
    y, x = np.unravel_index(int(cells.argmax()), cells.shape)
    if cells[y, x] < 30: return None
    sky = g[int(100 * q):int(300 * q), int(480 * q):int(1220 * q)]
    half = "night" if sky.mean() < 60 else "day"; start = 4.5 if half == "day" else 19.5; span = 15 if half == "day" else 9
    frac = (x + .5) * c / (1456 * q)                                                  # share of the whole screen width
    return round((start + span * frac) % 24, 1), half, round((1 - frac) * span * 60)


def bag_open(s):
    """The bag (inventory) is open: the white word "Settings" shows at the bottom right. Everything is frozen then and slots
    look different, so "the pickaxe will not light" (19 Dec) really meant "the bag is open"."""
    g = s.crop(0, (1330, 790, 1420, 815)).astype(np.int16)
    return int(((g[..., 0] > 200) & (g[..., 1] > 200) & (g[..., 2] > 200)).sum()) > 40
