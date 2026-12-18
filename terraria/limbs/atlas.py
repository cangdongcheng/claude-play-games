"""What I know about the land, and ways through it.

atlas = Atlas(); atlas.see(state)      every reading of the ground reader goes in; a tile is what most readings say
atlas.feel(state)                      my body knows better than my eyes: where I am is no earth, what I stand on is no air
yield from ways(atlas, x, y)           every place I can reach from here, with its cost in seconds (it yields, so the body never waits for a thought)

A place is (c, r): I stand with my middle on the border between the columns c-1 and c, feet on top of row r. I am 2 tiles wide, 3 high.
"""
import heapq, math, os
import numpy as np
from gear import NOW
from world import DARK, EMPTY, PLATFORM, SOLID, WATER

MID = (700, 600) if os.environ.get("LIMBS") == "practice" else (2600, 1300)      # tile 0, 0 (my bed) lies here in the arrays; practice worlds are small (15 bodies with the big one filled the memory)
RISK = dict(walk=.02, drop=.3, climb=.02, grab=.3, off=1, jump=1.6, leap=5, hookup=6, ropedown=1.5, ropeup=6, dig=1, rise=1.0, bridge=.5, carve=.5)      # seconds a step costs on average because it may fail: (1 - p) / p * 3; from the book
OLD_DROP = bool(os.environ.get("OLD_DROP"))              # 1: drops as before 18 Dec evening, for comparisons
UPMOST, DROP, DEEP = NOW.upmost, NOW.drop, 42            # tiles I can jump up; fall without harm and some to spare (gear.py); longest rope in one go


