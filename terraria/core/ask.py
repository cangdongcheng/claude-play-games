"""core/ask.py   Layer B (spec 9.1, 9.4 step 2): the pointer ask INSIDE the loop. Design 10.1 rule 10: a world sense proposes, the game
confirms; rule 9: what I cause is never a finding. Sends nothing by itself: it only changes the loop's pointer command for a tick or two.

    A = ask.Asker(sources=[f, ...])   L.ask = A (loop.Loop; None = the loop exactly as before)
    A.propose(dx, dy, by, why, key=None, t=None)   a proposal is DATA: a place relative to me (tiles from my feet, east +, UP +, the
                                       pointer channel's "at" count), who proposed it, why, when. Any sense may call it, or be a source:
                                       f(L, now) -> [dict(dx, dy, by, why, key)] polled once a tick; f.confirm(key, name|None) is
                                       called back with the game's answer when f has it (approach.Approach.confirm takes that form)
    A.step(L, now, merged) -> merged   once a tick, after the channels are merged, before body.apply (loop.tick does this)
    A.reading("named" | "enemy", L, now)   the readings by name, for `until` and sheet lines (loop.value_of)

ARBITRATION (numbers: see the constants; the A2 numbers in ask_sim.py chose GAP)
  * at most one ask at a time; at least GAP s from the end of one ask to the start of the next
  * a proposal older than MAX_AGE is dropped; farther than ASK_R is not asked (the name line must fit right of the pointer)
  * nearest-and-newest first: score = distance now (tiles) + SPEED x age (s)
  * a key the game answered "nothing" is not asked again; a NEW key at the same place is (approach.py's rule, 22 Dec late: "a wrong
    'nothing' no longer hides a later creature that walks there"; approach keeps its own place notes through confirm(key, None)).
    A keyless proposal gets the key by@place (world tiles, rounded), so the same sense proposing the same place again is not news.
  * a key answered "unknown" (a line shows, the name is not in the store) may be asked UNKNOWN_AGAIN more times
  * a key already named is not asked again: its new places move the named thing (the game confirmed that track)
  * the PATROL (Patrol below, Asker(patrol=...)) proposes only when no sense's proposal waits: the lowest priority; a sense's
    proposal is not held back by the gap after a patrol ask; a patrol's "nothing" is not remembered (a creature may walk there)

THE ASK BORROWS THE POINTER: tick k the pointer goes on the place (pointer {"at": tile}, nothing pressed), led by my own motion over
SETTLE; at the first tick with SETTLE s since, the line beside the pointer in THAT tick's picture is read (body.name_line(at):
nameline.read live, the world's truth in rehearsal), and the pointer is given back where the hand had it (the hand's own command, or
{"px": the place before the ask}). Refused (said in the trace, once per key in the events) while the hand NEEDS the pointer
(hand_needs); an ask under way yields at once when the hand comes to need it: the hand is never delayed, the ask is lost.

THE READINGS
  named  {named: the newest name within FRESH s | False (asked, nothing named within FRESH) | None (no ask answered yet = unknown),
          name: the last answer "NAME" | "unknown" | "nothing", life, max, dx, dy (now: moved by my own motion and the proposer's new
          places), age, by, recent: [{name, dx, dy, age}] (KEEP s), and one entry per recent name (spaces as _): named.Zombie}.
          "unknown" never fires: named is None after an unknown line until a name or nothing comes.
  enemy  {enemy: True when a named thing the store calls hostile ("yes") is within ENEMY_R tiles and FRESH s | False | None (no answer
          yet), name, dx, dy, dist, age, hostile_unknown: names within ENEMY_R the store does not know}
  The store: knowledge/creatures/hostile.json (names with hostile yes/no/unknown and the source). Knowledge, not code.
"""
import json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
STORE = os.path.normpath(os.path.join(HERE, "..", "knowledge", "creatures", "hostile.json"))
TILE = 1456 / 120                 # reference points a tile (units.TILE; body.x() is in reference points)

GAP = .2          # s from the end of one ask to the next. Chosen on rehearsal seeds 0-199 (ask_sim.py tune, 22 Dec night) among .2 .3 .5 1:
                  # named before 5 tiles .42 .40 .38 .31 (enemy sheet), .53 .51 .50 .41 (hit sheet); wasted share .81-.88 at every gap
                  # (false proposals dominate); asks a minute 27.5 at .2. Rehearsal only: the proposer's measured quality, not seeing
