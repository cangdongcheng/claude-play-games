"""danger_sim.py SENSOR CLIPS [KINDS]     a swarm of simulated attacks on real backgrounds (docs/danger_design.md)

Real frames come from the player's films 05-07 (day, night, caves, their moving camera and their own character in the middle).
Into them I draw synthetic attackers whose position I know in every frame, and at contact the effects of a hit (a darker heart,
a red number over the head, the knockback shift of the land). A sensor sees only the pictures. Measured per attack kind:
  warned   a threat near the attacker 1.0 to 0.1 s before contact (and how early)
  knew     a threat within 3 tiles, or a hit, within 0.2 s after contact
  dir      the angle between the nearest threat and the attacker at contact
  false    threats within 6 tiles per second that no attacker explains, on the same clip without an attacker
SENSOR is "v1" (day.Sense, before the redesign) or "v2" (danger.Danger). Runs on all cores; results go to bench/danger_*.json.
"""
import json, math, os, random, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP]
FILMS = [f"E:/Claude Play Games/videos/player_0{n}.mkv" for n in (5, 6, 7)]       # never player_04 (exam world, kept unopened)
TILE, ME, W, H = 12.14, (728.0, 405.0), 1456, 819
FPS, LONG, CONTACT = 30, 3.0, 2.0                                                  # looks a second, clip seconds, contact time
KINDS = ["slime", "walker", "flyer", "bat", "projectile", "laser", "worm", "dark", "ghost", "boss", "falling", "place"]   # place: lava, spikes, burning
GLOW = {"projectile", "laser"}


class Frame:
    """One look, as the live Screen gives it: crop() in reference points (1456 x 819) and the mouse from its white rim."""
    def __init__(self, a, t):
        self.all, self.time = a, t; self.h, self.w = a.shape[:2]
        g = a[::2, ::2]; m = (g[..., 0] > 228) & (g[..., 1] > 228) & (g[..., 2] > 228); ys, xs = np.nonzero(m)
        self.mouse = (float(np.median(xs)) * 2 * W / self.w - 4, float(np.median(ys)) * 2 * H / self.h - 4) if 8 < len(xs) < 300 else (-99, -99)

    def crop(self, hwnd, box):
        kx, ky = self.w / W, self.h / H
        return self.all[max(0, int(box[1] * ky)):int(box[3] * ky), max(0, int(box[0] * kx)):int(box[2] * kx)]


def clip(film, start, n=int(LONG * FPS)):
    import av
    c = av.open(film); v = c.streams.video[0]; v.thread_count = 1; c.seek(int(max(0, start - 1) * 1e6)); out = []
    for f in c.decode(v):
        if f.time < start: continue
        out.append(f.to_ndarray(format="rgb24"))
        if len(out) >= n: break
    c.close(); return out


# ---------- drawing, in reference points; k turns them into film pixels ----------
def blend(a, mask, color, alpha, add):
    if add: a[mask] = np.minimum(255, a[mask] + np.array(color) * alpha).astype(np.uint8)
    else: a[mask] = (a[mask] * (1 - alpha) + np.array(color) * alpha).astype(np.uint8)


def ellipse(a, k, cx, cy, rx, ry, color, alpha=1.0, add=False, flat=False):
    x0, x1, y0, y1 = int((cx - rx) * k), int((cx + rx) * k) + 1, int((cy - ry) * k), int((cy + ry) * k) + 1
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(a.shape[1], x1), min(a.shape[0], y1)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]; m = ((xx / k - cx) / rx) ** 2 + ((yy / k - cy) / ry) ** 2 <= 1
    if flat: m &= yy / k <= cy + ry * .55                                          # a slime's flat bottom
    sub = a[y0:y1, x0:x1]; blend(sub, m, color, alpha, add)


def rect(a, k, cx, cy, w, h, color, alpha=1.0):
    x0, y0, x1, y1 = int((cx - w / 2) * k), int((cy - h / 2) * k), int((cx + w / 2) * k), int((cy + h / 2) * k)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(a.shape[1], x1), min(a.shape[0], y1)
    if x1 > x0 and y1 > y0: a[y0:y1, x0:x1] = (a[y0:y1, x0:x1] * (1 - alpha) + np.array(color) * alpha).astype(np.uint8)


