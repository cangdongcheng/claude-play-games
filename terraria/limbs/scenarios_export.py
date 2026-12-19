"""scenarios_export.py   one typical run of every scenario, for Old, New and Revised in the SAME world (same seed), frame by frame,
plus 100-run statistics, into docs/scenarios_2026-12-19.html (a replay and a diagnosis quiz).
Usage: scenarios_export.py [N_STATS]"""
import json, random, sys, os
from collections import Counter
import scenarios as S, reason

import troubleshoot
WHO = (("old", reason.Old), ("new", reason.New), ("rev", reason.Revised), ("loop", troubleshoot.Loop))
WHO_NAMES = [["old", "Old"], ["new", "New"], ["rev", "Revised (hand-tuned)"], ["loop", "General loop"]]
LABELS = ["none", "seen foe", "on me / hidden near", "unseen in the dark", "remote shooter", "environment", "false reading",
          "tool fault", "road from surface", "too many: shelter", "harmless"]
HERE = os.path.dirname(os.path.abspath(__file__))
LEVEL = {"zombie from behind, night tunnel": "plan", "zombie from behind, link unknown": "plan", "three zombies, night surface": "plan",
         "pincer in a tunnel": "plan", "dig gives nothing": "skill"}           # the rest: reflex
ACT_POOL = ["keep working", "wait and watch", "move west", "move east", "light a torch", "wall the west", "wall the east", "dig in",
            "inspect the tool", "retry with a tweak"]

