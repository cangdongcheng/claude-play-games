"""core/kills_test.py   The kill counter (kills.py) against kills labelled by eye (terraria/knowledge/kills/truth.json).

    kills_test.py harvest tune|held|dense    the witnesses on each segment's film (3 pictures a second, the loop's crop round my
                                             body; gametext + marks in this process; my swing from the film's key log) ->
                                             terraria/knowledge/kills/witness_<id>.json (slow: ~0.2 s a picture)
    kills_test.py score tune|held|dense      kills.Kills on the saved witnesses: the marks table
    kills_test.py selftest                   a stand-in feed (no films): the bound, low never above, the unsure event, the hook
Sends no input."""
import os, sys, json, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import kills

STORE = os.path.join(HERE, "..", "knowledge", "kills")
FILMS = "E:/Claude Play Games/videos"
EVERY = .33
WITHIN = 2.0                 # s: a kill found within this of the eye's time


def truth():
    with open(os.path.join(STORE, "truth.json"), encoding="utf8") as f: return json.load(f)


CAM = {"w01": 175.18, "w02": 274.15, "w03": 469.07}      # kill-camera windows of claude_64 (runs/cam/wNN, 1080 crops as live): film t = cam t + this


def segments(split):
    T = truth()
    if split == "cam":                                    # the same claude_64 kills, on the live camera's own 1080 crops (tuning)
        out = []
        for w, off in CAM.items():
            import glob
            fs = sorted(glob.glob(os.path.join(HERE, "runs", "cam", w, "*.jpg"))); t1 = off + int(os.path.basename(fs[-1])[:5]) / 10
            ks = [k for s in T["segments"] if s["film"] == "claude_64" for k in s["kills"] if off <= k[0] <= t1]
            out.append(dict(id="c64cam_" + w, film="claude_64", t0=off, t1=t1, split="cam", kills=ks, cam=w, off=off))
        return out
    if split == "dense":
        return [dict(id="c65_dense%d" % i, film=d["film"], t0=d["t0"], t1=d["t1"], split="dense", kills=None) for i, d in enumerate(T["dense"])]
    return [s for s in T["segments"] if s["split"] == split]


def harvest(split):
    import replay, gametext, marks, doing
    for s in segments(split):
        out = os.path.join(STORE, "witness_%s.json" % s["id"])
        if os.path.exists(out): print("have", out); continue
        film = os.path.join(FILMS, s["film"] + ".mkv")
        F = doing.Film(film); E = gametext.Events(reader=gametext.Reader(save_unknown=False)); M = marks.Marks()
        rows = []; t_start = time.time()
        src = replay.frames(os.path.join(HERE, "runs", "cam", s["cam"]), 0, 1e9, EVERY) if s.get("cam") else replay.frames(film, s["t0"], s["t1"], EVERY)
        for t, a in src:
            if s.get("cam"): t = t + s["off"]; c = a
            else: c = kills.crop_round_me(a)
            try: tx = E.feed(c, t)
            except Exception as e: tx = [{"kind": "failed", "why": str(e)[:80]}]
            br = M.feed(c, t)
            d = F.at(t); sw = d.swing if d is not None else None
            rows.append(dict(t=round(t, 3), text=[{k: v for k, v in e.items() if k in ("kind", "item", "count", "value", "box", "t", "text")} for e in tx],
                             bars=[e if e["kind"] != "creature_at" else dict(t=e["t"], kind="creature_at", bars=[{k: b[k] for k in ("id", "dx", "dy")} for b in e["bars"]])
                                   for e in br], swing=sw))
        with open(out, "w", encoding="utf8") as f: json.dump(dict(seg=s["id"], film=s["film"], t0=s["t0"], t1=s["t1"], every=EVERY, rows=rows), f)
        print(s["id"], len(rows), "pictures", "%.0f s" % (time.time() - t_start), "->", out)


def run(seg_id):
    with open(os.path.join(STORE, "witness_%s.json" % seg_id), encoding="utf8") as f: W = json.load(f)
    K = kills.Kills(); evs = []
    for r in W["rows"]:
        for e in K.feed(r["t"], text=r["text"], bars=r["bars"], swing=r["swing"]): evs.append(e)
    end = W["rows"][-1]["t"] if W["rows"] else W["t1"]
    for e in K.feed(end + kills.CLOSE + .1): evs.append(e)
    return K, evs


