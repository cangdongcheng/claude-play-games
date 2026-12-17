"""The score must not be fooled, above all not by me.   reward_test.py"""
import contextlib, io, os, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import reward
from reward import Reward
reward.HERE = tempfile.mkdtemp(); put = lambda n, s, how="a": open(os.path.join(reward.HERE, n), how, encoding="utf8").write(s)

r = Reward(rows=[], save=False)
assert r.at(0, 100, 5) and not r.at(1, 101, 6) and not r.at(2, 100, 5) and r.at(3, -100, 5)                # old ground never pays again
assert r.event(5, "something died: loot") is None                                                          # kills are not progress
lake = "I know this place: mountain lake"
assert r.event(9, lake) is None                                                                            # no start at the bed, no trip
r.at(10, 0, 0); assert r.event(210, lake)[1:] == ("time", 0, "mountain lake 200") and r.event(211, lake) is None
r.at(300, 0, 0); assert r.event(495, lake) is None                                                         # 195 s: too little better
r.at(600, 0, 0); assert r.event(780, lake)[1:] == ("record", 10, "mountain lake 180")
r.at(900, 0, 0); assert r.event(901, "I know this place: my house: bed") is None and r.event(902, "home by mirror at 300")[2] == -5 and r.event(950, lake) is None
r.event(999, "done: home"); assert r.event(1000, "home by mirror at 1224") is None                         # on purpose
put("deaths.md", "| 1 | a |\n| 2-3 | b |\n"); assert [q[3] for q in r.diary(0)] == ["1", "2", "3"] and r.diary(0) == []
assert r.event(0, "I died; back")[3] == "4"; put("deaths.md", "| 4 | c |\n"); assert r.diary(0) == []      # written down later: counts once
assert [t for t, _ in reward.read_log("23:59:59 a\n00:00:01 b\n", 0)] == [86399, 86401]

# 17 December: easy points must not pay for ever, and the same mistake must not stay cheap
r = Reward(rows=[], save=False); assert sum(r.at(i, 1000 + 30 * i, 5)[2] for i in range(60)) == reward.SOFT and r.soft_left() == 0
assert r.give(0, "first", "x")[2] == 0 and r.give(0, "heart", "a")[2] == 40 and r.soft_left() == reward.SOFT and r.at(99, 9000, 5)[2] == 1
reward.keep([dict(kind="heart", need=2, goal="h"), dict(kind="boss", need=1, goal="b")], "plan.json")
assert reward.goal(r.rows)[1] == 1; r.give(0, "heart", "b"); assert reward.goal(r.rows)[0]["kind"] == "boss"; r.give(0, "boss", "eye"); assert reward.goal(r.rows) is None
with contextlib.redirect_stdout(io.StringIO()) as said:
    assert reward.why(r, 0, 1, "fall", "a hole = a lid") is None and reward.why(r, 0, 2, "fall")[2] == -5 and reward.why(r, 0, 2, "fall") is None
    q = reward.bets("lessons.json"); q[0]["tried"] = True; reward.keep(q, "lessons.json"); assert reward.why(r, 0, 3, "fall")[2] == -10
    reward.why(r, 0, 2, "tired", "late = sleep"); assert reward.why(r, 0, 3, "tired") is None and reward.WORTH["death"] - 20 >= -reward.WORTH["heart"]      # one price per death; a heart is worth the risk
assert "did NOT work" in said.getvalue() and reward.bets("lessons.json")[0]["tried"] is False
os.remove(os.path.join(reward.HERE, "plan.json"))

# the watcher beside a small false game; one claim arrives from outside at the same time
reward.BORED = .1; Reward().diary(time.time()); out = io.StringIO()
with contextlib.redirect_stdout(out):
    w = threading.Thread(target=reward.watch, args=(.32,)); w.start(); time.sleep(1); stamp = time.strftime("%H:%M:%S")
    put("trail.txt", f"{time.time():.0f} -500 -60 1224\n{time.time():.0f} -540 -60 1224\n"); put("player.log", f"{stamp} home by mirror at 285\n"); time.sleep(3)
    put("rewards.txt", f"{time.time():.0f}|first|15|sea\n"); put("trail.txt", f"{time.time():.0f} -500 -61 1224\n"); w.join()
text = out.getvalue(); print(text)
assert text.count("new ground") == 1 and "+2 new ground" in text and "-5 flight" in text and text.count("+15 first: sea") == 1 and text.count("BORED") == 2, text
assert len(reward.ledger()) == 4 + 2 + 1 + 1 and "Score today: -68" in open(os.path.join(reward.HERE, "score.now"), encoding="utf8").read()
assert round(reward.surprise(dict(p=.9, came=False)), 1) == 3.3 and reward.surprise(dict(p=.5, came=True)) == 1
print("all good")
