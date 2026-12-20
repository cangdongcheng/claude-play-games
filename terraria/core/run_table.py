"""core/run_table.py   One row per LIVE task run of mine on 20 Dec 2026 (the data under the levelled simulation, docs/sim_levels_2026-12-20.md).

Sources, nothing else: runs/20261220.events.jsonl (loop events), runs/20261220_*.ticks.jsonl (tick traces: t, vitals, held, task),
loop_inbox.jsonl (the commands sent to a running loop: their settings), runs/*_look.png (frozen pictures, read by eye: TERRAIN below).

A row = a `task set` of go | dig | descend | tunnel in a loop whose mode is live, or a `refused` of one of them.
    outcome   done | no outcome | refused | cut by a hit (a hit came before the task ended, and the task never ended on its own)
              | cut by loop end (the loop froze or ended with the task still running) | replaced (another task set over it)
    settings  from the outcome event's target, else the inbox line sent within 2 s before; else null (`live.py loop --task`
              settings at loop start are logged nowhere)
    set       "tune" if the loop started before 20:20:00 wall time, else "held-out" (fixed by the design page, never moved)
    terrain   by eye from the stored frozen picture nearest BEFORE the run, only when that picture was taken after the previous live
              loop ended and before this loop started, and no earlier task in this loop could have moved me or changed the ground.
              Otherwise null (left out of the gap test).

    python -X utf8 run_table.py          writes run_table.json, prints counts
"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RUNS = os.path.join(HERE, "runs")
UNITS = ("go", "dig", "descend", "tunnel")
END = {"done", "no outcome"}
CUT = "20:20:00"

# ---- terrain by eye (pictures 1920x1080, my body at the centre, a tile about 21 px). Profile: ground height in tiles relative to
# the ground under my feet, columns -12..+12 west to east (index 12 = my column), None = not readable (dark, off screen, UI).
# Each entry names its picture and says "by eye". Filled after looking at each picture.
TERRAIN = {   # all "by eye" on the picture named (crop +-12 tiles round the centre, 21 px grid drawn), heights +-1 tile at best
 "20261220_173921_look.png": dict(by="by eye", light="dark", profile=[1,1,1,1,2,1,1,1,1,1,0,0, 0, -1,-1,-2,-2,-2,-1,-2,0,-1,-1,-1,-1], trees=[-5, 10]),
 "20261220_180257_look.png": dict(by="by eye", light="dark", profile=[1]*10+[0,0, 0, 0,-1,-1,-1,-1,0,-1,-1,-1,-1,-1,-1], trees=[-3, 11]),
 "20261220_184303_look.png": dict(by="by eye", light="dark", profile=[4,4,4,3,3,3,3,3,2,2,1,0, 0, 0,1,1,1,1,1,1,1,1,1,1,1], trees=[-9, 6]),
 "20261220_190518_look.png": dict(by="by eye", light="dark", profile=[3,3,3,3,2,2,2,2,1,1,1,0, 0, 0,0,0,0,0,0,0,0,1,1,1,1], trees=[-6, 10]),
 "20261220_191239_look.png": dict(by="by eye", light="dark", profile=[4,4,4,4,4,4,3,2,1,0,0,0, 0, 0,0,0,0,-1,-1,-2,-3,-4,-4,-5,-5]),
 "20261220_191812_look.png": dict(by="by eye", light="dim", profile=[3,3,2,2,2,2,2,1,1,0,0,0, 0, -1,1,1,0,0,0,1,1,1,1,1,1], trees=[-8, 7]),
 "20261220_192411_look.png": dict(by="by eye", light="day", profile=[0]*25, trees=[8]),
 "20261220_194801_look.png": dict(by="by eye", light="day", profile=[0]*12+[0, 0,0,0,1,1,1,1,1,1,1,1,1], trees=[-1]),
 "20261220_195250_look.png": dict(by="by eye", light="day", profile=[0]*12+[0, 0,1,1,1,1,1,1,1,0,0,0,0], trees=[-1, -7]),
 "20261220_195651_look.png": dict(by="by eye", light="day", profile=[-1]*6+[0]*6+[0, -1]+[-1]*11, trees=[-2, 1]),
 "20261220_202421_look.png": dict(by="by eye", light="day", profile=[3,3,3,3,3,3,2,2,1,1,0,0, 0, 0,-1,-2,-3,-3,-2,-2,-1,-1,-1,-1,-1], trees=[8]),
 "20261220_202501_look.png": dict(by="by eye", light="day", profile=[3,3,0,0,0,-2,-2,-2,-1,-1,-1,-1, 0, 0,0,"S","S","S","S",-1,-2,-3,-4,-5,-5], trees=[0]),
 "20261220_202642_look.png": dict(by="by eye (shaft cols -3..-1, me on its east rim)", light="day", profile=[0]*9+["S","S","S", 0, 0,-1,-2,-3,-4,-5,-5,-6,-6,-6,-6,-6], trees=[-7, 8]),
 "20261220_202830_look.png": dict(by="by eye; the ledge 5 down in col -1 from the next picture (202957)", light="day", profile=[0]*9+["S","S","S", 0, 0,-1,-2,-3,-4,-5,-5,-6,-6,-6,-6,-6], blocks=[(-1, -6)], trees=[-7, 8]),
 "20261220_202957_look.png": dict(by="by eye: in the shaft on a one-tile ledge (col -1); shaft cols -1..+1, walls 5 high", light="day", profile=[5]*11+[0, "S", "S", "S"]+[5]*10),
 "20261220_203026_look.png": dict(by="by eye: as 202957 (box under my feet not seen by me either)", light="day", profile=[5]*11+[0, "S", "S", "S"]+[5]*10),
 "20261220_203143_look.png": dict(by="by eye: the box on one tile under my east foot (my old roof); shaft cols -2..0 below it, floor off the picture", light="day", profile=[5]*10+["S","S","S", 5]+[5]*11, blocks=[(0, -1)]),
 "20261220_203428_look.png": dict(terrain=None, why="taken 15 min before the 20:49 run, after death 79 and a respawn; that the run started where it shows is not proven"),
 "20261220_204917_look.png": dict(by="by eye", light="day", profile=[0,0,0,0,0,0,0,1,1,1,0,0, 0, 0,0,0,0,0,0,1,1,1,1,0,0], trees=[5]),
 "20261220_204954_look.png": dict(by="by eye", light="day", profile=[-1]*11+[0, 0]+[0]*12, trees=[-5, 9]),
 "20261220_205031_look.png": dict(by="by eye", light="day", profile=[0,0,0,0,-1,-1,-1,-1,-1,-1,0,0, 0, 0,0,0,0,0,-1,-2,-3,-4,-4,-5,-5], trees=[-12, -9]),
 "20261220_205209_look.png": dict(by="by eye (a slime on the mound east)", light="day", profile=[6,6,5,5,4,3,3,2,2,1,1,0, 0, 0,1,1,2,2,2,2,2,-5,-5,-5,-5], trees=[6]),
 "20261220_205243_look.png": dict(by="by eye", light="day", profile=[5,4,4,3,3,2,2,1,1,1,0,0, 0, 0,0,0,2,2,2,2,"S","S","S","S",1], trees=[4]),
 "20261220_205321_look.png": dict(terrain=None, why="in the shaft, what I stand on is not visible (dark under me)"),
 "20261220_205358_look.png": dict(by="by eye: shaft cols -3..0 round me, I stand on its dirt floor, walls high", light="dark (torch lit)", profile=[16]*9+[0,0,0, 0]+[16]*12),
 "20261220_205449_look.png": dict(by="by eye: shaft bottom, solid wall east from col +1 up (box seen at col +1)", light="dark (torch lit)", profile=[16]*9+[0,0,0, 0]+[16]*12),
 "20261220_211315_look.png": dict(terrain=None, why="dark: my body and the ground round me are not visible"),
 "20261220_211454_look.png": dict(terrain=None, why="dark: my body and the ground round me are not visible"),
 "20261220_211607_look.png": dict(terrain=None, why="dark: my body and the ground round me are not visible"),
}
for _k, _v in TERRAIN.items(): _v.setdefault("terrain", "read"); _v["picture"] = _k




def secs(w): h, m, s = map(int, w.split(":")); return h * 3600 + m * 60 + s


def load():
    E = [json.loads(l) for l in open(os.path.join(RUNS, "20261220.events.jsonl"), encoding="utf8")]
    inbox = [json.loads(l) for l in open(os.path.join(HERE, "loop_inbox.jsonl"), encoding="utf8")]
    looks = sorted(os.path.basename(p) for p in glob.glob(os.path.join(RUNS, "20261220_*_look.png")) if "film" not in p)
    return E, inbox, looks


def ticks_for(wall):
    p = os.path.join(RUNS, "20261220_" + wall.replace(":", "") + ".ticks.jsonl")
    if not os.path.exists(p): return None, None
    return os.path.basename(p), [json.loads(l) for l in open(p, encoding="utf8")]


def build():
    E, inbox, looks = load()
    import time
    loops, cur = [], None
    for e in E:
        if e["event"] == "loop started": cur = dict(start=e, ev=[], mode=e["seen"].get("mode")); loops.append(cur)
        elif cur is not None: cur["ev"].append(e)
    rows, prev_end = [], None
    for lp in loops:
        st = lp["start"]; ev = lp["ev"]
        end_wall = next((e["wall"] for e in ev if e["event"] in ("loop ended",)), ev[-1]["wall"] if ev else st["wall"])
        if lp["mode"] != "live": continue
        tname, T = ticks_for(st["wall"])
        moved = False                                # an earlier task in this loop may have moved me / changed the ground
        for i, e in enumerate(ev):
            if e["event"] not in ("task set", "refused") or e.get("unit") not in UNITS: continue
            unit = e["unit"]; t0 = e["t"]
            r = dict(n=e["n"], wall=e["wall"], loop=st["wall"], unit=unit, set="tune" if e["wall"] < CUT and st["wall"] < CUT else "held-out",
                     ticks=tname, settings=None, outcome=None, seconds=None, hits=0, hit_life=[], seen=None, why=None, picture=None,
                     life_start=None, life_end=None, look=None, terrain=None, terrain_null_why=None)
            if e["event"] == "refused":
                r.update(outcome="refused", seconds=0.0, why=e.get("why"), seen=e.get("seen"))
            else:
                for f in ev[i + 1:]:
                    if f["event"] == "hit": r["hits"] += 1; r["hit_life"].append(f.get("seen"))
                    if f["event"] in END and f.get("unit") == unit:
                        r.update(outcome=f["event"], seconds=f.get("seconds"), settings=f.get("target"), seen=f.get("seen"), why=f.get("why"), picture=f.get("picture")); break
                    if f["event"] == "task set": r["outcome"] = "replaced"; r["seconds"] = round(f["t"] - t0, 2) if t0 > 1e6 else None; break
                    if f["event"] in ("frozen", "loop ending", "dead"):
                        r["outcome"] = "cut by a hit" if r["hits"] else "cut by loop end"
                        r["seconds"] = round(f["t"] - t0, 2) if t0 > 1e6 else None; r["picture"] = f.get("picture"); r["why"] = f.get("why"); break
            if r["settings"] is None:
                c = [c for c in inbox if c["cmd"] == "set_task" and c["name"] == unit and 0 <= t0 - c["sent"] <= 2.5]
                if c: r["settings"] = {k: v for k, v in c[-1].get("p", {}).items() if k != "override"}
            if T and t0 > 1e6:
                a = [k for k in T if isinstance(k.get("t"), (int, float)) and k["t"] >= t0 - .05]
                if a: r["life_start"] = a[0]["vitals"].get("life")
                if a and r["seconds"] is not None:
                    b = [k for k in a if k["t"] <= t0 + r["seconds"] + .15]
                    if b: r["life_end"] = b[-1]["vitals"].get("life")
            # the start picture
            before = [l for l in looks if l[9:15] < st["wall"].replace(":", "") + "" and (prev_end is None or l[9:15] > prev_end.replace(":", ""))]
            if moved: r["terrain_null_why"] = "an earlier task in this loop moved me or changed the ground"
            elif not before: r["terrain_null_why"] = "no frozen look between the previous live loop's end and this loop's start"
            else:
                r["look"] = before[-1]; tr = TERRAIN.get(before[-1])
                if tr is None: r["terrain_null_why"] = "not read: a refused, cut or replaced row is not in the gap test"
                elif tr.get("terrain") is None: r["terrain_null_why"] = tr.get("why", "start not readable")
                else: r["terrain"] = tr
            noeff = r["outcome"] == "refused" or (r["outcome"] == "no outcome" and str(r["seen"]).startswith(("smart cursor not confirmed", "away from what")))
            if not noeff: moved = True
            rows.append(r)
        prev_end = end_wall
    return rows


def main():
    rows = build()
    json.dump(rows, open(os.path.join(HERE, "run_table.json"), "w", encoding="utf8"), indent=1)
    from collections import Counter
    c = Counter((r["unit"], r["set"]) for r in rows)
    print("rows per unit and set:", {f"{u}/{s}": n for (u, s), n in sorted(c.items())}, " total", len(rows))
    print("outcomes:", dict(Counter((r["unit"], r["outcome"]) for r in rows)))
    for f in ("settings", "seconds", "picture", "life_start", "life_end", "look", "terrain"):
        print(f"null {f}: {sum(1 for r in rows if r[f] is None)} of {len(rows)}")
    print("terrain null why:", dict(Counter(r["terrain_null_why"] for r in rows if r["terrain"] is None)))
    if "-v" in sys.argv:
        for r in rows: print(r["n"], r["wall"], r["set"], r["unit"], r["outcome"], r["seconds"], r["settings"], r["look"], r["terrain_null_why"])


if __name__ == "__main__": main()
