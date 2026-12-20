"""Fear off against fear on (fear.py), with creatures the walker has never met (overworld strangers=True: a flitting flyer, one
that passes through blocks, a fast runner, one that shoots from range). Same seeds both ways.
Light rule: 'walker lights' = the walker's own torch rule (means.Light, the torch owned); 'walker does not light' = the torch is
owned but the walker's rule is off, as live on 20 Dec ("still not using torch in the night"): only fear's light act can light.
    rows_fear.py [N=48]"""
import sys, os
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROWS = [(f"{tag}, {rule_name}, fear {'on' if on else 'off'}", clock, sight, rule, on)
        for tag, clock, sight in (("day", 60, True), ("night easy", None, True), ("night hard", None, False))
        for rule_name, rule in (("walker lights", True), ("walker does not light", False)) for on in (False, True)]


def episode(seed, clock, sight, rule, on, budget=400.0):
    import means, fear
    from overworld import Overworld, DAY
    from agent import Run, walk, cross, in_cave
    own = ["Torch"]; w = Overworld(seed=seed, clock=DAY + 5 if clock is None else clock, night_sight=sight, have=own, strangers=True)
    lamp = means.Light(own if rule else []); F = fear.Fear() if on else None
    def tick():
        for _ in range(3): w.step()
    r = Run(fear.FearIO(w, F) if on else w, tick=tick); cave = in_cave(); rows = []; t0 = w.tick / 60
    left = lambda: max(1.0, budget - (w.tick / 60 - t0))
    def do(verb, meant, make):
        if on: row, infos = fear.go(r, F, verb, meant, make, own, 1, lamp); rows.extend(infos); return row
        return r.do(verb, meant, make())
    for _ in range(4):
        row = do("walk", "inside a cave", lambda: walk(1, "pass", until=cave, budget=left(), light=lamp, fear=F)); rows.append(row)
        if row.got != "sheer drop" or w.life <= 0: break
        c = do("cross", "the far side", lambda: cross(1)); rows.append(c)
        if not c.hit:
            row.got = "sheer drop" if c.got not in ("dead", "fell", "blocked") else c.got; break
    secs = w.tick / 60 - t0
    for _ in range(120): w.step()
    where = w.where(); got = row.got
    if w.life <= 0: got = "dead" if where != "pit" else "fell in a pit"
    elif got == "there" and where not in ("cave", "mouth"): got = "FALSE there"
    elif got == "life low" and where == "pit": got = "fell in a pit"
    safe = F.safe_to_stop()[0] if on else None
    return got, secs, w.hits, w.unseen_hits, (F.info_seconds if on else 0.0), (F.went_afraid if on else 0), safe, w.life <= 0


def one(a):
    name, clock, sight, rule, on, seed = a
    return (name,) + episode(seed, clock, sight, rule, on)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 48
    with Pool(4) as p: res = p.map(one, [r + (s,) for r in ROWS for s in range(n)], chunksize=4)
    print(f"{n} worlds a row, strangers on; walk east, cross pits, to the cave. unseen = hits by a thing not shown at that moment.")
    print(f"{'':44}{'cave':>6}{'dead':>6}{'fell':>6}{'low':>5}{'pit stop':>9}{'other':>6} | {'hits':>5}{'unseen':>7}{'s med':>6}{'s mean':>7}{'info s':>7}{'went on afraid':>15}{'safe at end':>12}")
    for name, *_ in ROWS:
        r = [x for x in res if x[0] == name]; g = [x[1] for x in r]; p = lambda k: f"{g.count(k) / n:.0%}"
        other = n - sum(g.count(k) for k in ("there", "dead", "fell in a pit", "life low", "sheer drop"))
        safe = [x[7] for x in r if x[7] is not None]
        print(f"{name:44}{p('there'):>6}{sum(x[8] for x in r) / n:>6.0%}{p('fell in a pit'):>6}{p('life low'):>5}{p('sheer drop'):>9}{other / n:>6.0%} | {sum(x[3] for x in r) / n:>5.2f}{sum(x[4] for x in r) / n:>7.2f}"
              f"{sorted(x[2] for x in r)[n // 2]:>6.0f}{sum(x[2] for x in r) / n:>7.0f}{sum(x[5] for x in r) / n:>7.1f}{sum(x[6] for x in r) / n:>15.1f}{(f'{sum(safe) / len(safe):.0%}' if safe else '-'):>12}")
    print("other endings:", sorted({x[1] for x in res} - {"there", "dead", "fell in a pit", "life low", "sheer drop"}))
