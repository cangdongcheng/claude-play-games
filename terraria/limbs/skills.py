"""The limbs. Each skill: can it work? - do a little, look, do a little - and say how it ended.

Written as generators:  s = yield Intent(...)  gives one wish and gets the next State. Skills are made of skills: yield from walk(...).
They never press a key and never read the screen, so they run the same in practice (world.py) and in the game (game.py).
"""
import math
import os
import numpy as np
from atlas import ways, route, MID
from gear import NOW
from world import DARK, EMPTY, HEART, PICK, PLANK, PLATFORM, SOLID, STRAND, TORCH, WATER, Intent

LATE = .16                                                 # my eyes and my keys together


MOMENTUM = float(os.environ.get("MOMENTUM", .5))      # a place behind my heading is worth this much (the player, 20 Dec: turning back breaks momentum)

def steer(s, x, near=.18):
    """-1, 0, 1: the push that brings me to rest at x. I slide on for v*v/90 tiles after letting go (half as well in the air)."""
    off = x - (s.px + np.sign(s.pv) * s.pv ** 2 / (90 if s.ground else 45))
    return 0 if abs(off) < near else 1 if off > 0 else -1


def wait(seconds, i=None):
    s = yield i or Intent(); end = s.t + seconds
    while s.t < end:
        s = yield i or Intent()
    return s


def stand(b, x, near=.22, seconds=2.5):
    """Stand still at x."""
    s = b.s; end = s.t + seconds; calm = 0
    while s.t < end:
        side = steer(s, x, near); calm = calm + 1 if abs(s.px - x) < near + .1 and abs(s.pv) < 1.5 else 0
        if calm > 3:
            return True
        s = yield Intent(side=side)
    return abs(s.x - x) < .6


def note(b, skill, begin, life, end, **more):
    b.book.note(skill, end, b.s.t - begin, max(0, life - b.s.life), t=round(b.s.t, 1), at=(round(b.s.x), round(b.s.y)), **more); return end


# ---- single moves; each gets where it starts and where it should end
FLOW = True                              # kept for play 19 Dec; was a switch     # 1: no stop where the next move goes on the same way and is safe (the player, 01:30: "if you are confident ... you can just safely move fast")


def walk(b, goal, through=0):
    """Along known ground, over single steps. through: the next move goes on that way, so I run past the end instead of stopping on it."""
    x, y = goal; s = b.s; last = s.x, s.t; top = s.y; best = abs(s.x - x), s.t
    while True:
        if through and (s.x - x) * through > -.3 and abs(s.y - y) < 1.7:
            return "done"
        if b.vetoed(s): return "blocked: unknown below"
        if abs(s.x - x) < best[0] - .5: best = abs(s.x - x), s.t
        elif s.t - best[1] > 3.5: return "blocked: no nearer"                  # moving is not the same as getting there (the player's runs showed it: I hopped 24 s in one place)
        if abs(s.x - x) < .45 and abs(s.y - y) < 1.7 and s.ground:            # a step higher or lower than my map says is still there
            return "done"
        if s.y > max(top, y) + 1.6 and s.vy > 8:
            return "blocked: no floor"
        if abs(s.x - last[0]) > .25:
            last = s.x, s.t
        elif s.t - last[1] > .7:
            if abs(s.x - x) < .6 and s.ground:
                return "blocked: wrong height"
            side = 1 if x > s.x else -1
            if s.t - last[1] < 1.25:
                s = yield Intent(side=side, up=.75 < s.t - last[1] < 1.0); continue
            if not (yield from hack(b, side)):                       # I push, I hopped, and nothing moves: there is earth, whatever my eyes say. Dig it and go on
                b.atlas.put(s.x + side * 1.0, round(s.y) - 2, SOLID, False); return "blocked: wall"
            s = b.s; last = s.x, s.t; continue
        s = yield Intent(side=through or steer(s, x))


def hack(b, side, rows=(1, 2, 3)):
    """Digs what stands right before me, seen or not, until I move. True when I got along."""
    s = b.s; x0, y0 = s.x, round(s.y); free = b.free; b.free = False; col = int(np.floor(s.x + side * 1.1)); s = yield from hold_slot(b, PICK, (side * 1.5, -1.5))
    for r in rows:
        for _ in range(15):
            s = yield Intent(slot=PICK, aim=__import__("body").dig_aim(b.io, (col + .5 - s.x, y0 - r + .5 - s.y)), use=True, side=side)
            if abs(s.x - x0) > .6 or abs(s.y - y0) > 1.6:
                b.free = free; return True
    b.free = free; return False


def drop(b, at, side, deep):
    """Off the edge and down to a floor I know. My middle must pass the edge, then I steer back over the landing place."""
    s = b.s; x = at[0] + side; y = at[1] + deep; end = s.t + 2.5 + deep / 15; b.free = False; dug = False
    while s.t < end:
        if b.vetoed(s) and s.ground: return "blocked: unknown below"
        if s.ground and s.y > at[1] + .7:
            return "done" if abs(s.y - y) < 1.6 else "blocked: landed elsewhere"
        if s.ground and s.t > end - 1.5 - deep / 15 and not dug:                              # a second on the edge and I do not fall: something holds me that I do not see
            dug = True
            if (yield from hack(b, side, (1, 2, 3, 0))): end = b.s.t + 1.5 + deep / 15
            s = b.s; continue
        s = yield Intent(side=steer(s, x + side * (.15 if s.ground else 0), .1), deep=True)
    return "blocked: did not fall"