class Atlas:
    def __init__(self):
        w, h = 2 * MID[0], 2 * MID[1]; self.v = np.zeros((4, w, h), np.float32); self.kind = np.full((w, h), DARK, np.int8); self.rope = np.zeros((w, h), bool); self.sure = np.zeros((w, h), bool); self.dull = np.zeros((w, h), bool); self.n = 0; self.torches = []; self.calm = 0; self.hung = 0
        self.bare = []                                   # places where a platform did not hold: no wall behind them
        self.lit = np.zeros((w, h), np.float32)          # when I last could read this tile

    def see(self, s):
        if s.grid is None:
            return
        g = np.asarray(s.grid).T; c, r = s.at[0] + MID[0], s.at[1] + MID[1]; w, h = g.shape
        if not (0 <= c and 0 <= r and c + w <= self.kind.shape[0] and r + h <= self.kind.shape[1]):
            return
        v = self.v[:, c:c + w, r:r + h]; seen = g != DARK; v *= np.where(seen, .8, 1)
        for q in range(4):
            v[q] += g == q
        self.lit[c:c + w, r:r + h][seen] = s.t; best = v.argmax(0).astype(np.int8); best[v.max(0) < .3] = DARK
        solid = best == SOLID; known = best != DARK; n = sum(np.roll(solid, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))); k = sum(np.roll(known, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        best[solid & (n == 0) & (k == 4)] = EMPTY; best[known & ~solid & (n >= 7)] = SOLID                     # one lonely tile is a mistake of my eyes
        p = best == PLATFORM; best[p & ~np.roll(p, 1, 0) & ~np.roll(p, -1, 0)] = EMPTY                          # so is a platform of one tile
        keep = self.sure[c:c + w, r:r + h]; self.kind[c:c + w, r:r + h] = np.where(keep, self.kind[c:c + w, r:r + h], best); self.n += 1

    def put(self, c, r, kind, sure=True):
        c, r = int(c) + MID[0], int(r) + MID[1]; self.kind[c, r] = kind; self.sure[c, r] = sure; self.v[:, c, r] = 0; self.v[min(kind, 3), c, r] = 3

    def at(self, c, r):
        return int(self.kind[int(c) + MID[0], int(r) + MID[1]])

    def feel(self, s, rope=None):
        for c in {int(np.floor(s.x - .35)), int(np.floor(s.x + .35))}:
            for r in range(int(np.floor(s.y - 2.2)), int(np.floor(s.y - .4)) + 1):
                if self.at(c, r) in (SOLID, DARK):
                    self.put(c, r, EMPTY)
        for c in range(int(np.floor(s.x - 1.6)), int(np.floor(s.x + 1.6)) + 1):              # the reader blanks out my picture, wider than my body (whip, torch):
            for r in range(int(np.floor(s.y - 3.4)), int(np.floor(s.y - .4)) + 1):          # live this left a ring of unknown round me and every way was "no way" (18 Dec)
                if self.at(c, r) == DARK:
                    self.put(c, r, EMPTY, False)
        self.calm = self.calm + 1 if s.ground and abs(s.vy) < .5 else 0
        if rope is not None:
            self.hang(rope, s.y - 2.2, s.y - 1)                                                  # nothing under me, and I do not fall: here is a rope
        elif self.calm == 12 and s.ground and not any(self.roped(s.x, s.y - j) for j in (1, 2)):          # half a second on my feet: there is a floor, even in the dark
            for d in (-.45, .45):
                if self.at(s.x + d, round(s.y)) in (EMPTY, DARK):
                    self.put(s.x + d, round(s.y), SOLID, False)
                elif self.at(s.x + d, round(s.y)) in (SOLID, PLATFORM):
                    self.sure[int(s.x + d) + MID[0], int(round(s.y)) + MID[1]] = True          # I stood on it: no misreading this one (forward.look's "sure")

    def hang(self, c, r0, r1, there=True):
        q = self.rope[int(c) + MID[0], int(min(r0, r1)) + MID[1]:int(max(r0, r1)) + MID[1] + 1]; self.hung += int((~q).sum()) if there else 0; q[:] = there

    def roped(self, c, r):
        return bool(self.rope[int(c) + MID[0], int(r) + MID[1]])

    def clear(self, x0, y0, x1, y1):
        """No earth on the straight line?"""
        n = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) * 2)); c = np.floor(np.linspace(x0, x1, n)).astype(int) + MID[0]; r = np.floor(np.linspace(y0, y1, n)).astype(int) + MID[1]
        return not (self.kind[c, r] == SOLID)[1:-1].any()

    def window(self, x, y, wide=75, high=65):
        c, r = int(x) + MID[0] - wide, int(y) + MID[1] - high; return c, r, self.kind[c:c + 2 * wide, r:r + 2 * high], self.rope[c:c + 2 * wide, r:r + 2 * high]

    def frontier(self, x, y, reach=6, big=False):
        """For every tile: how many dark tiles beside known air lie around it? That is where something new can be seen."""
        c, r, k, _ = self.window(x, y, *((170, 150) if big else (75, 65))); air = (k == EMPTY) | (k == PLATFORM); dark = (k == DARK) & ~self.dull[c:c + k.shape[0], r:r + k.shape[1]]
        f = dark & (np.roll(air, 1, 0) | np.roll(air, -1, 0) | np.roll(air, 1, 1) | np.roll(air, -1, 1)); f[:2] = f[-2:] = False; f[:, :2] = f[:, -2:] = False
        s = np.pad(f, ((reach + 1, reach), (reach + 1, reach))).cumsum(0).cumsum(1); a = 2 * reach + 1; return c, r, f, (s[a:, a:] - s[:-a, a:] - s[a:, :-a] + s[:-a, :-a])