def line(a, k, p, q, width, color, alpha=1.0):
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / 3) + 1
    for i in range(n + 1):
        f = i / n; ellipse(a, k, p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, width, width, color, alpha, add=True)


def light(a, k, x, y):
    """How lit the place is (0 dark .. 1 bright): creatures there are drawn that dim, like the game does."""
    x0, y0 = int((x - 20) * k), int((y - 20) * k); p = a[max(0, y0):max(0, y0) + int(40 * k), max(0, x0):max(0, x0) + int(40 * k)]
    return 1.0 if p.size == 0 else float(np.clip(.15 + 1.6 * p.mean() / 255, .12, 1))


PALETTE = [(60, 200, 60), (60, 110, 230), (220, 60, 50), (160, 70, 200), (230, 210, 60), (150, 150, 150), (130, 90, 50),
           (230, 120, 170), (40, 40, 45), (90, 200, 220), (240, 240, 230)]


# ---------- attackers: path(t) -> list of parts (x, y in reference points) and the truth ----------
class Attacker:
    def __init__(self, kind, rnd):
        self.kind, r = kind, rnd; self.side = r.choice((-1, 1)); self.color = r.choice(PALETTE); self.bright = r.uniform(.7, 1.1)
        self.alpha = r.uniform(.3, .45) if kind == "ghost" else 1.0; self.r = r; self.size = {"slime": r.uniform(1.0, 1.6), "walker": 1.0,
            "flyer": r.uniform(.7, 1.1), "bat": r.uniform(.4, .6), "projectile": r.uniform(.15, .35), "laser": .25, "worm": r.uniform(.5, .8),
            "dark": 1.0, "ghost": r.uniform(.8, 1.3), "boss": r.uniform(4, 8), "falling": r.uniform(.5, 1.0), "place": 0}[kind]
        if kind == "dark": self.color = (30, 26, 30)
        a = r.uniform(0, 2 * math.pi); self.ang = a; self.speed = r.uniform(25, 50) if kind == "projectile" else r.uniform(6, 10)
        self.phase = r.uniform(0, 6); self.start = r.uniform(5, 10)

    def at(self, t):
        """Centre (x, y) relative to my middle, in tiles, at time t (contact at CONTACT). After contact most stay on me."""
        r, k, s, u = self.r, self.kind, self.side, t - CONTACT
        if k == "slime":                                          # hops of ~0.6 s; the last one lands on me; then it sits on me
            if u >= 0: return (s * .4 + .2 * math.sin(t * 9), .6 - .3 * abs(math.sin(t * 7)))
            hop = (-u) % .6; x = s * max(.4, -u / .6 * 2.4 + .4); return (x, 1.0 - 9 * hop * (.6 - hop) * 2.2)
        if k in ("walker", "dark"):
            return (s * max(.5, -u * 4.5 + .5), .0) if u < 0 else (s * (.5 + .1 * math.sin(t * 8)), 0)
        if k in ("flyer", "ghost"):
            d = max(-.5, -u * self.speed + .5); a = self.ang + .5 * math.sin(t * 3 + self.phase)
            return (d * math.cos(a), d * math.sin(a))
        if k == "bat":
            d = max(.3, -u * 7 + .3); a = self.ang + 1.2 * math.sin(t * 11 + self.phase) * min(1, d / 3)
            return (d * math.cos(a) + .4 * math.sin(t * 23), d * math.sin(a) + .4 * math.cos(t * 19))
        if k == "projectile":
            d = -u * self.speed; return None if u > .05 else (max(0, d) * math.cos(self.ang), max(0, d) * math.sin(self.ang))
        if k == "laser":
            return (0, 0) if -.12 < u < .25 else None
        if k == "worm":                                           # comes up through the ground from below, then bends past me
            d = -u * 9; return (s * 1.5 * math.sin(t * 2), max(-6.0, d))
        if k == "boss":
            d = max(-1.0, -u * 3); return (s * (d + self.size / 2 + .5), -.5)
        if k == "falling":
            return (s * .3, min(.0, u * 20)) if u < .3 else None
        if k == "place": return None                              # nothing to see: the place itself hurts
        raise ValueError(k)

    def draw(self, a, kk, t, lit):
        p = self.at(t)
        if p is None: return
        x, y = ME[0] + p[0] * TILE, ME[1] + p[1] * TILE; k, z = self.kind, self.size * TILE
        f = 1.0 if k in GLOW else light(a, kk, x, y) * self.bright; c = tuple(min(255, v * f) for v in self.color)
        if k in ("slime",): ellipse(a, kk, x, y, z * .75, z * .6, c, .85, flat=True); ellipse(a, kk, x - z * .25, y - z * .2, z * .12, z * .1, (255, 255, 255), .5 * f)
        elif k in ("walker", "dark"): rect(a, kk, x, y + 4, z * 1.6, z * 2.6, c); rect(a, kk, x, y - z * 1.2, z * 1.2, z * .9, tuple(v * .8 for v in c))
        elif k in ("flyer", "ghost"): ellipse(a, kk, x, y, z, z, c, self.alpha); ellipse(a, kk, x + z * .3, y, z * .35, z * .35, (20, 20, 20), self.alpha)
        elif k == "bat": ellipse(a, kk, x, y, z * 1.4, z * .5, c); ellipse(a, kk, x, y, z * .5, z * .6, tuple(v * .7 for v in c))
        elif k == "projectile":
            ellipse(a, kk, x, y, z * 2.5, z * 2.5, c, .35, add=True); ellipse(a, kk, x, y, z, z, (255, 250, 220), 1.0, add=True)
            line(a, kk, (x, y), (x + math.cos(self.ang) * z * 6, y + math.sin(self.ang) * z * 6), z * .6, c, .6)
        elif k == "laser":
            src = (ME[0] + 18 * TILE * math.cos(self.ang), ME[1] + 18 * TILE * math.sin(self.ang)); line(a, kk, src, (x, y), 3, c, .9)
        elif k == "worm":
            for i in range(10):
                q = self.at(t - i * .06)
                if q: ellipse(a, kk, ME[0] + q[0] * TILE, ME[1] + q[1] * TILE, z, z, tuple(v * (1 - i * .04) for v in c))
        elif k == "boss": ellipse(a, kk, x, y, z / 2, z / 2.4, c); ellipse(a, kk, x - self.side * z * .15, y - z * .1, z * .12, z * .12, (255, 255, 255), f)
        elif k == "falling": ellipse(a, kk, x, y, z, z, c); line(a, kk, (x, y), (x, y - z * 5), z * .5, (255, 200, 120), .5)

    def touching(self, t):
        if self.kind == "place": return t >= CONTACT
        p = self.at(t)
        if p is None: return False
        if self.kind == "laser": return True
        reach = (self.size / 2 if self.kind == "boss" else self.size * .8) + 1.0
        return abs(p[0]) < reach and abs(p[1]) < reach + .6


