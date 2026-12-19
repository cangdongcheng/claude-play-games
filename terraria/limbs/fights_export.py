"""fights_export.py [SEED]   record fight runs from fightsim.py for the replay page terraria/web_scenarios/fights.html.
Per situation: the fighter with broadsword, spear, whip, shortsword and bow in hunt mode, the broadsword in hold and pass mode, and
the naive fighter (what I had) with the broadsword. Frames every 0.1 s."""
import json, os, random, sys
import fightsim as S, fighter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "web_scenarios", "fights.json")
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 0
COMBOS = [("fighter", w, "hunt") for w in ("broadsword", "spear", "whip", "shortsword", "bow")] + \
         [("fighter", "broadsword", "hold"), ("fighter", "broadsword", "pass"), ("naive", "broadsword", "hunt")]
WHO = {"fighter": fighter.Fighter, "naive": fighter.Naive}
r1 = lambda v: round(v, 1)


def record(s, i, who, wpn, mode):
    frames, whys, idx = [], [], {}; state = dict(n=0, torches=None)
    def rec(w, o, a, me):
        state["n"] += 1
        if state["n"] % 2 and not o["hit"]: return
        why = (getattr(me, "stance", "") + ": " if getattr(me, "stance", "") else "") + getattr(me, "why", "")
        if why not in idx: idx[why] = len(whys); whys.append(why)
        tor = [r1(x) for x in w.torches]
        f = dict(t=r1(w.t), x=round(w.me, 2), y=r1(w.my), l=round(w.life), w=idx[why],
                 f=[[fo.id, round(fo.x, 2), r1(fo.y), round(max(fo.hp, 0)), int(w.seen(fo))] for fo in w.foes if fo.hp > 0 and w.t >= fo.born],
                 s=[[r1(p.x), r1(p.y), int(p.mine)] for p in w.shots])
        if o["hit"]: f["h"] = 1
        if w.held: f["held"] = 1
        if w.push > 0: f["p"] = 1
        if w.busy > 0: f["b"] = 1
        if w.pending: f["sw"] = 1
        if w.aim[0] < 90: f["a"] = [r1(w.aim[0]), r1(w.aim[1])]
        if tor != state["torches"]: f["tor"] = tor; state["torches"] = tor
        u = a.get("use")
        if a.get("jump"): f["j"] = 1
        if u == "torch": f["u"] = "torch"
        elif isinstance(u, tuple): f["u"] = "strike"
        frames.append(f)
    res = S.run(s, WHO[who], wpn, mode, 1000 * i + SEED, rec)
    return dict(who=who, weapon=wpn, mode=mode, res=res, frames=frames, whys=whys)


def main():
    out = []
    for held in (False, True):
        sits = S.situations(random.Random(SEED), held)
        for i, s in enumerate(sits):
            w0 = S.World(s, "broadsword", "hunt", random.Random(0))
            foes = [dict(id=f.id, name=f.name, hp=round(f.hp), fly=f.fly, move=f.k["move"], speed=round(f.k["speed"], 1), dmg=round(f.k["dmg"]),
                         harmless=bool(f.k.get("harmless"))) for f in w0.foes]
            runs = [record(s, i, *c) for c in COMBOS]
            out.append(dict(name=s["name"], held=held, place=s["place"], lava=s.get("lava"), walls=s.get("walls", []), torch_n=s.get("torch_n", 5), foes=foes, runs=runs))
            print(f"{s['name']:36s} " + "  ".join(f"{r['who'][0]}{r['weapon'][:5]}/{r['mode'][:2]}:{'D' if r['res']['died'] else 'ok' if r['res']['ok'] else '..'}{r['res']['lost']:.0f}" for r in runs))
    meta = dict(weapons=S.WEAPONS, seed=SEED, dt=.1)
    with open(OUT, "w", encoding="utf-8") as fh: json.dump(dict(meta=meta, fights=out), fh, separators=(",", ":"))
    print(OUT, os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
