"""Marks for sunclock.py on films, against the truth labelled by eye (terraria/knowledge/sunclock/truth.json).

    sunclock_test.py selftest        no films: the mapping and the Clock's rules
    sunclock_test.py score PART      PART = tuned | held. Decodes key frames only (one every >= 4 s) inside each labelled
                                     stretch, one film at a time, and prints the marks. Held-out films: run ONCE.
    sunclock_test.py sky PART        PART = tuned | held: the sky's light (sky_read, Clock.sb) against game time from
                                     terraria/knowledge/sunclock/sky_truth.json. Held-out: run ONCE.
    sunclock_test.py quiz            the 22 Dec quiz (claude_67): what the clock would have said at each look, and when it first
                                     knew night was less than two minutes away.

What is scored (truth = the moments labelled by eye):
    sunset: on day pictures before an eye-labelled sunset (the sun's glow leaving the right edge), the seconds to that sunset:
        read()'s dusk_in minus the 31 game s from glow-out to 7:30 PM (derived, not seen) against film seconds to the label.
        "blind": speed unknown (1.0); "clock": a Clock fed the stretch in order, measuring the speed from the sun itself.
    night/day: every answered picture inside a day or night stretch.
    hidden: underground and hidden-sky pictures: the share answered None.
    ms: time of read() per picture.
"""
import os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sunclock as S

FILMS = "E:/Claude Play Games/videos"
TRUTH = os.path.join(HERE, "..", "knowledge", "sunclock", "truth.json")
OUT_TO_DUSK = (S.MID + S.SPAN_SUN / 2 - S.X_OUT) / S.SPAN_SUN * S.DAY      # game s from glow-out to 7:30 PM


def frames(film, t0, t1, step=4.0):
    """(t, picture) of key frames in [t0, t1], at least `step` s apart (seek, then key frames only)."""
    import av
    c = av.open(os.path.join(FILMS, film + ".mkv")); s = c.streams.video[0]
    s.codec_context.skip_frame = "NONKEY"
    c.seek(int(max(0, t0 - 1) / s.time_base), stream=s, backward=True)
    last = -1e9
    try:
        for f in c.decode(s):
            t = float(f.time)
            if t > t1: break
            if t < t0 or t - last < step: continue
            last = t; yield t, f.to_ndarray(format="rgb24")[:, :1280]
    finally:
        c.close()


def score(part, say=print):
    T = json.load(open(TRUTH, encoding="utf8"))
    rows = [s for s in T["stretches"] if s["part"] == part]
    ms = []; sun_b = []; sun_c = []; dn = [0, 0]; hid = [0, 0]; seen = [0, 0]; worst = []; wrong = []
    for st in rows:
        film, kind = st["film"], st["kind"]; clock = S.Clock(); prev = None; n_here = 0
        for t, a in frames(film, st["t0"], st["t1"]):
            t0 = time.perf_counter(); r = S.read(a); ms.append((time.perf_counter() - t0) * 1000)
            if prev is not None: clock.tick(t - prev)
            prev = t; clock.look(a, t); n_here += 1
            if kind in ("underground", "hidden"):
                hid[1] += 1; hid[0] += r["tod"] is None
                if r["tod"] is not None: wrong.append((film, round(t, 1), kind, r["why"]))
                continue
            seen[1] += 1; seen[0] += r["tod"] is not None
            if r["tod"] is None: continue
            dn[1] += 1; ok = r["night"] == (kind == "night"); dn[0] += ok
            if not ok: wrong.append((film, round(t, 1), kind, r["why"]))
            if st.get("out") and r["body"] == "sun":
                truth = st["out"] - t
                b = r["dusk_in"] - OUT_TO_DUSK; sun_b.append(b - truth)
                c = clock.now(); sp = c["speed"] or 1.0
                cc = c["dusk_in"] - OUT_TO_DUSK / sp; sun_c.append(cc - truth)
                worst.append((abs(b - truth), film, round(t, 1), round(truth), round(b), round(cc), c["speed"] and round(c["speed"], 3)))
        say(f"  {film} {kind} {st['t0']}-{st['t1']}: {n_here} pictures")
    say(f"== {part}")
    for name, e in (("blind", sun_b), ("clock", sun_c)):
        if e:
            e = np.abs(e); say(f"sunset ({name}): {np.mean(e <= 45):.0%} within 45 s ({int((e <= 45).sum())}/{len(e)}), "
                                f"max {e.max():.0f} s, median {np.median(e):.0f} s")
    say(f"night/day right: {dn[0]}/{dn[1]}; underground/hidden None: {hid[0]}/{hid[1]}; "
        f"answered in day/night stretches: {seen[0]}/{seen[1]} ({seen[0] / max(1, seen[1]):.0%})")
    say(f"read(): mean {np.mean(ms):.2f} ms, p95 {np.percentile(ms, 95):.2f}, max {max(ms):.1f} ({len(ms)} pictures)")
    for w in sorted(worst, reverse=True)[:5]: say("  worst sunset (|err|, film, t, truth, blind, clock, speed):", w)
    for w in wrong[:10]: say("  wrong:", w)
    return dict(sun_b=sun_b, sun_c=sun_c, dn=dn, hid=hid, seen=seen, ms=ms, wrong=wrong)