# ---------- effects of a hit, drawn like the game: a heart goes dark, a red number rises, the land jumps away ----------
def hurt(a, k, hearts_lost):
    g = a[int(8 * k):int(54 * k), int(1225 * k):int(1425 * k)].astype(np.int16)
    lit = (g[..., 0] > 170) & (g[..., 1] < 80) & (g[..., 2] < 120)
    cols = np.nonzero(lit.any(0))[0]
    if len(cols) and hearts_lost:
        cut = cols.max() - hearts_lost * 25 * k                                    # a heart is about 25 reference points wide
        sub = a[int(8 * k):int(54 * k), int(1225 * k):int(1425 * k)]; m = lit.copy(); m[:, :max(0, int(cut))] = False; sub[m] = (57, 4, 5)


def number(a, k, t_since):
    from PIL import Image, ImageDraw
    if not 0 <= t_since < .7: return a
    im = Image.fromarray(a); d = ImageDraw.Draw(im); y = (ME[1] - 50 - t_since * 40) * k
    d.text((ME[0] * k - 6, y), str(7 + int(t_since * 0) % 9), fill=(255, 70, 70)); return np.asarray(im).copy()


def shift(a, dx, dy):
    """The land jumps opposite to my knockback; the bar and hearts (top 70 points) stay."""
    dx, dy = int(dx), int(dy)
    if not (dx or dy): return a
    out = a.copy(); top = int(70 * a.shape[0] / H)
    out[top:] = np.roll(np.roll(a[top:], dy, 0), dx, 1); return out