SETTLE = .1       # s the pointer rests before its line is read: one tick at 10 Hz. Live name_sweep read after .12 s (22 Dec); the game
                  # draws the hover line each frame (60 a second). NOT checked live at .1: the first flight must
MAX_AGE = .7      # s: a proposal older than this is dropped (approach sees ~3 pictures a second: a living track is proposed again sooner)
SPEED = 4.0       # tiles a second: a zombie walks about 4 (approach.COMING_S note): a proposal .25 s older counts as 1 tile farther
ASK_R = 25.0      # tiles: the name line is ~29 tiles wide (470 px at 1920, nameline.read) and must fit right of the pointer (60 tiles)
UNKNOWN_AGAIN = 1 # more asks for a key whose line showed with a name not in the store (the reader reads 87 % of known names)
FRESH = 3.0       # s a name (its place) counts for the readings: after that "named" is False until news
KEEP = 10.0       # s a name stays in the recent list
ENEMY_R = 8.0     # tiles: spec 9.2's example sheet ("enemy named by the game within 8 tiles = guard stance")
SAID = 30         # how many trace notes the asker keeps in memory (A.log is for tests and the rehearsal)


def store(path=STORE):
    try: return {k: v for k, v in json.load(open(path, encoding="utf-8")).get("names", {}).items()}
    except Exception: return {}


def hostile(name, st):
    e = st.get(name) if name else None
    return (e or {}).get("hostile", "unknown")


def hand_needs(merged, prev):
    """Why the hand needs the pointer this tick (-> text), or None. merged: this tick's merged commands; prev: the tick before's.
    The pointer is the hand's when it aims: a tile ("at"), a tool far along a way ("far"), a torch put down by the auto-select key
    (look + use), use held with anything that is not a melee weapon (a tool, a block, a torch, a staff, or an item of unknown kind),
    and the tick a swing STARTS (use going down: doing.py takes the swing's side from the pointer then; holds.Guard found that the
    walk key, not the pointer, turns me, but the cheap side of the doubt is kept). A melee swing already held keeps its side
    (memory sword-facing-locked): the pointer may be lent."""
    import doing
    p = (merged or {}).get("pointer") or {}; h = (merged or {}).get("hand") or {}
    if p.get("ask"): p = {}
    if p.get("at") is not None: return "the hand aims at a tile (pointer at)"
    if p.get("far"): return f"a tool aims far {p.get('toward', '')}".rstrip()
    if h.get("look") and h.get("use"): return "a torch placed by the auto-select key"
    if h.get("use"):
        k = doing.kind_of(h.get("item"))
        if k != "melee": return f"use held with '{h.get('item')}' ({k or 'kind unknown'}): it aims by the pointer"
        ph = (prev or {}).get("hand") or {}
        if not (ph.get("use") and ph.get("item") == h.get("item")): return "a swing starts this tick (its side is set as use goes down)"
    return None


