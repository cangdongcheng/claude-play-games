"""core/validate.py   Does the practice surface (overworld.py) behave as the game does? One table. Run it before a result counts.

    python -X utf8 validate.py [SEEDS]        SEEDS: night episodes of `hold` (default 100). About 2.5 minutes, 2 processes.
                                              Exit code 1 when a line of A-D fails. E and F are printed as they are: open questions.

Each line: a number of the real game (the wiki, or measured live on 20 Dec 2026), what the practice world gives, PASS or FAIL.
  A  the tables against the wiki (terraria.wiki.gg, Desktop, Classic, read 20 Dec 2026)
  B  mechanics, measured in the practice world, against the wiki's rule
  C  one Zombie and a Wooden Sword against the wiki's arithmetic. The time has no live number: each blow pushes the Zombie out of
     reach for about one swing, so about every second swing lands. PASS between "all land" and a little over "every second"
  D  the night of 20 Dec (deaths 68, 69: live_2026-12-20_sentinel_1.log, _2.log): a character of 100 life, no armour, Wooden Sword,
     standing at one spot near the Guide, striking what comes. Policy model `hold`. PASS: the live range lies inside or overlaps
     the 10-90 % band of the episodes (dusk to dawn, from 100 life, nothing alive at the start). The live ranges are wide because
     the log is: see LIVE.
  E  the same night with a second model of the policy, `sentinel`: the program as it really ran, blind about 3.5 s of every 10
     (a new process for each fight). NOT gating: it shows how much the answer hangs on the policy model.
  F  by day: the same `hold`, against the 2 hits of the day before that night. Weak: the clock ran on while the game stood still

What the live log gives (LIVE). Visit 1, 01:04:24-01:10:01: 5.6 min on the clock, but the game stands still while it is not in front
(the log says so three times), so 2.2 min (the 16 fights and the seconds between them) to 5.6; hits: 7 written inside fights, 7 more
that only woke the sentinel ("hit: I fight"): 7 to 14. It began at 67 life, was at 100 by 01:05:55, at 3 by 01:10:01.
Visit 2, 01:14:16-01:15:15: 0.9 to 1.4 min; hits: 4 written, but one of them took 50 life (three hits) and the death is after the
last line: 4 to 8. Life is read from red heart pixels: good to about a heart (20), so life lost is hits x 14..16 (a Zombie's blow).
"""
import math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import overworld as ow
from overworld import Overworld, DAY, NIGHT, KINDS, WEAPONS, SPAWN
from agent import Run, evidence, REACH
from world import Intent, WHIP

PLAIN = dict(pits=0, mouths=0, pools=0)          # the live spot's land is not known: no pit, no cave mouth, no pool
LIVE = dict(minutes=((2.2, 5.6), (0.9, 1.4)), hits=((7 / 5.6, 14 / 2.2), (4 / 0.9, 8 / 1.0)), lost=((7 * 14 / 5.6, 14 * 16 / 2.2), (100 / 1.4, 8 * 16 / 0.9)))


# ---- the policy models
def hold(budget):
    """The sentinel of 20 Dec as a model: stay where I am, face and strike whatever shows evidence within reach. No delay but the eyes'."""
    s = yield Intent(slot=WHIP); t0 = s.t; life = s.life; hit_t = -9
    while True:
        if s.life < life - 2: hit_t = s.t
        life = s.life
        if s.life <= 0: return False, "dead"
        if s.t - t0 > budget: return True, "alive"
        i = Intent(slot=WHIP)
        foes = [(abs(f[0] - s.x), k) for k, f in enumerate(s.foes) if evidence(s, k, s.t - hit_t < 1.5, []) and abs(f[1] - s.y) < 4.5]
        if foes and min(foes)[0] < REACH + .8:
            fx = s.foes[min(foes)[1]][0]; i.use = True; i.aim = (2.0 if fx >= s.x else -2.0, -1.0)
        s = yield i


