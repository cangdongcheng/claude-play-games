"""core/ask_test.py   A1: layer B's ask inside the loop, on stand-ins (no game, no key). Truth before code: each check states what must
hold, from the contract of 22 Dec night (core/ask.py's header).

    ask_test.py        every check; exit 1 on a failure
Sends nothing: the stand-in world records commands; the LoopBody case uses bodies.PaperHands."""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "limbs"), os.path.dirname(HERE)) if p not in sys.path]
import ask, loop
from loop import Loop, Stance, Task
from spine import Board

DT = .1


class World:
    """A stand-in body: commands recorded, the pointer's place kept (what the last command put there), the game's line answered from
    `things` {tile (dx, dy): name | 'unknown'} only when the pointer IS on that tile (else the test fails loudly)."""
    def __init__(self):
        self.n, self.cmds, self.ptr, self.things, self.frozen, self.life = 0, [], None, {}, False, 100.0
        self.pointer = None
    t = property(lambda s: s.n * DT)
    def apply(self, c):
        self.cmds.append(dict(c)); p = c.get("pointer")
        if p:
            self.ptr = ("at", tuple(p["at"])) if p.get("at") is not None else ("px", tuple(p["px"])) if p.get("px") else ("toward", p.get("toward"), bool(p.get("far")))
            self.pointer = self.ptr
        self.n += 1
    def vitals(self): return dict(life=self.life, slain=False)
    def need(self, names): return []
    def freeze(self): self.frozen = True
    def x(self): return 0.0
    def y(self): return 0.0
    def name_line(self, at):
        assert self.ptr == ("at", tuple(at)), f"read with the pointer elsewhere: {self.ptr} vs {at}"
        v = self.things.get(tuple(at))
        if v is None: return None
        if v == "unknown": return dict(kind="name", name=None, known=False, life=20, max=45)
        return dict(kind="name", name=v, known=True, life=30, max=45)


class Sword(Stance):
    name, channels, holds = "sword", ("hand", "pointer"), "swinging"
    def want(self, L, now, **p): return {"hand": {"item": "sword", "use": True}, "pointer": {"toward": "east", "far": False}}


class Dig(Task):
    name, channels, expect, budget = "dig", ("hand", "pointer"), "a block", 1.0
    def want(self, L, now, before, **t): return {"hand": {"item": "pick", "use": True}, "pointer": {"toward": "east", "far": True}}
    def seen(self, L, before, **t): return False, "nothing"


class Feed:
    """a source: yields the queued proposals at given ticks; records confirm calls"""
    by = "test"
    def __init__(self, plan): self.plan, self.got, self.i = plan, [], 0      # plan: {tick: [proposal, ...]}
    def __call__(self, L, now):
        k = int(round(now / DT)); return [dict(p, by="test") for p in self.plan.get(k, ())]
    def confirm(self, key, name): self.got.append((key, name))


def mk(W, sources=(), stances=(), tasks=(), trace=None, **kw):
    L = Loop(W, stances, tasks, mode="practice", board=Board(os.path.join(tempfile.mkdtemp(), "b.json")), clock=lambda: W.t, orders={"idle": {"drop": []}}, trace=trace)
    if sources is not None: L.ask = ask.Asker(list(sources), emit_refusals=True, **kw)
    return L