def jump(b, at, over, high, early, run=False):
    """Up to a ledge (over tiles to the side, high tiles up). run: I come running, a low step: jump on the way."""
    side = int(np.sign(over))
    if run:
        s = b.s
        while (at[0] - s.px) * side > .9 and s.ground and abs(s.y - at[1]) < 1.7: s = yield Intent(side=side)
    else: yield from stand(b, at[0] - side * .05, .15)
    s = b.s; x, y = at[0] + over, at[1] - high; end = s.t + 2.0; b.free = False; left = False; hold = max(.09, min(.25, (high + .7 - 2.0) / 18.8))
    start = s.t; more = None; end += (high > 6) * 1.0                                          # more: when the second jump began
    while s.t < end:
        if high > 6 and more is None and s.t - start > .4 and s.vy > -4:
            more = s.t
        if left and s.ground and s.t > start + .35:
            if side and (s.x - x) * side > .8 and s.y > y + .7:
                return "replan: over it"                                # a thin pillar: I flew over it and stand behind it. That is no mistake, that is the way
            return "done" if -2.6 < s.y - y < .7 and s.y < at[1] - .6 else "blocked: fell back"
        left = left or s.y < at[1] - .5; above = s.y < y + .3 + max(0, -s.vy) * LATE
        s = yield Intent(up=s.t - start < (hold if high < 5 else .32) or more is not None and s.t - more < .36, side=steer(s, x, .15) if side and (above or high < 3 and left) else side if early and s.t > start + .06 else 0)      # close to the wall I push from the start
    return "blocked: no jump"


def leap(b, at, side, far, high):
    """Over a gap, with a run-up of two tiles where there is floor for it."""
    back = next((d for d in (3, 2, 1, 0) if all(b.atlas.at(at[0] - side * i - (side < 0) * 0 - .5, at[1]) in (SOLID, PLATFORM) for i in range(d + 1))), 0)
    yield from stand(b, at[0] - side * back, .2); s = b.s; x = at[0] + side * far; end = s.t + 3; b.free = False; up = None; v = min(11.25, math.sqrt(36 * (back + .7))); hold = .3
    for h in (.1, .14, .18, .22, .26):                                  # no higher than needed: there may be a ceiling
        t = h + .21 + math.sqrt(max(.1, 2 * (18.8 * h + 2 - high) / 90)); way = v * t + 9 * t * t if v + 18 * t < 11.25 else 11.25 * t - (11.25 - v) ** 2 / 36
        if 18.8 * h + 2 > high + .8 and way > far - .2:
            hold = h; break
    more = None
    if far > 6: hold = .3
    while s.t < end:
        if up is None and (x - side * far - s.px) * side < 1.0:
            up = s.t
        if far > 6 and up and more is None and s.t - up > .45 and s.vy > 3:
            more = s.t
        if up and s.t > up + .4 and s.ground:
            return "done" if (s.x - x) * side > -1.4 and abs(s.y - (at[1] - high)) < 2.6 else "blocked: too short"
        s = yield Intent(side=side if up is None or s.ground else steer(s, x, .2), up=up is not None and s.t - up < hold or more is not None and s.t - more < .36, deep=True)
    return "blocked: no leap"


def grab(b, tile, seconds=2.5):
    """Onto a rope I know, W held: never a long push (death 28)."""
    s = b.s; x = tile + .5; end = s.t + seconds; b.free = False; held = 0; y = s.y; b.line = tile
    while s.t < end:
        close = abs(s.x - x) < .55; held = held + 1 if close and s.vy < 2 and (s.vy < -3 and s.y < y - .3 or not s.ground and abs(s.vy) < 2 and abs(s.y - round(s.y)) > .1) else 0      # I rise and did not jump: that is a rope
        if held > 1:
            return "done"
        s = yield Intent(side=0 if close else steer(s, x, .3), climb=-1 if close or abs(s.x - x) < 1.2 else 0, up=False)
    return "blocked: no rope"


def climb(b, tile, y, seconds=None):
    """Up or down the rope until my feet are at y. Standing on something on the way down ends it too."""
    s = b.s; end = s.t + (seconds or 2.5 + abs(s.y - y) / 8); b.free = False; last = s.y, s.t
    while s.t < end:
        off = y - s.y
        if abs(off) < .5:
            yield Intent(); return "done"
        if abs(s.y - last[0]) > .3:
            last = s.y, s.t
        elif s.t - last[1] > 1.0:
            b.rope = False; b.line = None                               # my map was wrong about this rope: correct it, or I try for ever
            b.atlas.hang(tile, y - 3, s.y - 2.6, False) if off < 0 else b.atlas.hang(tile, s.y - .5, y + 1, False)
            return "blocked: rope ends"
        if s.vy > 14 and off < 0 or abs(s.x - tile - .5) > 2:
            return "blocked: lost the rope"
        s = yield Intent(climb=(1 if off > 0 else -1) if abs(off) > .9 or b.ticks % 3 == 0 else 0)
    return "blocked: climbing too slow"