class Asker:
    def __init__(self, sources=(), gap=GAP, settle=SETTLE, store_path=STORE, emit_refusals=True, patrol=None):
        self.sources, self.gap, self.settle = list(sources), gap, settle
        self.patrol = patrol      # a Patrol (below): proposes a place only when no sense's proposal waits (the lowest priority)
        self.st = store(store_path)
        self.props = {}           # key -> proposal dict(dx, dy, by, why, key, t, x0, y0)
        self.nothing, self.unknown_n, self.named = set(), {}, {}     # key -> entry (name, life, max, dx, dy, t, x0, y0, by)
        self.cur, self.t_free, self.prev = None, -1e9, None
        self.last = None          # the last answer dict(name, life, max, key, t, ...)
        self.answered = False
        self.log = []             # every ask and answer: dict(t, what, ...): tests and the rehearsal (the live trace has the rows)
        self.refused_keys = set(); self.emit_refusals = emit_refusals
        self.n = dict(asks=0, names=0, nothing=0, unknown=0, yielded=0, refused=0, unread=0)
        self._x = self._y = self._t = None; self.vx = 0.0
        self.saved = None

    # ---- my own place (tiles): body.x() in reference points, body.y() in tiles down; None when the body cannot say
    @staticmethod
    def _me(L):
        try: x = float(L.body.x()) / TILE
        except Exception: x = None
        try: y = float(L.body.y())
        except Exception: y = None
        return x, y

    def _now_place(self, p, L, me=None):
        x, y = me if me is not None else self._me(L)
        dx, dy = p["dx"], p["dy"]
        if x is not None and p.get("x0") is not None: dx -= x - p["x0"]
        if y is not None and p.get("y0") is not None: dy += y - p["y0"]
        return dx, dy

    # ---- proposals
    def propose(self, dx, dy, by, why="", key=None, t=None, L=None, now=None, **extra):
        x, y = self._me(L) if L is not None else (None, None)
        t = now if t is None else t
        if key is None:
            wx = round(dx + (x or 0.0)); wy = round(dy - (y or 0.0)); key = f"{by}@{wx},{wy}"
        p = dict(dx=float(dx), dy=float(dy), by=by, why=why, key=str(key), t=t, x0=x, y0=y, **extra)
        if p["key"] in self.named:                         # the game named this track already: its new place moves the named thing
            e = self.named[p["key"]]; e.update(dx=p["dx"], dy=p["dy"], x0=x, y0=y, t=t)
            return None
        self.props[p["key"]] = p
        return p

    def _confirm(self, p, name):
        for s in self.sources:
            if getattr(s, "by", None) == p.get("by") and hasattr(s, "confirm"):
                try: s.confirm(p["key"], name)
                except Exception: pass

    def _note(self, L, row, event=None, **kw):
        d = dict(t=round(L.clock(), 2), **kw); self.log.append(d)
        if L._row is not None: L._row.setdefault("ask", []).append({k: v for k, v in d.items() if k != "t"})
        if event: L._emit(event, **{k: v for k, v in kw.items() if k in ("unit", "seen", "why")})
        return d

    # ---- one tick
    def step(self, L, now, merged):
        prev, self.prev = self.prev, merged
        me = self._me(L)
        if me[0] is not None and self._x is not None and self._t is not None and now > self._t: self.vx = (me[0] - self._x) / (now - self._t)
        self._x, self._t = me[0], now
        for f in self.sources:
            try:
                for p in f(L, now) or (): self.propose(L=L, now=now, **{"by": getattr(f, "by", "a source"), **p})
            except Exception as e:
                self._note(L, None, what="source failed", why=f"{type(e).__name__}: {str(e)[:80]}")
        for k in [k for k, p in self.props.items() if now - p["t"] > MAX_AGE]: self.props.pop(k)
        need = hand_needs(merged, prev)
        c = self.cur
        if c is not None:
            if need:                                       # the hand needs it now: the ask yields at once, the hand is not delayed
                self.cur = None; self.t_free = now; self.n["yielded"] += 1
                self._note(L, None, what="yielded", key=c["key"], why=need)
                return merged if "pointer" in merged or self.saved is None else dict(merged, pointer={"px": self.saved})
            if now - c["t_move"] < self.settle - 1e-6:
                return dict(merged, pointer={"at": c["at"], "ask": True})
            self.cur = None; self.t_free = now
            try: r = L.body.name_line(c["at"])
            except Exception as e: r = "unread"; err = f"{type(e).__name__}: {str(e)[:80]}"
            self._answer(L, now, c, r, me, err if r == "unread" else None)
            return merged if "pointer" in merged or self.saved is None else dict(merged, pointer={"px": self.saved})
        cands = []
        for p in self.props.values():
            k = p["key"]
            if k in self.nothing or k in self.named or self.unknown_n.get(k, 0) > UNKNOWN_AGAIN: continue
            dx, dy = self._now_place(p, L, me); d = math.hypot(dx, dy)
            if d > ASK_R: continue
            cands.append((d + SPEED * (now - p["t"]), d, p, dx, dy))
        if now - self.t_free < self.gap - 1e-6 and not (cands and getattr(self, "last_patrol", False)): return merged
        if not cands:                                      # nothing a sense proposed waits: the patrol's turn (asked only when it can go now)
            if self.patrol is None or need or not hasattr(L.body, "name_line"): return merged
            q = self.patrol.next(self.vx, self.gap + self.settle)
            p = dict(dx=q["dx"], dy=q["dy"], by=self.patrol.by, why=q["why"], key=q["key"], t=now, x0=me[0], y0=me[1], patrol=True)
            cands = [(0.0, math.hypot(p["dx"], p["dy"]), p, p["dx"], p["dy"])]
        if need or not hasattr(L.body, "name_line"):
            why = need or "this body cannot read the game's name line (no name_line)"
            self.n["refused"] += 1
            for _, _, p, _, _ in cands:
                if p["key"] not in self.refused_keys:
                    self.refused_keys.add(p["key"]); self._note(L, None, "ask refused" if self.emit_refusals else None, what="refused", key=p["key"], unit=p["key"], why=why)
            if L._row is not None: L._row.setdefault("ask", []).append(dict(what="refused now", why=why, waiting=len(cands)))
            return merged
        _, d, p, dx, dy = min(cands, key=lambda c: c[0])
        lead = self.vx * self.settle                       # where the thing will be under the pointer when the line is read
        at = [int(math.floor(dx - lead)), int(math.floor(dy))]
        self.props.pop(p["key"], None)
        self.saved = getattr(L.body, "pointer", None)
        self.cur = dict(key=p["key"], by=p["by"], why=p["why"], at=at, t_move=now, t_prop=p["t"], p=p); self.last_patrol = bool(p.get("patrol"))
        self.n["asks"] += 1
        self._note(L, None, what="ask", key=p["key"], by=p["by"], at=at, dist=round(d, 1), age=round(now - p["t"], 2), why=p["why"])
        return dict(merged, pointer={"at": at, "ask": True})

    def _answer(self, L, now, c, r, me, err=None):
        p = c["p"]; base = dict(key=c["key"], by=c["by"], at=c["at"])
        if r == "unread":
            self.n["unread"] += 1; self._note(L, None, what="answer", answer="unread", why=err, **base); return
        if r is None or r.get("kind") != "name":
            if not p.get("patrol"): self.nothing.add(c["key"])       # a patrol's empty place may hold a creature on the next pass
            self.n["nothing"] += 1; self._confirm(p, None)
            self.last = dict(name="nothing", t=now, key=c["key"]); self.answered = True
            self._note(L, None, what="answer", answer="nothing", line=None if r is None else (r.get("why") or "other"), **base); return
        if not r.get("known") or not r.get("name"):
            self.unknown_n[c["key"]] = self.unknown_n.get(c["key"], 0) + 1; self.n["unknown"] += 1
            self.last = dict(name="unknown", t=now, key=c["key"], life=r.get("life"), max=r.get("max")); self.answered = True
            if self.unknown_n[c["key"]] <= UNKNOWN_AGAIN and not p.get("patrol"): self.props[c["key"]] = dict(p, t=now)
            self._note(L, None, what="answer", answer="unknown", life=r.get("life"), max=r.get("max"), **base); return
        nm = r["name"]; x, y = me
        # the place: the pointer's tile when read (what the game confirmed), in the tiles of my place NOW
        e = dict(name=nm, life=r.get("life"), max=r.get("max"), dx=c["at"][0] + .5, dy=c["at"][1] + .5, x0=x, y0=y, t=now, t_named=now,
                 by=c["by"], key=c["key"], hostile=hostile(nm, self.st))
        self.named[c["key"]] = e; self.n["names"] += 1; self._confirm(p, nm)
        self.last = dict(e); self.answered = True
        self._note(L, None, "named", what="answer", answer=nm, life=r.get("life"), max=r.get("max"), hostile=e["hostile"], unit=nm,
                   seen=f"{nm} {r.get('life')}/{r.get('max')} at ({c['at'][0]}, {c['at'][1]}), proposed by {c['by']}", **base)

    # ---- the loop's doing record (rule 9): the ask is mine
    def doing_field(self, now):
        if self.cur is not None: return dict(t=self.cur["t_move"], at=self.cur["at"], phase="pointing", key=self.cur["key"])
        a = next((d for d in reversed(self.log) if d.get("what") == "answer"), None)
        if a and now - a["t"] <= 1.5: return dict(t=a["t"], at=a.get("at"), phase="read", answer=a.get("answer"))
        return None

    # ---- the readings
    def _entries(self, L, now, within):
        me = self._me(L); out = []
        for k, e in list(self.named.items()):
            age = now - e["t"]
            if age > KEEP: self.named.pop(k); continue
            if age > within: continue
            dx, dy = self._now_place(e, L, me); out.append((age, dx, dy, e))
        return out

    def reading(self, head, L, now):
        if not self.answered: return None
        if head == "named":
            es = sorted(self._entries(L, now, KEEP), key=lambda a: a[0])
            fresh = [a for a in es if a[0] <= FRESH]
            v = Known()
            last = self.last or {}
            if last.get("name") == "unknown" and (not fresh or last["t"] > fresh[0][3]["t_named"]): v["named"] = None
            elif fresh: v["named"] = fresh[0][3]["name"]
            else: v["named"] = False
            v["name"] = last.get("name")
            if fresh:
                age, dx, dy, e = fresh[0]; v.update(life=e["life"], max=e["max"], dx=round(dx, 1), dy=round(dy, 1), age=round(age, 2), by=e["by"])
            else: v["age"] = round(now - last.get("t", now), 2)
            seen = {}
            for age, dx, dy, e in es:
                if e["name"] not in seen: seen[e["name"]] = dict(name=e["name"], dx=round(dx, 1), dy=round(dy, 1), age=round(age, 2), life=e["life"], max=e["max"])
            v["recent"] = list(seen.values())
            for n, s in seen.items():
                if s["age"] <= FRESH: v[n.replace(" ", "_")] = s
            return v
        if head == "enemy":
            near = [(math.hypot(dx, dy), age, dx, dy, e) for age, dx, dy, e in self._entries(L, now, FRESH) if math.hypot(dx, dy) <= ENEMY_R]
            v = Known(); h = sorted([n for n in near if n[4]["hostile"] == "yes"], key=lambda n: n[0])
            v["enemy"] = bool(h)
            if h:
                d, age, dx, dy, e = h[0]; v.update(name=e["name"], dx=round(dx, 1), dy=round(dy, 1), dist=round(d, 1), age=round(age, 2))
            v["hostile_unknown"] = sorted({n[4]["name"] for n in near if n[4]["hostile"] == "unknown"})
            return v
        return None


