"""scenarios_export.py   one typical run of every scenario, for Old, New and Revised in the SAME world (same seed), frame by frame,
plus 100-run statistics, into docs/scenarios_2026-12-19.html (a replay and a diagnosis quiz).
Usage: scenarios_export.py [N_STATS]"""
import json, random, sys, os
from collections import Counter
import scenarios as S, reason

WHO = (("old", reason.Old), ("new", reason.New), ("rev", reason.Revised))
LABELS = ["none", "seen foe", "on me / hidden near", "unseen in the dark", "remote shooter", "environment", "false reading",
          "tool fault", "road from surface", "too many: shelter", "harmless"]
HERE = os.path.dirname(os.path.abspath(__file__))
LEVEL = {"zombie from behind, night tunnel": "plan", "zombie from behind, link unknown": "plan", "three zombies, night surface": "plan",
         "pincer in a tunnel": "plan", "dig gives nothing": "skill"}           # the rest: reflex
ACT_POOL = ["keep working", "wait and watch", "move west", "move east", "light a torch", "wall the west", "wall the east", "dig in",
            "inspect the tool", "retry with a tweak"]

# Real failures of 19 Dec and 18 Dec, from deaths.md, docs/explore_light_2026-12-19.md, CLAUDE.md and the user's corrections.
REAL = [
 dict(name="death 65: eyes saw nothing", level="reflex", when="19 Dec, quiz 3 world, day 1 dusk",
      situation="First live test of my fast fight loop, at 2 % life. Its eyes reported 0 creatures while a slime was hitting me.",
      question="Why did my eyes see nothing?",
      options=["It was too dark to see", "My own pointer hid it: the tracker blanks 2 tiles round the mouse, and the fight pointed the mouse AT the slime",
               "The slime was behind a block", "The life reading was wrong: nothing hit me"],
      truth=[1], then=None, found="My death review (deaths.md, 65).",
      cure="Point past the creature on the same line. Never test a new loop at 2 % life."),
 dict(name="death 66: hit in my own shaft", level="reflex", when="19 Dec, quiz 3 world, night 1",
      situation="My dig-in script went about 7 rows down a 2-wide shaft. Life fell from 44 % to 0 in 8 s. My eyes saw nothing; the loop walked sideways.",
      question="What was hitting me, and what should the loop have done?",
      options=["Fall damage from digging: stop digging", "A slime that followed me in and sat on my head, hidden by my body: stab up and round, never walk in a shaft",
               "Something far off shooting down: wall the top", "Lava nearby: move away"],
      truth=[1], then="The loop treated it as a hit from the side and walked.", found="My death review (deaths.md, 66).",
      cure="Unseen hit in a shaft: stab up and round me. Clear the creatures near me before digging in."),
 dict(name="quiz 2: the dig that gave nothing", level="skill", when="19 Dec, quiz 2, night, hilltop at spawn",
      situation="I held the pickaxe to dig down for about 25 s and did not go down.",
      question="Why did the dig give nothing?",
      options=["Smart cursor was in the wrong state", "A ghost was in the way",
               "I stood on the edge of a dip: the tile under the pointer was not the one under me, and my stall check could not tell",
               "The pickaxe is too weak for that block"],
      truth=[2], then="Smart cursor state, then a ghost: stories, without looking at the spot.", found="The player.",
      cure="When something fails, look at the picture of the exact spot (where I stand, edges, the tile under the pointer) before any theory."),
 dict(name="quiz 2: roof, then fight", level="plan", when="19 Dec, quiz 2, night at spawn",
      situation="Zombies came while I dug in on the hilltop. I roofed the shaft, then started my fight mode.",
      question="What was wrong with the plan?",
      options=["I should have fought sooner", "The steps contradicted each other (the roof shut them out, then I tried to kill them through it), and a known cave and my old shaft were in view",
               "The roof went on too slowly", "Nothing: zombies are strong at night"],
      truth=[1], then=None, found="The player: \"this is not logical\".",
      cure="State one objective (escape, hide or kill); check every step serves it and none undoes another. Prefer known shelter."),
 dict(name="death 67: the zombie 17 tiles away", level="plan", when="19 Dec, quiz 3 world, night 1, 70 tiles down",
      situation="East end of my tunnel. A zombie seen 17 tiles away, I am at full life, I have blocks to wall the tunnel. My new fight script has never been tested.",
      question="What should I do?",
      options=["Test the fight script on it: a live test is useful", "Wall the tunnel now; test the script on slimes by day",
               "Keep tunnelling east, away from it", "Walk to it and fight by hand"],
      truth=[1], then="I tested the fight script on it, and died. The foes had come down my own open shaft.", found="My death review (deaths.md, 67).",
      cure="Seal first, test later. Close the shaft behind me at night."),
 dict(name="quiz 1: three deaths in ten minutes", level="goal", when="19 Dec, quiz 1, a fresh character, day",
      situation="Under 10 minutes: 3 deaths around slimes, 37 wood, a workbench made but never placed.",
      question="Why did the quiz fail?",
      options=["Slimes are too strong for starting gear", "Bad luck with spawns",
               "My method: I aimed by hand off shrunken screenshots 3-5 s old (1-3 tiles off), never used smart cursor, and held actions 4 s without looking at life",
               "Too few hearts"],
      truth=[2], then=None, found="The player: \"you keep swinging into nothing\", then my death log (62-64).",
      cure="Smart cursor for every chop and dig; aim only from the newest frame, inside the loop that swings and watches life."),
 dict(name="45 tiles of shaft, nothing found", level="goal", when="19 Dec, quiz 3 world, underground",
      situation="About 45 tiles of shaft dug. No ore, no cave, no heart.",
      question="Why?",
      options=["This world is poor in ore", "I need more torches",
               "Digging is the wrong way to search: light reaches about 3 tiles into rock, so a shaft shows a narrow strip; a natural cave shows hundreds of tiles in one look",
               "I dug too slowly"],
      truth=[2], then=None, found="Measured light at the bottom of the shaft, after the player said lighting is a big problem.",
      cure="Search in open space (caves, light leaks), travel through rock."),
 dict(name="a whole day for 19 wood", level="goal", when="18 Dec, Claude Two",
      situation="A whole in-game day of play produced 19 wood and 15 torches.",
      question="Why so little?",
      options=["The world was hard", "I did each move by hand, one tool call per look (10-30 s a step), instead of scripts that act and look in one loop",
               "I was too careful", "My tools were bad"],
      truth=[1], then=None, found="The player's verdict, and my notes.",
      cure="Let scripts do the fast parts; I plan."),
]