SKY_TRUTH = os.path.join(HERE, "..", "knowledge", "sunclock", "sky_truth.json")


def _ups(film):
    p = os.path.join(FILMS, film + "_ups.jsonl")
    b = json.load(open(os.path.join(FILMS, film + ".json")))["begin"]
    R = [json.loads(l) for l in open(p)]; R = [r for r in R if "ups" in r]
    t = np.array([r["t"] - b for r in R]); u = np.array([(r["ups"] or 0) / 60 for r in R])
    return t, np.concatenate([[0], np.cumsum(u[1:] * np.diff(t))])


def gtime(st, t, cache={}):
    """(game seconds since 4:30 AM, local speed) at film second t of a labelled stretch."""
    ta, ga = st["anchor"]
    if st["speed"] == "ups":
        if st["film"] not in cache: cache[st["film"]] = _ups(st["film"])
        T, G = cache[st["film"]]
        g = ga + np.interp(t, T, G) - np.interp(ta, T, G); sp = (np.interp(t + 10, T, G) - np.interp(t - 10, T, G)) / 20
    else:
        g = ga + (t - ta) * st["speed"]; sp = st["speed"]
    return float(g % 1440), float(max(sp, .5))


def sky_score(part, say=print):
    """Marks of the sky's bound. 'unsafe': a least time to dusk larger than the truth (beyond the label error) - must be 0."""
    T = json.load(open(SKY_TRUTH, encoding="utf8"))
    rows = [s for s in T["stretches"] if s["part"] == part]
    m = dict(n=0, answered=0, lo_unsafe=[], hi_over=[], hi_n=0, night_wrong=[], day_wrong=[], under=[0, 0], clock_unsafe=[],
             clock_n=0, ms=[], kinds={}, width=[])
    for st in rows:
        clock = S.Clock(); clock.film = True; prev = None
        for t, a in frames(st["film"], st["t0"], st["t1"]):
            t0 = time.perf_counter(); k = S.sky_read(a, film=True); m["ms"].append((time.perf_counter() - t0) * 1000)
            if st.get("kind") in ("underground", "hidden"):
                m["under"][1] += 1; m["under"][0] += k["kind"] is not None; continue
            g, sp = gtime(st, t); ph = (g - 900 + 360) % 1440 - 360          # 0 = 7:30 PM, 540 = 4:30 AM
            night = 0 <= ph < 540; to_dusk = 0.0 if night else (-ph if ph < 0 else 1440 - ph)
            pm = st["pm"]; m["n"] += 1
            if prev is not None: clock.tick(t - prev)
            prev = t; clock.look(a, t); c = clock.now()
            if c["least_dusk"] is not None and c["sky"].startswith("sky"):
                m["clock_n"] += 1
                if c["least_dusk"] > to_dusk / sp + pm: m["clock_unsafe"].append((st["film"], round(t), round(ph), c["sky"], c["least_dusk"]))
            if k["kind"] is None: continue
            m["answered"] += 1; m["kinds"][k["kind"]] = m["kinds"].get(k["kind"], 0) + 1
            if k["lo"] > to_dusk + pm: m["lo_unsafe"].append((st["film"], round(t), round(ph), k["kind"], k["lo"], k["v"]))
            if k["kind"] == "twilight" and k["evening"] and not night and ph < 0:
                m["hi_n"] += 1; m["width"].append(k["hi"] - k["lo"])
                if to_dusk > k["hi"] + pm: m["hi_over"].append((round(to_dusk - k["hi"]), st["film"], round(t), round(ph), k["hi"], k["v"]))
            if k["night"] is True and not night and to_dusk > pm: m["night_wrong"].append((st["film"], round(t), round(ph), k["v"], k["rgb"]))
            if k["night"] is False and night and ph > pm and ph < 540 - pm: m["day_wrong"].append((st["film"], round(t), round(ph), k["v"]))
        say(f"  {st['film']} {st.get('kind', 'sky')} {st['t0']}-{st['t1']}")
    say(f"== sky {part}")
    say(f"answered {m['answered']}/{m['n']} pictures with sky time ({m['kinds']}); underground/hidden answered {m['under'][0]}/{m['under'][1]}")
    say(f"least time to dusk above the truth (unsafe): {len(m['lo_unsafe'])}; Clock carried: {len(m['clock_unsafe'])}/{m['clock_n']}")
    say(f"'night within at most' exceeded (night came later, the safe side): {len(m['hi_over'])}/{m['hi_n']}"
        + (f", worst (s over, film, t, phase, hi, v) {max(m['hi_over'])}" if m["hi_over"] else "")
        + (f"; least..most width median {np.median(m['width']):.0f} game s" if m["width"] else ""))
    say(f"night said by day (beyond the label error): {len(m['night_wrong'])}; day said at night: {len(m['day_wrong'])}")
    say(f"sky_read(): mean {np.mean(m['ms']):.2f} ms, p95 {np.percentile(m['ms'], 95):.2f} ({len(m['ms'])} pictures)")
    for k in ("lo_unsafe", "clock_unsafe", "night_wrong", "day_wrong"):
        for w in m[k][:4]: say(f"  {k}:", w)
    return m


