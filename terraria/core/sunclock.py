"""The time of day from the sky the game draws: the sun by day, the moon by night (22 Dec 2026).

    read(picture, speed=None) -> dict(tod, dusk_in, dawn_in, night, err, why, body, x)
        picture: the whole game picture, RGB (1280 x 720 film or 1920 x 1080 live; any 16:9 size).
        speed: the game's speed (ups / 60, ups.py), to turn game seconds into real seconds; None = unknown: 1.0, err + 11 %.
        tod: game hours (0-24); dusk_in / dawn_in: real seconds to 7:30 PM / 4:30 AM; night: True/False;
        err: +- real seconds on dusk_in/dawn_in; body: "sun"/"moon"/None; x: the body's centre in 320-wide units.
        All None (with `why`) when neither body is seen for sure: underground, sky hidden by UI, trees, a roof or clouds,
        a new moon, a blood moon (red). Never a guess.
    sky_read(picture, film=False) -> dict(kind, lo, hi, night, evening, v, rgb, why)   (22 Dec night; SKY_NOTES)
        When neither body is read, the sky's own light at the edges of the day, as a BOUND in game seconds, never a point:
        "day" (full blue: dusk >= 200 s), "twilight" (dusk >= lo, often 0; if evening, told by red over green: night
        within at most hi), "night" (a clear blue-black sky: night; begun <= 180 s ago or dawn <= 70 s), None (no sky,
        black: midnight or a cave, rain-dark, odd colours). film=True for film frames (the recorder stretches levels).
    Clock(): read each picture into it with clock.look(picture), carry it with clock.tick(dt_running) (game-running seconds);
        clock.now() -> dict(dusk_in, dawn_in, night, err, sky="seen"/"carried"/"sky day|twilight|night"/"unknown",
        least_dusk, least_dawn, most_dusk, jumped=...). A body seen wins; the sky's bound (Clock.sb) is used without one.

Facts from the wiki (terraria.wiki.gg, page "Day and night cycle", read 22 Dec 2026):
    day begins 4:30 AM, night begins 7:30 PM; one game minute lasts one real second: day 15 real minutes, night 9;
    the time counter goes up by 1 each tick (60 a second): day up to 54000, night up to 32400;
    the sun rises at the left; sun and moon always keep the same relative position; moon phases change the moon
    (a new moon is not visible); Journey mode can freeze time or set Dawn / Noon / Dusk / Midnight; beds make time pass x5;
    new worlds start at 8:15 AM. The page says nothing about the arc or the screen position, so that is measured:

Measured on films (sunclock_test.py; truth in terraria/knowledge/sunclock/truth.json), not assumed:
    noon is the screen's middle: the Journey 'noon' power froze the sun at x 159.9-160.3 of 320 (claude_65, 40 readings).
    The sun's centre moves linearly in GAME time (the game's own ups counter, player_12 886-1597 s: 138 readings, residual
    sd 0.54 units, max 1.9): SPAN_SUN = 354.5 units a day; its glow leaves the right edge at X_OUT = 325.2, i.e. 31 game s
    before 7:30 PM (derived from MID + SPAN/2, not seen), and enters the left edge 31 game s after 4:30 AM.
    The moon: SPAN_MOON = 337 units a night (player_10, 5 readings with the ups counter; 334 over 33 readings in film time).
    In film (real) time the speed differs by film: the game ran at 0.89 of full speed in player_08 (946 real s from the
    sun's glow in to its glow out where 839 game s were expected) and 0.99 in player_12. So real seconds need the game's
    speed: give `speed` (ups.py) or let Clock measure it from the sun's own motion.
    The height of the arc changes with how deep I am (the same x is 20-30 rows of 180 lower on another film): only x is used.

How, on a 320-wide stride copy of the top 40 % of the picture (mean 2.2 ms, p95 3.7 ms on film pictures):
    sun: a compact blob of warm white (R >= 238, G >= 200, B >= 110, R - B >= 25: the sun's core is (255, 243, 200);
         clouds are bluer; the hotbar's gold, torches and lava are too yellow (B low)), 5-13 px wide, nearly round, with a
         light ring round it (a torch or a coin on a dark wall has a dark one). Cut by a screen edge: the centre from the far
         side and the core radius.
    moon: only on a dark sky: a compact, isolated light blob (light >= sky + 60 and >= 150 on average, its ring dark),
         5-13 px, round, not yellow/orange (B >= .75 R), not red (a Demon Eye's iris, a blood moon), not green, not in the
         hotbar row. Thin crescents and new moons are not read (None): in claude_65 the midnight crescent was never read.
    More than one candidate that disagree: None.
"""
import os, sys, math
import numpy as np