def sentinel(budget, boot=2.5, bout=6.0, rest=1.0, close=1.6):
    """The sentinel as it ran (limbs/sentinel.py, day.py fight 6; times from the live log): it WATCHES with empty hands; an enemy by
    evidence within 6 tiles, or a hit, starts a new process: `boot` seconds of nothing, then a fight of `bout` seconds (sword held
    down at the nearest thing while engaged, walking in to `close` tiles: written for the shortsword), `rest`, and watching again."""
    s = yield Intent(slot=WHIP); t0 = s.t; life = s.life; hit_t = -9; mode = "watch"; till = 0; engaged = -9; struck = {}; harmless = []
    while True:
        now = s.t; hit_now = s.life < life - 2; life = s.life
        if hit_now: hit_t = now
        if s.life <= 0: return False, "dead"
        if now - t0 > budget: return True, "alive"
        i = Intent(slot=WHIP)
        near = sorted((math.hypot(f[0] - s.x, f[1] - (s.y - 1.3)), k) for k, f in enumerate(s.foes) if not any(abs(f[0] - hx) < 2.5 and abs(f[1] - hy) < 3 for hx, hy, t in harmless if now < t))
        ev = [(d, k) for d, k in near if d < 6 and evidence(s, k, now - hit_t < 1.5, [])]
        if mode == "watch" and (hit_now or ev): mode = "boot"; till = now + boot
        elif mode == "boot" and now >= till: mode = "fight"; till = now + bout; engaged = -9
        elif mode == "rest" and now >= till: mode = "watch"
        if mode == "fight" and now >= till: mode = "rest"; till = now + rest
        elif mode == "fight":
            if now < engaged and near and near[0][0] < 9: engaged = now + 2
            if ev and ev[0][1] == near[0][1]: engaged = max(engaged, now + 2)
            if near and now < engaged:
                d, k = near[0]; fx, fy = s.foes[k][:2]; first = struck.setdefault((round(fx / 3), round(fy / 3)), now)
                if not (getattr(s, "bars", None) and s.bars[k]) and d < 2.5 and now - first > .7 and now - hit_t > 3: harmless.append((fx, fy, now + 120))    # the Guide
                else:
                    i.use = True; i.aim = (2.0 if fx >= s.x else -2.0, -1.0)
                    if d > close: i.side = 1 if fx > s.x else -1
        s = yield i


def idle(budget):
    s = yield Intent(slot=WHIP); t0 = s.t
    while s.life > 0 and s.t - t0 <= budget: s = yield Intent(slot=WHIP)
    return s.life > 0, "alive" if s.life > 0 else "dead"


def press(budget):
    """The button held down, facing the nearest thing: what a player does with a sword that swings by itself."""
    s = yield Intent(slot=WHIP); t0 = s.t
    while s.life > 0 and s.t - t0 <= budget:
        i = Intent(slot=WHIP)
        if s.foes: fx = min(s.foes, key=lambda f: abs(f[0] - s.x))[0]; i.use = True; i.aim = (2.0 if fx >= s.x else -2.0, -1.0)
        s = yield i
    return s.life > 0, "alive" if s.life > 0 else "dead"


POLICY = dict(hold=hold, sentinel=sentinel, idle=idle, press=press)


def episode(job):
    """One stand: (policy, seed, clock, seconds) -> minutes, hits, life lost, kills, dead, most alive at once, the blows I took [(s, who, life)]."""
    name, seed, clock, seconds = job
    w = Overworld(seed=seed, clock=clock, **PLAIN); most = [0]
    def tick():
        for _ in range(3): w.step()
        most[0] = max(most[0], len(w.foes) - 1)
    row = Run(w, tick=tick).do(name, "", POLICY[name](seconds))
    return row.seconds / 60, w.hits, sum(h[2] for h in w.hurt), w.kills, row.got == "dead", most[0], w.hurt


