"""core/means.py   A need, the means that meet it, a choice among the means I own, and a check that the means worked.

Why (the user, 20 Dec): "Torch is just 1 option, there are other options as well, like mining helmet, or potions, or flare guns,
think about how to include that into system". So a verb never asks for an item. It says what it must see (NEEDS); the table
(MEANS) says which item meets which need and how; `choose` picks from what I own; `Check` judges the outcome (did I see more?),
for any item, also one not in the table. Light is the first need; healing, defence and movement can take the same shape later.

    means.py selftest      plain asserts on choose and Check

Marks: (wiki) terraria.wiki.gg, desktop 1.4.4, read 20 Dec 2026 (the page named in `src`). (guess) mine, not measured.
Adding an item is one row of MEANS. An item the table does not know can be owned as "Name:kind" (kinds below).
"""
import sys

# ---- needs: what a verb must see. box = tiles from my feet (ahead from, ahead to, rows up, rows down); `side` flips ahead.
# enough = the share of the box that must be seen for the need to be met (guess). far: only a light at a distance reaches it.
NEEDS = {
    "ground ahead": dict(box=(1, 8, -2, 3), enough=.5, far=False),     # walk: the ground the next 8 tiles (I need 6 at a run: agent.ahead 'slow')
    "enemies near": dict(box=(-9, 9, -4, 3), enough=.5, far=False),    # fight: what stands within 9 tiles (the walker draws the sword at 9)
    "far side":     dict(box=(4, 10, -3, 3), enough=.4, far=True),     # cross: the far side of a pit
    "pit bottom":   dict(box=(1, 6, 1, 30), enough=.15, far=True),     # cross / a pit that may be the way down: its floor
    "shaft":        dict(box=(-1, 1, -1, 4), enough=.5, far=False),    # dig down (holds.Descend): where I dig, with the tool in my hand (21 Dec night)
}

# ---- kinds of means, in the order they are preferred for a near need
WORN, HAND, PLACED, FAR, SIGHT = "on me, hands free", "on me, uses the hand", "stays in place", "at a distance", "seeing without light"
NEAR_ORDER = (WORN, HAND, PLACED)

