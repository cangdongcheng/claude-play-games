"""core/bodies.py   The body a unit acts through (the interface is in units.py): the live game, or a film with keys on paper.

    LiveBody()                   keys through gamepad (the dark guard, the one-path check); readings through readers.py
    FilmBody(path, start)        the pictures of a film; key/use/dig/walk only let the film run on for their seconds (on paper)
Only core/live.py may make a LiveBody send keys (gamepad refuses any other program)."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, os.path.join(UP, "limbs"), UP) if p not in sys.path]
import readers

RUNS = os.path.join(HERE, "runs")


def save_png(a, tag):
    from PIL import Image
    os.makedirs(RUNS, exist_ok=True); path = os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S") + f"_{tag}.png")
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

    def seek(self, t):
        if t < self.t: self.open()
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
    def walk(self, side, tiles): self.wait(tiles / 10.0); return 0.0, "film: no walker on paper here"
    def picture(self, tag): return save_png(self.a, "film_" + tag)
    def keys_down(self): return []
