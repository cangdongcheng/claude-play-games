"""How long each part of one look of player.py takes:  prof.py"""
import sys, time; sys.argv = ["player.py", "dry"]
import player as pl, little_hands as l
q = pl.Player(); n = 40; tm = {}


def clock(name, f, *x):
    b = time.perf_counter(); f(*x); tm[name] = tm.get(name, 0) + time.perf_counter() - b


for _ in range(n):
    clock("screen", q.s.look); clock("red", l.red); clock("feel", q.feel.look, q.s); clock("air", l.air)
    clock("track", q.eyes.look, q.s, q.feel); clock("bars", pl.health_bars, q.s)
    clock("judge", pl.judge, q.feel, q.eyes.tracks, 1, -99, 99, True, False, time.time())
print({k: round(v / n * 1000, 1) for k, v in tm.items()}, "ms each")