def score(split):
    rows = []; tot = dict(found=0, kills=0, false=0, inbound=0, lowok=0, sureeq=0, besteq=0, segs=0)
    for s in segments(split):
        if not os.path.exists(os.path.join(STORE, "witness_%s.json" % s["id"])): print("no witnesses for", s["id"]); continue
        K, evs = run(s["id"]); S = K.state()
        found = [e for e in evs if e["kind"] == "kill"]
        if s["kills"] is None:
            un = [e for e in evs if e["kind"] == "count unsure"]
            print("%-10s dense: sure %d low %d high %d, 'count unsure' said: %s, kill episodes %d" % (s["id"], S["sure"], S["low"], S["high"],
                  un[0]["why"] if un else "no", len(found)))
            continue
        sure_t = [k for k in s["kills"] if k[2]]; n_lo = len(sure_t); n_hi = len(s["kills"])
        # per kill: an episode whose start is within WITHIN of the eye's time and that holds >= 1 kill (low or high)
        used = {}
        hit = 0
        for k in sure_t:
            c = [i for i, e in enumerate(found) if abs(e["t"] - k[0]) <= WITHIN and e["high"] - used.get(i, 0) > 0]
            if c: used[c[0]] = used.get(c[0], 0) + 1; hit += 1
        # false: kills claimed (sure) beyond what the eye allows in episodes far from any eye kill
        false = sum(e["sure"] for e in found if not any(abs(e["t"] - k[0]) <= WITHIN for k in s["kills"]))
        inb = S["low"] <= n_hi and S["high"] >= n_lo
        lowok = S["low"] <= n_hi
        sureeq = n_lo <= S["sure"] <= n_hi; besteq = n_lo <= S["best"] <= n_hi; tot["besteq"] += besteq
        tot["found"] += hit; tot["kills"] += n_lo; tot["false"] += false; tot["inbound"] += inb; tot["lowok"] += lowok; tot["sureeq"] += sureeq; tot["segs"] += 1
        print("%-7s eye %d%s  sure %d low %d high %d best %d  found %d/%d  false %d  bound %s low %s sure %s best %s   %s" % (
            s["id"], n_lo, "" if n_hi == n_lo else "..%d" % n_hi, S["sure"], S["low"], S["high"], S["best"], hit, n_lo, false,
            "ok" if inb else "MISS", "ok" if lowok else "OVER", "=" if sureeq else "!=", "=" if besteq else "!=",
            " ".join("%.1f:%s" % (e["t"], "".join("%s%d" % (k[0], v) for k, v in e["witnesses"].items())) for e in found)))
    if tot["segs"]:
        print("\n%s: bound holds %d/%d, low never above %d/%d, found within %.0f s %d/%d, false %d per %d kills, sure == eye %d/%d, best == eye %d/%d" % (
            split.upper(), tot["inbound"], tot["segs"], tot["lowok"], tot["segs"], WITHIN, tot["found"], tot["kills"], tot["false"],
            tot["kills"], tot["sureeq"], tot["segs"], tot["besteq"], tot["segs"]))
    return tot


