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
  AN EXACT N: no reading in the loop decides the number (count.kill_best is an estimate, high and low miss kills no witness saw).
         class Rows: count.kill_ceiling = possible kills of mine, over the truth by design; and every second my weapon is in use is
         cut into numbered ROWS with their pictures kept. My eye judges the rows; count.slain is what I saw. The loop stops when
         count.kill_room = N - slain - (possible kills not judged yet) is used up. Data, no control code:
           kills.py exact 20              on the goal just set (kill_room = 20). Best measure for that goal: count.slain>=20
           sheet line                     {"when": "count.kill_room<=0", "do": "call", "why": "..."}
           and orders until               count.kill_room<1   (a `call` line is said once per rise and a new loop does not repeat it: this
                                          is what stops a loop started again before the audit, or with the last kill made)
           kills.py audit [OUT.jpg]       the pictures of the rows not judged (sends nothing; the game may be parked): drop and coin lines first;
                                          rows without a sign are left out, except those of a loop's last 3 s
           kills.py audit --all           with them; do it from 5 kills to go on: with half of the marks deleted, never looking at them let the count
                                          pass 20 in 102 and 213 of 221 orders (0 and 11 with --all from 5 to go)
           kills.py judge 3=kill 4=no 5=two rest=no      my verdicts (rest: the others shown; quiet=no: the hidden
                                          ones, once seen); slain and kill_room follow. Then go on with the sheet as it is.
         What it cannot stop: two kills in one swing when one was left to go (the second is no event of its own in time).
         Measured (kills_test.py ceiling | exact, 24 labelled windows): the ceiling ends at or over the eye's kills in 24 of 24, also with either
         half of the marks deleted, at 7.3 possible kills a true one: exact 20 takes 39 audits, so bound the bulk of a hunt by time and keep the
         ceiling for the last few kills.
         TRIED AND REJECTED 23 Dec, a tighter count by episodes (the most one witness kind says, a lost mark that comes back taken off): ratio
         3.3, still 24 audits; late in 3 of 24 windows; with half of the marks deleted it passed 20 in 220 of 221 orders. Its variants: ratio
         4.3, never late, 27 audits | 3.3, marks counted only once settled, 10 audits, over 20 in 59 of 221.
  kind   the only kind of the store whose drops the episode has ('slime' with Gel), 'mixed' when several, else 'unknown kind'.
         Counters for every kind: count.kill_<kind> (low) and kill_<kind>_high, the name lower case, spaces as '_'.
         AT LEAST N of a kind uses its low (count.kill_slime). For an exact N of one kind I judge only that kind as kill.
  NOT MINE: a low bar gone far from my swing, or while I do not swing (lava, a fall, another creature: the slime that landed on a
  bunny, claude_64 279 s) is said as 'kill not mine' and never counted.

    K = Kills(store=None|path|dict); K.feed(t, text=[...], bars=[...], swing={...}) -> events
    K.state() -> {sure, low, high, last, open, kind, kinds={kind: {sure, low, high}}, and each kind's state_key (slime)}
    Loop hook: LoopKills().tick(loop, now) (loop.py), the marks reader in its own process (marks.MarksProc), fed the same crop
    round my body that the text reader gets, every TEXT_EVERY s: the loop's own cost is one pickle of a 512x192 picture.
"""
import glob, json, math, os, sys, time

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


class Rows:
    """The ceiling and the evidence. SIGNS (each a possible kill of mine, wherever it was, while my weapon was in use or up to OLD_S after):
        lost    a creature's mark not found in the next picture read; once for each mark (near or far, low or high, at the edge or not)
        drop    a drop line: as many kills as it can stand for (Gel 2 = two); a coin line: one
        hit     a damage number of mine with no creature mark beside it in time: the thing hit was dead or out of the crop
    total = their sum, never paired with each other: two signs of one kill count two, so a kill needs only ONE sign to be in it.
    Rows tile all the time my weapon was in use (a sign's row begins up to LEAD before it: a line comes after its kill; ends POST
    after its last), so a kill with no sign at all is still in a picture I look at: a row with n = 0 is a row without signs."""
    POST = 1.5          # s kept after a row's last sign
    PRE, LEAD = 1.0, 3.0    # s kept before a lost mark's last sight / before a line's first read (CLOSE: a pickup within 3 s of its kill)
    CAP = 5.0           # s: a row is cut after this, so that a handful of pictures shows it
    BESIDE = .5         # s: a damage number with a mark seen this close before it is a hit on that creature: its loss will be the sign
    WAIT = .3           # s a damage number waits for a mark (one picture of the marks reader)

    def __init__(self, D):
        self.D = D; self.total = 0; self.cur = None; self.end = -1e18; self.used = None
        self.seen = {}; self.known = set(); self.mark = -1e18; self.hits = []; self.t_hit = -1e18

    def forget(self):
        """I judged while this loop lives: what is counted was given back, so each mark still alive may be counted again"""
        self.known.clear()

    def _close(self, b):
        c, self.cur = self.cur, None; c["b"] = max(c["a"], b); self.end = c["b"]
        return [c]

    def _sign(self, t, a, n, word):
        out = []; c = self.cur
        if c and c["last"] is not None and (t - c["last"] > self.POST or t - c["s"] > self.CAP): out += self._close(min(t, c["last"] + self.POST)); c = None
        if c and c["last"] is None:
            if a - c["a"] >= 1.0: out += self._close(a); c = None         # the time without signs stays a row of its own
            else: c["s"] = t
        if c is None: c = self.cur = dict(a=max(a, self.end), s=t, last=t, n=0, w=[])
        c["last"] = t; c["n"] += n; c["w"].append(word); self.total += n
        return out

    def feed(self, t, text=(), bars=(), active=None, read=None):
        """read: the time of the newest picture the marks reader has finished (None: not known; only its own `gone` tells a loss).
        active None (nobody says whether I swing) counts as in use. -> the rows closed now"""
        out = []
        if active or active is None: self.used = t
        use = self.used is not None and t - self.used <= OLD_S
        for e in bars or ():
            k = e.get("kind")
            if k == "creature_gone":
                i = e.get("id", ("gone", e.get("last_seen", t), e.get("dx"))); ls = e.get("last_seen", e.get("t", t)); self.seen.pop(i, None)
                if use and i not in self.known: self.known.add(i); out += self._sign(t, ls - self.PRE, 1, "mark lost")
            elif k in ("creature_at", "creature_hurt"):
                te = e.get("t", t); self.mark = max(self.mark, te)
                for b in e.get("bars") or (e,):
                    if "id" in b: self.seen[b["id"]] = te
        if use and read is not None:
            for i, ls in list(self.seen.items()):
                if ls < read - .05 and i not in self.known: self.known.add(i); out += self._sign(t, ls - self.PRE, 1, "mark lost")
        for e in text or ():
            te = e.get("t", t)
            if not use: continue
            if e.get("kind") == "damage_dealt": self.hits.append(te)
            if e.get("kind") != "pickup" or not e.get("item"): continue
            it = _item(e["item"]); n = int(e.get("count") or 1)
            if it in self.D.rule:
                _, a, _, always = self.D.rule[it]; out += self._sign(t, te - self.LEAD, max(1, n // a) if always else 1, "%s %d" % (it, n))
            elif it in self.D.coins: out += self._sign(t, te - self.LEAD, 1, "coins")
        while self.hits and t - self.hits[0] >= self.WAIT:
            h = self.hits.pop(0)
            if self.mark < h - self.BESIDE and h - self.t_hit > self.BESIDE: self.t_hit = h; out += self._sign(t, h - self.LEAD, 1, "hit, no mark")
        c = self.cur
        if c and c["last"] is not None and t - c["last"] > self.POST: out += self._close(c["last"] + self.POST)
        c = self.cur
        if c and c["last"] is None and (not use or t - c["a"] > self.CAP): out += self._close(t)
        if use and self.cur is None: self.cur = dict(a=self.end if t - self.end < self.POST + 1 else t, s=t, last=None, n=0, w=[])
        return out

    def close(self, t):
        return self._close(t) if self.cur else []


class Kills:
    def __init__(self, store=None):
        self.D = Drops.load(store)
        self.R = Rows(self.D); self.rows = []       # the ceiling's signs; rows closed since the last take_rows
        self.eps = []            # closed episodes
        self.open = None         # the open episode
        self.last_swing = None   # t of the last tick my swing was active
        self.reach = REACH
        self.said_unsure = False
        self.not_mine = []

    # ---- inputs
    def take_rows(self): r, self.rows = self.rows, []; return r

    def feed(self, t, text=(), bars=(), swing=None, read=None):
        out = []
        a = _ok_swing(swing)
        self.rows += self.R.feed(t, text, bars, a, read)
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
        S["best"] = self.best(); S["ceiling"] = self.R.total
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
        self.gid = None; self.row_n = 0; self.room = None; self.wait = []

    def _ring_add(self, c, now):
        if self.ring is None: return
        if self.ring_t0 is None: self.ring_t0 = now; self.ring_meta["t0"] = round(now, 3)
        self.ring.append((now, c))
        while self.ring and now - self.ring[0][0] > self.RING_S: self.ring.pop(0)

    # THE ROWS' PICTURES (23 Dec): for a goal with an exact count (kills.py exact N) every closed row's crops are written as it closes, past
    # RING_MB (up to ROWS_MB a loop), and the row goes to its goal's ledger, which outlives the loop: RING_DIR/rows_<goal id>.jsonl
    ROWS_MB = 80.0

    def _rows(self, L, now, last=False):
        """the rows closed since the last tick, numbered on through the goal's loops, with the names of their pictures"""
        G = getattr(getattr(L, "goal", None), "G", None); new = self.K.take_rows()
        if self.ring is None or not G or not G.get("kill_exact") or G.get("ended"): self.wait = []; return
        if G.get("id") != self.gid: self.gid = G.get("id"); self.row_n = len(ledger(self.gid, self.RING_DIR)[0])
        self.wait += new
        # a mark reader's picture is given before it is read: a row is written once the pictures up to its end are in the ring
        while self.wait and (last or now - self.wait[0]["b"] > self.EVERY):
            r = self.wait.pop(0); self.row_n += 1
            keep = [(t, c) for t, c in self.ring if r["a"] - .05 <= t <= r["b"] + self.EVERY]
            row = dict(row=self.row_n, a=round(r["a"], 2), b=round(r["b"], 2), n=r["n"], w=r["w"])
            self.ring_write("row %d" % self.row_n, keep, row)

    def ring_write(self, why="", keep=None, row=None):
        """writes the ring's crops not written yet (keep: only these, a row's), in a thread (JPEG coding never sits in a tick); -> how
        many it will write"""
        if row is None and (not self.ring or self.ring_meta["capped"]): return 0
        todo = [(t, c) for t, c in (self.ring if keep is None else keep) if t not in self.ring_written]
        if not todo and row is None: return 0
        self.ring_written.update(t for t, _ in todo)
        if self.ring_dir is None and self.ring_t0 is not None:
            self.ring_dir = os.path.join(self.RING_DIR, time.strftime("%Y%m%d_%H%M%S", time.localtime(self.ring_t0)))
        meta, d, t0, cap = self.ring_meta, self.ring_dir, self.ring_t0, (self.RING_MB if row is None else self.ROWS_MB) * 1e6
        path = ledger_path(self.gid, self.RING_DIR) if row is not None else None
        meta["ms_tick"] = round(sum(self.ms) / len(self.ms), 3) if self.ms else None
        def job(prev=self.ring_job):
            if prev is not None: prev.join()
            from PIL import Image; import io
            if d is not None: os.makedirs(d, exist_ok=True)
            for t, c in todo:
                if self.ring_bytes >= cap:
                    if row is None: meta["capped"] = True
                    break
                b = io.BytesIO(); Image.fromarray(c).save(b, "JPEG", quality=95); b = b.getvalue()
                with open(os.path.join(d, "%05d.jpg" % int(round((t - t0) * 10))), "wb") as f: f.write(b)
                self.ring_bytes += len(b); meta["frames"].append(round(t, 3))
            if row is not None:
                has = set(meta["frames"]); row["dir"] = d and os.path.basename(d)
                row["pics"] = [["%05d.jpg" % int(round((t - t0) * 10)), round(t, 2)] for t, _ in keep if round(t, 3) in has]
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "a", encoding="utf8") as f: f.write(json.dumps(row) + "\n")
            else: meta["why"] = meta.get("why", []) + [why]
            if d is not None:
                with open(os.path.join(d, "meta.json"), "w", encoding="utf8") as f: json.dump(meta, f)
        import threading
        self.ring_job = threading.Thread(target=job, daemon=True); self.ring_job.start()
        return len(todo)

    def tick(self, L, now):
        t0 = time.perf_counter(); body = L.body
        text = [e for e in (body.__dict__.get("_text_new") or ()) if isinstance(e, dict) and not e.get("_kills")]
        for e in text: e["_kills"] = 1
        sw = getattr(getattr(L, "doing", None), "swing", None)
        bars, read = [], None
        room = getattr(L, "count", {}).get("kill_room")
        if room is not None and self.room is not None and room > self.room: self.K.R.forget()       # judged while this loop lives
        a = getattr(body, "a", None)
        if a is not None:
            if self.M is None:
                import marks; self.M = marks.MarksProc() if self.proc else marks.Marks()
            if now - self.t_give >= self.EVERY:
                c = crop_round_me(a).copy()
                if self.proc:
                    if self.M.give(c, now): self.t_give = now; self._ring_add(c, now)
                else: bars = self.M.feed(c, now); self.t_give = now; self._ring_add(c, now)
            if self.proc: read = None if getattr(self.M, "busy", True) else self.t_give; bars = self.M.poll()      # busy read first: what it had is in the poll
            else: read = self.t_give
            for e in bars or ():                                    # where the creatures I have hurt are, for whoever faces them (holds.hurt_now); no count
                if e["kind"] == "creature_at": L.hurt = (now, body.x() if hasattr(body, "x") else 0.0, e["bars"], {b["id"] for b in getattr(L, "hurt", ((), 0, ()))[2]})
        for e in self.K.feed(now, text=text, bars=bars, swing=sw, read=read):
            if e["kind"] in ("count unsure", "kill", "kill not mine"): self.ring_write(e["kind"])
            if e["kind"] == "count unsure": L._emit("count unsure", why=e["why"], low=e["low"], high=e["high"])
            elif e["kind"] == "kill": L._emit("kill", **{("at" if k == "t" else k): v for k, v in e.items() if k != "kind"})
            elif e["kind"] == "kill not mine": L._emit("kill not mine", why=e["why"])
        s = self.K.state(now); L.kills = s
        # count.kill / kill_<kind> (kill_slime) follow LOW (at least this many: for "at least N"). count.kill_high /
        # kill_<kind>_high (kill_slime_high) follow HIGH:
        # an EXACT count uses neither: count.kill_room and my eye (the module's header).
        # high can miss a kill no witness saw (claude_66 19:31: one kill, no bar, its coin line unread live).
        names = [("kill", s["low"]), ("kill_high", s["high"]), ("kill_best", s["best"]), ("kill_ceiling", s["ceiling"])]
        for k, P in s["kinds"].items(): names += [("kill_" + safe(k), P["low"]), ("kill_" + safe(k) + "_high", P["high"])]
        for name, v in names:
            d = v - self.noted.get(name, 0)
            if d > 0:
                L.note(name, d); self.noted[name] = v
                if name == "kill_ceiling" and room is not None: L.note("kill_room", -d)
        self.room = getattr(L, "count", {}).get("kill_room"); self._rows(L, now); self._L = L; self._now = now
        self.ms.append((time.perf_counter() - t0) * 1000)
        return s

    def close(self, wait=False):
        """the loop's end: the ring is written (wait: until on disk), the marks process ends"""
        self.ring_write("loop end")
        if getattr(self, "_L", None) is not None: self.K.rows += self.K.R.close(self._now); self._rows(self._L, self._now, last=True)
        if wait and self.ring_job is not None: self.ring_job.join()
        if self.M is not None and hasattr(self.M, "close"): self.M.close()


