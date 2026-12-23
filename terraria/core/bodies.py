"""core/bodies.py   The body a unit acts through (the interface is in units.py): the live game, or a film with keys on paper.

    LiveBody()                   keys through gamepad (the dark guard, the one-path check); readings through readers.py
    FilmBody(path, start)        the pictures of a film; key/use/dig/walk only let the film run on for their seconds (on paper)
Only core/live.py may make a LiveBody send keys (gamepad refuses any other program)."""
import contextlib, os, sys, time, weakref
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
import readers

RUNS = os.path.join(HERE, "runs")
TILE = 1456 / 120                # one tile in reference points (units.TILE)


def save_png(a, tag, path=None):
    from PIL import Image
    os.makedirs(RUNS, exist_ok=True); path = path or os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S") + f"_{tag}.png")
    Image.fromarray(np.ascontiguousarray(a[..., :3])).save(path); return path


class LiveBody:
    def __init__(self):
        import gamepad, terra_io
        self.gp, self.io = gamepad, terra_io

    def now(self): return time.time()
    def grab(self, box): return self.io.grab(self.gp.hwnd(), box)

    def read(self, name):
        if name == "lit":                                           # the one fast reader a key needs: no full sweep of every reader
            import little_hands
            return readers.read("lit", fast={"lit": little_hands.lit()})
        return readers.read(name)

    def front(self):
        if not self.gp.playing(): raise RuntimeError("the game is not in front: nothing pressed")

    def key(self, digit): self.front(); self.gp.tap(0x30 + int(digit) % 10)        # a digit key; which slot it lights is learned (units.KeyMap)

    def wheel(self, notches):
        """One wheel turn; the wheel reaches only the window under the pointer (little_hands.slot)."""
        import win32api
        self.front(); l, u, w, h = self.io.client_rect(self.gp.hwnd()); x, y = win32api.GetCursorPos()
        if not (l < x < l + w and u < y < u + h): self.gp.point(800, 380); time.sleep(.1)
        self.gp.wheel(notches)

    def wait(self, s): time.sleep(s)

    def vitals(self):
        """life (points) and slain, the readings that hold, from one look. Unknown life = None."""
        f = readers.fast_all(lambda _h, box: self.grab(box)); l, d = readers.read("life", fast=f), readers.read("slain", fast=f)
        return dict(life=l.value if l.known else None, slain=bool(d.value) if d.known else False, night=f.get("night"))

    def freeze(self, why=""):
        """At once: every key up, the desktop in front, so the game stands still ("Pause When Unfocused"; freeze.py)."""
        import windows
        try: self.gp._release_all()
        finally: ok = windows.park()
        print(f"FROZEN ({why}): " + ("the desktop is in front, the game stands still" if ok else "could NOT park the game"), flush=True); return ok

    def use(self, x, y, seconds):
        self.front(); self.gp.point(x, y); time.sleep(.05); self.gp.mouse(True)
        try: time.sleep(seconds)
        finally: self.gp.mouse(False)

    def dig(self, dx, dy, seconds): self.front(); return self.gp.dig_toward(dx, dy, seconds=seconds)

    # 21 Dec night (units mount, throw, open): a game action by its own binding, a push measured by the sliding land, a right click
    def bound(self, action):
        k = bindings().get(action)
        if not isinstance(k, int):
            raise RuntimeError(f"'{action}' has no keyboard key in the selected profile ({bindings().get('_profile')}): bind it in the game, never assumed")
        return k

    def press(self, action, seconds=.1):
        """The key bound to `action` (QuickMount, Throw, ...) held `seconds` (gamepad: the dark guard and the one path apply)."""
        k = self.bound(action); self.front(); self.gp.key(k, True)
        try: time.sleep(seconds)
        finally: self.gp.key(k, False)

    def push(self, way, seconds, every=.05):
        """The walk key that way held `seconds`, the land's slide read all the while (player.Feel, as LoopBody.x): -> tiles gained
        that way. Weak: Feel refuses a slide over about 34 tiles/s (420 points/s): a faster ride reads short."""
        import player
        k = self.bound("Right" if way == "east" else "Left"); f = player.Feel()
        class S: pass
        def look():
            s = S(); s.crop = lambda _h, box: self.grab(box); s.time = time.time(); f.look(s)
        self.front(); look(); self.gp.key(k, True); t0 = time.time()
        try:
            while time.time() - t0 < seconds: time.sleep(every); look()
        finally: self.gp.key(k, False)
        return f.x / (1456 / 120) * (1 if way == "east" else -1)

    def right(self, x, y, seconds=.2):
        """A right click held `seconds` at (x, y) reference points (CLAUDE.md: about .15-.2 s; the dark guard refuses it in the dark)."""
        import win32con
        self.front(); self.gp.point(x, y); time.sleep(.05); self.gp._me(win32con.MOUSEEVENTF_RIGHTDOWN)
        try: time.sleep(seconds)
        finally: self.gp._me(win32con.MOUSEEVENTF_RIGHTUP)

    def walk(self, side, tiles):
        """The existing walker (agent.walk) until `tiles` are gained; its own ledger row written beside the trace."""
        import game, agent, live
        self.front(); g = game.Game(dry=False, life=100.0, leave=True); g.life_given = True
        io = live.Live(g, wall=time.time() + tiles + 15); base = os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S") + "_live_walk")
        x0 = {}
        def until(s, floor):
            x0.setdefault("x", s.x); return (s.x - x0["x"]) * side >= tiles
        try:
            row = agent.Run(io, agent.Ledger(base + ".ledger.jsonl", where="live")).do(f"walk {side:+d}", f"{tiles} tiles",
                                                                                      agent.walk(side, budget=tiles + 10.0, until=until, light=live.lamp_of(None)))
            return (io.s.x - x0.get("x", io.s.x)) * side if io.s else 0.0, row.got
        except live.Stop as e:
            return ((io.s.x - x0["x"]) * side if io.s and "x" in x0 else 0.0), f"stopped: {e}"
        finally:
            io.free(); g.close()

    def picture(self, tag): return save_png(self.grab((0, 0, 1456, 819)), tag)

    def keys_down(self): return sorted(self.gp._downs)


