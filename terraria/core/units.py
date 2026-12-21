"""core/units.py   The first units on the spine (core/spine.py): each predicts what I will SEE, acts, and is judged by it.

    units.make(body) -> [Unit]        body: the narrow way to the world (bodies.py: LiveBody, FilmBody; StandIn below)
    units.py selftest                 every unit on a stand-in world: done, a miss it owns, a miss a part owns, refusals

A unit knows no slot numbers, no item table and no creature rule. What is where on the bar comes from the reading "names" (told by
the looking layer); the unit is given a word to look for there (item=WORD; defaults: torch, pick, block, sword). Light comes from
brightness round my body, breaking from the pixels ahead of me. All a unit may use of the world:
    body.now()  body.read(name) -> readers.Reading  body.grab(box) -> pixels of a box in reference points (1456 x 819)
    body.key(digit)  body.wheel(notches)  body.wait(s)  body.use(x, y, seconds)  body.dig(dx, dy, seconds) -> bool  body.walk(side, tiles) -> (gained, why)
Each unit says in `weak` what its check cannot tell apart. A check that needs a look AFTER the act (strike, shelter) waits up to
wait=SECONDS for the reading to be told again; nobody told = no outcome, "needs a look", said as such."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
import spine
from spine import Unit

TILE = 1456 / 120                  # one tile in reference points (zoom 1, 1920 x 1080: 16 pixels)
ME = (728.0, 405.0)                # my body in the reference picture (gamepad.ME)
FEET = 425.0                       # (game.FEET 35.06 tiles) the line under my feet
WAY = {"left": (-1, 0), "right": (1, 0), "down": (0, 1), "up": (0, -1), "west": (-1, 0), "east": (1, 0)}
CHANGED = 12.0                     # (gamepad.dig_toward) mean change of a patch that counts as "it changed"
RISE, LIT = .05, .10               # torch: the bright share round me rises by this, to at least the dark guard's cut (gamepad.LIT_SHARE)


class NotThere(RuntimeError):
    """What the unit needs is not there (no such item by names): the act ends, 'no outcome' with this text."""


def slot_of(body, word):
    """The bar slot whose told name contains `word` (any case), lowest first. From the reading "names" only."""
    r = body.read("names"); names = r.value if r.known and isinstance(r.value, dict) else {}
    import re
    part = sorted(int(k) for k, v in names.items() if word.lower() in str(v).lower())
    # 21 Dec live: item=Axe took slot 2, "Iron Pickaxe", before slot 3, "Iron Axe". A whole word wins over a part of a word.
    hits = sorted(int(k) for k, v in names.items() if re.search(r"(?<![a-z])" + re.escape(word.lower()) + r"(?![a-z])", str(v).lower())) or part
    if not hits: raise NotThere(f"no '{word}' on the bar by names {names or '(unknown)'}: tell names again, or give item=WORD")
    return hits[0]


def light(body):
    """(dark, lit) round my body by brightness only (gamepad.light_reading on 21 x 15 tiles round me)."""
    import gamepad
    a = body.grab((ME[0] - 10.5 * TILE, ME[1] - 7.5 * TILE, ME[0] + 10.5 * TILE, ME[1] + 7.5 * TILE))
    d, l = gamepad.light_reading(a, tile_w=a.shape[1] / 21, tile_h=a.shape[0] / 15)
    return round(d, 3), round(l, 3)


def patch(body, cx, cy, half):
    return body.grab((cx - half, cy - half, cx + half, cy + half)).astype("int16")


WET_SHARE = .6                     # water_below: share of pixels that must be lit water (blue over red by 30, at least 50)


def water_below(body):
    """Is there LIT water right under my feet (the 2 x 2 tiles below them)? 21 Dec night, for descend's stop ("dug into water").
    NOT VALIDATED: no picture of lit water below me exists yet (the pool of 23:11 read (0-2, 0-2, 2-3) round me: water in the dark
    is black, and this says False there; the breath meter, core/water.py, is the sense that holds). The rule: at least WET_SHARE of
    the patch blue over red by 30 and blue at least 50 and at least green. On the 148 looks of 21 Dec: true on 9, all of them the
    world-list menu (LoopBody.water_below says False under a menu); never in play."""
    a = body.grab((ME[0] - TILE, FEET, ME[0] + TILE, FEET + 2 * TILE)).astype("int16")
    return wet_patch(a)


def wet_patch(a):
    if a.size == 0: return False
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return bool(((b >= r + 30) & (b >= 50) & (b >= g)).mean() >= WET_SHARE)


def change(a, b):
    return float(np.abs(a - b).mean()) if a.shape == b.shape else 255.0


BODY_W = 20 / 16.0                 # my body's width in tiles: 20 px on 16 px tiles (documented; seen 20 Dec: a wall tile's edge exactly 10 px from my centre)
BOX_RIM = 2 / 16.0                 # the smart cursor's box is drawn 2 px wider than its tile on every side (20 x 20 px, measured on 7 pictures)


def footing(frame):
    """Do I stand on TWO tiles or on THREE? (The player, 20 Dec: "be mindful of standing between 2 bricks to dig down efficiently,
    not 3": my body is 20 px wide, so it rests on two 16 px tiles unless its centre is within 2 px of a tile's middle, and on
    three every row of a shaft costs three blocks instead of two.)
    Read from the smart cursor's box, which sits exactly on a tile: its edges give the tile grid, and my body is the middle of
    the picture. frame: the whole game picture (RGB). Returns None when no box is seen (dark, nothing in reach, no tool in hand), else
    {"tiles": 2 | 3, "edges": tile edges under my body in px from my centre, "margin": px to the nearest change of that answer,
     "nudge": None | "east" | "west" (the shorter way onto two tiles), "need": px to move for it, "box": the box (l, r, t, b)}."""
    f = np.asarray(frame)[..., :3].astype("int16"); h, w = f.shape[:2]; t = w / 120.0; cx, cy = w // 2, h // 2; r = int(round(6.5 * t))
    n = f[max(0, cy - r):cy + r, max(0, cx - r):cx + r]; ox, oy = max(0, cx - r), max(0, cy - r)
    y = (np.minimum(n[..., 0], n[..., 1]) - n[..., 2]) > 40                        # see-through yellow (gamepad._yellow, _box)
    side = int(round(t * (1 + 2 * BOX_RIM))); k = side - 3
    c = np.pad(y.astype("int32").cumsum(0).cumsum(1), ((1, 0), (1, 0))); s = c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]
    i = int(s.argmax()); rr, q = divmod(i, s.shape[1])
    if s[rr, q] < .8 * k * k: return None
    cols = np.nonzero(y[max(0, rr - 2):rr + side + 2, max(0, q - 5):q + side + 5].sum(axis=0) >= side // 2)[0] + max(0, q - 5)
    rows = np.nonzero(y[max(0, rr - 5):rr + side + 5, max(0, q - 2):q + side + 2].sum(axis=1) >= side // 2)[0] + max(0, rr - 5)
    if not len(cols) or not len(rows): return None
    l, rgt, top, bot = int(cols.min()) + ox - cx, int(cols.max()) + 1 + ox - cx, int(rows.min()) + oy - cy, int(rows.max()) + 1 + oy - cy
    if abs((rgt - l) - side) > 2 or abs((bot - top) - side) > 2: return None       # not the box: something else yellow
    rim = BOX_RIM * t; half = BODY_W * t / 2; e0 = (l + rim) % t
    edges = [x for x in (e0 - 2 * t, e0 - t, e0, e0 + t) if -half < x < half]      # tile edges strictly under my body
    tiles = len(edges) + 1; out = {"tiles": tiles, "edges": [round(x, 1) for x in edges], "nudge": None, "need": 0.0, "box": (l, rgt, top, bot)}
    alls = (e0 - 2 * t, e0 - t, e0, e0 + t, e0 + 2 * t)
    out["margin"] = round(min(min(abs(x + half), abs(x - half)) for x in alls), 1)
    if tiles == 3:
        west, east = edges[0] + half, half - edges[1]                              # px of my body on the third tile, either side
        out["nudge"], out["need"] = ("east", round(west, 1)) if west <= east else ("west", round(east, 1))
    return out


def told_since(body, name, t):
    """The reading `name` if it was told at or after time t (a look after the act), else None."""
    r = body.read(name)
    return r if r.known and r.age is not None and body.now() - r.age >= t - 1e-6 else None


class Part(Unit):
    weak = ""
    def __init__(self, body): self.body = body; self.n = {}


KEYMAP = os.path.join(HERE, "keymap.json")       # measured: which digit key lit which slot, with counts (kept across programs)


class KeyMap:
    """Which digit key lights which slot, by observation only: {digit: {slot: times seen lit after it, "none": times nothing changed}}.
    A key profile may map digit 1 to slot 10 (20 Dec): nothing here assumes digit n is slot n, it is only tried once to learn."""
    def __init__(self, path=KEYMAP):
        self.path = path
        try: self.d = json.load(open(path, encoding="utf-8")) if path else {}
        except Exception: self.d = {}

    def saw(self, digit, before, after):
        c = self.d.setdefault(str(digit), {}); k = str(after) if after is not None and after != before else "none"
        c[k] = c.get(k, 0) + 1
        if self.path: json.dump(self.d, open(self.path, "w", encoding="utf-8"), indent=1, sort_keys=True)

    def key_for(self, slot):
        """The digit seen to light `slot` most often, and more often than anything else it did; else None."""
        best = None
        for dg, c in self.d.items():
            n = c.get(str(slot), 0)
            if n and n > max([v for k, v in c.items() if k not in (str(slot), "none")] + [0]) and (best is None or n > best[1]): best = (int(dg), n)
        return best and best[0]

    def tried(self, digit): return str(digit) in self.d


class Key(Part):
    name, level, needs, expect, budget, settle = "key", 0, ("lit",), "the wanted slot is lit", 1.0, .3
    weak = "the key that lights a slot is learned by observation (keymap.json); until known, the wheel turns one notch at a time"
    STEPS, PAUSE = 14, .15
    def lit(self):
        r = self.body.read("lit"); return r.value if r.known else None
    def act(self, run, slot):
        """A closed loop on "lit": a key seen to light the slot, else the digit tried once (learned either way), else the wheel."""
        slot = int(slot); km = KeyMap(getattr(self.body, "keymap", KEYMAP)); wait = getattr(self.body, "wait", lambda s: None)
        for _ in range(self.STEPS):
            now = self.lit()
            if now == slot or now is None: return
            d = km.key_for(slot)
            if d is None and not km.tried(slot % 10): d = slot % 10
            if d is not None:
                self.body.key(d); wait(self.PAUSE); km.saw(d, now, self.lit())
            else:
                self.body.wheel(1 if (now - slot) % 10 <= 5 else -1); wait(self.PAUSE)     # one notch: +1 = the slot before
    def seen(self, run, before, slot):
        r = self.body.read("lit")
        return bool(r.known and r.value == int(slot)), (f"slot {r.value} lit" if r.known else f"lit unknown ({r.why})")


class Torch(Part):
    name, level, needs, made_of, budget, settle = "torch", 2, ("names",), ("key",), .5, .5
    expect = "the bright share round my body rises and stays with the torch out of my hand (by day: the aimed tile changes)"
    weak = ("text, emotes and damage numbers beside me also raise the bright share (the dark reader's misses); by day only a "
            "change at the aimed tile is checked, which a passing thing also makes")
    def before(self, run, way="right", item="torch"):
        dx = WAY[way][0] or 1; self.at = (ME[0] + dx * 2 * TILE, FEET - .5 * TILE); lit = self.body.read("lit")
        self.back = lit.value if lit.known else None
        return dict(light=light(self.body), aimed=patch(self.body, *self.at, TILE * .6))
    def act(self, run, way="right", item="torch"):
        s = slot_of(self.body, item)
        if not run.do("key", slot=s).ok: return
        self.body.use(*self.at, .15)
        if self.back and self.back != s: run.do("key", slot=self.back)        # the torch out of my hand: its light must stay
    def seen(self, run, before, way="right", item="torch"):
        (d0, l0), (d1, l1) = before["light"], light(self.body)
        if l0 < .5:
            return l1 - l0 >= RISE and l1 >= LIT, f"bright share round me {l0:.0%} -> {l1:.0%} (dark {d0:.0%} -> {d1:.0%})"
        c = change(before["aimed"], patch(self.body, *self.at, TILE * .6))
        return c > CHANGED, f"already bright round me ({l0:.0%}): the aimed tile changed {c:.0f} (by day only the torch itself can show)"


class Dig1(Part):
    name, level, needs, made_of, budget, settle = "dig1", 2, ("names", "sight"), ("key",), .5, .5
    expect = "a block broke or I sank: the picture just ahead of me that way changed"
    weak = "any change ahead counts: a creature passing or falling sand also changes it; how much broke is not read"
    def before(self, run, way="down", item="pick", seconds=1.5):
        dx, dy = WAY[way]; self.at = (ME[0] + dx * 30, ME[1] + dy * 30); return patch(self.body, *self.at, 40)
    def act(self, run, way="down", item="pick", seconds=1.5):
        s = slot_of(self.body, item)
        if not run.do("key", slot=s).ok: return
        self.said = self.body.dig(*WAY[way], float(seconds))
    def seen(self, run, before, way="down", item="pick", seconds=1.5):
        c = change(before, patch(self.body, *self.at, 40))
        return c > CHANGED, f"the picture ahead ({way}) changed {c:.0f} (dig_toward said {'outcomes' if getattr(self, 'said', None) else 'none: use was never pressed (no smart cursor box: a staff or a far tree shows none where it looks) OR nothing came while it was held; the key log tells which'})"


class Place(Part):
    name, level, needs, made_of, budget, settle = "place", 2, ("names",), ("key",), .5, .5
    expect = "the gap over my head is closed: the tile over my head changes from background to block"
    weak = "only a change of that tile is read, not that it is a block: a wall-coloured block on a like wall may not show"
    def before(self, run, item="block"):
        self.at = (ME[0], FEET - 3.5 * TILE); return patch(self.body, *self.at, TILE * .5)
    def act(self, run, item="block"):
        s = slot_of(self.body, item)
        if run.do("key", slot=s).ok: self.body.use(*self.at, .2)
    def seen(self, run, before, item="block"):
        c = change(before, patch(self.body, *self.at, TILE * .5))
        return c > 2 * CHANGED, f"the tile over my head changed {c:.0f}"


class Use(Part):
    """An item used once at a point beside me (21 Dec evening: I had borrowed dig1 and place to click a staff and to chop, and their
    'done' and 'no outcome' meant nothing; dig1 sent no click at all without the smart cursor's box). No smart cursor is asked for."""
    name, level, needs, made_of, budget, settle = "use", 2, ("names",), ("key",), .5, .5
    expect = "the picture at the aimed point changed (a thing was placed there, or the item showed there)"
    weak = "any change at that point counts (the item's own swing, a creature); what the use really did is the pilot's look"
    def before(self, run, item="block", dx=0, dy=0, seconds=.2):
        self.at = (ME[0] + float(dx) * TILE, FEET - 1.5 * TILE + float(dy) * TILE); return patch(self.body, *self.at, TILE * .6)
    def act(self, run, item="block", dx=0, dy=0, seconds=.2):
        s = slot_of(self.body, item)
        if run.do("key", slot=s).ok: self.body.use(*self.at, float(seconds))
    def seen(self, run, before, item="block", dx=0, dy=0, seconds=.2):
        c = change(before, patch(self.body, *self.at, TILE * .6))
        return c > CHANGED, f"the picture at ({dx}, {dy}) tiles from my middle changed {c:.0f} (a click of {seconds} s was sent)"


def pointer(a):
    """The mouse pointer's pixels: its white rim (all channels high) and its dull pink fill (red over green, green and blue alike;
    sampled 21 Dec, e.g. 160,120,120). Not sand or a desert sky (blue far under green), not dirt or wood (green over blue), not grey."""
    a = np.asarray(a)[..., :3].astype("int16"); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return ((a.min(axis=2) > 200) & (b >= g - 12)) | ((r - g >= 25) & (np.abs(g - b) <= 12) & (r > 140))


def tiles_from(a, box, at):
    """(u, v): every pixel of a picture of `box` (reference points) in tiles from the point `at`."""
    k = a.shape[1] / (box[2] - box[0]); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    return (box[0] + xx / k - at[0]) / TILE, (box[1] + yy / k - at[1]) / TILE


BRIGHT_STEP = 40                   # one pixel "changed": its brightest channel moved this much (block and chop checks)
DIM = 40                           # mean of the brightest channel under which colours are not judged (night: 10-30; day 130-220)


class Block(Part):
    """One block put at the tile (dx, dy) tiles from my middle, judged by what is still there once the swing is over (21 Dec: `use`
    said done for 20 of 20 Dirt clicks while 9 blocks were placed: the swing, the pointer and the item's picture beside the pointer
    all change the aimed point). Nothing is clicked but the one place; the pointer stays there, so it is masked, not moved away."""
    name, level, needs, made_of, budget, settle = "block", 2, ("names",), ("key",), .3, .0
    expect = ("after the swing has ended, round the aimed point (the pointer masked) the picture changed and now has the colour of the "
              "item's own picture beside the pointer, and is so again .5 s later")
    weak = ("the tile grid is not read: the patch round the point also holds parts of the tiles beside it; anything of the item's "
            "colour arriving there counts (a creature, a dropped item, a tree trunk of that colour); in the dark, or when a name hides "
            "the item's picture beside the pointer, nothing is judged (no outcome, said so); a white or pink block is masked with the "
            "pointer; cut-offs set on the 20 film calls of 21 Dec (docs/chop_block_2026-12-21.md), not yet validated")
    AFTER, LATER, CHANGED_SHARE, LIKE_RISE, LIKE_BEFORE = .5, .5, .3, .1, .3
    def view(self):
        x, y = self.at; self.box = (x - TILE, y - TILE, x + 2 * TILE, y + 2 * TILE); return self.body.grab(self.box)[..., :3].astype("int16")
    def before(self, run, item="block", dx=0, dy=0):
        self.at = (ME[0] + float(dx) * TILE, FEET - 1.5 * TILE + float(dy) * TILE); return self.view()
    def act(self, run, item="block", dx=0, dy=0):
        s = slot_of(self.body, item)
        if run.do("key", slot=s).ok: self.body.use(*self.at, .2)
        self.t_end = self.body.now()
    def seen(self, run, before, item="block", dx=0, dy=0):
        w = getattr(self, "t_end", self.body.now()) + self.AFTER - self.body.now()
        if w > 0: self.body.wait(w)                                    # the swing is over: what is there now stays
        a = self.view(); self.body.wait(self.LATER); a2 = self.view()
        return self.judge(before, a, a2, dx, dy)
    def judge(self, b, a, a2, dx, dy):
        u, v = tiles_from(a, self.box, self.at)
        m = (np.abs(u) <= .5) & (np.abs(v) <= .5) & ~((u > -.15) & (v > -.15))      # round the point, not where the pointer is drawn
        m &= ~(pointer(b) | pointer(a) | pointer(a2))
        icon = a[(u > .6) & (u < 1.3) & (v > .75) & (v < 1.4)]                     # the item's picture beside the pointer (unlit)
        icon = icon[~pointer(icon[None])[0]]
        where = f"({dx}, {dy})"
        if m.sum() < 20: return False, f"cannot see the tile at {where}: the pointer or white covers it"
        ref = np.median(icon, 0) if len(icon) else np.zeros(3)
        if ref.max() < 60: return False, f"no outcome judged at {where}: the item's picture beside the pointer is not seen (a name over it? dark?): look"
        def like(x):
            ch = x / (x.sum(axis=2, keepdims=True) + 1.0); c = ref / (ref.sum() + 1.0)
            return float(((np.abs(ch - c).sum(axis=2) < .08) & (x.max(axis=2) > 30))[m].mean())
        lit = float(a.max(axis=2)[m].mean()); changed = float((np.abs(a - b).max(axis=2) > BRIGHT_STEP)[m].mean())
        l0, l1, l2 = like(b), like(a), like(a2)
        said = f"round {where}: changed {changed:.0%}, item-coloured {l0:.0%} -> {l1:.0%} -> {l2:.0%} .5 s later, brightness {lit:.0f}"
        if lit < DIM: return False, f"too dark at {where} to tell a block from a shadow ({said}): light it, then look"
        ok = changed >= self.CHANGED_SHARE and min(l1, l2) - l0 >= self.LIKE_RISE
        if ok: return True, f"a block of the item's colour is there: {said}"
        why = ("it looked like the item already before: a block of it there already, or something of its colour (a trunk?)" if l0 >= self.LIKE_BEFORE
               else "something changed there, but not to the item's colour (a creature? my own body?)" if changed >= self.CHANGED_SHARE
               else "nothing came: something may stand there (a trunk, a creature, me), nothing beside it to hold it, or out of reach")
        return False, f"no block: {why}; {said}"


def smart_box(a, box=(0, 0, 1456, 819), level=120, fill=.7):
    """The smart cursor's box in a picture of `box` (reference points): its middle in reference points, or None. Searched only in
    the world round me (15 x 9 tiles each side), never the bar. Level 120 (gamepad._box uses 40 near me): sand and a desert sky are
    yellowish too (seen 21 Dec: at 40 and 80 sand won); a dim box in shade is missed at 120 (then: no box seen, said so)."""
    a = np.asarray(a)[..., :3].astype("int32"); k = a.shape[1] / (box[2] - box[0]); s = max(3, int(round(15 * k)))
    x0, y0 = max(0, int((ME[0] - 15 * TILE - box[0]) * k)), max(0, int((max(ME[1] - 9 * TILE, 70) - box[1]) * k))
    y = (np.minimum(a[..., 0], a[..., 1]) - a[..., 2])[y0:int((ME[1] + 9 * TILE - box[1]) * k), x0:int((ME[0] + 15 * TILE - box[0]) * k)] > level
    if y.shape[0] <= s or y.shape[1] <= s: return None
    c = np.pad(y.astype("int32").cumsum(0).cumsum(1), ((1, 0), (1, 0))); w = c[s:, s:] - c[:-s, s:] - c[s:, :-s] + c[:-s, :-s]
    i = int(w.argmax()); r, q = divmod(i, w.shape[1])
    return (box[0] + (x0 + q + s / 2) / k, box[1] + (y0 + r + s / 2) / k) if w[r, q] >= fill * s * s else None


WHOLE = (0, 0, 1456, 819)


class Chop(Part):
    """The axe held on a trunk (21 Dec: I chopped with dig1 and use, whose checks read the patch beside me or the point, not the tree).
    way=left|right|up: the smart cursor takes the tree; the place is where its box stands after a first .4 s of the hold.
    dx, dy: the pointer on that point (tiles from my middle, as use). Done only if the trunk is gone from that place afterwards."""
    name, level, needs, made_of, budget, settle = "chop", 2, ("names",), ("key",), .3, .0
    expect = "the column above the aimed place (box or point) changed over most of it once the swing is over: the trunk is gone"
    weak = ("any big change of that column counts (a creature, the name of a picked-up item floating up over my head, leaves); "
            "a tree that leans out of the column, or a short plant hidden behind my body, is judged on what is left of the column; "
            "nothing there before reads as 'trunk still there'; way: the box is read .4 s into the hold (a nearly cut plant may already "
            "be gone and the box on the next one); a dim box in shade is not found; cut-offs set on 8 film holds of 21 Dec, not validated")
    AFTER, GONE, UP = .5, .4, 6.0
    def before(self, run, way=None, dx=None, dy=0, seconds=4, item="axe"):
        self.at = None if dx is None else (ME[0] + float(dx) * TILE, FEET - 1.5 * TILE + float(dy) * TILE)
        return self.body.grab(WHOLE)[..., :3].astype("int16")
    def act(self, run, way=None, dx=None, dy=0, seconds=4, item="axe"):
        if self.at is None and way not in WAY: raise NotThere(f"chop needs way=left|right|up or dx=.. dy=..: got way={way}")
        s = slot_of(self.body, item); self.held, self.said = 0.0, None
        if not run.do("key", slot=s).ok: return
        t = self.body.now()
        try:
            if self.at is not None: self.body.use(*self.at, float(seconds)); self.said = True
            else:
                self.said = self.body.dig(*WAY[way], .4); self.at = smart_box(self.body.grab(WHOLE)); self.by_box = True
                if self.at is not None and self.said is not False: self.said = self.body.dig(*WAY[way], max(0.0, float(seconds) - .4))
        finally:
            self.held = self.body.now() - t; self.t_end = self.body.now()
    def column(self, a):
        u, v = tiles_from(a, WHOLE, self.at); x, y = tiles_from(a, WHOLE, (ME[0], FEET))
        m = (np.abs(u) <= .5) & (v <= -.7) & (v >= -self.UP)                        # above the place, not its own tile (the box)
        return m & ~((np.abs(x) <= .75) & (y <= 0) & (y >= -3.2)) & ~pointer(a)       # not my body, not the pointer
    def seen(self, run, before, way=None, dx=None, dy=0, seconds=4, item="axe"):
        held = f"held {getattr(self, 'held', 0):.1f} s" + (" (use never pressed: no smart cursor box, or nothing came)" if getattr(self, "said", None) is False else "")
        if self.at is None: return False, f"no smart cursor box seen {way} after .4 s: the place is not known ({held})"
        w = getattr(self, "t_end", self.body.now()) + self.AFTER - self.body.now()
        if w > 0: self.body.wait(w)
        a = self.body.grab(WHOLE)[..., :3].astype("int16"); m = self.column(a) & self.column(before)
        place = f"{'box' if dx is None else 'point'} at ({(self.at[0] - ME[0]) / TILE:+.1f}, {(self.at[1] - ME[1]) / TILE:+.1f}) tiles"
        if m.sum() < 30: return False, f"the column above the {place} cannot be seen (my body, the picture's edge) ({held})"
        lit = float(np.maximum(a.max(axis=2), before.max(axis=2))[m].mean())
        if lit < DIM: return False, f"too dark at the column above the {place} to tell a trunk (brightness {lit:.0f}): light it, then look ({held})"
        changed = float((np.abs(a - before).max(axis=2) > BRIGHT_STEP)[m].mean())
        if changed >= self.GONE: return True, f"trunk gone: {changed:.0%} of the column above the {place} changed ({held})"
        return False, f"trunk still there (or none was): only {changed:.0%} of the column above the {place} changed ({held})"


class Strike(Part):
    name, level, needs, made_of, budget, settle = "strike", 2, ("names", "enemy"), ("key",), .5, .0
    expect = "nothing within 3 tiles on that side afterwards (enemy told again by a look after the swing)"
    weak = "no fast enemy reader: the check is only as good as the look told after the swing, within wait=SECONDS"
    def near(self, r, side): return [e for e in (r.value or []) if 0 < e[0] * side <= 3 and abs(e[1]) < 3]
    def before(self, run, way="right", seconds=1.0, item="sword", wait=0):
        self.budget = float(wait) + .3; r = self.body.read("enemy"); return self.near(r, WAY[way][0]) if r.known else None
    def act(self, run, way="right", seconds=1.0, item="sword", wait=0):
        side = WAY[way][0]; there = self.near(self.body.read("enemy"), side)
        if not there: raise NotThere(f"nothing told within 3 tiles {way}: nothing to strike")
        s = slot_of(self.body, item)
        if run.do("key", slot=s).ok: self.body.use(ME[0] + side * 9 * TILE, ME[1] - .5 * TILE, float(seconds))
        self.t_end = self.body.now()
    def seen(self, run, before, way="right", seconds=1.0, item="sword", wait=0):
        r = told_since(self.body, "enemy", getattr(self, "t_end", 1e18))
        if r is None: return False, f"needs a look: 'enemy' not told since the swing ended (waited {wait} s); before: {before}"
        left = self.near(r, WAY[way][0]); return not left, f"within 3 tiles {way}: {before} -> {left}"


class Walk(Part):
    name, level, needs, budget, settle = "walk", 3, ("sight", "ground"), .2, .0
    expect = "at least N-2 tiles gained that way, by the walker's own ledger"
    weak = "the walker's place reader jumps 2-3 tiles at times (not scored): the gain is its count, not a look"
    def act(self, run, way="east", n=20): self.got = self.body.walk(WAY[way][0], int(n))
    def seen(self, run, before, way="east", n=20):
        g, why = getattr(self, "got", (0.0, "no walk"))
        return g >= int(n) - 2, f"{g:+.1f} tiles {way} by the walker's ledger, ended '{why}'"


class Dig(Part):
    name, level, needs, made_of, budget, settle = "dig", 3, ("names", "sight"), ("dig1",), .2, .0
    expect = "N outcomes: each one-tile dig broke a block or I sank"
    weak = "as dig1: change ahead is counted, depth is not read"
    def act(self, run, way="down", n=6, item="pick"):
        self.ok = 0
        for _ in range(int(n)):
            if not run.do("dig1", way=way, item=item).ok: break
            self.ok += 1
    def seen(self, run, before, way="down", n=6, item="pick"):
        return self.ok >= int(n), f"{self.ok} of {n} digs with an outcome"


class Shelter(Part):
    name, level, needs, made_of, budget, settle = "shelter", 3, ("names", "sight", "position"), ("torch", "dig", "place"), .3, .0
    expect = "I am 4+ tiles lower (position told before and after), closed over my head, lit round me"
    weak = "depth needs two looks (no position reader holds); 'lit' is the dark guard's brightness share"
    def before(self, run, wait=0, **t):
        self.budget = float(wait) + .3; self.closed = False; return self.body.read("position").value
    def act(self, run, wait=0, **t):
        for name, target in (("torch", {}), ("dig", dict(way="down", n=6)), ("place", {})):
            r = run.do(name, **target)
            if not r.ok: return
            self.closed = name == "place"
        self.t_end = self.body.now()
    def seen(self, run, before, wait=0, **t):
        r = told_since(self.body, "position", getattr(self, "t_end", 1e18)); d, l = light(self.body)
        if r is None: return False, f"needs a look: 'position' not told since the shelter was made (waited {wait} s)"
        down = r.value[1] - before[1]; ok = down >= 4 and self.closed and l >= LIT
        return ok, f"{down:+.0f} tiles lower, {'closed' if self.closed else 'NOT closed'} over my head, bright share {l:.0%}"


# ---- 21 Dec night: three small units from the wiki (read tonight, NONE tried live). Stand-in only, not live.
WALK_PUSH = 3.5                    # tiles a push of PUSH s gains on foot from a stand (step table: .4 s -> 2.6 tiles; .5 s: a guess)


class Mount(Part):
    """Ride the rail (21 Dec quiz: a long cave with a minecart track, 7 minutes in it on foot). The wiki: Quick Mount near a minecart
    track puts me in a cart; left / right drive it, top speed about 37 tiles a second (three times my run); leaving the track ends it."""
    name, level, needs, made_of, budget, settle = "mount", 2, ("sight",), (), .2, .0
    expect = ("within 1 s of the QuickMount key the picture round my feet changes (a cart drawn under me), and a push of PUSH s that "
              "way then gains far more ground than a walk (more than GAIN x WALK_PUSH tiles by the sliding land)")
    weak = ("a cart is not recognised, only a change round my feet (a creature, my own swing change it too); no track in reach and "
            "nothing happens: read as no change (not told from a key the game did not take); the push gain is the land's slide, which "
            "refuses over about 34 tiles/s: a cart at full speed reads SHORT (and so 'not confirmed', never a false 'riding'); how fast "
            "a cart gets going is not known (the 1.5 x is a guess); a basic mount that is not a cart (none owned) would also pass")
    PUSH, GAIN, WAIT = .5, 1.5, 1.0
    def before(self, run, way="east"):
        self.at = (ME[0], FEET - .5 * TILE); return dict(feet=patch(self.body, ME[0], FEET, 2 * TILE))
    def act(self, run, way="east"):
        self.body.press("QuickMount", .1); self.body.wait(self.WAIT)
        self.feet1 = patch(self.body, ME[0], FEET, 2 * TILE)
        self.gain = self.body.push(way, self.PUSH)
    def seen(self, run, before, way="east"):
        c = change(before["feet"], getattr(self, "feet1", before["feet"])); g = getattr(self, "gain", None)
        need = self.GAIN * WALK_PUSH
        if g is None: return False, f"round my feet changed {c:.0f}; the push gain unread (film: nothing pressed)"
        ok = c > CHANGED and g > need
        return ok, (f"round my feet changed {c:.0f} (a cart drawn?) and a {self.PUSH} s push gained {g:+.1f} tiles {way} "
                    f"(a walk gains about {WALK_PUSH}; riding needs over {need:.1f})" + ("" if ok else ": not riding (no track in reach, the key not taken, or a fast cart read short: look)"))


class Throw(Part):
    """Light the bottom of a pit BEFORE going down (my rule: no drop unless the floor is in the picture). The wiki: the Throw key drops
    the held item; a thrown torch gives light until it sinks in water."""
    name, level, needs, made_of, budget, settle = "throw", 2, ("names",), ("key",), .3, .0
    expect = "within 2 s of the Throw key the box `where` (down: under me and a little ahead; east / west: ahead) is brighter than before"
    weak = ("brightness only: where the torch fell is not read (into the pit or onto the lip beside me look alike if both are in the "
            "box); a torch already lighting the box leaves little to add; the throw's direction is the game's (my facing), not aimed")
    RISE, WAIT = 8.0, 2.0              # raw brightness (0-255) the box must gain; s for it to land
    BOXES = {"down": (-6, 1, 6, 12), "east": (2, -3, 12, 3), "west": (-12, -3, -2, 3)}   # tiles from my middle / my feet: x0, y0, x1, y1 (y down +)
    def box(self, where):
        x0, y0, x1, y1 = self.BOXES[where]
        return (ME[0] + x0 * TILE, FEET + y0 * TILE, ME[0] + x1 * TILE, FEET + y1 * TILE)
    def before(self, run, item="torch", where="down"):
        lit = self.body.read("lit"); self.back = lit.value if lit.known else None
        return float(self.body.grab(self.box(where)).mean())
    def act(self, run, item="torch", where="down"):
        s = slot_of(self.body, item)
        if not run.do("key", slot=s).ok: return
        self.body.press("Throw", .1); self.body.wait(self.WAIT)
        if self.back and self.back != s: run.do("key", slot=self.back)
    def seen(self, run, before, item="torch", where="down"):
        now = float(self.body.grab(self.box(where)).mean())
        return now >= before + self.RISE, f"the box {where} {before:.0f} -> {now:.0f} raw brightness (+{self.RISE:.0f} needed)"


class Open(Part):
    """Open a chest at (dx, dy) tiles from my middle: a right click held about .2 s (CLAUDE.md: chests open so; the right click needs
    light: the dark guard refuses it in the dark, so this unit refuses first and says so)."""
    name, level, needs, made_of, budget, settle = "open", 2, ("sight",), (), .3, .3
    expect = "the bag opens with the chest's panel under it: the reading 'menu' (copilot.bag_shows) turns true and the area under the bag changes"
    weak = ("any open bag counts (opened by another key), the panel's place under the bag is not measured on a picture of an open chest "
            "(none in my runs); a Dead Man's Chest is a trap (CLAUDE.md): what the chest is, is the pilot's look; afterwards the bag is "
            "open and every item use is refused: close it by the same right click on the chest, never Escape")
    PANEL = (0, 240, 400, 420)         # reference points: under the bag's 5 rows (copilot.bag_shows reads 0-400 x 0-240)
    def shows(self):
        r = self.body.read("menu"); return bool(r.known and r.value)       # readers "menu": copilot.bag_shows on the bag's corner, or no hearts
    def before(self, run, dx=1, dy=0, seconds=.2):
        d, l = light(self.body)
        import gamepad
        self.dark = bool(gamepad.blind(d, l)); self.light = (d, l)
        return dict(bag=self.shows(), panel=patch(self.body, 200, 330, 90))
    def act(self, run, dx=1, dy=0, seconds=.2):
        if self.dark: raise NotThere(f"too dark to open (dark {self.light[0]:.0%}, light on me {self.light[1]:.0%}): the dark guard refuses a right click here; light first (a torch), then open")
        if self.shows(): raise NotThere("the bag is already open: close it first (right click on the chest, or the bag key), never Escape")
        self.body.right(ME[0] + float(dx) * TILE, FEET - 1.5 * TILE + float(dy) * TILE, float(seconds))
    def seen(self, run, before, dx=1, dy=0, seconds=.2):
        b = self.shows(); c = change(before["panel"], patch(self.body, 200, 330, 90))
        return (b and not before["bag"] and c > CHANGED), f"bag {'open' if b else 'closed'} (was {'open' if before['bag'] else 'closed'}), the area under it changed {c:.0f}"


UNITS = (Key, Torch, Dig1, Place, Use, Block, Chop, Strike, Walk, Dig, Shelter, Mount, Throw, Open)


def make(body): return [U(body) for U in UNITS]


# ---------------------------------------------------------------- the stand-in world (tests): pixels painted, readings by name
class StandIn:
    """A picture of 819 x 1456 painted by what the acts do, readings told by name, keys on paper. w: what works."""
    def __init__(self, clock, **w):
        import readers
        self.R = readers.Reading; self.clock = clock; self.w = dict(keys=True, torch=True, dig=True, place=True, strike=True, walk=True, looker=True, night=True); self.w.update(w)
        self.pic = np.full((819, 1456, 3), 5 if self.w["night"] else 150, np.uint8); self.lit = 1; self.y = 40; self.keymap = None; self.life, self.slain, self.frozen = 100.0, False, []
        self.profile = {d: d or 10 for d in range(10)}; self.profile.update(self.w.get("profile") or {})     # digit -> slot it lights
        self.names = {"1": "Copper Shortsword", "2": "Copper Pickaxe", "4": "Torch", "5": "Dirt Block", "6": "Copper Axe"}
        if self.w.get("tree"): self.paint(self.TREE, self.BARK)                  # a trunk 2 tiles west of me, 8 tiles high
        self.told = {"enemy": ([[2, 0]], 0.0), "position": ([60, 40], 0.0)}; self.unknown = set(); self.log = []; self.acted = False

    DIRT, BARK = (150, 100, 70), (120, 80, 40)
    TREE = (ME[0] - 2.5 * TILE, FEET - 8 * TILE, ME[0] - 1.5 * TILE, FEET)
    def now(self): return self.clock()
    def box(self, b): return slice(max(0, int(b[1])), int(b[3])), slice(max(0, int(b[0])), int(b[2]))
    def grab(self, b): return self.pic[self.box(b)].copy()
    def paint(self, b, v): self.pic[self.box(b)] = v

    def read(self, name):
        if name in self.unknown: return self.R(name, None, False, "stand-in: unknown", None, None)
        if name == "lit": return self.R(name, self.lit, True, "stand-in", 0.0, None)
        if name == "names": return self.R(name, self.names, True, "stand-in", 0.0, None)
        if name == "menu": return self.R(name, self.bag, True, "stand-in", 0.0, None)
        if name in self.told:
            if self.w["looker"] and self.acted: self.told[name] = (self.told[name][0], self.now())     # the pilot looks again after an act
            v, t = self.told[name]; return self.R(name, v, True, "told", self.now() - t, None)
        return self.R(name, True, True, "stand-in", 0.0, None)

    def held(self): return self.names.get(str(self.lit), "").lower()
    def key(self, n):
        self.log.append(("key", n)); self.life -= self.w.get("hurt", 0)
        if self.w["keys"] and self.profile.get(n): self.lit = self.profile[n]

    def wheel(self, notches):
        self.log.append(("wheel", notches))
        if self.w["keys"]: self.lit = (self.lit - 1 - notches) % 10 + 1

    def wait(self, s): pass
    def vitals(self): return dict(life=self.life, slain=self.slain, night=self.w["night"])
    def freeze(self, why): self.frozen.append(why)

    def use(self, x, y, s):
        self.log.append(("use", round(x), round(y))); h = self.held()
        if "torch" in h and self.w["torch"]: self.paint((ME[0] - 60, ME[1] - 60, ME[0] + 60, ME[1] + 60), 120); self.paint((x - 5, y - 5, x + 5, y + 5), 250)
        if "block" in h and self.w["place"] and y < ME[1]: self.paint((x - 7, y - 7, x + 7, y + 7), self.DIRT)
        if "block" in h: self.paint((x + .7 * TILE, y + .8 * TILE, x + 1.3 * TILE, y + 1.4 * TILE), StandIn.DIRT)   # its picture beside the pointer: never lit
        if " axe" in h and self.w.get("chop", True) and self.TREE[1] <= y <= FEET and self.TREE[0] <= x <= self.TREE[2]:
            self.paint(self.TREE, 5 if self.w["night"] else 150)
        if "sword" in h and self.w["strike"]: self.told["enemy"] = ([e for e in self.told["enemy"][0] if (e[0] > 0) != (x > ME[0])], self.told["enemy"][1])
        self.acted = True

    def dig(self, dx, dy, s):
        self.log.append(("dig", dx, dy))
        if not ("pick" in self.held() and self.w["dig"]): return False
        x, y = ME[0] + dx * 30, ME[1] + dy * 30; self.paint((x - 40, y - 40, x + 40, y + 40), int(self.pic[int(y), int(x), 0]) ^ 64)
        self.y += dy; self.told["position"] = ([60, self.y], self.told["position"][1]); self.acted = True
        return True

    def walk(self, side, n): self.log.append(("walk", side, n)); return (float(n) if self.w["walk"] else 1.0), ("there" if self.w["walk"] else "blocked")

    mounted = bag = False
    def press(self, action, seconds=.1):
        self.log.append(("press", action)); self.acted = True
        if action == "QuickMount" and self.w.get("mount", True): self.mounted = True; self.paint((ME[0] - 20, FEET - 10, ME[0] + 20, FEET + 10), 200)
        if action == "Throw" and "torch" in self.held() and self.w.get("throw", True): self.paint(Throw.box(Throw, "down"), 90)
    def push(self, way, seconds, every=.05): self.log.append(("push", way, seconds)); return 12.0 if self.mounted else WALK_PUSH
    def right(self, x, y, seconds=.2):
        self.log.append(("right", round(x), round(y), seconds))
        if self.w.get("chest", True): self.bag = True; self.paint((110, 240, 290, 420), 60)


def selftest():
    from spine import Run, Board, owner, DONE, NO_OUTCOME, REFUSED, CALLER
    T = [0.0]
    def clock(): T[0] += .05; return T[0]
    def run(body, board, mode="practice"):
        return Run(make(body), mode=mode, board=board, need=lambda ns: [(n, "unknown") for n in ns if n in body.unknown], clock=clock, sleep=lambda s: None)
    def holding(*names):
        b = Board(path=None)
        for n in names:
            for _ in range(10): b.count(n, "practice", True)
        return b
    ok = True
    def check(good, what):
        nonlocal ok; ok = ok and bool(good); print(("ok   " if good else "BAD  ") + what)
    parts = {"mount": (), "throw": ("key",), "open": (), "key": (), "torch": ("key",), "dig1": ("key",), "place": ("key",), "use": ("key",), "block": ("key",), "chop": ("key",), "strike": ("key",), "walk": (), "dig": ("key", "dig1"), "shelter": ("key", "dig1", "torch", "dig", "place")}
    target = {"mount": dict(way="east"), "throw": dict(where="down"), "open": dict(dx=2, dy=0), "key": dict(slot=4), "torch": dict(way="right"), "dig1": dict(way="down"), "place": {}, "use": dict(item="block", dy=-2), "block": dict(item="block", dy=-2),
              "chop": dict(dx=-2, dy=1, seconds=4), "strike": dict(way="right"),
              "walk": dict(way="east", n=20), "dig": dict(way="down", n=3), "shelter": {}}
    breaks = {"mount": "mount", "throw": "throw", "open": "chest", "key": "keys", "torch": "torch", "dig1": "dig", "place": "place", "use": "place", "block": "place", "chop": "chop", "strike": "strike", "walk": "walk", "dig": "dig", "shelter": "place"}
    below = {"throw": ("keys", "key"), "torch": ("keys", "key"), "dig1": ("keys", "key"), "place": ("keys", "key"), "use": ("keys", "key"), "block": ("keys", "key"), "chop": ("keys", "key"), "strike": ("keys", "key"), "dig": ("keys", "key"), "shelter": ("keys", "key")}
    world = {"block": dict(night=False), "chop": dict(night=False, tree=True), "open": dict(night=False)}     # what these two judge is colour: daylight
    for u in UNITS:
        n = u.name; W = world.get(n, {}); b = holding(*parts[n]); B = StandIn(clock, **W); R = run(B, b)
        r = R.do(n, **target[n]); check(r.got == DONE and owner(r) is None, f"{n}: done ({r.seen})")
        B = StandIn(clock, **{**W, breaks[n]: False}); R = run(B, holding(*parts[n]))
        r = R.do(n, **target[n]); own = owner(r)
        check(r.got == NO_OUTCOME and own == {"dig": "dig1", "shelter": "place"}.get(n, n), f"{n}: {breaks[n]} broken -> no outcome, owner {own} ({r.seen})")
        r2 = R.do(n, **target[n]); check(r2.got == REFUSED and "do not retry" in r2.why, f"{n}: the same call again is refused until found")
        R.found("stand-in: it was broken on purpose"); B.w[breaks[n]] = True; B.told = {k: (v, B.now()) for k, (v, t) in B.told.items()}
        r3 = R.do(n, **target[n]); check(r3.got == DONE, f"{n}: after found(why) it may run again: {r3.got}")
        if n in below:
            B = StandIn(clock, **{**W, "keys": False}); B.lit = 3; r = run(B, holding(*parts[n])).do(n, **target[n])
            check(r.got == NO_OUTCOME and owner(r) == "key", f"{n}: a part misses (the key) -> owner {owner(r)}")
        if u.needs:
            B = StandIn(clock, **W); B.unknown = {u.needs[0]}; r = run(B, holding(*parts[n])).do(n, **target[n])
            check(r.got == REFUSED and owner(r) == CALLER and "needs a look" in r.why, f"{n}: '{u.needs[0]}' unknown -> refused, needs a look")
        if u.made_of:
            B = StandIn(clock, **W); r = run(B, holding(*[p for p in parts[n] if p != u.made_of[-1]])).do(n, **target[n])
            check(r.got == REFUSED and owner(r) == u.made_of[-1], f"{n}: part '{u.made_of[-1]}' does not hold -> refused, owner {owner(r)}")
    # the honest cases. dig: every part did its own prediction = dig is done by construction, so dig itself can never own a miss
    B = StandIn(clock, looker=False); r = run(B, holding(*parts["shelter"])).do("shelter")
    check(r.got == NO_OUTCOME and owner(r) == "shelter" and "needs a look" in r.seen, f"shelter: parts all done, nobody told the place after -> owner shelter ({r.seen[:50]})")
    B = StandIn(clock, looker=False); r = run(B, holding("key")).do("strike", way="right")
    check(r.got == NO_OUTCOME and "needs a look" in r.seen and owner(r) == "strike", f"strike with nobody looking after: no outcome, says 'needs a look' ({r.seen[:60]})")
    B = StandIn(clock); B.told["enemy"] = ([], B.now()); r = run(B, holding("key")).do("strike", way="right")
    check(r.got == NO_OUTCOME and "nothing to strike" in r.seen and not any(k == "use" for k, *_ in B.log), "strike at nothing told there: no swing, no outcome")
    B = StandIn(clock); B.names = {"1": "Copper Shortsword"}; r = run(B, holding("key")).do("torch", way="left")
    check(r.got == NO_OUTCOME and "no 'torch'" in r.seen, "torch with no torch among the names: no outcome, says so")
    B = StandIn(clock, night=False); r = run(B, holding("key")).do("torch", way="left")
    check(r.got == DONE and "aimed tile" in r.seen, f"torch by day: only the aimed tile can show, and it says so ({r.seen[:50]})")
    B = StandIn(clock); r = run(B, holding("key")).do("torch", way="right")
    check(B.lit == 1 and ("key", 4) in B.log, "torch: the torch put away again after placing (its light must stay without it in hand)")
    B = StandIn(clock); B.DIRT = (25, 17, 12); r = run(B, holding("key")).do("block", item="block", dy=-2)     # a block at night: dim
    check(r.got == NO_OUTCOME and "too dark" in r.seen, f"block at night: not judged, says too dark ({r.seen[:40]})")
    B = StandIn(clock, night=False); B.paint((ME[0] - 9, FEET - 3.5 * TILE - 9, ME[0] + 9, FEET - 3.5 * TILE + 9), B.DIRT)
    r = run(B, holding("key")).do("block", item="block", dy=-2)
    check(r.got == NO_OUTCOME and "already" in r.seen, f"block where one stands already: no outcome, says it looked so before ({r.seen[:45]})")
    B = StandIn(clock, night=False); r = run(B, holding("key")).do("chop", dx=3, dy=1, seconds=4)
    check(r.got == NO_OUTCOME and "still there" in r.seen and "held" in r.seen, f"chop where no trunk is: 'trunk still there (or none was)', seconds said ({r.seen[:50]})")
    B = StandIn(clock, night=False, tree=True); r = run(B, holding("key")).do("chop", way="left", seconds=4)
    check(r.got == NO_OUTCOME and "no smart cursor box" in r.seen, f"chop by way with no box in the picture: the place is not known ({r.seen[:45]})")
    # 21 Dec night: mount, throw, open (stand-in only, not live)
    B = StandIn(clock, mount=False); r = run(B, Board(path=None)).do("mount", way="east")
    check(r.got == NO_OUTCOME and "not riding" in r.seen and ("press", "QuickMount") in B.log, f"mount with no track: the key pressed, a walk's gain, not riding ({r.seen[:90]})")
    B = StandIn(clock); r = run(B, Board(path=None)).do("open", dx=2, dy=0)
    check(r.got == NO_OUTCOME and "too dark" in r.seen and not any(k == "right" for k, *_ in B.log), f"open in the dark: no right click, says why (the dark guard) ({r.seen[:80]})")
    B = StandIn(clock, night=False); B.bag = True; r = run(B, Board(path=None)).do("open", dx=2, dy=0)
    check(r.got == NO_OUTCOME and "already open" in r.seen and not any(k == "right" for k, *_ in B.log), f"open with the bag open: no click, close it first ({r.seen[:70]})")
    B = StandIn(clock); B.names = {"1": "Copper Shortsword"}; r = run(B, holding("key")).do("throw", where="down")
    check(r.got == NO_OUTCOME and "no 'torch'" in r.seen and not any(k == "press" for k, *_ in B.log), "throw with no torch on the bar: nothing pressed, says so")
    B = StandIn(clock); r = run(B, holding("key")).do("throw", where="down")
    check(r.got == DONE and B.log.index(("key", 4)) < B.log.index(("press", "Throw")) and B.lit == 1, f"throw: the torch selected, the Throw key, the old slot back ({B.log})")
    # the key as a closed loop on "lit", learning the profile (20 Dec: digit 1 lit slot 10, digit 2 slot 9)
    import tempfile; km = os.path.join(tempfile.mkdtemp(), "keymap.json"); prof = {1: 10, 2: 9, 9: 2, 0: 1}
    B = StandIn(clock, profile=prof); B.keymap = km; r = run(B, Board(path=None)).do("key", slot=9)
    check(r.ok and B.log[0] == ("key", 9) and B.lit == 9, f"key slot=9: digit 9 tried (lit 2), then the wheel to 9: {B.log}")
    B = StandIn(clock, profile=prof); B.keymap = km; B.lit = 5; r = run(B, Board(path=None)).do("key", slot=2)
    check(r.ok and B.log == [("key", 9)], f"key slot=2: digit 9 now known to light slot 2, pressed once ({B.log})")
    B = StandIn(clock, profile=prof); B.keymap = km; B.lit = 5; r = run(B, Board(path=None)).do("key", slot=10)
    check(r.ok and B.log[0] == ("key", 0) and B.lit == 10, f"key slot=10: digit 0 tried (lit 1), then the wheel ({B.log[:3]}...)")
    B = StandIn(clock, profile=prof); B.keymap = km; B.lit = 3; r = run(B, Board(path=None)).do("key", slot=10)
    check(r.ok and B.log[0] != ("key", 0), f"key slot=10 again: digit 0 is not tried twice ({B.log[:2]})")
    m = KeyMap(km); check(m.key_for(2) == 9 and m.key_for(1) == 0 and m.key_for(10) is None, f"keymap.json is measured data: {m.d}")
    B = StandIn(clock, keys=False); B.keymap = km; B.lit = 5; r = run(B, Board(path=None)).do("key", slot=2)
    check(r.got == "no outcome" and owner(r) == "key", "keys that do nothing: the loop ends in its steps, no outcome, the key owns it")
    print("units selftest: ALL OK" if ok else "units selftest: SOMETHING IS WRONG"); return ok


if __name__ == "__main__":
    if "selftest" in sys.argv: sys.exit(0 if selftest() else 1)
    for u in UNITS: print(f"{u.level}  {u.name:8s} needs {', '.join(u.needs) or '-':22s} made of {', '.join(u.made_of) or '-':22s} {u.expect}")


def film(path, spans, unit, step=2.0, gap=1.5, **target):
    """Drive one unit's before/seen on a film (mode film: nothing pressed, the film runs on `gap` s between them).
    spans: [(from, to)] seconds. -> [(t, came true, what it saw)]"""
    import bodies
    body = bodies.FilmBody(path, spans[0][0]); u = {U.name: U for U in UNITS}[unit](body); out = []
    for a, b in spans:
        t = a
        while t + gap <= b:
            try:
                body.seek(t); before = u.before(None, **target); body.wait(gap); ok, saw = u.seen(None, before, **target)
            except EOFError: break
            out.append((round(t, 1), ok, saw)); t += step
    return out
