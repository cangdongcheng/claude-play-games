"""day.py chop SECONDS a|d     fell trees toward one side with the axe and smart cursor; fight what comes; leave when hurt by what I cannot see
day.py hide SECONDS           dig 6 tiles straight down (pickaxe, smart cursor), roof the shaft with wood, then hold there (night)
day.py fight SECONDS          hold my spot with the sword, auto swing at the nearest creature

One fast loop (about 20 looks a second), built after the 19 Dec quiz (deaths 62-64): I aimed at trees and slimes by hand from shrunken
screenshots 3-5 s old and swung into nothing. Here every aim comes from the newest picture, in the same loop that swings and reads life.
- Trees: smart cursor (Ctrl) finds the trunk; I only point toward the side and hold use (the player: "press control to auto chop").
- Creatures: player.Tracker (what moves over the land; health bars confirm). Aim where it will be 0.1 s ahead, sword in hand, stand.
- Life: bright heart red against the dark red of lost hearts, so the scale needs no calibration.
- Hurt with nothing in sight, or life under 35 %: walk away from the last thing seen (or onward), no swinging at air.
All keys are let go at the end, whatever happens. Never presses Escape."""
import os, sys, threading, time
import numpy as np
import win32api, win32con
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP]
import gamepad, player as pl, probe_hunter as ph, terra_io as t, windows as w

A, D, CTRL = 0x41, 0x44, 0xA2
TILE = pl.TILE                                            # 12.14 reference points
ME = pl.ME                                                # (728, 405): I stand in the middle
# Smart cursor is set to Toggle in this game (Settings > Cursor, read 19 Dec): Ctrl flips it. Holding Ctrl as I first did flipped it
# on in one run and off in the next. smart_on() finds the state from the picture and flips it only when needed.
SWORD, PICK, AXE, WOOD = (int(os.environ.get(k, d)) for k, d in (("SWORD_SLOT", 1), ("PICK_SLOT", 2), ("AXE_SLOT", 3), ("WOOD_SLOT", 5)))
SHOTS = os.path.join(UP, "deaths", "hits")                 # pictures from 1.5 s before each hit, to find what I could not see


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


key = gamepad.key                                       # one key down or up (gamepad.py)


class Hands:
    def __init__(self):
        self.c = ph.Controls(gamepad.hwnd(), False); self.down = set(); self.mouse = False

    def keys(self, want):
        for k in self.down - want: key(k, False)
        for k in want - self.down: key(k, True)
        self.down = set(want)

    def use(self, on):
        if on != self.mouse:
            gamepad.mouse(on); self.mouse = on

    def stab(self, x, y):
        """Point past the creature, on the same line from me: the eyes blank 2 tiles round the pointer (player.Tracker hides my own
        mouse), so pointing AT a slime hid it the moment I attacked (19 Dec, death 65: "0 creatures in sight" with a slime on me)."""
        dx, dy = x - ME[0], y - ME[1]; d = max(1.0, float(np.hypot(dx, dy)))
        self.aim(x + dx / d * 55, y + dy / d * 55)

    def aim(self, x, y):
        self.c.aim(float(np.clip(x, 330, 1130)), float(np.clip(y, 90, 760)))        # never on the bar or the minimap

    def slot(self, n):
        """Click the slot on the bar (number keys and the wheel missed in the quiz). The mouse goes back where it was aimed."""
        self.use(False); self.c.aim(34 + 32.6 * (n - 1), 34); time.sleep(.03)
        win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.1); win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(.05)

    def free(self):
        self.use(False); self.keys(set())


