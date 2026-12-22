"""The time of day from the sky the game draws: the sun by day, the moon by night (22 Dec 2026).

    read(picture, speed=None) -> dict(tod, dusk_in, dawn_in, night, err, why, body, x)
        picture: the whole game picture, RGB (1280 x 720 film or 1920 x 1080 live; any 16:9 size).
        speed: the game's speed (ups / 60, ups.py), to turn game seconds into real seconds; None = unknown: 1.0, err + 11 %.
        tod: game hours (0-24); dusk_in / dawn_in: real seconds to 7:30 PM / 4:30 AM; night: True/False;
        err: +- real seconds on dusk_in/dawn_in; body: "sun"/"moon"/None; x: the body's centre in 320-wide units.
        All None (with `why`) when neither body is seen for sure: underground, sky hidden by UI, trees, a roof or clouds,
        a new moon, a blood moon (red). Never a guess.
    Clock(): read each picture into it with clock.look(picture), carry it with clock.tick(dt_running) (game-running seconds);
        clock.now() -> dict(dusk_in, dawn_in, night, err, sky="seen"/"carried"/"unknown", jumped=...).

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

    @staticmethod
    def _g(r):
        """game seconds since 4:30 AM (0 .. 1440) of a reading."""
        return DAY + ((r["tod"] - 19.5) % 24) * 60 if r["night"] else (r["tod"] - 4.5) * 60

    def look(self, picture, t=None):
        r = read(picture, 1.0); self.seen = False      # game seconds (speed 1): only x matters here
        if r["tod"] is None: return r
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

    def tick(self, dt_running):
        if self.g is None or dt_running <= 0: return
        dg = dt_running * (self.speed or 1.0)
        grow = self.GROW if self.speed else self.GROW + UNSURE     # speed unknown: films ran 0.89-0.99
        self.g = (self.g + dg) % 1440; self.err += grow * dt_running; self.age += dt_running; self.seen = False
        if self._odd is not None: self._odd = (self._odd + dg) % 1440

    def now(self):
        if self.g is None:
            return dict(dusk_in=None, dawn_in=None, night=None, err=None, sky="unknown", speed=self.speed, jumped=self.jumped)
        sp = self.speed or 1.0; g = self.g
        dusk = ((DAY - g) % 1440) / sp; dawn = ((1440 - g) % 1440) / sp
        # an unknown speed: 0.89-1.0 was seen on films, so up to 11 % of what is left
        err = self.err / sp + (0 if self.speed else UNSURE * (dawn if g >= DAY else dusk))
        return dict(dusk_in=round(dusk, 1), dawn_in=round(dawn, 1), night=g >= DAY, err=round(err, 1),
                    sky="seen" if self.seen else "carried", age=round(self.age, 1), speed=self.speed, jumped=self.jumped)



STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sunclock_state.json")      # runtime, not in git


class LoopSun:
    """The loop's hook (22 Dec, late afternoon; rehearsal: digging in BEFORE dusk kept me alive 20 of 20, a line that fires once
    night has come 2 of 20). Each tick: carry the clock by the loop's own seconds, look at the sky every EVERY s on the picture
    the body already holds, and set L.sun. The readings a sheet or an `until` can name (loop.value_of):
        dusk_in   the LEAST time left before night, in real seconds: the clock's dusk_in minus its error; 0 at night; unknown
                  (None) until the sky has been seen once. "when dusk_in<90" errs early, which is the recoverable side.
        dawn_in   the same toward day; 0 by day.
        night_sky True / False / None
    Between loops the clock is kept in STATE with the wall time and the world's name. On the next loop it is carried by the wall
    seconds gone, and ALL of them are added to the error, because I cannot know whether the game ran (parked) meanwhile. Another
    world, or more than GAP s gone: the clock starts unknown."""
    EVERY, SAVE, GAP = 2.0, 5.0, 1800.0

    def __init__(self, path=STATE, world=None, wall=None):
        import json, time
        self.c = Clock(); self.t = None; self.t_look = self.t_save = -9.0; self.path = path; self.world = world; self.said = None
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
        if a is not None and now - self.t_look >= self.EVERY: self.c.look(a, now); self.t_look = now
        s = self.c.now(); known = s["dusk_in"] is not None
        s["least_dusk"] = None if not known else 0.0 if s["night"] else max(0.0, s["dusk_in"] - s["err"])
        s["least_dawn"] = None if not known else 0.0 if not s["night"] else max(0.0, s["dawn_in"] - s["err"])
        say = ("night" if s["night"] else "day") if known else None
        if say != self.said and known:
            L._emit("sun clock", sky=s["sky"], night=s["night"], dusk_in=s["dusk_in"], dawn_in=s["dawn_in"], err=s["err"], speed=s["speed"])
            self.said = say
        j = s.get("jumped")
        if j and getattr(self, "_j", None) != j.get("read"): self._j = j.get("read"); L._emit("clock jumped", **j)
        L.sun = s
        if known and now - self.t_save >= self.SAVE:
            self.t_save = now
            try: json.dump(dict(g=self.c.g, err=self.c.err, speed=self.c.speed, age=self.c.age, world=self.world,
                                wall=time.time() if wall is None else wall), open(self.path, "w", encoding="utf-8"))
            except Exception: pass
        return s


if __name__ == "__main__":
    from PIL import Image
    for p in sys.argv[1:]:
        print(p, read(np.asarray(Image.open(p).convert("RGB"))))
