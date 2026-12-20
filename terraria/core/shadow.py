"""core/shadow.py   My fast loop as a SHADOW beside a human's play on film: it only FEELS. Nothing is pressed, nothing is started.

    shadow.py run FILM [--from S] [--to S] [--hz 10]     -> runs/shadow_FILM.jsonl (one row a tick, one row an event, one a gap)
    shadow.py selftest                                    stubbed eyes (made pictures with hearts), no film needed

The real loop (loop.Loop) and the real body (bodies.LoopBody: one look a tick, the fast readers, the same vitals) on the film as
its world, with NO stance and NO task and standing orders that never freeze and never start anything: every event "carry on"
({"drop": []}), low_at 40. "dead" always freezes in loop.Loop (that cannot be ordered away): the shadow says found() as soon as
the hearts are back, so the next death can be felt.
Clock: film time, `hz` ticks a second (default 10). The recorder's pauses are frames missing from the film: the eyes see the
next frame lies more than GAP s ahead, jump the clock to it and the shadow forgets what it felt before (the last life, the
hits in the window, the last pictures), so a pause is neither a hit nor "senses lost"; a {"gap": [from, to]} row is written.
Rows:  {"t", "life", "max", "slain", "st", "he", "night", "menu", "en", "err"}   max = hearts shown x 20 (little_hands.life),
       st = "You were slain" text, he = every heart dark, en = [things within 6 tiles, nearest tiles] by enemy.py (does not hold)
       {"t", "ev", ...the event}     {"gap": [t0, t1]}"""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, UP, os.path.join(UP, "limbs")) if p not in sys.path]
import numpy as np

VIDEOS = "E:/Claude Play Games/videos"
RUNS = os.path.join(HERE, "runs")
GAP = .5                                        # s: a next frame farther than this ahead of the clock = the recorder paused
CARRY = {"drop": []}                            # an order that starts nothing
ORDERS = {**{e: CARRY for e in ("hit", "hits", "low", "idle", "senses lost", "too slow", "slow", "stance failed", "stop")}, "low_at": 40}


class ShadowEyes:
    """The film as the world (as bodies.FilmEyes), but it may start anywhere (a keyframe seek), decodes on threads, converts
    only the frame that is looked at, and says when the clock jumped a recorder pause (self.jumped = (from, to))."""
    film = True

    def __init__(self, path, start=0.0):
        import av
        self.c = av.open(path); self.s = self.c.streams.video[0]; self.s.thread_type = "AUTO"
        if start > 0: self.c.seek(int(max(0.0, start - 3) / self.s.time_base), stream=self.s, backward=True)
        self.it = self.c.decode(self.s); self.f = None; self.t = -1.0; self.a = None; self.jumped = None; self.goal = start
        self._to(start); self.goal = max(start, self.t)

    def _to(self, t):
        while self.t < t - 1e-3:
            f = next(self.it, None)
            if f is None: raise EOFError("film over")
            if f.time is None: continue
            self.f, self.t, self.a = f, float(f.time), None

    def now(self): return self.goal
    def frame(self):
        if self.a is None: self.a = np.ascontiguousarray(self.f.to_ndarray(format="rgb24")[:, :1280])
        return self.a

    def advance(self, dt):
        self.goal += dt; self._to(self.goal); self.jumped = None
        if self.t > self.goal + GAP: self.jumped = (round(self.goal - dt, 2), round(self.t, 2)); self.goal = self.t


class StubEyes:
    """For the selftest: pictures made on the spot. script(t) -> (life hearts lit of max, or None for a gap)."""
    film = True

    def __init__(self, frames):                   # frames: [(t, picture)] in time order, gaps allowed
        self.fr, self.i, self.goal, self.jumped = frames, 0, frames[0][0], None
    def now(self): return self.goal
    def frame(self): return self.fr[self.i][1]
    def advance(self, dt):
        self.goal += dt; self.jumped = None
        while self.fr[self.i][0] < self.goal - 1e-3:
            self.i += 1
            if self.i >= len(self.fr): raise EOFError("film over")
        t = self.fr[self.i][0]
        if t > self.goal + GAP: self.jumped = (round(self.goal - dt, 2), t); self.goal = t


