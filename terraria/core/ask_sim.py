"""core/ask_sim.py   A2 and A3: layer B's ask in the closed loop of the SIMULATOR (rehearse.py's walk east 200), with the proposer's
MEASURED quality injected instead of truth. A simulator cannot test seeing: this is rehearsal (self-consistency), not validation.

    ask_sim.py tune [--gaps .2,.3,.5,1] [--n 200]     seeds 0..n-1: every gap, the enemy sheet; then both sheets at the chosen gap
    ask_sim.py held GAP [--n 200]                     seeds 200..200+n-1, ONCE, at the gap chosen on the tuning seeds
    ask_sim.py one SEED [GAP] [--sheet enemy|hit]     one walk, its asks and answers

THE PROPOSER (measured, not truth; numbers from core/approach.py's held-out film test and design 10.1):
  * it sees a picture every PIC_TICKS ticks (3 ticks = .3 s: approach and marks were run at about 3 pictures a second on film)
  * a creature on screen, lit (the world's seen_box) and APPROACHING (nearer than at the picture before) is proposed with chance
    P_REAL per picture. Held out: 11 of 20 approaches proposed within 1 s. 1 s = about 3 pictures, so 1 - (1 - p)^3 = .55 ->
    p = 1 - .45^(1/3) = .234. Its place: the creature's middle, exact (approach's box error is not measured here: a stated gap)
  * false proposals: 3.0 per 20 pictures (approach's false rate after the rework), Poisson per picture, each a new key, at a place
    uniform in dx -30..30, dy -4..12 tiles from my feet (where approach's false boxes lay by cause: round me and the pointer; a guess)
THE GAME answers the ask from truth: the name of the creature whose box holds the pointer's tile middle, if that box is lit; else no
line. THE READER misses a real line at 13 % (nameline: 87 % of known names read); a miss is modelled as a line with no name read
("unknown"), not as "nothing" (0 wrong names of 133: it never says another name).
THE WORLD: rehearse.surface_world(seed, "day") + rehearse.draw_surprises(seed) + this file's own: dusk at 4-16 s with chance .5 when
the surprises gave none, and 2-4 enemies between +20 and +200 (zombies at dusk, else Green Slimes); the day's spawns as rehearse.
Sheets: ENEMY = [wet -> hold, when enemy -> stance guard]; HIT = rehearse.SWARM_SHEET [wet -> hold, hit -> stance guard]. hold=back.
Extras: BOTH = the three lines; hit-noask = HIT with no asker at all (the asker's own effect on the walk).
"""
import json, math, os, random, statistics, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
os.environ["REHEARSE_DIR"] = os.environ.get("REHEARSE_DIR") or os.path.join(HERE, "runs", "ask_sim")
import rehearse, scenario, ask

PIC_TICKS = 3
P_REAL = 1 - .45 ** (1 / 3)
FALSE_PER_PIC = 3.0 / 20
READ_MISS = .13
ENEMY_SHEET = {"hold": "back", "safe": "start", "lines": [
    {"when": "wet", "do": "hold", "why": "water is not ground: back to where the look called it safe"},
    {"when": "enemy", "do": "stance guard", "why": "the game named a hostile thing within 8 tiles: the sword up, keep the walk"}]}
BOTH_SHEET = {"hold": "back", "safe": "start", "lines": ENEMY_SHEET["lines"] + rehearse.SWARM_SHEET["lines"][1:]}
SHEETS = {"enemy": ENEMY_SHEET, "hit": rehearse.SWARM_SHEET, "both": BOTH_SHEET, "hit-noask": rehearse.SWARM_SHEET}   # the last two: extras
                                                                     # (both lines; the hit sheet with NO asker: does asking change it?)


def world(seed):
    W = rehearse.surface_world(seed, "day"); sur = rehearse.draw_surprises(seed, W)
    r = random.Random(seed * 104729 + 7)
    dusk = any(s.startswith("dusk") for s in sur)
    if not dusk and r.random() < .5: sur.append(rehearse.add_dusk(W, r.uniform(4.0, 16.0))); dusk = True
    xs = sorted(r.uniform(20, 200) for _ in range(r.randint(2, 4)))
    xs = [x for x in xs if W.prof.get(int(x)) is not None and not any(a - 1 <= x <= b + 1 for a, b, *_ in W.waters)]
    if xs: sur.append(rehearse.add_enemies(W, xs, dusk))
    return W, sur


def name_of(e): return "Zombie" if isinstance(e, scenario.Zombie) else getattr(e, "plain", "Green Slime")


def mid(e):
    x0, x1, y0, y1 = e.box(None); return (x0 + x1) / 2, (y0 + y1) / 2


