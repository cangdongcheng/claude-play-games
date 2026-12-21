"""core/goals.py   The top level: which goal next, by which way, and when to leave a way.

Why (the player's two runs to the Eye, 19 and 21 Dec 2026, and their words): the decisions were not laid out beforehand; they came
along the way, big or small, from what the game showed. Three things did the work in both runs:
  1. target states (what must be true before the fight), each reachable by a sure way (slow, known rate) and by a lucky way;
  2. a way is left when its rate falls too low ("just by looking at my kill rate"; the biggest cave a dead end and no bombs left
     -> ores), and a goal is kept while its route changes (the spider cave: dug round the fight);
  3. what I carry and what this place could give are combined for the task at hand, all the time ("maybe breaking some flasks
     will get me some mining potion").
So ONE rule for every size of choice:

    value of an option = (what it buys toward a target state x its chance + what it tells me + rare) / the minutes it costs,
    where a death is minutes too.

Safety is a cost inside the sum, never a goal ("a ship isn't built to stay in the harbour"). What is already here is cheap
because its travel is paid. A way I am on and whose seen rate is under SLOW of what I expected is worth that much less: the same
check, with the same constant, as the body's rate check (core/loop.py SLOW). The mind states the features of each option BEFORE
it knows the outcome; the features are predictions and are judged like any other (expected minutes against minutes spent).

    goals.py selftest          plain asserts on the rule
    goals.py score FEATURES    the rule on a file of options with features, against what the player chose (see `score`)

Not validated: the weights are mine (guess), tuned on nothing yet. `score` is a check against the player's choices, which is
verification of the rule's shape; only my own live play can validate it.
"""
import json, sys

SLOW = .5            # a way whose seen rate is under half the expected one is being left (loop.SLOW: one constant at every level)
TELLS = .3           # what a full answer to a question that changes my next choice is worth, beside 1.0 = a whole target state (guess)
RARE = .5            # only here / only now: a visitor, an event, a find (the player: "rare items and rare events first") (guess)
DEATH_NEAR = 1.2     # minutes one death costs with a known, lit way back (the player's third trip down: 72 s, 21 Dec)
DEATH_FAR = 5.0      # minutes one death costs elsewhere (guess: my own returns of 20 Dec were not measured)
BASE = .03           # what a minute is worth on the main way: about 5 target states in the player's 150 minutes (21 Dec run)
NEAR = .2            # options within 20 % of the best are a near tie: the sum does not decide, the tie rules below do

FEATURES = dict(
    buys="0..1: the share of one missing target state this would close (0 = toward no target)",
    chance="0..1: that it gives what it promises",
    minutes="expected minutes, travel included (travel is 0 when `here`)",
    deaths="expected number of deaths on the way",
    death_min="minutes one death costs there (DEATH_NEAR with a known lit way back, else DEATH_FAR)",
    tells="0..1: how much of an unknown that changes my NEXT choice it resolves (a cheap test: try the boss, walk away and count)",
    rare="True when it is only here or only now",
    rate="for a way already being worked: seen rate / expected rate; None for a way not yet tried",
    here="True when I am already at the place (information only: `minutes` must already leave the travel out)",
    main="True for skip / drop / leave it / carry on: not a thing done, a return to the main way; worth BASE (or `base`) a minute",
    new="True when the thing is not in my ledger (core/things.py): I do not know what it is or what it is for. Unless `tells` says otherwise it counts as a full question answered",
    unsure="True when I cannot judge its risk from what I see (no floor in sight, an unknown enemy): loses a near tie",
    oneway="True when coming back is hard (a drop without rope, a one-way door): loses a near tie",
)


def value(o):
    """Value per minute of one option (a dict with FEATURES; missing ones count as nothing gained and nothing risked)."""
    if o.get("main"): return float(o.get("base", BASE))                           # skipping is not doing nothing: the main way goes on
    # 21 Dec, the player: "curiosity to ask 'what is it? and how can i use it' is important". A thing I have no entry for is a question
    # by itself: looking at it answers what it is, which changes later choices I cannot list yet. No new weight: it is `tells`.
    tells = float(o.get("tells", 1.0 if o.get("new") else 0))
    gain = float(o.get("buys", 0)) * float(o.get("chance", 1)) + TELLS * tells + (RARE if o.get("rare") else 0)
    rate = o.get("rate")
    if rate is not None and rate < SLOW: gain *= max(0.0, float(rate)) / SLOW     # the way gives less than I expected: worth that much less (no cliff at SLOW)
    cost = max(.05, float(o.get("minutes", 1))) + float(o.get("deaths", 0)) * float(o.get("death_min", DEATH_FAR))
    return gain / cost