# ---------------------------------------------------------------- the patrol: a proposer that needs no seeing (22 Dec night)
SPACING = 1.4     # tiles between stops along a row: the narrowest creature box in knowledge (a slime 'present' 1.4 x 1.6 by eye,
                  # foes.Numbers l2_by_eye.slime_box_tiles; plain slime 1.9 x 1.3; zombie 1.59 x 2.53, scenario.V measured n=3): a
                  # creature standing on a patrolled row cannot fit between two stops. Flyers' boxes are not in knowledge
NEAR, FAR = 5.0, 20.0   # tiles ahead patrolled: named before 5 is the measure; 20 keeps the name line on screen (ASK_R 25)
WALK_ROWS = {0: 1.0, 1: 1.0}   # tile rows from my feet (0 = my feet's row) a walker's box crosses on ground level with mine to 1-2
                  # tiles off: a zombie (2.5 high) on ground h tiles off covers row 0 for h -2.0..0.5 and row 1 for -1.0..1.5; a slime
                  # (1.3) row 0 for -0.8..0.5, row 1 for 0.2..1.5 (box sizes above; the ground ahead is not known to me)
FLY_ROWS = {3: .25}  # a flyer's row: over my head (rows 0-2 are my body). A guess: no flyer path is in knowledge; Demon Eyes were 77 of
                  # 125 names on the night film, so flyers matter, but the weight stays low until a film measures their rows