class FilmBody:
    """A film as the world: grab reads its current picture; every act lets the film run on by its seconds. Nothing is pressed."""
    keymap = None                                                       # a film teaches no key: nothing is written to keymap.json

    def __init__(self, path, start=0.0):
        import av
        self.path, self.av = path, av; self.open(); self.seek(start)

    def open(self):
        self.c = self.av.open(self.path); self.frames = self.c.decode(video=0); self.t = -1.0; self.a = None

    JUMP = 5.0                       # s ahead (or any way back) from which I jump to the key picture before t instead of reading every picture

    def jump(self, t):
        """To the last key picture at or before t (21 Dec: reading a 33 min film from its start took 4 min for one late picture).
        False when the film cannot (no index yet, a film still being written): then the old way, picture by picture."""
        try:
            self.c.seek(max(0, int((t - .5) * 1e6))); frames = self.c.decode(video=0); f = next(frames, None)
        except Exception: f = None
        if f is None or f.time is None or float(f.time) > t: self.open(); return False
        self.frames, self.t, self.f = frames, float(f.time), f; return True

    def seek(self, t):
        if t < self.t or t - self.t > self.JUMP:
            if not self.jump(t) and t < self.t: self.open()
        while self.t < t:
            f = next(self.frames, None)
            if f is None: raise EOFError("film over")
            self.t = float(f.time); self.f = f
        self.a = self.f.to_ndarray(format="rgb24")[:, :1280]

    def now(self): return self.t
    def crop(self, _h, box):
        H, W = self.a.shape[:2]; kx, ky = W / 1456, H / 819
        return self.a[max(0, int(box[1] * ky)):int(box[3] * ky), max(0, int(box[0] * kx)):int(box[2] * kx)]
    def grab(self, box): return self.crop(None, box)

    def read(self, name):
        import terra_io, gamepad
        terra_io.grab = self.crop; gamepad.hwnd = lambda: 1                 # the fast readers read the film, never the game
        return readers.read(name, crop=self.crop)

    def wait(self, s): self.seek(self.t + s)
    def key(self, n): self.wait(.1)
    def wheel(self, n): self.wait(.1)
    def vitals(self):
        l, d = self.read("life"), self.read("slain"); return dict(life=l.value if l.known else None, slain=bool(d.value) if d.known else False)
    def freeze(self, why=""): print(f"(film: would freeze: {why})")
    def use(self, x, y, s): self.wait(s)
    def dig(self, dx, dy, s): self.wait(s); return None
    def press(self, action, seconds=.1): self.wait(max(.1, seconds))
    def push(self, way, seconds, every=.05): self.wait(seconds); return None
    def right(self, x, y, seconds=.2): self.wait(seconds)
    def walk(self, side, tiles): self.wait(tiles / 10.0); return 0.0, "film: no walker on paper here"
    def picture(self, tag): return save_png(self.a, "film_" + tag)
    def keys_down(self): return []


# ---------------------------------------------------------------- the body of the running loop (core/loop.py, core/holds.py)
# Channel commands are plain data (loop.py): legs {"move": "east"|"west", "jump": bool}; hand {"item": WORD, "use": bool} or
# {"look": True} or {"press": ACTION} (that action's bound key held while named); pointer {"toward": way, "far": bool}. apply() turns them into HELD keys and pointer moves, and lets go of what a
# channel no longer names. Keys come from the game's own bindings (input profiles.json, the selected profile), never assumed.
VK = {**{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"}, **{f"D{n}": 0x30 + n for n in range(10)}, "Space": 0x20, "Tab": 0x09,
      "LeftShift": 0xA0, "RightShift": 0xA1, "LeftControl": 0xA2, "RightControl": 0xA3, "LeftAlt": 0xA4, "RightAlt": 0xA5,
      "Mouse1": "L", "Mouse2": "R", "Mouse4": "X1", "Mouse5": "X2"}    # side buttons: the player binds slots 1 and 2 to them (20 Dec)                     # Escape is not here on purpose: a binding to it is refused, never pressed
WAYX = {"east": 1, "right": 1, "west": -1, "left": -1, "up": 0, "down": 0}
OPPX = ("east", "west")
WAYXY = {"east": (1, 0), "right": (1, 0), "west": (-1, 0), "left": (-1, 0), "down": (0, 1), "up": (0, -1),
         "down_east": (.2, 1), "down_west": (-.2, 1), "up_east": (1, -1), "up_west": (-1, -1)}      # 20 Dec: straight down dug one column of the two I stand on (film claude_29)
NEAR = .09                                              # the pointer near: the user's films, median while use is held (gamepad.FAR note)


def profiles_path():
    """The game's input profiles.json in the user's Documents (the shell's own folder: OneDrive moves it), else None."""
    cands = []
    try:
        from win32com.shell import shell, shellcon
        cands.append(shell.SHGetFolderPath(0, shellcon.CSIDL_PERSONAL, None, 0))
    except Exception:
        pass
    home = os.path.expanduser("~"); cands += [os.path.join(home, "Documents")]
    cands += [os.path.join(home, d, "Documents") for d in sorted(os.listdir(home)) if d.startswith("OneDrive")] if os.path.isdir(home) else []
    for c in cands:
        p = os.path.join(c, "My Games", "Terraria", "input profiles.json")
        if os.path.exists(p): return p
    return None


def bindings(path=None):
    """{action: key} of the SELECTED profile's mouse-and-keyboard bindings, the first bound key of each that maps to a key or button
    here; an action bound only to keys not in VK is missing (= unreadable, refused by whoever needs it). {} if the file is not read."""
    import json
    path = path or profiles_path()
    if not path: return {}
    try: d = json.load(open(path, encoding="utf-8-sig"))
    except Exception: return {}
    km = (d.get(d.get("Selected Profile", ""), {}) or {}).get("Mouse And Keyboard", {}) or {}
    out = {}
    for act, keys in km.items():
        for k in keys or []:
            if k in VK: out[act] = VK[k]; break
    out["_profile"] = d.get("Selected Profile"); out["_path"] = path
    return out


class Frame:
    """One picture per tick; crops in reference points (1456 x 819), as FilmBody.crop."""
    def __init__(self, a): self.a = a
    def crop(self, _h, box):
        H, W = self.a.shape[:2]; kx, ky = W / 1456, H / 819
        return self.a[max(0, int(box[1] * ky)):int(box[3] * ky), max(0, int(box[0] * kx)):int(box[2] * kx)]


class LiveEyes:
    """The live game: one full grab per tick."""
    film = False
    def now(self): return time.time()
    def frame(self):
        """The screen itself (terra_io.screen_grab), never terra_io.grab: game.Game replaces that with a crop of its own one
        picture, and after preflight the live loop of 20 Dec read that one picture for 60 s (deaths 73, 74 not felt)."""
        import gamepad, terra_io
        return getattr(terra_io, "screen_grab", terra_io.grab)(gamepad.hwnd(), (0, 0, 1456, 819))
    def advance(self, dt): pass


class FilmEyes:
    """A film as the world: the clock is the film's; advance() lets it run on."""
    film = True
    def __init__(self, path, start=0.0): self.f = FilmBody(path, start); self.goal = self.f.t
    def now(self): return self.f.t
    def frame(self): return self.f.a
    def advance(self, dt):
        """On by dt of film time, kept on an exact clock: frame times are multiples of 1/30 s, and stepping from the frame's own time
        lost a frame now and then (9 ticks a second of film where 10 were meant)."""
        self.goal += dt; self.f.seek(self.goal - 1e-3)


TOLD_LOSS = .05                  # (preflight.NEAR: a picture is not the grab a moment later) light on me lost since the telling, at most


def sight_kept(told, lit_then, dark, lit):
    """Does a told "blind = False" still hold, though its 5 s (readers.FRESH) are over? (23 Dec, 10:05:19: told at the loop's start,
    asked again 30 s later by the sheet's own answer to the walk's end, it had expired by the clock with nobody to renew it.) What was told
    is "in this light I can see": it holds while my own light reading says the light is there: not less on me than when it was told, or not
    blind by the guard's own cut. Lost light ends it, and the reason says so. -> (kept, why)."""
    import gamepad
    if told is not False: return False, "not told that I can see"
    if not gamepad.blind(dark, lit): return True, f"told not blind; light on me {lit:.0%} now, dark {dark:.0%}"
    if lit_then is not None and lit >= LIT_LEAST and lit >= lit_then - TOLD_LOSS: return True, f"told not blind at light {lit_then:.0%} on me, {lit:.0%} now"
    return False, f"told not blind, but the light on me fell to {lit:.0%} (then {'unread' if lit_then is None else f'{lit_then:.0%}'}): light first, then look"


def lit_best(lits, now):
    """(dark, lit) of the best-lit look of the last seconds kept (scene.KEEP: what a look showed is known that long), else now's."""
    return min(((d, l) for _, l, d in lits), key=lambda q: (q[0], -q[1]), default=now)


LIT_LEAST = .02                  # (gamepad.light_reading) under this nothing round me is lit at all: a telling cannot stand on it


class LiveHands:
    """Keys, button and pointer through gamepad (the dark guard and the one-path check apply to every key-down)."""
    paper = False
    def __init__(self):
        import gamepad; self.gp = gamepad
    def down(self, k, on):
        if k == "L": self.gp.mouse(on)
        elif k in ("X1", "X2"): self.gp.xbutton(k, on)
        elif k == "R":
            import win32api, win32con; win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN if on else win32con.MOUSEEVENTF_RIGHTUP, 0, 0)
        else: self.gp.key(k, on)
    def point(self, x, y):
        self.gp.point(x, y); import win32api; return win32api.GetCursorPos()
    def wheel(self, n): self.gp.wheel(n)
    def cursor(self):
        import win32api; return win32api.GetCursorPos()
    def front(self): return self.gp.playing()
    def let_go(self): self.gp._release_all()
    def park(self):
        import windows; return windows.park()
    said = ""                        # the smart cursor check's own words (box moved / noise): evidence, kept for the event
    def smart(self, dx, dy): return self.gp.smart_on(dx, dy, say=lambda m: setattr(self, "said", str(m)))      # blocks about 1 s: taps Ctrl, moves the pointer
    def allow_look(self, why):
        self.gp.allow_dark(why, .15)
    def allow(self, why, seconds): self.gp.allow_dark(why, seconds)          # one line in dark_overrides.log per renewal                    # the look IS getting light (as a torch click is): its key-down only, logged