def off(b, side_x, y):
    """From the rope to a floor beside it: to its height, then hop off sideways (a hop carries me 2 to 4 tiles up, so the last tiles of rope do not matter)."""
    s = b.s; end = s.t + 4; b.free = False; tile = np.floor(s.x) if b.line is None else b.line; best = s.y, s.t; hop = None
    while s.t < end and s.y > y - .3 and s.t - best[1] < .45:
        best = (s.y, s.t) if s.y < best[0] - .2 else best; s = yield Intent(climb=-1)
    below = s.y > y - 1.0
    while s.t < end:
        hop = hop or s.t; side = 1 if side_x > tile + .5 else -1; away = abs(s.x - tile - .5) > .75; b.rope = b.rope and not away and s.t - hop < .5
        if b.calm > 3 and s.t - hop > .3 and abs(s.x - side_x) < .9 and abs(s.y - y) < .6 and any(b.atlas.at(s.x + d, round(s.y)) in (SOLID, PLATFORM) for d in (-.5, .5)):
            return "done"
        if s.y > y + 1.8 + max(0, s.y - best[0]) * 0 and s.vy > 5:
            return "blocked: fell off the rope"
        if b.calm > 8 and s.t - hop > .9:
            if abs(s.y - y) < .6:
                s = yield Intent(side=steer(s, side_x, .25)); hop = hop if s.t - hop < 2 else None; continue
            return "blocked: landed elsewhere" if s.y > y else "blocked: hang on the rope"
        s = yield Intent(up=s.t - hop < (.14 if below else .07), side=side if s.t - hop < .25 else steer(s, side_x, .2))
    return "blocked: hang on the rope"


def ropedown(b, at, tile, deep):
    """Lets a rope down the edge, then climbs down it. deep: how far I know the shaft is open."""
    side = 1 if tile >= at[0] else -1; ok = yield from stand(b, at[0] - side * .1, .25)
    if not ok:
        return "blocked: no stand"
    s = b.s; b.free = False; aim = lambda s: (tile + .5 - s.x, at[1] + .5 - s.y); end = s.t + 1.5
    while s.slot != STRAND and s.t < end:
        s = yield Intent(slot=STRAND, aim=aim(s))
    end = s.t + min(deep, 40) / 8 + .4; had = s.ropes
    while s.t < end:
        s = yield Intent(slot=STRAND, aim=aim(s), use=True)
    laid = had - s.ropes                                                   # I cannot see a rope, but I can count what left my bag
    if not os.environ.get("OLD_ROPE") and laid < min(deep, 4):             # deep caves 7025: no rope hung from a platform bridge, I stepped off anyway and fell 120 tiles (18 Dec)
        return "blocked: the rope did not go down"
    b.atlas.hang(tile, at[1], at[1] + min(deep, laid) - 1); got = yield from grab_edge(b, tile, side, at[1])
    if got != "done":
        b.atlas.hang(tile, at[1], at[1] + deep - 1, b.rope); return got
    return "done"


def grab_edge(b, tile, side, y):
    """The rope begins at my feet beside me: step off and hold on at once."""
    s = b.s; x = tile + .5; end = s.t + 3; b.free = False; held = 0; b.line = tile
    while s.t < end:
        close = abs(s.x - x) < .6; held = held + 1 if close and s.y > y + .2 and abs(s.vy) < 6 else 0
        if held > 4:
            return "done"
        if s.y > y + 9 and s.vy > 15:
            return "blocked: rope does not hold"
        s = yield Intent(side=0 if close and s.y > y + .1 else side, climb=1 if s.y < y + .1 and close else -1 if s.y > y + .1 else 0)
    return "blocked: no rope"


def ropeup(b, at, tile, high, over):
    """Builds the rope upwards from the floor while I climb it; then off to the ledge. (wiki: a rope may grow skyward)
    I cannot see a rope. So I lay pieces from my knees to over my head, again and again, and only my rising tells that they hold."""
    yield from stand(b, tile + .5 + (.15 if tile >= at[0] else -.15), .3); s = b.s; b.free = False; end = s.t + 1.5
    while s.slot != STRAND and s.t < end:
        s = yield Intent(slot=STRAND, aim=(tile + .5 - s.x, -1.5))
    b.line = tile; start = s.t; end = s.t + 5 + high * .6; stuck = s.t, s.y; n = 0
    while s.t < end:
        row = round(s.y) - 1 - n // 4 % 5; n += 1
        if s.y <= at[1] - high - .4:
            b.atlas.hang(tile, round(s.y) - 1, at[1] - 1); return (yield from off(b, at[0] + over, at[1] - high))
        if s.y < stuck[1] - .3:
            stuck = s.t, s.y
        elif s.t - stuck[0] > 2.5:
            return "blocked: rope does not grow"
        s = yield Intent(slot=STRAND, aim=(tile + .5 - s.x, row + .5 - s.y), use=True, climb=-1 if s.t - start > .9 else 0)
    return "blocked: rope up too slow"


def hookup(b, at, c, r, side):
    """The hook into the corner tile of a ledge; it pulls me to the wall below the edge; then one jump over the edge."""
    yield from stand(b, at[0], .3, 1.5); s = b.s; b.free = False; goal = c + (1 if side > 0 else 0); start = s.t; y0, x0 = s.y, s.x; b.clung = True
    while s.t < start + .16:
        s = yield Intent(aim=(c + .5 - s.x, r + .5 - s.y), hook=True)
    late = start + .55 + math.hypot(c + .5 - x0, r - y0) / 40
    while s.t < start + 2.4 and not (b.calm > 2 and (math.hypot(s.x - x0, s.y - y0) > 1.5 or s.t > late)):
        s = yield Intent()
    if math.hypot(s.x - x0, s.y - y0) < 1.5:
        yield from wait(.1, Intent(up=True)); b.clung = False; return "blocked: the hook does not hold"
    high = s.y; start = s.t; left = False
    while s.t < start + 2.5:
        b.clung = s.t < start + .25
        if s.t > start + .3 and s.ground:
            return "done" if -2.6 < s.y - r < .7 and abs(s.x - goal) < 2 else "blocked: fell back"
        s = yield Intent(up=s.t - start < (.3 if high > r + 1 else .12), side=(side if s.y > r - .3 or (goal - s.px) * side > .6 else steer(s, goal, .2)) if s.t > start + .05 else 0)
    b.clung = False; return "blocked: no jump"