def act_text(a):
    d = lambda s: "east" if s > 0 else "west"
    k = a[0]
    if k == "move": return f"move {d(a[1])}"
    if k == "seal": return f"wall the {d(a[1])}"
    if k == "swing": return f"swing at {a[1]:+.1f}, {a[2]:+.1f}"
    return {"dig_in": "dig in", "hold_torch": "hold a torch"}.get(k, k)


def record(s, R, seed, x0, x1):
    frames = []
    def rec(w, o, a, me):
        cells = "".join("1" if w.light(x0 + i * .5) else "0" for i in range(int((x1 - x0) * 2) + 1))
        frames.append(dict(t=round(w.t, 1), me=round(w.me, 2), life=round(max(w.life, 0), 1), read=round(o["life"], 1),
                           hit=bool(o["number"]), knock=o["knock"], light=cells, held=w.held, shelt=w.sheltered,
                           seen=[[f[0], f[1], f[2], f[3]] for f in o["seen"]],
                           foes=[[f.id, f.kind, round(f.x, 2), round(f.y, 2), int(any(g[0] == f.id for g in o["seen"]))]
                                 for f in w.foes if f.hp > 0 and w.t >= f.born],
                           walls=[round(x, 2) for x in w.walls], torches=[round(x, 2) for x in w.torches], ptr=[round(w.pointer[0], 2), round(w.pointer[1], 2)],
                           prog=round(w.progress, 1), belief=me.belief, act=act_text(a), why=me.why))
    res = S.run(s, R, seed, rec=rec)
    return res, frames


