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
# Second pass (the coordinator: a tile is 16 px, not 21): every profile re-read on a 16 px grid drawn on a 2x crop, 12 tiles each side,
# columns -12..+12 (my body on columns -1 and 0; profile index 12 = column 0), heights in tiles from my feet. "S" = open shaft, its
# floor not in the picture. air = [(col, row0, row1)] dug cells. Rows of a reader fault or with a hit are out of the gap test and
# were not re-read (terrain None, said so).
_OUT = "not re-read on 16 px: its row is a reader fault or had a hit (out of the gap test)"
TERRAIN = {
 "20261220_173921_look.png": dict(terrain=None, why=_OUT),
 "20261220_180257_look.png": dict(terrain=None, why=_OUT),
 "20261220_184303_look.png": dict(terrain=None, why=_OUT),
 "20261220_190518_look.png": dict(terrain=None, why="night: my body and the ground round me too dark to read on the 16 px grid"),
 "20261220_191239_look.png": dict(by="by eye, 16 px grid", light="dark", profile=[6,6,6,5,4,3,2,1,1,0,0,0, 0, 0,0,0,0,0,-1,-1,-2,-2,-4,-5,-5]),
 "20261220_191812_look.png": dict(by="by eye, 16 px grid (graveyard; I stand in a dip, col 0 one lower)", light="dim", profile=[4,4,4,3,3,3,2,2,1,1,0,0, -1, -1,2,1,1,1,1,1,1,2,2,2,2], trees=[-12, 9]),
 "20261220_192411_look.png": dict(terrain=None, why=_OUT),
 "20261220_194801_look.png": dict(terrain=None, why=_OUT),
 "20261220_195250_look.png": dict(terrain=None, why=_OUT),
 "20261220_195651_look.png": dict(by="by eye, 16 px grid", light="day", profile=[-1,-1,-1,-1,0,0,0,0,0,0,0,0, 0, 0,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1], trees=[-3, 1, 5]),
 "20261220_202421_look.png": dict(by="by eye, 16 px grid", light="day", profile=[5,5,5,5,4,3,3,3,2,1,1,0, -1, -1,-2,-4,-4,-4,-3,-2,-2,-2,-2,-1,-1], trees=[10]),
 "20261220_202501_look.png": dict(by="by eye, 16 px grid (my shaft cols 4-7 east)", light="day", profile=[0,0,-1,-2,-3,-3,-3,-2,-1,-1,-1,0, -1, -1,-2,-2,"S","S","S","S",-4,-2,-2,-1,-1], trees=[-1]),
 "20261220_202642_look.png": dict(terrain=None, why=_OUT),
 "20261220_202830_look.png": dict(by="by eye, 16 px grid: shaft cols -4..-1 (back wall only), I stand on its east rim, col 0", light="day", profile=[1,1,1,1,1,1,0,0,"S","S","S","S", 0, 0,-1,-2,-3,-4,-6,-7,-7,-7,-7,-7,-7], trees=[-10, 10]),
 "20261220_202957_look.png": dict(terrain=None, why="in the shaft: what I stand on is not visible (dark under me)"),
 "20261220_203026_look.png": dict(terrain=None, why=_OUT),
 "20261220_203143_look.png": dict(by="by eye, 16 px grid: the box on the one tile under my east foot (old roof); shaft cols -3..0, floor off the picture", light="day", profile=[8,8,8,7,7,7,7,7,7,"S","S","S", "S", 7,8,7,6,4,3,1,0,0,1,1,1], blocks=[(0, -1)]),
 "20261220_203428_look.png": dict(terrain=None, why="taken 15 min before the 20:49 run (film claude_38 frame used instead)"),
 "20261220_204917_look.png": dict(by="by eye, 16 px grid", light="day", profile=[0,0,0,0,0,0,1,1,1,1,0,0, 0, 0,0,0,0,0,0,0,0,0,1,1,1], trees=[6]),
 "20261220_204954_look.png": dict(by="by eye, 16 px grid", light="day", profile=[-1]*11+[0, 0]+[0]*12, trees=[-6, 11]),
 "20261220_205031_look.png": dict(by="by eye, 16 px grid", light="day", profile=[0,-3,-3,-2,-1,-2,-3,-2,0,0,0,0, 0, 0,0,0,0,0,-1,-2,-3,-4,-5,-5,-6], trees=[-12]),
 "20261220_205209_look.png": dict(by="by eye, 16 px grid: a 2-tile step at col 3 (a slime on it)", light="day", profile=[8,8,7,6,5,5,4,4,3,3,2,0, 0, 0,0,2,2,2,2,3,2,2,1,"S","S"], trees=[6]),
 "20261220_205243_look.png": dict(terrain=None, why=_OUT),
 "20261220_205321_look.png": dict(terrain=None, why="in the shaft, what I stand on is not visible (dark under me)"),
 "20261220_205358_look.png": dict(terrain=None, why="in my shaft: it goes on below my feet in the picture; what holds me is not visible"),
 "20261220_205449_look.png": dict(terrain=None, why=_OUT),
 "20261220_211315_look.png": dict(terrain=None, why="dark: my body and the ground round me are not visible"),
 "20261220_211454_look.png": dict(terrain=None, why="dark: my body and the ground round me are not visible"),
 "20261220_211607_look.png": dict(terrain=None, why="dark: my body and the ground round me are not visible"),
}
# Rows with no valid picture: the film frame at the task's start (E:/Claude Play Games/videos/claude_NN.mkv, frame at events t - begin,
# 1280x720, 10.67 px a tile, 16 px grid scaled), by eye. Key = row n.
_PIT30 = [(0, -3, 0)]
FILM_TERRAIN = {
 577: dict(terrain=None, why="film claude_23 6.16 s: night, a shaft edge under me, too dark to tell solid from back wall"),
 678: dict(terrain=None, why="film claude_24 122.13 s: dusk, my body not visible in the frame"),
 792: dict(by="by eye, film claude_29 44.10 s", light="day", profile=[-1,-1,-1,0,0,0,0,0,0,0,0,0, 0, 0,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1], trees=[-3, 1, 5], air=[(-1, -2, 0)]),
 796: dict(by="by eye, film claude_29 46.56 s", light="day", profile=[-1,-1,-1,0,0,0,0,0,0,0,0,0, 0, 0,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1,-1], trees=[-3, 1, 5], air=[(-1, -3, 0)]),
 835: dict(by="by eye, film claude_30 7.30 s", light="day", profile=[1,1,1,1,-2,1,1,0,0,0,0,0, 0]+[0]*12, trees=[-10, -6, -2], air=[(0, -2, 0)]),
 839: dict(by="by eye, film claude_30 10.23 s", light="day", profile=[1,1,1,1,-2,1,1,0,0,0,0,0, 0]+[0]*12, trees=[-10, -6, -2], air=_PIT30),
 843: dict(by="by eye, film claude_30 13.17 s", light="day", profile=[1,1,1,1,-2,1,1,0,0,0,0,0, 0]+[0]*12, trees=[-10, -6, -2], air=_PIT30 + [(1, -2, 0)]),
 847: dict(by="by eye, film claude_30 17.05 s", light="day", profile=[1,1,1,1,-2,1,1,0,0,0,0,0, 0]+[0]*12, trees=[-10, -6, -2], air=_PIT30 + [(1, -2, 0), (2, -1, 0)]),
 860: dict(by="by eye, film claude_31 1.56 s", light="day", profile=[1,1,1,1,-2,1,1,0,0,0,0,0, 0]+[0]*12, trees=[-10, -6, -2], air=_PIT30 + [(1, -2, 0), (2, -1, 0)]),
 864: dict(by="by eye, film claude_31 5.37 s (the pit now west of me)", light="day", profile=[1,1,1,1,0,0,0,0,0,0,0,0, 0]+[0]*12, trees=[-10, -6], air=[(-4, -3, 0), (-3, -2, 0), (-2, -1, 0)]),
 868: dict(by="by eye, film claude_31 10.15 s (I stand one tile under the surface in my hole)", light="day", profile=[2,1,1,1,1,1,1,-1,0,0,0,0, 0, 1,1,1,1,1,1,1,1,1,1,1,1], trees=[-10, -6]),
 872: dict(by="by eye, film claude_31 13.92 s", light="day", profile=[1,1,1,1,1,1,1,0,-2,0,0,0, 0, 0,1,1,1,1,1,1,1,1,1,1,1], trees=[-10, -6]),
 876: dict(by="by eye, film claude_31 16.92 s (two under the surface now)", light="day", profile=[2,2,2,2,2,2,2,2,-1,-1,1,0, 0, 1,2,2,2,2,2,2,2,2,2,2,2], trees=[-10, -6]),
 1034: dict(by="by eye, film claude_38 0.18 s (graveyard, I stand in a dip)", light="dim", profile=[4,4,4,3,3,3,2,2,2,1,0,0, 0, -1,2,1,1,1,1,1,1,2,2,2,2], trees=[-12, 9]),
 1116: dict(terrain=None, why="film claude_39 39.48 s: in the shaft, what I stand on is not visible"),
 1183: dict(terrain=None, why="film claude_44 4.17 s: dark, solid and dug air not told apart"),
}
# Reader faults (the coordinator's rule): the live miss was a reader's, not the body's: the smart cursor's box not seen ('not
# confirmed'), 'away from what' (the throw side not read), and row 16 (validation doc: one frozen picture for 60 s, the measure read
# -0.0 while the film shows me moving west).
READER_FAULT_DOC = {16: "validation doc: the grab returned one frozen picture for 60 s; the film shows me moving"}
def reader_fault(r):
    s = str(r.get("seen") or "")
    if "not confirmed" in s or s.startswith("away from what"): return s[:60]
    return READER_FAULT_DOC.get(r["n"])
for _k, _v in list(TERRAIN.items()) + list(FILM_TERRAIN.items()):
    assert "profile" not in _v or len(_v["profile"]) == 25, (_k, len(_v["profile"]))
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
            r["first_in_loop"] = not any(f["event"] == "task set" for f in ev[:i])
            r["reader_fault"] = None
            ft = FILM_TERRAIN.get(r["n"])
            if ft is not None:
                r["look"] = "film"
                if "profile" not in ft: r["terrain_null_why"] = ft["why"]
                else: ft = dict(ft, terrain="read", picture="film"); r["terrain"] = ft
            elif moved: r["terrain_null_why"] = "an earlier task in this loop moved me or changed the ground"
            elif not before: r["terrain_null_why"] = "no frozen look between the previous live loop's end and this loop's start"
            else:
                r["look"] = before[-1]; tr = TERRAIN.get(before[-1])
                if tr is None: r["terrain_null_why"] = "not read: a refused, cut or replaced row is not in the gap test"
                elif tr.get("terrain") is None: r["terrain_null_why"] = tr.get("why", "start not readable")
                else: r["terrain"] = tr
            r["reader_fault"] = reader_fault(r)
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