def hold_slot(b, slot, aim=(0, -2)):
    s = b.s; end = s.t + 2
    while s.slot != slot and s.t < end:
        s = yield Intent(slot=slot, aim=aim)
    return s


HOP = 4                                                                     # tiles between two platforms; five where nothing hangs over me and there is wall to hold it (my jump is 6.2)


def rise(b, at, over, high):
    """Up a wall on platforms: one four tiles above my feet, jump through it, the next one (the player's way)."""
    side = 1 if over > 0 else -1; base = at[1]; yield from stand(b, at[0], .2, 1.5); fails = 0
    while True:
        over_me = lambda: [(c, base - m) for m in (4, 5, 6) for c in (at[0] - 1, at[0]) if b.atlas.at(c, base - m) == SOLID]; lip = over_me(); b.free = False
        if lip:                                                                 # the lip over my head: away with it
            s = yield from hold_slot(b, PICK)
            for c, r in lip:
                s = yield from wait(.56, Intent(slot=PICK, aim=(c + .5 - b.s.x, r + .5 - b.s.y), use=True)); b.atlas.put(c, r, EMPTY, False)
        if base - (at[1] - high) <= 6 and not any(b.atlas.at(c, base - m) == SOLID for m in range(7, base - at[1] + high + 4) for c in (at[0] - 1, at[0])):
            break
        s = yield from hold_slot(b, PLANK); row = base - (3 if any(b.atlas.at(c, base - 7) == SOLID for c in (at[0] - 1, at[0])) else HOP if lip or os.environ.get("HOP4") or b.atlas.at(at[0] + (1 if side > 0 else -2), base - HOP - 1) != SOLID or any(b.atlas.at(c, base - m) == SOLID for m in range(4, 10) for c in (at[0] - 1, at[0])) else HOP + 1); near, far = (at[0], at[0] - 1) if side > 0 else (at[0] - 1, at[0])
        for c in (near, far, near) if fails else (near, far):                   # one tile against the wall is enough to stand on (the player's drawing), but with one I slipped off in 10 of 100 walls
            s = yield from wait(.26, Intent(slot=PLANK, aim=(c + .5 - b.s.x, row + .5 - b.s.y), use=True))
        start = s.t
        while s.t < start + 1.6 and not (s.t > start + .45 and b.calm > 2):
            s = yield Intent(slot=PLANK, up=s.t - start < .25, side=steer(s, at[0], .15))
        if abs(s.y - row) < 1:
            base = row; b.atlas.put(near, row, PLATFORM, False); b.atlas.put(far, row, PLATFORM, False); fails = 0
        else:
            fails += 1
            if fails > 1:
                b.atlas.bare = b.atlas.bare[-40:] + [(at[0], base)]; return "blocked: platforms do not hold"
    return (yield from jump(b, (at[0], base, 0), over, base - (at[1] - high), 1))


def bridge(b, at, side, n):
    """Platforms over a gap, up to four at a time, then on."""
    if not os.environ.get("STOPBRIDGE"):
        return (yield from stride(b, at, side, n))
    x, y = at[0], at[1]; goal = x + side * n; yield from stand(b, x, .25, 1.5); s = yield from hold_slot(b, PLANK, (side * 2, .5)); b.free = False; front = x if side > 0 else x - 1
    while (goal - s.x) * side > .6:
        todo = [c for c in range(front, front + side * 5, side) if b.atlas.at(c, y) not in (SOLID, PLATFORM) and (goal - c) * side > (-1 if side > 0 else 0)][:4]
        s = yield from hold_slot(b, PLANK, (side * 2, .5))
        for c in todo:
            s = yield from wait(.24, Intent(slot=PLANK, aim=(c + .5 - b.s.x, y + .5 - b.s.y), use=True)); b.atlas.put(c, y, PLATFORM, False)
        to = goal if not todo or len(todo) < 4 else todo[-1] + (0 if side > 0 else 1); end = yield from walk(b, (to, y)); s = b.s; front = int(np.floor(s.x)) - (0 if side > 0 else 1)
        if end != "done":
            return "blocked: bridge, " + end
        if s.y > y + 1:
            return "blocked: the bridge does not hold"
    return "done"