# ---------------------------------------------------------------- the audit: my eye on the rows (no key, no game; the files only)
VERDICT = {"no": 0, "kill": 1, "two": 2}


def ledger_path(gid, d=None): return os.path.join(d or LoopKills.RING_DIR, "rows_%s.jsonl" % gid)


def ledger(gid, d=None):
    """-> (the goal's rows in order, {row number: my verdict as a number})"""
    rows, said = [], {}
    try:
        with open(ledger_path(gid, d), encoding="utf8") as f: L = [json.loads(l) for l in f if l.strip()]
    except OSError: return rows, said
    for e in L:
        if "row" in e: rows.append(e)
        else: said.update({int(k): v for k, v in e["judged"].items()})
    return rows, said


def room_now(G, d=None):
    """count.slain and count.kill_room of the goal from its ledger: room = N - slain - the possible kills not judged. A possible kill
    counted by a loop that ended before its row was kept is never judged and stays in (the safe side); -> how many such"""
    rows, said = ledger(G["id"], d); C = G.setdefault("count", {})
    left = C.get("kill_ceiling", 0) - G.get("kill_base", 0) - sum(r["n"] for r in rows if r["row"] in said)
    C["slain"] = float(sum(said.values())); C["kill_room"] = float(G["kill_exact"] - C["slain"] - left)
    return left - sum(r["n"] for r in rows if r["row"] not in said)


