"""core/places.py   Where things are in a world: a memory consulted BEFORE the eyes, and written by the senses themselves.

Why (22 Dec, the player): "since your visual is always very slow, how about some knowledge cache? i unconsciously do it"; "if i have
knowledge of sth, be it danger, or ores, i locate it faster"; "and it helps you to navigate, not deterministically". That morning I
drowned in a lake my notes already named, and fell into my own open shaft whose place I knew (about +190). The knowledge sat in prose.

    pose     my place in TILES from the world's spawn (x east +, y down +), with an uncertainty that grows with the distance travelled
             since the last anchor (DRIFT). Anchors: a respawn (the loop's "dead") or a rejoin (`places.py anchor WORLD spawn`) put me
             at spawn; a remembered place seen again re-anchors me (both estimates weighed by their uncertainty). Kept in
             knowledge/worlds/<world>.pose.json across loop runs; the loop moves it by the body's own x() / y() each tick.
    ledger   knowledge/worlds/<world>.jsonl, one line per change, the last line of a place (its id) wins (as things.py). A place:
             kind (free text), x0..x1, y (the level where I meet it), what happens there, how I know (told / felt / seen), u (tiles),
             looks (what a sense would see there: "water" | "drop" | none), state ("there" | "not found where expected"), t.
    HINT, NOT RULE. Memory never proves a hazard is there and never proves the way is clear: unknown stays unknown. What it does is
             raise an EXPECTATION (event "expect") as I come within reach of a remembered place, so a walk takes ONE witness of the
             senses inside that range as enough (holds.Go), where without memory it wants two. Confirmed: the senses' stop, and the
             place and my pose corrected. Passed the whole range with the senses seeing there and nothing found: the place is marked
             "not found where expected", its uncertainty widened, never deleted. Could not see there: said as unknown.

    places.py world NAME                      the world I am in now (knowledge/worlds/current.json)
    places.py anchor WORLD spawn|X Y [--u U] [--why W]   set my pose (a rejoin = spawn)
    places.py add WORLD KIND X0 X1 Y "what" [--how told] [--u U] [--looks water|drop]
    places.py list WORLD | near WORLD X [--n N] | pose WORLD | lean WORLD
Offline; sends nothing; imports nothing of the game."""
import os, sys, re, json, time, math, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.path.dirname(HERE), "knowledge", "worlds")
TILE = 1456 / 120          # reference points per tile (units.TILE; bodies.LoopBody.x() is in reference points)

# ---- constants, each with its source
DRIFT = .10        # tiles of x uncertainty per tile travelled since the anchor. 22 Dec morning: the land's slide summed about 300 tiles W
                   # to the lake's far bank (go outcomes 13.5 + 46.4 + 151.4 + 89.2), my notes put that bank at about 240 + 33 = 273:
                   # ~10 %. On dry land the 21 Dec stills gave 12.3 read for 12.4 (1 %): 10 % is the worst seen, kept.
DRIFT_Y = .25      # per tile of vertical travel. A GUESS: player.Feel caps a match at 560 points/s (46 tiles/s), a fall ends near
                   # 37 tiles/s, and bodies.LoopBody.y says a long fall fools it; no fall has been measured against a truth.
SPAWN_U = 3.0      # tiles: a respawn / rejoin is on the spawn point; my body is 2 wide plus a tile either way (a guess, not measured)
SEEN_U = 1.0       # tiles: sight's resolution (view.py: one code per tile column)
FELT_U = 1.5       # tiles: where a sense felt it vs its edge: body 2 wide, a tick late at 12 tiles/s is 1.2 tiles
SPEED, COAST, STOP_S = 12.0, 3.0, .45   # tiles/s run, tiles coasted (21 Dec stills), s of travel per tile/s after a decision (holds.Go.STOP)
EYE_REACH = 16     # view.REACH: tiles ahead the water judgement reads
RAISE = SPEED * STOP_S + COAST + EYE_REACH     # 24.4 tiles: an expectation is raised while the senses can still act on it at full run
VIEW_X, VIEW_Y = 60, 34                        # half the picture in tiles: 120 tiles across (units.TILE), 819/12.13 = 67.5 down
LEVEL = 3.0        # tiles: a place is at my level within my body's height (3 tiles, minimap.ME_DY) plus both uncertainties
FALL_MIN = 6.0     # tiles: a fall deeper than this is a place (view.DROP_MAX / scene.step_ahead: a pit deeper than 6 is not walked into)
WIDEN = 2.0        # "not found where expected": the uncertainty doubled (a guess; each miss grows it; nothing is deleted)
ASSOC = 15.0       # tiles: a place does not move: a finding further than this from a remembered one is ANOTHER place, however unsure I am.
                   # 23 Dec quiz: "pit at spawn +2" had been widened to ±266 by five "not found" in a minute (each doubling put me back in its
                   # range), then a fall 279 tiles east "matched" it and moved it there; the next day I walked into the pit at spawn, and
                   # nothing remembered it. 15 = the largest uncertainty I wrote by hand (the notes' shafts, ±15).
SURE_U = 6.0       # tiles (both uncertainties together) within which a remembered hole is acted on (jumped, stopped before), not only looked for
FALL_FREE = 25.0   # tiles a fall does no harm (knowledge/travel.json fall_free): a hole this deep or more is a danger, a felt step down is not
SAVE_EVERY = 5.0   # s between two saves of the pose during a run (a crash loses at most this much)


