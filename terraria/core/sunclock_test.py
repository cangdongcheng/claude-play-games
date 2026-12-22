"""Marks for sunclock.py on films, against the truth labelled by eye (terraria/knowledge/sunclock/truth.json).

    sunclock_test.py selftest        no films: the mapping and the Clock's rules
    sunclock_test.py score PART      PART = tuned | held. Decodes key frames only (one every >= 4 s) inside each labelled
                                     stretch, one film at a time, and prints the marks. Held-out films: run ONCE.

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
    print("selftest ok")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "score": score(sys.argv[2])
    else: selftest()
