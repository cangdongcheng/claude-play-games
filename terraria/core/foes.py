"""core/foes.py   Level L2 of the levelled simulation (docs/sim_levels_2026-12-20.md): one enemy kind (slime) against my sword, by day.

FoeWorld extends world.World (L0/L1 body physics unchanged, inherited) with slimes. The REAL loop.Loop and holds units run on it.
Every number is looked up at run time in foes_calib.json (measured, with n) and world_calib.json; a number the file does not hold
measured is taken from PLACEHOLDERS below, marked "placeholder, unmeasured". The lookup searches foes_calib.json for a recognisable
key (regex), so when a measured value appears there it is used with no edit and the placeholder drops out of the count.
`sources()` lists where each number came from.

Model (assumptions said here, not measured unless the table says so):
  slime   waits on the ground (seconds drawn from the measured ground time), then hops TOWARD me (5 of 5 measured) with a height and
          a length drawn uniformly in the measured ranges; it rises and falls with the world's gravity (world.G, my own jump's), so its
          flight time follows from the height (checked against the measured air time in the selftest). It lands on the terrain; a wall
          stops it sideways. A slime's first wait at the start of a run is drawn in [0, ground max] (its phase is not read).
  contact my box (2 x 3 tiles) overlapping the slime's box hurts me by a value drawn from the measured contact damages, unless I am
          inside the immune gap (the measured SHORTEST gap between hits: an upper bound on the game's own). I am thrown away from the
          slime the measured knockback distance over the measured time (both from the same measurement: shift 0.6 s after the hit)
          and up by the 'about 1.1 tiles' of the same entry's note. ASSUMED from the films' description: during the throw my legs
          keys do nothing (the throw sets my sideways motion); the hand (sword) keeps working.
  sword   while the hand holds use with the sword in hand (world.item, after the measured select time), a swing starts every
          measured swing period; a swing covers the side the pointer points: sideways from my centre out to REACH_SIDE, up from my
          feet to my centre + REACH_UP (and half a tile below my feet). A slime whose box touches that area during a swing takes one
          hit per swing (damage drawn from the measured values), is thrown away from me SLIME_THROW tiles over SLIME_THROW_S s,
          and dies after the hits per kill of its kind (DOCUMENTED: wiki_2026_12_20.hits_per_kill_derived, a third status beside
          measured and placeholder; the kind read from guard_runs' kind text; a kind not listed gets the placeholder). A health bar
          seen at the start (already hurt) is not used. The pick does not hurt slimes here (its damage is unmeasured).
  hops    a hop goes toward me with the measured share (foes_track: 8 of 9), else away. Where two measurements of one number exist,
          the one with the larger n is used (foes_track's tracker, n 9, over the first by-eye n 2-3).
  unseen  body.reading("enemy") stays UNKNOWN (as live today). body.knock(t) returns the side I was thrown to by a hit near t: the
          live land-slide reader, assumed to read right.
  no new slimes arrive during a run (that is L3). No life regeneration (unmeasured; seen live, e.g. 40.5 -> 43.2 in 16 s).

    FoeWorld(terrain, foes=[dict(x=tiles east of me, y=None|height, air=False)], seed=0, life=100, ...)
    python -X utf8 foes.py selftest | sources
"""
import json, math, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import world

