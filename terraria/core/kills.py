"""core/kills.py   Kills I caused, counted by the loop at no cost per kill: a fusion of independent witnesses, each with its known
error, never one reader's word. Sends no input. (22 Dec evening; the slime quiz "kill 20, not 21 or 19": I counted 5 kills from
about 15 enlarged pictures; docs/quiz_2026-12-22_slimes.md.)

THE WITNESSES (each kept for what it proved on labelled film: kills_test.py, truth terraria/knowledge/kills/truth.json)
  bar    marks.Marks "creature_gone, kill": a health bar that was low (fill <= .5) and went away in view, NEAR MY SWING: its last
         place within the swing's reach + BAR_MARGIN tiles of me, and my swing active within SWING_GAP s of its last sight.
         Error: misses bars in crowds and at night; one false bar-gone in 20 frames' worth of fights (marks.py header).
  drop   a pickup line the game wrote over me (gametext via the loop's text events). The drops per kind are DATA in
         terraria/knowledge/creatures/drops.json (no creature or item name in this code); there today, from the wiki (page names):
           Gel 1-2 at 100 %  from every Green Slime and Blue Slime ("Green Slime", "Blue Slime")  -> a slime died: ceil(g/2)..g kills
           Lens 33 %, Black Lens 1 % from a Demon Eye ("Demon Eye")                                -> one Demon Eye died
           Shackle 2 %, Zombie Arm 0.4 % from a Zombie; the Zombie drops no item always ("Zombie") -> a zombie, only when it drops
           coins: every one of these drops coins (Zombie 60, Demon Eye 75, Blue Slime 25 Copper base) -- BUT pots and chests give
           coins too (player_08 418 s and 479 s: pots broken while mining): a coin line alone only widens `high`.
         Error: a line the reader misses (gametext: found 25 of 42 lines, none wrong); a drop lying on the ground picked up later.
  swing  doing.Doing.swing (my own keys): no swing, no kill of mine. A drop picked up with no swing for OLD_S s is not counted.

FUSION (episodes): bar, drop and coin events closer than JOIN s are one episode; an episode closes CLOSE s after its last event.
  per kind of the store, from the items picked up in the episode: an item that drops a..b at every kill, n picked up ->
         ceil(n/b)..floor(n/a) kills of its kind (Gel 1-2: ceil(g/2)..g); an item that drops by chance -> at least one kill of
         its kind per pickup line (Lens, Shackle). An item no kind drops is ignored.
  sure   kills two witnesses agree on: min(bars, the kinds' highs + coin lines) in the episode (a bar paired with a drop).
  low    a bound that cannot pass the truth unless BOTH witnesses lie: max(sure, sum of the kinds' lows) per episode
  high   max(bars, sum of the kinds' highs, coin rises, 1 if any coin and nothing else) per episode, + the open episode
  best   count.kill_best: each episode with a bar or a known drop is at least one kill (and at least its low), a coin-only one is
         one, a drop-only episode within LATE s of a bar-only one is that same kill seen late. Not a bound: an estimate.
  count.kill (the loop's counter) follows LOW, never high: stopping early is recoverable, an overshoot of an exact count is not.
  EXACT N (22 Dec night, from the labelled windows: tune, held, claude_66 film and claude_66 as it ran live, 36 stops N = 1..9 each):
         stop the body when count.kill_best >= N - 3, then look at each kill. 0 overshoots in 36, 101 kills left to look at (2.8 a
         stop) with the eye's unsure kills taken as real. The rule flown live, kill_<kind>_high >= N - 1, overshot 7 of 36 that way
         (0 on sure kills only, 83 left); high >= N - 3 is safe both ways but leaves 123. On sure kills only, best >= N - 2: 0, 73 left.
         The counters live in the goal record (seeded at each loop's start, new with a new goal): one goal per exact count.
  kind   the only kind of the store whose drops the episode has ('slime' with Gel), 'mixed' when several, else 'unknown kind'.
         Counters for every kind: count.kill_<kind> (low) and kill_<kind>_high, the name lower case, spaces as '_'.
         An exact count of slimes uses count.kill_slime (low of slime kills): a zombie never counts there.
  NOT MINE: a low bar gone far from my swing, or while I do not swing (lava, a fall, another creature: the slime that landed on a
  bunny, claude_64 279 s) is said as 'kill not mine' and never counted.

    K = Kills(store=None|path|dict); K.feed(t, text=[...], bars=[...], swing={...}) -> events
    K.state() -> {sure, low, high, last, open, kind, kinds={kind: {sure, low, high}}, and each kind's state_key (slime)}
    Loop hook: LoopKills().tick(loop, now) (loop.py), the marks reader in its own process (marks.MarksProc), fed the same crop
    round my body that the text reader gets, every TEXT_EVERY s: the loop's own cost is one pickle of a 512x192 picture.
"""
import json, math, os, time

