"""core/readers.py   ONE contract for every reading (level 1 of docs/task_spectrum.md).

    r = readers.read("life")                     -> Reading(name, value, known, why, age, hint)
    readers.tell("names", {...})                 the looking layer supplies what the pixels cannot give
    readers.need(["life", "names", "blind"])     -> the ones that are unknown now: look before the skill starts
    readers.py                                   the table: every reading, its source, its score, whether it holds
    readers.py selftest

Why (the user, 20 Dec): "the biggest problem is information"; "current hardcoding will not work"; "you must consider modularity".
- A skill asks for a reading by NAME and never calls a pixel reader itself. So a fast pixel reader and my own look at the picture are
  interchangeable per reading, without touching any skill (swap test 1).
- A reading is KNOWN only when its source is proven: a fast reader that holds by count (readers_test.py writes readers_score.json:
  good of attempts against my truth by eye; holds at 90%), or a value the looking layer told, still fresh.
- Everything else is UNKNOWN, never a guess. The failing reader's value is kept only as `hint`, for the log.
Game content (what a heart looks like, where the bar is) lives in the fast readers this file calls, nowhere above it."""
import collections, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
SCORE = os.path.join(HERE, "readers_score.json")
HOLD = .9                                                   # a reader holds at 9 of 10 or better (docs/task_spectrum.md)
FRESH = {"names": 120.0, "counts": 120.0, "blind": 5.0, "enemy": 2.0, "ground": 2.0}     # seconds a told value stays known
FRESH_DEFAULT = 10.0
EMPTY = 1.0                                                 # life points under which every heart shown is dark: dead (fast_all)

Reading = collections.namedtuple("Reading", "name value known why age hint")
TOLD = os.path.join(HERE, "readers_told.json")                # what the looking layer told, kept across programs (one call = one program)
_told = {}                                                  # name -> (value, t, by)


def _load():
    try: _told.update({k: tuple(v) for k, v in json.load(open(TOLD)).items()})
    except Exception: pass


def _save():
    try: json.dump(_told, open(TOLD, "w"), indent=1)
    except Exception: pass


_wet_miss, WET_RETRY = 0.0, 2.0    # when the minimap was last not found; seconds before the next search