# ONE table of the numbers foes_calib.json does not hold measured (at the time of writing). Each: key regex to look for in
# foes_calib.json, the placeholder value, and why that value. A key found there with a number replaces the placeholder.
PLACEHOLDERS = {
    "sword_reach_side":  dict(rx=r"reach.*(side|by_damage)|sword_reach_side", value=2.5, why="the drawn tip (2.5 side, n=2, not by damage numbers)"),
    "sword_reach_up":    dict(rx=r"reach.*up|sword_reach_up", value=3.1, why="the drawn tip (3.1 up, n=2, not by damage numbers)"),
    "slime_throw_tiles": dict(rx=r"slime_knockback_by_my_sword|slime_throw|knockback_on_slime", value=3.0, why="chosen, nothing read"),
    "slime_throw_s":     dict(rx=r"slime_knockback_seconds|slime_throw_s", value=.4, why="chosen, nothing read"),
    "hits_per_kill":     dict(rx=r"hits_per_kill", value=3, why="chosen, nothing read (kills seen 6, hits before each not counted)"),
    "slime_width":       dict(rx=r"slime_width|slime_box_w", value=2.0, why="chosen, nothing read"),
    "slime_height":      dict(rx=r"slime_height|slime_box_h", value=1.5, why="chosen, nothing read"),
}
OVERRIDE = {}                                     # sim_gap_L2 may set tuned placeholder values here (only placeholders)


def _cal():
    return json.load(open(os.path.join(HERE, "foes_calib.json"), encoding="utf8"))


def _walk(d, path=()):
    if isinstance(d, dict):
        for k, v in d.items():
            yield path + (k,), v
            yield from _walk(v, path + (k,))


def _num(v, sub=None):
    """A measured number in v, or None ('not measured' strings, notes)."""
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, dict):
        if sub and isinstance(v.get(sub), (int, float)): return float(v[sub])
        for k in ("value", "median"):
            if isinstance(v.get(k), (int, float)): return float(v[k])
    return None