def body_on(eyes):
    import bodies
    b = bodies.LoopBody(eyes, bodies.PaperHands(eyes.now), keys={}, keymap=None)
    b.picture = None                              # no PNG per event (loop._emit asks only when the body has one)
    return b


def forget(L, body):
    """After a recorder pause: what I felt before is not the world now."""
    L.life = None; L.hit_times = []; L.blind = 0; L.low = False
    body.recent = []; body.sig = None; body.same = 0.0; body.empty_run = 0


def run(eyes, out, hz=10.0, to=None, log=None):
    """The shadow over eyes until `to` (film s) or the film's end. out: a file open for writing (rows). -> counts."""
    import loop, spine, little_hands
    body = body_on(eyes); last = {}
    def emit(e):
        e = dict(e); e["ev"] = e.pop("event"); out.write(json.dumps(e, default=str) + "\n")
    def trace(row): last.update(row)
    L = loop.Loop(body, [], [], mode="film", board=spine.Board(os.path.join(tempfile.mkdtemp(), "b.json")), clock=eyes.now,
                  emit=emit, orders=dict(ORDERS), trace=trace)
    n = 0; t0 = time.time()
    try:
        while to is None or eyes.now() < to:
            fast = body.look(); L.tick(); n += 1
            v = last.get("vitals") or {}
            q = None
            try: q = little_hands.life(Frame(body.a).crop(None, little_hands.HEARTS))
            except Exception: pass
            en = fast.get("enemy"); near = [e for e in (en or []) if e.get("tiles", 99) <= 6]
            out.write(json.dumps(dict(t=round(eyes.now(), 2), life=v.get("life"), max=q and q[1], slain=v.get("slain"), st=fast.get("slain_text"),
                                      he=fast.get("hearts_empty"), night=v.get("night"), menu=fast.get("menu"),
                                      en=None if en is None else [len(near), min([e["tiles"] for e in en], default=None)],
                                      err=last.get("err") or None)) + "\n")
            if L.alarm == "dead" and v and not v.get("slain") and v.get("life"):
                L.found("shadow: the hearts are back (respawned)")
            eyes.advance(1.0 / hz)
            if eyes.jumped:
                out.write(json.dumps(dict(gap=list(eyes.jumped))) + "\n"); forget(L, body)
            if log and n % 3000 == 0: log(f"{eyes.now():.0f} s film, {n} ticks, {time.time() - t0:.0f} s wall")
    except EOFError:
        pass
    return dict(ticks=n, wall=round(time.time() - t0, 1), events=len(L.events))


class Frame:
    def __init__(self, a): self.a = a
    def crop(self, _h, box):
        H, W = self.a.shape[:2]; kx, ky = W / 1456, H / 819
        return self.a[max(0, int(box[1] * ky)):int(box[3] * ky), max(0, int(box[0] * kx)):int(box[2] * kx)]


def film(name, start=0.0, to=None, hz=10.0):
    if "player_04" in name: raise SystemExit("player_04 stays unopened")
    os.makedirs(RUNS, exist_ok=True)
    path = os.path.join(RUNS, f"shadow_{name}.jsonl" if (start == 0 and to is None) else f"shadow_{name}_{start:g}_{'end' if to is None else format(to, 'g')}.jsonl")
    with open(path, "w", encoding="utf-8") as out:
        out.write(json.dumps(dict(film=name, start=start, to=to, hz=hz, orders=ORDERS)) + "\n")
        r = run(ShadowEyes(os.path.join(VIDEOS, name + ".mkv"), start), out, hz, to, log=lambda m: print(m, flush=True))
        out.write(json.dumps(dict(done=r)) + "\n")
    print(path, r)


