"""core/kills_test.py   The kill counter (kills.py) against kills labelled by eye (terraria/knowledge/kills/truth.json).

    kills_test.py harvest tune|held|dense    the witnesses on each segment's film (3 pictures a second, the loop's crop round my
                                             body; gametext + marks in this process; my swing from the film's key log) ->
                                             terraria/knowledge/kills/witness_<id>.json (slow: ~0.2 s a picture)
    kills_test.py score tune|held|dense      kills.Kills on the saved witnesses: the marks table
    kills_test.py ceiling                    every labelled window through kills.Kills: count.kill_ceiling against the eye, each kill in a row
    kills_test.py exact [ORDERS]             the exact stop (kills.py exact N) with a perfect auditor, over the windows end to end
    kills_test.py births [--sample A|B]      the pickup texts' births (gametext.Events) against those labelled by eye on my live crops
                                             (births_labels.json). B was scored once on 24 Dec (a reader change that failed the marks and was taken out): no longer held out
    kills_test.py rows OUT SOURCE [T0 T1]    the live path (LoopKills, its ledger, the audit's sheet) on a film stretch or a crop folder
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
        for e in K.feed(r["t"], text=r["text"], bars=r["bars"], swing=r["swing"], read=r["t"]): evs.append(e)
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


SPLITS = ("tune", "cam", "held", "live_c66")


def half(rows, ph):
    """every second witness event gone (each mark of a creature_at is one): a worse sense"""
    i, out = ph, []
    for r in rows:
        q = dict(r, bars=[], text=[])
        for k in ("bars", "text"):
            for e in r[k]:
                if e["kind"] == "creature_at":
                    bb = []
                    for b in e["bars"]:
                        i += 1
                        if i % 2: bb.append(b)
                    if bb: q[k].append(dict(e, bars=bb))
                else:
                    i += 1
                    if i % 2: q[k].append(e)
        out.append(q)
    return out


def windows():
    return {s["id"]: (s, json.load(open(os.path.join(STORE, "witness_%s.json" % s["id"]), encoding="utf8"))["rows"]) for sp in SPLITS for s in segments(sp)}


def ceiling():
    """-> the windows where the ceiling ends under the eye's kills, or a kill lies in no row"""
    bad = 0; tot = [0, 0]; print("window      split     eye  ceiling (half, half)  behind for  kills in a row with signs / in a row")
    for i, (s, rows) in windows().items():
        ks = [k[0] for k in s["kills"]]; cs = []
        for v in (rows, half(rows, 0), half(rows, 1)):
            K = kills.Kills(); R = []; behind = 0
            for r in v:
                K.feed(r["t"], text=r["text"], bars=r["bars"], swing=r["swing"], read=r["t"]); R += K.take_rows()
                behind += K.state()["ceiling"] < sum(k <= r["t"] for k in ks)
            R += K.R.close(rows[-1]["t"] + .01); inn = [k for k in ks if any(x["a"] <= k <= x["b"] for x in R)]
            cs.append((K.state()["ceiling"], behind * EVERY, sum(any(x["n"] and x["a"] <= k <= x["b"] for x in R) for k in ks), len(inn), len(R), [k for k in ks if k not in inn]))
        c = cs[0]; ok = all(x[0] >= len(ks) and x[3] == len(ks) for x in cs); bad += not ok
        if s["split"] != "cam": tot[0] += len(ks); tot[1] += c[0]
        print("%-11s %-9s %2d   %3d (%d, %d)   %.1f s   %d / %d of %d   %d rows  ratio %s  %s" % (i, s["split"], len(ks), c[0], cs[1][0], cs[2][0], c[1], c[2], c[3], len(ks), c[4],
              "%.1f" % (c[0] / len(ks)) if ks else "-", "ok" if ok else "BAD %s" % [x[:4] + x[5:] for x in cs]))
    print("windows bad: %d; without the cam doubles: ceiling %d for %d kills = %.1f" % (bad, tot[1], tot[0], tot[1] / tot[0])); return bad