def quiz(say=print):
    """The 22 Dec quiz: the clock on each look picture (live levels), then on the film's running frames in order."""
    T = json.load(open(SKY_TRUTH, encoding="utf8"))["quiz"]
    from PIL import Image
    for lk in T["looks"]:
        p = os.path.join(HERE, "runs", lk["png"])
        if not os.path.exists(p): say(f"  {lk['wall']}: no picture"); continue
        a = np.asarray(Image.open(p).convert("RGB")); r = S.read(a); k = S.sky_read(a)
        say(f"  {lk['wall']} (truth: dusk in {lk['to_dusk']} +- {T['pm']} game s): sun/moon: {r['why']}; sky: {k['why']}; "
            f"least {k['lo']}, most {k['hi'] if k['evening'] else None}, night {k['night']}")
    import av
    c = av.open(os.path.join(FILMS, T["film"] + ".mkv")); s = c.streams.video[0]
    clock = S.Clock(); clock.film = True; prev = None; last = None; run = 0.0; first = None; t_dusk = None; out = []
    ref = T["looks"][-2]                                                  # 21:26:33, inside the film's running frames
    try:
        for f in c.decode(s):
            t = float(f.time)
            if t < 53: continue                                            # before: the title screen (its sky reads 'day')
            if t > 300: break
            a = f.to_ndarray(format="rgb24")[:, :1280]; th = a[::16, ::16].astype(np.int16)
            if last is not None:
                gap = t - last[0]; d = float(np.abs(th - last[1]).mean())
                if gap < .5 and d >= .005: clock.tick(gap); run += gap
            last = (t, th)
            if prev is None or run - prev >= 2.0:
                prev = run; clock.look(a, run); n = clock.now(); out.append((t, run, n))
                if first is None and n.get("most_dusk") is not None and n["most_dusk"] <= 120: first = (t, run, n["most_dusk"])
    finally:
        c.close()
    # truth on the running clock: ref look's film_t is ref['to_dusk'] game s before dusk (speed .95)
    rref = next(r for t, r, n in out if t >= ref["film_t"]); dusk_run = rref + ref["to_dusk"] / .95
    for t, r, n in out[::4]:
        say(f"  film {t:6.1f} running {r:5.1f} truth dusk in {dusk_run - r:5.0f} s: {n['sky']}, least {n['least_dusk']}, most {n.get('most_dusk')}, night {n['night']}")
    if first: say(f"first 'night within at most 2 minutes': film {first[0]:.1f} (truth: {dusk_run - first[1]:.0f} running s before dusk), said {first[2]} s")
    else: say("never 'night within at most 2 minutes' on the film")
    return out