# ---- measured constants (sunclock_test.py tune; see the docstring)
SPAN_SUN = 354.5          # 320-wide units the sun's centre moves in one day (4:30 AM -> 7:30 PM), in game time
SPAN_MOON = 337.0         # ... the moon's centre in one night (7:30 PM -> 4:30 AM)
X_OUT = 325.15            # the sun's centre when its glow leaves the right edge (player_12, by eye 1630 s)
MID = 160.0               # noon / midnight: the screen's middle
R_SUN = 4.5               # the sun's core radius (320-wide units), for a body cut by the screen edge
R_MOON = 4.0
PX_ERR = 1.5              # +- units of a seen centre (stride copy, halo, clouds)
DAY, NIGHT = 900.0, 540.0  # game seconds (wiki)
ROWS = .40                # the top share of the picture searched: the arc was seen down to row 62 of 180 (deep: lower)

_W = 320


def _small(a):
    h, w = a.shape[:2]; s = max(1, int(round(w / _W)))
    return a[:int(h * ROWS):s, ::s][:, :_W]


def _comps(m):
    """4-connected components of a small boolean mask -> list of (N, 2) arrays (y, x)."""
    ys, xs = np.nonzero(m); left = set(zip(ys.tolist(), xs.tolist())); out = []
    while left:
        p = left.pop(); st = [p]; c = [p]
        while st:
            y, x = st.pop()
            for q in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if q in left: left.remove(q); st.append(q); c.append(q)
        out.append(np.array(c))
    return out


def _ring(L, y0, y1, x0, x1, d0, d1):
    """values of L in the ring between d0 and d1 px outside the box (clipped)."""
    H, W = L.shape
    a = L[max(0, y0 - d1):min(H, y1 + d1 + 1), max(0, x0 - d1):min(W, x1 + d1 + 1)]
    yy, xx = np.mgrid[max(0, y0 - d1):min(H, y1 + d1 + 1), max(0, x0 - d1):min(W, x1 + d1 + 1)]
    dy = np.maximum(np.maximum(y0 - yy, yy - y1), 0); dx = np.maximum(np.maximum(x0 - xx, xx - x1), 0)
    d = np.maximum(dy, dx); return a[(d >= d0) & (d <= d1)]


def _suns(s, L):
    R, G, B = s[..., 0], s[..., 1], s[..., 2]
    m = (R >= 238) & (G >= 200) & (B >= 110) & (R - B >= 25)
    n = int(m.sum())
    if n > 700: return None, f"{n} warm-white px: too many to pick a sun"
    out = []
    for c in _comps(m) if n else []:
        k = len(c)
        if k < 12: continue
        y0, x0 = c.min(0); y1, x1 = c.max(0); w, h = x1 - x0 + 1, y1 - y0 + 1
        edge = x0 == 0 or x1 == _W - 1
        if w > 13 or h > 13 or h < 3: continue
        if not edge and (w < 5 or abs(w - h) > 4 or k / (w * h) < .45): continue
        core = float(L[c[:, 0], c[:, 1]].mean())
        halo = _ring(L, y0, y1, x0, x1, 2, 4); far = _ring(L, y0, y1, x0, x1, 9, 11)
        if halo.size < 8: continue
        hm = float(np.median(halo)); fm = float(np.median(far)) if far.size else 0.0
        # a halo: the ring just outside is light (a torch or a gold coin on a dark wall has a dark ring)
        if hm < 120: continue
        cx = float(c[:, 1].mean())
        if x0 == 0 and x1 < 2 * R_SUN + 1: cx = x1 - R_SUN
        if x1 == _W - 1 and x0 > _W - 2 * R_SUN - 2: cx = x0 + R_SUN
        out.append(dict(x=cx, y=float(c[:, 0].mean()), w=int(w), h=int(h), n=k, edge=bool(edge), halo=hm, far=fm))
    return out, ""


