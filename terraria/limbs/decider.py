"""The link between the body and the models that decide for it. Files in a folder: q_N.json goes up, a_N.json comes back.

    decider.py next FOLDER                      (an agent) wait for the first question
    decider.py next FOLDER N LETTER why...      answer question N and wait for the next one, in one command: one model step per decision
    decider.py test FOLDER QUICK BOSS           ask the questions of decider_test.json; the quick one answers, E goes up to the boss; times to FOLDER/times.json
"""
import json, os, sys, time

PATIENCE = 60                                            # a decider that is silent this long has failed; the body must not wait for it anyway


def put(path, data):
    with open(path + ".tmp", "w", encoding="utf8") as f:
        json.dump(data, f)
    os.replace(path + ".tmp", path)                       # nobody may read half a file


def next_one(folder, answer=None):
    os.makedirs(folder, exist_ok=True)
    if answer:
        put(os.path.join(folder, f"a_{answer[0]}.json"), {"pick": answer[1].strip(":,.").upper(), "why": " ".join(answer[2:])})
    put(os.path.join(folder, "ready.json"), time.time()); end = time.time() + 100
    while time.time() < end:
        for f in sorted(os.listdir(folder)):
            if f.startswith("q_") and f.endswith(".json") and not os.path.exists(os.path.join(folder, "a_" + f[2:])):
                print(f"question {f[2:-5]}: " + json.load(open(os.path.join(folder, f), encoding="utf8"))); return
        if os.path.exists(os.path.join(folder, "over")):
            print("over: stop"); return
        time.sleep(.02)
    print("nothing yet: run the same command again without an answer")


def ask(folder, n, text):
    """-> (answer or None, seconds)"""
    t = time.time(); put(os.path.join(folder, f"q_{n}.json"), text); back = os.path.join(folder, f"a_{n}.json")
    while time.time() - t < PATIENCE:
        try:
            return json.load(open(back, encoding="utf8")), time.time() - t
        except (OSError, ValueError):                     # not there yet, or Windows still holds it for a moment (that ended a whole test on 18 December)
            pass
        time.sleep(.01)
    put(back, {"pick": "-", "why": "too late"}); return None, time.time() - t


def test(folder, quick, boss):
    rows = []; where = [os.path.join(folder, q) for q in (quick, boss)]
    for f in where:
        os.makedirs(f, exist_ok=True)
        while not os.path.exists(os.path.join(f, "ready.json")):
            time.sleep(.1)
    time.sleep(3)
    for n, (text, hard) in enumerate(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "decider_test.json"), encoding="utf8"))):
        a, s = ask(where[0], f"{n:02d}", text); row = {"n": n, "hard": hard, "quick": a, "seconds": round(s, 2)}
        if a and a["pick"] == "E":
            b, s2 = ask(where[1], f"{quick}_{n:02d}", text + " (The quick decider passed this to you. E is not allowed.)"); row.update(boss=b, boss_seconds=round(s2, 2))
        rows.append(row); put(os.path.join(folder, f"times_{quick}.json"), rows); print(json.dumps(row), flush=True); time.sleep(2)
    open(os.path.join(where[0], "over"), "w").close()


if __name__ == "__main__":
    a = sys.argv[1:]
    next_one(a[1], a[2:]) if a[:1] == ["next"] and len(a) > 1 else test(*a[1:4]) if a[:1] == ["test"] and len(a) == 4 else print(__doc__)