def _path(world, root=None, ext=".jsonl"): return os.path.join(root or ROOT, world + ext)
def _now(): return time.strftime("%Y-%m-%d %H:%M:%S")


# ---------------------------------------------------------------- the world now
def current(root=None):
    try: return json.load(open(os.path.join(root or ROOT, "current.json"), encoding="utf-8")).get("world")
    except Exception: return None


def set_current(world, root=None):
    os.makedirs(root or ROOT, exist_ok=True)
    json.dump({"world": world, "t": _now()}, open(os.path.join(root or ROOT, "current.json"), "w", encoding="utf-8"))


# ---------------------------------------------------------------- pose
class Pose:
    """x, y tiles from spawn; ux, uy their uncertainty: u0 at the anchor plus DRIFT per tile travelled since."""
    def __init__(self, x=0.0, y=0.0, u0x=SPAWN_U, u0y=SPAWN_U, anchor="spawn", moved=0.0, moved_y=0.0, t=None):
        self.x, self.y, self.u0x, self.u0y, self.anchor, self.moved, self.moved_y, self.t = float(x), float(y), float(u0x), float(u0y), anchor, float(moved), float(moved_y), t or _now()
    ux = property(lambda s: s.u0x + DRIFT * s.moved)
    uy = property(lambda s: s.u0y + DRIFT_Y * s.moved_y)
    def anchor_at(self, x, y, u, why, uy=None):
        self.x, self.y, self.u0x, self.u0y, self.moved, self.moved_y, self.anchor, self.t = float(x), float(y), float(u), float(u if uy is None else uy), 0.0, 0.0, why, _now()
    def d(self): return dict(x=round(self.x, 2), y=round(self.y, 2), u0x=round(self.u0x, 2), u0y=round(self.u0y, 2), anchor=self.anchor, moved=round(self.moved, 2), moved_y=round(self.moved_y, 2), t=self.t)
    def line(self): return f"{self.x:+.0f}±{self.ux:.0f} E, {self.y:.0f}±{self.uy:.0f} down (anchor: {self.anchor}; {self.moved:.0f} tiles since)"


def load_pose(world, root=None):
    try:
        d = json.load(open(_path(world, root, ".pose.json"), encoding="utf-8"))
        return Pose(**{k: d[k] for k in ("x", "y", "u0x", "u0y", "anchor", "moved", "moved_y", "t") if k in d})
    except Exception: return None


def save_pose(world, pose, root=None):
    os.makedirs(root or ROOT, exist_ok=True); p = _path(world, root, ".pose.json")
    json.dump(dict(pose.d(), saved=_now()), open(p + ".tmp", "w", encoding="utf-8")); os.replace(p + ".tmp", p)


# ---------------------------------------------------------------- ledger
def read(world, root=None):
    """-> {id: merged place}. Later lines add to and overwrite earlier ones; state defaults to 'there'."""
    out = {}
    try:
        for line in open(_path(world, root), encoding="utf-8"):
            try: r = json.loads(line)
            except ValueError: continue
            if "id" not in r: continue
            # lines written before 23 Dec: a "not found" that names no ground seen there proves nothing, and a finding far off moved a
            # place that never moved (ASSOC): read as what they were, an empty line and another place. The file is not rewritten.
            was = out.get(r["id"])
            if was is not None and r.get("state") == MISSED and not r.get("ground"): continue
            if was is not None and "x0" in r and not same_place(was, r["x0"], r["x1"], r.get("what"), r.get("how")):
                kind = was.get("looks") or was["kind"]; what = str(r.get("what") or "").split("; ")[-1]
                r = dict(r, id=f"{kind} {round((r['x0'] + r['x1']) / 2):+d},{round(float(r.get('y', was['y'])))}", kind=kind, looks=was.get("looks"), y=r.get("y", was["y"]), what=what)
            out[r["id"]] = dict(out.get(r["id"], {"first": r.get("t"), "state": "there"}), **r)
    except OSError: pass
    for p in out.values(): p["x0"], p["x1"] = min(p["x0"], p["x1"]), max(p["x0"], p["x1"])
    return out


MISSED = "not found where expected"


def depth(p):
    """How deep a remembered hole is by its own words ("79 tiles down", "10 tiles deep", "a free fall of 59 tiles", "fall 6 tiles": the first
    number of tiles; a place may carry it as `deep`), or None."""
    if p.get("deep") is not None: return float(p["deep"])
    m = re.search(r"(\d+)\+? tiles|fall (\d+)", str(p.get("what") or "")); return float(m.group(1) or m.group(2)) if m else None


def same_place(p, x0, x1, what=None, how=None):
    """May a finding at x0..x1 be the remembered place p? The ground between them is at most ASSOC wide; and a fall felt to its floor that
    was under half as deep as the hole I remember is not that hole (a step down a slope beside a 79-tile shaft)."""
    a, b = sorted((float(x0), float(x1)))
    if max(a - p["x1"], p["x0"] - b) > ASSOC: return False
    m = re.findall(r"fall (\d+) tiles(?! at least)", str(what or "")); d = depth(p)
    return not (m and d and str(how or "").startswith("felt") and p.get("looks") == "drop" and float(m[-1]) < d / 2)


