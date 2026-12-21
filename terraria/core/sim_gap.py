"""core/sim_gap.py   The gap test of levels L0 and L1 (docs/sim_levels_2026-12-20.md) on the run table (run_table.json).

For every row with terrain, an own ending (done | no outcome), its settings, and no hit during it (a hit is L2): the scene is built in
world.World from the terrain read by eye, the same unit runs with the same settings in the real loop, and the outcome class,
seconds, and tiles (by the body's reading) are compared. Rows set "tune" are printed for tuning; NOTHING was fitted on them (every
number is from world_calib.json, measured or marked unchecked). The verdict is on "held-out" rows only.
Pass marks: L0 (go): outcome right 8 of 10 AND time within 25 % 8 of 10 (on rows both ended done); L1 (dig, descend, tunnel):
outcome right 8 of 10 AND depth within 1 tile (where depth was read: a descend's body reading, a drill dig's sink read by eye).
Under 10 held-out rows: "n too small to pass".
Game speed (validation doc, 23:10-23:14): the recorder slows the game to 0.55-0.91 of real time, changing run to run; with it off the
game runs at 1.0. Each row carries `recorder` (run_table.py, from the films' spans). Time is reported for recorder-off rows (true
speed, the only fair comparison) and recorder-on rows apart. Every tune row was filmed: the time numbers fitted on them (start_lag,
legs_response, dig_seconds_dirt, run_speed 7.72) are in SLOWED game time. Nothing is refitted on held-out rows.

    python -X utf8 sim_gap.py          prints and writes runs/sim_gap_L0_L1.txt
"""
import io, json, os, re, sys
# second pass (16 px tiles: readings are true tiles; key start lag and legs response from tune rows, world_calib.json)
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import world

L0, L1 = ("go",), ("dig", "descend", "tunnel")


def tiles(seen):
    m = re.search(r"([+-]\d+\.\d) (?:of \d+ )?tiles", str(seen or "")); return float(m.group(1)) if m else None


def simulate(r, rows):
    # the body carries over inside one loop (general, from gamepad.smart_on and the hand): after an earlier pick task in the same
    # loop that was not a reader fault, the pick is in hand and the smart cursor is known on
    before = [q for q in rows if q["loop"] == r["loop"] and q["n"] < r["n"] and q["unit"] in L1 and q["outcome"] in ("done", "no outcome") and not q.get("reader_fault")]
    W = world.World(r["terrain"], first=r.get("first_in_loop", True), item="pick" if before else "sword", smart_cached=bool(before)); p = dict(r["settings"]); p.pop("override", None)
    out = world.run(W, r["unit"], p, seconds=80.0)
    return out, W