def fast_all(crop, skip=()):
    """Every fast pixel reader on one picture, as the live code calls them. crop(_h, box) gives the pixels of a reference box.
    skip: readers not run now (their value is None): "names" costs about .3 s (hotbar templates), so the loop reads it on its
    own slower cadence (bodies.LoopBody). The rules of each reading are unchanged."""
    import little_hands as hands, hotbar, deathwatch, gamepad, copilot, live, terra_io
    W, H = terra_io.REF_W, terra_io.REF_H; out = {}
    lit = hands.lit(); out["lit"] = lit
    if "names" in skip: out["names"] = None
    else: names, _ = hotbar.read(crop, lit) if lit else ([], {}); out["names"] = {str(n): nm for n, nm in names}
    q = hands.life(crop(None, hands.HEARTS)); cells = int(q[1] // 20) if q else 0      # one read: None = not shown or not readable
    out["life"] = q[0] if q else 0.0
    # "slain" = dead. The text alone missed every death of 20 Dec in its first second (18 of 18: "You were slain" fades in over 1-3 s,
    # dim over a dark night; runs/20261220_184405_look.png). The hearts go dark at once: every heart shown and none with any red
    # (life under EMPTY). Tuned on death_tune (dead 0.0, alive at low life 13-27), scored on death_held (readers_truth.json).
    # 21 Dec (player_10-12): the text alone fired on pink trees by day, lava in the rain and the Eye of Cthulhu fight (10 false), and
    # the full map was read as dark hearts (7 false). Now the hearts reader says unknown under the map, and the text counts only
    # with every heart shown dark: the text gives speed (no 3-look wait in the loop), the hearts give the truth.
    out["hearts_empty"] = bool(cells > 0 and q is not None and q[0] < EMPTY)
    out["slain_text"] = bool(out["hearts_empty"] and deathwatch.slain(crop(None, (0, 0, 1456, 819))))
    out["slain"] = out["slain_text"] or out["hearts_empty"]
    out["night"] = bool(crop(None, (341, 68, 1138, 228)).mean() < live.NIGHT)
    full = crop(None, (0, 0, W, H)); hx, hy = 10.5 * 16 * W / full.shape[1], 7.5 * 16 * H / full.shape[0]      # gamepad.look_now
    d, l = gamepad.light_reading(crop(None, (W / 2 - hx, H / 2 - hy, W / 2 + hx, H / 2 + hy)), tile_w=16, tile_h=16)
    out["blind"] = bool(gamepad.blind(d, l)); out["dark_lit"] = (round(d, 2), round(l, 2))
    out["menu"] = bool(copilot.bag_shows(crop(None, (0, 0, 400, 240)))) or cells == 0
    # 21 Dec quiz (death 85): torches tried in a lake. The breath meter above my head (core/water.py): {"under": bool, "bubbles": n}
    import water
    u, b = water.under_water(full); out["water"] = {"under": bool(u), "bubbles": int(b)}
    # 22 Dec (film claude_65: two walks STARTED in the lake, god mode hides the breath meter): the second witness, the minimap beside
    # my icon (water.in_water). A different fact: "waist deep or more", not "head under". wet: True / False / None (cannot tell).
    # Cost (films claude_65/56/59 at 720p, 8,756 reads): median 2.4 ms, but 15-22 ms on every read with NO minimap on the picture (the
    # frame search): after a "no minimap" the search is retried only every WET_RETRY s, unknown (None) in between.
    global _wet_miss
    if time.time() - _wet_miss < WET_RETRY: out["wet"] = {"wet": None, "depth": None, "why": "no minimap (searched under 2 s ago)"}
    else:
        try: v, dpt, why = water.in_water(full); out["wet"] = {"wet": v, "depth": dpt, "why": why}
        except Exception as e: v, why = None, ""; out["wet"] = {"wet": None, "depth": None, "why": f"in_water broke: {str(e)[:60]}"}
        _wet_miss = time.time() if why == "no minimap" else 0.0
    out["scene"] = None                                     # the last lit look (core/scene.py), kept by the loop body (light_pulse)
    out["enemy"] = None                                     # needs the last three pictures: enemy_from(frames), called by the body
    return out


def enemy_from(frames):
    """The fast reader of "enemy" (core/enemy.py) on the last pictures (oldest first, about .1 s apart), each the client view
    (the reference box 1456 x 819 at any size: a tile is width / 120 pixels). None when fewer than three pictures.
    The second attempt (enemy2.py: the life bars the game draws under a hurt creature) does not hold either (enemy2_test.py on the
    player's own labels, 20 Dec night): the reading stays unknown; the layer that looks tells it."""
    if frames is None or len(frames) < 3: return None
    import enemy
    H, W = frames[-1].shape[:2]; t = W / 120.0
    return enemy.read(list(frames[-4:]), (t, t * (H / W) * (1456 / 819)))


FAST = ("lit", "names", "life", "slain", "night", "blind", "menu", "enemy", "scene", "water", "wet")     # readings a fast reader exists for
LOOK_ONLY = ("ground", "position", "counts", "chat")          # no scored fast reader yet: the looking layer, or unknown
DERIVED = ("sight",)                                                   # made from other readings by a rule, never guessed


def _sight(crop, now, sc, fast):
    """Can I see the ground and what comes? Known and true by day (the "night" reader holds); at night known only when the look
    told "blind" = false within its freshness. Everything else: unknown."""
    nf = fast if fast is not None and fast.get("night") is not None else None
    n = read("night", crop, now, sc, nf)
    if not n.known: return Reading("sight", None, False, f"day or night unknown ({n.why})", None, None)
    if not n.value: return Reading("sight", True, True, f"day ({n.why})", n.age, None)
    b = _told.get("blind")
    if b is not None and now - b[1] <= FRESH["blind"]:
        return Reading("sight", not b[0], not b[0], f"night; told blind={b[0]} by {b[2]} {now - b[1]:.0f} s ago", now - b[1], None) if not b[0] else \
               Reading("sight", None, False, f"night and told blind by {b[2]}: light first, then look", None, False)
    return Reading("sight", None, False, "night: look and tell blind (true/false)", None, None)


WATER_SCORE = os.path.join(HERE, "water_score.json")        # written by `water.py test films` (its own truth by eye, 21 Dec)


def scores(path=SCORE):
    try: out = {k: tuple(v) for k, v in json.load(open(path)).items()}
    except Exception: out = {}
    if path == SCORE and "water" not in out:
        try: out["water"] = tuple(json.load(open(WATER_SCORE))["water"])
        except Exception: pass
    if path == SCORE and "wet" not in out:            # water.in_water: scored on its True verdicts only (water_score.json "wet_basis")
        try: out["wet"] = tuple(json.load(open(WATER_SCORE))["wet"])
        except Exception: pass
    return out


def holds(name, sc=None):
    good, n = (scores() if sc is None else sc).get(name, (0, 0))
    return n >= 10 and good >= HOLD * n


def tell(name, value, by="look", now=None):
    """The looking layer (or the player) states a reading. It is known until it is stale (FRESH)."""
    _told[name] = (value, time.time() if now is None else now, by)
    if now is None: _save()                                 # a real telling (not a test with its own clock) is kept


def forget(name=None):
    _told.clear() if name is None else _told.pop(name, None)


def read(name, crop=None, now=None, sc=None, fast=None):
    """One reading by name. crop: the picture source (default: the live game). fast: a ready fast_all dict (one grab for many reads)."""
    if now is None: _load()
    now = time.time() if now is None else now; sc = scores() if sc is None else sc
    if name in _told:
        v, t, by = _told[name]; age = now - t
        if age <= FRESH.get(name, FRESH_DEFAULT): return Reading(name, v, True, f"told by {by} {age:.0f} s ago", age, None)
    if name == "sight": return _sight(crop, now, sc, fast)
    if name not in FAST: return Reading(name, None, False, "no proven reader: look at the picture", None, None)
    if name == "enemy" and (fast is None or fast.get("enemy") is None):     # one picture cannot say what moves
        return Reading(name, None, False, "needs the last three pictures (the loop body's look): look at the picture", None, None)
    if name == "scene":                                     # a memory, not a picture: only the loop body's light_pulse fills it
        v = (fast or {}).get("scene"); good, n = sc.get(name, (0, 0))
        if v is None: return Reading(name, None, False, "no lit look in the last few seconds (light_pulse keeps it; scene.KEEP): look at runs/last_lit.jpg", None, None)
        if holds(name, sc): return Reading(name, v, True, f"the last lit look {v.get('age')} s ago, scene reader {good} of {n}", v.get("age"), None)
        return Reading(name, None, False, f"scene reader scores {good} of {n} (held out): look at runs/last_lit.jpg", None, v)
    if fast is None:
        if crop is None:
            import terra_io, gamepad
            crop = lambda _h, box: terra_io.grab(gamepad.hwnd(), box)
        fast = fast_all(crop)
    good, n = sc.get(name, (0, 0))
    if holds(name, sc): return Reading(name, fast[name], True, f"fast reader, {good} of {n}", 0.0, None)
    return Reading(name, None, False, f"fast reader scores {good} of {n}: look at the picture", None, fast[name])


def need(names, crop=None, now=None, sc=None, fast=None):
    """Of these readings, the ones unknown now, with why. Empty = everything the skill needs is known."""
    if now is None: _load()
    now = time.time() if now is None else now; sc = scores() if sc is None else sc; out = []
    for n in names:
        if n in FAST and n != "scene" and holds(n, sc) and n not in _told: continue          # a proven fast reader: known whenever it is read
        r = read(n, crop, now, sc, fast if fast is not None else dict.fromkeys(FAST))
        if not r.known: out.append((n, r.why))
    return out


def table(sc=None):
    sc = scores() if sc is None else sc; rows = []
    for n in FAST:
        good, k = sc.get(n, (0, 0)); rows.append((n, "fast pixels" if holds(n, sc) else "LOOK (fast reader fails)", f"{good} of {k}", "holds" if holds(n, sc) else "unknown unless told"))
    for n in LOOK_ONLY: rows.append((n, "LOOK (no scored reader)", "-", "unknown unless told"))
    rows.append(("sight", "day by 'night', else LOOK", "-", "known by day; at night only when told blind=false"))
    return rows


def selftest():
    sc = {"life": (37, 39), "names": (29, 76), "lit": (29, 32)}; pic = dict(life=80.0, names={"1": "Copper Shortsword"}, lit=2)
    forget()
    r = read("life", sc=sc, fast=pic, now=100); assert r.known and r.value == 80.0, r                        # a reader that holds: known
    r = read("names", sc=sc, fast=pic, now=100); assert not r.known and r.value is None and r.hint, r         # one that fails: unknown, never its guess
    assert [n for n, _ in need(["life", "names", "enemy"], sc=sc, now=100) if n != "life"] == ["names", "enemy"]
    tell("names", {"1": "Wooden Sword", "2": "Pickaxe", "7": "Torch"}, now=100)                               # the look supplies it
    r = read("names", sc=sc, fast=pic, now=130); assert r.known and r.value["7"] == "Torch" and "told" in r.why, r   # same call, other source
    r = read("names", sc=sc, fast=pic, now=100 + FRESH["names"] + 1); assert not r.known, r                   # stale: unknown again
    tell("enemy", [], now=200); assert read("enemy", sc=sc, now=201).known and not read("enemy", sc=sc, now=203).known   # "none near" ages fast
    r = read("ground", sc=sc, now=0); assert not r.known and "look" in r.why
    assert not holds("lit", {"lit": (5, 5)})                                                                  # too few attempts is not proof
    sc2 = dict(sc, night=(30, 31)); day, night = dict(pic, night=False), dict(pic, night=True)                 # "sight": derived, never guessed
    r = read("sight", sc=sc2, fast=day, now=300); assert r.known and r.value and "day" in r.why, r
    r = read("sight", sc=sc2, fast=night, now=300); assert not r.known and "blind" in r.why, r                  # night, nobody told
    tell("blind", False, now=300); assert read("sight", sc=sc2, fast=night, now=302).known                     # told not blind: known
    assert not read("sight", sc=sc2, fast=night, now=300 + FRESH["blind"] + 1).known                            # stale again
    tell("blind", True, now=310); r = read("sight", sc=sc2, fast=night, now=311); assert not r.known and "light first" in r.why, r
    assert not read("sight", sc={"night": (5, 10)}, fast=day, now=300).known                                    # night reader not proven: unknown
    assert [n for n, _ in need(["sight"], sc=sc2, now=300, fast=day)] == []
    r = read("water", sc={"water": (55, 55)}, fast=dict(pic, water={"under": True, "bubbles": 6}), now=400)        # the breath meter
    assert r.known and r.value["under"] and r.value["bubbles"] == 6, r
    assert not read("water", sc={"water": (3, 3)}, fast=dict(pic, water={"under": False, "bubbles": 0}), now=400).known
    forget(); print("readers selftest: ALL OK")


if __name__ == "__main__":
    if "selftest" in sys.argv: selftest()
    else:
        for row in table(): print(f"{row[0]:9s} {row[1]:26s} {row[2]:>9s}  {row[3]}")
