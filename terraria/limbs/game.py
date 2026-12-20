"""The real game behind the same two words as the practice world: sense() -> State, act(Intent).

It is the only file here that reads the screen and the only one that presses keys. Order from the world to my wish:
    camera -> Feel (how far the land slid) + minimap (whole tiles) + tile borders (parts of a tile) = my place
           -> Tracker (creatures), hearts bar, air, bar slot; beside all that the ground reader in a thread of its own
My place: x, y in tiles from my bed if place.py knows it, else from where I started; whole numbers are tile borders, like in world.py.

    Game(dry=True)                 looks, never presses a key          Game(source=Film(file, from_second))     eyes on an old film
"""
import json, os, sys, threading, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP]
import gamepad
from world import DARK, State, Intent, WHIP, PICK, TORCH, BOW, STRAND, MIRROR, PLANK

ME, FEET = 60.0, 35.06                                    # I stand in the middle of the picture; from its top down to my feet (tiles; measured on films: 33.75 + 1.31)
ARM = 380                                                 # the pointer stays this near to me (screen points), away from bar and minimap
A, D, S, W, SPACE, HOOK, POTION = 0x41, 0x44, 0x53, 0x57, 0x20, 0x45, 0x48


class Film:
    """An old film instead of the camera (the left 1280 x 720 points are the game, the rest is my chat). Time is the time of the film."""
    def __init__(self, file, start=0, every=2):
        import av
        self.box = av.open(file); v = self.box.streams.video[0]; v.thread_type = "AUTO"; self.box.seek(int(start * 1e6)); self.frames = self.box.decode(v); self.start, self.every = start, every; self.mouse = (-99, -99); self.live = False; self.over = False

    def look(self):
        for _ in range(self.every):
            f = next(self.frames, None)
            if f is None:
                self.over = True; return
            while f.time < self.start:
                f = next(self.frames)
        self.all = np.ascontiguousarray(f.to_ndarray(format="rgb24")[:, :1280]); self.h, self.w = self.all.shape[:2]; self.time = f.time

    def crop(self, hwnd, box):
        kx, ky = self.w / 1456, self.h / 819; return self.all[int(box[1] * ky):int(box[3] * ky), int(box[0] * kx):int(box[2] * kx)]


class Away(Exception):
    """Game(leave=True): the player has the game (another window in front, the mouse moved, the bag open)."""


class Keys(gamepad.Held):
    """Only changes are sent (gamepad.Held). down: what is pressed now."""


def hearts_life(s):
    """Max life from the hearts on the screen: 20 a heart up to 20 hearts (Claude 4: 5 hearts, 100). Read once at the start."""
    import little_hands
    q = little_hands.life(s.crop(0, little_hands.HEARTS))
    return q[1] if q else 100.0