def main():
    rows = json.load(open(os.path.join(HERE, "run_table.json"), encoding="utf8")); allrows = rows
    buf = io.StringIO(); P = lambda *a: (print(*a), print(*a, file=buf))
    rf = [r for r in rows if r.get("reader_fault")]
    use = [r for r in rows if r["terrain"] and r["outcome"] in ("done", "no outcome") and r["settings"] and not r["hits"] and not r.get("reader_fault")]
    from collections import Counter
    P("NOTE (21 Dec): the 3 descend rows of 23:19-23:24 were dug live by the OLD descend unit; they are replayed here with the NEW one "
      "(rewritten 20 Dec night, commit b38217b). Left as they are: their gap mixes the unit change with the simulator's gap.")
    P(f"reader faults (own class, out of the L0/L1 pass marks; readers have their own tests): {len(rf)} rows {dict(Counter((r['unit'], r['set']) for r in rf))}")
    for r in rf: P(f"   reader fault {r['n']:>5} {r['wall']} {r['set']:8} {r['unit']:7} {r['reader_fault']}")
    rows = [r for r in rows if not r.get("reader_fault")]
    out_of = {"no terrain": sum(1 for r in rows if not r["terrain"]), "refused/cut/replaced": sum(1 for r in rows if r["terrain"] and r["outcome"] not in ("done", "no outcome")),
              "a hit during it (L2)": sum(1 for r in rows if r["terrain"] and r["outcome"] in ("done", "no outcome") and r["hits"]),
              "settings unknown": sum(1 for r in rows if r["terrain"] and r["outcome"] in ("done", "no outcome") and not r["hits"] and not r["settings"])}
    P(f"run table: {len(rows)} rows; in the gap test {len(use)}; left out: {out_of}")
    P("light, enemies, pictures: not simulated (light() says lit): every miss caused by a reader (box not found, dark) is a gap BY CONSTRUCTION")
    P(f"{'n':>5} {'wall':8} {'set':8} {'recorder':7} {'unit':7} {'settings':44} | {'observed':34} | {'simulated':34} | ok")
    res = []
    for r in use:
        o, W = simulate(r, allrows)
        st = {k: v for k, v in r["settings"].items() if k not in ("smart", "item")}
        ot, stl = tiles(r["seen"]), tiles(o["seen"])
        ok_out = o["outcome"] == r["outcome"]
        ok_t = (ok_out and r["outcome"] == "done" and r["seconds"] and abs(o["seconds"] - r["seconds"]) <= .25 * r["seconds"]) if r["outcome"] == "done" and o["outcome"] == "done" else None
        depth = None; dk = None
        if r["unit"] == "descend" and ot is not None and stl is not None: depth = abs(ot - stl) <= 1.0
        rd = (r.get("drill") or {}).get("read") or {}
        if r["unit"] == "dig" and rd.get("sank") is not None:
            dk = (rd["sank"], round(W.y(), 1), len(rd.get("gone", [])), len(W.broken)); depth = abs(dk[0] - dk[1]) <= 1.0
        res.append(dict(r=r, o=o, ok_out=ok_out, ok_t=ok_t, depth=depth, fall=W.falls, dk=dk))
        rec = {"on": "rec on ", "off": "rec OFF"}.get(r.get("recorder"), "rec ?  ")
        obs = f"{r['outcome']:10} {r['seconds']:5.1f}s {('%+.1f' % ot) if ot is not None else '  -  ':>6}"
        sim = f"{o['outcome']:10} {o['seconds']:5.1f}s {('%+.1f' % stl) if stl is not None else '  -  ':>6}" + (f" fall {W.falls}" if W.falls else "")
        P(f"{r['n']:>5} {r['wall']:8} {r['set']:8} {rec} {r['unit']:7} {json.dumps(st)[:44]:44} | {obs:34} | {sim:34} | {'outcome' if ok_out else 'OUTCOME WRONG'}"
          + ("" if ok_t is None else (", time ok" if ok_t else ", TIME OFF")) + ("" if depth is None else (", depth ok" if depth else ", DEPTH OFF")))
        if dk: P(f"{'':>5}   dig by eye ({r['drill']['name']}): sank {dk[0]} (sim {dk[1]}), tiles gone {dk[2]} (sim {dk[3]}): {rd.get('note')}")
        if r.get("after_read"): P(f"{'':>5}   after, by eye: {r['after_read']['note']}")
        if not ok_out: P(f"{'':>5}   observed: {str(r['seen'])[:150]}\n{'':>5}   simulated: {str(o['seen'])[:150]}")
    P("")
    for name, units in (("L0", L0), ("L1", L1)):
        for s in ("tune", "held-out"):
            R = [x for x in res if x["r"]["unit"] in units and x["r"]["set"] == s]
            k = sum(x["ok_out"] for x in R); T = [x["ok_t"] for x in R if x["ok_t"] is not None]; D = [x["depth"] for x in R if x["depth"] is not None]
            line = f"{name} {s:8}: outcome right {k} of {len(R)}; time within 25 % {sum(T)} of {len(T)}; depth within 1 tile {sum(D)} of {len(D)}"
            if s == "held-out":
                n = len(R)
                if n < 10: verdict = f"n too small to pass: {k} of {n} outcomes right"
                else:
                    okk = k >= .8 * n and (not T or sum(T) >= .8 * len(T)) and (name != "L1" or not D or all(D))
                    if name == "L0" and not T: okk = False
                    verdict = "PASSES" if okk else "DOES NOT PASS: not to be believed"
                line += f"  ->  {name} VERDICT: {verdict}"
            P(line)
    P("")
    P("TIME BY RECORDER (25 % rule; ratio = observed / simulated seconds, median and range; rows where both ended on their own)")
    for name, units in (("L0", L0), ("L1", L1)):
        for s in ("tune", "held-out"):
            for rc in ("off", "on"):
                R = [x for x in res if x["r"]["unit"] in units and x["r"]["set"] == s and x["r"].get("recorder") == rc]
                T = [x["ok_t"] for x in R if x["ok_t"] is not None]
                ra = sorted(x["r"]["seconds"] / x["o"]["seconds"] for x in R if x["r"]["outcome"] == x["o"]["outcome"] and x["o"]["seconds"] and x["r"]["seconds"])
                med = ("median %.2f, %.2f-%.2f" % (ra[len(ra) // 2], ra[0], ra[-1])) if ra else "-"
                P(f"{name} {s:8} recorder {rc:3}: rows {len(R):2}; done-done time within 25 % {sum(T)} of {len(T)}; obs/sim ratio {med}"
                  + ("   <- true game speed" if rc == "off" else "   <- slowed game (0.55-0.91), not a fair time test"))
    P("NOTE: every tune row was filmed (recorder on): start_lag .26 s, legs_response .16 s, dig_seconds_dirt .6 s and run_speed 7.72 t/s"
      " in world_calib.json were fitted in SLOWED game time. Not refitted tonight (held-out rows are never fitted on).")
    off = [x for x in res if x["r"].get("recorder") == "off"]
    for x in off:
        r, o = x["r"], x["o"]
        P(f"   true speed {r['n']} {r['unit']:7} {(r.get('drill') or {}).get('name', ''):13} observed {r['seconds']:5.2f} s, simulated {o['seconds']:5.2f} s, obs/sim {r['seconds'] / o['seconds'] if o['seconds'] else float('nan'):.2f}")
    P("")
    P("TIME IN GAME SECONDS (21 Dec; beside the lines above, verdicts unchanged): game seconds = observed seconds x game_speed, "
      "game_speed measured on film from my sword's swing (game_speed.py; run_table.py game_speed_by film | near), 1.0 with the recorder off. "
      "Rows without a measured speed are left out. ratio = game seconds / simulated seconds, on rows whose outcome matched and both have seconds.")
    for x in res:
        r, o = x["r"], x["o"]; gs = r.get("game_speed")
        if not isinstance(gs, (int, float)) or not r["seconds"] or not o["seconds"]: continue
        x["gr"] = r["seconds"] * gs / o["seconds"] if x["ok_out"] else None
        x["gt"] = (abs(r["seconds"] * gs - o["seconds"]) <= .25 * r["seconds"] * gs) if (r["outcome"] == "done" and o["outcome"] == "done") else None
        P(f"   game time {r['n']:>5} {r['wall']} {r['set']:8} {r['unit']:7} speed {gs:4.2f} ({r.get('game_speed_by', '')[:4]}, n={r.get('game_speed_n')})"
          f"  observed {r['seconds']:5.2f} s real = {r['seconds'] * gs:5.2f} s game; simulated {o['seconds']:5.2f} s; game/sim "
          + ("%.2f" % x["gr"] if x["gr"] is not None else "- (outcome differs)") + ("" if x["gt"] is None else (", within 25 %" if x["gt"] else ", OFF > 25 %")))
    for name, units in (("L0", L0), ("L1", L1)):
        for s_ in ("tune", "held-out", "all"):
            R = [x for x in res if x["r"]["unit"] in units and (s_ == "all" or x["r"]["set"] == s_) and x.get("gr") is not None]
            for rc in (("on", "off") if s_ != "all" else ("on",)):
                Q = sorted(x["gr"] for x in R if x["r"].get("recorder") == rc)
                T = [x["gt"] for x in R if x["r"].get("recorder") == rc and x.get("gt") is not None]
                med = ("median %.2f, range %.2f-%.2f, n=%d" % ((Q[len(Q) // 2] if len(Q) % 2 else (Q[len(Q) // 2 - 1] + Q[len(Q) // 2]) / 2), Q[0], Q[-1], len(Q))) if Q else "n=0"
                P(f"{name} {s_:8} recorder {rc:3}: game/sim ratio {med}; done-done within 25 % in game time {sum(T)} of {len(T)}")
    P("FINDING to read: the tune numbers (run_speed 7.72 t/s, start_lag, legs_response, dig_seconds_dirt) were fitted in SLOWED time on filmed "
      "rows. A recorder-on game/sim cluster away from 1 is the correction those numbers need (to be applied later, not here; nothing refitted).")
    open(os.path.join(HERE, "runs", "sim_gap_L0_L1.txt"), "w", encoding="utf8").write(buf.getvalue())


if __name__ == "__main__": main()
