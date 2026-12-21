"""core/things.py   New things: what is it, and how can I use it?   Offline; sends nothing.

Why (the player, 21 Dec): "i think curiosity to ask 'what is it? and how can i use it' is important, because terraria has tons of
content and interesting things." Their example: an egg near the lava they had never seen, dug up, a mount, tried, calibrated, and then
ridden through the goblin army and the Eye. What I had: a new thing only raised fear (core/fear.py, novelty), and the value rule
(core/goals.py) knew "rare" and "tells me something" but not "I do not know what this is". On 21 Dec I dug round cacti, palms and sand
for half an hour, took red numbers over my head for nothing, and asked about none of them; the player's mount stayed unnamed in my
notes for a day after they said "maybe you can search up on the wiki".

The ledger (terraria/knowledge/things.jsonl) holds one line per change; the last line of a name is its state:

    seen    I met it and do not know what it is or what it is for          -> an OPEN question, shown at every look
    known   what it is and how I could use it, with the source             -> open until tried, if a use is named
    tried   I used it once on purpose, and what came of it
    in use  it is part of how I play (its numbers measured at the body's level first: docs/integration_2026-12-21.md)
    dropped looked at and left, with the reason

    things.py seen NAME --where "..."                  things.py known NAME --what "..." --use "..." --source "..."
    things.py tried NAME --result "..."                things.py use NAME | drop NAME --why "..."
    things.py open                                     what is still a question, oldest first
    things.py selftest

The noticing itself is the mind's: I name what I see in a picture. What the code does is keep the question in front of me until it
is answered, and let it count when I choose (goals.py: an option on a thing not in the ledger is `new`).
"""
import os, sys, json, time, argparse

LEDGER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "knowledge", "things.jsonl")
STATES = ("seen", "known", "tried", "in use", "dropped")


def read(path=LEDGER):
    """-> {name: the merged record}, in order of first sight. Later lines add to and overwrite earlier ones."""
    out = {}
    try:
        for line in open(path, encoding="utf-8"):
            try: r = json.loads(line)
            except ValueError: continue
            k = r["name"].lower(); out[k] = dict(out.get(k, {"first": r.get("t")}), **r)
    except OSError: pass
    return out


def note(name, state, path=LEDGER, **kw):
    assert state in STATES, state
    r = dict(t=time.strftime("%Y-%m-%d %H:%M"), name=name, state=state, **{k: v for k, v in kw.items() if v})
    with open(path, "a", encoding="utf-8") as f: f.write(json.dumps(r) + "\n")
    return r


def is_new(name, path=LEDGER): return name.lower() not in read(path)


def open_questions(path=LEDGER):
    """[(name, question)]: seen and not known -> what is it; known with a use and not tried -> try it."""
    out = []
    for r in read(path).values():
        if r["state"] == "seen": out.append((r["name"], f"what is it, and how can I use it? (seen {r.get('first', '')[:10]}: {r.get('where', 'no place noted')})"))
        elif r["state"] == "known" and r.get("use"): out.append((r["name"], f"not tried yet: {r['use']}"))
    return out


def say_open(say=print, path=LEDGER, most=6):
    q = open_questions(path)
    if q: say(f"new things, {len(q)} open (things.py):")
    for name, what in q[:most]: say(f"    {name}: {what}")
    return len(q)


def selftest():
    import tempfile
    p = os.path.join(tempfile.mkdtemp(), "t.jsonl")
    assert is_new("Huge Dragon Egg", p) and open_questions(p) == []
    note("Huge Dragon Egg", "seen", p, where="beside a glowing crystal near the lava"); assert not is_new("huge dragon egg", p)
    q = open_questions(p); assert len(q) == 1 and "what is it" in q[0][1], q                       # seen: the question is open
    note("Huge Dragon Egg", "known", p, what="holds a mount", use="ride it in the boss fight", source="wiki"); q = open_questions(p)
    assert len(q) == 1 and "not tried yet" in q[0][1] and read(p)["huge dragon egg"]["where"], q    # known with a use: still open, the place kept
    note("Huge Dragon Egg", "tried", p, result="33 mph; the dash hits"); assert open_questions(p) == []   # tried: closed
    note("Sand Block", "known", p, what="falls", source="film"); assert open_questions(p) == []    # known with no use named: nothing to try
    note("blue thing", "seen", p); note("blue thing", "dropped", p, why="a bird, no use"); assert open_questions(p) == []
    out = []; note("Cactus", "seen", p, where="the sand hill"); assert say_open(out.append, p) == 1 and "Cactus" in out[1], out
    print("things selftest: ALL OK")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "selftest": return selftest()
    if len(sys.argv) > 1 and sys.argv[1] == "open": return say_open() or print("no open question")
    a = argparse.ArgumentParser(); a.add_argument("cmd", choices=["seen", "known", "tried", "use", "drop"]); a.add_argument("name")
    for f in ("where", "what", "use", "source", "result", "why"): a.add_argument("--" + f)
    o = a.parse_args(); st = {"use": "in use", "drop": "dropped"}.get(o.cmd, o.cmd)
    print(note(o.name, st, where=o.where, what=o.what, use=o.use, source=o.source, result=o.result, why=o.why)); say_open()


if __name__ == "__main__":
    main()