BEHIND = .3       # weight of the side I came from while moving (walkers behind me fall back: I run ~12 tiles/s, a zombie ~4)
CREATURE_V = 4.0  # tiles a second a walker closes on its own (a zombie ~4: approach.COMING_S note; a slime hops slower)
MOVING = 1.0      # tiles a second: slower than this I am standing, both sides alike


class Patrol:
    """Proposes ONE place each time the asker is idle: a stop on the rows walkers and flyers come along, ahead of the way I move
    weighted over the way I came, nearer stops more often (weight 1 / distance). The cycle: smooth weighted round robin (each stop
    gains its weight per call, the highest is taken and pays the sum), so every stop comes round, the heavy ones more often. Blind: it
    reads nothing of the world; only my own motion (the asker's vx from body.x())."""
    by = "patrol"

    def __init__(self, spacing=SPACING, near=NEAR, far=FAR, rows=None, fly=None, behind=BEHIND):
        self.walk = sorted(WALK_ROWS if rows is None else rows)
        rows = {**(WALK_ROWS if rows is None else rows), **(FLY_ROWS if fly is None else fly)}
        n = int((far - near) / spacing + 1e-9) + 1
        self.stops = [(side, near + i * spacing, r, wr / (near + i * spacing)) for side in (1, -1) for i in range(n) for r, wr in rows.items()]
        self.credit = [0.0] * len(self.stops); self.behind = behind; self.spacing = spacing

    def next(self, vx=0.0, period=None):
        """period: seconds between two patrol asks (the asker's gap + settle). While I move, the stops ahead follow the FLOW: things
        ahead close at my speed + a walker's (CREATURE_V), so each next stop on a row lies (closing x period x rows) - spacing nearer
        than the last: the stops then lie side by side in the things' own frame, none twice, until the sweep starts again at FAR."""
        way = 0 if abs(vx) < MOVING else (1 if vx > 0 else -1)
        if way and period:
            self.k = getattr(self, "k", 0) + 1; rows = self.walk
            if self.k % int(round((1 + self.behind) / self.behind)) == 0 or self.k % int(round(1 / FLY_ROWS[max(FLY_ROWS)])) == 0:
                pass                                   # this turn goes to the weighted cycle below (behind me, the flyers' row)
            else:
                r = rows[self.k % len(rows)]; pos = getattr(self, "pos", {})
                step = (abs(vx) + CREATURE_V) * period * len(rows) - self.spacing
                d = pos.get(r, FAR + step) - max(step, self.spacing)
                if d < NEAR: d = FAR
                pos[r] = d; self.pos = pos
                return dict(dx=way * d, dy=r + .5, key=f"patrol:{way * d:+.1f},{r}", why=f"patrol flow: {d:.1f} tiles ahead, row {r}")
        w = [wt * (1.0 if way == 0 or side == way else self.behind) for side, d, r, wt in self.stops]
        tot = sum(w)
        for i, x in enumerate(w): self.credit[i] += x
        i = max(range(len(w)), key=lambda j: self.credit[j]); self.credit[i] -= tot
        side, d, r, _ = self.stops[i]
        return dict(dx=side * d, dy=r + .5, key=f"patrol:{side * d:+.1f},{r}", why=f"patrol: {d:.1f} tiles {'ahead' if way and side == way else 'behind' if way else 'beside'}, row {r}")