def main():
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    names = [x["name"] for x in S.scenarios(random.Random(0))]
    out = []
    for i, name in enumerate(names):
        stats, per_seed = {}, {}
        for who, R in WHO:
            rows = [S.run(S.scenarios(random.Random(k))[i], R, k) for k in range(N)]
            stats[who] = dict(died=sum(r["died"] for r in rows) / N, right=sum(r["right"] for r in rows) / N,
                              lost=sum(r["life_lost"] for r in rows) / N, t=sum(r["t"] for r in rows) / N,
                              firsts=Counter(r["first"] for r in rows).most_common(3))
            per_seed[who] = rows
        # the most typical seed: every reasoner's first diagnosis and death as in most runs
        def score(k):
            sc = 0
            for who, _ in WHO:
                r = per_seed[who][k]; sc += (r["first"] == stats[who]["firsts"][0][0]) + (r["died"] == (stats[who]["died"] > .5))
                sc -= abs(r["life_lost"] - stats[who]["lost"]) / 50
            return sc
        seed = max(range(min(N, 40)), key=score)
        s = S.scenarios(random.Random(seed))[i]
        xs = [0] + [f[1] for f in s["foes"] if abs(f[1]) < 30] + [x for x in s.get("torches", [])]
        x0, x1 = max(min(xs) - 8, s.get("bounds", (-1e9, 1e9))[0] - 1, -32), min(max(xs) + 8, s.get("bounds", (-1e9, 1e9))[1] + 1, 32)
        x0, x1 = min(x0, -14), max(x1, 14)
        runs = {}
        for who, R in WHO:
            res, frames = record(S.scenarios(random.Random(seed))[i], R, seed, x0, x1)
            runs[who] = dict(res=res, frames=frames)
        q_t = min((runs[w]["res"]["first_t"] for w, _ in WHO if runs[w]["res"]["first_t"] is not None), default=0)
        picks = {w: runs[w]["res"]["first"] for w, _ in WHO}
        opts = list(dict.fromkeys(list(s["truth"]) + list(picks.values())))
        r = random.Random(i)
        for lab in r.sample(LABELS, len(LABELS)):
            if len(opts) >= 5: break
            if lab not in opts: opts.append(lab)
        r.shuffle(opts)
        acts = {}
        for w, _ in WHO:
            fr = next((x for x in runs[w]["frames"] if x["t"] >= q_t - 1e-6), runs[w]["frames"][-1])
            a = fr["act"]; a = {"task": "keep working", "wait": "wait and watch", "torch": "light a torch", "inspect": "inspect the tool",
                                "tweak": "retry with a tweak", "fix": "fix what I saw"}.get(a, a)
            if a.startswith("swing"): a = "swing"
            acts[w] = a
        aopts = list(dict.fromkeys(acts.values()))
        for lab in r.sample(ACT_POOL + ["swing"], len(ACT_POOL) + 1):
            if len(aopts) >= 5: break
            if lab not in aopts: aopts.append(lab)
        r.shuffle(aopts)
        out.append(dict(level=LEVEL.get(name, "reflex"), acts=acts, act_options=aopts, name=name, note=s.get("note", ""), truth=sorted(s["truth"]), place=s["place"], night=s.get("night", False),
                        task=s.get("task"), entrance=s.get("entrance"), linked=s.get("linked", False), lava=s.get("lava"),
                        bounds=[max(s.get("bounds", (-1e9, 1e9))[0], x0 - 1), min(s.get("bounds", (-1e9, 1e9))[1], x1 + 1)],
                        x0=x0, x1=x1, seed=seed, q_t=q_t, options=opts, picks=picks, stats=stats, runs=runs))
        print(f"{name:36s} seed {seed:2d}  quiz at {q_t:.1f}s  picks {picks}")
    data = json.dumps(dict(labels=LABELS, n=N, scenarios=out, real=REAL), separators=(",", ":"))
    page = open(os.path.join(HERE, "scenarios_view.html"), encoding="utf-8").read().replace("/*DATA*/null", data)
    dst = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "scenarios_2026-12-19.html"))
    open(dst, "w", encoding="utf-8").write(page)
    print(dst, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