def selftest():
    K = kills.Kills(); sw = dict(active=True, reach=3.75)
    bar = lambda t, dx=1.0: dict(kind="creature_gone", kill=True, dx=dx, dy=1.0, last_seen=t, t=t + 1)
    ev = []
    ev += K.feed(10.0, swing=sw)
    ev += K.feed(11.0, bars=[bar(10.0)], swing=sw)
    ev += K.feed(11.4, text=[dict(kind="pickup", item="Gel", count=2, t=11.4)], swing=sw)
    ev += K.feed(15.0, swing=sw)
    s = K.state(); assert (s["sure"], s["low"], s["high"]) == (1, 1, 2), s     # Gel (2): one or two slimes
    assert any(e["kind"] == "count unsure" for e in ev), ev
    ev = K.feed(20.0, bars=[bar(19.0, dx=12.0)], swing=sw)                      # far from my swing: not mine
    assert ev and ev[0]["kind"] == "kill not mine", ev
    ev = K.feed(40.0, text=[dict(kind="pickup", item="Gel", count=1, t=40.0)], swing=dict(active=False))   # no swing for 25 s: not mine
    K.feed(45.0); s = K.state(); assert s["low"] == 1 and s["slime"]["low"] == 1, s
    K.feed(50.0, swing=sw); K.feed(50.5, text=[dict(kind="pickup", item="Copper Coin", count=60, t=50.5)], swing=sw); K.feed(55.0)
    s = K.state(); assert s["low"] == 1 and s["high"] == 3, s                   # a coin alone: high only (pots give coins)
    # the loop hook on a stand-in loop: count.kill follows low
    class B: pass
    class L:
        def __init__(self): self.body = B(); self.body.a = None; self.count = {}; self.said = []; self.doing = None
        def note(self, k, n=1): self.count[k] = self.count.get(k, 0) + n
        def _emit(self, what, **kw): self.said.append((what, kw))
    lp = L(); H = kills.LoopKills(proc=False)
    class D: swing = sw
    lp.doing = D()
    lp.body._text_new = [dict(kind="pickup", item="Gel", count=1, t=1.0)]; H.tick(lp, 1.0)
    lp.body._text_new.append(dict(kind="pickup", item="Gel", count=1, t=5.0)); H.tick(lp, 5.0); H.tick(lp, 9.0)
    assert lp.count.get("kill") == 2 and lp.count.get("kill_slime") == 2, lp.count       # two Gel lines 4 s apart: two slimes at least
    H.tick(lp, 10.0); assert lp.count.get("kill") == 2                          # the same events are never counted twice
    print("kills selftest ok: bound, not mine (far / no swing), coins widen high only, hook notes count.kill = low; hook %.2f ms a tick" % (
        sum(H.ms) / len(H.ms)))
    # a made-up kind in a temporary store, no code change: an item that drops 2-3 at every kill; 8 picked up -> 3..4 kills
    import tempfile
    d = dict(kinds={"Made Up Beast": dict(creatures=["Made Up Beast"], drops=[dict(item="Made Up Horn", min=2, max=3, chance=1.0, page="none: a test")])},
             coins=dict(items=[]))
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "drops.json")
        with open(p, "w", encoding="utf8") as f: json.dump(d, f)
        lp = L(); lp.doing = D(); H = kills.LoopKills(proc=False, store=p)
        lp.body._text_new = [dict(kind="pickup", item="Made Up Horn", count=5, t=1.0), dict(kind="pickup", item="Made_Up_Horn", count=3, t=1.2)]
        H.tick(lp, 1.0); H.tick(lp, 9.0); s = H.K.state()
    k = s["kinds"]["Made Up Beast"]
    assert (s["low"], s["high"], k["low"], k["high"]) == (3, 4, 3, 4) and s["kind"].get("Made Up Beast"), s
    assert lp.count.get("kill_made_up_beast") == 3 and lp.count.get("kill_made_up_beast_high") == 4, lp.count
    print("kills selftest ok: a made-up kind from a temporary store (2-3 always, 8 picked up) counted 3..4, count.kill_made_up_beast 3, _high 4")
    # best (count.kill_best): a bar alone, then its kill's Gel line 4 s later (claude_66 19:17): ONE kill; the bounds stay apart (1..3)
    K = kills.Kills(); K.feed(10.0, swing=sw); K.feed(11.0, bars=[bar(10.0)], swing=sw); K.feed(14.2, text=[dict(kind="pickup", item="Gel", count=2, t=14.2)], swing=sw)
    K.feed(20.0); s = K.state(); assert (s["low"], s["high"], s["best"]) == (1, 3, 1), s
    K.feed(30.0, bars=[bar(29.0)], swing=sw); K.feed(40.0); s = K.state(); assert s["best"] == 2, s      # a later bar alone: a second kill
    # across loops: the goal record keeps count.*, each new loop's hook adds only its own rise (19:19 live: 4.0 -> 7.0 was one episode
    # of that loop with 3 bars, not a carry-over)
    lp = L(); lp.doing = D(); lp.count = {"kill_high": 4, "kill_slime_high": 4, "kill_best": 3}; H = kills.LoopKills(proc=False)
    lp.body._text_new = []; H.K.feed(0.0, swing=sw); H.tick(lp, 1.0)
    H.K.feed(2.0, bars=[bar(1.5)], swing=sw); H.tick(lp, 2.1)
    assert lp.count["kill_slime_high"] == 5 and lp.count["kill_high"] == 5 and lp.count["kill_best"] == 4, lp.count
    print("kills selftest ok: best joins a late drop to its bar (1 kill, bounds 1..3); a new loop adds only its own rise (4 -> 5)")
    # the crop ring: crops kept in memory, written on a kill event and at the loop's end, under a folder named by the loop's start
    import tempfile, glob, numpy as np, time as _t
    with tempfile.TemporaryDirectory() as tmp:
        class Hk(kills.LoopKills): RING_DIR = tmp
        lp = L(); lp.doing = D(); H = Hk(proc=False); lp.body._text_new = []
        lp.body.a = np.zeros((1080, 1920, 3), np.uint8); lp.body.a[500:540, 900:1000] = 200
        ring_ms = []
        for i in range(12):
            H.tick(lp, 100.0 + .31 * i)
        t0 = _t.perf_counter()
        H2 = Hk(proc=False)
        for i in range(200): H2._ring_add(np.zeros((192, 512, 3), np.uint8), 200.0 + .3 * i)
        ring_ms = (_t.perf_counter() - t0) * 1000 / 200
        assert len(H2.ring) == 67, len(H2.ring)                      # 20 s at .3 s
        H.close(wait=True)
        fs = sorted(glob.glob(os.path.join(tmp, "*", "*.jpg"))); meta = json.load(open(glob.glob(os.path.join(tmp, "*", "meta.json"))[0]))
        assert len(fs) == 12 and len(meta["frames"]) == 12 and meta["t0"] == 100.0 and os.path.basename(fs[-1]) == "00034.jpg", (fs[-3:], meta)
        import replay
        assert len(list(replay.frames(os.path.dirname(fs[0]), 0, 1e9, .3))) == 12
    print("kills selftest ok: ring: 12 crops written at the loop's end, replay.frames reads them; keeping a crop %.3f ms" % ring_ms)


if __name__ == "__main__":
    a = sys.argv[1:] or ["selftest"]
    if a[0] == "harvest": harvest(a[1])
    elif a[0] == "score": score(a[1])
    else: selftest()
