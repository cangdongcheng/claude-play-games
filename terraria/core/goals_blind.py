"""core/goals_blind.py   A blind test of the rule in goals.py against the player's recorded decisions.

    goals_blind.py make        write runs/goals_blind.json: id, run, minute, situation, options only (no `chose`, no `reason`),
                               for the decisions with 2 or more options; prints only counts
    goals_blind.py report      score per set with and without leaky ids, and the TELLS/RARE sensitivity
    goals_blind.py selftest    asserts that goals.could_help gives sensible rows from goals_table.json

Why: the features of each option must be estimated BEFORE the player's choice is known (goals.py: "the mind states the features
of each option BEFORE it knows the outcome"). The estimates were committed (goals_features.json) before the answers were opened.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = ("id", "run", "minute", "situation", "options")


def make():
    src = json.load(open(os.path.join(HERE, "player_decisions.json"), encoding="utf-8"))
    D = src["decisions"] if isinstance(src, dict) else src
    out = [{k: d.get(k) for k in KEEP} for d in D if isinstance(d.get("options"), list) and len(d["options"]) >= 2]
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    p = os.path.join(HERE, "runs", "goals_blind.json")
    json.dump({"decisions": out}, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"{len(D)} decisions, {len(out)} with 2+ options -> {p}")


def _hits(D, goals, skip_leaky=False):
    tot = {}
    for d in D:
        if not d.get("chose") or (skip_leaky and d.get("leaky")): continue
        a = tot.setdefault(d["set"], [0, 0]); a[0] += goals.choose(d["options"])[0] == d["chose"]; a[1] += 1
    return {k: f"{a[0]}/{a[1]}" for k, a in sorted(tot.items())}


def report(path=os.path.join(HERE, "goals_scored.json")):
    """Per set with and without the leaky ids, then the sensitivity of the score to TELLS and RARE (goals.py is not edited)."""
    sys.path.insert(0, HERE)
    import goals
    D = json.load(open(path, encoding="utf-8"))["decisions"]
    print("all:", _hits(D, goals), "  without leaky:", _hits(D, goals, True))
    t0, r0 = goals.TELLS, goals.RARE
    for t in (0, .15, .3, .6):
        print(f"TELLS={t}:", _hits(D, goals), " without leaky:", _hits(D, goals, True)) if not setattr(goals, "TELLS", t) else None
    goals.TELLS = t0
    for r in (0, .25, .5, 1):
        print(f"RARE={r}:", _hits(D, goals), " without leaky:", _hits(D, goals, True)) if not setattr(goals, "RARE", r) else None
    goals.RARE = r0


def selftest():
    sys.path.insert(0, HERE)
    import goals
    T = json.load(open(os.path.join(HERE, "goals_table.json"), encoding="utf-8"))
    # 1. in a cavern, digging ore: a Mining Potion (from pots there) is offered, and something carried comes first
    r = goals.could_help("dig ore", {"Bomb"}, "cavern", T)
    names = [x["item"] for x in r]
    assert names and names[0] == "Bomb" and r[0]["have"] and "Mining Potion" in names, r
    assert all(0 < x["saves"] < 1 and 0 < x["chance"] <= 1 for x in r), r
    # 2. finding ore with nothing carried: Spelunker Potion comes from cavern pots, never from underground pots (wiki Pots)
    r = goals.could_help("find ore", set(), "cavern", T)
    assert any(x["item"] == "Spelunker Potion" and not x["have"] for x in r), r
    assert not any(x["item"] == "Spelunker Potion" for x in goals.could_help("find ore", set(), "pots (underground)", T))
    # going down in the underground: pots give Rope and Bombs, both offered with a high chance
    r = {x["item"]: x for x in goals.could_help("go down", set(), "underground", T)}
    assert {"Rope", "Bomb"} <= set(r) and r["Rope"]["chance"] > .5, r
    # 3. the Eye fight: carried Life Crystals help; nothing helps a task the table does not know
    r = goals.could_help("fight the Eye", {"Life Crystal"}, "surface forest", T)
    assert r and r[0]["item"] == "Life Crystal" and r[0]["have"], r
    assert goals.could_help("fly to the moon", set(), "cavern", T) == []
    # every item and place in the table has a source line
    for k in list(T["helps"]) + list(T["sources"]):
        assert k in T["src"], f"no src for {k}"
    print("goals_blind selftest: ALL OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "make": make()
    elif len(sys.argv) > 1 and sys.argv[1] == "selftest": selftest()
    elif len(sys.argv) > 1 and sys.argv[1] == "report": report(*sys.argv[2:3])
    else: print(__doc__)