def main():
    ok = True
    def check(good, what):
        nonlocal ok; ok &= bool(good); print(("  ok    " if good else "  FAIL  ") + what)
    tick = lambda W: int(round(W.t / DT))

    # 1. one proposal -> one ask within 2 ticks, the line read, the pointer back with the hand's own command
    W = World(); W.things[(5, 0)] = "Zombie"; F = Feed({0: [dict(dx=5.3, dy=.4, why="mover", key="a")]})
    rows = []; L = mk(W, [F], [Sword()], trace=rows.append); L.set_stance("sword")
    for _ in range(6): L.tick()
    asks = [d for d in L.ask.log if d["what"] == "ask"]; ans = [d for d in L.ask.log if d["what"] == "answer"]
    check(len(asks) == 1 and asks[0]["t"] <= 2 * DT + 1e-9 and asks[0]["at"] == [5, 0], f"a proposal -> one ask within 2 ticks, at its tile ({asks})")
    check(len(ans) == 1 and ans[0]["answer"] == "Zombie" and F.got == [("a", "Zombie")], f"the game's line read and the proposer told ({ans}, {F.got})")
    after = [c.get("pointer") for c in W.cmds[int(round(ans[0]["t"] / DT)):]]
    check(all(p == {"toward": "east", "far": False} for p in after), f"the pointer back where the hand had it after the answer ({after[:2]})")
    tr = [r["ask"] for r in rows if r.get("ask")]
    check(any(a[0]["what"] == "ask" for a in tr) and any(a[0]["what"] == "answer" and a[0]["answer"] == "Zombie" for a in tr), f"the trace rows carry the ask and its answer ({tr})")
    v = L.ask.reading("named", L, W.t); e = L.ask.reading("enemy", L, W.t)
    check(v["named"] == "Zombie" and v["life"] == 30 and v["max"] == 45 and v["Zombie"] and v.get("Slime") is False, f"reading named: name, life, max; named.Zombie true, named.Slime false ({dict(v)})")
    check(e["enemy"] is True and e["name"] == "Zombie" and e["dist"] <= ask.ENEMY_R, f"reading enemy: a Zombie (hostile 'yes' in the store) within {ask.ENEMY_R:g} tiles ({dict(e)})")
    check(L._eval("named.Zombie", W.t)[0] is True and L._eval("named", W.t)[0] is True and L._eval("enemy", W.t)[0] is True and L._eval("named.age<1", W.t)[0] is True,
          "the until grammar reads them: named.Zombie, named, enemy, named.age<1")

    # 2. the reading ages: named after FRESH s is False; the recent list keeps it until KEEP
    for _ in range(int(ask.FRESH / DT) + 2): L.tick()
    v = L.ask.reading("named", L, W.t)
    check(v["named"] is False and v.get("Zombie") is False and v["recent"] and v["recent"][0]["name"] == "Zombie" and v["recent"][0]["age"] > ask.FRESH and L._eval("enemy", W.t)[0] is False,
          f"the reading ages: after {ask.FRESH:g} s named and enemy are false, the name still in recent ({dict(v)})")

    # 3. refused while the hand needs the pointer (a pick far east), with the reason in the trace; asked after the dig ends
    W = World(); W.things[(3, 1)] = "Demon Eye"; F = Feed({k: [dict(dx=3.5, dy=1.5, key="b")] for k in range(0, 30, 3)})
    rows = []; L = mk(W, [F], [], [Dig()], trace=rows.append); L.set_task("dig")
    for _ in range(25): L.tick()
    ref = [d for d in L.ask.log if d["what"] == "refused"]; a = [d for d in L.ask.log if d["what"] == "ask"]
    t_end = next(e["t"] for e in L.events if e["event"] == "no outcome")
    check(ref and ("aims far" in ref[0]["why"] or "aims by the pointer" in ref[0]["why"]) and any(r.get("ask") and r["ask"][0]["what"].startswith("refused") for r in rows),
          f"refused while the pick aims by the pointer, said in the trace ({ref[:1]})")
    check(all(c.get("pointer") == {"toward": "east", "far": True} for c in W.cmds[:int(round(t_end / DT))]), "the pointer never left the dig while it ran")
    check(a and a[0]["t"] >= t_end - 1e-9 and a[0]["t"] <= t_end + 3 * DT + 1e-9, f"asked after the dig ended (dig ended {t_end}, ask {a[:1]})")
    check(len([e for e in L.events if e["event"] == "ask refused"]) == 1, "the refusal goes up once per key, not every tick")

    # 4. an ask under way yields at once when the hand comes to need the pointer: the hand is never delayed
    W = World(); F = Feed({0: [dict(dx=4, dy=0, key="c")]}); L = mk(W, [F], [], [Dig()])
    L.tick(); L.set_task("dig"); L.tick(); L.tick()
    y = [d for d in L.ask.log if d["what"] == "yielded"]
    check(y and W.cmds[1].get("pointer") == {"toward": "east", "far": True}, f"an ask under way yields the tick the dig needs the pointer ({y}, {W.cmds[1].get('pointer')})")

    # 5. a sword swing that starts needs the pointer (its side is set as use goes down); one already held lends it
    W = World(); F = Feed({0: [dict(dx=6, dy=0, key="d")]}); L = mk(W, [F], [Sword()]); L.set_stance("sword")
    L.tick()
    check(W.cmds[0].get("pointer") == {"toward": "east", "far": False} and any("swing starts" in d.get("why", "") for d in L.ask.log), "the tick a swing starts: no ask")
    L.tick(); check(W.cmds[1].get("pointer", {}).get("at") == [6, 0], f"use held with a melee weapon: the pointer is lent ({W.cmds[1].get('pointer')})")

    # 6. the gap between asks holds; nearest-and-newest first
    W = World(); plan = {k: [dict(dx=10 + k % 7, dy=0, key=f"g{k}"), dict(dx=2 + k % 3, dy=0, key=f"n{k}")] for k in range(40)}
    L = mk(W, [Feed(plan)], [], [])
    for _ in range(40): L.tick()
    a = [d for d in L.ask.log if d["what"] == "ask"]; ends = [d["t"] for d in L.ask.log if d["what"] == "answer"]
    gaps = [round(a2["t"] - e1, 2) for e1, a2 in zip(ends, a[1:])]
    check(a and min(gaps) >= ask.GAP - 1e-6, f"the gap from an answer to the next ask is at least {ask.GAP:g} s ({sorted(set(gaps))})")
    check(all(d["key"].startswith("n") for d in a), f"the nearest proposal first each time ({[d['key'] for d in a][:6]})")
    check(sum(1 for d in L.ask.log if d["what"] == "ask") <= 40 * DT / (ask.GAP + ask.SETTLE) + 1, "never more than one ask at a time (asks <= time / (gap + settle) + 1)")

    # 7. "nothing" is not asked again for the same key; a NEW key at that place is; a keyless proposal of the same place is not news
    W = World(); plan = {0: [dict(dx=7, dy=2, key="z")], 10: [dict(dx=7, dy=2, key="z")], 20: [dict(dx=7, dy=2, key="z2")],
                         30: [dict(dx=-4, dy=0)], 40: [dict(dx=-4, dy=0)]}
    F = Feed(plan); L = mk(W, [F], [], [])
    for _ in range(50): L.tick()
    a = [d["key"] for d in L.ask.log if d["what"] == "ask"]
    check(a.count("z") == 1 and a.count("z2") == 1 and ("z", None) in F.got, f"'nothing' for key z: not asked again; a new key there is ({a})")
    check(sum(1 for k in a if k.startswith("test@")) == 1, f"a keyless proposal of the same place by the same sense: asked once ({a})")
    v = L.ask.reading("named", L, W.t)
    check(v["named"] is False and v["name"] == "nothing" and L._eval("named", W.t)[0] is False, f"after only 'nothing' answers: named is known false ({dict(v)})")

    # 8. unknown (a line with a name not in the store) never fires, is said once, may be asked UNKNOWN_AGAIN more
    W = World(); W.things[(4, 0)] = "unknown"; F = Feed({k: [dict(dx=4.2, dy=.2, key="u")] for k in range(0, 40, 2)})
    sheet = {"hold": "freeze", "lines": [{"when": "named", "do": "call", "why": "test", "kind": "cond", "act": "call", "name": None, "p": None}], "id": "s"}
    L = mk(W, [F], [], []); L.sheet = sheet
    for _ in range(40): L.tick()
    a = [d for d in L.ask.log if d["what"] == "answer"]
    said = [e for e in L.events if e["event"] == "sheet unknown"]
    check(len(a) == 1 + ask.UNKNOWN_AGAIN and all(x["answer"] == "unknown" for x in a), f"unknown asked {1 + ask.UNKNOWN_AGAIN} times in all ({[x['answer'] for x in a]})")
    check(not L.frozen and len(said) == 1, f"'when named' never fires on unknown and is said once ({len(said)} said, frozen {L.frozen})")

    # 9. sheet lines on the readings: when enemy -> a stance; when named.Zombie -> call
    W = World(); W.things[(3, 0)] = "Zombie"; F = Feed({5: [dict(dx=3.1, dy=.1, key="e")]})
    L = mk(W, [F], [Sword()], []); L.sheet = {"hold": "freeze", "id": "s2", "lines": [{"when": "enemy", "do": "stance sword", "why": "t", "kind": "cond", "act": "stance", "name": "sword", "p": {}}]}
    for _ in range(12): L.tick()
    check("sword" in L.held and any(e["event"] == "sheet line" and e.get("unit") == "enemy" for e in L.events), "sheet: when enemy -> stance (the named Zombie within reach)")
    W = World(); W.things[(3, 0)] = "Demon Eye"; F = Feed({5: [dict(dx=3.1, dy=.1, key="e")]})
    L = mk(W, [F]); L.sheet = {"hold": "freeze", "id": "s3", "lines": [{"when": "named.Demon_Eye", "do": "call", "why": "t", "kind": "cond", "act": "call", "name": None, "p": None}]}
    for _ in range(12): L.tick()
    check(L.frozen and "named.Demon_Eye" in L.alarm, f"sheet: when named.Demon_Eye -> call ({L.alarm})")
    W = World(); L = mk(W, [Feed({})]); L.orders = {"until": ["enemy"]}
    for _ in range(5): L.tick()
    check(not L.frozen and len([e for e in L.events if e["event"] == "until unknown"]) == 1, "until enemy with no ask answered yet: unknown, said once, not true")

    # 10. nothing changes with no proposer: the same commands and events as a loop with no asker at all
    def run(with_ask):
        W = World(); L = mk(W, [] if with_ask else None, [Sword()], [Dig()]); L.set_stance("sword")
        for k in range(30):
            if k == 10: L.set_task("dig")
            L.tick()
        return W.cmds, [(e["event"], e.get("unit")) for e in L.events]
    check(run(True) == run(False), "no proposer: commands and events exactly as with no asker")

    # 11. the live body: the pointer given back to the hand's place (its own command, or {px} when it named none); the doing record
    import loop_test, doing
    B = loop_test.Stand(); B.name_line = lambda at: dict(kind="name", name="Zombie", known=True, life=1, max=45) if tuple(at) == (6, 0) else None
    B.lit = 1; B.bar = {"1": "Wooden Sword"}
    class Point(Stance):
        name, channels = "point", ("pointer",)
        def want(self, L, now, **p): return {"pointer": {"toward": "west", "far": False}} if now < .25 else {}
    L = Loop(B, [Point()], [], mode="practice", board=Board(os.path.join(tempfile.mkdtemp(), "b.json")), clock=B.now, orders={"idle": {"drop": []}})
    L.ask = ask.Asker([Feed({3: [dict(dx=6.2, dy=.3, key="k")]})]); L.set_stance("point")
    pts = []
    for _ in range(8): B.look(); L.tick(); pts.append(B.pointer); B.e.advance(DT)
    import units
    at = (units.ME[0] + 6.5 * units.TILE, units.FEET - .5 * units.TILE)
    check(pts[3] == at and pts[4] == pts[2] and pts[5] == pts[2], f"LoopBody: the pointer on the tile for the ask, then back where the hand had it ({[tuple(round(v) for v in p) for p in pts[2:6]]})")
    B.look(); L.tick()
    d = L.doing
    check(d is not None and d.ask is None or (d.ask and d.ask.get("phase") == "read"), "doing record: the ask's phase after it ended")
    L.ask.cur = dict(key="x", by="test", why="", at=[6, 0], t_move=B.now(), t_prop=B.now(), p={}); B.pointer = at
    dd = doing_now = loop.doing_now(B); dd.ask = L.ask.doing_field(B.now())
    regs = doing.regions(dd, (1080, 1920))
    check(dd.ask["phase"] == "pointing" and any(c == "my ask's name line" for _, c in regs) and doing.Doing.from_row(dd.row()).ask["at"] == [6, 0],
          "doing record: an ask under way is mine (its name line is a region), and it survives the trace row")
    print("ask_test: ALL OK" if ok else "ask_test: SOMETHING IS WRONG"); return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