class Proposer:
    by = "sim-approach"

    def __init__(self, W, seed):
        self.W, self.r, self.k, self.last, self.nf = W, random.Random(seed * 31337 + 5), 0, {}, 0
        self.real = self.false = 0

    def __call__(self, L, now):
        self.k += 1
        if self.k % PIC_TICKS: return []
        W, out = self.W, []
        for e in W.enemies():
            cx, cy = mid(e); dx, dy = cx - W.mx, cy - W.my; d = math.hypot(dx, dy - 1.5)
            was = self.last.get(e.uid); self.last[e.uid] = d
            if abs(dx) > 60 or abs(dy) > 33 or not W.seen_box(e.box(None)) or was is None or d >= was: continue
            if self.r.random() < P_REAL: out.append(dict(dx=dx, dy=dy, key=f"c{e.uid}", why="approach (measured quality)")); self.real += 1
        n = 0; p = math.exp(-FALSE_PER_PIC); q = self.r.random()
        while q > p: n += 1; q *= self.r.random()          # Poisson(FALSE_PER_PIC) by Knuth's method
        for _ in range(n):
            self.nf += 1; self.false += 1
            out.append(dict(dx=self.r.uniform(-30, 30), dy=self.r.uniform(-4, 12), key=f"f{self.nf}", why="a false box (measured rate)"))
        return out

    def confirm(self, key, name): pass


class Measured(ask.Asker):
    """the Asker, counting A3: ticks the hand NEEDED the pointer and did not get it (a delay; by design 0), and ticks the ask held the
    pointer while a melee swing was held (lent: no delay if the swing's side is locked, as live 21 Dec; exposure if it is not)."""
    def step(self, L, now, merged):
        need = ask.hand_needs(merged, self.prev)
        out = super().step(L, now, merged)
        P = out.get("pointer") or {}
        if need and P.get("ask"): self.delayed = getattr(self, "delayed", 0) + 1
        if P.get("ask") and ((merged.get("hand") or {}).get("use")): self.lent = getattr(self, "lent", 0) + 1
        if P.get("ask"): self.borrowed = getattr(self, "borrowed", 0) + 1
        self.ticks = getattr(self, "ticks", 0) + 1
        return out


ROWS = None          # the patrol's walk rows for a tuning run (None: ask.WALK_ROWS)


def run(seed, gap, sheet="enemy", verbose=False, props="approach", dark=False, spacing=None):
    """props: approach | patrol | both (the proposer set); dark: True = the game names a creature standing in the dark too (else only a
    lit one, the assumption of A2); spacing: the patrol's stop spacing (None: ask.SPACING)."""
    W, sur = world(seed); named = {}; near = {}; rr = random.Random(seed * 7 + 3)

    def name_line(at):
        px, py = W.mx + at[0] + .5, W.my + at[1] + .5
        for e in W.enemies():
            x0, x1, y0, y1 = e.box(None)
            if x0 <= px <= x1 and y0 <= py <= y1 and (dark or W.seen_box((x0, x1, y0, y1))):
                if rr.random() < READ_MISS: return dict(kind="name", name=None, known=False, life=None, max=None)
                named.setdefault(e.uid, W.t)
                return dict(kind="name", name=name_of(e), known=True, life=20, max=45)
        return None
    W.name_line = name_line
    P = Proposer(W, seed); box = {}

    def setup(L, W_):
        if sheet != "hit-noask":
            L.ask = Measured([P] if props in ("approach", "both") else [], gap=gap,
                             patrol=ask.Patrol(**({"spacing": spacing} if spacing else {}), **({"rows": ROWS} if ROWS else {})) if props in ("patrol", "both") else None)
        box["L"] = L

    def each(L, W_):
        for e in W.enemies():
            cx, cy = mid(e); d = math.hypot(cx - W.mx, cy - (W.my + 1.5))
            n = near.setdefault(e.uid, {})
            if d <= 15 and "t15" not in n: n["t15"] = W.t
            if d <= 5 and "t5" not in n: n["t5"] = W.t
    t0 = W.t
    r = rehearse.walk_run(seed, W, 200, sheet=SHEETS[sheet], setup=setup, each=each)
    A = box["L"].ask or Measured([]); t_end = W.t
    came = {u: n for u, n in near.items() if "t15" in n}
    rows = []
    for u, n in came.items():
        tn = named.get(u)
        before5 = tn is not None and (tn <= n.get("t5", 1e9) + 1e-9)
        rows.append(dict(uid=u, t15=n["t15"], t5=n.get("t5"), named=tn, before5=before5, lag=None if tn is None else max(0.0, tn - n["t15"])))
    asks = A.n["asks"]; got = A.n["names"]
    out = dict(seed=seed, end=r["end"], why=r["why"], x=r["x"], t=round(t_end - t0, 1), surprises=sur, creatures=rows, asks=asks, names=got,
               nothing=A.n["nothing"], unknown=A.n["unknown"], yielded=A.n["yielded"], refused_ticks=A.n["refused"],
               delayed=getattr(A, "delayed", 0), lent=getattr(A, "lent", 0), ticks=getattr(A, "ticks", 0), real=P.real, false=P.false,
               borrowed=getattr(A, "borrowed", 0))
    if verbose:
        for d in A.log: print("   ", d)
    return out