def yellow(s):
    g = s.crop(0, (ME[0] - 90, ME[1] - 70, ME[0] + 90, ME[1] + 70)).astype(np.int16)
    r, gr, b = g[..., 0], g[..., 1], g[..., 2]                # the box is see-through amber (170, 111, 40 at dusk); an outline round
    return (r > 90) & (r * 20 > gr * 27) & (r > b * 5 // 2) | (r > 140) & (gr > 130) & (b < 80)   # things I can use is yellow (162, 154, 51)


def smart_set(s, h, want):
    """With a tool in hand, smart cursor draws a yellow box round the tile it picks. Flip Ctrl, compare the yellow that came or went
    near me: the box came = it is on now. Flip back if that is not what I want. Always wanted on: point FAR in a direction and hold
    use, and it digs or chops along that line (the player, 19 Dec: "you just point to a direction far and you can dig in that
    direction"). I had pointed 2 tiles aside, it took the slope beside me, and I wrongly turned it off."""
    h.use(False); time.sleep(.05); s.look(); a = yellow(s)
    key(CTRL, True); time.sleep(.1); key(CTRL, False); time.sleep(.12); s.look(); b = yellow(s)
    came, went = int((b & ~a).sum()), int((a & ~b).sum())
    say(f"smart cursor: yellow came {came}, went {went}")
    if max(came, went) < 12: return None
    if (came > went) != want: key(CTRL, True); time.sleep(.1); key(CTRL, False); time.sleep(.1)
    return want


def save(shots):
    from PIL import Image
    for name, g in shots: Image.fromarray(g).save(os.path.join(SHOTS, name))


LIT_PER_HEART = 136                                       # bright red pixels of one full heart (Claude 4, 20 Dec: 5 hearts, each 136 bright + 76 dark outline)


def runs(v):
    """Index runs where v is True: [(first, last), ...]."""
    out, start = [], None
    for i, x in enumerate(list(v) + [False]):
        if x and start is None: start = i
        if not x and start is not None: out.append((start, i - 1)); start = None
    return out


def life(s):
    """0..1 from the hearts: bright red over what the hearts on the screen hold when full (cells x 136). None if no hearts are found
    (bag, map, death screen). Bright over bright + dark, as before 20 Dec, read 64 % at full life: a full heart's outline is dark red."""
    g = s.crop(0, (1225, 8, 1425, 54)).astype(np.int16)
    lit = (g[..., 0] > 170) & (g[..., 1] < 80) & (g[..., 2] < 120); dark = (g[..., 0] > 35) & (g[..., 0] < 95) & (g[..., 1] < 20) & (g[..., 2] < 20)
    heart = lit | dark
    if heart.sum() < 30: return None
    cells = sum(1 for a, b in runs(heart.any(1)) for c, d in runs(heart[a:b + 1].any(0)))          # rows of hearts, then hearts in each row
    return min(1.0, lit.sum() / (LIT_PER_HEART * max(1, cells)))


class Watch:
    """The player's rule (19 Dec, quiz 2, after 25 s of swinging at nothing): "if you dont get outcome for your intended goal after a
    while, you should check if sth is wrong". Each skill names its outcome and a deadline; with none by then, check in order: a menu or
    the bag, the slot, smart cursor, a step aside; a third stall freezes the game and keeps a picture for me to look at."""
    def __init__(self, goal, deadline):
        self.goal, self.deadline, self.last, self.tries, self.bar = goal, deadline, time.time(), 0, None

    def done(self, now, what=""):
        if self.tries: say(f"{self.goal}: outcome again ({what}) after {self.tries} check(s)")
        self.last, self.tries = now, 0

    def gained(self, s, now, lit):
        """Anything picked up shows on the bar: the bar changes outside the lit slot (whose look changes when chosen)."""
        g = s.crop(0, (0, 0, 380, 60))[::2, ::2].astype(np.int16); x0 = int((19 + 32.3 * ((lit or 1) - 1) - 6) / 380 * g.shape[1]); x1 = x0 + int(52 / 380 * g.shape[1])
        g[:, max(0, x0):x1] = 0
        if self.bar is not None and self.bar.shape == g.shape and np.abs(g - self.bar).mean() > 1.2: self.done(now, "the bar changed")
        self.bar = g

    def stalled(self, now): return now - self.last > self.deadline


def check(watch, s, h, want, side, now):
    """No outcome by the deadline: what is wrong? Returns True to stop the loop."""
    watch.tries += 1; watch.last = now; lit = lit_slot(s)
    if life(s) is None:
        h.free(); say(f"STUCK ({watch.goal}): no hearts on the screen, a menu or the map is open"); return True
    if lit != want and watch.tries < 3:                                       # an obvious fix gets two tries; a fix that does not work is a bigger problem
        say(f"stuck ({watch.goal}): slot {lit} lit, not {want}: choosing it again"); h.slot(want); return False
    if watch.tries == 1 or watch.tries == 2 and lit != want:
        key(CTRL, True); time.sleep(.1); key(CTRL, False); say(f"stuck ({watch.goal}): nothing for {watch.deadline} s: flipped smart cursor"); return False
    # not obvious: the player (19 Dec) "for bigger problems, you can use your brain to think". Freeze and hand it to me with a picture.
    from PIL import Image
    pic = os.path.join(SHOTS, time.strftime("%H%M%S") + "_stuck.png"); Image.fromarray(s.crop(0, (0, 0, 1456, 819)).copy()).save(pic)
    h.free(); w.park(); say(f"STUCK ({watch.goal}): no outcome after the obvious checks (menu, slot, smart cursor); game frozen for thinking: {pic}")
    global STUCK; STUCK = pic; return True


STUCK = None                                                                   # the picture of a stall the script could not explain


def lit_slot(s):
    for n in range(10):
        r, g, b = s.crop(0, (19 + 32.3 * n, 18, 27 + 32.3 * n, 23)).reshape(-1, 3).mean(0)
        if r > 170 and g > 140 and b < 130: return n + 1


class BarFoe:
    """A health bar with no moving shape over it: a creature sitting still on me (my own body hides it from the motion eye)."""
    bar = True; size = 30

    def __init__(self, x, y): self.x, self.y = x, y

    def at(self, t): return self.x, self.y


class Ghost(BarFoe):
    """A creature that came at me and vanished: most likely on me now, inside the body box the motion eye leaves out (film
    player_07 at 30.6 s: a yellow slime tracked at 6.7 tiles, gone 0.3 s later, then the hit). Kept 1.2 s, moved on as it went."""
    bar = False


class Sense:
    """Creatures near me, from one picture: what moves (player.Tracker) and health bars. A bar alone was once a flower, a wall or a
    lamp (player.py), so it counts only within 3 tiles, and only if it stood there in the bar look before too, or I was just hit.
    Returns [(tiles away, x, y on the screen 0.1 s ahead, track)], nearest first."""
    def __init__(self, eyes):
        self.eyes, self.harmless, self.seen, self.before, self.last = eyes, [], 0, [], []

    def look(self, s, feel, now, hurt_t=-9):
        foes = []
        for q in self.eyes.look(s, feel):
            x, y = q.at(now + .1); x, y = x - feel.x + ME[0], y - feel.y + ME[1]
            d = np.hypot(x - ME[0], y - ME[1]) / TILE; lx, ly = q.at(now)
            if any(abs(m[0] - lx) < 45 and abs(m[1] - ly) < 45 and now < m[2] for m in self.harmless) and not q.bar:
                for m in self.harmless:
                    if abs(m[0] - lx) < 45 and abs(m[1] - ly) < 45: m[:2] = [lx, ly]
                continue
            if d < 9: foes.append((d, x, y, q))
        for seen in self.last:                                            # seen within 8 tiles, coming my way, now gone
            lx, ly, vx, vy, t1 = seen; age = now - t1; x0, y0 = lx - feel.x + ME[0], ly - feel.y + ME[1]
            d0 = np.hypot(x0 - ME[0], y0 - ME[1]) / TILE; step = min(age, .4) * np.hypot(vx, vy) / TILE      # on its way, but not through me
            x, y = (x0 + (ME[0] - x0) * min(1, step / d0) * max(0, 1 - 1 / d0), y0 + (ME[1] - y0) * min(1, step / d0) * max(0, 1 - 1 / d0)) if d0 > 1 else (x0, y0)
            d = np.hypot(x - ME[0], y - ME[1]) / TILE
            if age < .8 and not any(np.hypot(f[1] - x, f[2] - y) < TILE * 2.5 for f in foes):    # (until 19 Dec 12:30 every blink became a ghost "2 tiles away": a third of the alarms were false)
                g = Ghost(x - ME[0] + feel.x, y - ME[1] + feel.y); g.seen = seen; foes.append((d, x, y, g))
        keep = []
        for d, x, y, q in foes:
            if isinstance(q, Ghost): keep.append(q.seen); continue
            lx, ly = q.at(now); vx, vy = getattr(q, "vx", 0), getattr(q, "vy", 0)
            toward = -(vx * (x - ME[0]) + vy * (y - ME[1]))                # > 0: coming my way
            followed = len(getattr(q, "path", ())) >= 4                   # a blink of one or two looks is no creature (9 % false alarms)
            if followed and (d < 3 and toward > 2 * TILE * d * TILE or toward > 8 * TILE * d * TILE):   # close and coming, or closing faster than 8 tiles a second
                keep.append((lx, ly, vx, vy, now))
        self.last = keep
        t0, bars = self.eyes.bars
        if t0 != self.seen:                                               # a new bar look (every second picture)
            self.seen = t0; land = [(bx - ME[0] + feel.x, by - ME[1] + feel.y) for bx, by, *_ in bars]
            for lx, ly in land:
                x, y = lx - feel.x + ME[0], ly - feel.y + ME[1]; d = np.hypot(x - ME[0], y - ME[1]) / TILE
                steady = any(np.hypot(lx - u, ly - v) < TILE * 1.5 for u, v in self.before)
                if d < 3 and (steady or now - hurt_t < 3) and not any(np.hypot(f[1] - x, f[2] - y) < TILE * 1.5 for f in foes):
                    foes.append((d, x, y, BarFoe(lx, ly)))
            self.before = land
        foes.sort(key=lambda f: f[0])
        return foes


def main(mode, seconds, side=1):
    w.bring_to_front(gamepad.hwnd()); time.sleep(.2)
    import danger
    s, h, dz = pl.Screen(), Hands(), danger.Danger(); feel = dz.feel; t.grab = s.crop   # what can hurt me: danger.py (docs/danger_design.md)
    harmless = dz.sense.harmless                                                  # [x, y, until] in land points: swung at, never showed a bar (the Guide, a bunny)
    strike, away_dir, xs = (0, 0, False), 0, []
    watch = Watch({"hide": "dig down", "chop": "wood", "fight": "fight"}[mode], {"hide": 2.5, "chop": 6.0, "fight": 1e9}[mode])                                   # (until, side, done) of the one strike at an unseen attacker
    swung = {}                                                                     # id of a track -> when I began to swing at it
    past = []; chase = 0; sweep = 0; ring = []; top = None; roofed = 0; os.makedirs(SHOTS, exist_ok=True)
    end = time.time() + seconds; was = None; hurt_t = 0; away = 0; last_foe = None; want_slot = None; walk_t = time.time(); n = 0; hits = fights = 0; place_n = 0; place_t = -9; side_until = 0; engaged = 0
    if mode in ("chop", "hide"):
        want_slot = AXE if mode == "chop" else PICK; h.slot(want_slot)
        h.aim(ME[0], ME[1] + 28 * TILE); time.sleep(.1); smart_set(s, h, True)
    try:
        while time.time() < end:
            s.look(); dz.look(s); now = s.time; n += 1; xs.append((now, feel.x)); del xs[:-90]
            if not t.is_foreground(gamepad.hwnd()):
                h.free(); say("the game is not in front: I stop"); break
            if n % 8 == 0: ring.append((now, s.crop(0, (328, 160, 1128, 640)).copy())); del ring[:-6]     # full size: half size hid the bars (19 Dec)
            L = life(s)
            if L is None:
                h.free(); time.sleep(.1); continue
            foes = dz.foes
            if dz.hit_now:                                                           # hearts, the red number, or both (danger.py)
                stamp = time.strftime("%H%M%S"); shots = [(f"{stamp}_{now - t0:.1f}s_before.png", g) for t0, g in ring] + [(f"{stamp}_hit.png", s.crop(0, (328, 160, 1128, 640)).copy())]
                threading.Thread(target=save, args=(shots,), daemon=True).start()           # writing 7 pictures takes longer than a fight can wait
                hits += 1; hurt_t = now; say(f"hit ({dz.hit_kind}): life {L:.2f}, {len(foes)} threats" + (f", nearest {foes[0][0]:.1f} tiles ({type(foes[0][3]).__name__})" if foes else ""))
                place_n = place_n + 1 if dz.hit_kind == "place" and now - place_t < 3 else int(dz.hit_kind == "place"); place_t = now if dz.hit_kind == "place" else place_t
                if place_n >= 2:                                                     # hit twice in 3 s with nothing seen and no knockback: lava, spikes, burning
                    went = xs[-1][1] - xs[0][1] if len(xs) > 1 else 0; away_dir = -1 if went > 0 else 1 if went < 0 else -side; away = now + 1.2
                elif dz.hit_kind in ("unseen", "place"): strike = (now + .9, 0, False); sweep = now + .67   # most often a slime ON me, hidden by my own body:
                # stab round me while I cannot be hurt (2/3 s after a hit, the player 20 Dec), until the knockback tells the side
                elif foes and foes[0][0] >= 6: chase = now + 3                          # it hurts me from afar (a Skunk, 19 Dec): go and strike it, or it goes on
            if now < strike[0] and not strike[2] and dz.hit_side:                        # the side is known (0.25 s after): one strike there, then step away
                if want_slot != SWORD: h.keys(set()); h.slot(SWORD); want_slot = SWORD; fights += 1
                h.keys(set()); h.aim(ME[0] + dz.hit_side * 3 * TILE, ME[1] - 6); h.use(True)
                strike = (strike[0], dz.hit_side, True); side_until = dz.hurt_t + .67
                sweep = 0; say(f"unseen hit from the {'right' if dz.hit_side > 0 else 'left'}: striking that side while I cannot be hurt"); continue
            was = L
            if foes: last_foe = foes[0][1] - ME[0]
            if L < .35 and now - hurt_t < 2 and (not foes or foes[0][0] > 2.5):         # low AND just hit: leave (low alone: dig in or rest)
                away = max(away, now + .5); away_dir = 0
            if now < side_until and not foes:                                        # the side is known and I cannot be hurt: keep stabbing there
                h.keys(set()); h.aim(ME[0] + strike[1] * 3 * TILE, ME[1] - 6); h.use(True); continue
            if now < sweep and not foes:
                if want_slot != SWORD: h.keys(set()); h.slot(SWORD); want_slot = SWORD; fights += 1
                k = int((sweep - now) / .27) % 3; h.keys(set())
                h.aim(*((ME[0], ME[1] - 70), (ME[0] - 60, ME[1] - 20), (ME[0] + 60, ME[1] - 20))[k]); h.use(True); continue
            if now < away and mode != "hide":                                        # walk away from the last thing seen, else onward
                go = away_dir or (-1 if (last_foe or 0) > 0 else 1 if last_foe else side)
                h.use(False); h.keys({A if go < 0 else D}); continue
            if foes and now < chase and foes[0][0] >= 2 and L >= .35:                # walk at what hurt me from afar, sword ready
                if want_slot != SWORD: h.keys(set()); h.slot(SWORD); want_slot = SWORD; fights += 1
                d, x, y, q = foes[0]; h.stab(x, y - 4); h.use(True); h.keys({D if x > ME[0] else A}); continue
            def coming(f):                                                           # moving my way (a slime hopping past or away is left alone)
                q = f[3]; return (ME[0] - f[1]) * getattr(q, "vx", 0) > 0 and abs(getattr(q, "vx", 0)) > 20
            if now < engaged and foes and foes[0][0] < 9: engaged = now + 2             # committed: the fight goes on while it is near
            q0 = foes[0][3] if foes else None                                     # a fight starts on evidence of an enemy: it comes at me, shows a bar, or just
            start = foes and foes[0][0] < 6 and (coming(foes[0]) or getattr(q0, "bar", 0) or type(q0).__name__ in ("Mark", "Ghost") or now - hurt_t < 1.5)   # hurt me.
            # A townsperson walks about near me and is none of these (the player, 20 Dec: "you keep swinging your sword at the Guide")
            if mode != "hide" and (start or now < engaged and foes): engaged = max(engaged, now + 2)
            if foes and (mode == "hide" and roofed < 4 and foes[0][0] < 2.5 or mode != "hide" and now < engaged):   # FIGHT (while digging in: only what touches me): sword in hand, aim from this picture, stand
                if want_slot != SWORD or n % 40 == 0 and lit_slot(s) != SWORD:
                    h.keys(set()); h.slot(SWORD); want_slot = SWORD; fights += 1
                    say(f"fight: {type(foes[0][3]).__name__} at {foes[0][0]:.1f} tiles, bar {getattr(foes[0][3], 'bar', None)}, size {getattr(foes[0][3], 'size', 0):.0f}, {len(foes)} in sight")
                d, x, y, q = foes[0]; first = swung.setdefault(id(q), now)
                if not q.bar and d < 2.5 and now - first > .7:                       # within reach 1.5 s and no bar: it cannot be hurt, or is no creature
                    lx, ly = q.at(now); harmless.append([lx, ly, now + 120]); say(f"friendly or harmless at {d:.1f} tiles (struck, no bar): left alone 2 min"); continue
                h.keys(set()); h.stab(x, y - 4); h.use(True); continue
            if mode == "fight" or mode == "hide" and roofed >= 4 or now < engaged:      # committed to a fight with nothing in sight now: sword
                h.free(); continue                                                   # in hand, wait for it (the player, 20 Dec: "be determined to do one thing")
            watch.gained(s, now, want_slot)
            if watch.stalled(now) and check(watch, s, h, want_slot, side, now): break
            if mode == "hide":                                                       # pickaxe under the feet, left and right half in turn
                if top is None: top = feel.y; deepest = 0.0
                down = abs(feel.y - top) / TILE
                if down > deepest + .5: deepest = down; watch.done(now, f"down {down:.1f} tiles")
                if down < 6:
                    if want_slot != PICK: h.free(); h.slot(PICK); want_slot = PICK
                    h.aim(ME[0], ME[1] + 28 * TILE); h.keys(set()); h.use(True); continue           # far straight below: smart cursor digs down
                if want_slot != WOOD: h.free(); h.slot(WOOD); want_slot = WOOD; say(f"down {down:.1f} tiles: roof")
                h.aim(ME[0] + (-6 if roofed % 2 else 6), ME[1] - 2.2 * TILE); h.use(True); time.sleep(.15); h.use(False); roofed += 1
                if roofed == 4: say("roofed: holding")
                continue
            # CHOP: axe, smart cursor, point ahead at trunk height, hold use; a short step every 1.2 s to reach the next tree
            if want_slot != AXE or n % 40 == 0 and lit_slot(s) != AXE:
                h.free(); h.slot(AXE); want_slot = AXE
            h.aim(ME[0] + side * 30 * TILE, ME[1] - TILE)                             # far to the side: smart cursor finds the trunk on the way
            keys = set()
            if time.time() - walk_t > 1.4: walk_t = time.time()
            if time.time() - walk_t < .22: keys.add(D if side > 0 else A)
            h.keys(keys); h.use(True)
    finally:
        h.free()
        say(f"end: {n} looks, {hits} hits taken, {fights} fights, life {was}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], float(a[1]), -1 if len(a) > 2 and a[2] == "a" else 1)
    sys.exit(3 if STUCK else 0)                                                # 3 = stuck: look at the picture and think