# ---- the means. light: brightness at the source, the hand torch = 1.0 (the practice world spreads it 9 % lost a tile of air).
# seconds: how long one use lasts (None: as long as it is worn or held). price: copper to buy one (None: not sold).
# on: how it is switched on: equip (once) / drink / hold / place / shoot / throw / summon.
# serves: the needs it can meet. boost: it only widens other light (no light of its own).
MEANS = [
    dict(name="Torch", kind=HAND, light=1.0, hand=True, seconds=None, used_up=False, price=50, on="hold",
         serves={"ground ahead", "enemies near"}, get="Merchant 50 c (wiki); chests, pots (wiki)", src="Torches (wiki); light 1.0 = reference (guess)"),
    dict(name="Placed Torch", kind=PLACED, light=1.0, hand=False, seconds=None, used_up=True, price=50, on="place",
         serves={"enemies near", "shaft"}, get="a Torch, placed on a block or wall (wiki)", src="Torches (wiki)"),
    dict(name="Campfire", kind=PLACED, light=1.0, hand=False, seconds=None, used_up=False, price=None, on="place",
         serves={"enemies near", "shaft"}, get="10 wood + 5 torches (wiki); also +0.5 life/s near it (wiki)", src="Campfires (wiki); light (guess)"),
    dict(name="Mining Helmet", kind=WORN, light=.8, hand=False, seconds=None, used_up=False, price=4_00_00, on="equip",
         serves={"ground ahead", "enemies near", "shaft"}, get="Merchant 4 gold (wiki); Undead Miner 1/20 (wiki); head slot, defense 2 (wiki)", src="Mining armor (wiki); light .8 (guess)"),
    dict(name="Shine Potion", kind=WORN, light=1.0, hand=False, seconds=600, used_up=True, price=None, on="drink",
         serves={"ground ahead", "enemies near", "shaft"}, get="Bottled Water + Daybloom + Glowing Mushroom at a bottle (wiki); chests, pots (wiki)", src="Shine Potion (wiki): 10 min; light (guess)"),
    dict(name="Night Owl Potion", kind=SIGHT, light=0.0, hand=False, seconds=600, used_up=True, price=None, on="drink", boost=True,
         serves={"ground ahead", "enemies near", "shaft"}, get="Bottled Water + Daybloom + Blinkroot (wiki)", src="Night Owl Potion (wiki): 10 min, widens other light, nothing in total dark"),
    dict(name="Hunter Potion", kind=SIGHT, light=0.0, hand=False, seconds=480, used_up=True, price=None, on="drink",
         serves={"enemies near"}, get="Bottled Water + Daybloom + Blinkroot + Shark Fin (wiki)", src="Hunter Potion (wiki): 8 min, enemies shown red, no light"),
    dict(name="Spelunker Potion", kind=SIGHT, light=0.0, hand=False, seconds=300, used_up=True, price=None, on="drink",
         serves=set(), get="Bottled Water + Blinkroot + Moonglow + Gold/Platinum Ore (wiki)", src="Spelunker Potion (wiki): 5 min, shows ores and chests, no light: meets no light need"),
    dict(name="Flare Gun", kind=FAR, light=.55, hand=True, seconds=600, used_up=False, price=None, on="shoot", ammo="Flare",
         serves={"far side", "pit bottom"}, get="underground Gold Chests (wiki; no shop on its page); Flares: Merchant 7 c while I carry the gun (wiki)", src="Flare Gun, Flares (wiki): sticks to blocks, 10 min, brightness 55 %"),
    dict(name="Glowstick", kind=FAR, light=.6, hand=True, seconds=300, used_up=True, price=10, on="throw",
         serves={"far side", "pit bottom", "enemies near"}, get="Merchant at night 10 c (wiki); Skeleton Merchant by day (wiki)", src="Glowstick (wiki): 5 min, works under water; light .6 (guess)"),
    dict(name="Shadow Orb", kind=WORN, light=.65, hand=False, seconds=None, used_up=False, price=None, on="summon",
         serves={"ground ahead", "enemies near", "shaft"}, get="a broken Shadow Orb 1/5 (wiki); light-pet slot (wiki)", src="Shadow Orb (item) (wiki): 65 %"),
    dict(name="Magic Lantern", kind=WORN, light=.65, hand=False, seconds=None, used_up=False, price=10_00_00, on="summon",
         serves={"ground ahead", "enemies near", "shaft"}, get="Skeleton Merchant, full moon night, 10 gold (wiki)", src="Magic Lantern (wiki); 65 % (Pets page, not read in full)"),
    dict(name="Magiluminescence", kind=WORN, light=.8, hand=False, seconds=None, used_up=False, price=None, on="equip",
         serves={"ground ahead", "enemies near", "shaft"}, get="12 Demonite or Crimtane Bars + 5 Topaz at an anvil (wiki); accessory, +15 % speed (wiki)", src="Magiluminescence (wiki); light .8 (guess)"),
]
BY_NAME = {m["name"].lower(): m for m in MEANS}
WORTH = 60.0          # seconds of dark ahead that make a timed potion worth drinking (guess)
CHECK_SECONDS = dict(hold=2.0, equip=2.0, summon=3.0, drink=2.0, place=2.0, shoot=3.0, throw=3.0)   # time to see more after switching on (guess: the ground reading is .65 s late)
GAIN = 3              # more tiles seen than before: the means works (guess)


def row(name):
    """The table's row, or one made from 'Name:kind' for an item the table does not know (light 1.0, it serves its kind's needs)."""
    n, _, kind = name.partition(":")
    if n.strip().lower() in BY_NAME: return BY_NAME[n.strip().lower()]
    kinds = {"worn": WORN, "hand": HAND, "placed": PLACED, "far": FAR}
    if kind.strip() not in kinds: return None
    k = kinds[kind.strip()]; on = dict(worn="equip", hand="hold", placed="place", far="throw")[kind.strip()]
    return dict(name=n.strip(), kind=k, light=1.0, hand=k in (HAND, FAR), seconds=None, used_up=False, price=None, on=on,
                serves={"far side", "pit bottom"} if k == FAR else {"ground ahead", "enemies near"}, get="(not in the table)", src="(guess: unknown item)")


def choose(need, owned, situation=None):
    """-> ("use", row) / ("goal", "get light: <cheapest means>") / ("escalate", why).
    owned: item names (or 'Name:kind'). situation: dark_seconds (how long the dark lasts, guess), moving (bool),
    some_light (moon or a lamp near: a boost has something to widen), failed (names that did not work here)."""
    st = dict(dark_seconds=300.0, moving=True, some_light=False, failed=(), hands_busy=False, under_water=False); st.update(situation or {})
    # 21 Dec night: hands_busy (the tool is in my hand and stays there: digging down) rules out a means held in the hand and makes a
    # placed one fit even on the move (a shaft is dug past it, its light stays where the next metres are); under_water rules out
    # every flame (torch, campfire: wiki, Torches: "cannot be placed in water"), not a worn or thrown light
    FLAME = {"Torch", "Placed Torch", "Campfire"}
    N = NEEDS[need]; have = [r for r in (row(o) for o in owned) if r and need in r["serves"] and r["name"] not in st["failed"]
                             and not (st["under_water"] and r["name"] in FLAME) and not (st["hands_busy"] and r["kind"] in (HAND, FAR))]
    if N["far"]:
        pick = [r for r in have if r["kind"] == FAR]
    else:
        def rank(r):
            timed = r["seconds"] is not None and r["used_up"]
            if r["kind"] == WORN: return 0 if not timed else (1 if st["dark_seconds"] >= WORTH else 9)   # hands free first; a potion only for a long dark
            if r["kind"] == SIGHT: return 2 if r.get("boost") and st["some_light"] and st["dark_seconds"] >= WORTH else (2 if not r.get("boost") and need == "enemies near" and st["dark_seconds"] >= WORTH else 9)
            if r["kind"] == HAND: return 3
            if r["kind"] == PLACED: return 9 if st["moving"] and not st["hands_busy"] else 4      # a lamp stays behind: only where I stay (or dig on past it)
            if r["kind"] == FAR: return 5                                            # a thrown light for a near need: last
            return 9
        pick = sorted((r for r in have if rank(r) < 9), key=rank)
    if pick: return "use", pick[0]
    buy = sorted((r for r in MEANS if need in r["serves"] and r["price"] and not r.get("boost")), key=lambda r: r["price"])
    if buy: return "goal", f"get light: {buy[0]['name']} ({buy[0]['get']})"
    return "escalate", f"nothing owned or for sale meets '{need}'"


