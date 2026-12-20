"""One order, carried out by the body. The brain gives it, then talks; the body says when it is done or needs the brain.

    play.py hearts [minutes=10] [want=1] [below=15]     look for hearts (below: deeper than so many tiles under my bed)
    play.py packed FREE                                 I looked into the open bag: so many slots are free. Without it no hunt starts (pack.json)
    play.py goto X Y                                    to that place, if I know a way
    play.py drill [tries=10]                            walk, jump, climb about here: counts every skill, for the book
    play.py book                                        how often each skill worked in the real game, and how sure that number is
    play.py delay                                       measures how late my eyes and keys are; writes delay.json
    ... dry                                             looks and thinks, presses nothing

An order has (after the literature review): a goal, limits, "done if", "call me if" and a number. order.json says what runs now; report.txt
gets one line for everything the brain should know; "play.py stop" ends it at the next calm moment. Every try goes into book.jsonl.
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from atlas import MID
from body import Body, Book
from world import DARK, EMPTY, Intent
import skills

ORDER, REPORT, BOOK = (os.path.join(HERE, f) for f in ("order.json", "report.txt", "book.jsonl")); DELAY, PACK = (os.path.join(HERE, f) for f in ("delay.json", "packed.json"))
CALL = dict(still=45, same=5, torches=8, ropes=15)            # call the brain: no new land for 45 s, the same failure at the same place 5 times, few torches, little rope


def order():
    try:
        return json.load(open(ORDER))
    except (OSError, ValueError):
        return {"n": 0, "goal": "stop"}


def packed(goal, now=None):
    """None, or why I may not leave yet. Twice the player told me my bag is full of junk; twice I only promised to empty it."""
    need = json.load(open(os.path.join(HERE, "pack.json"), encoding="utf8")).get(goal)
    if not need:
        return
    try:
        p = json.load(open(PACK))
    except (OSError, ValueError):
        p = {"free": 0, "when": 0}
    old = ((now or time.time()) - p["when"]) / 60
    if old > 60:
        return f"bag not checked in the last hour. Take only: {', '.join(need['take'])}. The rest: sell it, or into the chest if it is rare. Then: play.py packed FREE"
    if p["free"] < need["free"]:
        return f"only {p['free']} slots free, {need['free']} needed. What serves this goal? Leave at home: {', '.join(need['leave'])}"


def give(goal, **limits):
    o = {"n": order()["n"] + 1, "goal": goal, **limits}; json.dump(o, open(ORDER, "w")); return o


def report(*text):
    line = time.strftime("%H:%M:%S ") + " ".join(map(str, text)); print(line, flush=True)
    with open(REPORT, "a", encoding="utf8") as f:
        f.write(line + "\n")


class Watch:
    """Looks at the skill from outside. A skill that only believes it makes progress is the commonest way to lose an hour."""
    def __init__(self, body, o):
        self.b, self.o = body, o; self.t0 = self.fresh = body.s.t; self.land = 0; self.checked = 0; self.rows = 0; self.bad = {}; self.met = 0; self.had = (body.s.torches, body.s.ropes)   # what I set out with

    def why(self):
        """None, or why the brain must be asked."""
        b, s = self.b, self.b.s
        if getattr(b, "mind", None) is not None and b.mind.call: return b.mind.call      # the mind asked me and I answered C or D, or did not answer
        if s.t - self.checked < 1:
            return
        self.checked = s.t
        if order()["n"] != self.o["n"]:
            return "stop: a newer order" if b.free else None
        if s.t - self.t0 > self.o["seconds"]:
            return "time is over" if b.free else None
        land = int((b.atlas.lit > 0).sum()); met = len(b.hearts)
        if land > self.land + 60 or met > self.met:
            self.land, self.met, self.fresh = land, met, s.t
        if self.o["goal"] == "hearts" and s.t - self.fresh > CALL["still"]:
            return f"call: nothing new for {CALL['still']} s at {s.x:.0f} {s.y:.0f}"
        for r in b.book.rows[self.rows:]:
            if r["end"] != "done" and r["skill"] not in ("go", "torch"):
                k = r["skill"], r["end"], r["at"][0] // 4, r["at"][1] // 4; self.bad[k] = self.bad.get(k, 0) + 1
                if self.bad[k] >= CALL["same"]:
                    return f"call: {k[0]} failed {self.bad[k]} times here: {k[1]}"
        self.rows = len(b.book.rows)
        if s.torches < CALL["torches"] <= self.had[0]:                                   # ran low on the way; setting out with few is the plan's
            return "call: few torches left"                                              # business, not news (Claude 4, 20 Dec: 0 ropes, ended in 1 s)
        if s.ropes < CALL["ropes"] <= self.had[1]:
            return "call: little rope left"


def rates():
    """Live tries only: practice may reject a skill, never approve it. 9 of 10 can still be a skill that works 60 times in 100."""
    import math
    rows = [json.loads(l) for l in open(BOOK, encoding="utf8")] if os.path.exists(BOOK) else []; count = {}
    for r in rows:
        if r["where"] == "live":
            c = count.setdefault(r["skill"], [0, 0, 0, {}]); c[0] += 1; c[1] += r["end"] == "done"; c[2] += r["lost"]
            if r["end"] != "done": c[3][r["end"]] = c[3].get(r["end"], 0) + 1
    for k, (n, ok, lost, why) in sorted(count.items(), key=lambda q: -q[1][0]):
        p = ok / n; z = 1.96; m = (p + z * z / 2 / n) / (1 + z * z / n); e = z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / (1 + z * z / n)
        print(f"{k:9} {ok:4} of {n:4} = {p:4.0%}  (surely between {m - e:.0%} and {m + e:.0%})  life lost {lost:4}  {dict(sorted(why.items(), key=lambda q: -q[1])[:3])}")
    print("no live tries yet" if not count else "")


def drill(b, tries):
    """Places I can reach, one after the other, each by another kind of move if there is one."""
    import random
    done = 0; count = {}
    yield from skills.wait(2.5)                                       # first some land in my map: at once it knew none and gave up 15 times in 2 s
    for _ in range(tries):
        def pick(found):
            q = [(count.get(how[0], 0) + random.random(), p) for p, (cost, _, how) in found.items() if how and not p[2] and 2 < cost < 12 and abs(p[0] - b.s.x) < 30]
            return min(q)[1] if q else None
        target = []
        ok = yield from skills.go(b, lambda found: target[0] if target and target[0] in found else (target.__setitem__(slice(None), [pick(found)]) or target[0]), 25, far=14)
        done += ok == "done"
        for r in b.book.rows: count[r["skill"]] = count.get(r["skill"], 0) + 1
    b.say(f"drill: {done} of {tries} places reached"); return "done"


def moved(t, push=.25):
    """How far a push of .25 s from rest has carried me t seconds later (the game's own numbers)."""
    if t <= 0: return 0.0
    v = 18 * push; stop = v / 45; return 9 * min(t, push) ** 2 + (v * min(t - push, stop) - 22.5 * min(t - push, stop) ** 2 if t > push else 0)


def delay(b, tries=12):
    """I push from rest and watch the picture; which delay explains the whole movement best? That is my eyes and my keys together."""
    import numpy as np
    seen = []
    for n in range(tries):
        yield from skills.wait(.9); side = 1 if n % 2 else -1; t = b.s.t; x = b.s.x; s = b.s; path = []
        while s.t < t + .75:
            s = yield Intent(side=side if s.t < t + .24 else 0); path.append((s.t - t, (s.x - x) * side))
        if .5 < path[-1][1] < 1.4:                                        # (it should be 0.8 tiles: else a wall or a step was in the way)
            seen.append(path)
    if len(seen) < tries * .5:
        return f"blocked: only {len(seen)} clean pushes; I need a flat place"
    grid = np.arange(.02, .45, .005); best = [grid[np.argmin([sum((m - moved(t - d)) ** 2 for t, m in p) for d in grid])] for p in seen]; d = float(np.median(best))
    json.dump([round(max(.02, d - .045), 3), .045], open(DELAY, "w")); b.say(f"delay {d * 1000:.0f} ms, single pushes {min(best) * 1000:.0f} to {max(best) * 1000:.0f}; written"); return "done"


def preflight(io, torches, ropes):
    """Before a live order: the bar reader must know what I carry, or the body plans with nothing (20 Dec: it knew no torch, no pick,
    no wood, and stopped at every dark step). None, or what is wrong."""
    import hotbar
    roles = {}
    for _ in range(20):
        io.sense(); names = dict(WHIP=1, PICK=2, TORCH=3, BOW=4, STRAND=5, MIRROR=7, PLANK=9); back = {v: k for k, v in names.items()}
        roles = {back.get(k, k): n for k, n in (getattr(io, "roles", {}) or {}).items()}
        if roles: break
        io.wait(.1)
    need = ["PICK", "WHIP"] + (["TORCH"] if torches else []) + (["STRAND"] if ropes else [])
    miss = [r for r in need if r not in roles]
    report(f"preflight: life {io.most:.0f} (from the hearts), torches {torches}, ropes {ropes}, bar {roles}" + (f", MISSING {miss}" if miss else ""))
    if not miss:                                                         # smart cursor ON, read from its yellow box with the pick in hand (day.smart_set):
        import day                                                       # the body did not know the switch at all and aimed torches at exact tiles, which
        h = day.Hands(); h.slot(roles["PICK"]); io.wait(.2); h.aim(day.ME[0], day.ME[1] + 28 * day.TILE); io.wait(.1)   # the game refused (the player, 20 Dec:
        io.smart = day.smart_set(io.s, h, True) is not None; h.free()                       # "this annoyed me the most")
        report(f"preflight: smart cursor {'on' if io.smart else 'UNKNOWN (no yellow box seen)'}")
        if not io.smart: return "smart cursor state unknown: look at the screen"
    return f"the bar reader does not know my {', '.join(m.lower() for m in miss)}: hotbar.py learn SLOT NAME" if miss else None


def run(o, io, where="live", say=report):
    b = Body(io, Book(BOOK if where == "live" else None, where), say); goal = o["goal"]
    if goal == "hearts":
        b.deepest = o.get("below"); skill = skills.hearts(b, o["seconds"], o.get("want", 1))
    elif goal == "goto":
        skill = skills.go(b, {(o["x"] + i, o["y"] + j, 0) for i in (-1, 0, 1) for j in (-1, 0, 1)}, o["seconds"], far=200)
    elif goal == "dive":                                                   # straight down from here, then hunt below (18 Dec: the surface walk never chose to go down)
        def dive():
            for _ in range(int(o.get("tries", 3))):
                yield from skills.shaft(b, 40)
            return (yield from skills.hearts(b, o["seconds"], o.get("want", 1)))
        b.deepest = o.get("below"); skill = dive()
    elif goal == "drill":
        skill = drill(b, o.get("tries", 10))
    else:
        skill = delay(b)
    first = skills.wait(1.5); w = Watch(b, o)

    def both():
        yield from first
        return (yield from skill)
    gen = both(); b.begun = False; b.end = None
    while b.tick(gen):
        why = w.why()
        if b.s.moved or b.s.life <= 0:
            why = "danger: home" if b.s.life > 0 else "danger: dead"
        if why:
            b.end = why; break
        io.wait(.04)
    gen.close(); io.act(Intent()); t = b.book.table(); land = int((b.atlas.lit > 0).sum())
    say(f"order {o['n']} {goal}: {b.end}; {b.s.t - w.t0:.0f} s, life {b.s.life:.0f}, hearts seen {len([h for h in b.hearts if h[2] > 2])}, smashed {t.get('smash', [0, 0])[1]}, land seen {land}, place {b.s.x:.0f} {b.s.y:.0f}")
    say("skills: " + ", ".join(f"{k} {v[1]}/{v[0]}" for k, v in sorted(t.items(), key=lambda q: -q[1][0])))
    if b.mind is not None:
        m = b.mind; say(f"mind: asked {m.asked}, answered {m.answered}, solved alone {sum(1 for x in m.log if x[0] == 'solved')}" + (f", open: {m.trouble['belief']}" if m.trouble else ""))
    return b


if __name__ == "__main__":
    a = [q for q in sys.argv[1:] if q != "dry"]; dry = "dry" in sys.argv; kv = dict(q.split("=") for q in a if "=" in q); a = [q for q in a if "=" not in q]
    if a[:1] == ["book"]:
        rates(); raise SystemExit
    if a[:1] == ["packed"] and len(a) == 2:
        json.dump({"free": int(a[1]), "when": time.time()}, open(PACK, "w")); raise SystemExit(packed("hearts") or "packed: off you go")
    if not a or a[0] not in ("hearts", "dive", "goto", "drill", "delay", "stop"):
        raise SystemExit(__doc__)
    if a[0] == "stop":
        give("stop"); raise SystemExit("it stops at the next calm moment")
    if not dry and packed(a[0]):
        raise SystemExit("NOT PACKED: " + packed(a[0]))
    o = give(a[0], seconds=float(kv.get("minutes", 10)) * 60, want=int(kv.get("want", 1)), below=float(kv.get("below", 15)), tries=int(kv.get("tries", 10)), **({"x": int(a[1]), "y": int(a[2])} if a[0] == "goto" else {}))
    from game import Game
    import little_hands
    if not dry and not ("torches" in kv and "ropes" in kv):            # 20 Dec: the defaults (180 life, 160 ropes, 90 torches) were an old character's,
        raise SystemExit("say what I carry: torches=N ropes=N (read the bar; life comes from the hearts)")   # and the body planned with ropes it did not own
    io = Game(dry=dry, ropes=int(kv.get("ropes", 160)), torches=int(kv.get("torches", 90)), life=int(kv["life"]) if "life" in kv else None)
    if not dry:
        bad = preflight(io, int(kv["torches"]), int(kv["ropes"]))
        if bad: io.close(); raise SystemExit("PREFLIGHT: " + bad)
    if not dry:
        little_hands.busy()                                   # one program has the hands (little_hands.py); my old reflexes stay off, this body has its own
    try:
        run(o, io, "dry" if dry else "live")
    finally:
        io.close()