def write(world, rec, root=None):
    os.makedirs(root or ROOT, exist_ok=True)
    rec = dict(t=_now(), **{k: v for k, v in rec.items() if v is not None and k != "first"})
    with open(_path(world, root), "a", encoding="utf-8") as f: f.write(json.dumps(rec) + "\n")
    return rec


def add(world, kind, x0, x1, y, what="", how="told", u=10.0, looks=None, root=None, id=None, **kw):
    x0, x1 = float(min(x0, x1)), float(max(x0, x1))
    pid = id or f"{kind} {round((x0 + x1) / 2):+d},{round(float(y))}"
    return write(world, dict(id=pid, kind=kind, x0=round(x0, 1), x1=round(x1, 1), y=round(float(y), 1), what=what, how=how, u=round(float(u), 1), looks=looks, state="there", **kw), root)


def fuse(e1, v1, e2, v2):
    """Two estimates with variances -> (estimate, variance) weighed by 1/variance."""
    w1, w2 = 1.0 / max(v1, 1e-6), 1.0 / max(v2, 1e-6)
    return (e1 * w1 + e2 * w2) / (w1 + w2), 1.0 / (w1 + w2)


# ---------------------------------------------------------------- queries (all relative to a pose; nothing here is a rule)
def _side(way): return 1 if way == "east" else -1


def rel(pose, p, way):
    """(near, far, u): tiles from me to the place's near and far edge going `way` (negative = behind), and u = both uncertainties."""
    s = _side(way); a, b = (p["x0"] - pose.x) * s, (p["x1"] - pose.x) * s
    return min(a, b), max(a, b), pose.ux + float(p.get("u", 0))


def at_level(pose, p): return abs(float(p["y"]) - pose.y) <= LEVEL + pose.uy + float(p.get("u", 0))


def ahead(pose, way, n, places):
    """Known places within n tiles `way` at my level, nearest first: dict(place, lo, hi, far) (lo/hi: the near edge's range)."""
    out = []
    for p in places.values():
        if not at_level(pose, p): continue
        near, far, u = rel(pose, p, way)
        if far + u < 0 or near - u > n: continue
        out.append(dict(place=p, lo=near - u, hi=near + u, far=far + u))
    return sorted(out, key=lambda r: r["lo"])


def here(pose, places):
    return [p for p in places.values() if at_level(pose, p) and rel(pose, p, "east")[0] - rel(pose, p, "east")[2] <= 0 <= rel(pose, p, "east")[1] + rel(pose, p, "east")[2]]


def _name(p): return p["kind"] + (" (NOT FOUND where expected)" if p.get("state") not in (None, "there") else "")


def _how(p): return str(p.get("how", "?")).split(" (")[0]


def expect(pose, places, reach=VIEW_X):
    """What should be in the picture now, and where: [dict(id, kind, looks, dx=(lo, hi) of its near..far span, dy=(lo, hi), how)].
    For a reader that confirms in a small region instead of scanning. Data only."""
    out = []
    for p in places.values():
        u = pose.ux + float(p.get("u", 0)); uy = pose.uy + float(p.get("u", 0))
        dx0, dx1, dy = p["x0"] - pose.x, p["x1"] - pose.x, float(p["y"]) - pose.y
        if dx1 + u < -reach or dx0 - u > reach or abs(dy) - uy > VIEW_Y: continue
        out.append(dict(id=p["id"], kind=p["kind"], looks=p.get("looks"), dx=(round(dx0 - u, 1), round(dx1 + u, 1)), dy=(round(dy - uy, 1), round(dy + uy, 1)), how=p.get("how")))
    return sorted(out, key=lambda r: min(abs(r["dx"][0]), abs(r["dx"][1])))


def lean(pose, places, goal_way=None, n=400):
    """What is remembered each way and how sure: {way: [(kind, lo, hi, how, state, what)]} and a text. No rule forbids a way;
    nothing remembered = unknown, not clear."""
    out, txt = {}, []
    for way in ("east", "west"):
        out[way] = [(r["place"]["kind"], round(r["lo"]), round(r["hi"]), _how(r["place"]), r["place"].get("state", "there"), r["place"].get("what", ""))
                    for r in ahead(pose, way, n, places) if r["far"] >= 0]
        items = "; ".join(f"{k} {max(0, lo)}-{hi} ({h}{'' if st == 'there' else ', ' + st}{': ' + w[:40] if w else ''})" for k, lo, hi, h, st, w in out[way][:4])
        txt.append(f"{way}{' (the goal way)' if way == goal_way else ''}: " + (items or f"nothing remembered within {n} (unknown, not clear)"))
    return out, " | ".join(txt)


def summary(pose, places, world="", n=300):
    if pose is None: return f"places ({world}): no pose (places.py anchor {world or 'WORLD'} spawn after a rejoin); memory not used"
    h = [p["kind"] for p in here(pose, places)]
    _, t = lean(pose, places, n=n)
    return f"places ({world}): me {pose.line()}" + (f"; HERE: {', '.join(h)}" if h else "") + f"; {t}"


def line(root=None):
    w = current(root)
    if not w: return "places: no world set (places.py world NAME): memory not used"
    return summary(load_pose(w, root), read(w, root), w)