def scenario(frames, kind, seed, sensor_name):
    """One attack (or none: kind None) on one clip, through a fresh sensor. Returns truth and what the sensor said per look."""
    rnd = random.Random(seed); att = Attacker(kind, rnd) if kind else None; sensor = make(sensor_name)
    k = frames[0].shape[1] / W; rows = []; hit_t = None; kx = ky = 0.0; lost = 0
    for i, f in enumerate(frames):
        t = i / FPS; a = f.copy()
        if att:
            if hit_t is None and att.touching(t): hit_t = t; p = att.at(t) or (math.cos(att.ang), math.sin(att.ang)); n = math.hypot(*p) or 1; kick = (-p[0] / n, -p[1] / n); lost = 1
            if hit_t is not None and kind == "place":                       # every half second, no knockback
                lost = 1 + int((t - hit_t) / .5)
            elif hit_t is not None:
                u = t - hit_t; m = 1.6 * TILE * k * (1 - math.exp(-u / .1)); kx, ky = -kick[0] * m, -kick[1] * m * .5   # I fly away from it: the land moves toward it
            a = shift(a, kx, ky); att.draw(a, k, t, 1.0)
            if hit_t is not None: hurt(a, k, lost); a = number(a, k, (t - hit_t) % .5 if kind == "place" else t - hit_t)
        threats = sensor.look(Frame(a, t))
        p = att.at(t) if att else None
        rows.append({"t": t, "true": None if p is None else (ME[0] + p[0] * TILE, ME[1] + p[1] * TILE),     # it follows me: drawn where I am
                     "touch": bool(att and att.touching(t)), "th": [(round(x, 1), round(y, 1), round(d, 2), s) for x, y, d, s in threats],
                     "hit": bool(getattr(sensor, "hit_now", False)), "class": getattr(sensor, "hit_kind", None) if getattr(sensor, "hit_now", False) else None})
    return {"kind": kind, "seed": seed, "contact": hit_t, "rows": rows, "size": att.size if att else 0}


def make(name):
    if name == "v1": return V1()
    if name == "v2":
        import danger; return danger.Danger()
    raise ValueError(name)


class V1:
    """The sensor before the redesign: day.Sense (motion, bars, ghosts) with a life drop as its only effect."""
    def __init__(self):
        import player as pl
        _a = sys.argv; sys.argv = ["x"]; import day; sys.argv = _a
        self.day, self.feel = day, pl.Feel(); self.sense = day.Sense(pl.Tracker()); self.past = []; self.hurt_t = -9; self.hit = True; self.hit_now = False

    def look(self, s):
        self.feel.look(s); L = self.day.life(s); now = s.time; self.hit_now = False
        if L is not None:
            recent = [v for t0, v in self.past if now - t0 < .7]; self.past.append((now, L)); del self.past[:-60]
            if recent and L < max(recent) - .06 and now - self.hurt_t > .7: self.hurt_t = now; self.hit_now = True
        return [(x, y, d, type(q).__name__) for d, x, y, q in self.sense.look(s, self.feel, now, self.hurt_t)]


def score(res, base_false):
    """Per scenario: warned (s before contact, or None), knew at contact, direction error (degrees), false alarms a second."""
    c = res["contact"]; rows = res["rows"]
    if c is None: return None
    ci = int(round(c * FPS)); reach = 2.0 + res["size"] / 2
    def near(r):
        return r["true"] is not None and any(math.hypot(x - r["true"][0], y - r["true"][1]) < reach * TILE for x, y, d, s in r["th"])
    warn = [i for i in range(max(0, ci - FPS), max(0, ci - 3)) if near(rows[i])]
    first = None
    for i in range(ci - 3, max(0, ci - FPS) - 1, -1):                          # the warning that lasts up to 0.1 s before contact
        if i in warn: first = i
        elif first is not None and i < first - 3: break
    knew = any(rows[i]["hit"] or any(d < 3 for x, y, d, s in rows[i]["th"]) for i in range(ci, min(len(rows), ci + 7)))
    r = rows[min(ci + 9, len(rows) - 1)]; err = None                              # 0.3 s after contact: what I would strike at
    if r["th"] and r["true"] is not None:
        x, y, d, s = min(r["th"], key=lambda q: q[2]); a1 = math.atan2(y - ME[1], x - ME[0]); a2 = math.atan2(r["true"][1] - ME[1], r["true"][0] - ME[0])
        err = abs((math.degrees(a1 - a2) + 180) % 360 - 180) if math.hypot(r["true"][0] - ME[0], r["true"][1] - ME[1]) > 8 else 0
    classes = [rows[i]["class"] for i in range(ci, len(rows)) if rows[i]["class"]]
    if res["kind"] == "place": first, err = None, None
    return {"kind": res["kind"], "warned": None if first is None else (ci - first) / FPS, "knew": knew, "dir": err, "class": classes[-1] if classes else None}