def choose(options):
    """options: {name: features}. -> (the name chosen, {name: value}, why). Ties and near ties (within 10 %) are said, not hidden."""
    v = {k: value(o) for k, o in options.items()}
    top = max(v.values()); tie = [k for k in v if top > 0 and v[k] >= (1 - NEAR) * top]
    # a near tie is not decided by the sum (the estimates are not that good: blind test of 21 Dec, 5 of 12 misses were within 20 %).
    # The player's own two tie rules: "if I cannot judge if it's safe" -> not that one; "hard to get back up" -> the other first.
    best = min(tie, key=lambda k: (bool(options[k].get("unsure")), bool(options[k].get("oneway")), -v[k])) if tie else max(v, key=v.get)
    rest = sorted((x for k, x in v.items() if k != best), reverse=True)
    close = len(tie) > 1
    left = [k for k, o in options.items() if o.get("rate") is not None and o["rate"] < SLOW]
    why = f"{best}: {v[best]:.3f} a minute" + (f"; near tie with {', '.join(k for k in tie if k != best)}" + ("; decided by: can be judged, can be come back from" if v[best] < top else "") if close else "") + (f"; left as too slow: {', '.join(left)}" if left else "")
    return best, v, why


# ---- what I have and what this place could give (the player, 21 Dec: "combination and possibility thinking all the time")
def could_help(task, carry, place, table):
    """What would make `task` cheaper, from what I carry and from what `place` can give.
    table: dict(helps={item: {task: factor < 1 on the task's minutes}}, sources={place: {item: dict(chance=, minutes=)}}).
    -> rows sorted by minutes saved per minute spent: dict(item, have, saves (share of the task's minutes), chance, minutes)."""
    out = []
    for item, on in table.get("helps", {}).items():
        f = on.get(task)
        if f is None: continue
        if item in carry: out.append(dict(item=item, have=True, saves=1 - f, chance=1.0, minutes=0.0)); continue
        s = table.get("sources", {}).get(place, {}).get(item)
        if s: out.append(dict(item=item, have=False, saves=1 - f, chance=float(s.get("chance", 1)), minutes=float(s.get("minutes", 1))))
    return sorted(out, key=lambda r: -(r["saves"] * r["chance"]) / max(.05, r["minutes"]))


def score(path):
    """FEATURES file: {"decisions": [{"id":, "set": "tune"|"held-out", "options": {name: features}, "chose": name or None}]}.
    Prints, per set, in how many the rule picks what the player chose; lists the misses with both values."""
    D = json.load(open(path, encoding="utf-8"))["decisions"]; tot = {}
    for d in D:
        if not d.get("chose") or len(d["options"]) < 2: continue
        best, v, why = choose(d["options"]); ok = best == d["chose"]
        a = tot.setdefault(d.get("set", "all"), [0, 0, []]); a[0] += ok; a[1] += 1
        if not ok: a[2].append(f"  {d['id']}: rule {best} ({v[best]:.3f}), player {d['chose']} ({v.get(d['chose'], float('nan')):.3f})")
    for k, (ok, n, miss) in sorted(tot.items()):
        print(f"{k}: the rule picks the player's choice in {ok} of {n}")
        for m in miss: print(m)
    return tot