# ---------------------------------------------------------------- the senses write; the loop keeps the pose (Loop.places)
class Tracker:
    """Attached to a loop.Loop as L.places: tick() moves the pose by the body's x() / y(), writes what the senses felt (wet, a fall),
    raises and resolves expectations; on_event() takes the loop's own events (dead -> a place and the respawn anchor; a roof placed
    -> my shelter); reading() is the loop reading "known" (orders["until"]: known.ahead); Go asks expected() and calls saw()."""

    def __init__(self, world, root=None, pose=None):
        self.world, self.root = world, root
        self.pose = pose or load_pose(world, root) or Pose()
        self.places = read(world, root)
        self.bx = self.by = None; self.dead = False; self.way = None; self.v = 0.0; self.t_last = None; self.t_save = None
        self.active, self.ended = {}, []                  # expectations: id -> dict; resolved ones (for the walk's report)
        self.judged = set()                               # not found where expected in this run: said once (its wider range is not raised again at my feet)
        self.was_wet = None; self.fall0 = None; self.stand = None
        # 22 Dec afternoon (design 10.2, rule 12): the last place a look called safe, the target of the holding state `back` (holds.Hold).
        # Kept in the ledger as kind "safe" (no looks: no sense confirms it); the newest one is the one. Memory: a hint, re-checked there.
        sp = sorted((p for p in self.places.values() if p.get("kind") == "safe" and p.get("state", "there") == "there"), key=lambda p: str(p.get("t", "")))
        self.safe = dict(x=(sp[-1]["x0"] + sp[-1]["x1"]) / 2, y=float(sp[-1]["y"]), why=sp[-1].get("what", ""), u=float(sp[-1].get("u", 0))) if sp else None

    # -- writing
    def _emit(self, L, event, **kw):
        try: return L._emit(event, **kw)
        except Exception: return None

    def match(self, looks, x0, x1, y, u, what=None, how=None):
        """An existing place a new finding is the same as: same looks, x ranges overlapping within both uncertainties, same level."""
        for p in self.places.values():
            if looks and p.get("looks") != looks: continue
            k = float(p.get("u", 0)) + u
            if same_place(p, x0, x1, what, how) and p["x0"] - k <= x1 and x0 <= p["x1"] + k and abs(float(p["y"]) - y) <= LEVEL + k: return p
        return None

    def note(self, L, kind, x0, x1, y, what, how, u, looks=None):
        p = self.match(looks, min(x0, x1), max(x0, x1), y, u, what, how) if looks else None
        if p:
            e, v = fuse((p["x0"] + p["x1"]) / 2, float(p["u"]) ** 2, (x0 + x1) / 2, u * u); sh = e - (p["x0"] + p["x1"]) / 2
            r = write(self.world, dict(id=p["id"], x0=round(min(p["x0"] + sh, x0, x1), 1), x1=round(max(p["x1"] + sh, x0, x1), 1), u=round(math.sqrt(v), 1),
                                       state="there", what=(p.get("what", "") + "; " + what)[-300:] if what and what not in p.get("what", "") else None, how=how), self.root)
        else: r = add(self.world, kind, x0, x1, y, what, how, u, looks, self.root)
        self.places = read(self.world, self.root)
        self._emit(L, "place written", unit=r["id"], seen=f"{kind} {r.get('x0', x0):+.0f}..{r.get('x1', x1):+.0f}, {y:.0f} down ±{r['u']}: {what} ({how})")
        return self.places[r["id"]]

    def saw(self, L, looks, way, d, wide=None, how="seen", kind=None):
        """A sense saw `looks` d tiles `way` (its near edge), `wide` tiles across if read. The place is corrected (or written new) and my
        pose re-anchored: the two estimates of that edge (mine + d, the ledger's) weighed by their uncertainties."""
        s = _side(way); e1 = self.pose.x + s * float(d); v1 = self.pose.ux ** 2 + SEEN_U ** 2
        p = next((self.places[i] for i, a in self.active.items() if a["looks"] == looks and a["way"] == way and i in self.places
                  and rel(self.pose, self.places[i], way)[0] - rel(self.pose, self.places[i], way)[2] - SEEN_U <= d <= rel(self.pose, self.places[i], way)[0] + rel(self.pose, self.places[i], way)[2] + SEEN_U), None)
        p = p or self.match(looks, e1 - SEEN_U, e1 + SEEN_U + (wide or 0) * (1 if s > 0 else 0), self.pose.y, math.sqrt(v1))
        far = None if wide is None else e1 + s * float(wide)
        if p is None:
            return self.note(L, kind or looks, e1, e1 if far is None else far, self.pose.y, f"{wide:.0f} wide" if wide else "", how, math.sqrt(v1), looks)
        xe = p["x0"] if s > 0 else p["x1"]; e, v = fuse(e1, v1, xe, float(p["u"]) ** 2); sh = e - xe
        x0, x1 = p["x0"] + sh, p["x1"] + sh
        if far is not None: x0, x1 = (e, e + float(wide)) if s > 0 else (e - float(wide), e)
        r = write(self.world, dict(id=p["id"], x0=round(x0, 1), x1=round(x1, 1), u=round(math.sqrt(v), 1), state="there", how=how), self.root)
        moved = e - e1
        self.pose.x += moved; self.pose.anchor_at(self.pose.x, self.pose.y, math.sqrt(v + SEEN_U ** 2), f"re-anchored on {p['kind']} seen {d:.0f} tiles {way} ({how})", uy=self.pose.uy)
        self.places = read(self.world, self.root)
        if p["id"] in self.active: self.active[p["id"]]["confirmed"] = how
        self._emit(L, "place seen", unit=p["id"], seen=f"{p['kind']} edge at {e:+.0f} ±{math.sqrt(v):.1f} (ledger said {xe:+.0f} ±{p['u']}); my pose moved {moved:+.1f}: {self.pose.line()}")
        save_pose(self.world, self.pose, self.root)
        return self.places[p["id"]]

    def expected(self, L, looks, way, d):
        """An active expectation of `looks` `way` whose range holds d (tiles to what a sense saw), or None. ONE witness there is enough."""
        for i, a in self.active.items():
            p = self.places.get(i)
            if not p or a["looks"] != looks or a["way"] != way or a.get("confirmed"): continue
            near, far, u = rel(self.pose, p, way)
            if near - u - SEEN_U <= d <= near + u + SEEN_U: return dict(a, place=p, say=f"{p['kind']} expected {max(0, near - u):.0f}-{near + u:.0f} tiles {way} ({_how(p)})")
        return None

    def holes(self, way, within=RAISE):
        """Remembered holes `way`, nearest first, for a walk whose eyes do not see the ground there (holds.Go): dict(id, kind, near, far
        (tiles from me to its edges), u (both uncertainties together, as two independent errors), deep, wide). A fall I felt and that did
        no harm is a step in the ground, not a hole: left out. Memory only: the walk asks its eyes first."""
        out = []
        for p in self.places.values():
            if p.get("looks") != "drop" or not at_level(self.pose, p): continue
            d = depth(p)
            if str(p.get("how", "")).startswith("felt") and (d is None or d < FALL_FREE): continue
            near, far, _ = rel(self.pose, p, way); u = math.hypot(self.pose.ux, float(p.get("u", 0)))
            if far + u < 1 or near - u > within: continue
            out.append(dict(id=p["id"], kind=p["kind"], near=near, far=far, u=u, deep=d, wide=far - near, how=_how(p)))
        return sorted(out, key=lambda h: h["near"] - h["u"])

    def mark_safe(self, L, why):
        """A look called where I stand safe: written (kind "safe", id by its rounded place) and kept as the newest safe place."""
        r = add(self.world, "safe", self.pose.x, self.pose.x, self.pose.y, why, "a look (marked by me)", self.pose.ux, None, self.root)
        self.places = read(self.world, self.root)
        self.safe = dict(x=self.pose.x, y=self.pose.y, why=why, u=self.pose.ux)
        self._emit(L, "place written", unit=r["id"], seen=f"safe {self.pose.x:+.0f}, {self.pose.y:.0f} down ±{self.pose.ux:.0f}: {why}")
        return self.safe

    # -- each tick
    def tick(self, L, now):
        b = L.body
        try: x = float(b.x())
        except Exception: return
        try: y = float(b.y())
        except Exception: y = None
        if self.dead or self.bx is None: self.bx, self.by, self.t_last = x, y, now; return
        dx = (x - self.bx) / TILE; dy = 0.0 if (y is None or self.by is None) else y - self.by
        dt = max(1e-3, now - (self.t_last or now)); self.bx, self.by, self.t_last = x, y, now
        self.pose.x += dx; self.pose.y += dy; self.pose.moved += abs(dx); self.pose.moved_y += abs(dy)
        self.v = .5 * self.v + .5 * abs(dx) / dt
        if abs(dx) > .05: self.way = "east" if dx > 0 else "west"
        try: self._wet(L); self._fall(L)
        except Exception as e: self._emit(L, "places error", why=f"{type(e).__name__}: {str(e)[:80]}")
        try: self._expect(L)
        except Exception as e: self._emit(L, "places error", why=f"{type(e).__name__}: {str(e)[:80]}")
        if self.t_save is None or now - self.t_save >= SAVE_EVERY: self.t_save = now; save_pose(self.world, self.pose, self.root)

    def _task_way(self, L):
        k = getattr(L, "task", None)
        w = getattr(getattr(L, "T", {}).get(k["name"]), "way", None) if k else None
        return w if w in ("east", "west") else None

    def _wet(self, L):
        try: r = L.body.reading("water")
        except Exception: return
        if not getattr(r, "known", False) or not isinstance(r.value, dict): return
        wet = bool(r.value.get("under"))
        if wet and self.was_wet is False:
            way = self._task_way(L) or self.way or "?"
            self.note(L, "water", self.pose.x, self.pose.x, self.pose.y, f"walked into it going {way}; width not seen", "felt (the breath meter)", self.pose.ux + FELT_U, "water")
            for i, a in self.active.items():
                if a["looks"] == "water" and not a.get("confirmed"): a["confirmed"] = "felt (wet)"
        self.was_wet = wet

    def _fall(self, L):
        falling = getattr(L, "fall_s", 0.0) >= getattr(L, "FALL_S", 1e9)
        if not falling and getattr(L, "vy", 0.0) <= getattr(L, "FALL", 8.0): self.stand = (self.pose.x, self.pose.y)
        if falling and self.fall0 is None: self.fall0 = self.stand or (self.pose.x, self.pose.y)
        if not falling and self.fall0 is not None and getattr(L, "fall_s", 0.0) == 0.0: self._fell(L, done=True)

    def _fell(self, L, done):
        (x, y), self.fall0 = self.fall0, None
        depth = self.pose.y - y
        if depth >= FALL_MIN:
            self.note(L, "drop", x - 1, x + 1, y, f"fall {depth:.0f} tiles" + ("" if done else " at least (still falling at the run's end)"), "felt (the loop's fall reading)", self.pose.ux + FELT_U, "drop")
            for a in self.active.values():
                if a["looks"] == "drop" and not a.get("confirmed"): a["confirmed"] = "felt (a fall)"

    def _sees(self, L, way, d):
        """Could the senses see d tiles `way` in the newest view? (sight's lit floor, the minimap's seen tiles, the view's codes)."""
        f = getattr(L.body, "view", None)
        try: v = f() if f else None
        except Exception: v = None
        if not v: return False
        k = "E" if way == "east" else "W"
        gone = (float(L.body.x()) - float(v.get("x", L.body.x()))) * _side(way) / TILE; dd = max(1.0, d + gone)
        fl = (v.get("floor") or {}).get(k)
        if isinstance(fl, (int, float)) and fl > 0 and fl >= dd: return True
        mm = (v.get("mm") or {}).get(k)
        if mm and 1 <= int(dd) <= len(mm) and mm[int(dd) - 1] not in ("dark", "icon"): return True
        codes = v.get(k) or []; i = int(round(dd)) - 2                     # view.FIRST: the first column ahead is dx 2
        return 0 <= i < len(codes) and codes[i] != "dark"

    def _floor_there(self, L, a, p):
        """A hole is "not found" only on evidence of GROUND where it should be: every column it may take up (its width, my pose's and its own
        uncertainty) read as level lit ground by the view on this pass. Running past, or over it in a jump, is no evidence (22 Dec, the pit
        at spawn: leapt over, and marked "not found" five times)."""
        f = getattr(L.body, "view", None)
        try: v = f() if f else None
        except Exception: v = None
        if v:
            s = _side(a["way"]); gone = (float(L.body.x()) - float(v.get("x", L.body.x()))) / TILE
            for i, c in enumerate(v.get("E" if s > 0 else "W") or ()):
                if isinstance(c, int) and abs(c) < FALL_MIN: a.setdefault("floor", set()).add(int(round(self.pose.x - gone + s * (i + 2))))
        u = min(math.hypot(self.pose.ux, float(p.get("u", 0))), ASSOC); need = range(int(math.floor(p["x0"] - u)), int(math.ceil(p["x1"] + u)) + 1)
        a["looked"] = len(need) if sum(c in a.get("floor", ()) for c in need) >= .9 * len(need) else 0

    def _expect(self, L):
        way = self._task_way(L)
        if way:
            for r in ahead(self.pose, way, RAISE, self.places):
                p = r["place"]
                if not p.get("looks") or p["id"] in self.active or p["id"] in self.judged or r["far"] < 0: continue
                a = dict(id=p["id"], way=way, looks=p["looks"], looked=0, confirmed=None, kind=p["kind"])
                self.active[p["id"]] = a
                self._emit(L, "expect", unit=p["id"], seen=f"{p['kind']} about {max(0, r['lo']):.0f}-{r['hi']:.0f} tiles {way}, {p.get('how')}"
                           + (f": {p['what']}" if p.get("what") else "") + f" (my pose ±{self.pose.ux:.0f}, the place ±{p.get('u')}): looking for it, one witness there is enough")
        for i, a in list(self.active.items()):
            p = self.places.get(i)
            if p is None: self.active.pop(i); continue
            near, far, u = rel(self.pose, p, a["way"])
            if not a.get("confirmed") and near + u >= 0 and self._task_way(L) == a["way"]:
                if a["looks"] == "drop": self._floor_there(L, a, p)
                elif self._sees(L, a["way"], max(0.0, near)): a["looked"] += 1
            if far + u >= 0: continue                                        # not passed yet
            self.active.pop(i); self.ended.append(a)
            if a.get("confirmed"): continue
            if a["looked"]:
                nu = round(min(float(p.get("u", 0)) * WIDEN + self.pose.ux, max(ASSOC, float(p.get("u", 0)))), 1)
                write(self.world, dict(id=i, state=MISSED, u=nu, how=p.get("how"), ground=a["looked"]), self.root); self.places = read(self.world, self.root)
                self.judged.add(i)
                a["result"] = f"{p['kind']}: NOT FOUND where expected (seen there {a['looked']} times): kept, ±{nu}"
                self._emit(L, "expect missed", unit=i, seen=a["result"])
            else:
                a["result"] = f"{p['kind']}: UNKNOWN, passed its range without being able to see there (dark, or no view): nothing concluded"
                self._emit(L, "expect unknown", unit=i, seen=a["result"])

    def report(self, way=None):
        """One clause for a walk's outcome: what was expected this way and what came of it."""
        out = []
        for a in list(self.active.values()) + self.ended[-4:]:
            if way and a["way"] != way: continue
            out.append(a.get("result") or (f"{a['kind']}: confirmed ({a['confirmed']})" if a.get("confirmed") else
                                           f"{a['kind']}: expected, not seen yet" + ("" if a["looked"] else " (could not see there yet: unknown)")))
        return ("; remembered: " + "; ".join(out)) if out else ""

    # -- the loop's readings and events
    def reading(self, L, now):
        """known.ahead: a remembered hazard (a place with looks) at my level whose near edge may lie within my stopping distance
        (STOP_S x my speed + COAST) plus both uncertainties, the way I move. None when I am not moving a known way."""
        way = self._task_way(L) or (self.way if self.v > .5 else None)
        if not way: return dict(ahead=None, here=[p["kind"] for p in here(self.pose, self.places)])
        stop = STOP_S * self.v + COAST
        hz = [r for r in ahead(self.pose, way, stop, self.places) if r["place"].get("looks") and r["lo"] <= stop]
        return dict(ahead=bool(hz), nearest=hz[0]["place"]["kind"] if hz else None, here=[p["kind"] for p in here(self.pose, self.places)])

    def on_event(self, L, e):
        ev = e.get("event")
        if ev == "dead" and not self.dead:
            self.note(L, "death", self.pose.x, self.pose.x, self.pose.y, e.get("why") or "cause not read by the loop", "felt (the loop's dead)", self.pose.ux, None)
            self.pose.anchor_at(0.0, 0.0, SPAWN_U, f"respawn after death at {_now()}"); self.dead = True
            save_pose(self.world, self.pose, self.root)
        elif ev == "done" and e.get("unit") == "place" and (e.get("target") or {}).get("at") == "roof":
            self.note(L, "my shelter (roofed)", self.pose.x - 1, self.pose.x + 1, self.pose.y, "a roof placed over me", "felt (place done)", self.pose.ux, None)

    def close(self, L=None):
        if self.fall0 is not None and L is not None: self._fell(L, done=False)
        save_pose(self.world, self.pose, self.root)


