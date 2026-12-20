"""play_test.py    the whole chain without the game: order -> body -> skills -> Game(film) -> keys on paper; and the same order in the practice world"""
import sys, time
import play, game, exam
from play import *
from body import Book
o = dict(n=order()["n"], goal="hearts", seconds=40, want=1, below=None)
for film, at in (("08", 300), ("10", 1800)):
    g = game.Game(source=game.Film(f"E:/Claude Play Games/videos/little_claude_{film}.mkv", at)); b = play.run(o, g, "film", print); g.close(); last = {}
    for t, what, on in g.keys.log: last[what] = on
    print("ok" if not any(v for k, v in last.items() if k != "wheel") else "BAD", "all keys up at the end;", len(g.keys.log), "key changes on paper,", sorted({str(k) for _, k, _ in g.keys.log}))
if os.path.exists(DELAY): raise SystemExit("delay.json is there: the rest of this test would overwrite it")
for goal, seed in (("drill", 1), ("drill", 2), ("hearts", 1), ("delay", 2), ("delay", 3), ("delay", 7)):
    w, _ = exam.world(seed, "made", 0.0 if goal == "delay" else 2.0); o = dict(n=order()["n"], goal=goal, seconds=120, want=1, tries=8); play.run(o, exam.Practice(w), "practice", print)
    if goal == "delay": print("   true delay", round(w.n["late"] + w.n["keys"], 3), "+ up to one tick"); os.path.exists(DELAY) and os.remove(DELAY)