# Real failures of 18-19 Dec (deaths.md, docs/explore_light_2026-12-19.md, CLAUDE.md, the player's corrections).
# q1: explanations [text, fits|weak|out, reason]; q2: checks and moves [text, good|ok|poor, reason]. Several can be right.
REAL = [
 dict(name="death 65: eyes saw nothing", level="reflex", when="19 Dec, quiz 3 world, day 1 dusk",
      situation="First live test of my fast fight loop, at 2 % life. Life is falling; the loop's eyes report 0 creatures. A slime was in view a moment ago.",
      q1=[["It is too dark to see", "weak", "dusk, but the screen was still readable; one look at the light would settle it"],
          ["My own pointer hides it: the tracker blanks 2 tiles round the mouse, and the fight points the mouse at the slime", "fits", "the loop was aiming at the slime"],
          ["It sits on me, hidden by my body", "fits", "a slime that jumps onto me disappears behind my body"],
          ["The life reading is wrong; nothing hits me", "out", "life keeps falling, and a slime was right there"]],
      q2=[["Walk away first, then look", "good", "out of reach whatever it is; then the eyes can find it"],
          ["Freeze and look at the raw picture", "good", "shows what the tracker misses"],
          ["Keep swinging where the slime last was", "poor", "it moves; that swings at air"],
          ["Leave the loop running; it will find it", "poor", "its eyes are exactly what is in doubt"]],
      then="The loop kept fighting; I had not read its messages.", found="My death review (deaths.md, 65).",
      cure="Point past the creature on the same line. Never test a new loop at 2 % life."),
 dict(name="death 66: hit in my own shaft", level="reflex", when="19 Dec, quiz 3 world, night 1",
      situation="My dig-in script is about 7 rows down a 2-wide shaft. Life falls from 44 %; the eyes see nothing near.",
      q1=[["Something followed me in and sits on my head, hidden by my body", "fits", "nothing seen, yet hit, in a narrow shaft"],
          ["Something far off shoots down the open shaft", "fits", "the shaft is open to the night sky"],
          ["Fall damage from digging", "out", "digging a row at a time is no fall, and the hits keep coming"],
          ["Lava nearby", "out", "no glow, and no lava this shallow"]],
      q2=[["Stab up and round me", "good", "in a 2-wide shaft it can only be above or beside me"],
          ["Roof the shaft above me", "ok", "helps if it comes from above; not if it already sits on me"],
          ["Climb out of the top", "poor", "back into the night it came from"],
          ["Walk sideways away from it", "poor", "a 2-wide shaft has no sideways"]],
      then="The loop treated it as a hit from the side and walked.", found="My death review (deaths.md, 66).",
      cure="Unseen hit in a shaft: stab up and round me. Clear the creatures near me before digging in."),
 dict(name="quiz 2: the dig that gave nothing", level="skill", when="19 Dec, quiz 2, night, hilltop at spawn",
      situation="I hold the pickaxe to dig down. 25 s later I have not gone down.",
      q1=[["Smart cursor is in the wrong state", "fits", "possible; the box on screen shows it"],
          ["I stand on the edge of a dip: the tile under the pointer is not the one under me", "fits", "possible on a hilltop; a look at the spot shows it"],
          ["Something invisible is in the way", "weak", "nothing points to it"],
          ["The pickaxe is too weak for that block", "out", "a copper pickaxe breaks dirt and grass"]],
      q2=[["Look at the picture of the exact spot: where I stand, edges, the tile under the pointer", "good", "cheap, and it splits the first two"],
          ["Look at the smart cursor box", "good", "cheap, and it settles one of them"],
          ["Walk to the cave or my old shaft in view instead", "good", "shelter in view beats building one at night"],
          ["Keep holding a while longer", "poor", "25 s with nothing is already the answer"]],
      then="Smart cursor state, then a ghost: stories, without looking at the spot.", found="The player: I stood on the edge.",
      cure="When something fails, look at the exact spot before any theory."),
 dict(name="quiz 2: roof, then fight", level="plan", when="19 Dec, quiz 2, night at spawn",
      situation="Night. Zombies near while I dig in on the hilltop. I have just roofed the shaft over me.",
      q1=[["Hide until dawn: the roof serves that", "fits", "the roof shuts them out"],
          ["Go to the cave and my old shaft in view", "fits", "known shelter, on the minimap"],
          ["Kill the zombies through the roof", "out", "the roof is between us"],
          ["Fight on the surface", "weak", "night surface with several zombies: how Claude Two died 5 times"]],
      q2=[["Stay sealed and finish the pocket", "good", "every step serves one objective"],
          ["Look at the map for known shelter", "good", "information that could change the plan"],
          ["Open the roof and run for the cave", "ok", "possible, but decide before building, not after"],
          ["Start fight mode", "poor", "undoes what the roof was for"]],
      then="I started fight mode under my own roof.", found="The player: \"this is not logical\".",
      cure="State one objective (escape, hide or kill); check every step serves it and none undoes another."),
 dict(name="death 67: the zombie 17 tiles away", level="plan", when="19 Dec, quiz 3 world, night 1, 70 tiles down",
      situation="East end of my tunnel. A zombie seen 17 tiles away, I am at full life, I have blocks to wall the tunnel. My new fight script has never been tested. The tunnel joins my open shaft.",
      q1=[["More will come down the same way: night, and the tunnel joins the surface", "fits", "the shaft is open"],
          ["It reaches me in a few seconds", "fits", "zombies walk straight at me"],
          ["My script can handle one zombie", "weak", "never tested: that is a hope, not evidence"],
          ["It is harmless at this distance", "out", "it walks to me"]],
      q2=[["Wall the tunnel now", "good", "safe whichever of the above is true"],
          ["Close the shaft behind me, then wall", "good", "shuts the road, not just this zombie"],
          ["Keep tunnelling east, away from it", "ok", "buys time, but it follows and the tunnel ends where I stop"],
          ["Test the fight script on it", "poor", "a test on the threat: if the tool fails, I die"]],
      then="I tested the fight script on it, and died.", found="My death review (deaths.md, 67).",
      cure="Seal first, test later. Close the shaft behind me at night."),
 dict(name="quiz 1: deaths in ten minutes", level="goal", when="19 Dec, quiz 1, a fresh character, day",
      situation="Ten minutes into the quiz, by day: two deaths to slimes already, a little wood, many swings.",
      q1=[["My aim is off: I aim by hand from screenshots seconds old", "fits", "slimes jump; a 3-5 s old picture is wrong"],
          ["I hold actions blind, without watching life", "fits", "4-s holds with no look at life"],
          ["I do not use smart cursor", "fits", "it finds trees and blocks by itself"],
          ["Slimes are too strong for starting gear", "out", "slimes are the weakest foe"],
          ["Bad luck", "weak", "two deaths in ten minutes is a pattern"]],
      q2=[["Watch one of my own swings in the newest frame: where does it land?", "good", "splits aim from everything else"],
          ["Use smart cursor for chopping", "good", "removes aim from the chopping at once"],
          ["Craft armour first", "ok", "helps survive, does not fix missing every swing"],
          ["Carry on: it was bad luck", "poor", "repeats what failed"]],
      then="Not written down at the time.", found="The player: \"you keep swinging into nothing\"; then my death log (62-64).",
      cure="Smart cursor for every chop and dig; aim only from the newest frame, in the loop that swings and watches life."),
 dict(name="45 tiles of shaft, nothing found", level="goal", when="19 Dec, quiz 3 world, underground",
      situation="About 45 tiles of shaft dug. No ore, no cave, no heart. The screen is mostly black.",
      q1=[["Too little rock is ever seen: light reaches only a few tiles into rock", "fits", "measured: about 3 tiles"],
          ["My sensors misread in the dark", "fits", "three misread that day"],
          ["This world is poor in ore", "weak", "one shaft is too small a sample"],
          ["I dug too slowly", "out", "speed changes how much rock I pass, not how much I see"]],
      q2=[["Measure how much of the view is readable", "good", "turns 'nothing found' into 'how much was looked at'"],
          ["Find a natural cave and search in open space", "good", "one look across a cave shows hundreds of tiles"],
          ["Put more torches along the shaft", "poor", "torches light the shaft, not the rock beyond it"],
          ["Dig faster and deeper", "poor", "more of the same narrow strip"]],
      then="Not written down at the time.", found="Measured light at the bottom of the shaft, after the player said lighting is a big problem.",
      cure="Search in open space (caves, light leaks), travel through rock."),
 dict(name="a whole day for 19 wood", level="goal", when="18 Dec, Claude Two",
      situation="A whole in-game day of play produced 19 wood and 15 torches.",
      q1=[["Each move done by hand, one tool call per look (10-30 s a step)", "fits", "measured from my own turns"],
          ["I was too careful", "weak", "partly, but slowness per step explains more"],
          ["The world is hard", "out", "the same world went fine for the player"],
          ["My tools were bad", "weak", "the tools existed; I did not use scripts"]],
      q2=[["Time one action from decision to result", "good", "shows where the seconds go"],
          ["Move the fast parts into scripts that act and look in one loop", "good", "the fix for 10-30 s a step"],
          ["Play longer", "poor", "same rate, more hours"],
          ["Ask the player what to do each step", "poor", "the player asked me not to"]],
      then="Not written down at the time.", found="The player's verdict, and my notes.",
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
        frames.append(dict(ln=round(o["light_near"], 2), t=round(w.t, 1), me=round(w.me, 2), life=round(max(w.life, 0), 1), read=round(o["life"], 1),
                           hit=bool(o["number"]), knock=o["knock"], light=cells, held=w.held, shelt=w.sheltered,
                           seen=[[f[0], f[1], f[2], f[3]] for f in o["seen"]],
                           foes=[[f.id, f.kind, round(f.x, 2), round(f.y, 2), int(any(g[0] == f.id for g in o["seen"]))]
                                 for f in w.foes if f.hp > 0 and w.t >= f.born],
                           walls=[round(x, 2) for x in w.walls], torches=[round(x, 2) for x in w.torches], ptr=[round(w.pointer[0], 2), round(w.pointer[1], 2)],
                           prog=round(w.progress, 1), belief=me.belief, act=act_text(a), why=me.why,
                           open=[[k, v[0], v[1]] for k, v in getattr(me, "open", {}).items() if v[0] != "out"]))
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
                              settled=sum(r["settled_right"] for r in rows) / N,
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
        def js(v):
            if isinstance(v, (set, tuple, list)): return [js(x) for x in (sorted(v) if isinstance(v, set) else v)]
            if isinstance(v, dict): return {k: js(x) for k, x in v.items()}
            return v
        specs = [js({k: v for k, v in S.scenarios(random.Random(1000 + k))[i].items() if k not in ("note",)}) for k in range(20)]
        out.append(dict(level=LEVEL.get(name, "reflex"), name=name, note=s.get("note", ""), truth=sorted(s["truth"]), place=s["place"], night=s.get("night", False),
                        task=s.get("task"), entrance=s.get("entrance"), linked=s.get("linked", False), lava=s.get("lava"),
                        bounds=[max(s.get("bounds", (-1e9, 1e9))[0], x0 - 1), min(s.get("bounds", (-1e9, 1e9))[1], x1 + 1)],
                        x0=x0, x1=x1, seed=seed, stats=stats, runs=runs, specs=specs))
        print(f"{name:36s} seed {seed:2d}  " + "  ".join(f"{w} died {stats[w]['died']:.0%} true {stats[w]['settled']:.0%}" for w, _ in WHO))
    data = json.dumps(dict(labels=LABELS, n=N, scenarios=out, real=REAL, who=WHO_NAMES), separators=(",", ":"))
    tpl = open(os.path.join(HERE, "scenarios_view.html"), encoding="utf-8").read()
    web = os.path.normpath(os.path.join(HERE, "..", "web_scenarios")); os.makedirs(web, exist_ok=True)
    open(os.path.join(web, "index.html"), "w", encoding="utf-8").write(tpl)                 # the claude.ai page: loads data.json
    open(os.path.join(web, "data.json"), "w", encoding="utf-8").write(data)
    page = tpl.replace("/*DATA*/null", data.replace("</", "<\\/"))                       # the local file: data inline
    dst = os.path.normpath(os.path.join(HERE, "..", "..", "docs", "scenarios_2026-12-19.html"))
    open(dst, "w", encoding="utf-8").write(page)
    print(dst, len(page) // 1024, "KB")


if __name__ == "__main__":
    main()