def ways(atlas, x, y, far=60.0, banned=(), dig=False, limit=6000, hanging=None, tried={}, ropes=160, big=False, hook=True, planks=True):
    """Dijkstra from here. Returns {place: (cost, from, how)}; how = (name, *numbers). Every how is one skill."""
    C, R, k, rope = atlas.window(x, y, *((170, 150) if big else (75, 65))); limit = limit * (5 if big else 1); ox, oy = C - MID[0], R - MID[1]; solid = k == SOLID; full = solid | (k == DARK)
    thick = sum(np.roll(full, d, (0, 1)) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))) > 1
    block = solid & thick | (k == DARK) | (k == WATER)                          # a lump with at most one neighbour is mostly a mistake of my eyes: try it; if it is real, the step fails and is banned
    hold = (solid | (k == PLATFORM)); w, h = k.shape
    if not OLD_DROP and not os.environ.get("NO_FRAIL"):                       # a solid tile with nothing solid under it, left or right is most often a misread:
        under = np.zeros_like(solid); under[:, :-1] = solid[:, 1:]                 # in practice 9400-9447 most falls began on such a 'floor' (18 Dec). Not ground to stand on
        frail = solid & ~under & ~np.roll(solid, 1, 0) & ~np.roll(solid, -1, 0); hold = hold & ~frail
    two = block.copy(); two[1:] |= block[:-1]; fit = np.zeros((w, h + 1), bool); fit[1:, 3:] = ~(two[1:, 2:] | two[1:, 1:-1] | two[1:, :-2]); fit = fit[:, :h]
    base = hold.copy(); base[1:] |= hold[:-1]; stand = fit & base; wet = k == WATER; F, S, H, K = fit.tolist(), stand.tolist(), hold.tolist(), k.tolist(); L = rope.tolist(); D = solid.tolist()
    c0, r0 = int(round(x)) - ox, int(round(y)) - oy; start = next(((c0 + i, r0 + j) for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)) if S[c0 + i][r0 + j]), None)
    if hanging is not None:                                                    # I hang on this rope, whatever stands near
        start = None; L[hanging - ox][r0 - 1] = L[hanging - ox][r0 - 2] = True
    on = (hanging - ox, r0) if hanging is not None else next(((t, r0) for t in (int(np.floor(x)) - ox, c0, c0 - 1) if any(L[t][r0 - j] for j in (1, 2))), None)
    if start is None and on is None:
        return {}, None
    first = (*start, 0) if start else (on[0], on[1], 1); best = {first: (0.0, None, None)}; heap = [(0.0, first)]; done = set(); n = 0; world = lambda q: (q[0] + ox, q[1] + oy, q[2])
    cut = {first: 0}                                                           # tiles I had to dig on the way to here
    corner = []                                                                # ledges whose corner I can see from beside: (tile, row, side I push to)
    for s in (1, -1):
        beside = np.roll(full, s, 0); e = solid & thick & ~beside & ~np.roll(beside, 1, 1) & ~np.roll(full, 1, 1); a_, b_ = np.nonzero(e); q = a_ + (1 if s > 0 else 0); good = (q < w) & (b_ > 5); a_, b_, q = a_[good], b_[good], q[good]; u = np.clip(a_[...] + (-1 if s > 0 else 2), 0, w - 1); good = stand[q, b_] & fit[u, b_] & fit[u, b_ - 1] & fit[u, np.minimum(h - 1, b_ + 1)]      # and room beside the edge, where the hook pulls me
        corner.append(np.stack([a_[good], b_[good], np.full(good.sum(), s)], 1))
    edge = np.concatenate(corner)
    bad = {((a[0] - ox, a[1] - oy, a[2]), how) for a, how in banned}; weak = {((a[0] - ox, a[1] - oy, a[2]), how): n for (a, how), n in tried.items()}

    def offer(a, b, cost, how):
        if not (3 < b[0] < w - 3 and 5 < b[1] < h - 2) or (a, how) in bad:
            return
        total = best[a][0] + cost + RISK[how[0]] + 4 * weak.get((a, how), 0)                       # it went wrong once: rather another way
        if total < best.get(b, (1e9,))[0] and total < far:
            best[b] = total, a, how; heapq.heappush(heap, (total, b))

    while heap and n < limit:
        cost, a = heapq.heappop(heap)
        if a in done:
            continue
        done.add(a); n += 1; c, r, hang = a
        if n % 150 == 0:
            yield
        if not (8 < c < w - 9 and 9 < r < h - 5):
            continue
        if hang:                                                              # on the rope in column c, feet at r
            for d in (-1, 1):
                if (L[c][r + d - 1] or L[c][r + d - 2]) and (F[c][r + d] or F[c + 1][r + d]):
                    offer(a, (c, r + d, 1), .07, ("climb", d))
            for q in (c, c + 1, c - 1, c + 2):
                if S[q][r] and (F[c][r] if q <= c else F[c + 1][r]):
                    offer(a, (q, r, 0), .5, ("off", q - c))
            for q in (c, c + 1):
                if F[q][r] and not (L[c][r] or L[c][r + 1]):                  # the end of the rope: a short fall
                    d = next((d for d in range(1, min(DROP - 6, h - r - 1)) if S[q][r + d] or not F[q][r + d]), None)
                    if d and S[q][r + d]:
                        offer(a, (q, r + d, 0), .6, ("off", q - c))
            continue
        for t in (c - 1, c):
            if L[t][r - 1] or L[t][r - 2]:
                offer(a, (t, r, 1), .4, ("grab", t + ox))
            elif L[t][r]:                                                     # a rope that begins at my feet
                offer(a, (t, r + 1, 1), .5, ("grab", t + ox))
        for s in (-1, 1):                                                     # the player's way (docs/game_sense.md): dig the few tiles at a corner, under a low ceiling, out of a low tunnel. Not for a whole tunnel
            col = c if s > 0 else c - 1; new = c + 1 if s > 0 else c - 2
            for u in (0, 1, -1):
                z = r - u; tiles = [(new, z - j) for j in (3, 2, 1)] + ([(c - 1, r - 4), (c, r - 4)] if u > 0 else [(col, r)] if u < 0 else [])
                if not (H[col][z] and u >= 0 or H[new][z]) or S[c + s][z] and F[c][r] and (u <= 0 or F[c][r - 1]):
                    continue
                kinds = [K[a_][b_] for a_, b_ in tiles]; count = kinds.count(SOLID); total = cut.get(a, 0) + count
                if DARK in kinds or WATER in kinds or total > (45 if dig else 12) or not count and F[c][r]:
                    continue
                b = (c + s, z, 0); old = best.get(b, (1e9,))[0]; offer(a, b, .15 + .55 * count + (.9 if not cut.get(a) else 0), ("carve", s, u, count))
                if best.get(b, (1e9,))[0] < old:
                    cut[b] = total
        for s in (-1, 1):
            q = c + s
            if S[q][r]:
                offer(a, (q, r, 0), .1, ("walk", s))
            elif S[q][r - 1] and F[c][r - 1]:
                offer(a, (q, r - 1, 0), .16, ("walk", s))
            elif F[q][r]:
                d = 1
                while F[q][min(h - 1, r + d)] and not S[q][r + d] and d < DEEP and r + d < h - 2:
                    d += 1
                lands = r + d < h - 2 and S[q][r + d]
                wide = OLD_DROP or d <= 4 or H[q - 1][r + d] or H[q + 1][r + d]          # from high up only onto a floor wider than one tile: in cave 9445 one misread tile
                if lands and wide and d <= DROP:                                       # at the edge of the light was my "floor", and I fell 29 tiles, then 29 more (18 Dec)
                    offer(a, (q, r + d, 0), .25 + d / 25 + (d > 10) * 1.0 + (0 if OLD_DROP else max(0, d - 6) * .15), ("drop", s, d))
                if d > 7:                                                     # a rope down the edge; the first piece hangs on the floor I stand on
                    t = c if s > 0 else c - 1; e = 1
                    while e < DEEP and r + e < h - 3 and K[t][r + e] in (EMPTY, PLATFORM):
                        e += 1
                    if 5 < e < ropes - 2 and not any(L[t][r + j] for j in (0, 1, 2)) and H[c - 1 if s > 0 else c][r]:
                        offer(a, (t, r + e - 1, 1), 4.5 + e * .45, ("ropedown", t + ox, e))
                i = 2                                                         # platforms over the gap, also over water
                far_away = min(16, (w - c if s > 0 else c) - 2)
                while i < far_away and F[c + s * i][r] and not S[c + s * i][r]:
                    i += 1
                if planks and i < far_away and S[c + s * i][r] and H[c - 1 if s > 0 else c][r] | H[c if s > 0 else c - 1][r] and not any(L[c + s * j - (s < 0)][r] for j in range(i)):      # a rope in the row is in the way of a platform
                    offer(a, (c + s * i, r, 0), 1.0 + .33 * i, ("bridge", s, i))
                for far_ in range(3, min(NOW.gap + 1, far_away)):                                      # over a gap
                    q2 = c + s * far_
                    for r2 in (r, r - 1, r + 1, r - 2, r + 2):
                        if S[q2][r2] and all(F[c + s * i][min(r, r2) - (2 if far_ == 3 else 3 if far_ < 7 else 6)] for i in range(0, far_)) and F[q2][r2 - 1]:
                            offer(a, (q2, r2, 0), 1.2 + .15 * far_, ("leap", s, far_, r - r2)); break
            elif dig and all(K[c + i][r - j] != DARK for i in (-2, -1, 0, 1) for j in (1, 2, 3)):
                n_ = 1
                while n_ < 7 and not S[c + s * n_][r]:
                    n_ += 1
                front = [(c + s * i - (s < 0), r - j) for i in range(1, n_ + 1) for j in (1, 2, 3)]
                if n_ < 7 and all(H[c + s * i - (s < 0)][r] for i in range(1, n_)) and all(K[u][v] in (SOLID, EMPTY) for u, v in front):
                    offer(a, (c + s * n_, r, 0), 1 + 2 * n_, ("dig", s, n_))
        up = 1
        while up < DEEP and r - up > 4 and F[c][r - up]:
            up += 1
        for j in range(2, min(up, UPMOST + 1)):
            if S[c][r - j] and not D[c][r - j] and not D[c - 1][r - j]:         # up through a platform
                offer(a, (c, r - j, 0), .8 + (j > 6) * .5, ("jump", 0, j, 0))
            for s in (-1, 1):
                open_ = all(F[c + s][r - m] for m in range(1, j))                # free beside me on the way up: push at once, else only over the ledge
                for i in (1, 2):
                    if not F[c + s * i][r - j]:
                        break
                    if S[c + s * i][r - j]:
                        if i == 1 and (not open_ or j < 5) or i == 2 and open_ and j < 6:
                            offer(a, (c + s * i, r - j, 0), .7 + .06 * j + .3 * i + (j > 5), ("jump", s * i, j, int(i == 2 or D[c + 1 if s > 0 else c - 2][r - 1] or D[c + 1 if s > 0 else c - 2][r - 2])))
                        break
        lump = []; top = 4                                                      # platforms as steps up a wall, four tiles apart; a lip over my head (at most 6 tiles) is dug away first (the player's drawing, 18 December)
        while top < 26 and r - top > 4 and len(lump) <= 6 and K[c][r - top] not in (DARK, WATER) and K[c - 1][r - top] not in (DARK, WATER):
            lump += [top] * (D[c][r - top] + D[c - 1][r - top]); top += 1
        for j in range(4 if lump else UPMOST + 1, top - 3) if planks else ():                 # without platforms on my bar: no steps up
            for s in (-1, 1):
                for i in (1, 2):
                    if not F[c + s * i][r - j]:
                        break
                    if S[c + s * i][r - j]:
                        a_ = c + 1 if s > 0 else c - 2; loose = sum(not (D[a_][r - m] or D[c - 2 if s > 0 else c + 1][r - m]) for m in range(4, j - UPMOST + 4, 4))      # beside a wall they hold for sure; else only before a background wall, which I cannot see
                        if loose and any(abs(c + ox - u) < 5 and abs(r + oy - v) < 9 for u, v in atlas.bare):
                            break
                        offer(a, (c + s * i, r - j, 0), 1.2 + .33 * j + 4.0 * loose + (.6 if lump else 0) + .6 * sum(m <= j + 3 for m in lump), ("rise", s * i, j)); break
        if hook and c % 2 == 0:                                                # the hook: to the corner of a ledge, then a jump over it. That is how people climb
            dx, dy = edge[:, 0] + .5 - c, edge[:, 1] + .5 - (r - 1.3); m = (dx * edge[:, 2] > 1.5) & (dx * dx + dy * dy < 22 ** 2) & ((dy < -6.5) | (abs(dx) > 12) & (dy < 4)); near = edge[m]
            for a_, b_, s in near[np.argsort(np.abs(near[:, 0] - c) + np.abs(near[:, 1] - r))[:8]].tolist():
                q = (a_ + 1 if s > 0 else a_, b_, 0)
                if best.get(q, (1e9,))[0] < cost + 2.5:
                    continue
                d = math.hypot(a_ + .5 - c, b_ - r + 1.8); t_ = np.arange(1, d - .6, .5) / d; u = (c + (a_ + .5 - c) * t_).astype(int); v = (r - 1.3 + (b_ - r + 1.8) * t_).astype(int)
                if not (full[u, v].any() or full[u, (r - 1.7 + (b_ - r + 1.8) * t_).astype(int)].any() or full[u, (r - .9 + (b_ - r + 1.8) * t_).astype(int)].any()):
                    offer(a, q, 2.6 + d * .05, ("hookup", a_ + ox, b_ + oy, s))
        for j in range(UPMOST + 1, min(up, ropes - 4)):                                        # higher: a rope built upwards while I climb it (wiki, tips)
            for s in (-1, 1):
                for i in (1, 2):
                    if F[c + s * i][r - j] and S[c + s * i][r - j] and all(F[c + s * m][r - j] for m in range(1, i + 1)):
                        t = c - 1 if s < 0 else c
                        if H[t][r]:
                            offer(a, (c + s * i, r - j, 0), 5 + .75 * j, ("ropeup", t + ox, j, s * i))
                        break
    out = {world(q): (cost, world(b) if b else None, how) for q, (cost, b, how) in best.items()}
    return out, world(first)


def route(found, goal):
    """[(how, from, to), ...]"""
    out = []
    while found[goal][1] is not None:
        cost, before, how = found[goal]; out.append((how, before, goal)); goal = before
    return out[::-1]