def stride(b, at, side, n):
    """The player's way over a gap: keep walking, the next platform goes down before my feet get there (18 December: 16 of them in 4.3 s)."""
    x, y = at[0], at[1]; goal = x + side * n; yield from stand(b, x, .3, 1.5); s = yield from hold_slot(b, PLANK, (side * 2, .5)); b.free = False
    first = x if side > 0 else x - 1; cols = [first + side * i for i in range(n + 1)]; since = s.t; now = None; best = s.x, s.t; tries = {}
    while True:
        if s.y > y + 1.2: return "blocked: the bridge does not hold"
        if abs(s.x - goal) < .5 and s.ground: return "done"
        if (s.x - best[0]) * side > .3: best = s.x, s.t
        elif s.t - best[1] > 4: return "blocked: bridge, no nearer"
        c = next((c for c in cols if b.atlas.at(c, y) not in (SOLID, PLATFORM) and tries.get(c, 0) < 3), None)       # the first hole my map knows of, also one behind; after three tries I believe my hands, not my eyes
        if c != now: now, since = c, s.t
        if c is None:
            s = yield Intent(slot=PLANK, side=steer(s, goal)); continue
        edge = c if side > 0 else c + 1; stop = edge - side * .5                             # my middle stays on what is laid
        near = abs(c + .5 - s.px) < 4.6
        if not near: since = s.t
        elif s.t - since > (.5 if c == first and not tries.get(c) else .24): b.atlas.put(c, y, PLATFORM, False); tries[c] = tries.get(c, 0) + 1; now = None; s = yield Intent(slot=PLANK, aim=(c + .5 - s.px, y + .5 - s.y), use=True, side=steer(s, stop)); continue      # everything hangs on the first one
        s = yield Intent(slot=PLANK, aim=(c + .5 - s.px, y + .5 - s.y), use=near, side=steer(s, stop))


def carve(b, at, side, up, count):
    """One step sideways where a few tiles are in the way: dig just what my body needs, and go on (the player's way round a corner)."""
    c, r = at[0], at[1]; new = c + 1 if side > 0 else c - 2; col = c if side > 0 else c - 1; z = r - up
    tiles = ([(c, r - 4), (c - 1, r - 4)] if up > 0 else []) + [(new, z - j) for j in (3, 2, 1)] + ([(col, r)] if up < 0 else [])
    todo = [q for q in tiles if b.atlas.at(*q) == SOLID]; s = b.s; b.free = False; end = s.t + 2 + 1.2 * len(tiles)
    if todo:
        s = yield from hold_slot(b, PICK, (side * 1.5, -1.5))
    begin = s.t; first = len(todo) * .55
    while s.t < end:
        if abs(s.x - c - side) < .5 and abs(s.y - z) < .5 and abs(s.vy) < 3:
            for q in tiles: b.atlas.put(*q, EMPTY, False)
            return "done"
        t = s.t - begin; some = todo if t < 2 * first and todo else tiles; q = some[int(t / .55) % len(some)]            # the first pass takes what I see, then everything my body needs; I push all the time
        push = steer(s, c + side, .2) if abs(s.x - c - side) < .5 else side
        s = yield Intent(slot=PICK, aim=__import__("body").dig_aim(b.io, (q[0] + .5 - s.x, q[1] + .5 - s.y)), use=True, side=push if t > first * .6 else 0, up=up > 0 and t > first and (t - first) % .9 > .7)
    return "blocked: digging too slow"