def selftest():
    r = S.from_x("sun", 160.0, 1.0); assert abs(r["tod"] - 12) < .01 and abs(r["dusk_in"] - 450) < .1, r
    r = S.from_x("sun", S.X_OUT, 1.0); assert 25 < r["dusk_in"] < 36, r
    r = S.from_x("moon", 160.0, 1.0); assert abs(r["tod"] - 0) < .01 and abs(r["dawn_in"] - 270) < .1 and r["night"], r
    r = S.from_x("sun", 160.0); assert r["err"] > 45, r                          # unknown speed widens err
    assert S.read(np.zeros((720, 1280, 3), np.uint8))["tod"] is None               # black: no sky
    # a drawn sun on a blue sky at x 160 of 320 -> noon
    a = np.zeros((720, 1280, 3), np.uint8); a[:] = (100, 140, 240)
    yy, xx = np.mgrid[:720, :1280]; d = np.hypot(yy - 60, xx - 640)
    a[d < 40] = (210, 210, 220); a[d < 18] = (255, 243, 200)
    r = S.read(a); assert r["body"] == "sun" and abs(r["tod"] - 12) < .1, r
    # Clock: carried, then a jump is reported and not taken, a second agreeing reading is taken
    c = S.Clock(speed=1.0); c.look(a, 0); c.tick(100); n = c.now()
    assert n["sky"] == "carried" and abs(n["dusk_in"] - 350) < 1, n
    c.look(a, 100); assert c.jumped and abs(c.now()["dusk_in"] - 350) < 1, c.now()
    c.look(a, 100); assert abs(c.now()["dusk_in"] - 450) < 1 and c.now()["sky"] == "seen", c.now()
    # the sky's light: synthetic skies in live levels (sky_read; constants from SKY_NOTES)
    def sky(rgb):
        a = np.zeros((1080, 1920, 3), np.uint8); a[:] = rgb; return S.sky_read(a)
    k = sky((80, 105, 255)); assert k["kind"] == "day" and k["lo"] >= 150 and k["night"] is False, k
    k = sky((95, 70, 120)); assert k["kind"] == "twilight" and k["evening"] and k["lo"] == 0 and k["hi"] <= 200, k        # pink-purple evening
    k = sky((50, 62, 110)); assert k["kind"] == "twilight" and not k["evening"], k                                          # bluish: morning or evening
    k = sky((16, 18, 32)); assert k["kind"] == "night" and k["night"] is True and k["lo"] == 0, k
    assert sky((0, 0, 0))["kind"] is None and sky((26, 18, 25))["kind"] is None, "black or rain-dark grey-red: no reading"
    assert sky((120, 80, 40))["kind"] is None, "brown cave wall: not a sky colour"
    # Clock: no body, a twilight bound is carried (least falls with running time), a body seen later takes over
    a = np.zeros((1080, 1920, 3), np.uint8); a[:] = (95, 70, 120)
    c = S.Clock(); c.look(a, 0); n = c.now(); assert n["sky"] == "sky twilight" and n["least_dusk"] == 0 and n["most_dusk"] is not None, n
    hi0 = n["most_dusk"]; c.tick(30); n = c.now(); assert abs(n["most_dusk"] - (hi0 - 30)) < .2, n
    c.tick(hi0); n = c.now(); assert n["night"] is True and n["least_dusk"] == 0, n                                      # the evening bound ran out
    b = np.zeros((1080, 1920, 3), np.uint8); b[:] = (80, 105, 255)
    c = S.Clock(); c.look(b, 0); assert c.now()["least_dusk"] == 200, c.now(); c.tick(50); assert c.now()["least_dusk"] == 150, c.now()
    c.look(a, 50); assert c.now()["least_dusk"] == 0, "the newest sky reading gives the least time (a carried day bound may be wrong)"
    d = np.zeros((720, 1280, 3), np.uint8); d[:] = (100, 140, 240)
    yy, xx = np.mgrid[:720, :1280]; r = np.hypot(yy - 60, xx - 640); d[r < 40] = (210, 210, 220); d[r < 18] = (255, 243, 200)
    c.look(d, 60); assert c.now()["sky"] == "seen" and abs(c.now()["least_dusk"] - (450 - c.now()["err"])) < 1, c.now()
    print("selftest ok")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "score": score(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "sky": sky_score(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "quiz": quiz()
    else: selftest()