def duel(job):
    """One Zombie from 12 tiles, nothing else: (policy, seed) -> blows it took [(tick, life taken, its speed after)], hits I took, is it dead, how I was thrown."""
    name, seed = job
    w = Overworld(seed=seed, clock=DAY + 60, pressure=(0, 0), guide=False, **PLAIN); side = 1 if seed % 2 else -1; c = int(w.x // 16) + 12 * side
    w.arrive("zombie"); z = w.foes[-1]; z["x"] = c * 16 + 8.0; z["y"] = w.ground_row(c) * 16.0; blows = []; flung = []
    def tick():
        for _ in range(3):
            life, hits = z["life"], w.hits; w.step()
            if z["life"] < life: blows.append((w.tick, life - z["life"], abs(z["vx"])))
            if w.hits > hits: flung.append((abs(w.vx), -w.vy))
    def until(g):
        s = yield next(g)
        while z in w.foes and s.life > 0 and w.tick < 60 * 60: s = yield g.send(s)
        return True, "over"
    Run(w, tick=tick).do("duel", "", until(POLICY[name](600))); return blows, w.hits, z not in w.foes, flung


def both(fn, jobs, pool):
    """Half the jobs here, half in the one other process."""
    there = pool.map_async(fn, jobs[1::2]); here = [fn(j) for j in jobs[::2]]; out = [None] * len(jobs); out[::2] = here; out[1::2] = there.get(); return out


# ---- small measurements
def still_world(**kw):
    return Overworld(seed=1, clock=60, pressure=(0, 0), guide=False, **{**PLAIN, **kw})


def heal_delay(moving):
    """Seconds from a hit to the first life back."""
    w = still_world(); w.life = 50.0; w.bite(1.0, "test"); life = w.life
    while w.life <= life and w.tick < 3600:
        if moving: w.keys = Intent(side=1 if (w.tick // 36) % 2 else -1)
        w.step()
    return w.tick / 60


def heal_gain(after, seconds=45):
    """Life back in `seconds` of standing, the watch started `after` seconds past the last hit."""
    w = still_world(); w.life = 20.0; w.bite(1.0, "test")
    for _ in range(int(after * 60)): w.step()
    life = w.life
    for _ in range(seconds * 60): w.step()
    return w.life - life


def fall():
    """Step off into the pit (34 tiles): life lost."""
    w = still_world(pits=1); pit = next(f for f in w.feats if f[0] == "pit"); w.x = (pit[1] + 1.5) * 16.0; w.y = w.top = float(w.ground_row(pit[1] - 2) * 16); w.feet = False
    for _ in range(600): w.step()
    return 100 - w.life


def arrivals(clock, guide, n=300, seed=5):
    """Seconds between arrivals while nothing is alive, and how far away they are born (tiles)."""
    w = Overworld(seed=seed, clock=clock, guide=guide, **PLAIN); base = len(w.foes); waits = []; far = []
    for _ in range(n):
        w.tick = 0
        while len(w.foes) == base: w.tick += 1; w.beasts()
        f = w.foes.pop(); waits.append(w.tick / 60); far.append(abs(f["x"] - w.x) / 16)
    return float(np.mean(waits)), min(far), max(far)


def band(a): return float(np.percentile(a, 10)), float(np.median(a)), float(np.percentile(a, 90))


def main(seeds):
    import multiprocessing as mp
    t0 = time.time(); rows = []
    def line(group, what, real, sim, ok): rows.append((group, what, real, sim, "PASS" if ok else "FAIL"))
    pct = lambda p: f"{round((1 - p) * 100):d}%"
    # ---- A: the tables
    for name, kind, real in (("Green Slime", "green", (14, 6, 0, "-20%")), ("Blue Slime", "blue", (25, 7, 2, "0%")), ("Zombie", "zombie", (45, 14, 6, "50%")), ("Demon Eye", "eye", (60, 18, 2, "20%"))):
        K = KINDS[kind]; sim = (K["life"], K["dmg"], K["armour"], pct(K["push"]))
        line("A", f"{name}: life / damage / defense / knockback resistance", "%s / %s / %s / %s (wiki)" % real, "%s / %s / %s / %s" % sim, sim == real)
    for name, real in (("wooden sword", (7, 20, 5)), ("copper shortsword", (5, 13, 4))):
        W = WEAPONS[name]; sim = (W["dmg"], W["time"], W["knock"])
        line("A", f"{name.capitalize()}: damage / use time / knockback", "%s / %s / %s (wiki)" % real, "%g / %g / %g" % sim, sim == real)
    line("A", "day / night, minutes", "15 / 9 (wiki)", f"{DAY / 60:g} / {NIGHT / 60:g}", (DAY, NIGHT) == (900, 540))
    # ---- B: mechanics
    a, b = heal_delay(False), heal_delay(True)
    line("B", "healing starts after a hit: standing / moving, s", "12 / 17 (wiki)", f"{a:.1f} / {b:.1f}", abs(a - 12) < .5 and abs(b - 17) < .5)
    g0, g10 = heal_gain(0), heal_gain(10)
    line("B", "life back in 45 s standing unhit", "43 (live: 57 -> 100)", f"{g0:.0f} to {g10:.0f} (watch started 0 to 10 s after the last hit)", g0 <= 43 <= g10)
    d = fall(); line("B", "a fall of 34 tiles costs", "90 = 10 x (34 - 25) (wiki)", f"{d:.0f}", abs(d - 90) < 1)
    for tag, clock, guide, real in (("night, nobody near", DAY + 60, False, 360 * .6 / 60), ("night, the Guide near", DAY + 60, True, 360 * .6 * 3 / 60), ("day, nobody near", 60, False, 600 * .6 / 60), ("day, the Guide near", 60, True, 600 * .6 * 3 / 60)):
        m, lo, hi = arrivals(clock, guide, seed=len(rows))
        line("B", f"arrivals, {tag}, none alive: one every .. s", f"{real:.1f} (wiki)", f"{m:.1f}", abs(m / real - 1) < .2)
        if tag == "night, nobody near": line("B", "born this many tiles from me", "62 to 84 (wiki)", f"{lo:.0f} to {hi:.0f}", lo > 61.5 and hi < 84.5)
    with mp.Pool(1) as pool:
        # ---- C: one Zombie
        duels = both(duel, [(name, k) for k in range(16) for name in ("press", "hold")], pool); P, H = duels[::2], duels[1::2]
        blows = [b for d in duels for b in d[0]]; flung = [f for d in duels for f in d[3]]; per = [b[1] for b in blows]; n = [len(d[0]) for d in duels if d[2]]
        weak = sorted(set(round(b[2], 2) for b in blows if b[1] <= 4)); secs = lambda D: band([(d[0][-1][0] - d[0][0][0]) / 60 for d in D if d[2]])
        line("C", "Wooden Sword on a Zombie: life taken a blow", "3 to 5, doubled 1 in 25: mean 4.16 (wiki)", f"{min(per):.0f} to {max(per):.0f}, mean {np.mean(per):.2f}", min(per) >= 3 and abs(np.mean(per) - 4.16) < .3)
        line("C", "blows to kill it (45 life)", "10.8 (wiki arithmetic)", f"{np.mean(n):.1f}", abs(np.mean(n) - 10.8) < 1)
        line("C", "a weak blow sets its speed to, points a tick", "1.25 = 5 x .5 x .5 (wiki)", " or ".join(f"{v:g}" for v in weak), weak == [1.25])
        (lo, mid, hi), h = secs(P), secs(H)
        line("C", "first blow to its death, button held, s", "3.3 if all 11 swings land, 6.7 if every second one (wiki arithmetic)", f"{mid:.1f} ({lo:.1f}-{hi:.1f}), hit {np.mean([d[1] for d in P]):.2f} times; `hold`: {h[1]:.1f} s, hit {np.mean([d[1] for d in H]):.2f} times", 3.3 <= mid <= 8.0)
        # ---- D, E: the night
        night = {name: both(episode, [(name, s, DAY, NIGHT) for s in range(n)], pool) for name, n in (("hold", seeds), ("sentinel", min(seeds, 30)))}
        day = both(episode, [(name, s, 60, secs) for s in range(16) for name, secs in (("hold", 180), ("idle", 120))], pool)
    hurt = [h for name in night for e in night[name] for h in e[6]]
    for kind, real in (("zombie", (12, 16)), ("eye", (15, 21))):
        got = [h[2] for h in hurt if h[1] == kind]
        if got: line("B", f"a {KINDS[kind]['dmg']}-damage blow on me ({kind}), no armour", "%d to %d = +-15 %% (wiki)" % real, f"{min(got)} to {max(got)}", min(got) >= real[0] and max(got) <= real[1])
    gap = min(b[0] - a[0] for name in night for e in night[name] for a, b in zip(e[6], e[6][1:]))
    line("B", "shortest time between two hits on me, s", ">= 0.67 (wiki)", f"{gap:.2f}", gap >= .66)
    if flung: line("B", "a hit throws me: away / up, points a tick", "4.5 / 3.5 = 23 / 18 mph (wiki)", f"{flung[0][0]:.1f} / {flung[0][1]:.1f}", flung[0] == (4.5, 3.5))
    else: line("B", "a hit throws me: away / up, points a tick", "4.5 / 3.5 = 23 / 18 mph (wiki)", "%g / %g (the table; no hit in the duels)" % ow.FLUNG, ow.FLUNG == (4.5, 3.5))
    most = max(e[5] for name in night for e in night[name]); line("B", "most enemies alive at once, night", "6 (wiki)", f"{most}", most <= 6)
    for group, name in (("D", "hold"), ("E", "sentinel")):
        E = night[name]; dead = sum(e[4] for e in E); mins = [e[0] for e in E]; hits = [e[1] / e[0] for e in E]; lost = [e[2] / e[0] for e in E]
        line(group, f"`{name}`: dead before dawn", "2 of 2 (live)", f"{dead} of {len(E)}", dead >= len(E) / 2)
        for what, key, a in (("minutes to death", "minutes", mins), ("hits taken a minute", "hits", hits), ("life lost a minute", "lost", lost)):
            lo, mid, hi = band(a)
            for v, (x, y) in enumerate(LIVE[key]):
                line(group, f"`{name}`: {what}, visit {v + 1}", f"{x:.3g} to {y:.3g} (live)", f"{mid:.3g} ({lo:.3g}-{hi:.3g})", x <= hi and y >= lo)
    # ---- F: by day
    D, I = day[::2], day[1::2]; lo, mid, hi = band([e[1] / e[0] for e in D])
    line("F", "by day near the Guide, `hold`: hits taken a minute", "0.23 (live: 2 in 8.8 min on the clock, fewer in the game)", f"{mid:.2g} ({lo:.2g}-{hi:.2g}); standing idle: {np.mean([e[1] / e[0] for e in I]):.1f}, {np.mean([e[2] for e in I]):.0f} life lost in 2 min, dead {sum(e[4] for e in I)} of {len(I)}", lo <= .23 <= hi)
    # ---- the table
    w1, w2, w3 = (max(len(r[i]) for r in rows) for i in (1, 2, 3)); print(f"   {'what':{w1}} | {'the game':{w2}} | {'practice world':{w3}} |")
    for g, what, real, sim, ok in rows: print(f"{g}  {what:{w1}} | {real:{w2}} | {sim:{w3}} | {ok}")
    count = lambda groups: "%d of %d" % (sum(r[4] == "PASS" for r in rows if r[0] in groups), sum(r[0] in groups for r in rows)); bad = [r for r in rows if r[0] in "ABCD" and r[4] == "FAIL"]
    print(f"\nA-D (gating): {count('ABCD')} lines pass. Open, not gating: E, the second policy model, {count('E')}; F, by day, {count('F')}.")
    print(f"{seeds} night episodes of `hold`, {min(seeds, 30)} of `sentinel`; bands are 10-90 %. {time.time() - t0:.0f} s.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 100))