def seen(grid, at, x, y, need, side=1, dark=4):
    """Tiles of the need's box that the reading shows (not DARK), and the box's size. Works for any item: it measures the outcome."""
    if grid is None: return 0, 1
    a, b, u, d = NEEDS[need]["box"]; c0, r0 = int(x), int(round(y)); n = k = 0
    for dc in range(a, b + 1):
        for dr in range(u, d + 1):
            n += 1; j, i = c0 + side * dc - at[0], r0 + dr - at[1]
            if 0 <= i < grid.shape[0] and 0 <= j < grid.shape[1] and int(grid[i, j]) != dark: k += 1
    return k, n


class Check:
    """Switched a means on: did I see more within its time? -> 'wait' / 'works' / 'failed'. Met before and after counts as works."""
    def __init__(self, name, need, before, t, on="hold"):
        self.name, self.need, self.before, self.t0, self.budget = name, need, before, t, CHECK_SECONDS.get(on, 3.0); self.verdict = "wait"

    def look(self, now, count):
        k, n = count
        if self.verdict != "wait": return self.verdict
        if k >= self.before[0] + GAIN or (k / n >= NEEDS[self.need]["enough"] and self.before[0] / self.before[1] >= NEEDS[self.need]["enough"] and now - self.t0 > .8):
            self.verdict = "works"
        elif now - self.t0 > self.budget: self.verdict = "failed"
        return self.verdict


class Light:
    """What the walker asks about light each look. owned: names; on: names already switched on (the pilot wore or drank them).
    step() -> (slot wanted for the hand or None, item to switch on now or None). Failed means are kept per need and not tried again."""
    def __init__(self, owned=("Torch",), on=(), dark_seconds=300.0):
        self.owned = list(owned); self.on = {o.split(":")[0].strip(): None for o in on}; self.failed = set(); self.check = None; self.dark_seconds = dark_seconds; self.log = []

    def step(self, need, dark, now, count, hand_slot, holding=True):
        """holding: is the hand slot in my hand now? A held means is judged only while it is held (a fight may take the hand)."""
        if not dark: return None, None
        for name, till in list(self.on.items()):
            if till is not None and now > till: del self.on[name]
        if self.check and row(self.check.name)["on"] == "hold" and not holding: self.check.t0 = now      # not in my hand yet: its clock waits
        if self.check:                                                             # a means is being judged
            v = self.check.look(now, count)
            if v == "wait": return (hand_slot if row(self.check.name)["on"] == "hold" else None), None
            self.log.append((round(now, 1), self.check.name, v))
            if v == "failed": self.failed.add(self.check.name)
            elif row(self.check.name)["on"] != "hold":
                r = row(self.check.name); self.on[self.check.name] = now + r["seconds"] if r["seconds"] else None
            else: self.on[self.check.name] = None
            self.check = None
        what, r = choose(need, self.owned, dict(dark_seconds=self.dark_seconds, failed=self.failed))
        if what != "use": return None, None
        if r["name"] in self.on: return (hand_slot if r["on"] == "hold" else None), None
        if any(row(n) and row(n)["kind"] == WORN for n in self.on): return None, None          # already lit hands-free
        self.check = Check(r["name"], need, count, now, r["on"])
        return (hand_slot if r["on"] == "hold" else None), (None if r["on"] == "hold" else r["name"])