class Numbers:
    """Every number of L2 with its source: (value or values list, source text)."""
    def __init__(self):
        C = _cal(); s = C["slime"]; w = C.get("my_sword_hurtful_wooden_sword", {}); self.src = {}
        def m(name, d, how=None):
            self.src[name] = f"foes_calib {how}: n={d.get('n')}" + (" (few)" if d.get("few") else ""); return d
        # measured numbers: a later measurement with more n is preferred (the tracker's, n 9) over the first by-eye ones (n 2-3)
        T = C.get("foes_track_2026_12_20", {})
        def best(name, pairs, note=""):
            ok = [(k, d) for k, d in pairs if isinstance(d, dict) and d.get("n") and (d.get("values") or d.get("min") is not None)]
            k, d = max(ok, key=lambda kd: kd[1]["n"]); return m(name, d, k + note)
        self.ground = best("ground_s", [("slime.seconds_on_ground_between_hops", s.get("seconds_on_ground_between_hops")), ("foes_track_2026_12_20.slime_ground_s_before_hop", T.get("slime_ground_s_before_hop"))])
        self.air = best("air_s", [("slime.seconds_in_air_per_hop", s.get("seconds_in_air_per_hop")), ("foes_track_2026_12_20.slime_hop_air_s", T.get("slime_hop_air_s"))], " (check only)")
        self.hop_len = best("hop_length", [("slime.hop_length_tiles", s.get("hop_length_tiles")), ("foes_track_2026_12_20.slime_hop_length_tiles", T.get("slime_hop_length_tiles"))])
        self.hop_h = best("hop_height", [("slime.hop_height_tiles", s.get("hop_height_tiles")), ("foes_track_2026_12_20.slime_hop_height_tiles", T.get("slime_hop_height_tiles"))])
        tw = max([d for d in (s.get("hops_toward_me"), T.get("slime_hops_toward_me")) if isinstance(d, dict) and d.get("n")], key=lambda d: d["n"])
        self.toward = tw["toward"] / tw["n"]; self.src["hops_toward"] = f"foes_calib hops toward me {tw['toward']} of {tw['n']}"
        # documented (the game's wiki, a third status: usable, named, not counted among the unmeasured placeholders)
        Wk = C.get("wiki_2026_12_20", {}); hk = Wk.get("hits_per_kill_derived")
        self.hpk_kind = {k: v for k, v in hk.items() if isinstance(v, (int, float))} if isinstance(hk, dict) else {}
        if self.hpk_kind: self.src["hits_per_kill_kind"] = f"DOCUMENTED wiki_2026_12_20.hits_per_kill_derived by kind {self.hpk_kind} (life / 8 a hit; not counted on film)"
        self.dmg = m("contact_damage", s["contact_damage_to_me_life_points"], "slime.contact_damage_to_me_life_points")
        self.kb = m("knockback_me", s["knockback_on_me_tiles"], "slime.knockback_on_me_tiles")
        how = s["knockback_on_me_tiles"].get("how", "")
        t = re.search(r"([\d.]+) s after the hit", how); u = re.search(r"about ([\d.]+) tiles? at", how)
        self.kb_s = float(t.group(1)) if t else .6; self.src["knockback_me_s"] = f"foes_calib slime.knockback_on_me_tiles.how ('{t.group(0) if t else 'MISSING'}'), n=15"
        self.kb_up = float(u.group(1)) if u else 0.0; self.src["knockback_me_up"] = f"foes_calib slime.knockback_on_me_tiles.how ('{u.group(0) if u else 'MISSING'}'), n not stated"
        inv = m("immune_s", s["invulnerability_after_hit_s"], "slime.invulnerability_after_hit_s min (shortest gap; an upper bound)")
        self.immune = float(inv["min"])
        self.sword_dmg = m("sword_damage", w["damage_per_hit_on_slimes"], "my_sword.damage_per_hit_on_slimes")
        sw = w["seconds_per_swing"]; self.swing = float(sw["median"]); self.src["swing_s"] = f"foes_calib my_sword.seconds_per_swing median, n={sw['n']} (few)"
        # by eye (l2_by_eye.json, tune films): the sword's swept arc and the slime's box
        self.arc, self.box_kind, eye = None, {}, {}
        try: B = json.load(open(os.path.join(HERE, "l2_by_eye.json"), encoding="utf8"))
        except Exception: B = {}
        A = B.get("sword_arc")
        if A and A.get("swings"):
            pts = []
            for sw_ in A["swings"]:
                P_ = sw_["end"] - sw_["start"]
                pts += [((f[0] - sw_["start"]) / P_, f[1], f[2]) for f in sw_["frames"] if f[1] is not None]
            pts.sort(); bins = 12; tab = []
            for b in range(bins):                                    # mean tip per twelfth of the swing (pooled swings)
                q = [p_ for p_ in pts if b / bins <= p_[0] < (b + 1) / bins]
                if q: tab.append(((b + .5) / bins, sum(x[1] for x in q) / len(q), sum(x[2] for x in q) / len(q)))
            self.arc = tab; per = A["period_s"]; self.swing = float(per["median"])
            self.src["swing_s"] = f"MEASURED by eye l2_by_eye.sword_arc.period_s median {self.swing}, n={per['n']} (claude_28, 30 frames/s; foes_calib's .4 s n=3 not used)"
            rt = A["reach_tiles"]; eye["sword_reach_side"] = (rt["side_front"], f"l2_by_eye.sword_arc.reach_tiles.side_front, n={rt['n']} swings")
            eye["sword_reach_up"] = (rt["up"], f"l2_by_eye.sword_arc.reach_tiles.up, n={rt['n']} swings")
            self.src["sword_arc"] = (f"MEASURED by eye l2_by_eye.sword_arc: {len(pts)} frames of {len(A['swings'])} swings, binned in 12 phases; a slime is hit when its box "
                                     "meets the blade (segment from my centre to the tip at that phase), once a swing")
        for k_, v_ in (B.get("slime_box_tiles") or {}).items():
            if isinstance(v_, dict) and v_.get("width"): self.box_kind[k_] = (float(v_["width"]), float(v_["height"])); self.src[f"slime_box_{k_}"] = f"MEASURED by eye l2_by_eye.slime_box_tiles.{k_} {v_['width']} x {v_['height']}, n={v_['n']}"
        if self.box_kind:
            eye["slime_width"] = (self.box_kind.get("present", next(iter(self.box_kind.values())))[0], "l2_by_eye.slime_box_tiles (by kind, above)")
            eye["slime_height"] = (self.box_kind.get("present", next(iter(self.box_kind.values())))[1], "l2_by_eye.slime_box_tiles (by kind, above)")
        self.ph = {}; self.placeholders = []
        for name, p in PLACEHOLDERS.items():
            got = None
            for path, v in _walk(C):
                if re.search(p["rx"], path[-1]):
                    sub = "up" if name.endswith("_up") else ("side" if name.endswith("_side") else None)
                    x = _num(v, sub)
                    if x is not None: got = (x, "foes_calib " + ".".join(path) + (f": n={v.get('n')}" if isinstance(v, dict) else "")); break
            if got: self.ph[name] = got[0]; self.src[name] = "MEASURED " + got[1]
            elif name in eye: self.ph[name] = eye[name][0]; self.src[name] = f"MEASURED by eye {eye[name][1]} = {eye[name][0]}"
            elif name == "hits_per_kill" and self.hpk_kind:
                self.ph[name] = p["value"]; self.src[name] = f"documented by kind (above); a kind not listed there would get the placeholder {p['value']} (counted then: see FoeWorld.ph_used)"
            else:
                val = OVERRIDE.get(name, p["value"]); self.ph[name] = val; self.placeholders.append(name)
                self.src[name] = f"placeholder, unmeasured ({'tuned on tune rows' if name in OVERRIDE else p['why']}) = {val}"
        self.src["gravity"] = f"world.G = {world.G:.2f} tiles/s2 (my own jump: world_calib jump_height n=101, jump_length n=13, run_speed n=49)"

    def draw(self, d, rng):
        if d.get("values") and len(d["values"]) >= 5: return float(rng.choice(d["values"]))      # enough values: the empirical spread
        return rng.uniform(float(d["min"]), float(d["max"]))                                   # few: uniform in the measured range


