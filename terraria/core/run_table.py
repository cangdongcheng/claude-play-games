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

    recorder  on | off: on when a film E:/Claude Play Games/videos/claude_NN.json {begin} .. its key log's last t (claude_NN.jsonl)
              overlaps the run's time. game_speed 1.0 when off (swing .33 s, live probe 23:10-23:14); "unknown, 0.55-0.91" when on
              (the recorder slows the game by an amount that changes run to run: validation doc, 23:10-23:14).
    game_speed  (since 21 Dec) MEASURED on film when the recorder was on: game_speed.json (the sword's swing, .33 s / period on film);
              the median of the readings inside the run (game_speed_by "film"), else of the nearest readings within 60 s in the same
              film ("near"), else null ("none within 60 s"). game_speed_n = readings used. Recorder off: 1.0 (live probe, n=2).
    drill     rows named in runs/drill_20261220.txt (23:15-23:27, recorder off): name, BEFORE and AFTER pictures, and what changed
              between them read by eye on the 16 px grid (DRILL_AFTER).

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
 # ---- 23:14-23:24 (drill night; held-out). Grid phase found per picture (tile edges by the 16-periodic gradient), so column 0 is the
 # tile under my EAST foot and -1 under my WEST foot exactly. Profiles of the drill digs: the d1 ground, then +1 per tile I had sunk.
 "20261220_231400_look.png": dict(by="by eye, 16 px grid, cols -12..+33 (the walk goes 25 east): my stair's mouth at cols 12-14 is 3 wide, its stepped floor at -5/-4/-3 going down west under the -1 ground", light="dusk",
     profile=[5]*8 + [4, 3, 2, 0, 0, -1, -1, 0] + [-1]*8 + [-5, -4, -3, 0, 0, 1, 1, 1, 1, 1] + [0]*12, trees=[3, 7, 18, 32]),
 "20261220_231648_look.png": dict(by="by eye, 16 px grid (d1 BEFORE): flat at 0 east, a +1 hill cols -7..-2", light="dusk",
     profile=[-2, -2, -1, 0, 0, 1, 1, 1, 1, 1, 1, 0, 0] + [0]*12, trees=[-6, 8]),
 "20261220_231714_look.png": dict(by="by eye, 16 px grid (d2 BEFORE): in d1's hole, cols -1,0 one deep", light="dusk",
     profile=[-1, -1, 0, 1, 1, 2, 2, 2, 2, 2, 2, 0, 0] + [1]*12, trees=[-6, 8]),
 "20261220_231735_look.png": dict(by="by eye, 16 px grid (d3 BEFORE): hole cols -1,0 two deep; col -1 row -1 already dug (a pocket under my west foot)", light="dusk",
     profile=[0, 0, 1, 2, 2, 3, 3, 3, 3, 3, 3, 0, 0] + [2]*12, trees=[-6, 8], air=[(-1, -1, 0)]),
 "20261220_231756_look.png": dict(by="by eye, 16 px grid (d4 BEFORE): hole cols -1,0 three deep; col 1 dug at rows 1-2 (the box on col 1 row 0)", light="dusk",
     profile=[1, 1, 2, 3, 3, 4, 4, 4, 4, 4, 4, 0, 0] + [3]*12, trees=[-6, 8], air=[(1, 1, 3)]),
 "20261220_231951_look.png": dict(by="by eye, 16 px grid (e1 BEFORE): hole cols -1,0 three deep, col 1 dug rows 1-2, col -2 dug row 1", light="dusk",
     profile=[3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 3, 0, 0] + [3]*12, air=[(1, 1, 3), (-2, 1, 2)]),
 "20261220_232033_look.png": dict(terrain=None, why=_OUT),
 "20261220_232100_look.png": dict(terrain=None, why=_OUT),
 "20261220_232324_look.png": dict(by="by eye, 16 px grid, dark shaft brightened (e2b BEFORE): floor under cols -1..1 at my feet, shaft 3 wide here (cols -1..1, rows 0-2), 2 wide above; walls set at the surface about 8 above (e1 sank 4.9 from 3 deep)", light="dark (shaft at night, brightened)",
     profile=[8]*11 + [0, 0] + [8]*12, air=[(1, 0, 3)]),
 "20261220_232352_look.png": dict(by="by eye, 16 px grid, dark shaft brightened (e3b BEFORE): I stand on col -1 row -1; col 0 row -1 is dug (my east foot over air); walls at the surface about 12 above", light="dark (shaft at night, brightened)",
     profile=[12]*11 + [0, 0] + [12]*12, air=[(0, -1, 0)]),
}
# What changed BEFORE -> AFTER in the drill (runs/drill_20261220.txt), by eye on the 16 px grid. Columns as above (0 = east foot);
# rows in the BEFORE picture's frame (row -1 = the tile under my feet). sank = tiles my feet went down (from where the unchanged
# ground beside the hole sits in AFTER). Held-out evidence: NOTHING in world.py was changed from it.
DRILL_AFTER = {
 "d1_down": dict(sank=1, gone=[(-1, -1), (0, -1)], box_after="col -1 (west foot), the next row down",
                 note="BOTH foot columns' tiles under me went; I sank 1 tile; the next box sits under my WEST foot"),
 "d2_down": dict(sank=1, gone=[(-1, -1), (0, -1), (-1, -2)], box_after="col 0 (east foot), under my feet",
                 note="both foot columns went one row and the west one a second row (a pocket under my west foot); I sank 1"),
 "d3_down_east": dict(sank=1, gone=[(0, -1), (1, 0), (1, 1)], box_after="col 1 beside my east foot, at foot level",
                 note="in a 2-deep hole down_east took the wall EAST of me at body height (col 1 rows 0-1) and the tile under my east foot; I sank 1"),
 "d4_down_west": dict(sank=0, gone=[(1, 0)], box_after="col -2 beside my west foot, at foot level",
                 note="3 hits during it; the only tile gone is EAST (col 1 row 0, where the box was before the dig); the box ended west beside me; I did not sink"),
 "e1_descend4": dict(sank=None, note="AFTER too dark under me to count rows by eye; the body read +4.9"),
 "e2_descend3": dict(sank=0, note="refused by the smart cursor check (reader fault): nothing changed"),
 "e3_descend3": dict(sank=0, note="refused by the smart cursor check (reader fault): nothing changed"),
 "e2b_descend3": dict(sank=None, note="AFTER dark: shaft 2 wide below, box under col 1; rows not countable by eye; the body read +3.9"),
 "e3b_descend3": dict(sank=None, note="AFTER dark; the body read +3.0"),
}
GO_AFTER = {1242: dict(by="by eye, landmarks in 20261220_231400 vs 231537 (trees, the +1 hill, the stair's mouth)", moved_by_landmarks=24.2,
                       note="the body read +26.0; four landmarks say 24.0-24.4 tiles; no jump; I did not fall into the 3-wide mouth (crossed at a run)")}