class RunMarks:
    """22 Dec afternoon (design 10.2, rule 12; the swarm of 200 day walks: `back` refused in 118 of 200 because "the run's start" was the
    only safe place, 86-190 tiles behind). While a movement task runs, the BODY marks safe places from its own readings as it goes:
    a pose where, for STRETCH seconds running, every tick read on ground (not falling), dry (wet False by the minimap, not under by the
    breath meter), not hit, life not falling, and lit enough for the dark guard. The mark is the pose in the MIDDLE of that stretch
    (good readings on both sides of it), and a new one only SPACING tiles from the last. Data of ONE run: held by the loop, dropped
    when the sheet changes (the sheet is the goal's: gone with the goal); never written to the ledger (Tracker.mark_safe is the look's).
    Also measures the body's run speed (tiles/s over 1 s windows of good ticks while moving), for the holding state's budget."""
    # Chosen 22 Dec afternoon on the swarm's tuning seeds 0-199 (rehearse.py swarm, all else fixed), endings of 200 and the hold's walk:
    #   STRETCH .5 / SPACING 4: 1 held UNSAFE (by the simulator's truth), 8 frozen, walk median 6.6 tiles
    #   STRETCH 1  / SPACING 4: 0 unsafe, 8 frozen, median 7.4, p90 13.3      <- kept
    #   STRETCH 2  / SPACING 4: 0 unsafe, 15 frozen, median 10.1 (fewer marks: the nearest is further, more holds fail)
    #   STRETCH 1  / SPACING 2: as 1/4 (median 6.6);  SPACING 8: as 1/4 but p90 16.5 tiles
    # So 1 s (12 tiles of run at the measured speed) is the shortest stretch with no unsafe hold; spacing does not change an ending
    # between 2 and 8, and 4 (two body widths) keeps the walk back short with half the marks of 2. Simulator only: not seen live.
    STRETCH = 1.0      # s of good reads running
    SPACING = 4.0      # tiles between two body marks
    DARK, LIT = .5, .10    # the dark guard's cut (gamepad.DARK_SHARE, LIT_SHARE): blind when dark >= .5 and light on me < .10
    WIN = 1.0          # s: the window over which a run speed is measured
    MOVING = 2.0       # tiles/s: a window slower than this is standing, not a run speed
    GROUND_V = .5      # tiles/s up or down (the loop's vy from the body's y()): more is a jump, a step or a fall, not standing on ground.
                       # The swarm's first try took "not falling" (fall_s 0: under 8 tiles/s down) as ground: 24 of 200 holds ended in
                       # the air over a lake bank or a step (the simulator's truth). Asking it of EVERY tick of the stretch left almost no
                       # marks on the hills (a one-tile step each few tiles): so the stretch only must not fall, and the MARKED pose and
                       # the ticks either side of it must have y still

    def __init__(self):
        self.marks, self.buf, self.speeds, self.trail = [], [], [], []

    def good(self, L, now):
        """-> (good, why not) for this tick from the loop's own readings. Unknown is not good."""
        import holds
        if getattr(L, "fall_s", 0.0) > 0.0: return False, "falling"
        w = holds.wet_now(L)[0]
        if w is not False: return False, "wet" if w else "wet unknown"
        if holds.water_now(L)[0] is True: return False, "under water"
        if getattr(L, "last_hit_t", None) is not None and now - L.last_hit_t <= self.STRETCH: return False, "hit"
        try: d, l = L.body.light()
        except Exception: return False, "light unknown"
        if d >= self.DARK and l < self.LIT: return False, "dark"
        if L.life is None: return False, "life unknown"
        return True, ""

    def tick(self, L, now, moving_task):
        try: x = float(L.body.x())
        except Exception: self.buf = []; return
        ok = moving_task and self.good(L, now)[0]
        if ok and self.buf and L.life < self.buf[-1][2]: ok = False                      # life fell this tick
        if not ok: self.buf, self.trail = [], []; return
        self.buf.append((now, x, L.life, abs(getattr(L, "vy", 0.0)) <= self.GROUND_V)); self.trail.append((now, x))
        while len(self.trail) > 1 and now - self.trail[1][0] >= self.WIN: self.trail.pop(0)
        if now - self.trail[0][0] >= self.WIN - 1e-6:
            v = abs(x - self.trail[0][1]) / TILE / (now - self.trail[0][0])
            if v >= self.MOVING: self.speeds = (self.speeds + [v])[-300:]
        while len(self.buf) > 1 and now - self.buf[1][0] >= self.STRETCH: self.buf.pop(0)
        if now - self.buf[0][0] < self.STRETCH - 1e-6: return
        mid = now - self.STRETCH / 2
        still = [i for i in range(1, len(self.buf) - 1) if all(self.buf[j][3] for j in (i - 1, i, i + 1))
                 and abs(self.buf[i][0] - mid) <= self.STRETCH / 6]                  # y still there and either side, in the middle third
        if not still: return
        t, bx = self.buf[min(still, key=lambda i: abs(self.buf[i][0] - mid))][:2]
        last = next((m for m in reversed(self.marks) if m["by"] == "body"), None)
        if last is None or abs(bx - last["bx"]) / TILE >= self.SPACING:
            self.marks.append(dict(bx=bx, t=t, by="body", why=f"the body's own reads: {self.STRETCH:g} s on dry, lit ground, no hit, life steady"))

    def add(self, bx, why, by="look"):
        if bx is not None: self.marks.append(dict(bx=float(bx), t=None, by=by, why=why))

    def speed(self):
        """The body's run speed measured in this run (median of the running windows), or None before one was measured."""
        if len(self.speeds) < 3: return None
        s = sorted(self.speeds); return s[len(s) // 2]

    def nearest(self, x, way=None):
        """The nearest mark behind me (opposite `way`, the way I was going), else the nearest of any. -> (mark, tiles east to it) or None."""
        if not self.marks: return None
        side = 1 if way == "east" else -1 if way == "west" else 0
        c = [(m, (m["bx"] - x) / TILE) for m in self.marks]
        behind = [p for p in c if side and p[1] * side <= 0]
        m = min(behind or c, key=lambda p: abs(p[1])); return m


def attach(world=None, root=None):
    """The tracker for the world I am in, or None (no world set, or no pose: then nothing changes anywhere)."""
    w = world or current(root)
    if not w: return None
    pose = load_pose(w, root)
    return Tracker(w, root, pose) if pose else None


# ---------------------------------------------------------------- CLI
def main(argv=None, say=print):
    a = argparse.ArgumentParser(prog="places.py"); sub = a.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("world"); s.add_argument("world")
    s = sub.add_parser("anchor"); s.add_argument("world"); s.add_argument("x"); s.add_argument("y", nargs="?", default="0"); s.add_argument("--u", type=float); s.add_argument("--why", default="told by me")
    s = sub.add_parser("add"); s.add_argument("world"); s.add_argument("kind"); s.add_argument("x0", type=float); s.add_argument("x1", type=float); s.add_argument("y", type=float); s.add_argument("what", nargs="?", default="")
    s.add_argument("--how", default="told"); s.add_argument("--u", type=float, default=10.0); s.add_argument("--looks", choices=["water", "drop"])
    for c in ("list", "pose", "lean"): s = sub.add_parser(c); s.add_argument("world")
    s = sub.add_parser("near"); s.add_argument("world"); s.add_argument("x", type=float); s.add_argument("--n", type=float, default=60.0)
    a.add_argument("--root")
    o = a.parse_args(argv); root = o.root
    if o.cmd == "world": set_current(o.world, root); say(f"current world: {o.world}"); return
    if o.cmd == "anchor":
        p = load_pose(o.world, root) or Pose()
        if o.x == "spawn": p.anchor_at(0, 0, o.u or SPAWN_U, "spawn: " + o.why)
        else: p.anchor_at(float(o.x), float(o.y), o.u if o.u is not None else 10.0, o.why)
        save_pose(o.world, p, root); say("pose: " + p.line()); return
    if o.cmd == "add":
        r = add(o.world, o.kind, o.x0, o.x1, o.y, o.what, o.how, o.u, o.looks, root); say(json.dumps(r)); return
    P = read(o.world, root); pose = load_pose(o.world, root)
    if o.cmd == "list":
        for p in sorted(P.values(), key=lambda p: p["x0"]):
            say(f"{p['x0']:+7.0f}..{p['x1']:+5.0f}  y {p['y']:4.0f}  ±{p['u']:<4}  {p['kind']:24s} {p.get('state', 'there'):26s} {p.get('how', '')}: {p.get('what', '')}"[:220])
        say(f"{len(P)} places; pose: {pose.line() if pose else 'none'}"); return
    if o.cmd == "pose": say("pose: " + (pose.line() if pose else "none (places.py anchor WORLD spawn)")); return
    if o.cmd == "lean": say(lean(pose or Pose(), P)[1]); return
    if o.cmd == "near":
        q = Pose(o.x, pose.y if pose else 0.0, pose.ux if pose else 0.0, pose.uy if pose else 0.0)
        for way in ("east", "west"):
            for r in ahead(q, way, o.n, P):
                if r["far"] >= 0: say(f"{way}: {r['place']['kind']} {max(0, r['lo']):.0f}-{r['hi']:.0f} tiles ({r['place'].get('how')}; {r['place'].get('what', '')})"[:200])
        return


if __name__ == "__main__":
    main()