class Slime:
    def __init__(self, x, y, wait): self.x, self.y, self.vx, self.vy, self.air, self.wait, self.hits, self.alive, self.hit_by = x, y, 0.0, 0.0, False, wait, 0, True, -1
    w, h = 2.0, 1.5
    def box(self, N): return (self.x - self.w / 2, self.x + self.w / 2, self.y, self.y + self.h)


def kind_key(kind):
    """'present slime (green, yellow present)' -> yellow_present; 'blue slime' -> blue; else None."""
    k = str(kind or "").lower(); m = re.search(r"(\w+) present\)", k)
    if m: return m.group(1) + "_present"
    m = re.match(r"\s*(\w+) slime", k); return m.group(1) if m else None


def arc_tip(tab, ph):
    """Tip (dx toward the facing side, up) at phase ph in [0, 1), linear between the binned measured phases (wrapping round)."""
    n = len(tab); ext = [(p - 1, x, y) for p, x, y in tab[-1:]] + list(tab) + [(p + 1, x, y) for p, x, y in tab[:1]]
    for (p0, x0, y0), (p1, x1, y1) in zip(ext, ext[1:]):
        if p0 <= ph <= p1:
            a = (ph - p0) / max(1e-9, p1 - p0); return (x0 + a * (x1 - x0), y0 + a * (y1 - y0))
    return tab[0][1:]


def seg_box(seg, b):
    """Does the segment (x0, y0, x1, y1) meet the box (xa, xb, ya, yb)? (Liang-Barsky)"""
    x0, y0, x1, y1 = seg; dx, dy = x1 - x0, y1 - y0; t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - b[0]), (dx, b[1] - x0), (-dy, y0 - b[2]), (dy, b[3] - y0)):
        if abs(p) < 1e-12:
            if q < 0: return False
        else:
            r = q / p
            if p < 0: t0 = max(t0, r)
            else: t1 = min(t1, r)
            if t0 > t1: return False
    return True


def overlap(a, b): return a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]