VIDEOS = "E:/Claude Play Games/videos"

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
    assert "profile" not in _v or len(_v["profile"]) >= 25, (_k, len(_v["profile"]))    # cols -12.. east; more than 25 = read further east
for _k, _v in TERRAIN.items(): _v.setdefault("terrain", "read"); _v["picture"] = _k




def secs(w): h, m, s = map(int, w.split(":")); return h * 3600 + m * 60 + s


def load():
    E = [json.loads(l) for l in open(os.path.join(RUNS, "20261220.events.jsonl"), encoding="utf8")]
    inbox = [json.loads(l) for l in open(os.path.join(HERE, "loop_inbox.jsonl"), encoding="utf8")]
    looks = sorted(os.path.basename(p) for p in glob.glob(os.path.join(RUNS, "20261220_*_look.png")) if "film" not in p)
    return E, inbox, looks


def ticks_for(wall):
    """The tick trace of the loop started at `wall`: its file is named by the second the trace opened, 0-3 s before the event."""
    for d in (0, 1, 2, 3):
        w = secs(wall) - d; p = os.path.join(RUNS, "20261220_%02d%02d%02d.ticks.jsonl" % (w // 3600, w // 60 % 60, w % 60))
        if os.path.exists(p): return os.path.basename(p), [json.loads(l) for l in open(p, encoding="utf8")]
    return None, None


def films():
    """[(name, begin, end)] of my films: begin from claude_NN.json, end = begin + the key log's last t."""
    out = []
    for p in sorted(glob.glob(os.path.join(VIDEOS, "claude_*.json"))):
        k = p[:-5] + ".jsonl"
        if not os.path.exists(k): continue
        b = json.load(open(p, encoding="utf8"))["begin"]; last = None
        with open(k, "rb") as f:
            f.seek(max(0, os.path.getsize(k) - 4000)); tail = f.read().decode("utf8", "ignore").strip().splitlines()
        for l in reversed(tail):
            try: last = json.loads(l)["t"]; break
            except Exception: continue
        if last is not None: out.append((os.path.basename(p)[:-5], b, b + last))
    return out


GS = os.path.join(HERE, "game_speed.json")


def measured_speed(film, t0, t1, near=60.0):
    """(speed, n, by) from game_speed.json's sword readings ('guard' phase) of that film: inside [t0, t1], else nearest within `near` s."""
    if not os.path.exists(GS): return None, 0, "game_speed.json missing"
    R = [r for r in json.load(open(GS, encoding="utf8")).get(film, {}).get("kept", []) if r[4] == "guard"]
    med = lambda xs: round(sorted(xs)[len(xs) // 2] if len(xs) % 2 else (sorted(xs)[len(xs) // 2 - 1] + sorted(xs)[len(xs) // 2]) / 2, 3)
    ins = [r[2] for r in R if t0 - 2.0 <= r[0] <= t1 + 2.0]                       # a window's middle within 2 s of the run (a 4 s window)
    if ins: return med(ins), len(ins), "film"
    d = sorted((min(abs(r[0] - t0), abs(r[0] - t1)), r[2]) for r in R)
    d = [x for x in d if x[0] <= near]
    if d:
        close = [v for dd, v in d if dd <= d[0][0] + 5.0]                          # the nearest readings: those within 5 s of the nearest
        return med(close), len(close), "near"
    return None, 0, f"no sword reading within {near:g} s"


def recorder(F, t0, t1):
    if not F: return dict(recorder=None, game_speed=None, film=None, recorder_why="films not found (" + VIDEOS + ")")
    hit = [n for n, b, e in F if b <= t1 and e >= t0]
    if hit:
        sp, n, by = next((m for m in (measured_speed(h, t0, t1) for h in hit) if m[0] is not None), measured_speed(hit[0], t0, t1))
        return dict(recorder="on", game_speed=sp, game_speed_n=n, game_speed_by=by, film=hit[0])
    return dict(recorder="off", game_speed=1.0, game_speed_n=2, game_speed_by="recorder off: live probe 23:10-23:14", film=None)


def drill():
    p = os.path.join(RUNS, "drill_20261220.txt"); out = {}
    if not os.path.exists(p): return out
    for l in open(p, encoding="utf8"):
        m = re.match(r"(\d\d:\d\d:\d\d) (\S+) before=runs/(\S+) after=runs/(\S+)", l.strip())
        if m: out[m.group(3)] = dict(name=m.group(2), wall=m.group(1), before=m.group(3), after=m.group(4), read=DRILL_AFTER.get(m.group(2)))
    return out


def build():
    E, inbox, looks = load(); F = films(); D = drill()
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
            r.update(recorder(F, t0, t0 + (r["seconds"] or 0.0)))
            dr = D.get(r["look"]) if r["look"] else None
            r["drill"] = dr if dr and secs(dr["wall"]) - 40 <= secs(r["wall"]) <= secs(dr["wall"]) + 5 else None
            if r["n"] in GO_AFTER: r["after_read"] = GO_AFTER[r["n"]]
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
    print("game speed by:", dict(Counter(str(r.get("game_speed_by"))[:30] for r in rows)))
    print("recorder:", dict(Counter((r["set"], r["recorder"]) for r in rows)), " drill rows:", [r["drill"]["name"] for r in rows if r.get("drill")])
    for f in ("settings", "seconds", "picture", "life_start", "life_end", "look", "terrain"):
        print(f"null {f}: {sum(1 for r in rows if r[f] is None)} of {len(rows)}")
    print("terrain null why:", dict(Counter(r["terrain_null_why"] for r in rows if r["terrain"] is None)))
    if "-v" in sys.argv:
        for r in rows: print(r["n"], r["wall"], r["set"], r["unit"], r["outcome"], r["seconds"], r["settings"], r["look"], r["recorder"], r["film"], r["terrain_null_why"])


if __name__ == "__main__": main()