class PaperHands:
    """Sends nothing: records what would have been sent, with the clock given."""
    paper = True
    def __init__(self, clock=lambda: 0.0): self.clock, self.log, self.at = clock, [], (0, 0); self.dark = None; self.until = -1.0
    def down(self, k, on):
        import gamepad
        if on and self.dark and self.clock() >= self.until and not gamepad._defence["why"] and self.dark(k): raise DarkPaper(f"dark guard (paper): key {k}")
        self.log.append((round(self.clock(), 2), "down" if on else "up", k))
    def point(self, x, y): self.at = (round(x), round(y)); self.log.append((round(self.clock(), 2), "point", self.at)); return self.at
    def wheel(self, n): self.log.append((round(self.clock(), 2), "wheel", n))
    def cursor(self): return self.at
    def front(self): return True
    def let_go(self): self.log.append((round(self.clock(), 2), "let go", None))
    def park(self): self.log.append((round(self.clock(), 2), "park", None)); return True
    def allow_look(self, why): self.log.append((round(self.clock(), 2), "allow look", why))
    def allow(self, why, seconds): self.until = self.clock() + min(5.0, seconds); self.log.append((round(self.clock(), 2), "allow dark", round(min(5.0, seconds), 2), why))
    def smart(self, dx, dy): self.log.append((round(self.clock(), 2), "smart cursor confirm", (dx, dy))); return True


class DarkPaper(RuntimeError):
    """Stand-in for gamepad.Dark on paper."""