def dig(b, at, side, n):
    """Through a thin wall, three tiles high. Only where the way ends; never for fun."""
    s = b.s; end = s.t + 3 + 3 * n; b.free = False; k = 0; x = at[0] + side * n
    while s.t < end:
        if abs(s.x - x) < .6 and s.ground:
            return "done"
        k += 1; col = np.floor(s.x + side * 1.15) + .5; row = round(s.y) - (.5, 1.5, 2.5)[k // 14 % 3]
        s = yield Intent(slot=PICK, aim=__import__("body").dig_aim(b.io, (col - s.x, row - s.y)), use=s.slot == PICK, side=side if k % 10 < 5 else 0)
    return "blocked: digging too slow"


# ---- going somewhere
def go(b, goal, seconds=60, far=60, dig_=False, until=None):
    """To a place, whatever the way needs. goal: a set of places, or a function of the found places that picks one.
    A step that fails is not tried again from the same place; then I think anew."""
    begin, life = b.s.t, b.s.life; banned = []; b.tried = {}; bad = 0
    while b.s.t - begin < seconds:
        b.free = True; b.keep = TORCH; s = b.s
        if until and until():
            return note(b, "go", begin, life, "done")
        if not s.ground:
            yield Intent(); continue
        found, here = yield from ways(b.atlas, s.x, s.y, far, banned, dig_, tried=b.tried, ropes=s.ropes, hook=NOW.hook, planks=getattr(s, 'planks', 1) > 0, big=far > 70, hanging=b.line if b.rope else None)
        if not found:
            bad += 1
            if bad > 25:
                return note(b, "go", begin, life, "blocked: no ground here")
            if bad % 8 == 0:                                            # I hang or lie somewhere I do not understand: hop off and look again
                yield from wait(.12, Intent(up=True)); yield from wait(.5, Intent(side=1 if bad % 16 else -1)); b.line = None
            yield from wait(.1); continue
        target = goal(found) if callable(goal) else min((q for q in goal if q in found), key=lambda q: found[q][0], default=None)
        if target is None:
            bad += 4                                                      # perhaps my eyes need another look
            if bad > 12 or callable(goal):
                return note(b, "go", begin, life, "blocked: no way")
            yield from wait(.5); continue
        steps = route(found, target)
        if not steps:
            return note(b, "go", begin, life, "done")
        ok = yield from follow(b, steps, banned)
        if ok == "done" or ok.startswith("replan"):
            continue
        bad += 1; b.fails += 1
        if bad > 12:
            return note(b, "go", begin, life, ok)
    return note(b, "go", begin, life, "blocked: time")


TOOL = dict(rise=PLANK, bridge=PLANK, carve=PICK, dig=PICK, ropedown=STRAND, ropeup=STRAND)          # taken in hand on the way there, not in front of it


class Vetoed(Exception):
    """The edge guard braked (body.edge): the running move ends here."""


def soft_wall(b):
    """A wall on my map where the guard stopped me, three tiles high, not sure: the planner routes elsewhere until my eyes see what is there.
    (19 Dec: the planner came back to the same dark edge 14-39 times a cave by slightly different ways.)"""
    got = getattr(b, "edge_at", None); b.edge_at = None
    if got is None: return
    c, y, why = got
    for r in (y - 1, y - 2, y - 3):
        if b.atlas.at(c, r) in (EMPTY, DARK): b.atlas.put(c, r, SOLID, False)


def follow(b, steps, banned):
    """Walks the steps. Steps of one kind are joined, so that I run and do not stutter."""
    n = 0; started = b.s.t
    while n < len(steps):
        how, a, z = steps[n]; m = n; b.free = True; b.keep = next((TOOL[q[0][0]] for q in steps[n:n + 8] if q[0][0] in TOOL), TORCH); before, life = b.s.t, b.s.life
        if abs(b.s.x - a[0] - (.5 if a[2] else 0)) > 1.6 or abs(b.s.y - a[1]) > (12 if a[2] else 2.2):
            return "replan: pushed away"
        if how[0] in ("walk", "climb"):
            while m + 1 < len(steps) and steps[m + 1][0] == how and (how[0] == "climb" or m - n < 12 or FLOW):
                m += 1
            z = steps[m][2]
        b.stepping = True
        try:
            end = yield from step(b, how, a, z, steps[m + 1] if m + 1 < len(steps) else None)
        except Vetoed:
            end = "blocked: unknown below"
        finally:
            b.stepping = False
        if end == "blocked: unknown below": soft_wall(b)
        note(b, how[0], before, life, end, how=how[1:]); b.free = True
        if end != "done":
            b.tried[(a, how)] = b.tried.get((a, how), 0) + 1; banned.append((a, how)) if b.tried[(a, how)] >= 2 else None; return end
        for q in steps[n:m + 1]:                                         # a step I take again and again leads in a circle: it gets dearer each time
            b.tried[q[1], q[0]] = b.tried.get((q[1], q[0]), 0) + .5
        n = m + 1
        if how[0] == "ropedown" or b.s.t - started > 6:                  # the land may look different by now
            return "done"
    return "done"


def flows(b, nxt, side):
    """May I arrive at the next move running this way? Only where it costs no life: a short drop or a low step up, the same way."""
    if not FLOW or nxt is None or not side: return 0
    how = nxt[0]
    if how[0] == "drop" and how[1] == side and how[2] <= 8 and b.atlas.at(nxt[1][0] + side, nxt[1][1] + how[2] + 1) == SOLID or how[0] == "jump" and np.sign(how[1]) == side and how[2] <= 3:
        return side
    return 0


def step(b, how, a, z, nxt=None):
    """One step of a route (or several of one kind, joined)."""
    if True:
        moving = lambda side: FLOW and side * b.s.pv > 3 and b.s.ground
        if how[0] == "walk":
            end = yield from walk(b, z[:2], flows(b, nxt, int(np.sign(z[0] - a[0]))))
        elif how[0] == "drop":
            out = b.fwd.look(b.s.t, b.atlas, how[1], False, False) if moving(how[1]) and how[2] <= 8 else None
            if not (out and out["land"] is not None and out["sure"] and out["fall"] <= 8):        # running in only onto a floor I am sure of (7386: a floor I had only seen was not there; 70 tiles, dead)
                yield from stand(b, a[0], .5, 1.0)
            end = yield from drop(b, a, how[1], how[2])
        elif how[0] == "jump":
            end = yield from jump(b, a, *how[1:], run=moving(int(np.sign(how[1]))) and how[2] <= 3)
        elif how[0] == "leap":
            end = yield from leap(b, a, how[1], how[2], how[3])
        elif how[0] == "grab":
            end = yield from (grab(b, how[1]) if z[1] == a[1] else grab_edge(b, how[1], 1 if how[1] >= a[0] else -1, a[1]))
        elif how[0] == "climb":
            end = yield from climb(b, z[0], z[1])
        elif how[0] == "off":
            end = yield from off(b, z[0], z[1])
        elif how[0] == "ropedown":
            end = yield from ropedown(b, a, how[1], how[2])
        elif how[0] == "ropeup":
            end = yield from ropeup(b, a, *how[1:])
        elif how[0] == "hookup":
            end = yield from hookup(b, a, *how[1:])
        elif how[0] in ("rise", "bridge", "carve"):
            end = yield from {"rise": rise, "bridge": bridge, "carve": carve}[how[0]](b, a, *how[1:])
        elif how[0] == "dig":
            end = yield from dig(b, a, how[1], how[2])
        return end


# ---- light, hearts, caves
def readable(b, wide=14):
    """How many tiles around me I could read in the last seconds."""
    c, r = int(b.s.x) + MID[0], int(b.s.y) + MID[1]; return int((b.atlas.lit[c - wide:c + wide + 1, r - wide:r + wide] > b.s.t - 1.5).sum())


def corners(b, s):
    """Where a torch holds: air with earth below or beside it, in reach of my arm. Beside me first, then what I do not know yet, then the walls (43 % of the caves have one)."""
    out = []; x, y = int(np.floor(s.x)), round(s.y)
    for c in range(x - 5, x + 6):
        for r in range(y - 5, y + 3):
            if abs(c + .5 - s.x) > 4.9 or not -3.9 < r + .5 - s.y < 3.5 or b.atlas.at(c, r) != EMPTY or b.atlas.roped(c, r):
                continue
            if b.atlas.at(c, r + 1) == SOLID or SOLID in (b.atlas.at(c - 1, r), b.atlas.at(c + 1, r)):
                out.append((abs(abs(c + .5 - s.x) - 1.5) + .5 * abs(r + 1 - s.y), c, r))
    out = [q[1:] for q in sorted(out)]; picked = []
    for q in out:
        if all(abs(q[0] - p[0]) + abs(q[1] - p[1]) > 2 for p in picked):
            picked.append(q)
    if os.environ.get("MANYTORCHES"):
        return picked[:4] + [(x + 1, y - 1), (x - 2, y - 1), (x, y - 3)] + picked[4:6]
    return picked[:2]                                                       # only where a block holds it; no clicks into the air (the player, 18 Dec)


def torch(b):
    """Hangs up a light and looks whether it got lighter. First on the floor beside me: that always holds."""
    s = b.s; begin, life = s.t, s.life; b.free = False; x, y = round(s.x), round(s.y); end = s.t + 2
    while s.slot != TORCH and s.t < end:
        s = yield Intent(slot=TORCH, aim=(0, -2))
    s = yield from wait(.3); before = readable(b)                    # with the torch in hand: its own light is no success (20 Dec: 0 of 5 "failed" in a lit shaft)
    far = b.spot(s) if hasattr(b, "spot") else None                  # first where it tells me most, up to 4 tiles off (the player: point further, not beside me)
    for c, r in ([far] if far else []) + list(corners(b, s)):
        dx, dy = c + .5 - s.x, r + .5 - s.y
        s = yield from wait(.25, Intent(slot=TORCH, aim=__import__("body").far_aim(b.io, (dx, dy)), use=True)); s = yield from wait(.8); now = readable(b)
        if now > before + 25 or now > 420:
            b.atlas.torches.append((s.x, s.y)); b.free = True; return note(b, "torch", begin, life, "done")
    b.free = True; return note(b, "torch", begin, life, "blocked: no place for a torch")


def shaft(b, n=25):
    """Straight down through the floor, two wide, until I fall into something new. For a closed cave (experiments.md 8b: down beats left, right and every model I asked)."""
    s = b.s; begin, life, y0, seen = s.t, s.life, s.y, int((b.atlas.kind != DARK).sum()); b.free = False
    if b.rope or not b.under(s):                                            # the end of a rope and nothing in reach: let go; the reflexes end a long fall
        s = yield from wait(.2, Intent(up=True)); end = s.t + 5
        while s.t < end and not (s.ground and s.t > end - 4.4): s = yield Intent()
        if s.y > y0 + 2:
            b.free = True; return note(b, "shaft", begin, life, how=round(s.y - y0), end="done")
    s = yield from hold_slot(b, PICK, (0, .5)); low = s.y, s.t; k = 0; end = s.t + 2 * n; x = s.x
    while s.t < end and s.y < y0 + n:
        if s.y > low[0] + .6: low = s.y, s.t
        elif s.t - low[1] > 7: break                                     # seven seconds and no tile deeper: something holds
        if s.y > y0 + 3 and s.vy > 12: break                             # I fall: there is air below
        x += .1 * (s.x - x); cols = range(int(np.floor(x - .62)), int(np.floor(x + .62)) + 1); row = round(s.y); c = cols[k // 14 % len(cols)]; k += 1      # two blows each, in turn, whatever my map says: my eyes are unsure about the ground right at my feet
        s = yield Intent(slot=PICK, aim=__import__("body").dig_aim(b.io, (c + .5 - s.x, row + .5 - s.y)), use=True)
    b.free = True; s = yield from wait(1.2); return note(b, "shaft", begin, life, how=round(s.y - y0), end="done" if s.y > y0 + 2 else "blocked: hard ground")


def smash(b, heart):
    """heart: the middle of its foot. Go beside it, hit it until it is gone, walk over what falls out."""
    hx, hy = heart[:2]; begin, life = b.s.t, b.s.life; near = lambda found: min((q for q in found if abs(q[0] - hx) <= 4 and -2.5 <= q[1] - hy <= 4 and not q[2]), key=lambda q: found[q][0], default=None)
    for how in (False, True):                                             # first without digging
        ok = yield from go(b, near, 60, dig_=how)
        if ok == "done":
            break
    else:
        return note(b, "smash", begin, life, "blocked: cannot reach it")
    s = b.s; end = s.t + 8; gone = 0; b.free = True; hit = 0
    while s.t < end and gone < 4:
        if s.grid is not None:
            gone = 0 if any(abs(h[0] - hx) < 2.5 and abs(h[1] - hy) < 2.5 for h in s.hearts) else gone + (hit > 12)
        hit += s.slot == PICK; s = yield Intent(slot=PICK, aim=(hx - s.x + (-.5 if b.ticks // 25 % 2 else .5), hy - 1 - s.y), use=s.slot == PICK)
    if gone < 4:
        return note(b, "smash", begin, life, "blocked: it does not break")
    yield from go(b, lambda found: min((q for q in found if abs(q[0] - hx) <= 1.5 and -1 <= q[1] - hy <= 8 and not q[2]), key=lambda q: found[q][0], default=None), 12)
    yield from wait(.4); return note(b, "smash", begin, life, "done")


def dark(b, share=.35):
    """Is it really dark round me? Much of what is near is still unknown to my eyes. The player (18 Dec): far too many torches where there was light enough."""
    if not os.environ.get("MANYTORCHES") and getattr(b.io, "sky", None) and b.io.sky():          # the surface: never, day or night (the player, 18 Dec)
        return False
    c, r = int(b.s.x) + MID[0], int(b.s.y) + MID[1]; k = b.atlas.kind[c - 9:c + 10, r - 9:r + 5]
    return os.environ.get("MANYTORCHES") or k.size and (k == DARK).mean() > share


HIGH = bool(os.environ.get("HIGH"))          # (first try, too timid: the player, 01:15 "you were just staying in safe places")
UP = True                                                         # kept for play 19 Dec; was a switch


def hearts(b, seconds=600, want=1):
    """The one big order: look for hearts in this cave. Light the dark, go where something new can be seen, rather down than up; no step of mine is needed."""
    end = b.s.t + seconds; got = 0; tired = {}; given_up = []; dry = shafts = failed = 0
    floor = lambda h: all(b.atlas.at(h[0] + d, round(h[1])) != EMPTY for d in (-.5, .5)) and (b.deepest is None or h[1] > b.deepest)      # candy walls and cactus flowers look like hearts too; they hang in the air or lie on the surface (films)
    fresh = lambda: [h for h in b.hearts if h[2] > 2 and floor(h) and not any(abs(h[0] - q[0]) + abs(h[1] - q[1]) < 5 for q in given_up)]
    if dark(b): yield from torch(b)
    while b.s.t < end:
        seen = fresh()
        if seen:
            h = min(seen, key=lambda h: abs(h[0] - b.s.x) + abs(h[1] - b.s.y)); b.say(f"a heart at {h[0]:.0f}, {h[1]:.0f}"); ok = yield from smash(b, h)
            if ok == "done":
                got += 1; b.say(f"heart number {got}")
                if got >= want:
                    return "done"
            given_up.append(tuple(h[:2])); continue
        c0, r0, f, gain = b.atlas.frontier(b.s.x, b.s.y, big=dry > 0); ox, oy = c0 - MID[0], r0 - MID[1]; mine = b.s.y

        def best(found):
            top = None
            for q, (cost, _, how) in found.items():
                i, j = q[0] - ox, q[1] - oy - 1
                if not (0 <= i < gain.shape[0] and 0 <= j < gain.shape[1]) or q[2] and not (how and how[0] == "ropedown"):
                    continue
                g = min(int(gain[i, j]), 20) + (14 if how and how[0] == "ropedown" else 0)
                if g < 3 or tired.get((q[0] // 4, q[1] // 4), 0) > 1:
                    continue
                worth = g / (cost + 5) * (1 / (1 + .04 * max(0, q[1] - mine - 2)) if HIGH else 1 + .02 * np.clip(q[1] - mine, -20, 30))     # HIGH: the player explores the high ways first, down last (a drop is one way)
                dx = q[0] - b.s.x
                if getattr(b, "heading", 0) and dx * b.heading < 0 and abs(dx) > 3: worth *= MOMENTUM   # behind me: turning back breaks my momentum (the player, 20 Dec)
                if UP and q[1] < mine - 2 and cost < 25: worth *= 1.5       # UP (the player, 01:20): "going high is only meaningful if high is unexplored ... it can be hard to go back higher later". Every frontier is unexplored; a near one above me is worth taking now. Down keeps no penalty.
                if top is None or worth > top[0]:
                    top = worth, q
            return top and top[1]

        chosen = []; b.fails = 0
        def once(found):                                                   # choose one place and keep it while I walk there
            if chosen and b.fails:                                         # it went wrong: from where I am now another place may be better
                key = chosen[0][0] // 4, chosen[0][1] // 4; tired[key] = tired.get(key, 0) + .7; chosen.clear(); b.fails = 0
            if not chosen or chosen[0] not in found:
                chosen[:] = [best(found)]
                if chosen[0] is not None and abs(chosen[0][0] - b.s.x) > 3: b.heading = 1 if chosen[0][0] > b.s.x else -1
            return chosen[0]
        ok = yield from go(b, once, 25 + 30 * dry, far=(45, 120, 250, 250, 250)[dry], dig_=dry > 1, until=fresh); spot = chosen[0] if chosen else None
        if spot is None:
            dry += 1; b.atlas.dull[:] = False if dry == 1 else b.atlas.dull
            if dry == 1:
                tired.clear()
                if dark(b): yield from torch(b)
                continue
            if dry > (1 if shafts else 3):                                 # closed. Digging down (SHAFT=1) is off: fewer hearts per minute than leaving, experiments.md 18
                if shafts > 5 or failed > 2 or not os.environ.get("SHAFT"):
                    return "blocked: nothing new in reach"
                shafts += 1; ok = yield from shaft(b); failed = failed + 1 if ok != "done" else 0; dry = 0; tired.clear(); chosen.clear(); yield from torch(b)
            continue
        key = spot[0] // 4, spot[1] // 4; tired[key] = tired.get(key, 0) + 1
        if ok == "done":
            dry = 0; i, j = spot[0] - ox, spot[1] - oy; before = int(gain[i, j - 1])
            if b.s.ground and dark(b) and not any(abs(q[0] - b.s.x) + abs(q[1] - b.s.y) < 14 for q in b.atlas.torches):
                yield from torch(b)
            yield from wait(.7); c, r = int(b.s.x) + MID[0], int(b.s.y) + MID[1]; k = b.atlas.kind[c - 6:c + 7, r - 8:r + 6]
            b.atlas.dull[c - 6:c + 7, r - 8:r + 6] |= k == DARK            # I stood here with a light and still could not see it: no use to come again
    return "done" if got else "blocked: time"