class Game:
    def __init__(self, dry=True, source=None, life=180, ropes=160, torches=90, leave=False):
        import player as pl, little_hands as hands, ground, finds, terra_io, place
        if source is None and not gamepad.hwnd():
            raise SystemExit("the game is not open")
        self.pl, self.hands, self.G, self.finds, self.io, self.Place = pl, hands, ground, finds, terra_io, place
        self.dry = dry or source is not None; self.film = source is not None; self.s = source or pl.Screen(); self.feel, self.eyes, self.map = pl.Feel(), pl.Tracker(), pl.Map(); self.ground = ground.Ground()
        self._grab_was = terra_io.grab; self.s.look(); terra_io.grab = self.s.crop; self.keys = Keys(self.dry); self.lungs = hands.Lungs(); self.place = place.Place(); self.ask = 0
        self.cx = self.cy = None                          # land pixels -> my tiles; set by the first reading
        self.full = int(open(os.path.join(UP, "full.txt")).read()); self.most = life if life is not None else hearts_life(self.s); self.full = self.hands.red() if self.film else self.full; self.ropes, self.torches = ropes, torches; self.n = 0; self.slot = 0; self.notch = 0; self.off = 0.0; self.home = False; self.mirror = 0; self.dead = 0; self.drunk = 0; self.sip = 0; self.harmless = []; self.struck = {}; self.aimed = None; self.heart = 0; self.was = None
        f = os.path.join(HERE, "delay.json"); self.late = tuple(json.load(open(f))) if os.path.exists(f) else (.14, .045)
        self.offer = self.seen = None; self.lock = threading.Lock(); self.fails = 0
        self.leave = leave; self.foe_bars = []              # leave: mine() raises Away instead of waiting (core/live.py); foe_bars: a health bar per thing in the last foes()
        from wheel import Wheel
        self.turner = Wheel()
        import hotbar
        self.bar = hotbar.Bar(say=lambda *a: print(time.strftime('%H:%M:%S'), *a, flush=True)); self.roles = {}; self.real = 0
        if not self.film:
            threading.Thread(target=self.reader, daemon=True).start()
        self.keeper = None
        if not self.dry:
            from keeper import Keeper
            self.keeper = Keeper()

    # ---- eyes
    def reader(self):
        last = None
        while True:
            q = self.offer
            if q is None or q[1] == last:
                time.sleep(.01); continue
            last = q[1]; self.seen = self.read(*q); time.sleep(.05)

    def read(self, pic, when, fx, fy):
        """The ground in one picture, and where its tiles lie in my land."""
        try:
            # Film pictures are as dark as those the reader learned from
            grid, sure = self.ground.read(self.G.live(pic) if not self.film else pic); at = self.ground.at; grid = np.where(sure < .6, DARK, grid)
            hearts = [(x / self.pl.TILE, y / self.pl.TILE) for _, _, x, y in self.finds.look(pic)]
            return when, grid, tuple(at), hearts, fx, fy
        except Exception as e:
            print("reader:", repr(e)[:120], flush=True); return None

    def settle(self, q):
        """A reading came: my place becomes exact to a part of a tile, and the reading gets its place in the land."""
        when, grid, at, hearts, fx, fy = q; T = self.pl.TILE; shift = self.feel.shift
        px, py = (fx + shift[0]) / T, (fy + shift[1]) / T                       # where I was (land), with what the map corrected since
        want = ((ME - at[0]) % 1, (FEET - at[1]) % 1)
        if self.cx is None:
            self.cx, self.cy = want[0] - px % 1, want[1] - py % 1
        for i, (p, c) in enumerate(((px, self.cx), (py, self.cy))):
            e = (want[i] - (p + c) + .5) % 1 - .5; k = 1 if abs(e) < .35 else .3     # a big jump may be a wrong reading of the borders
            if i == 0:
                self.cx += k * e
            else:
                self.cy += k * e
        x, y = px + self.cx, py + self.cy; c0, r0 = int(round(x - ME + at[0])), int(round(y - FEET + at[1]))
        return grid, (c0, r0), [(c0 - at[0] + hx, r0 - at[1] + hy + 1) for hx, hy in hearts]

    def whereami(self):
        """At the start, and when the minimap lost me: ask my memory of the map (whole tiles only; the parts come from the borders)."""
        if not self.map.lost or self.s.time < self.ask or self.cx is None:
            return
        self.ask = self.s.time + 3
        try:
            q = self.place.where(self.s.all)
        except Exception as e:
            q = None; print("place:", repr(e)[:100], flush=True)
        if q is not None:
            x, y = self.spot(); dx, dy = round(q[0] - x), round(q[1] - y); self.map.lost = False
            if abs(dx) + abs(dy) > 2:                                           # (the body must forget its atlas when I am somewhere else than it thinks)
                self.cx += dx; self.cy += dy; self.jumped = True

    def spot(self):
        return self.feel.x / self.pl.TILE + (self.cx or 0), self.feel.y / self.pl.TILE + (self.cy or 0)

    def foes(self, now):
        """What lives and is worth an arrow: it has a health bar, or it moves and comes. What I shot at for nothing is left alone for 20 s."""
        out = []; T = self.pl.TILE; self.harmless = [h for h in self.harmless if h[2] > now]; self.foe_bars = []
        for q in self.eyes.look(self.s, self.feel):
            x, y = q.at(now); far = np.hypot(x - self.feel.x, y - self.feel.y)
            if not q.bar and (q.size < 24 or now - q.born < .4 or far > 300) or far > 420:
                continue
            mark = next((h for h in self.harmless if abs(h[0] - x) < 45 and abs(h[1] - y) < 45), None)
            if mark and not q.bar:
                mark[:2] = [x, y]; continue
            dx, dy = self.feel.x - x, self.feel.y - y
            coming = dx * q.vx > 0 and abs(q.vx) > 20 or dy * q.vy > 0 and abs(q.vy) > 20
            if not (q.bar or coming or far < 1.5 * T):                    # evidence of an enemy, or it is on me; a townsperson strolling
                continue                                                  # about is neither (the player, 20 Dec: "you keep swinging at the Guide")
            if not q.bar and far < 2.5 * T and now - getattr(self, "swing_t", -9) < .3:      # one blow test: struck within reach, no bar after .8 s
                first = self.struck.setdefault(id(q), now)                                   # = it cannot be hurt by me: a townsperson, a critter
                if now - first > .8:
                    self.harmless.append([x, y, now + 120]); print(time.strftime("%H:%M:%S"), f"friendly or harmless at {far / T:.1f} tiles (struck, no bar): left alone 2 min", flush=True); continue
            out.append((x / T + self.cx, y / T + self.cy + .7, q.vx / T, q.vy / T))
            self.foe_bars.append(bool(q.bar))
        return out

    def sky(self):
        """Am I on the surface? The minimap is centred on me; on the surface it shows light-blue sky just above me, day or night
        (the screen itself is as dark as a cave at night). Measured 18 Dec: 0.88 at night on the surface."""
        if self.film or self.dry: return False
        b = self.s.crop(None, (1312, 125, 1338, 152)).astype(int)
        return b.size > 0 and ((b[..., 2] > 200) & (b[..., 0] < 190) & (b[..., 1] > 130)).mean() > .4

    def red(self):
        n = self.hands.red(); return n

    # ---- the two words
    def sense(self):
        while True:
            self.s.look(); self.n += 1
            if getattr(self.s, "over", False):
                raise EOFError
            if self.film or self.dry or self.mine():
                break
        s = self.s; self.feel.look(s); now = s.time - self.off; n = self.red(); grid = at = None; hearts = []
        if self.n % 5 == 0 and not self.film:              # (the minimap of my old films has another size)
            self.map.look(s, self.feel)
        self.offer = s.all, s.time, self.feel.x - self.feel.shift[0], self.feel.y - self.feel.shift[1]
        if self.film and self.n % 5 == 1:
            self.seen = self.read(*self.offer)
        if self.seen:
            q, self.seen = self.seen, None; grid, at, hearts = self.settle(q)
        self.whereami(); x, y = self.spot(); q = self.hands.life(); self.life = q[0] / q[1] * self.most if q else 0.0     # scale-free per heart (little_hands.life); full.txt is no longer used for life
        self.real = self.hands.lit() or self.real                      # the slot that is lit; the skills get its role (hotbar.py)
        if not self.film and (self.n % 25 == 1 or not self.roles):
            ids = dict(WHIP=WHIP, PICK=PICK, TORCH=TORCH, BOW=BOW, STRAND=STRAND, MIRROR=MIRROR, PLANK=PLANK)
            self.roles = {ids[r]: n for r, n in self.bar.look(self.s.crop, self.real).items()}
        self.slot = next((r for r, n in self.roles.items() if n == self.real), 100 + self.real) if not self.film else self.real
        breath = self.hands.air() if self.n % 4 == 0 else None; self.air = self.lungs.left(breath, s.time) if self.n % 4 == 0 else getattr(self, "air", 10)
        st = State(now, x, y, self.feel.vx / self.pl.TILE, self.feel.vy / self.pl.TILE, False, self.life if n > 14 else 0, self.most, self.air, self.slot, self.foes(s.time) if self.cx is not None else [], hearts, grid, at or (0, 0))
        st.moved = self.home or n <= 14; st.ropes, st.torches = (self.ropes if STRAND in self.roles or self.film else 0), (self.torches if TORCH in self.roles or self.film else 0); st.planks = 99 if PLANK in self.roles or self.film else 0
        if not self.film and self.n % 4 == 0:                             # the radar line: enemies lit or not (18 Dec reflection); a small grab
            try:
                import radar_line; self.radar = radar_line.count(gamepad.hwnd())
            except Exception:
                self.radar = -1
        st.radar = getattr(self, "radar", -1)
        return st                                                         # (what is not on my bar, I do not have); return st

    def mine(self):
        """May I play now? Not while the game lies behind another window, the bag is open, or the player has the mouse. The clock of the skills stands still then."""
        import win32api
        begin = time.time(); calm = 0; said = False
        while True:
            x, y = win32api.GetCursorPos(); moved = self.was is not None and np.hypot(x - self.was[0], y - self.was[1]) > 60
            away = not self.io.is_foreground(gamepad.hwnd()) or self.n % 8 == 0 and self.pl.copilot.bag_shows(self.s.crop(0, (0, 0, 400, 240)))
            if not (away or moved or said and time.time() < calm):
                break
            if self.leave:                                                  # (core/live.py) the verb ends: keys up, nothing waits
                self.keys.hold(set()); self.keeper and self.keeper.beat()
                raise Away("not in front" if not self.io.is_foreground(gamepad.hwnd()) else "mouse moved" if moved else "bag open")
            if not said:
                said = True; self.keys.hold(set()); print("the player has the game: I wait (" + ("not in front" if not self.io.is_foreground(gamepad.hwnd()) else "mouse moved" if moved else "bag open") + ")", flush=True)
            if moved:
                calm = time.time() + 3
            self.was = (x, y); self.keeper and self.keeper.beat(); time.sleep(.1); self.s.look(); self.n += 1
        if said:
            self.off += time.time() - begin; self.feel.old = None; self.was = None
        return True

    def act(self, i):
        """One wish -> what is held down now. Nothing here waits."""
        if self.keeper and not self.keeper.beat():
            self.keys.hold(set()); raise SystemExit("my keeper is gone: I do not play without it")
        now = time.time(); want = set()
        if i.use and self.slot == WHIP: self.swing_t = now
        if i.side: want.add(D if i.side > 0 else A)
        if i.climb: want.add(S if i.climb > 0 else W)
        if i.up: want.add(SPACE)
        if i.hook: want.add(HOOK)
        if now < self.sip: want.add(POTION)
        ready = not i.slot or self.slot == i.slot
        if i.aim is not None:
            dx, dy = i.aim[0] * self.pl.TILE, i.aim[1] * self.pl.TILE; k = min(1, ARM / max(1, np.hypot(dx, dy))); self.point(728 + dx * k, FEET * 1456 / 120 + dy * k)
        d = self.turner.turn(self.real, self.roles.get(i.slot, 0) if not self.film else i.slot, now) if not i.slot or i.slot in self.roles or self.film else 0                              # counted notches, not look and turn again (wheel.py)
        if d: self.wheel(120 * d)
        if i.use and ready and i.aim is not None: want.add("mouse")
        if i.use and ready and self.slot == MIRROR:                                # the role, wherever it lies on the bar                                     # the mirror: 1.5 s, then I am in my bed
            self.mirror = self.mirror or now
            if now - self.mirror > 2.2: self.home = True
        elif self.mirror and now - self.mirror > .6: self.mirror = 0
        self.keys.hold(want)

    def point(self, x, y):
        if self.dry: return
        import win32api
        l, u, w, h = self.io.client_rect(gamepad.hwnd()); self.was = int(l + x / 1456 * w), int(u + y / 819 * h); win32api.SetCursorPos(self.was)

    def wheel(self, n):
        self.keys.log.append((time.time(), "wheel", n))
        if not self.dry:
            import win32api
            if self.was is None: self.point(800, 380)
            win32api.mouse_event(0x0800, 0, 0, n)

    def potion(self):
        self.sip = time.time() + .08; return True

    def wait(self, seconds):
        """The camera sets the pace (sense waits for a new picture)."""

    def close(self):
        self.keys.hold(set()); self.keeper and self.keeper.bye()
        # 20 Dec (deaths 73, 74): close() left terra_io.grab on this Game's last picture and its camera running; the loop after
        # preflight then read one picture for 60 s. Give the screen back and stop the camera.
        if getattr(self.io, "grab", None) == getattr(self.s, "crop", None): self.io.grab = self._grab_was
        if hasattr(self.s, "stop"): self.s.stop()