def _picture(lit, of=5, night=False):
    """1280 x 720: `of` hearts in the reference HEARTS box, the first `lit` red (a fraction for the last), the rest dark."""
    a = np.full((720, 1280, 3), 20 if night else 120, np.uint8); a[300:, :] = 60
    import little_hands
    x0, y0 = int(little_hands.HEARTS[0] * 1280 / 1456) + 4, int(little_hands.HEARTS[1] * 720 / 819) + 4
    for i in range(of):
        x = x0 + (i % 10) * 16; y = y0 + (i // 10) * 16
        a[y:y + 12, x:x + 12] = (60, 10, 10)
        f = min(1.0, max(0.0, lit - i))
        if f > 0: a[y + 12 - int(round(12 * f)):y + 12, x:x + 12] = (210, 30, 40)
    a[600:610, 640:650] = np.random.RandomState(int(lit * 100) % 97).randint(0, 255, (10, 10, 3))     # never the same picture twice (stale)
    return a


def selftest():
    import io
    fr = []; t = 0.0
    def add(sec, lit, of=5, night=False):
        nonlocal t
        for k in range(int(sec * 10)):
            p = _picture(lit, of, night); p[704, (k * 16) % 1280] = 255; fr.append((round(t, 2), p)); t += .1   # the stale check samples every 16th pixel
    add(2, 5); add(1, 4); add(1, 3.5); add(1, 2.5); add(1, 1.5)      # a hit (5 -> 4 hearts) then more: "hits" at the 3rd in 15 s
    add(1, 1.5); t += 60.0                                           # a recorder pause of 60 s
    add(2, 5)                                                        # after it: full again (not a hit; and no "senses lost")
    add(1, 0); add(2, 0)                                             # every heart dark: dead
    add(2, 5); add(1, 14, of=14); add(1, 13, of=14)                  # back (found), then a 14-heart character, one heart lost: a hit
    out = io.StringIO(); r = run(StubEyes(fr), out, hz=10)
    rows = [json.loads(l) for l in out.getvalue().splitlines()]
    ev = [x for x in rows if "ev" in x]; ticks = [x for x in rows if "life" in x]; gaps = [x["gap"] for x in rows if "gap" in x]
    E = lambda k: [x for x in ev if x["ev"] == k]
    assert len(gaps) == 1 and 60 <= gaps[0][1] - gaps[0][0] <= 61.5, gaps
    assert not E("senses lost") and not E("too slow"), (E("senses lost")[:1], E("too slow")[:1])
    assert not E("frozen") or all(x.get("why") == "dead" for x in E("frozen")), E("frozen")
    h = [x["t"] for x in E("hit")]
    assert h and abs(h[0] - 2.0) <= .2, h
    assert not [x for x in h if gaps[0][0] < x <= gaps[0][1] + .5], ("a hit across the pause", h)
    assert len(E("hits")) == 1 and E("hits")[0]["t"] < gaps[0][0], E("hits")
    assert len(E("low")) == 1 and E("low")[0]["t"] < gaps[0][0], E("low")
    d = [x["t"] for x in E("dead")]; assert len(d) == 1 and d[0] > gaps[0][1], d
    assert E("found") and E("found")[0]["t"] > d[0], E("found")
    assert any(x["max"] == 280 for x in ticks), "14 hearts read as 280"
    assert any(x["t"] > E("found")[0]["t"] and "280 -> 260" in x.get("seen", "") for x in E("hit")), ("the 14-heart hit", E("hit")[-2:])
    assert len(E("hit")) >= 5, [(x["t"], x.get("seen")) for x in E("hit")]
    print(f"shadow selftest: ALL OK ({r['ticks']} ticks, {len(ev)} events, gap {gaps[0]})")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]: selftest()
    elif a[:1] == ["run"]:
        g = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
        film(a[1], g("--from", 0.0), g("--to", None), g("--hz", 10.0))
    else: print(__doc__)