def selftest():
    # a sure slow way against a lucky way: the lucky way wins while its chance is fair, and is left when its seen rate is low
    o = dict(ores=dict(buys=.5, chance=.95, minutes=25, deaths=.1, death_min=DEATH_NEAR),
             chests=dict(buys=.5, chance=.5, minutes=8, deaths=.3, death_min=DEATH_NEAR))
    assert choose(o)[0] == "chests"
    o["chests"]["rate"] = .2                                                    # the biggest cave was a dead end, the bombs are gone
    b, v, why = choose(o); assert b == "ores" and "left as too slow: chests" in why, why
    # safety is a cost, not a goal: staying safe all night buys nothing
    o = dict(sealed_shaft=dict(buys=0, minutes=8, deaths=0), cave=dict(buys=.3, chance=.6, minutes=8, deaths=.4, death_min=DEATH_NEAR))
    assert choose(o)[0] == "cave"
    # ... but not where a death is dear and the gain small
    o = dict(wait=dict(buys=.05, minutes=3), surface_night=dict(buys=.1, chance=.5, minutes=3, deaths=1.5, death_min=DEATH_FAR))
    assert choose(o)[0] == "wait"
    # a cheap test that changes the next choice beats more of the same (bored: "I could just try the boss")
    o = dict(more_digging=dict(buys=.1, chance=.9, minutes=15, rate=.4), try_boss=dict(buys=1.0, chance=.3, minutes=4, deaths=.7, death_min=DEATH_NEAR, tells=1.0))
    assert choose(o)[0] == "try_boss"
    # already here is cheap (the Angler's house: built on the spot), a rare thing first
    o = dict(house_here=dict(buys=.1, chance=1, minutes=3, here=True, rare=True), go_on=dict(buys=.2, chance=.5, minutes=10))
    assert choose(o)[0] == "house_here"
    # a thing I have never seen, already here, beats a little more of the same (the egg by the lava: "I never saw this item before, so I just dug it")
    o = dict(dig_it=dict(minutes=1, here=True, new=True), mine_on=dict(buys=.1, chance=.9, minutes=10))
    assert choose(o)[0] == "dig_it"
    # ... but not at any price: the same new thing across a lava lake, a death on the way, loses to a good step on the main way.
    # (Against the weak `mine_on` it still wins with these weights, .027 to .009 a minute: a guess of mine, tuned on nothing.)
    o = dict(dig_it=dict(minutes=6, new=True, deaths=1.0, death_min=DEATH_FAR), craft_bow=dict(buys=.4, chance=.9, minutes=5))
    assert choose(o)[0] == "craft_bow"
    # a near tie is said
    assert "near tie" in choose(dict(a=dict(buys=.5, minutes=10), b=dict(buys=.48, minutes=10)))[2]
    # a near tie is decided by what can be judged and come back from (the player: sideways before down; no floor in sight = not down)
    o = dict(down=dict(buys=.25, chance=.5, minutes=5, deaths=.2, death_min=DEATH_NEAR, oneway=True), sideways=dict(buys=.2, chance=.5, minutes=5, deaths=.1, death_min=DEATH_NEAR))
    b, v, why = choose(o); assert b == "sideways" and v["down"] > v["sideways"] and "come back" in why, why
    o = dict(drop_in=dict(buys=.2, chance=.5, minutes=3, deaths=.3, death_min=DEATH_FAR, unsure=True), rope_down=dict(buys=.2, chance=.5, minutes=4, deaths=.05, death_min=DEATH_NEAR))
    assert choose(o)[0] == "rope_down"
    o["drop_in"] = dict(buys=.9, chance=.9, minutes=3, unsure=True)                    # not a near tie: the sum decides, unsure or not
    assert choose(o)[0] == "drop_in"
    # skipping a slime off the path is a return to the main way, not nothing
    o = dict(fight_it=dict(buys=.005, chance=.9, minutes=.3, deaths=.01, death_min=DEATH_NEAR), skip_it=dict(main=True))
    assert choose(o)[0] == "skip_it"
    # no cliff at SLOW
    assert abs(value(dict(buys=1, minutes=10, rate=.49)) - value(dict(buys=1, minutes=10, rate=.5))) < .003
    # what I have and what the place could give
    T = dict(helps={"Mining Potion": {"dig ore": .8}, "Spelunker Potion": {"find ore": .5}, "Bomb": {"dig ore": .9}},
             sources={"cavern": {"Mining Potion": dict(chance=.1, minutes=1.0), "Spelunker Potion": dict(chance=.1, minutes=1.0)}})
    r = could_help("dig ore", {"Bomb"}, "cavern", T)
    assert [x["item"] for x in r] == ["Bomb", "Mining Potion"] and r[0]["have"] and not r[1]["have"], r
    assert could_help("find ore", set(), "surface", T) == []
    print("goals selftest: ALL OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest": selftest()
    elif len(sys.argv) > 2 and sys.argv[1] == "score": score(sys.argv[2])
    else: print(__doc__)