class Known(dict):
    """A known reading: a name not in it is False (not seen recently), never unknown (loop.value_of reads it with get)."""
    def get(self, k, d=None): return super().get(k, False)


# ---------------------------------------------------------------- proposers -> proposals (adapters; neither runs inside the live loop yet)
def from_approach(ask, shape):
    """approach.Approach(ask=True).asks item {id, t, point (picture px), box} -> a proposal (tiles from my feet, east +, up +).
    The source that calls this should carry confirm=approach.confirm so the answer reaches approach's own notes."""
    import units
    k = 1456.0 / shape[1]; X, Y = ask["point"][0] * k, ask["point"][1] * k
    return dict(dx=(X - units.ME[0]) / units.TILE, dy=(units.FEET - Y) / units.TILE, by="approach", key=f"approach:{ask['id']}",
                why="a mover that is not mine, unnamed by its silhouette")


def from_marks(ev):
    """marks.Marks event creature_hurt / creature_at bar -> proposal(s). The bar is drawn under the creature: the place asked is one
    tile above the bar (a stated guess: a slime is ~1.5 tiles high, a zombie 3; not measured)."""
    bars = ev.get("bars") if ev.get("kind") == "creature_at" else [ev] if ev.get("kind") == "creature_hurt" else []
    return [dict(dx=b["dx"], dy=b["dy"] + 1.0, by="marks", key=f"marks:{b['id']}", why="a hurt creature's health bar") for b in bars]