class FoeWorld(world.World):
    def __init__(self, terrain=None, foes=(), seed=0, **kw):
        super().__init__(terrain, **kw)
        self.N = Numbers(); self.rng = random.Random(seed)
        self.slimes = []; self.ph_used = set()
        for f in foes:
            kk = kind_key(f.get("kind")); B = self.N.box_kind
            bw, bh = B.get("present" if kk and kk.endswith("_present") else "plain", (self.N.ph["slime_width"], self.N.ph["slime_height"])) if B else (self.N.ph["slime_width"], self.N.ph["slime_height"])
            x = self.mx + float(f["x"]); y = self.sfloor(x, 30.0, bw)
            gmax = max(self.N.ground.get("values") or [self.N.ground.get("max", 0)])
            s = Slime(x, y, self.rng.uniform(0, float(gmax)))
            s.kind = kk; s.w, s.h = bw, bh
            s.hpk = self.N.hpk_kind.get(kk) if kk in self.N.hpk_kind and "hits_per_kill" not in OVERRIDE else None
            if s.hpk is None: s.hpk = self.N.ph["hits_per_kill"]; self.ph_used.add("hits_per_kill")
            if f.get("air"): s.wait = 0.0                                  # read in the air: a hop starting now (its phase is not read)
            self.slimes.append(s)
        self.imm_until, self.kb_until, self.kb_dir, self.kb_v = -9.0, -9.0, 0, 0.0
        self.hits, self.knocks, self.sword_hits, self.kills = [], [], [], []
        self._use, self._side, self.use_t0 = False, None, None

    # ---- slime terrain
    def scols(self, x, w=None): w = w or self.N.ph["slime_width"]; return range(math.floor(x - w / 2 + 1e-6), math.floor(x + w / 2 - 1e-6) + 1)
    def sfloor(self, x, y, w=None):
        best = world.Y0
        for c in self.scols(x, w):
            r = int(math.floor(y + 1e-6)) - 1
            while r >= world.Y0 and not self.s(c, r): r -= 1
            best = max(best, r + 1)
        return float(best)
    def sfree(self, x, y, w=None, h=None):
        h = h or self.N.ph["slime_height"]
        return not any(self.s(c, r) for c in self.scols(x, w) for r in range(int(math.floor(y + 1e-6)), int(math.floor(y + h - 1e-6)) + 1))

    # ---- the reader's answers replayed (an input, not physics): (t0, t1) in which the smart cursor's box was NOT seen live
    smart_no = ()
    def smart(self, way):
        if any(a <= self.t <= b for a, b in self.smart_no):
            if not self.smart_cached:
                for _ in range(int(round(world.SMART_S / world.DT))): self.apply({})
            return False
        return super().smart(way)

    # ---- body interface additions
    def knock(self, t, span=.4):
        k = [d for (kt, d) in self.knocks if abs(kt - t) <= span + .15]
        return k[-1] if k else None
    def mebox(self): return (self.mx - 1, self.mx + 1, self.my, self.my + 3)

    def apply(self, c):
        live = not (self.frozen or self.life <= 0) and self.t >= self.lag - 1e-9
        hand, ptr = (c.get("hand") or {}) if live else {}, (c.get("pointer") or {}) if live else {}
        use = bool(hand.get("use")) and ptr.get("toward") in ("east", "west")
        if use and not self._use: self.use_t0 = self.t
        self._use, self._side = use, ptr.get("toward")
        if self.frozen or self.life <= 0:
            return super().apply(c)
        super().apply(c)

    def _step(self, dt, way, jump, dig):
        if self.t < self.kb_until:                                         # thrown: my legs do nothing; the throw moves me
            nx = self.mx + self.kb_dir * self.kb_v * dt
            if self.free(nx, self.my): self.mx = nx
            self.vx, way, jump = 0.0, 0, False
        super()._step(dt, way, jump, dig)
        self._foes(dt)

    def _foes(self, dt):
        N, t, G = self.N, self.t, world.G
        for s in self.slimes:
            if not s.alive: continue
            if s.air:
                s.vy -= G * dt; nx = s.x + s.vx * dt
                if not self.sfree(nx, s.y, s.w, s.h): nx = s.x; s.vx = 0.0
                s.x = nx; f = self.sfloor(s.x, s.y, s.w); ny = s.y + s.vy * dt
                if s.vy > 0 and not self.sfree(s.x, ny, s.w, s.h): s.vy = 0.0; ny = s.y
                if ny <= f and s.vy <= 0: s.y, s.vy, s.vx, s.air, s.wait = f, 0.0, 0.0, False, N.draw(N.ground, self.rng)
                else: s.y = ny
            else:
                f = self.sfloor(s.x, s.y, s.w)
                if s.y > f + 1e-6: s.air, s.vy = True, 0.0; continue
                s.wait -= dt
                if s.wait <= 0:
                    d = 1 if self.mx > s.x else (-1 if self.mx < s.x else self.rng.choice((-1, 1)))
                    if self.rng.random() >= N.toward: d = -d                     # measured: not every hop is toward me
                    h, L = N.draw(N.hop_h, self.rng), N.draw(N.hop_len, self.rng)
                    s.vy = math.sqrt(2 * G * h); s.vx = d * L / (2 * s.vy / G); s.air = True
        # my sword: one hit per swing per slime
        if self._use and self.item == "sword" and self._side in ("east", "west") and self.life > 0:
            k = int((t - self.use_t0) // N.swing); side = 1 if self._side == "east" else -1
            if N.arc:                                                   # the swept blade at this phase (measured by eye)
                ph = ((t - self.use_t0) % N.swing) / N.swing; tip = arc_tip(N.arc, ph)
                cx, cy = self.mx, self.my + 1.5; seg = (cx, cy, cx + side * tip[0], cy + tip[1])
                meets = lambda b: seg_box(seg, b)
            else:                                                       # no arc: a box the reach placeholders span
                R, U = N.ph["sword_reach_side"], N.ph["sword_reach_up"]
                zone = (min(self.mx, self.mx + side * R), max(self.mx, self.mx + side * R), self.my - .5, self.my + 1.5 + U)
                meets = lambda b: overlap(zone, b)
            for i, s in enumerate(self.slimes):
                if s.alive and s.hit_by != (k, self.use_t0) and meets(s.box(N)):
                    s.hit_by = (k, self.use_t0); s.hits += 1; self.sword_hits.append((round(t, 2), i, round(N.draw(N.sword_dmg, self.rng))))
                    if s.hits >= s.hpk: s.alive = False; self.kills.append((round(t, 2), i)); continue
                    th = N.ph["slime_throw_s"]; s.vy = G * th / 2; s.vx = side * N.ph["slime_throw_tiles"] / th; s.air = True
        # contact
        if t >= self.imm_until and self.life > 0:
            for i, s in enumerate(self.slimes):
                if s.alive and overlap(self.mebox(), s.box(N)):
                    d = round(N.draw(N.dmg, self.rng)); self.life -= d; self.imm_until = t + N.immune
                    self.kb_dir = 1 if self.mx > s.x else (-1 if self.mx < s.x else self.rng.choice((-1, 1)))
                    self.kb_v = N.draw(N.kb, self.rng) / N.kb_s; self.kb_until = t + N.kb_s
                    if N.kb_up > 0 and not self.air: self.vy = math.sqrt(2 * G * N.kb_up); self.air = True; self.top_y = self.my
                    self.hits.append((round(t, 2), i, d)); self.knocks.append((t, "east" if self.kb_dir > 0 else "west"))
                    break


def stand(W, seconds, cmd):
    for _ in range(int(round(seconds / world.DT))): W.apply(cmd)


def selftest():
    N = Numbers()
    # 1. a slime 10 tiles away reaches me in a plausible number of hops (measured lengths 3.9-9.6: 2-3 hops) and its flights
    #    take about the measured air time
    hops = []
    for seed in range(20):
        W = FoeWorld(dict(profile=[0] * 25), foes=[dict(x=10)], seed=seed, first=False); s = W.slimes[0]; n, was = 0, False
        for _ in range(300):
            W.apply({});
            if s.air and not was: n += 1
            was = s.air
            if W.hits: break
        assert W.hits, f"seed {seed}: never reached me"; hops.append(n)
    srt = sorted(hops); assert 1 <= srt[len(srt) // 2] <= 3, hops          # typical: 1-3 hops (lengths 5-9 tiles); some longer runs come
                                                                             # from the measured 1-tile hop and the 1-in-9 hop away
    W = FoeWorld(dict(profile=[0] * 25), foes=[dict(x=30)], seed=1, first=False); s = W.slimes[0]; air = []; t0 = None
    for _ in range(200):
        a = s.air; W.apply({})
        if s.air and not a: t0 = W.t
        if a and not s.air and t0 is not None: air.append(W.t - t0)
    lo, hi = float(N.air.get("p10", N.air.get("min"))), float(N.air.get("p90", N.air.get("max")))
    assert air and all(lo - .35 <= x <= hi + .35 for x in air), (air, lo, hi)
    # 2. guard toward it: the sword hits it before or when it touches me
    guard = {"hand": {"item": "sword", "use": True}, "pointer": {"toward": "east"}}
    for seed in range(10):
        W = FoeWorld(dict(profile=[0] * 25), foes=[dict(x=6)], seed=seed, first=False); W.N.toward = 1.0; stand(W, 15, guard)
        assert W.sword_hits and (not W.hits or W.sword_hits[0][0] <= W.hits[0][0]), (seed, W.sword_hits[:2], W.hits[:2])
    # 3. sword the other way: hurt (the arc's behind part may still hit, so counted over seeds) and thrown away from it by about
    #    the measured distance
    hurt, thrown = 0, []
    for seed in range(10):
        W = FoeWorld(dict(profile=[0] * 25), foes=[dict(x=6)], seed=seed, first=False); W.N.toward = 1.0
        for _ in range(150):
            W.apply({"hand": {"item": "sword", "use": True}, "pointer": {"toward": "west"}})
            if W.hits: break
        if not W.hits: continue
        hurt += 1; x_hit = W.mx; stand(W, N.kb_s, {}); thrown.append(abs(W.mx - x_hit))
    assert hurt >= 5 and all(float(N.kb["min"]) - .6 <= d <= float(N.kb["max"]) + .6 for d in thrown), (hurt, thrown)
    # 4. not hurt twice inside the measured gap
    W = FoeWorld(dict(profile=[0] * 25), foes=[dict(x=0.5)], seed=4, first=False); W.slimes[0].wait = 99
    for _ in range(40): W.mx = W.slimes[0].x; W.my = W.slimes[0].y; W.apply({})            # pinned on it
    ts = [h[0] for h in W.hits]; assert len(ts) >= 2 and all(b - a >= N.immune - 1e-6 for a, b in zip(ts, ts[1:])), ts
    # 5. a dead slime hurts nobody
    W = FoeWorld(dict(profile=[0] * 25), foes=[dict(x=0.5)], seed=5, first=False); W.slimes[0].alive = False
    for _ in range(40): W.apply({})
    assert not W.hits and W.life == 100
    print(f"foes selftest: ALL OK (hops to reach me from 10 tiles: median {srt[len(srt) // 2]}, {min(hops)}-{max(hops)}; air {min(air):.2f}-{max(air):.2f} s vs measured {lo}-{hi}; "
          f"placeholders: {N.placeholders})")


if __name__ == "__main__":
    a = sys.argv[1:] or ["selftest"]
    if a[0] == "selftest": selftest()
    elif a[0] == "sources":
        for k, v in Numbers().src.items(): print(f"{k:18} {v}")