def shown(spans):
    """[(window, row)] -> those `audit` puts before my eye (kills.to_look); a loop is a window's rows since the last audit"""
    R = [dict(x, row=n, dir=i) for n, (i, x) in enumerate(spans)]; return [spans[r["row"]] for r in kills.to_look(R)[0]]


def exact_run(order, N, W, sure):
    """the windows one after the other, each a loop; at room <= 0 the audit (the rows it shows) and a new loop. -> (true kills at the end,
    audits, how, rows looked at)"""
    looked, missed = 0, False; room, audits, ks, spans = N, 0, [], []
    for i in order:
        s, rows = W[i]; kk = sorted(k[0] for k in s["kills"] if k[2] or not sure); R = kills.Rows(kills.Drops.load()); R.given = 0
        for r in rows:
            t = r["t"]; new = [[i, k, False] for k in kk if k <= t]; kk = kk[len(new):]; ks += new
            spans += [(i, x) for x in R.feed(t, r["text"], r["bars"], kills._ok_swing(r["swing"]), t)]
            if len(ks) > N: return len(ks), audits, "two in one picture" if len(new) > 1 else "a kill in no row shown" if missed else "late sign", looked
            if room - R.total <= 0:
                audits += 1; spans += [(i, x) for x in R.close(t)]; seen = shown(spans); looked += len(seen)
                for k in ks: k[2] = k[2] or any(w == k[0] and x["a"] <= k[1] <= x["b"] for w, x in seen)
                missed = missed or not all(k[2] for k in ks); room, spans = N - sum(k[2] for k in ks), []
                if room <= 0: return len(ks), audits, "stopped at N", looked
                used, end = R.used, R.end; R = kills.Rows(kills.Drops.load()); R.used, R.end = used, end
        room -= R.total; spans += [(i, x) for x in R.close(rows[-1]["t"] + .01)]
    return len(ks), audits, "film over", looked