def false_rate(res):
    return sum(1 for r in res["rows"] if any(d < 6 for x, y, d, s in r["th"])) / len(res["rows"])


def work(job):
    film, start, kinds, seed, sensor = job
    try:
        frames = clip(film, start)
        if len(frames) < LONG * FPS * .9: return []
        sys.argv = ["x"]; import day
        f0, f1 = Frame(frames[0], 0), Frame(frames[-1], 0)
        if day.life(f0) is None or day.life(f1) is None: return []                 # a menu or the map: not a fight scene
        base = scenario(frames, None, seed, sensor); out = [{"kind": None, "false": false_rate(base), "film": film[-6:-4], "start": start}]
        for i, kind in enumerate(kinds):
            res = scenario(frames, kind, seed * 100 + i, sensor); s = score(res, out[0]["false"])
            if s: s.update(film=film[-6:-4], start=start); out.append(s)
        return out
    except Exception as e:
        return [{"error": repr(e), "film": film, "start": start}]


def lengths():
    import av
    out = {}
    for f in FILMS:
        c = av.open(f); out[f] = (c.duration or 0) / 1e6; c.close()
    return out


def report(results):
    by = {}
    for r in results:
        if r.get("kind"): by.setdefault(r["kind"], []).append(r)
    fa = [r["false"] for r in results if r.get("kind") is None and "false" in r]
    print(f"{'kind':10} {'n':>4} {'warned':>7} {'lead s':>7} {'knew':>6} {'dir err':>8}")
    for k in KINDS:
        rs = by.get(k, [])
        if not rs: continue
        w = [r["warned"] for r in rs if r["warned"] is not None]; d = [r["dir"] for r in rs if r["dir"] is not None]
        print(f"{k:10} {len(rs):4} {len(w) / len(rs):7.0%} {np.median(w) if w else 0:7.2f} {sum(r['knew'] for r in rs) / len(rs):6.0%} {np.median(d) if d else float('nan'):8.0f}")
    cls = {}
    for r in results:
        if r.get("kind") and r.get("class"): cls.setdefault(r["kind"], {}).setdefault(r["class"], 0); cls[r["kind"]][r["class"]] += 1
    if cls: print("hit classes:", {k: v for k, v in cls.items()})
    print(f"threat within 6 tiles in {np.mean(fa):.0%} of looks with no attacker drawn ({len(fa)} clips)")
    errs = [r for r in results if "error" in r]
    if errs: print(len(errs), "errors, first:", errs[0])


if __name__ == "__main__":
    from multiprocessing import Pool
    sensor, n = sys.argv[1], int(sys.argv[2]); kinds = sys.argv[3].split(",") if len(sys.argv) > 3 else KINDS
    L = lengths(); rnd = random.Random(7); jobs = []
    for i in range(n):
        film = rnd.choice([f for f in FILMS if L[f] > 20]); jobs.append((film, round(rnd.uniform(5, L[film] - 5), 2), kinds, 1000 + i, sensor))
    t0 = time.time(); results = []
    with Pool(int(os.environ.get("CORES", 14))) as p:
        for i, out in enumerate(p.imap_unordered(work, jobs)):
            results += out; print(f"{i + 1}/{n} clips, {time.time() - t0:.0f} s", flush=True) if (i + 1) % 7 == 0 else None
    os.makedirs(os.path.join(HERE, "bench"), exist_ok=True)
    json.dump(results, open(os.path.join(HERE, "bench", f"danger_{sensor}_{n}.json"), "w"), default=float)
    print(f"{sensor}: {n} clips in {time.time() - t0:.0f} s"); report(results)