def to_look(rows, said=(), cut=Rows.LEAD):
    """the rows not judged that need my eye, those with a drop or coin line first; -> (them, how many quiet ones are left out). A loop's rows of
    its last `cut` s are always there: the sign of a kill in them may have come after its end"""
    end = {}
    for r in rows: end[r.get("dir")] = max(end.get(r.get("dir"), 0), r["b"])
    todo = [r for r in rows if r["row"] not in said]; L = [r for r in todo if r["n"] or r["b"] >= end[r.get("dir")] - cut]
    return sorted(L, key=lambda r: (all(w in ("mark lost", "hit, no mark") for w in r["w"]), not r["n"], r["row"])), len(todo) - len(L)


PICS, SIZE, PAGE = 6, (384, 144), 10         # pictures a row, the size of one, rows a page (see `audit`)


def pick(pics, n):
    """n of a row's pictures, evenly spread, its first and last among them"""
    return pics if len(pics) <= n else [pics[round(i * (len(pics) - 1) / (n - 1))] for i in range(n)]


def sheet(rows, out, d=None, pics=None, size=None, page=None):
    """rows of the ledger -> the contact sheet, page by page: -> the files written"""
    from PIL import Image, ImageDraw
    pics, (w, h), page = pics or PICS, size or SIZE, page or PAGE; files = []; stem, ext = os.path.splitext(out); top = 13
    for p in range(0, len(rows), page):
        part = rows[p:p + page]; S = Image.new("RGB", (pics * w, len(part) * (h + top)), (30, 30, 30)); D = ImageDraw.Draw(S)
        for i, r in enumerate(part):
            y = i * (h + top); words = {}
            for x in r["w"]: words[x] = words.get(x, 0) + 1
            D.text((4, y + 1), "ROW %d   %s   %.1f s   possible kills %d   %s%s" % (r["row"], time.strftime("%H:%M:%S", time.localtime(r["a"])), r["b"] - r["a"], r["n"],
                   ", ".join(k + (" x%d" % v if v > 1 else "") for k, v in words.items()) or "no sign", "" if r["pics"] else "   NO PICTURES KEPT"), fill=(255, 230, 0))
            for j, (f, t) in enumerate(pick(r["pics"], pics)):
                try: im = Image.open(os.path.join(d or LoopKills.RING_DIR, r["dir"], f)).convert("RGB").resize((w, h), Image.LANCZOS)
                except OSError: continue
                g = im.convert("L").resize((1, 1), Image.BOX).getpixel((0, 0))
                if g < 45: im = im.point([round(255 * (v / 255) ** .5) for v in range(256)] * 3)       # night: brightened, or a dark row cannot be judged
                S.paste(im, (j * w, y + top)); D.text((j * w + 3, y + top + 2), "+%.1f" % (t - r["a"]), fill=(255, 255, 0))
        f = out if len(rows) <= page else "%s_%d%s" % (stem, p // page + 1, ext)
        S.save(f, quality=88); files.append(f)
    return files


def main(a, path=None, status=None, d=None, say=print):
    """kills.py exact N | audit [OUT.jpg] [--all: the quiet rows too] | judge ROW=no|kill|two|NUMBER ... [A-B=...] [rest=...: all others shown] [quiet=...: the hidden rows]: on the current goal (goal.json)"""
    import goalrec
    path, status = path or goalrec.GOAL, status or goalrec.STATUS; G = goalrec.load(path); cmd = a[0] if a else ""
    if cmd not in ("exact", "audit", "judge"): say(main.__doc__); return 2
    if G is None: say("no goal: set it first (live.py goal set ...)"); return 2
    if cmd == "exact":
        if not G.get("kill_exact"): G["kill_base"] = G.get("count", {}).get("kill_ceiling", 0)       # counted before the rows were kept: not of this count
        G["kill_exact"] = int(a[1]); room_now(G, d); goalrec.save(G, path, status)
        say("exact count %d: count.kill_room = %g. Sheet: when count.kill_room<=0 -> call; orders until: count.kill_room<1" % (G["kill_exact"], G["count"]["kill_room"])); return 0
    if not G.get("kill_exact"): say("this goal has no exact count: kills.py exact N"); return 2
    rows, said = ledger(G["id"], d); todo = [r for r in rows if r["row"] not in said]
    if cmd == "judge":
        new = {}
        try:
            for x in a[1:]:
                k, _, v = x.partition("="); v = VERDICT[v] if v in VERDICT else int(v)
                if v < 0: raise ValueError(x)
                if k in ("rest", "quiet"):                      # rest: what `audit` showed; the hidden ones stay open until I have looked (--all)
                    seen = {r["row"] for r in to_look(rows, said)[0]}; hit = [r["row"] for r in todo if r["row"] not in new and (r["row"] in seen) == (k == "rest")]
                else:
                    lo, _, hi = k.partition("-"); hit = list(range(int(lo), int(hi or lo) + 1))
                    if not set(hit) <= {r["row"] for r in rows}: raise ValueError(x + ": no such row")
                new.update({i: v for i in hit})
        except (ValueError, KeyError) as e: say("judge: %s; nothing recorded. ROW=no|kill|two|NUMBER, A-B=..., rest=..., quiet=..." % e); return 2
        if not new: say("judge: nothing given"); return 2
        with open(ledger_path(G["id"], d), "a", encoding="utf8") as f: f.write(json.dumps(dict(judged=new, at=round(time.time(), 1))) + "\n")
        said.update(new); todo = [r for r in rows if r["row"] not in said]
    lost = room_now(G, d); goalrec.save(G, path, status); C = G["count"]
    if cmd == "audit":
        every = "--all" in a; a = [x for x in a if x != "--all"]; look, quiet = (todo, 0) if every else to_look(rows, said)
        out = os.path.abspath(a[1]) if len(a) > 1 else os.path.join(d or LoopKills.RING_DIR, "audit_%s.jpg" % G["id"])
        if look:
            for f in sheet(look, out, d): say(f)
        if quiet: say("%d quiet row(s) without a sign left out (audit --all shows them, then judge quiet=no). Do that from 5 kills to go on: a kill whose signs were all missed is only there" % quiet)
        say("%d row(s) to judge%s. A row counts the creatures of mine that die IN it; a drop line alone at a row's start is the row before's kill." % (
            len(look), ", among rows %d-%d, drop and coin lines first" % (todo[0]["row"], todo[-1]["row"]) if look else ""))
    say("slain %g of %d, count.kill_room %g; rows not judged %d%s" % (C["slain"], G["kill_exact"], C["kill_room"], len(todo),
        "; %g possible kill(s) with no row on record (a loop that did not end by itself): they keep the room short" % lost if lost > 0 else ""))
    return 0


if __name__ == "__main__":
    sys.path[:0] = [p for p in (os.path.dirname(os.path.abspath(__file__)),) if p not in sys.path]
    sys.exit(main(sys.argv[1:]))