JOIN = 1.5          # s: witnesses this close are one episode (a slime's Gel line came .3-1.6 s after its bar went, claude_64)
CLOSE = 3.0         # s after an episode's last event it is closed (a drop is picked up within this of the kill, or not at all)
BAR_MARGIN = 2.0    # tiles beyond the swing's reach a low bar may last be seen (knockback carries a slime 1-4 tiles: marks.MATCH)
REACH = 3.75        # tiles: doing.SWING_R when the swing gives none
MID = 1.5           # tiles: my middle over my feet (marks' dy is from my feet, UP +); reach is from the middle
WEAK = True         # a low bar seen once only, then gone near my swing, is a bar witness too (720p film at 3/s: 3 of the
                    # claude_64 kills showed their low bar once only; on the live camera's 1080 crops none did)
SWING_GAP = 1.5     # s: my swing active this close before a bar's last sight
OLD_S = 5.0         # s with no swing before a pickup: that drop is not from a kill of mine
COIN_PAIRS = True   # a coin line confirms a bar (claude_65 at night: the kills' only drops were coins)
LATE = 5.0          # s: BEST only: a drop-only episode this soon after a bar-only one is taken as the same kill seen late (claude_66
                    # live 19:17: bar gone 323.7, the kill on film 326.9, its Gel line 327.9). NOT in the bounds: joining them there
                    # broke the bound in 3 of 21 labelled windows and put low over the truth once (a pot's coins on a false bar, p08_d)
STORE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "knowledge", "creatures", "drops.json")
NO_KIND, MIXED = "unknown kind", "mixed"


def _item(name): return str(name).replace("_", " ")          # the reader writes some names with '_'
def safe(name): return str(name).strip().lower().replace(" ", "_")   # a kind's name as part of a counter name


class Drops:
    """the store read once: item -> (kind, min, max, always), each kind's witness name and state key, the coin items"""
    _cache = {}

    def __init__(self, d):
        self.kinds = list(d["kinds"]); self.rule = {}; self.witness = {}; self.state_key = {}
        for k, v in d["kinds"].items():
            self.witness[k] = v.get("witness") or safe(k)
            if v.get("state_key"): self.state_key[k] = v["state_key"]
            for r in v.get("drops") or ():
                it = _item(r["item"]); always = r.get("chance") is not None and float(r["chance"]) >= 1.0
                if it in self.rule: raise ValueError("drops store: %r dropped by both %r and %r: one kind, or a drop that names no kind" % (it, self.rule[it][0], k))
                if always and not (r.get("min") and r.get("max")): raise ValueError("drops store: %r always drops but has no min..max" % it)
                self.rule[it] = (k, r.get("min"), r.get("max"), always)
        self.coins = {_item(c) for c in (d.get("coins") or {}).get("items", ())}

    @classmethod
    def load(cls, src=None):
        if isinstance(src, Drops): return src
        if isinstance(src, dict): return cls(src)
        p = os.path.abspath(src or STORE)
        if p not in cls._cache:
            with open(p, encoding="utf8") as f: cls._cache[p] = cls(json.load(f))
        return cls._cache[p]