def summary(rows, label, say=print):
    cr = [c for r in rows for c in r["creatures"]]
    n = len(cr); b5 = sum(c["before5"] for c in cr); lags = sorted(c["lag"] for c in cr if c["lag"] is not None)
    q = lambda p: lags[min(len(lags) - 1, int(p * len(lags)))] if lags else None
    mins = sum(r["t"] for r in rows) / 60.0; asks = sum(r["asks"] for r in rows); waste = sum(r["nothing"] + r["unknown"] for r in rows)
    ends = {}
    for r in rows:
        k = r["end"].split(" (")[0]; ends[k] = ends.get(k, 0) + 1
    s = dict(label=label, creatures=n, named_before5=b5, share=round(b5 / n, 3) if n else None, named_any=len(lags),
             lag_median=None if not lags else round(statistics.median(lags), 2), lag_p90=None if not lags else round(q(.9), 2),
             asks_per_min=round(asks / mins, 1) if mins else None, wasted=round(waste / asks, 3) if asks else None,
             ends=ends, delayed_ticks=sum(r["delayed"] for r in rows), lent_ticks=sum(r["lent"] for r in rows), ticks=sum(r["ticks"] for r in rows),
             yielded=sum(r["yielded"] for r in rows), refused_ticks=sum(r["refused_ticks"] for r in rows),
             borrowed_share=round(sum(r.get("borrowed", 0) for r in rows) / max(1, sum(r["ticks"] for r in rows)), 3))
    say(json.dumps(s))
    return s


def sweep(seeds, gaps, sheets, say=print):
    res = {}
    for sh in sheets:
        for g in gaps:
            T = time.time(); rows = [run(s, g, sh) for s in seeds]
            s = summary(rows, f"sheet={sh} gap={g} seeds {seeds[0]}..{seeds[-1]} ({time.time() - T:.0f} s wall)", say)
            res[(sh, g)] = (s, rows)
            p = os.path.join(rehearse._dir(), f"ask_sim_{sh}_{g}_{seeds[0]}.jsonl")
            with open(p, "w", encoding="utf-8") as f:
                for r in rows: f.write(json.dumps(r, default=str) + "\n")
    return res


def three(seeds, gap, say=print, dark=False, spacing=None, sets=("patrol", "approach", "both")):
    """the patrol follow-up: each proposer set on the 'both lines' sheet"""
    out = {}
    for ps in sets:
        T = time.time(); rows = [run(s, gap, "both", props=ps, dark=dark, spacing=spacing) for s in seeds]
        out[ps] = summary(rows, f"props={ps} sheet=both gap={gap} dark_named={dark} spacing={spacing or ask.SPACING} seeds {seeds[0]}..{seeds[-1]} ({time.time() - T:.0f} s wall)", say)
    return out


def main(a):
    n = int(a[a.index("--n") + 1]) if "--n" in a else 200
    if a and a[0] == "tune":
        gaps = [float(x) for x in a[a.index("--gaps") + 1].split(",")] if "--gaps" in a else [.2, .3, .5, 1.0]
        sh = a[a.index("--sheets") + 1].split(",") if "--sheets" in a else ["enemy"]
        sweep(list(range(0, n)), gaps, sh); return
    if a and a[0] == "held":
        sweep(list(range(200, 200 + n)), [float(a[1])], ["enemy", "hit", "both", "hit-noask"]); return
    if a and a[0] == "three":                       # ask_sim.py three FIRST N [--dark] [--spacing S] [--sets patrol,approach,both]
        sets = tuple(a[a.index("--sets") + 1].split(",")) if "--sets" in a else ("patrol", "approach", "both")
        global ROWS
        if "--rows" in a: ROWS = {int(r): 1.0 for r in a[a.index("--rows") + 1].split(",")}
        three(list(range(int(a[1]), int(a[1]) + int(a[2]))), ask.GAP, dark="--dark" in a,
              spacing=float(a[a.index("--spacing") + 1]) if "--spacing" in a else None, sets=sets); return
    if a and a[0] == "one":
        g = float(a[2]) if len(a) > 2 and not a[2].startswith("--") else ask.GAP
        sh = a[a.index("--sheet") + 1] if "--sheet" in a else "enemy"
        r = run(int(a[1]), g, sh, verbose=True); print(json.dumps(r, default=str, indent=0)); return
    print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