def exact(n=200):
    import random, collections
    W = {i: v for i, v in windows().items() if v[0]["split"] != "cam"}; ids = list(W); rnd = random.Random(1)
    orders = [ids[k:] + ids[:k] for k in range(len(ids))] + [rnd.sample(ids, len(ids)) for _ in range(n)]
    for sense, V in (("all witnesses", W), ("every 2nd gone", {i: (s, half(r, 0)) for i, (s, r) in W.items()}), ("the other half gone", {i: (s, half(r, 1)) for i, (s, r) in W.items()})):
        for sure in (True, False):
            for N in (5, 10, 20):
                R = [exact_run(o, N, V, sure) for o in orders]; a = sorted(r[1] for r in R if r[2] == "stopped at N"); over = [r for r in R if r[0] > N]
                print("%-20s %-15s N %2d: %d orders, above N %d (most %d)  %s  audits mean %.1f median %d max %d" % (sense, "sure kills" if sure else "with unsure", N, len(R), len(over),
                      max(r[0] for r in R), dict(collections.Counter(r[2] for r in R)), sum(a) / max(1, len(a)), a[len(a) // 2] if a else 0, max(a or [0])), " rows looked at %.0f" % (sum(r[3] for r in R) / len(R)))


PLACES = 3                   # a reader birth matches a label at most this many crops from its first crop


def births(sample="A"):
    """every labelled folder of the sample through a fresh gametext.Events (crops in name order), its births against the eye's: same folder and
    item (coin texts are one item), within PLACES crops, one to one in time order. -> were the marks met? (hunt_findings_2026-12-24.json)"""
    import glob, numpy as np, gametext
    from PIL import Image
    with open(os.path.join(STORE, "births_labels.json"), encoding="utf8") as f: J = json.load(f)
    R = gametext.Reader(save_unknown=False); hit, miss, extra, net, ms, n = [], [], [], [], [], 0
    for d in sorted(k for k, v in J["folders"].items() if v["sample"] == sample):
        fs = sorted(glob.glob(os.path.join(kills.LoopKills.RING_DIR, d, "*.jpg"))); at = {os.path.basename(f): i for i, f in enumerate(fs)}; E = gametext.Events(R); got = {}
        assert len(fs) == J["folders"][d]["crops"], (d, len(fs))
        for i, f in enumerate(fs):
            for e in E.feed(np.asarray(Image.open(f).convert("RGB")), int(os.path.basename(f)[:5]) / 10):
                if e["kind"] == "pickup" and e.get("birth", (e["count"] or 0) > 0): got.setdefault("coin" if e["item"].endswith(" Coin") else e["item"], []).append((i, e.get("text")))
        want = {}
        for b in J["births"]:
            if b["folder"] == d: want.setdefault(b["item"].partition(":")[2] or b["item"], []).append((at[b["first_crop"]], b))
        for it in sorted(set(got) | set(want)):
            G, W = sorted(got.get(it, []), key=lambda x: x[0]), sorted(want.get(it, []), key=lambda x: x[0]); net.append((d, it, len(G) - len(W)))
            while G or W:
                if not W or G and G[0][0] < W[0][0] - PLACES: i, txt = G.pop(0); extra.append((d, os.path.basename(fs[i]), it, txt))
                elif not G or G[0][0] > W[0][0] + PLACES: miss.append((d, it, W.pop(0)[1]))
                else: hit.append((d, it, W.pop(0)[1], G.pop(0)))
        ms += E.ms; n += len(fs)
    for d, f, it, txt in extra: print("EXTRA %s %s %-12s read %r" % (d, f[:5], it, txt))
    for d, it, b in miss: print("MISS  %s %s %-12s eye %r%s%s" % (d, b["first_crop"][:5], it, b["text_by_eye"][:60], "" if b["rebirth"] == "no" else "  rebirth " + b["rebirth"], "" if b["clear"] == "clear" else "  FAINT"))
    def part(name, ok):
        h, m = sum(b["clear"] == "clear" and ok(it, b) for _, it, b, _ in hit), sum(b["clear"] == "clear" and ok(it, b) for _, it, b in miss)
        print("  %-22s %3d of %3d%s" % (name, h, h + m, "  %.1f %%" % (100 * h / (h + m)) if h + m else "")); return h, m
    print("SAMPLE %s: %d crops, %d reader births, %d labels; ms a feed mean %.1f worst %.0f\nclear births found:" % (sample, n, len(hit) + len(extra), len(hit) + len(miss), sum(ms) / len(ms), max(ms)))
    h, m = part("all", lambda it, b: True); is_ = lambda b: b["rebirth"] == "yes"
    for name, of in (("coin", lambda it: it == "coin"), ("Gel", lambda it: it == "Gel"), ("other items", lambda it: it not in ("coin", "Gel"))):
        for w, ok in (("", lambda b: True), (", new", lambda b: b["rebirth"] == "no"), (", rebirths", is_)): part(name + w, lambda it, b: of(it) and ok(b))
    part("new births", lambda it, b: b["rebirth"] == "no"); _, pairs = part("rebirths", lambda it, b: is_(b))
    print("net count error (reader - eye):", ", ".join("%s %s %+d" % x for x in net if x[2]) or "none", "| sum %+d" % sum(x[2] for x in net))
    recall, false = h / max(1, h + m), len(extra) / max(1, len(hit) + len(extra)); ok = (recall >= .9, false <= .05, pairs == 0)
    print("MARKS: recall %.1f %% (>= 90) %s | false %d of %d = %.1f %% (<= 5) %s | clear rebirths with no birth of their own %d (0) %s" % (100 * recall, "ok" if ok[0] else "NOT MET", len(extra),
          len(hit) + len(extra), 100 * false, "ok" if ok[1] else "NOT MET", pairs, "ok" if ok[2] else "NOT MET")); return all(ok)


def rows_of(out, source, t0=0.0, t1=1e9):
    """The live path on pictures kept: a stand-in loop whose body shows them, LoopKills with the marks reader in this process, the text
    reader on the same crops, a goal with an exact count in a folder of its own (OUT); then the audit's sheet. My swing: a film's key
    log; for a crop folder of the loop, that day's ticks (runs/<day>_*.ticks.jsonl), None (counts as in use) where they have none."""
    import numpy as np, goalrec, replay, gametext, doing
    os.makedirs(out, exist_ok=True); gp, st = os.path.join(out, "goal.json"), os.path.join(out, "status.txt")
    film = not os.path.isdir(source); wall = 0.0
    if not film: wall = json.load(open(os.path.join(source, "meta.json")))["t0"]
    if goalrec.load(gp) is None:
        goalrec.cli_goal(["set", "what=audit", "limit=none:asked", "measure=count.slain>=999", "predict=1/min"], gp, st, extra=False, say=lambda s: None)
        kills.main(["exact", "999"], gp, st, out)
    class Hk(kills.LoopKills): RING_DIR = out
    class B: pass
    class L:
        def __init__(s): s.body = B(); s.goal = goalrec.Tracker(gp, status=st); s.count = {}; s.doing = None; s.goal.seed(s)
        def note(s, k, n=1): s.goal.counted(k, n); s.count = dict(s.goal.G["count"])
        def _emit(s, what, **kw): pass
    lp = L(); H = Hk(proc=False); E = gametext.Events(reader=gametext.Reader(save_unknown=False)); F = doing.Film(source) if film else None
    tick, sw = [], {}
    if not film:
        import glob
        day = time.strftime("%Y%m%d", time.localtime(wall))
        for f in glob.glob(os.path.join(HERE, "runs", day + "_*.ticks.jsonl")):
            if abs(os.path.getmtime(f) - wall) > 1800: continue
            for l in open(f, encoding="utf8"):
                try: e = json.loads(l); sw[round(e["t"], 1)] = e["doing"]["sw"]
                except (ValueError, KeyError, TypeError): pass
    for t, a in replay.frames(source, t0, t1, .3):
        if film: lp.doing = F.at(t); lp.body.a = a; c = kills.crop_round_me(a)
        else:
            x = next((sw[k] for k in (round(wall + t + d / 10, 1) for d in (0, -1, 1, -2, 2)) if k in sw), None)
            lp.doing = type("D", (), {"swing": x and dict(active=x[0], reach=x[2])}); c = a; lp.body.a = np.zeros((1080, 1920, 3), np.uint8); lp.body.a[406:598, 704:1216] = a
        lp.body._text_new = E.feed(np.ascontiguousarray(c), wall + t); H.tick(lp, wall + t); tick.append(H.ms[-1])
    H.close(wait=True); lp.goal.flush(); return kills.main(["audit", os.path.join(out, "audit.jpg")], gp, st, out)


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
    selftest_exact()


def selftest_exact():
    """The exact count on the real loop (loop.Loop, its sheet and orders) with a stand-in body: it calls when the room is used up, a loop
    started again before the audit is stopped too, the verdicts give the room back, and slain = N ends the goal."""
    import tempfile, numpy as np, goalrec, loop
    sw = dict(active=True, reach=3.75); keep = kills.LoopKills.RING_DIR
    with tempfile.TemporaryDirectory() as tmp:
        kills.LoopKills.RING_DIR = tmp; gp, st = os.path.join(tmp, "goal.json"), os.path.join(tmp, "status.txt"); say = []
        try:
            goalrec.cli_goal(["set", "what=3 kills", "limit=none:asked", "measure=count.slain>=3", "predict=2/min"], gp, st, say=say.append, extra=False)
            f = os.path.join(tmp, "s.json"); json.dump(dict(hold="freeze", lines=[dict(when="count.kill_room<=0", do="call", why="the exact count: my eye first")]), open(f, "w"))
            goalrec.cli_goal(["sheet", f], gp, st, say=say.append, extra=False); assert kills.main(["exact", "3"], gp, st, tmp, say.append) == 0
            T = [1000.0]
            class B:
                def __init__(s): s.a = np.zeros((1080, 1920, 3), np.uint8); s.q = {}; s.frozen = 0
                def vitals(s): return dict(life=100.0, slain=False)
                def need(s, n): return []
                def freeze(s): s.frozen += 1
                def apply(s, c): pass
                def text_events(s): s._text_new = s.q.pop(round(T[0], 1), []); return s._text_new
            class M:                                         # a marks reader that sees nothing
                def feed(s, a, t): return []
            def kept(L):                                     # no sign of the ledger is missing from the goal's file
                if L.killc.ring_job is not None: L.killc.ring_job.join()
                G = goalrec.load(gp); r = sum(x["n"] for x in kills.ledger(G["id"], tmp)[0]); assert r <= G["count"].get("kill_ceiling", 0), (r, G["count"])
            def run(drops, secs=12.0, until=True, ending=None):
                b = B(); L = loop.Loop(b, mode="practice", clock=lambda: T[0]); goalrec.attach(L, goalrec.Tracker(gp, wall=lambda: T[0], status=st))
                if until: L.orders["until"] = ["count.kill_room<1"]
                L.killc = kills.LoopKills(proc=False); L.killc.M = M(); L.killc.K.R.used = T[0]; end = T[0] + secs
                b.q = {round(T[0] + d, 1): [dict(kind="pickup", item="Gel", count=n, t=T[0] + d)] for d, n in drops}
                while T[0] < end and not L.frozen:
                    L.killc.K.last_swing = L.killc.K.R.used = T[0]; L.tick(); T[0] = round(T[0] + .1, 1)
                (ending or (lambda L: None))(L); L._emit("loop ended"); kept(L); return L
            L = run([(1.0, 1), (4.0, 2), (8.0, 1)]); G = goalrec.load(gp)
            assert L.frozen and "count.kill_room" in L.alarm and G["count"]["kill_ceiling"] == 3 and G["count"]["kill_room"] == 0, (L.alarm, G["count"])
            L = run([]); assert L.frozen and L.last_tick - L.t_start < .2, (L.frozen, L.alarm)          # again without an audit: stopped at once
            assert kills.main(["audit"], gp, st, tmp, say.append) == 0 and os.path.exists(say[-3]), say[-3:]
            rows, _ = kills.ledger(goalrec.load(gp)["id"], tmp); assert [r["row"] for r in rows] == list(range(1, len(rows) + 1)) and sum(r["n"] for r in rows) == 3 and all(r["pics"] for r in rows if r["b"] - r["a"] > .5), rows
            s = [r["row"] for r in rows if r["n"]]
            assert kills.main(["judge", "99=kill"], gp, st, tmp, say.append) == 2 and kills.main(["judge", "%d=two" % s[0], "rest=no"], gp, st, tmp, say.append) == 0
            G = goalrec.load(gp); assert (G["count"]["slain"], G["count"]["kill_room"]) == (2, 1), G["count"]
            R = [dict(row=1, n=0, b=5, w=[]), dict(row=2, n=1, b=9, w=["mark lost"]), dict(row=3, n=1, b=12, w=["coins"]), dict(row=4, n=0, b=20, w=[])]
            assert [r["row"] for r in kills.to_look(R)[0]] == [3, 2, 4] and kills.to_look(R, {2: 0}) == ([R[2], R[3]], 1)      # lines first; quiet: only the loop's last
            # counts stay in memory between writes, and a verdict of another process in between loses none
            W = [5000.0]; g = goalrec.Tracker(gp, wall=lambda: W[0], status=st); m0 = goalrec.load(gp)["count"]["kill_ceiling"]; saves = []; keep_save = g._save
            g._save = lambda: (saves.append(W[0]), keep_save())
            for _ in range(30): g.counted("kill_ceiling", 1); W[0] += .1
            assert 3 <= len(saves) <= 4, saves
            G2 = goalrec.load(gp); G2["count"]["slain"] = 1.0; goalrec.save(G2, gp, st); g.flush(); G2 = goalrec.load(gp)["count"]
            assert (G2["kill_ceiling"], G2["slain"]) == (m0 + 30, 1.0), G2
            goalrec.save(G, gp, st)
            L = run([(3.0, 1)]); assert L.frozen and "kill_room" in L.alarm, L.alarm                       # the next possible kill calls again
            assert kills.main(["judge", "rest=no"], gp, st, tmp, say.append) == 0; L = run([], 3.0); assert not L.frozen, L.alarm
            L = run([(1.0, 1)]); r = kills.ledger(G["id"], tmp)[0]; s = [x["row"] for x in r if x["n"]][-1]
            kills.main(["judge", "%d=kill" % s, "rest=no"], gp, st, tmp, say.append); L = run([], 3.0)
            assert L.frozen and L.alarm == "goal ended" and goalrec.load(gp)["ended"].startswith("reached"), L.alarm
            # every ending of a loop keeps every count, with signs up to its last tick (24 Dec: 3 signs lost at a death, the room 3 too large)
            goalrec.cli_goal(["set", "what=99 kills", "limit=none:asked", "measure=count.slain>=99", "predict=2/min"], gp, st, say=say.append, extra=False)
            kills.main(["exact", "99"], gp, st, tmp, say.append); n = 0
            def dies(L): L.body.vitals = lambda: dict(life=0.0, slain=True); L.tick()
            for end in (None, lambda L: L.stop(), dies):
                for gap in (1, 2, 7):
                    L = run([(i / 10, 1) for i in range(3, 133, gap)], 13.3, False, end); n += L.killc.K.R.total; assert goalrec.load(gp)["count"]["kill_ceiling"] == n, (n, goalrec.load(gp)["count"])
        finally: kills.LoopKills.RING_DIR = keep
    print("kills selftest ok: exact count on the real loop: calls at room 0, stops a restart before the audit, a verdict gives the room back, slain = N ends the goal; no ending loses a sign")
    selftest_rehearsed()


def selftest_rehearsed():
    """A rehearsed step ends its loop as live does: the counts of its last second are in the goal's file, also when I die in it."""
    import tempfile, goalrec, rehearse as R
    q = lambda *a: None; keep = os.environ.get("REHEARSE_DIR")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["REHEARSE_DIR"] = tmp
        try:
            for dies in (False, True):
                S = R.new(0, "count", say=q, W=R.surface_world(0, "day", flat=True), goal='what=count limit=none:asked measure="count.Gel>=99" predict=2/min'); t0 = S["W"].t; n = [0]
                def stop(W, L):
                    L.note("Gel"); n[0] += 1
                    if W.t - t0 > 6 and L.goal.owed:
                        if dies: W.life = 0.0
                        return True
                R.step(["go way=east tiles=40"], first=[], say=q, S=S, think=0.0, stop=stop); G = goalrec.load(R.goal_path())
                assert n[0] and len(S["deaths"]) == dies and G["count"]["Gel"] == n[0], (dies, n, G["count"], S["last_res"])
        finally: os.environ.pop("REHEARSE_DIR") if keep is None else os.environ.update(REHEARSE_DIR=keep)
    print("kills selftest ok: a rehearsed step keeps the counts of its last second, alive or dead")


if __name__ == "__main__":
    a = sys.argv[1:] or ["selftest"]
    if a[0] == "harvest": harvest(a[1])
    elif a[0] == "score": score(a[1])
    elif a[0] == "ceiling": sys.exit(1 if ceiling() else 0)
    elif a[0] == "exact": exact(int(a[1]) if len(a) > 1 else 200)
    elif a[0] == "births": sys.exit(0 if births(a[a.index("--sample") + 1] if "--sample" in a else "A") else 1)
    elif a[0] == "rows": rows_of(a[1], a[2], *[float(x) for x in a[3:5]])
    else: selftest()