def _ok_swing(sw):
    if sw is None: return None
    if isinstance(sw, dict): return sw.get("active")
    return bool(sw)


class Kills:
    def __init__(self, store=None):
        self.D = Drops.load(store)
        self.eps = []            # closed episodes
        self.open = None         # the open episode
        self.last_swing = None   # t of the last tick my swing was active
        self.reach = REACH
        self.said_unsure = False
        self.not_mine = []

    # ---- inputs
    def feed(self, t, text=(), bars=(), swing=None):
        out = []
        a = _ok_swing(swing)
        if a: self.last_swing = t
        if isinstance(swing, dict) and swing.get("reach"): self.reach = float(swing["reach"])
        for e in bars or ():
            if e.get("kind") != "creature_gone": continue
            if not (e.get("kill") or (WEAK and str(e.get("why", "")).startswith("one sighting"))): continue
            ls = e.get("last_seen", e.get("t", t)); d = math.hypot(e.get("dx") or 0, (e.get("dy") or 0) - MID)
            if d > self.reach + BAR_MARGIN or self.last_swing is None or ls - self.last_swing > SWING_GAP:
                why = "far from my swing" if d > self.reach + BAR_MARGIN else "I was not swinging"
                self.not_mine.append((ls, why)); out.append(dict(kind="kill not mine", t=round(ls, 2), why=why, dx=e.get("dx"), dy=e.get("dy")))
                continue
            out += self._add(ls, "bar", 1)
        for e in text or ():
            if e.get("kind") != "pickup" or not e.get("item"): continue
            it = _item(e["item"]); n = int(e.get("count") or 1); te = e.get("t", t)
            if self.last_swing is None or te - self.last_swing > OLD_S: continue      # not from a kill of mine
            if it in self.D.rule: out += self._add(te, "item", n, it)
            elif it in self.D.coins: out += self._add(te, "coin", 1)
        out += self.close(t)
        s = self.state(t)
        if s["low"] != s["high"] and not self.said_unsure:
            self.said_unsure = True; out.append(dict(kind="count unsure", t=round(t, 2), low=s["low"], high=s["high"],
                                                     why=f"count unsure: {s['low']} to {s['high']}"))
        elif s["low"] == s["high"] and self.said_unsure:
            self.said_unsure = False; out.append(dict(kind="count sure again", t=round(t, 2), n=s["low"]))
        return out

    def _add(self, t, what, n, item=None):
        out = []
        if self.open is not None and t - self.open["last"] > JOIN: out += self._close_open()
        if self.open is None: self.open = dict(t0=t, last=t, bar=0, coin=0, items={}, lines={}, tk=None)
        ep = self.open
        if what == "item": ep["items"][item] = ep["items"].get(item, 0) + n; ep["lines"][item] = ep["lines"].get(item, 0) + 1
        else: ep[what] += n
        ep["last"] = max(ep["last"], t)
        if what == "bar" and (ep["tk"] is None or t < ep["tk"]): ep["tk"] = t     # the kill's time: its bar's last sight
        return out

    def close(self, t):
        if self.open is not None and t - self.open["last"] > CLOSE: return self._close_open()
        return []

    def _close_open(self):
        ep = self.open; self.open = None
        if getattr(self, "_done_n", None) == len(self.eps): self._sum(ep, *self._done); self._done_n += 1
        self.eps.append(ep); ep["_w"] = self.witnesses(ep)
        lo, hi, su, kind = self.bounds(ep)
        return [dict(kind="kill", t=round(ep["tk"] if ep["tk"] is not None else ep["t0"], 2), sure=su, low=lo, high=hi, of=kind,
                     witnesses=dict(ep["_w"]))]

    # ---- what one episode's pickups say per kind: {kind: (tally, low, high)}
    def per_kind(self, ep):
        acc = {}
        for it, n in ep["items"].items():
            k, a, b, always = self.D.rule[it]
            r = acc.setdefault(k, [0, 0, 0, 0])               # tally, low by always-items, high by always-items, chance lines
            if always: r[0] += n; r[1] = max(r[1], math.ceil(n / b)); r[2] = max(r[2], n // a)
            else: m = ep["lines"][it]; r[0] += m; r[3] += m
        return {k: (r[0], max(r[1], r[3]), max(r[1], r[2], r[3])) for k, r in acc.items()}

    def witnesses(self, ep):
        pk = self.per_kind(ep); w = {"bar": ep["bar"]} if ep["bar"] else {}
        for k in self.D.kinds:
            if k in pk and pk[k][0]: w[self.D.witness[k]] = pk[k][0]
        if ep["coin"]: w["coin"] = ep["coin"]
        return w

    # ---- the bound of one episode
    def bounds(self, ep, pk=None):
        pk = self.per_kind(ep) if pk is None else pk
        dlo = sum(v[1] for v in pk.values()); dhi = sum(v[2] for v in pk.values())
        # a bar paired with a drop; a coin line pairs too (pots give coins, but not beside a low bar gone at my swing)
        su = min(ep["bar"], dhi + (ep["coin"] if COIN_PAIRS else 0))
        lo = max(su, dlo)
        hi = max(ep["bar"], dhi, ep["coin"], lo)
        if hi == 0 and ep["coin"]: hi = 1
        seen = [k for k in self.D.kinds if k in pk and pk[k][0]]
        kind = seen[0] if len(seen) == 1 else MIXED if seen else NO_KIND
        return lo, hi, su, kind

    def _sum(self, ep, S, kinds, per):
        """adds one episode's bounds into the totals S, kinds (by the episode's kind) and per (by the store's kinds)"""
        pk = self.per_kind(ep); lo, hi, su, kind = self.bounds(ep, pk)
        S["sure"] += su; S["low"] += lo; S["high"] += hi
        k = kinds.setdefault(kind, dict(sure=0, low=0, high=0)); k["sure"] += su; k["low"] += lo; k["high"] += hi
        # per kind: only its own drops say it; an 'unknown kind' or mixed episode may hold it too (its high), never its low
        for name, P in per.items():
            if kind == name: P["sure"] += su; P["low"] += lo; P["high"] += hi
            elif kind == MIXED:
                _, klo, khi = pk.get(name, (0, 0, 0))
                P["sure"] += min(ep["bar"], khi); P["low"] += klo; P["high"] += max(hi, khi)
            elif kind == NO_KIND: P["high"] += hi

    def state(self, t=None):
        # closed episodes never change: their sums are kept (self._done), only the open one is added each call
        if getattr(self, "_done_n", None) != len(self.eps):
            self._done = (dict(sure=0, low=0, high=0), {}, {k: dict(sure=0, low=0, high=0) for k in self.D.kinds})
            for ep in self.eps: self._sum(ep, *self._done)
            self._done_n = len(self.eps)
        S = dict(self._done[0]); kinds = {k: dict(v) for k, v in self._done[1].items()}; per = {k: dict(v) for k, v in self._done[2].items()}
        if self.open: self._sum(self.open, S, kinds, per)
        for name, key in self.D.state_key.items(): S[key] = per[name]
        S["kind"] = kinds; S["kinds"] = per
        S["last"] = [dict(t=round(ep["t0"], 1), w=ep.get("_w") or self.witnesses(ep)) for ep in self.eps[-5:]]
        S["open"] = self.open is not None
        S["best"] = self.best()
        return S

    # ---- the best estimate (count.kill_best): each episode with a bar or a drop of a known kind is at least one kill and at least
    # its low; a coin-only episode is one; a drop-only episode within LATE s of a bar-only one is the same kill. On the labelled
    # windows (22 Dec night) it ends nearer the eye than low or high: tune 12 / eye 9 (low 6, high 18), held 11 / 9..13 (5, 15),
    # claude_66 film 7 / 9 (3, 11), claude_66 as it ran live 7 / 9 (2, 13). Its error both ways is why an exact count still looks.
    def _best_ep(self, ep):
        if ep["bar"] or ep["items"]: return max(self.bounds(ep)[0], 1)
        return 1 if ep["coin"] else 0

    def _same_late(self, prev, ep):
        return (prev is not None and prev["bar"] and not prev["items"] and not prev["coin"] and not ep["bar"]
                and (ep["items"] or ep["coin"]) and ep["t0"] - prev["last"] <= LATE)

    def _best_run(self, eps, tot=0, prev=None):
        for ep in eps:
            if self._same_late(prev, ep):
                m = dict(prev, items=dict(ep["items"]), lines=dict(ep["lines"]), coin=ep["coin"])
                tot += max(self.bounds(m)[0], 1) - self._best_ep(prev); prev = None
            else: tot += self._best_ep(ep); prev = ep
        return tot, prev

    def best(self):
        if getattr(self, "_best_n", None) != len(self.eps): self._best_done = self._best_run(self.eps); self._best_n = len(self.eps)
        return self._best_run([self.open], *self._best_done)[0] if self.open else self._best_done[0]


def crop_round_me(a):
    """the crop the loop's text reader gets (bodies.LoopBody.text_events): 512x192 at 1080 round my body, as a 1080-scale picture"""
    H, W = a.shape[:2]; k = W / 1920.0; cx, cy = W // 2, int(534 * k)
    c = a[max(0, cy - int(128 * k)):cy + int(64 * k), cx - int(256 * k):cx + int(256 * k)]
    if abs(k - 1.0) > .05:
        from PIL import Image; import numpy as np
        c = np.asarray(Image.fromarray(c).resize((512, 192), Image.BILINEAR))
    return c


class LoopKills:
    """the loop's hook: LoopKills().tick(loop, now). Reads what the loop already has: this tick's text events (body._text_new),
    my swing (loop.doing), this tick's picture (body.a) for the marks reader in its own process. Notes count.kill = low."""
    EVERY = .3                   # s: the marks reader's cadence (the text reader's: bodies.LoopBody.TEXT_EVERY)

    # THE CROP RING (22 Dec night: claude_66 could not be replayed as it ran: the film is the loop's frames at 1280, the readers
    # saw 1080 crops at their own moments). The crops given to the marks reader (the same 512x192 round my body the text reader
    # reads) are kept RING_S s in memory; a kill, 'kill not mine', 'count unsure' and the loop's end write the ones not yet
    # written, as runs/kills_cam/<loop start>/NNNNN.jpg (tenths of a second since the loop's start: replay.frames reads such a
    # folder) + meta.json (wall time of NNNNN = 0, every crop's wall time, the hook's ms a tick). At most RING_MB a run.
    RING_S, RING_MB = 20.0, 20.0
    RING_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", "kills_cam")

    def __init__(self, proc=True, store=None, ring=True):
        self.K = Kills(store); self.M = None; self.proc = proc; self.t_give = -9.0; self.noted = {}; self.ms = []
        self.ring = [] if ring else None; self.ring_t0 = None; self.ring_dir = None; self.ring_bytes = 0; self.ring_written = set()
        self.ring_meta = dict(t0=None, every=self.EVERY, frames=[], capped=False); self.ring_job = None

    def _ring_add(self, c, now):
        if self.ring is None: return
        if self.ring_t0 is None: self.ring_t0 = now; self.ring_meta["t0"] = round(now, 3)
        self.ring.append((now, c))
        while self.ring and now - self.ring[0][0] > self.RING_S: self.ring.pop(0)

    def ring_write(self, why=""):
        """writes the ring's crops not written yet, in a thread (JPEG coding never sits in a tick); -> how many it will write"""
        if not self.ring or self.ring_meta["capped"]: return 0
        todo = [(t, c) for t, c in self.ring if t not in self.ring_written]
        if not todo: return 0
        self.ring_written.update(t for t, _ in todo)
        if self.ring_dir is None:
            self.ring_dir = os.path.join(self.RING_DIR, time.strftime("%Y%m%d_%H%M%S", time.localtime(self.ring_t0)))
        meta, d, t0, cap = self.ring_meta, self.ring_dir, self.ring_t0, self.RING_MB * 1e6
        meta["ms_tick"] = round(sum(self.ms) / len(self.ms), 3) if self.ms else None
        def job(prev=self.ring_job):
            if prev is not None: prev.join()
            from PIL import Image; import io
            os.makedirs(d, exist_ok=True)
            for t, c in todo:
                if self.ring_bytes >= cap: meta["capped"] = True; break
                b = io.BytesIO(); Image.fromarray(c).save(b, "JPEG", quality=95); b = b.getvalue()
                with open(os.path.join(d, "%05d.jpg" % int(round((t - t0) * 10))), "wb") as f: f.write(b)
                self.ring_bytes += len(b); meta["frames"].append(round(t, 3))
            meta["why"] = meta.get("why", []) + [why]
            with open(os.path.join(d, "meta.json"), "w", encoding="utf8") as f: json.dump(meta, f)
        import threading
        self.ring_job = threading.Thread(target=job, daemon=True); self.ring_job.start()
        return len(todo)

    def tick(self, L, now):
        t0 = time.perf_counter(); body = L.body
        text = [e for e in (body.__dict__.get("_text_new") or ()) if isinstance(e, dict) and not e.get("_kills")]
        for e in text: e["_kills"] = 1
        sw = getattr(getattr(L, "doing", None), "swing", None)
        bars = []
        a = getattr(body, "a", None)
        if a is not None:
            if self.M is None:
                import marks; self.M = marks.MarksProc() if self.proc else marks.Marks()
            if now - self.t_give >= self.EVERY:
                c = crop_round_me(a).copy()
                if self.proc:
                    if self.M.give(c, now): self.t_give = now; self._ring_add(c, now)
                else: bars = self.M.feed(c, now); self.t_give = now; self._ring_add(c, now)
            if self.proc: bars = self.M.poll()
        for e in self.K.feed(now, text=text, bars=bars, swing=sw):
            if e["kind"] in ("count unsure", "kill", "kill not mine"): self.ring_write(e["kind"])
            if e["kind"] == "count unsure": L._emit("count unsure", why=e["why"], low=e["low"], high=e["high"])
            elif e["kind"] == "kill": L._emit("kill", **{("at" if k == "t" else k): v for k, v in e.items() if k != "kind"})
            elif e["kind"] == "kill not mine": L._emit("kill not mine", why=e["why"])
        s = self.K.state(now); L.kills = s
        # count.kill / kill_<kind> (kill_slime) follow LOW (at least this many: for "at least N"). count.kill_high /
        # kill_<kind>_high (kill_slime_high) follow HIGH:
        # an EXACT count stops on count.kill_best >= N - 3 (the module's header: the labelled data), then looks at each kill.
        # high can miss a kill no witness saw (claude_66 19:31: one kill, no bar, its coin line unread live).
        names = [("kill", s["low"]), ("kill_high", s["high"]), ("kill_best", s["best"])]
        for k, P in s["kinds"].items(): names += [("kill_" + safe(k), P["low"]), ("kill_" + safe(k) + "_high", P["high"])]
        for name, v in names:
            d = v - self.noted.get(name, 0)
            if d > 0: L.note(name, d); self.noted[name] = v
        self.ms.append((time.perf_counter() - t0) * 1000)
        return s

    def close(self, wait=False):
        """the loop's end: the ring is written (wait: until on disk), the marks process ends"""
        self.ring_write("loop end")
        if wait and self.ring_job is not None: self.ring_job.join()
        if self.M is not None and hasattr(self.M, "close"): self.M.close()