def _moons(s, L):
    H = L.shape[0]
    sky = float(np.median(L[:H * 2 // 3:2, ::2]))
    if sky > 70: return None, f"sky too light for the moon ({sky:.0f})"
    m = (L >= 110) & (L >= sky + 60)
    m[:14, :110] = False                                   # the hotbar row
    n = int(m.sum())
    if n > 1200: return None, f"{n} light px on a dark sky: too busy"
    out = []
    for c in _comps(m) if n else []:
        k = len(c)
        if k < 16 or k > 140: continue
        y0, x0 = c.min(0); y1, x1 = c.max(0); w, h = x1 - x0 + 1, y1 - y0 + 1
        edge = x0 == 0 or x1 == _W - 1
        if w > 13 or h > 13 or (not edge and (w < 5 or h < 5 or abs(w - h) > 3)) or k / (w * h) < .5: continue
        px = s[c[:, 0], c[:, 1]].astype(int)
        if px.max(1).mean() < 150: continue                          # dim: UI slots, cave walls
        if px[:, 2].mean() < .75 * px[:, 0].mean(): continue         # yellow / orange: gold slot, torches, ore, lava
        if np.mean(px[:, 0] - px[:, 1] > 80) > .08: continue          # red: a Demon Eye's iris or a blood moon
        if np.mean(px[:, 1] - np.maximum(px[:, 0], px[:, 2]) > 25) > .3: continue   # green things (leaves, slime)
        if np.mean(px[:, 2] - px[:, 0] > 60) > .5: continue           # blue UI and water
        ring = _ring(L, y0, y1, x0, x1, 2, 4)
        if ring.size < 8 or np.mean(ring >= sky + 45) > .25: continue  # not alone on a dark sky
        cx = float(c[:, 1].mean())
        if x0 == 0 and x1 < 2 * R_MOON + 1: cx = x1 - R_MOON
        if x1 == _W - 1 and x0 > _W - 2 * R_MOON - 2: cx = x0 + R_MOON
        out.append(dict(x=cx, y=float(c[:, 0].mean()), w=int(w), h=int(h), n=k, edge=bool(edge), col=px.mean(0).round().tolist()))
    return out, ""


def _none(why, body=None, x=None):
    return dict(tod=None, dusk_in=None, dawn_in=None, night=None, err=None, why=why, body=body, x=x)


def _pick(c, what):
    if not c: return None, f"no {what} seen"
    if len(c) > 1 and max(d["x"] for d in c) - min(d["x"] for d in c) > 6:
        xs = ", ".join("%.0f" % d["x"] for d in c)
        return None, f"{len(c)} {what} candidates that disagree (x {xs})"
    return max(c, key=lambda d: d["n"]), ""


UNSURE = .11               # unknown game speed: films ran at 0.89-0.99; err takes 11 % of the seconds left


def from_x(body, x, speed=None, px_err=PX_ERR):
    """The reading for a body's centre x (320-wide units). speed None = unknown (taken as 1.0, err widened)."""
    sp = max(.2, speed or 1.0); un = UNSURE if speed is None else 0.0; x = float(x)
    if body == "sun":
        f = .5 + (x - MID) / SPAN_SUN
        tod = 4.5 + 15 * f; dusk = (1 - f) * DAY / sp; dawn = dusk + NIGHT / sp
        err = px_err / SPAN_SUN * DAY / sp + un * dusk
        return dict(tod=round(tod % 24, 3), dusk_in=round(dusk, 1), dawn_in=round(dawn, 1), night=False, err=round(err, 1), x=round(x, 1), body=body)
    f = .5 + (x - MID) / SPAN_MOON
    tod = (19.5 + 9 * f) % 24; dawn = (1 - f) * NIGHT / sp; dusk = dawn + DAY / sp
    err = px_err / SPAN_MOON * NIGHT / sp + un * dawn
    return dict(tod=round(tod, 3), dusk_in=round(dusk, 1), dawn_in=round(dawn, 1), night=True, err=round(err, 1), x=round(x, 1), body=body)


def read(picture, speed=None):
    s = _small(picture).astype(np.int16); L = s.max(2)
    suns, why_s = _suns(s, L)
    if suns is None: return _none(why_s)
    sun, ws = _pick(suns, "sun")
    if sun is not None:
        if sun["edge"] and sun["w"] < 3: return _none("sun barely at the edge", "sun")
        r = from_x("sun", sun["x"], speed, PX_ERR + (2.0 if sun["edge"] else 0.0)); r["why"] = f"sun at x {sun['x']:.1f}"; return r
    if len(suns) > 1: return _none(ws)
    moons, why_m = _moons(s, L)
    if moons is None: return _none(f"no sun; {why_m}")
    moon, wm = _pick(moons, "moon")
    if moon is None: return _none(f"no sun; {wm}")
    r = from_x("moon", moon["x"], speed, PX_ERR + (2.0 if moon["edge"] else 0.0)); r["why"] = f"moon at x {moon['x']:.1f}"; return r


# ---- the sky's own light at the edges of the day (22 Dec night; measured in sunclock_test.py `sky`, see SKY_NOTES)
SKY_NOTES = """Measured on films, game time from the sun/moon readings and the ups counter (or an eye label), one key frame every 4 s:
    measure v = 90th percentile of blue over the SMOOTH pixels (no step > 3 to a neighbour) of the top 40 % of the picture
    between 30 % and 84 % of its width (left of the minimap and hearts, right of the hotbar and an open bag). Smooth drops
    tiles, trees, stars, torches and text; what is left is sky and the far backdrop, both tinted by the game's sky colour.
    Film units (FILM: the recorder stretches the levels: film = (live - 16) * 255 / 219, fitted on 8 look pictures of
    22 Dec vs claude_67 frames: 171 -> 177, 83 -> 77, 45 -> 33, 19 -> 1); the constants below are converted to live units.
  Evening, clear (tuning: player_12 high on a sky bridge, player_10 on the forest surface):
    v 255 until 263 game s before 7:30 PM (player_12), 235 at 227 s, 200 at 179, 143 at 157, 99 at 132, 64 at 109, 44 at 91,
    30 at 64, 19 at dusk (player_12); player_10 (pink forest sunset) stays at 123-128 from 130 s to 45 s before, then
    108 at 30, 64 at 15, 21 at dusk. Spread between the two films at the same time: up to 90 units (-45 s: 44 vs 124).
    Held-out player_08 (clear): 160 at 144 s, 93 at 109, 60 at 48, 41 at dusk, 34 at 9 s AFTER dusk, then a step to 17.
    Held-out player_11 (RAIN): 181 at 264 s, 114 at 157, 49 at 145, 29 at 91, 12 at 83 s BEFORE dusk, black from 44 s before:
    rain darkens the sky up to ~90 s early, in grey-red, not blue (B <= R), which keeps it out of the night class below.
  Night, clear: 16-21 just after dusk, 12-13 at 60-170 s, 0-2 from about 270 to 395 s (indistinguishable from a black cave),
    then rising to 16-18 at 4:29 AM (player_10 and player_11 agree within 2 units), and at 4:30 AM a step: 34, 52, ... 147
    within 45 s, 145-170 until ~160 s after dawn, 240 from ~200 s after (player_11).
  Morning and evening twilight have the same levels: the colour tells them apart only when red > green by >= 12 (evening
    from ~180 s before dusk in all four films; morning red - green <= +6). Otherwise a twilight could be either.
  Biome: the four films are forest (player_12 also high up); the desert, snow, corruption and crimson were not measured.
  Moon phase and blood moon: not measured (no labelled night of either in these films).
  Marks (sunclock_test.py sky): tuned 168/322 answered, 0 unsafe least, 0/45 'at most' exceeded, 0/225 caves answered.
    Held-out, scored once: 165/323 answered, 0 unsafe least (Clock 0/161), 3/41 'at most' exceeded (rain, by <= 25 s),
    but 22 'night' readings in a glowing-mushroom cave (player_08) and 67 twilight/night in rain (player_09): 89/513.
  Quiz claude_67: twilight at the first look (least 0, at most 138 game s; truth 79 +- 15); night sky ~20-28 s before
    the dusk carried back from the moon (+- 15)."""
FILM_K = 255 / 219                          # film = (live - 16) * FILM_K


def _live(v):                               # a film-unit level -> live units
    return v / FILM_K + 16


# (film-unit level, least game s to dusk if the sky is at least this light): tuning min (player_12) less a margin
SKY_LO = ((235, 200), (200, 150), (160, 120))
# (film-unit level, most game s to dusk IF evening, sky at most this light): tuning max + 15 s (label error)
SKY_HI = ((30, 87), (45, 113), (60, 127), (80, 138), (100, 153), (130, 166), (160, 184), (200, 200), (235, 246))
SKY_NIGHT = (8, 22)                         # film units: a smooth blue-black sky in this band is a night sky
SKY_EARLY, SKY_LATE = 180, 470              # a night sky >= 12 (film): either <= 180 s after dusk or >= 470 s (dawn <= 70 s)
SPEED_MIN = .85                             # films ran at .86-.99 of full speed: the most real seconds a game second can take


def sky_level(picture, film=False):
    """The sky's level: v (90th percentile of blue on smooth pixels, top 40 %, columns 30-84 %), the colour of the lightest
    quarter, and the share of smooth pixels. In live units (film=True: the picture is a film frame, converted)."""
    s = _small(picture).astype(np.int16)[:, int(_W * .30):int(_W * .84)]
    L = s.max(2); g = np.zeros_like(L)
    g[:, 1:-1] = np.maximum(np.abs(L[:, 2:] - L[:, 1:-1]), np.abs(L[:, 1:-1] - L[:, :-2]))
    g[1:-1, :] = np.maximum(g[1:-1, :], np.maximum(np.abs(L[2:] - L[1:-1]), np.abs(L[1:-1] - L[:-2])))
    m = g <= (3 if film else 2); m[0] = m[-1] = False; m[:, 0] = m[:, -1] = False
    n = int(m.sum()); share = n / max(1, m.size)
    if n < 40: return dict(v=None, rgb=None, share=round(share, 3))
    px = s[m]; B = px[:, 2]; v = float(np.percentile(B, 90))
    rgb = np.median(px[B >= np.percentile(B, 75)], 0).astype(float)
    if film: v, rgb = _live(v), rgb / FILM_K + 16
    return dict(v=round(v, 1), rgb=[round(float(x), 1) for x in rgb], share=round(share, 3))


def sky_read(picture, film=False):
    """A BOUND from the sky's light, for when neither sun nor moon is read. kind:
        "day"      full blue: dusk not sooner than lo s (game s; any time of day but the last ~4 minutes and the first ~3)
        "twilight" evening or morning: dusk not sooner than lo (often 0: night may come at once); if evening (`evening` True:
                   red over green), night within at most hi s; night False only when the sky is still >= 60 (film)
        "night"    a clear night sky: night; either begun <= SKY_EARLY s ago or dawn <= 540 - SKY_LATE s away (lo_dawn 0)
        None       no sky to read: a cave, a roof, a black sky (midnight or a cave), rain-dark, or an odd colour."""
    k = sky_level(picture, film)
    out = dict(kind=None, lo=None, hi=None, night=None, evening=None, v=k["v"], rgb=k["rgb"], why="")
    v = k["v"]
    if v is None or k["share"] < .35: out["why"] = "no smooth sky"; return out
    R, G, B = k["rgb"]
    if B < max(R, G) - 2: out["why"] = f"not a sky colour {k['rgb']}"; return out
    if v >= _live(235) and B - R >= 100 / FILM_K:
        lo = SKY_LO[0][1]
        out.update(kind="day", lo=lo, night=False, why=f"day sky {v:.0f}: dusk >= {lo} game s"); return out
    if v >= _live(SKY_NIGHT[1]):
        lo = next((l for lv, l in SKY_LO if v >= _live(lv)), 0)
        hi = next((h for lv, h in SKY_HI if v <= _live(lv)), SKY_HI[-1][1])
        ev = R - G >= 12 / FILM_K
        out.update(kind="twilight", lo=lo, hi=hi, evening=ev, night=False if v >= _live(60) else None,
                   why=f"twilight sky {v:.0f}{' (evening: red)' if ev else ' (evening or morning)'}: dusk in {lo}..{hi} game s if evening")
        return out
    if v >= _live(SKY_NIGHT[0]) and B - R >= 3 / FILM_K and B >= G:
        out.update(kind="night", lo=0, night=True, why=f"night sky {v:.0f}" + (f": begun <= {SKY_EARLY} s ago or dawn <= {540 - SKY_LATE} s"
                                                                              if v >= _live(12) else ""))
        return out
    out["why"] = f"dark sky {v:.0f}: night, a cave or rain"; return out


class Clock:
    """Holds the last good reading and carries it on by game-running seconds.

    look(picture, t=None): read a picture; t = the caller's running clock (real seconds while the game runs), used to measure
        the game's speed from the sun's own motion (two seen readings at least 60 s apart).
    tick(dt_running): carry the held reading on; err grows (3 % of the carried seconds plus the speed's uncertainty).
    A reading that disagrees with the carried one by more than both errors is reported in `jumped` (a pause, a bed, a Journey
    power, or a wrong reading) and NOT taken; a second reading that agrees with that first odd one is taken."""
    GROW = .03

    def __init__(self, speed=None):
        self.g = None; self.err = None; self.age = 0.0; self.seen = False
        self.jumped = None; self._odd = None
        self.speed = speed; self.fixed = speed is not None      # given by the caller (ups.py) or measured
        self._first = None                                       # (t, g) of the first seen reading of a stretch
        self.run = 0.0                                           # running seconds carried since the last seen reading
        self.sb = None                                           # the sky's bound (sky_read), carried: least/most real s to dusk
        self.film = False                                        # pictures are film frames (levels stretched): sky_level(film=True)

    @staticmethod
    def _g(r):
        """game seconds since 4:30 AM (0 .. 1440) of a reading."""
        return DAY + ((r["tod"] - 19.5) % 24) * 60 if r["night"] else (r["tod"] - 4.5) * 60

    def look(self, picture, t=None):
        r = read(picture, 1.0); self.seen = False      # game seconds (speed 1): only x matters here
        if r["tod"] is None:
            self._sky(sky_read(picture, self.film)); return r
        g, e = self._g(r), r["err"]
        if self.g is None:
            self.g, self.err, self.age, self.seen, self.jumped = g, e, 0.0, True, None
            self._first = (t, g); return r
        d = (g - self.g + 720) % 1440 - 720
        if abs(d) <= e + self.err:
            w1, w2 = 1 / max(e, .5) ** 2, 1 / max(self.err, .5) ** 2
            self.g = (self.g + d * w1 / (w1 + w2)) % 1440; self.err = max(.5, 1 / math.sqrt(w1 + w2))
            self.age, self.seen, self._odd, self.jumped = 0.0, True, None, None
            if t is not None and self._first and self._first[0] is not None and not self.fixed and t - self._first[0] >= 60:
                sp = ((g - self._first[1] + 720) % 1440 - 720) / (t - self._first[0])
                if .5 <= sp <= 1.05: self.speed = sp
        else:
            self.jumped = dict(by=round(d, 1), held=round(self.g, 1), read=round(g, 1), why=r["why"])
            if self._odd is not None and abs((g - self._odd + 720) % 1440 - 720) <= 2 * e + 3:
                self.g, self.err, self.age, self._odd, self.seen = g, e, 0.0, None, True
                self._first = (t, g)
            else:
                self._odd = g
        return r

    def _sky(self, k):
        """take a sky reading into the carried bound (real seconds: a game second takes 1 to 1/SPEED_MIN real s)."""
        if k["kind"] is None: return
        new = dict(kind=k["kind"], lo=float(k["lo"]), hi=None if k["hi"] is None else k["hi"] / SPEED_MIN, evening=k["evening"],
                   night=k["night"], age=0.0, v=k["v"], why=k["why"])
        o = self.sb
        if o and o["kind"] in ("day", "twilight") and new["kind"] in ("day", "twilight"):
            # the least time is the NEW reading's (a carried one may come from a wrong picture: a menu, a lit backdrop; the
            # quiz film's title screen read 'day' and, kept by max(), would have said 144 s left 30 s before dusk)
            if o["hi"] is not None and o.get("evening") is not False: new["hi"] = o["hi"] if new["hi"] is None else min(new["hi"], o["hi"])
            if o.get("evening"): new["evening"] = True
        self.sb = new

    def tick(self, dt_running):
        if self.sb is not None and dt_running > 0:
            b = self.sb; b["age"] += dt_running; b["lo"] = max(0.0, b["lo"] - dt_running)
            if b["kind"] == "night" and b["age"] > NIGHT / SPEED_MIN: self.sb = b = None    # no night lasts longer: unknown again
        if self.sb is not None and dt_running > 0:
            if b["hi"] is not None:
                b["hi"] = max(0.0, b["hi"] - dt_running)
                if b["hi"] == 0 and b.get("evening"): b.update(kind="night", night=True, hi=None, age=0.0)   # the evening bound ran out
        if self.g is None or dt_running <= 0: return
        dg = dt_running * (self.speed or 1.0)
        grow = self.GROW if self.speed else self.GROW + UNSURE     # speed unknown: films ran 0.89-0.99
        self.g = (self.g + dg) % 1440; self.err += grow * dt_running; self.age += dt_running; self.seen = False
        if self._odd is not None: self._odd = (self._odd + dg) % 1440

    def now(self):
        """least_dusk / least_dawn: the LEAST real seconds left (a body: the reading minus its error; else the sky's bound;
        0 when it may already be so); most_dusk: the sky's 'night within at most' (only when the evening is told by colour)."""
        b = self.sb
        if self.g is None:
            out = dict(dusk_in=None, dawn_in=None, night=None, err=None, sky="unknown", speed=self.speed, jumped=self.jumped,
                       least_dusk=None, least_dawn=None, most_dusk=None)
            if b is not None:
                night = b["night"]
                out.update(sky="sky " + b["kind"], night=night, age=round(b["age"], 1), level=b["v"],
                           least_dusk=0.0 if night else round(b["lo"], 1),
                           least_dawn=0.0,                # by day 0; a night sky may be the late night: dawn may be near
                           most_dusk=None if b["hi"] is None or not b.get("evening") else round(b["hi"], 1))
            return out
        sp = self.speed or 1.0; g = self.g
        dusk = ((DAY - g) % 1440) / sp; dawn = ((1440 - g) % 1440) / sp
        # an unknown speed: 0.89-1.0 was seen on films, so up to 11 % of what is left
        err = self.err / sp + (0 if self.speed else UNSURE * (dawn if g >= DAY else dusk))
        night = g >= DAY
        return dict(dusk_in=round(dusk, 1), dawn_in=round(dawn, 1), night=night, err=round(err, 1),
                    sky="seen" if self.seen else "carried", age=round(self.age, 1), speed=self.speed, jumped=self.jumped,
                    least_dusk=0.0 if night else round(max(0.0, dusk - err), 1),
                    least_dawn=0.0 if not night else round(max(0.0, dawn - err), 1), most_dusk=None)



STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sunclock_state.json")      # runtime, not in git


class LoopSun:
    """The loop's hook (22 Dec, late afternoon; rehearsal: digging in BEFORE dusk kept me alive 20 of 20, a line that fires once
    night has come 2 of 20). Each tick: carry the clock by the loop's own seconds, look at the sky every EVERY s on the picture
    the body already holds, and set L.sun. The readings a sheet or an `until` can name (loop.value_of):
        dusk_in   the LEAST time left before night, in real seconds: the clock's dusk_in minus its error; 0 at night; unknown
                  (None) until the sky has been seen once. "when dusk_in<90" errs early, which is the recoverable side.
                  With no sun or moon read, the sky's own light gives it (Clock.sb, sky_read): a full blue sky >= 200 s, a
                  twilight sky often 0 (night may come at once), a night sky 0. L.sun also holds most_dusk (night within at
                  most, when the evening is told by colour) and level.
        dawn_in   the same toward day; 0 by day.
        night_sky True / False / None
    Between loops the clock is kept in STATE with the wall time and the world's name. On the next loop it is carried by the wall
    seconds gone, and ALL of them are added to the error, because I cannot know whether the game ran (parked) meanwhile. Another
    world, or more than GAP s gone: the clock starts unknown."""
    EVERY, SAVE, GAP = 2.0, 5.0, 1800.0

    def __init__(self, path=STATE, world=None, wall=None):
        import json, time
        self.c = Clock(); self.t = None; self.t_look = self.t_save = -9.0; self.path = path; self.world = world; self.said = None
        self._said_least = None
        wall = time.time() if wall is None else wall
        try:
            d = json.load(open(path, encoding="utf-8")); gap = wall - d["wall"]
            if d.get("world") == world and d.get("g") is not None and 0 <= gap <= self.GAP:
                self.c.g = (d["g"] + gap * (d.get("speed") or 1.0)) % 1440; self.c.err = d["err"] + gap; self.c.speed = d.get("speed")
                self.c.age = d.get("age", 0.0) + gap
        except Exception: pass

    def tick(self, L, now, wall=None):
        import json, time
        if self.t is not None: self.c.tick(now - self.t)
        self.t = now; a = getattr(L.body, "a", None)
        self.c.film = type(getattr(L.body, "eyes", None)).__name__ not in ("LiveEyes", "NoneType")   # a film: levels stretched
        if a is not None and now - self.t_look >= self.EVERY: self.c.look(a, now); self.t_look = now
        s = self.c.now(); known = s["least_dusk"] is not None
        say = (("body" if s["sky"] in ("seen", "carried") else s["sky"]) + ":" + ("night" if s["night"] else "day" if s["night"] is False else "?")
               + (":dusk<%d" % (s["most_dusk"] // 30 * 30 + 30) if s.get("most_dusk") is not None else "")) if known else None
        if known and (say != self.said or s["sky"].startswith("sky") and s["least_dusk"] == 0 and self._said_least != 0):
            L._emit("sun clock", sky=s["sky"], night=s["night"], dusk_in=s["dusk_in"], dawn_in=s["dawn_in"], err=s["err"], speed=s["speed"],
                    least_dusk=s["least_dusk"], most_dusk=s.get("most_dusk"), level=s.get("level"))
            self.said = say; self._said_least = s["least_dusk"]
        j = s.get("jumped")
        if j and getattr(self, "_j", None) != j.get("read"): self._j = j.get("read"); L._emit("clock jumped", **j)
        L.sun = s
        if s["dusk_in"] is not None and now - self.t_save >= self.SAVE:
            self.t_save = now
            try: json.dump(dict(g=self.c.g, err=self.c.err, speed=self.c.speed, age=self.c.age, world=self.world,
                                wall=time.time() if wall is None else wall), open(self.path, "w", encoding="utf-8"))
            except Exception: pass
        return s


if __name__ == "__main__":
    from PIL import Image
    for p in sys.argv[1:]:
        print(p, read(np.asarray(Image.open(p).convert("RGB"))))
