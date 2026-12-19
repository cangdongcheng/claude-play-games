"""core/situations.py   Pictures of decision moments from the practice world, for the player to label (web_labels/).
    situations.py        -> ../web_labels/img/*.png and ../web_labels/candidates.json
Each is the moment one of my layers has to decide; the facts beside it are the truth of the practice world at that moment."""
import sys, os, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import agent
from agent import walk, in_cave, Floor, ahead, PIT
from overworld import DAY, KINDS
from demo import Strip
OUT = os.path.join(HERE, "..", "web_labels"); got = {}; want = 3


def keep(tag, st, facts):
    if len(got.setdefault(tag, [])) >= want: return
    name = f"{tag}_{len(got[tag]) + 1}.png"; st.hud = f"PRACTICE WORLD, not the game | {'night' if st.w.dark else 'day'} | life {max(0, st.w.life):.0f} of 100"; st.draw().save(os.path.join(OUT, "img", name)); got[tag].append(dict(img=name, **facts))


for clock, part in ((60, "day"), (DAY + 5, "night"), (DAY - 25, "dusk")):
    for seed in range(40):
        for side in ((1,) if seed % 4 else (1, -1)):
            st = Strip(seed, clock, "pass"); w = st.w; g = walk(side, "pass", until=in_cave(), budget=150); i = g.send(None); fl = Floor(); seen = set(); res = None
            try:
                while True:
                    w.act(i)
                    for _ in range(3): w.step()
                    s = w.sense(); fl.look(s); a = ahead(fl, s.x, s.y, s.vx, side, s.vy); wild = [f for f in w.foes if not KINDS[f["kind"]].get("friendly")]
                    rel = lambda f: ((f["x"] - w.x) / 16 * side, (f["y"] - w.y) / 16)
                    F = dict(part="night" if w.dark else part, life=round(w.life), t=round(w.tick / 60), walked=round(abs(w.x / 16 - w.spawn)), side="east" if side > 0 else "west", seed=seed)
                    def once(tag, cond, **more):
                        if cond and tag not in seen: seen.add(tag); keep(tag, st, {**F, **more})
                    once("step", a in ("hop", "hop high"), high=a == "hop high")
                    once("cleanpit", a == "jump")
                    once("back", a == "back")
                    once("slime_ahead", any(f["kind"] in ("green", "blue") and 1.5 < rel(f)[0] < 4 and abs(rel(f)[1]) < 2 for f in wild) and len(wild) == 1, kind=wild[0]["kind"] if wild else "")
                    once("guide_ahead", any(f["kind"] == "guide" and 1 < rel(f)[0] < 3.5 for f in w.foes) and not wild)
                    once("eye_dive", w.dark and any(f["kind"] == "eye" and 2 < rel(f)[0] < 7 and rel(f)[1] < -2 for f in wild) and len(wild) == 1)
                    once("zombie_behind", w.dark and len(wild) == 1 and wild[0]["kind"] == "zombie" and -4 < rel(wild[0])[0] < -1.5)
                    once("crowd_ahead", w.dark and sum(1 for f in wild if 3 < rel(f)[0] < 16) >= 2 and not any(rel(f)[0] < 3 for f in wild), n=len(wild))
                    once("pool_ahead", any(fl.water(int(s.x) + side * k, int(round(s.y))) for k in (5, 6)) and not fl.water(int(s.x) + side, int(round(s.y))))
                    once("dusk_far", part == "dusk" and not w.dark and w.tick / 60 > 14 and not wild)
                    once("hurt_chased", w.life < 60 and any(abs(rel(f)[0]) < 5 for f in wild), n=len(wild))
                    i = g.send(s)
            except StopIteration as e: res = e.value[1]
            where = w.where(); tag = "end_" + res.replace(" ", "_") + ("_night" if w.dark else "")
            if res == "there" and where not in ("mouth", "cave"): tag = "end_false_there"
            keep(tag, st, dict(part="night" if w.dark else part, life=round(w.life), t=round(w.tick / 60), walked=round(abs(w.x / 16 - w.spawn)), side="east" if side > 0 else "west", seed=seed, where=where, foes=len([f for f in w.foes if not KINDS[f["kind"]].get("friendly")]), **({k: (v if not isinstance(v, list) else str(v)) for k, v in agent.SAW.items()} if res == "sheer drop" else {})))
json.dump(got, open(os.path.join(OUT, "candidates.json"), "w"), indent=1, default=str); print({k: len(v) for k, v in got.items()})