def selftest():
    import numpy as np
    o = lambda need, own, **st: choose(need, own, st)
    assert o("ground ahead", ["Torch"]) == ("use", BY_NAME["torch"])
    assert o("ground ahead", ["Torch", "Mining Helmet"])[1]["name"] == "Mining Helmet", "hands free before the torch"
    assert o("ground ahead", ["Torch", "Shine Potion"], dark_seconds=300)[1]["name"] == "Shine Potion", "a long dark: the potion"
    assert o("ground ahead", ["Torch", "Shine Potion"], dark_seconds=20)[1]["name"] == "Torch", "a short dark: not worth a potion"
    assert o("ground ahead", ["Torch", "Mining Helmet"], failed={"Mining Helmet"})[1]["name"] == "Torch", "a failed means is skipped"
    assert o("ground ahead", ["Spelunker Potion"])[0] == "goal", "Spelunker meets no light need"
    assert o("ground ahead", [])[1].startswith("get light: Torch"), "nothing owned: the cheapest means is the goal"
    assert o("far side", ["Torch", "Mining Helmet"])[0] == "goal" and "Glowstick" in o("far side", [])[1], "a far question: only a far light"
    assert o("far side", ["Torch", "Flare Gun"])[1]["name"] == "Flare Gun"
    assert o("enemies near", ["Torch", "Campfire"], moving=False)[1]["name"] == "Torch" and o("enemies near", ["Campfire"], moving=True)[0] == "goal"
    assert o("enemies near", ["Campfire"], moving=False)[1]["name"] == "Campfire", "a lamp where I stay"
    assert o("ground ahead", ["Fairy Bell:worn", "Torch"])[1]["name"] == "Fairy Bell", "an item not in the table, told its kind"
    assert row("Fairy Bell") is None and o("ground ahead", ["Fairy Bell"])[0] == "goal", "unknown and no kind: not guessed"
    # seen and Check: a grid all dark, then half lit
    g = np.full((20, 30), 4, np.int8); k0 = seen(g, (0, 0), 5, 10, "ground ahead")
    assert k0[0] == 0 and k0[1] == 48
    c = Check("Fairy Bell", "ground ahead", k0, 0.0, "equip")
    assert c.look(.5, k0) == "wait" and c.look(2.5, k0) == "failed", "no more seen in time: failed (any item)"
    g[5:14, 5:15] = 1; k1 = seen(g, (0, 0), 5, 10, "ground ahead")
    c = Check("Mining Helmet", "ground ahead", k0, 0.0, "equip"); assert c.look(1.0, k1) == "works"
    # Light: helmet owned but it does nothing -> failed -> the torch
    L = Light(["Torch", "Mining Helmet"]); hand, item = L.step("ground ahead", True, 0.0, k0, 3)
    assert hand is None and item == "Mining Helmet"
    for t in (1.0, 2.1): hand, item = L.step("ground ahead", True, t, k0, 3)
    assert "Mining Helmet" in L.failed and hand == 3, "the helmet failed: the torch in hand"
    L = Light(["Torch", "Mining Helmet"]); L.step("ground ahead", True, 0.0, k0, 3); hand, item = L.step("ground ahead", True, 1.0, k1, 3)
    assert hand is None and "Mining Helmet" in L.on and L.step("ground ahead", True, 9.0, k1, 3) == (None, None), "the helmet works: sword stays"
    L = Light(["Torch"]); L.step("ground ahead", True, 0.0, k0, 3, holding=False); L.step("ground ahead", True, 5.0, k0, 3, holding=False)
    assert not L.failed, "a torch not yet in hand is not judged"
    L = Light(["Torch"]); assert L.step("ground ahead", True, 0.0, k0, 3) == (3, None) and L.step("ground ahead", False, 1.0, k0, 3) == (None, None)
    L = Light(["Torch", "Mining Helmet"], on=["Mining Helmet"]); assert L.step("ground ahead", True, 0.0, k0, 3) == (None, None), "worn by the pilot: nothing to do"
    # the shaft (holds.Descend): hands on the pick; a torch on the bar is placed, a helmet worn first, under water no flame
    sh = lambda own, **st: choose("shaft", own, dict(hands_busy=True, **st))
    assert sh(["Torch", "Placed Torch"])[1]["name"] == "Placed Torch", "digging: the torch is placed, not held"
    assert sh(["Torch", "Placed Torch", "Mining Helmet"])[1]["name"] == "Mining Helmet", "a helmet first: hands free, nothing used up"
    assert sh(["Torch", "Placed Torch"], under_water=True)[0] == "goal", "under water: no flame burns"
    assert sh(["Torch"])[0] == "goal", "only a held torch and the hand busy: not met"
    print("means selftest: ALL OK"); return True


if __name__ == "__main__":
    if sys.argv[1:2] == ["selftest"]: sys.exit(0 if selftest() else 1)
    for m in MEANS: print(f"{m['name']:18} {m['kind']:22} light {m['light']:<5} {'hand' if m['hand'] else 'free':5} {m['seconds'] or '-'!s:>5} s  {m['get']}")
