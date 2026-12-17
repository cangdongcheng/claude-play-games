"""reaction.py    how long does one decision of the body take? (practice world, heart hunt; computing only, without eyes and keys)"""
import time, types, numpy as np
import exam, skills
from body import Body, Book
T = []
for seed in range(900, 906):
    w, _ = exam.world(seed, "made", 2.0); io = exam.Practice(w); b = Body(io, Book(None, "practice"), lambda *a: None); g = skills.hearts(b, 60, 1); b.begun = False; inner = [0.0]
    sense, act = io.sense, io.act
    def timed(f):
        def h(*a):
            t = time.perf_counter(); r = f(*a); inner[0] += time.perf_counter() - t; return r
        return h
    io.sense, io.act = timed(sense), timed(act)
    while True:
        inner[0] = 0; t = time.perf_counter(); go = b.tick(g); T.append(time.perf_counter() - t - inner[0])
        if not go: break
        io.wait(.04)
T = np.array(T) * 1000; print(f"{len(T)} decisions: median {np.median(T):.2f} ms, 95 of 100 under {np.percentile(T, 95):.1f} ms, 99 under {np.percentile(T, 99):.1f} ms, worst {T.max():.0f} ms; over 40 ms: {(T > 40).mean():.2%}")
