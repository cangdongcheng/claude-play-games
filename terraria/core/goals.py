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
    goals.py takein "TASK" MIN the task taken in before any key: measure per minute, means, what to look at first, the stop
    goals.py cases             the same rule on general means (way(), decide()) in the quiz's four situations, and with one fact changed

Not validated: the weights are mine (guess), tuned on nothing yet. `score` is a check against the player's choices, which is
verification of the rule's shape; only my own live play can validate it.
"""
import json, re, sys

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


# ---- taking a task in (quiz of 21 Dec: "find a cave, find a heart, within 1 hour"; I wrote none of this down, chose the world by
# habit, and stopped 22 minutes early on a rule about deaths I made up myself). Game knowledge here is a table, not a rule per task.
TARGETS = {
    "cave": dict(measure="natural openings reached; then tiles of cave walked inside (per minute)",
                 means=["walk the surface by day with a look between legs; the minimap and full map show openings",
                        "follow a natural chasm or pit down (rope, or the edge one tile wide; light it first)",
                        "a cave mouth already seen beats any new search (travel is paid)"],
                 not_means="digging down where nothing shows a cave: it is not progress (the player, 20 Dec)"),
    "heart": dict(measure="NEW screens of cave seen and lit per minute (hearts are a byproduct of new ground seen: the player, 19 Dec)",
                  means=["walk long lit corridors (a minecart track is a corridor); a torch where the look is dark, none where lit",
                         "scan every picture for the heart's glow (blue under water)", "go down natural openings; the map for unexplored dark",
                         "what this place could give: pots and chests (potions: spelunker shows hearts)"],
                  not_means="walking ground already seen; standing to survive"),
    "kill": dict(measure="the target's life bar down per minute; fights tried", means=["what I carry that damages it; ground that suits me"], not_means="endless preparation past the deadline (try it: a failed try is information)"),
    "get": dict(measure="items of it in the bag per minute", means=["where it drops or grows; what I carry that speeds it"], not_means="tools never used for it"),
    "survive": dict(measure="minutes alive while still moving a goal (safety is a cost, not the goal)", means=["cover that also moves a goal: dig down where I stand, a cave"], not_means="hiding with nothing gained"),
}
LOOK_BEFORE = ["time of day (and minutes to dusk/dawn): night at a spawn graveyard killed twice in 14 minutes",
               "where the character spawns, and which world (the task may name none: choosing it is the first decision)",
               "what it carries: torches (count), rope, potions, pick, weapon, blocks; life maximum",
               "what this place could give on the way (map, openings in view, pots, chests)"]


def take_in(task_text, minutes, facts=None):
    """task_text: the player's words. -> dict(goals=[...], measure, means, look_before, stop, budget) written BEFORE any key.
    Each goal gets the measure of progress per minute, the means that serve it, and what is NOT a means. The stop is the clock or
    the player, never a rule about deaths (a test world's death costs nothing)."""
    t = task_text.lower(); facts = facts or {}; goals = []
    for m in re.finditer(r"(find|kill|beat|defeat|get|collect|craft|survive|reach|explore)\s+(?:a |an |the |\d+ )?([a-z ]+?)(?=,|\.|;| and | then |$| within| in \d)", t):
        verb, what = m.group(1), m.group(2).strip()
        kind = next((k for k in TARGETS if k in what), None) or ("kill" if verb in ("kill", "beat", "defeat") else "get" if verb in ("get", "collect", "craft") else
                                                                 "survive" if verb == "survive" else "cave" if verb in ("explore", "reach") else None)
        T = TARGETS.get(kind, dict(measure=f"the share of '{what}' done per minute: name what I would SEE when it moves", means=["look it up; what I carry"], not_means="anything I cannot say moves it"))
        goals.append(dict(goal=f"{verb} {what}", kind=kind, **T))
    order = " -> ".join(g["goal"] for g in goals) or task_text
    per = minutes / max(1, len(goals))
    return dict(task=task_text, goals=goals, order=order, minutes=minutes,
                budget=[f"{g['goal']}: about {per:.0f} min, checked at half time against its measure" for g in goals],
                look_before=LOOK_BEFORE, stop=f"the clock ({minutes:g} min) or the player; never a rule about deaths I made up",
                pass_mark="every goal in the player's words met inside the time")


def show_take_in(d, say=print):
    say(f"TASK: {d['task']}  ({d['minutes']:g} min)  order: {d['order']}")
    for g in d["goals"]:
        say(f"  {g['goal']}: measure = {g['measure']}"); [say(f"     means: {m}") for m in g["means"]]; say(f"     not: {g['not_means']}")
    say("  look before the first key: " + "; ".join(d["look_before"]))
    say("  budget: " + "; ".join(d["budget"])); say(f"  stop: {d['stop']}"); say(f"  pass: {d['pass_mark']}")


# ---- choosing among ways, with what is unknown counted as unknown (the SAME value() above: progress + information, against risk
# and time). Each way is a general means with features estimated from the facts; nothing here names a scenario.
# Rates (clock minutes, my own live play of 21 Dec): a leg of 40-50 tiles with a look between = about 1 tile a second of clock;
# descend about 1 tile a second of game, 30 tiles a step of about 40 s. The hazards are guesses from my deaths (labelled).
WALK_TPM, DIG_TPM = 60.0, 30.0              # tiles a minute of clock (21 Dec quiz: legs + looks; descend steps)
P_OPEN_SURF = 1 / 150                       # natural openings per surface tile walked (guess: 200 tiles to the chasm on 21 Dec, more on the map)
P_CAVE_SHAFT = 1 / 90                       # a shaft meets a cave per tile dug (21 Dec: 90 tiles down to the rail cave; one sample)
# 21 Dec 23:45: the three night numbers with enemies near are MEASURED in the L3 simulator (scenario.py compare night, 20 seeds each:
# hide 19 dead, dig 16 dead, walk 10 dead; the walkers lived twice as long and made 88 tiles), not live. They replace my guesses,
# which had ranked digging among enemies above walking on. Digging in works when it is done BEFORE the first enemy arrives (18 Dec).
HAZ = dict(day=.02, surface_night=.3, surface_night_enemies=.5, open_pit_night=.5, pit_night_enemies=.95, dig_night_enemies=.8, underground_lit=.05, dark_unlit=.4, dark_water_attacked=1.0)
UNK_DEATHS, UNK_BUYS = .3, .3               # an unseen place: neither safe nor closed (guesses: half way between my safe and bad places)


def _haz(f, where):
    if where == "surface":
        if not f.get("night"): return HAZ["day"]
        return HAZ["surface_night_enemies"] if f.get("enemies", 0) else HAZ["surface_night"]
    if where == "pit": return (HAZ["pit_night_enemies"] if f.get("enemies", 0) else HAZ["open_pit_night"]) if f.get("night") else HAZ["day"]
    if where == "water_dark": return HAZ["dark_water_attacked"] if f.get("attacked") else HAZ["dark_unlit"]
    if where == "under": return HAZ["underground_lit"] if f.get("lit", True) else HAZ["dark_unlit"]
    return HAZ["day"]


def way(kind, f):
    """Features (value()'s) of one general means in the situation `f` (facts). None when it is not possible here.
    f: night, enemies, on_surface, lit, water, attacked, torches, rope, known_cave (tiles), opening_seen (tiles), measure ("cave",
    "heart", "depth"), unseen (share of the way ahead not seen: a dark chasm bottom, the dark beyond my light)."""
    m = f.get("measure", "cave"); unseen = float(f.get("unseen", 0)); surf = f.get("on_surface", True)
    if f.get("lit") is False: unseen = 1.0                                       # dark round me: what is there is unknown, not empty
    near_kind = "under" if not surf else "surface"
    if kind == "stay":
        mins = 1.0; return dict(buys=0, minutes=mins, deaths=_haz(f, "water_dark" if f.get("water") and not f.get("lit") else near_kind) * mins, death_min=DEATH_FAR)
    if kind == "hide":                          # into cover nearby and wait (an open pit or a dip): nothing moves, nothing learnt
        mins = 1.0; return dict(buys=0, minutes=mins, deaths=_haz(f, "pit") * mins, death_min=DEATH_FAR)
    if kind == "dig_here":                      # straight down where I stand: a few seconds exposed, then rock round me; reveals a column
        mins = 1.0; tiles = DIG_TPM * mins
        buys = (min(1.0, tiles * P_CAVE_SHAFT) if m in ("cave", "heart") else min(1.0, tiles / float(f.get("depth_needed", 30))))
        expo = .1 * _haz(f, "surface" if surf else "under") + .9 * HAZ["underground_lit"]
        if surf and f.get("night") and f.get("enemies"): expo = HAZ["dig_night_enemies"]          # they drop in while I dig: measured, see HAZ
        # a death while digging on the surface at night sends me back through that same night: no 'known, lit way back' (DEATH_NEAR's condition)
        return dict(buys=buys, chance=1.0, minutes=mins, tells=.2, deaths=expo * mins, death_min=DEATH_FAR if surf and f.get("night") else DEATH_NEAR)
    if kind == "walk_on":                       # walk the surface (sword out, a light tap now and then): new ground in view
        if f.get("water"): return None
        mins = 1.0; tiles = WALK_TPM * mins
        buys = min(1.0, tiles * P_OPEN_SURF) if m in ("cave", "heart") else 0.0
        seen = 1.0 if not f.get("night") else .4                                  # by day the whole screen; at night what the light shows
        o = dict(buys=buys, minutes=mins, tells=seen, deaths=_haz(f, "surface") * mins, death_min=DEATH_FAR)
        if f.get("night"): o["unsure"] = True                                    # at night I cannot judge what comes (the player's tie rule)
        return o
    if kind == "run_to_known":                  # to a cave or opening already seen
        d = f.get("known_cave", f.get("opening_seen"))
        if d is None: return None
        mins = float(d) / WALK_TPM + .05
        return dict(buys=1.0 if m in ("cave", "heart") else .3, minutes=mins, tells=.3, deaths=_haz(f, "surface") * mins, death_min=DEATH_FAR, here=float(d) < 5)
    if kind == "light_and_look":                # a torch (or the Shift tap) and one look: costs seconds, turns the unseen into seen
        if f.get("water") or not f.get("torches", 0): return None
        return dict(buys=0, minutes=.25, tells=max(unseen, .2), deaths=_haz(f, near_kind) * .25, death_min=DEATH_NEAR)
    if kind == "drop_in":                       # down into what I have not seen (no rope): unknown counted as unknown
        return dict(buys=UNK_BUYS + .2 if unseen else .5, minutes=.3, tells=unseen, deaths=UNK_DEATHS * max(unseen, .1), death_min=DEATH_FAR,
                    unsure=bool(unseen), oneway=not f.get("rope"))
    if kind == "rope_down":
        if not f.get("rope"): return None
        return dict(buys=.5 * (1 - unseen) + UNK_BUYS * unseen, minutes=.5, tells=unseen, deaths=.02 + .1 * unseen, death_min=DEATH_NEAR)
    if kind == "shaft_beside":                  # a shaft of my own beside an opening: as dig_here, beside something that may lead on
        o = way("dig_here", dict(f, night=False)); o["buys"] = min(1.0, o["buys"] * 1.5); return o
    if kind == "jump_and_move":                 # dark and nothing can be lit: move out (jump, the walk key, a Shift tap on the way)
        mins = .2; return dict(buys=.05, minutes=mins, tells=.5, deaths=_haz(f, "water_dark" if f.get("water") else "under") * mins * .5, death_min=DEATH_FAR)
    raise ValueError(f"no such way: {kind}")


def decide(kinds, facts):
    """The SAME choose() on general means estimated from the facts. -> (best, {kind: value}, why, {kind: features})."""
    O = {k: o for k in kinds for o in [way(k, facts)] if o is not None}
    b, v, why = choose(O); return b, v, why, O


CASES = {   # the brief's four situations, as facts; the player's words are the reason for the order expected
    "i night, exposed, enemies near": (["hide", "dig_here", "walk_on", "run_to_known", "stay"],
                                       dict(night=True, enemies=2, on_surface=True, torches=18, measure="heart"),
                                       ["walk_on", "dig_here", "hide"],            # enemies NEAR: walk on (sword out), then dig, hiding last; with none near, dig first (CHANGES)
                                       '"you chicken out during the night, and you were just hiding. if you hide then dig down from where you were i think it convinces me more"'),
    "ii day, surface, find a cave": (["walk_on", "dig_here"], dict(night=False, enemies=0, on_surface=True, torches=18, measure="cave"),
                                     ["walk_on", "dig_here"], '"why not just walk through surface and find cave instead of digging down?"'),
    "iii chasm, dark bottom, no rope": (["light_and_look", "walk_on", "shaft_beside", "drop_in"],
                                        dict(night=False, on_surface=True, torches=18, unseen=1.0, measure="cave"),
                                        ["light_and_look", "walk_on", "shaft_beside"], '"not enough torch, i think you misjudged many times because of violation of information principle at higher level"'),
    "iv dark, nothing can be lit (water)": (["stay", "jump_and_move", "light_and_look"], dict(night=True, on_surface=False, water=True, lit=False, attacked=True, torches=18),
                                            ["jump_and_move", "stay"], '"and why not jumping in the dark? ... if you jump and tap shift for torch maybe could have saved you"'),
}
CHANGES = [
    ("i night, exposed, enemies near", dict(enemies=0), "dig_here"),      # nobody near yet: dig in where I stand (cover AND the task)   # (case, fact changed, expected best after): a changed fact must change the choice sensibly
    ("i night, exposed, enemies near", dict(known_cave=30), "run_to_known"),
    ("i night, exposed, enemies near", dict(night=False, enemies=0), "walk_on"),
    ("ii day, surface, find a cave", dict(opening_seen=20), "run_to_known"),
    ("ii day, surface, find a cave", dict(measure="depth", depth_needed=30), "dig_here"),
    ("iii chasm, dark bottom, no rope", dict(torches=0), "walk_on"),
    ("iv dark, nothing can be lit (water)", dict(water=False), "light_and_look"),
]


def cases(say=print):
    ok = n = 0
    for name, (kinds, f, want, words) in CASES.items():
        b, v, why, O = decide(kinds, f); got = sorted(v, key=lambda k: -v[k])
        first = want[0] if isinstance(want[0], tuple) else (want[0],)
        pos = [min(got.index(x) for x in first)] + [got.index(k) for k in want[1:] if k in got]
        good = b in first and pos == sorted(pos) and all(got.index(x) < got.index(want[-1]) for x in first if x in got); ok += good; n += 1
        say(f"{'OK  ' if good else 'MISS'} ({name}) best {b}; order " + " > ".join(f"{k} {v[k]:.3f}" for k in got) + f"  | the player: {words}")
    for name, ch, want in CHANGES:
        kinds, f, _, _ = CASES[name]; b, v, why, O = decide(kinds + (["run_to_known"] if "known_cave" in ch or "opening_seen" in ch else []), dict(f, **ch))
        good = b == want; ok += good; n += 1
        say(f"{'OK  ' if good else 'MISS'} ({name}) with {ch}: best {b} ({why})")
    say(f"goals cases: {ok} of {n} as expected"); return ok, n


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
    # hiding with nothing gained loses to ANY way that moves the task or tells something and is no more dangerous
    for name, (kinds, f, _, _) in CASES.items():
        O = {k: o for k in kinds + ["hide"] for o in [way(k, f)] if o is not None}
        for k, o in O.items():
            if k != "hide" and (o.get("buys", 0) > 0 or o.get("tells", 0) > 0) and o.get("deaths", 0) <= O["hide"]["deaths"]: assert value(o) > value(O["hide"]), (name, k)
    ok, n = cases(say=lambda *a: None); assert ok == n, f"cases {ok} of {n}"
    d = take_in("find a cave, find a heart, thats it, within 1 hour", 60)
    assert [g["kind"] for g in d["goals"]] == ["cave", "heart"] and "death" in d["stop"] and "seen" in d["goals"][1]["measure"], d
    print("goals selftest: ALL OK")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest": selftest()
    elif len(sys.argv) > 2 and sys.argv[1] == "score": score(sys.argv[2])
    elif len(sys.argv) > 1 and sys.argv[1] == "cases": cases()
    elif len(sys.argv) > 3 and sys.argv[1] == "takein": show_take_in(take_in(sys.argv[2], float(sys.argv[3])))
    else: print(__doc__)
