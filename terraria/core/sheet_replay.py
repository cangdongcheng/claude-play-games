"""core/sheet_replay.py   S6 (design 10.2, rule 11): the sheet for the walks east, replayed on the flight of 22 Dec 11:51-12:18.

    sheet:  when "wet" do hold  (why: water is not ground) | when "hit" do "stance guard" (why: an enemy reached me) | hold=back

The four lake walks (docs/flight_2026-12-22.md, experiment 3b) as the loop traced them (runs/20261222_HHMMSS.ticks.jsonl). The `wet`
reading did not exist live then: it is recomputed here from the film (claude_65.mkv) with water.in_water on the frame at each of the
trace's ticks (film second = tick t - the film's begin in claude_65.json, which is the wall clock minus 11:48:08.2). The sheet's line
is fed those reads through the loop's own grammar (Loop._eval on a stand-in reading) with its rising-edge rule. A REPLAY, not a
validation: what I would have believed and when, no consequence of acting on it is known (the hold's walk back is not replayed)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.dirname(HERE)) if p not in sys.path]
VID = "E:/Claude Play Games/videos/"
FILM = VID + "claude_65.mkv"
RUNS = os.path.join(HERE, "runs")
WALKS = (("115648", "go east 20, 11:56:49"), ("115728", "go east 30, 11:57:29"), ("115815", "go east 30, 11:58:16"), ("121307", "go east 30, 12:13:08"))
SHEET = dict(hold="back", lines=[dict(when="wet", do="hold", why="water is not ground"), dict(when="hit", do="stance guard", why="an enemy reached me")])


def frames(path, times):
    import av
    c = av.open(path); s = c.streams.video[0]; times = sorted(times); out, i = {}, 0
    c.seek(int(max(0, times[0] - 1) / s.time_base), stream=s)
    for f in c.decode(s):
        t = float(f.pts * s.time_base)
        while i < len(times) and t >= times[i] - 1e-3:
            out[times[i]] = (t, f.to_ndarray(format="rgb24")); i += 1
        if i >= len(times): break
    c.close(); return out


def main(argv=()):
    import goalrec, loop, water
    begin = json.load(open(VID + "claude_65.json"))["begin"]
    ev = [json.loads(l) for l in open(os.path.join(RUNS, "20261222.events.jsonl"), encoding="utf-8")]
    sheet = goalrec.parse_sheet(SHEET)
    print(f"sheet: {goalrec.sheet_text(sheet)}")
    ok = True
    for stamp, what in WALKS:
        rows = [json.loads(l) for l in open(os.path.join(RUNS, f"20261222_{stamp}.ticks.jsonl"), encoding="utf-8")]
        t_set = next(e["t"] for e in ev if e["event"] == "task set" and e.get("unit") == "go" and rows[0]["t"] <= e["t"] <= rows[-1]["t"])
        end = next(e for e in ev if e["event"] in ("done", "no outcome") and e.get("unit") == "go" and e["t"] >= t_set)
        walk = [r for r in rows if t_set - .05 <= r["t"] <= end["t"] + .05]
        fs = frames(FILM, [r["t"] - begin for r in walk])
        reads = []
        for r in walk:
            ft, a = fs[r["t"] - begin]; v, depth, why = water.in_water(a); reads.append((r["t"] - begin, ft, v, depth, r["vitals"].get("life")))
        # the line through the loop's own grammar and edge rule: a stand-in body whose reading "wet" is the film's read at that tick
        class B:
            cur = None
            def reading(self, name):
                import readers
                if name == "wet" and self.cur is not None: return readers.Reading(name, {"wet": self.cur, "depth": None}, True, "film", 0.0, None)
                return readers.Reading(name, None, False, "film", 0.0, None)
        L = loop.Loop.__new__(loop.Loop); L.body = B(); L.count = {}; L.t_start = 0.0; L.fall_s = 0.0; L.life = None; L.places = None
        fired, was, hits, life0 = None, None, [], None
        for fsec, ft, v, depth, life in reads:
            L.body.cur = v; okc, _ = loop.Loop._eval(L, "wet", 0.0)
            if okc is not None:
                if okc and not was and fired is None: fired = (fsec, ft, depth)
                was = okc
            if life0 is not None and life is not None and life0 - life >= 1: hits.append(fsec)
            life0 = life if life is not None else life0
        e_end = end["t"] - begin; e_set = t_set - begin
        seq = "".join("W" if v is True else "." if v is False else "?" for _, _, v, _, _ in reads)
        print(f"\n{what}: task set at film {e_set:.2f} s, ended ({end['event']}) at {e_end:.2f} s: {end.get('seen', '')[:110]}")
        print(f"  {len(reads)} ticks; wet by the film at each tick (W wet, . dry, ? cannot tell): {seq}")
        if fired: print(f"  the `wet` line would have fired at film {fired[0]:.2f} s (frame {fired[1]:.2f}, depth {fired[2]}): {e_end - fired[0]:+.2f} s before the walk really ended, {fired[0] - e_set:.2f} s after it was set")
        else: print("  the `wet` line would not have fired (no tick read wet)")
        print(f"  the `hit` line: {'fires at ' + ', '.join(f'{h:.2f}' for h in hits) if hits else 'no life drop in the trace: would not have fired'}")
    return ok


if __name__ == "__main__":
    main(sys.argv[1:])