class LoopBody:
    """The loop's body: apply({channel: command}), vitals(), need(names), freeze(), picture(); and what the stances and tasks read:
    reading(name), light(), patch(way), x() (my sideways place by the sliding land, reference points), knock(t), lit_is(word).
    eyes: LiveEyes | FilmEyes; hands: LiveHands | PaperHands. One picture and one sweep of the fast readers per tick."""
    PAUSE, TAP = .15, .1

    def __init__(self, eyes, hands, keys=None, keymap="default", names=None):
        import player
        self.eyes, self.hands = eyes, hands
        self.keys = bindings() if keys is None else dict(keys)
        self.keymap = None if (keymap == "default" and eyes.film) else (os.path.join(HERE, "keymap.json") if keymap == "default" else keymap)
        self.held, self.taps, self.refusals, self.sent = set(), {}, [], []
        self.feel = player.Feel(); self.hist = []; self.fast = None; self.t_fast = None; self.a = None
        self.memo, self.sc, self.t_names, self.same, self.sig = {}, {}, -1e9, 0.0, None     # per tick: readings computed once (see look)
        self.cost = {}                                    # part -> seconds of the last tick (look, sweep, names, feel): the tick trace
        self.bar = dict(names) if names else {}           # slot -> name, from a told "names" (kept for the run: see need())
        import gamepad; self.known = gamepad.Defence(); self.defended = set()      # ground walked in this run; keys that went down as defence
        self.map = None; self.odo = dict(feel=0.0, map=0.0)                         # the minimap's slide beside the land's (see _place)
        self.lits = []; self.t_run = None; self.t_told = None; self.lit_told = None                 # a telling of "blind" and the light it was made in
        self.last_sel = -9.0; self.pending = None; self.pointer = None; self.last_cmd = {}; self.bound_failed = set()
        import units; self.km = units.KeyMap(self.keymap)      # one map for the run (None: learned in memory only, a film teaches no key)

    # ---- seeing (once per tick)
    def now(self): return self.eyes.now()
    NAMES_EVERY = 2.0                # s: the bar's names reader (about .3 s) runs at most this often, and never while names are told
    ENEMY_SPAN = .5                  # s: pictures older than this are not "the last few" for the enemy reading (a slow tick: none)
    STALE = 1.0                      # s: the same picture this long while the game runs = I am not seeing (a stale grab): no vitals

    def look(self):
        """ONE grab per tick, the fast readers on it once (names on their own cadence), my sideways place. Called by the runner
        at the start of each tick; every reading of the tick comes from it (memo), the told and score files are read once here."""
        import readers, terra_io, gamepad
        t0 = time.perf_counter(); self.a = self.eyes.frame(); t1 = time.perf_counter(); fr = Frame(self.a); old = terra_io.grab, gamepad.hwnd
        terra_io.grab = fr.crop; gamepad.hwnd = (lambda: 1) if self.eyes.film else old[1]
        try: self.fast = readers.fast_all(fr.crop, skip=("names",))
        finally: terra_io.grab, gamepad.hwnd = old
        t2 = time.perf_counter(); self.t_fast = self.now(); self.memo = {}; readers._load(); self.sc = readers.scores()
        # "enemy" needs the last pictures (things that move against the land): kept here, read only when they are a tick apart
        self.recent = [(t, a) for t, a in getattr(self, "recent", []) if self.t_fast - t <= self.ENEMY_SPAN][-3:] + [(self.t_fast, self.a)]
        try: self.fast["enemy"] = readers.enemy_from([a for _, a in self.recent]) if len(self.recent) >= 3 else None
        except Exception as e: self.fast["enemy"] = None; self.enemy_error = str(e)[:80]      # unknown, and why (for the trace)
        # the game's own speed number (the player's timer, bottom left; ups.py): once a second, kept for the trace. None = not shown.
        if self.t_fast - getattr(self, "t_ups", -9) >= 1.0:
            self.t_ups = self.t_fast
            try: import ups; self.ups = ups.read(self.a)
            except Exception: self.ups = None
        t2e = time.perf_counter()
        sig = self.a[::16, ::16].tobytes()                # a stale grab returns the very same pixels; a running game never does for 1 s
        self.same = (self.same + (self.t_fast - self.t_sig)) if sig == self.sig else 0.0; self.sig, self.t_sig = sig, self.t_fast
        class S: pass
        s = S(); s.crop = fr.crop; s.time = self.t_fast; self.feel.look(s); self._place(s)
        self.hist = (self.hist + [(self.t_fast, self.feel.x)])[-100:]
        self.fast["scene"] = self.mem.now(self.t_fast, self.feel.x) if getattr(self, "mem", None) else None   # the last lit look, shifted; None after KEEP s
        d, l = self.fast.get("dark_lit") or (0.0, 1.0)
        self.known.walked(self.x() / TILE, self.y(), blind=bool(gamepad.blind(d, l)),
                          by_me=any(self.keys.get(k) in self.held - self.defended for k in ("Left", "Right")))
        if self.t_run is None: self.t_run = time.time()
        import scene
        self.lits = [q for q in self.lits if self.t_fast - q[0] <= scene.KEEP] + [(self.t_fast, l, d)]      # the light on me of the last few seconds (a torch shown in pulses)
        b = readers._told.get("blind")
        if b is not None and b[1] != self.t_told: self.t_told, self.lit_told = b[1], l
        self.empty_run = self.empty_run + 1 if self.fast.get("hearts_empty") else 0      # looks in a row with every heart dark
        self.cost = dict(grab=t1 - t0, sweep=t2 - t1, enemy=t2e - t2, feel=time.perf_counter() - t2e)
        return self.fast

    def _place(self, s):
        """My place by TWO witnesses. player.Feel lays the main view on itself: on the night surface that view is mostly sky, moon and far
        backdrop, which stand still while I run, and it answers "no slide", surely (23 Dec, two pictures 1 s apart, 10:05:18 and :19: the
        scene moved 9.7 tiles, Feel said 0.0 at peak 48; the walk ended "blocked: 3 jumps, no gain" at full run). The game's own minimap
        is drawn from tile data, 1.05 px a tile, and scrolls with me in any light: player.Map (the older body's reader) reads its slide
        and takes Feel along whenever the two differ by more than a tile (its own matching is of 23 Dec evening: see there). Only with a minimap in the picture, at the 1080 lines its scale
        was measured at; without one Feel stands alone, as before."""
        self.t_place = self.t_fast; w = self.fast.get("wet") or {}
        if self.a is None or self.a.shape[0] != 1080 or "no minimap" in str(w.get("why", "")) or self.fast.get("menu"): self.map = None; return
        try:
            import player
            if self.map is None: self.map = player.Map()
            x0, y0 = self.feel.x, self.feel.y; self.map.look(s, self.feel)
            self.odo["map"] += abs(self.feel.x - x0) / TILE; self.odo["feel"] += abs(getattr(self.feel, "dx", 0.0)) / TILE
        except Exception as e: self.map = None; self.refuse("eyes", f"minimap slide: {type(e).__name__}: {str(e)[:80]}")

    def land_read(self):
        """Did this tick's picture tell how far I went? The minimap matched, or the land slid. A main view that stands still is no answer (the
        dark, the night sky and my own torch's light stand still however I run)."""
        if getattr(self, "t_place", None) is None: return True      # a stand-in that tells its place itself (no picture was laid)
        return bool(self.map is not None and getattr(self.map, "sure", 0) >= self.map.SURE) or abs(getattr(self.feel, "dx", 0.0)) > .5

    t_sig = 0.0
    t_bar = -9.0                     # when a key that changes the bar (the look's key, down or up) was last sent

    def stale(self): return self.same >= self.STALE

    def crop(self, _h, box): return Frame(self.a if self.a is not None else self.eyes.frame()).crop(None, box)
    def grab(self, box): return self.crop(None, box)

    TEXT_EVERY = .3                  # s: the game's drawn text is read this often (a popup lives 1-2 s; the read costs ~15 ms)

    def text_events(self):
        """What the game WROTE round my body since the last call (core/gametext.py): pickups ("Gel (2)" -> item, count gained),
        damage numbers dealt and taken. From this tick's picture, the 512x192 at 1080 round my body that the reader was checked on
        (runs/cam windows of 22 Dec: Gel 5 of 5 found, none false; coins and names under the pointer NOT reliable yet).
        22 Dec, the slime quiz: I counted kills from about 15 enlarged pictures; the game had written every one of them down."""
        now = self.now()
        try:
            if getattr(self, "text", None) is None: import text_proc; self.text = text_proc.TextProc()      # its own process: text_proc.py says why
            if self.a is not None and now - getattr(self, "t_text", -9.0) >= self.TEXT_EVERY:
                H, W = self.a.shape[:2]; k = W / 1920.0; cx, cy = W // 2, int(534 * k)
                if self.text.give(self.a[max(0, cy - int(128 * k)):cy + int(64 * k), cx - int(256 * k):cx + int(256 * k)].copy(), now): self.t_text = now
            ev = self.text.poll(); nm = [e for e in ev if e.get("kind") == "names"]       # a told name checked (live.names_watch), not game text
            if nm: self._names_new = getattr(self, "_names_new", []) + nm; ev = [e for e in ev if e not in nm]
            self._text_new = getattr(self, "_text_new", []) + ev; return ev      # kept for doing() too
        except Exception as e:
            if getattr(self, "text_err", None): return []
            self.text_err = f"{type(e).__name__}: {str(e)[:80]}"; return [{"kind": "failed", "why": self.text_err}]

    def reading(self, name):
        """A reading by name from this tick's sweep (readers.read rules: known only when the reader holds, or told and fresh),
        computed once per tick. "names" (slow) runs on its own cadence: NAMES_EVERY, and not at all while a told bar is held."""
        import readers
        if self.fast is None: self.look()
        if name in self.memo: return self.memo[name]
        if name == "names" and self.fast.get("names") is None and self.now() - self.t_names >= self.NAMES_EVERY and "names" not in readers._told \
                and readers.holds("names", self.sc):           # a reader that does not hold gives "unknown" whatever it reads: not run
            import hotbar
            t0 = time.perf_counter(); lit = self.fast.get("lit"); names, _ = hotbar.read(self.crop, lit) if lit else ([], {})
            self.fast["names"] = {str(n): nm for n, nm in names}; self.t_names = self.now(); self.cost["names"] = time.perf_counter() - t0
        r = readers.read(name, crop=self.crop, now=time.time(), sc=self.sc, fast=self.fast); self.memo[name] = r; return r

    def vitals(self):
        """life (None when a menu or the map hides the hearts, or the reader does not hold), slain, night. From this tick's look
        (the runner looks first); a second grab only when there is none yet. Raises when the picture has not changed for STALE s:
        then I am not seeing, and the loop's "senses lost" must come (20 Dec: one picture for 60 s, two deaths not felt)."""
        if self.fast is None: self.look()
        if self.stale(): raise RuntimeError(f"the picture has not changed for {self.same:.1f} s: a stale grab, not the game")
        m, l, d, n = (self.reading(k) for k in ("menu", "life", "slain", "night"))
        life = None if (m.known and m.value) or not l.known else l.value
        # dead by the hearts alone needs EMPTY_LOOKS pictures in a row (one dark picture is no death); the text, or a telling, at once
        dead = bool(d.value) if d.known else False
        if dead and self.fast.get("hearts_empty") and not self.fast.get("slain_text") and "told" not in d.why:
            dead = self.empty_run >= self.EMPTY_LOOKS
            if not dead: life = None                     # not yet sure: life unknown for these ticks, not "a hit to 0"
        u = getattr(self, "ups", None); w = self.reading("water")       # the breath meter (core/water.py): [under, bubbles] or None
        # 22 Dec: the minimap's witness (water.in_water) beside it, its own fact (waist deep or more) and its own age: [wet, depth, age s];
        # None = the reading unknown (reader not proven, or no picture); wet None inside = the reader could not tell
        q = self.reading("wet"); age = round(self.now() - self.t_fast, 2) if getattr(self, "t_fast", None) is not None else None
        return dict(life=life, slain=dead, night=n.value if n.known else None, ups=u and u["ups"], fps=u and u["fps"],
                    water=[w.value["under"], w.value["bubbles"]] if w.known and w.value else None,
                    wet=[q.value.get("wet"), q.value.get("depth"), age] if q.known and isinstance(q.value, dict) else None)

    EMPTY_LOOKS = 3                  # about .2-.3 s at 10 ticks a second (films of 20 Dec: the hearts stay dark for the whole death)
    empty_run = 0

    def need(self, names):
        """Unknown readings among names. "names" counts as known while this run holds a bar map from an earlier told "names"
        (the told value goes stale in 120 s, a loop runs for minutes; the bar is the player's and may change: weak)."""
        import readers
        out0 = self.unbound(names); names = [n for n in names if not n.startswith("key:")]
        rest = [n for n in names if not (n == "names" and self.bar)]
        out = readers.need(rest, crop=self.crop, fast=self.fast) if rest else []
        for i, (n, why) in enumerate(out):                                       # a telling of THIS run does not run out by the clock alone
            b = readers._told.get("blind")
            if n == "sight" and b is not None and b[0] is False and self.fast and self.t_run is not None and b[1] >= self.t_run - readers.FRESH["blind"]:
                ok, how = sight_kept(b[0], self.lit_told if self.t_told == b[1] else None, *lit_best(self.lits, self.fast["dark_lit"]))
                out[i] = None if ok else (n, f"night: {how}")
                if ok: self.sent.append((round(self.now(), 2), "sight kept", how))
        out = [o for o in out if o is not None]
        if "names" in names and not self.bar:
            r = self.reading("names")
            if r.known and isinstance(r.value, dict): self.bar = dict(r.value)
            else: out.append(("names", r.why))
        return out0 + out

    def unbound(self, names):
        """Needs of the form "key:ACTION" (a game action the unit presses): unknown when the selected profile binds no key to it."""
        return [(n, f"'{n[4:]}' has no key in the selected profile ({self.keys.get('_profile')}, {self.keys.get('_path') or 'no input profiles.json found'}): bind it in the game, never assumed")
                for n in names if n.startswith("key:") and n[4:] not in self.keys]

    def light(self):
        """(dark, lit) round my body by brightness (units.light)."""
        import units; return units.light(self)

    def patch(self, way, half=40):
        import units; dx, dy = WAYXY[way]
        return units.patch(self, units.ME[0] + dx * 30, units.ME[1] + dy * 30, half)

    def x(self): return self.feel.x

    def view(self):
        """What the last picture shows ahead, per column (core/view.py: sight.py + scene.py through try/except), read at most every
        view.EVERY s (sight costs about .1 s) and kept with its time, my x and y then. None when nothing could be read."""
        import view
        now = self.now()
        if now - getattr(self, "t_view", -9.0) >= view.EVERY and self.a is not None:
            self.t_view = now; t0 = time.perf_counter()
            try: v = view.from_picture(self.a, self.t_fast if self.t_fast is not None else now, self.x())
            except Exception as e: v = None; self.refuse("eyes", f"view: {type(e).__name__}: {str(e)[:80]}")
            if v is not None: v["y"] = self.y()
            self.last_view = v; self.cost["view"] = time.perf_counter() - t0
        return getattr(self, "last_view", None)

    def water_below(self):
        """Lit water right under my feet (units.water_below; not validated: see there). False on any error."""
        import units
        try:
            m = self.reading("menu")
            if m.known and m.value: return False          # the world list is the same blue (9 of 148 looks of 21 Dec, all menus)
            return units.water_below(self)
        except Exception: return False

    def y(self):
        """How far I went down, in TILES (positive down), from the land sliding up the picture (the same player.Feel as x()).
        Weak: a jump or a knockback moves it too (it comes back when I land); a long fall or a teleport fools it; it starts at 0
        when the body is made, so a user reads it before and after (a difference), never as a depth in the world."""
        return self.feel.y / (1456 / 120)

    def remember(self, a, t, x):
        """light_pulse hands the brightest picture of a judged look: read once into the short memory (core/scene.py), written as
        runs/last_lit.jpg for the layer that looks (skipped when a write is slow). Never per tick."""
        import scene
        t0 = time.perf_counter()
        try:
            if getattr(self, "mem", None) is None: self.mem = scene.Memory()
            self.mem.take(a, t, x)
            self.lit_path = None if self.eyes.film else scene.save_lit(a)      # films and stand-ins never overwrite the live one
        except Exception as e: self.refuse("eyes", f"scene: {type(e).__name__}: {str(e)[:80]}")
        self.cost["scene"] = time.perf_counter() - t0

    def allow_dark(self, seconds, why="the last look showed the ground"):
        """Information makes it allowed (not an exemption): after a look whose check passed, keys may go down in the dark for
        min(seconds, 5) s (gamepad.allow_dark, logged once per renewal). Called by light_pulse, once per passing pulse."""
        try: self.hands.allow(why, min(5.0, float(seconds))); self.sent.append((round(self.now(), 2), "allow dark", round(min(5.0, float(seconds)), 2)))
        except Exception as e: self.refuse("hand", f"allow_dark: {type(e).__name__}: {e}")

    def smart(self, way):
        """Smart cursor confirmed on by its box (gamepad.smart_on: blocking, about 1 s; it moves the pointer, which is mine)."""
        try: ok = bool(self.hands.smart(*WAYXY[way]))
        except Exception as e: self.refuse("hand", f"smart cursor: {type(e).__name__}: {str(e)[:100]}"); ok = False
        self.pointer = None; return ok

    def footing(self):
        """Two tiles under me or three (units.footing), from one whole picture; None when the smart cursor's box is not seen."""
        import units
        try: return units.footing(self.grab((0, 0, 1456, 819)))
        except Exception as e: self.said = f"footing: {type(e).__name__}: {str(e)[:80]}"; return None

    def smart_tap(self, why=""):
        """The toggle, once, for a dig that finds out by its outcome (gamepad.smart_tap). -> False where there is no key to tap."""
        f = getattr(getattr(self.hands, "gp", None), "smart_tap", None)
        if not f: return False
        try: f(why); self.sent.append((round(self.now(), 2), "smart cursor tap", why[:60])); return True
        except Exception as e: self.refuse("hand", f"smart cursor tap: {type(e).__name__}: {str(e)[:80]}"); return False

    def smart_proved(self, how=""):
        f = getattr(getattr(self.hands, "gp", None), "smart_proved", None)
        if f: f(how)

    def smart_forget(self, why=""):
        """A dig had no outcome with the smart cursor taken as on: what was kept is no longer believed (gamepad.smart_forget)."""
        f = getattr(getattr(self.hands, "gp", None), "smart_forget", None)
        if f: f(why)

    def knock(self, t, span=.4):
        """Which way the land says I was thrown round time t: 'east' | 'west' | None (the slide over [t-span, t+span], in points).
        Weak: my own walking is in it too; a hit while running the same way as the throw is read as nothing."""
        xs = [x for (tt, x) in self.hist if t - span <= tt <= t + span]
        if len(xs) < 2 or abs(xs[-1] - xs[0]) < 6: return None
        return "east" if xs[-1] > xs[0] else "west"

    def slot_for(self, word):
        if not self.bar:
            r = self.reading("names")
            if r.known and isinstance(r.value, dict): self.bar = dict(r.value)
        hits = sorted(int(k) for k, v in self.bar.items() if word.lower() in str(v).lower())
        return hits[0] if hits else None

    def lit_is(self, word):
        """True / False when the lit slot is / is not the one named `word`; None when lit or names are unknown."""
        s, r = self.slot_for(word), self.reading("lit")
        return None if s is None or not r.known else r.value == s

    # ---- acting
    def refuse(self, ch, why):
        self.refusals.append(dict(t=round(self.now(), 2), channel=ch, why=why))

    # 20 Dec, films claude_16/18 with key logs: "lit" reads None (no slot of 10 yellow) in two passing states of the bar, never during a
    # plain swing. (1) While the auto-select key is down and ~.1 s after, the game shows the item it chose in an 11th yellow box right
    # of slot 10 (labelled with its home slot): every "no slot lit" of the run came there, after each look. (2) A newly lit slot fades
    # in: claude_18 29.1 s, Hotbar8 down 29.127-29.224, slot 8 at 166/149/43 at 29.3 (under the reader's 170), lit at 29.4; the check
    # .15 s after the key read None and wrongly marked the binding failed. So None within SETTLE_SEL s of a key that changes the bar
    # (a select key, the look's key down or up) is no evidence yet: wait, no key, no refusal.
    SETTLE_SEL = .6
    AUTO = (19 + 32.3 * 10, 18, 27 + 32.3 * 10, 23)        # the 11th box (little_hands.lit's grid, one step on)

    def auto_box(self):
        """True when the auto-select box (the item the look brought out) is shown right of slot 10: the hand is the look's, not a slot."""
        try: r, g, b = self.crop(None, self.AUTO).reshape(-1, 3).mean(0)
        except Exception: return False
        return bool(r > 170 and g > 140 and b < 130)

    def _select(self, slot, lit, now, wanted):
        """One step of the key loop on "lit" (units.Key), never blocking. First the game's own binding of that slot (HotbarN in the
        selected profile: a key or a mouse side button; 20 Dec: the player's "1" is slot 10, slots 1 and 2 are side buttons); only
        for a slot with no readable binding, or one seen not to light it this run: a digit seen to light the slot (keymap.json),
        else the digit tried once, else one wheel notch. The key is HELD one tick (a tap of about .1 s); the result is checked on
        "lit" on a later tick (the closed loop stays: a binding is believed only when the slot is seen lit)."""
        km = self.km
        if now - self.last_sel < self.PAUSE or self.pending: return
        self.last_sel = now
        b = self.keys.get(f"Hotbar{slot}")
        if b is not None and slot not in self.bound_failed:
            self.taps[b] = now + self.TAP; self.pending = ("bound", lit, now, slot); return
        d = km.key_for(slot)
        if d is None and not km.tried(slot % 10): d = slot % 10
        if d is not None:
            self.taps[0x30 + d] = now + self.TAP; self.pending = (d, lit, now, slot)
        else:
            self.hands.wheel(1 if (lit - slot) % 10 <= 5 else -1); self.sent.append((round(now, 2), "wheel"))

    LEGS_BLIND = .6                  # s: a leg key is held at most this long past my last tick (ticks are .1-.4 s)

    def _legs_watch(self):
        """No leg key outlives my eyes: whatever holds a tick up (23 Dec: a name check, 3-5 s, the walk's key down: deaths 93 and 94), the
        leg keys are let go LEGS_BLIND s after the last command; the next tick presses again what it wants. The hand is left alone."""
        import threading
        self._keylock = threading.RLock(); self.t_cmd = time.monotonic(); legs = {self.keys.get(k) for k in ("Left", "Right", "Jump")} - {None}
        me = weakref.ref(self)
        def watch():
            while True:
                time.sleep(.1); b = me()
                if b is None: return
                if b.held & legs and time.monotonic() - b.t_cmd > b.LEGS_BLIND:
                    with b._keylock:
                        if time.monotonic() - b.t_cmd <= b.LEGS_BLIND: continue
                        for k in sorted(b.held & legs, key=str): b.hands.down(k, False); b.held.discard(k); b.taps.pop(k, None); b.defended.discard(k); b.sent.append((round(b.now(), 2), "up", k))
                        b.refuse("legs", f"no tick for {b.LEGS_BLIND:g} s: the leg keys let go (I was not looking)")
                del b
        threading.Thread(target=watch, daemon=True).start()

    def apply(self, cmds):
        """{channel: command} -> held keys and the pointer. A channel not named lets go of what it held."""
        if getattr(self.hands, "paper", False): return self._apply(cmds)      # keys on paper have no wall clock
        if getattr(self, "_keylock", None) is None: self._legs_watch()
        with self._keylock:
            self.t_cmd = time.monotonic(); self._apply(cmds)

    def _apply(self, cmds):
        import gamepad
        now = self.now(); wanted = set(); self.last_cmd = dict(cmds)
        legs, hand, ptr = cmds.get("legs"), cmds.get("hand"), cmds.get("pointer")
        if legs:
            act = {"east": "Right", "right": "Right", "west": "Left", "left": "Left"}.get(legs.get("move"))
            if act and act not in self.keys: self.refuse("legs", f"'{act}' is not readable from the bindings ({self.keys.get('_path')})")
            elif act: wanted.add(self.keys[act])
            if legs.get("jump"):
                if "Jump" in self.keys: wanted.add(self.keys["Jump"])
                else: self.refuse("legs", "'Jump' is not readable from the bindings")
        look = False
        if hand and hand.get("look"):
            if "SmartSelect" in self.keys: wanted.add(self.keys["SmartSelect"]); look = True
            else: self.refuse("hand", f"look: the auto-select key (SmartSelect) is not readable from the bindings ({self.keys.get('_path') or 'no input profiles.json found'})")
            # 21 Dec night (holds.Explore): {"look": True, "use": True} = use pressed while Smart Select holds the torch out: it is placed
            # (the dark guard lets a left click through while Smart Select is held). Only after the look key is already down.
            if look and hand.get("use") and self.keys["SmartSelect"] in self.held:
                if "MouseLeft" in self.keys: wanted.add(self.keys["MouseLeft"])
                else: self.refuse("hand", "'MouseLeft' (use) is not readable from the bindings")
        elif hand and hand.get("press"):                  # a game action by its own binding (e.g. QuickHeal), held while named
            act = hand["press"]
            if act in self.keys: wanted.add(self.keys[act])
            else: self.refuse("hand", f"'{act}' is not readable from the bindings ({self.keys.get('_path') or 'no input profiles.json found'})")
        elif hand:
            ready = True
            if hand.get("item"):
                slot, lit = self.slot_for(hand["item"]), self.reading("lit")
                fresh = (lit.value is None or bool(self.pending) and lit.value == self.pending[1]) \
                    and now - max(self.pending[2] if self.pending else -9.0, self.t_bar) < self.SETTLE_SEL   # unchanged yet = no evidence yet
                if self.pending and lit.known and now - self.pending[2] >= self.PAUSE and not fresh:   # what the last digit did: learned
                    d, before, _, want = self.pending; self.pending = None
                    if self.stale(): pass                                        # never learn from a picture that does not change (keymap.json 20 Dec)
                    elif d == "bound":
                        if lit.value != want: self.bound_failed.add(want); self.refuse("hand", f"the bound Hotbar{want} key ({self.keys.get(f'Hotbar{want}')}) did not light slot {want} (lit {lit.value}): falling back to the keymap and the wheel")
                    else: self.km.saw(d, before, lit.value)
                if slot is None: self.refuse("hand", f"no '{hand['item']}' on the bar by names {self.bar or '(unknown)'}"); ready = False
                elif not lit.known: self.refuse("hand", f"lit unknown ({lit.why})"); ready = False
                elif lit.value is None and (fresh or self.auto_box()): ready = False     # the bar between two states: wait, no key
                elif lit.value is None: self.refuse("hand", "no slot lit (the bag or a menu open?): no key pressed"); ready = False
                elif lit.value != slot: self._select(slot, lit.value, now, wanted); ready = False
            if ready and hand.get("use"):
                if "MouseLeft" in self.keys: wanted.add(self.keys["MouseLeft"])
                else: self.refuse("hand", "'MouseLeft' (use) is not readable from the bindings")
        wanted |= {k for k, until in self.taps.items() if now < until}
        self.taps = {k: u for k, u in self.taps.items() if now < u + .05}
        if ptr and isinstance(ptr.get("at"), (list, tuple)) and len(ptr["at"]) == 2:
            # 22 Dec (the roof at dusk: two tries lost): holds.Place names a TILE (dx, dy from my feet's centre: columns -1 and 0 are
            # under my body, row 0 is my feet's row, row 3 the one over my head) and this body only knew "toward a way", so the click
            # went far up the shaft. The tile's centre in the picture, as units.Use clicks it (that unit placed both roof blocks live).
            import units
            dx, dy = ptr["at"]; at = (units.ME[0] + (float(dx) + .5) * units.TILE, units.FEET - (float(dy) + .5) * units.TILE)
            if at != self.pointer:
                try: self.hands.point(*at); self.pointer = at; self.sent.append((round(now, 2), "point", tuple(round(v) for v in at)))
                except Exception as e: self.refuse("pointer", f"{type(e).__name__}: {e}")
        elif ptr and isinstance(ptr.get("px"), (list, tuple)) and len(ptr["px"]) == 2:
            # 22 Dec night (core/ask.py): the pointer given back where the hand had it after an ask (reference points, as self.pointer)
            at = (float(ptr["px"][0]), float(ptr["px"][1]))
            if at != self.pointer:
                try: self.hands.point(*at); self.pointer = at; self.sent.append((round(now, 2), "point", tuple(round(v) for v in at)))
                except Exception as e: self.refuse("pointer", f"{type(e).__name__}: {e}")
        elif ptr and ptr.get("toward") in WAYXY:
            at = gamepad.far_point(*WAYXY[ptr["toward"]], frac=gamepad.FAR if ptr.get("far") else NEAR)
            if at != self.pointer:
                try: self.hands.point(*at); self.pointer = at; self.sent.append((round(now, 2), "point", tuple(round(v) for v in at)))
                except Exception as e: self.refuse("pointer", f"{type(e).__name__}: {e}")
        # defence passes the dark guard (gamepad.Defence): which of the wanted keys are defence this tick. One that went down as defence and
        # is not any more (the known ground ends) is let go, and asked again as any other key, through the guard
        v = getattr(self, "last_view", None); seen = ()
        if v and legs and legs.get("for") and legs.get("move") in OPPX:
            import view
            seen = view.ahead(v, legs["move"], (self.x() - v.get("x", self.x())) * WAYX[legs["move"]] / TILE) or ()
        why_l, why_h = self.known.why(cmds, "legs", seen), self.known.why(cmds, "hand")
        mine = {self.keys.get(a): why_l for a in ("Left", "Right", "Jump")} if why_l else {}
        if why_h: mine.update({self.keys.get("MouseLeft"): why_h, **({self.keys[hand["press"]]: why_h} if hand.get("press") in self.keys else {})})
        for k in sorted((self.defended & self.held & wanted) - set(mine), key=str):
            self.hands.down(k, False); self.held.discard(k)
        self.defended = {k for k in self.defended if k in wanted and k in mine}
        for k in sorted(self.held - wanted, key=str):
            self.hands.down(k, False); self.held.discard(k); self.sent.append((round(now, 2), "up", k))
            if k == self.keys.get("SmartSelect"): self.t_bar = now
        for k in sorted(wanted - self.held, key=str):
            try:
                if look and k == self.keys.get("SmartSelect"): self.hands.allow_look("loop look: the auto-select key brings the torch out")
                if k in mine:
                    with gamepad.defending(mine[k]): self.hands.down(k, True)
                    self.defended.add(k)
                else: self.hands.down(k, True)
                self.held.add(k); self.sent.append((round(now, 2), "down", k, *(("defence",) if k in mine else ())))
                if k == self.keys.get("SmartSelect"): self.t_bar = now
            except Exception as e:                       # gamepad.Dark (the dark guard), NotEntry: refused, said, never forced
                self.refuse(next((c for c in ("legs", "hand") if c in cmds), "?"), f"key {k}: {type(e).__name__}: {str(e)[:120]}")

    def let_go(self):
        with getattr(self, "_keylock", None) or contextlib.nullcontext():
            for k in list(self.held):
                try: self.hands.down(k, False)
                except Exception: pass
            self.held.clear(); self.taps.clear()
        try: self.hands.let_go()
        except Exception: pass

    def freeze(self, why=""):
        """Every key up, then the desktop in front (the game stands still: Pause When Unfocused)."""
        self.let_go(); ok = self.hands.park(); self.sent.append((round(self.now(), 2), "freeze", why)); return ok

    def picture(self, tag="loop"):
        """The path at once; the PNG is written beside the loop (a 1920 x 1080 PNG costs about .1 s: never inside a tick)."""
        import threading
        a = self.a if self.a is not None else self.eyes.frame(); tag = ("film_" if self.eyes.film else "") + tag
        path = os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S") + f"_{tag}.png")
        threading.Thread(target=save_png, args=(a, tag, path), daemon=False).start(); return path

    def keys_down(self): return sorted(self.held, key=str)

    def name_line(self, at):
        """22 Dec night (core/ask.py, layer B): the game's line beside the pointer on the tile `at` (dx, dy from my feet, as the pointer
        channel's "at"), read in THIS tick's picture by core/nameline.read (0 wrong names of 133 held out; 87 % of known names read).
        -> None (no line) or nameline's dict. Reads only; the pointer was put there by the loop a tick before."""
        import nameline, units
        if self.a is None: raise RuntimeError("no picture this tick")
        X, Y = units.ME[0] + (float(at[0]) + .5) * units.TILE, units.FEET - (float(at[1]) + .5) * units.TILE
        k = self.a.shape[1] / 1456.0
        return nameline.read(self.a[..., :3], (X * k, Y * k))

    def doing(self):
        """What I am doing now (core/doing.py, design rule 9): the keys this body holds, the pointer it set, the lit slot and the
        bar's told name, the text the game wrote for me. Fed once per call (the loop calls it once a tick) -> doing.Doing."""
        import doing
        if getattr(self, "_doing", None) is None: self._doing = doing.Tracker(self.keys, src="film" if self.eyes.film else "live")
        H, W = (self.a.shape[:2] if self.a is not None else (819, 1456))
        p = None if self.pointer is None else (self.pointer[0] / 1456.0, self.pointer[1] / 819.0)
        try: lit = self.reading("lit"); slot = lit.value if lit.known else None
        except Exception: slot = None
        text = doing.text_of_events(self.__dict__.pop("_text_new", None), self.now(), (H, W), (W / 2 - 256 * W / 1920, 534 * W / 1920 - 128 * W / 1920))
        return self._doing.feed(self.now(), set(self.held), pointer=p, slot=slot, item=self.bar.get(str(slot)) if slot else None,
                                text=text if getattr(self, "text", None) is not None else None)


def loop_body(film=None, start=0.0, keys=None, names=None):
    """The live loop body (keys through gamepad), or with film=PATH the same body on a film that sends nothing (PaperHands)."""
    if film:
        e = FilmEyes(film, start); return LoopBody(e, PaperHands(e.now), keys=keys, names=names)
    return LoopBody(LiveEyes(), LiveHands(), keys=keys, names=names)
