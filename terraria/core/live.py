"""core/live.py   The new core (agent.py) on the real game: one verb per call, the recorder on, every key accounted for.

    live.py selftest                                          the guards on a stand-in game; no game, no key
    live.py preflight [--film PATH --start S]                 the checklist only; no key
    live.py look      [--film PATH --start S]                 one sense, in plain words; no key
    live.py walk  east|west [--seconds N] [--cave] [--dry] [--film PATH --start S] [--own "Mining Helmet,Shine Potion"]
    live.py cross east|west [--seconds N]           [--dry] [--film PATH --start S]

Keys go to the game only without --dry and --film. --dry: live senses, no key, no recorder. --film: the same senses on a film
(limbs/game.Film), keys on paper: the whole path senses -> State -> verb -> Intent -> key layer runs, nothing is pressed.
A verb call: preflight (refuses on any FAIL) -> the plan in four lines -> the verb -> the result -> the character standing, no key down.
What the verb does next is not chosen here: that is the pilot's job.

Guards against the live game (review 20 Dec), all here or in game.Game(leave=True):
  life        hearts hidden (menu, map) = unknown, not dead: the last life read is kept. Dark hearts = dead.
  bars/night  bars: a health bar per thing (player.Tracker); night: the upper picture is dark (film_test's day/night line, 40)
  keeper      keeper.py lets go of all keys after .5 s without a beat; Held only sends changes: after a gap > .45 s every wanted key is sent again
  not front   another window in front, the bag open or the mouse moved by the player: the verb ends, keys up
  wall clock  State.t stands still while the game is not in front: the verb also ends after its seconds + 10 by the wall clock
  blind       grid=None unless the ground reader gave a NEW reading (the same array twice is dropped), so agent.walk's 'blind' works
Escape: nothing here names it; gamepad.key refuses it anyway.
"""
import argparse, collections, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); LIMBS = os.path.join(UP, "limbs")
sys.path[:0] = [HERE, LIMBS, UP]
import agent, record
from agent import Run, Ledger, Row, Floor
from world import Intent, WHIP, TORCH, PICK, BOW, STRAND, MIRROR, PLANK, EMPTY, SOLID, PLATFORM, WATER, DARK

RUNS = os.path.join(HERE, "runs"); os.makedirs(RUNS, exist_ok=True)
HIGH = {"player_08": 800, "player_09": 800}       # filmed on 1920 x 1200 and squeezed to 1280 x 720: stretched back before the ground reader (film_test.py)
GAP = .45                                         # seconds between two key calls after which the keeper has let go: send all wanted keys again
NIGHT = 40.0                                      # mean brightness of the upper picture under which it is dark (film_test.py: night 6-32, rain 51-61, day 77-200)
ROLE = {WHIP: "sword", TORCH: "torch", PICK: "pick", BOW: "bow", STRAND: "rope", MIRROR: "mirror", PLANK: "platform"}
KEYNAME = {0x41: "A", 0x44: "D", 0x53: "S", 0x57: "W", 0x20: "jump", 0x45: "hook", 0x48: "potion", "mouse": "mouse"}
ANSWERS = collections.Counter()                   # every agent.ahead() answer this call


def _count(f):
    def g(*a, **k):
        r = f(*a, **k); ANSWERS[r] += 1; return r
    return g


agent.ahead = _count(agent.ahead)                 # walk() calls the module's ahead: counted, not changed


class Stop(Exception):
    """The verb ends from outside the verb: not in front, mouse moved, bag open, wall clock, film over."""


def heart_cells(crop):
    """Hearts at the top right, lit or dark: 0 = none there at all (a menu or the map covers them) = life unknown."""
    import day
    g = crop(0, (1225, 8, 1425, 54)).astype(np.int16)
    if g.size == 0: return 0
    heart = (g[..., 0] > 170) & (g[..., 1] < 80) & (g[..., 2] < 120) | (g[..., 0] > 35) & (g[..., 0] < 95) & (g[..., 1] < 20) & (g[..., 2] < 20)
    return sum(1 for a, b in day.runs(heart.any(1)) for c, d in day.runs(heart[a:b + 1].any(0)))


def film_source(path, start, every=2):
    import game

    class Eyes(game.Film):
        """game.Film, with the squeezed films stretched back for the land; the bar, hearts and minimap read from the picture as it is."""
        high = HIGH.get(os.path.splitext(os.path.basename(path))[0], 720)

        def look(self):
            for _ in range(self.every):
                f = next(self.frames, None)
                while f is not None and f.time < self.start: f = next(self.frames, None)
                if f is None: self.over = True; return
            self.raw = np.ascontiguousarray(f.to_ndarray(format="rgb24")[:, :1280]); self.time = f.time
            self.all = self.raw if self.high == 720 else np.ascontiguousarray(f.reformat(width=f.width, height=self.high, format="rgb24").to_ndarray()[(self.high - 720) // 2:(self.high + 720) // 2, :1280])
            self.h, self.w = self.all.shape[:2]

        def crop(self, hwnd, box):
            a = self.raw if box[3] <= 160 else self.all; kx, ky = self.w / 1456, self.h / 819
            return a[int(box[1] * ky):int(box[3] * ky), int(box[0] * kx):int(box[2] * kx)]
    return Eyes(path, start, every)


class Live:
    """io for agent.Run: game.Game behind the guards above. Keeps what the report needs (look gaps, re-sends, odd readings)."""
    def __init__(self, g, film=False, wall=None):
        self.g, self.film, self.wall = g, film, wall; self.last_look = self.last_act = None; self.gaps = []; self.resends = 0; self.same_grid = 0
        self.life = None; self.unknown = 0; self.looks = []; self.dark = collections.deque(maxlen=15); self.old_grid = None; self.cursor = None; self.s = None

    def guard(self):
        if self.film: return
        import gamepad, terra_io, win32api
        if not terra_io.is_foreground(gamepad.hwnd()): raise Stop("not in front")
        c = win32api.GetCursorPos()
        if self.cursor is not None and math.hypot(c[0] - self.cursor[0], c[1] - self.cursor[1]) > 60: raise Stop("mouse moved")
        if self.wall and time.time() > self.wall: raise Stop("wall clock")

    def sense(self):
        import game
        self.guard()
        try:
            s = self.g.sense()
        except game.Away as e:
            raise Stop(str(e))
        except EOFError:
            raise Stop("film over")
        now = time.time()
        if self.last_look is not None: self.gaps.append(now - self.last_look)
        self.last_look = now
        # life: hidden hearts are not death
        if s.life <= 0 and heart_cells(self.g.s.crop) == 0 and self.life is not None:
            s.life = self.life; s.life_known = False; self.unknown += 1
        else:
            s.life_known = True; self.life = s.life
        # a reading is new or it is None
        if s.grid is not None and s.grid is self.old_grid: s.grid = None; self.same_grid += 1
        if s.grid is not None: self.old_grid = s.grid
        # one health bar per thing seen; dark or not
        fb = list(getattr(self.g, "foe_bars", []))
        s.bars = fb if len(fb) == len(s.foes) else None
        up = self.g.s.crop(0, (341, 68, 1138, 228))
        self.dark.append(float(up.mean()) if up.size else 255.0); s.night = bool(np.median(self.dark) < NIGHT)
        self.looks.append((float(s.t), float(s.x), float(s.y), float(s.life), len(s.foes), s.grid is not None, sum(bool(b) for b in (s.bars or [])),
                           [(round(f[0] - s.x, 1), round(f[1] - s.y, 1)) for f in s.foes][:4]))
        if self.film: s.slot = WHIP                                                    # a film: the player holds what they hold; my sword rule is not tested here
        self.s = s; return s

    def act(self, i):
        now = time.time()
        if not self.film and self.last_act is not None and now - self.last_act > GAP and self.g.keys.down:
            self.g.keys.down = set(); self.resends += 1                                  # the keeper let go: Held must send them again
        self.last_act = now; self.g.act(i)
        if not self.film:
            import win32api
            self.cursor = win32api.GetCursorPos(); self.g.was = self.cursor                # my own pointer moves are mine; any other is the player's

    def free(self):
        try:
            self.g.act(Intent())
        except BaseException as e:
            print("release:", repr(e)[:100])
        self.g.keys.hold(set())


# ---------------------------------------------------------------- the checklist
def preflight(g=None, film=False, rec=None, say=print):
    """PASS / FAIL lines; False on any FAIL. g: a game.Game (made dry here if None). rec: the recorder process, or None (not asked)."""
    import game, gamepad, hotbar, little_hands as hands
    ok = True

    def line(good, what, more=""):
        nonlocal ok
        tag = "SKIP" if good is None else "PASS" if good else "FAIL"; ok = ok and good is not False; say(f"  {tag}  {what}" + (f": {more}" if more else ""))
    say("preflight")
    if film:
        line(None, "game window found and in front", "film"); line(None, "window size", "film")
    else:
        h = gamepad.hwnd(); line(bool(h), "game window found")
        if not h: return False
        line(gamepad.playing(), "game window in front")
        import terra_io
        x, y, w, hh = terra_io.client_rect(h); line(abs(w / max(1, hh) - 1456 / 819) < .02 and w >= 1280, "window size", f"{w} x {hh} (16:9, 1920 x 1080 wanted)")
    if g is None:
        g = game.Game(dry=True, life=None, source=None)
    import fear as fearmod
    io = Live(g, film=film); s = None; grids = 0; t0 = time.time(); n = 0; cells = []
    F = fearmod.Fear(live=True, recorder=None if rec is None else bool(rec[0].poll() is None and rec[1]), proven=fearmod.load_proven()); preflight.fear = F
    try:
        while n < 60 and time.time() - t0 < 4.0 and grids < 2:
            s = io.sense(); n += 1; grids += s.grid is not None; cells.append(heart_cells(g.s.crop)); F.feed(s, None, now=time.time() if not film else None)
    except Stop as e:
        line(False, "senses", str(e)); return False
    lit = hands.lit()
    _, seen = hotbar.read(g.s.crop, lit) if lit else ([], {})
    roles = g.roles if not film else {getattr(sys.modules["world"], r): k for r, k in seen.items() if hasattr(sys.modules["world"], r)}
    line(bool(lit) and bool(roles), "hotbar read with roles", f"lit {lit}; " + (", ".join(f"{ROLE.get(r, r)} {k}" for r, k in sorted(roles.items(), key=lambda q: q[1])) or "none"))
    sword = roles.get(WHIP)
    line(sword is not None and sword == lit, "sword slot known and lit", f"sword {sword}, lit {lit}" + ("" if sword == lit else ": put the sword in hand yourself (the pilot never guesses a slot)"))
    if not getattr(g, "life_given", False) and cells and np.median(cells) > 0:
        g.most = 20.0 * float(np.median(cells))                                    # max life from the hearts, the middle of all looks (one look read 9 hearts for 5)
    cells = heart_cells(g.s.crop); red = hands.red()
    line(cells > 0 and red > 14, "hearts readable", f"{cells} heart cells, red {red} of full {g.full}, life {s.life if s else '?':.0f} of {g.most:.0f}" + ("  (red over full: full.txt is for another character)" if red > 1.1 * g.full and not film else ""))
    line(grids > 0, "ground reader answering", f"{grids} new readings in {n} looks, {time.time() - t0:.1f} s")
    if rec is None:
        line(None, "recorder", "not asked (--dry, --film or preflight alone)")
    else:
        proc, path = rec; line(proc.poll() is None and bool(path), "recorder started", path or "no file named in core/film_me.log")
    say("  " + fearmod.words(F).replace("\n", "\n  ") + f"\n  fear allows: " + (", ".join(v for v, t in fearmod.TOLERATE.items() if F.value <= t) or "nothing"))
    return ok


# ---------------------------------------------------------------- one verb
PLANS = {
    "walk": ("walk {way} on the surface or through a cave, one tool (the sword), a step jumped ahead, a clean pit jumped",
             "tiles gained {way} per second",
             "the full {sec:g} s walked{cave}, or a right stop before a pit or the sea; no life lost",
             "ends on: there / blocked / sheer drop / sea / life under 40 % / dead / blind 1.5 s / no weapon / {sec:g} s; outside the verb: not in front, mouse moved, bag open, wall clock {wall:g} s, Ctrl+C"),
    "cross": ("cross the pit I stand before, {way}: creep to the lip, stand, jump from standing",
              "crossed: standing on the far side",
              "'crossed' or 'no pit after all', no life lost",
              "ends on: crossed / no pit after all / ground unseen / too wide / far side unseen / far wall / fell / dead / {sec:g} s; outside the verb: not in front, mouse moved, bag open, wall clock {wall:g} s, Ctrl+C"),
}


def recorder(seconds):
    proc = record.film(minutes=max(2.0, seconds / 60 + 1.5)); log = os.path.join(HERE, "film_me.log"); path = None; t = time.time()
    while time.time() - t < 6 and proc.poll() is None and not path:
        time.sleep(.2)
        try:
            txt = open(log, encoding="utf-8").read(); path = txt.split("Files: ")[1].split()[0].rstrip(".*") if "Files: " in txt else None
        except OSError:
            pass
    return proc, path


def lamp_of(own):
    """--own: light means the pilot has switched on already (worn, drunk, summoned); nothing reads armour or buffs yet. The torch
    on the bar is assumed owned. -> a means.Light for agent.walk: a hands-free means on = the sword stays in hand at night."""
    import means
    on = [o.strip() for o in (own or "").split(",") if o.strip()]
    return means.Light(["Torch"] + on, on=on)


def verb(name, way, seconds, dry=False, film=None, start=0.0, cave=False, life=None, again=False, front=False, park=False, own=None):
    import game
    side = 1 if way == "east" else -1; live = film is None and not dry; where = "film" if film else "dry" if dry else "live"
    base = os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S") + f"_{where}_{name}_{way}")
    life = life if life or film else 100.0                                         # Claude 4: 5 hearts, 100. Read from the hearts, max life came out 180 to 840 on films for 5 hearts
    g = game.Game(dry=not live, life=life, source=film_source(film, start) if film else None, leave=live); g.life_given = life is not None
    if film: g.full = max(1, g.full)
    if front and not film:
        import gamepad; print("front:", "the game is in front" if gamepad.front() else "could NOT raise the game")      # (an Alt tap: Windows allows a raise only after a key)
    rec = recorder(seconds) if live else None
    wall = seconds + 10
    try:
        if not preflight(g, film=bool(film), rec=rec):
            if not film: print("REFUSED: a FAIL above. Nothing was pressed."); return None
            print("(film: the FAILs above are noted; the run goes on, keys on paper)")
        F = getattr(preflight, "fear", None)
        if F is not None and not F.allows(name):
            msg = f"fear {F.value:.2f} is over what '{name}' tolerates ({__import__('fear').TOLERATE[name]}): only information verbs (look, preflight; light it, look both ways)"
            if live: print("REFUSED: " + msg + ". Nothing was pressed."); return None
            print("(not live: " + msg + "; the run goes on, keys on paper)")
        p = PLANS[name]; f = dict(way=way, sec=seconds, wall=wall, cave=" or a cave entered (8 tiles under a roof)" if cave else "")
        print(f"purpose:  {p[0].format(**f)}\nmeasure:  {p[1].format(**f)}\nsuccess:  {p[2].format(**f)}\nstop:     {p[3].format(**f)}\nkeys:     {'SENT TO THE GAME' if live else 'on paper (' + where + ')'}", flush=True)
        import fear as fearmod
        io = Live(g, film=bool(film), wall=time.time() + wall if not film else None); fio = fearmod.FearIO(io, F) if F is not None else io; tape = record.Tape(fio, base, clock=time.time if live else None)
        run = Run(tape, Ledger(base + ".ledger.jsonl", where=where)); ANSWERS.clear(); k0 = len(g.keys.log); t_start = time.time()
        ends = []; s = s0 = first = None; row = None; why = "broke"
        while True:                                                                # live and dry: once. Film with again: the verb again until the stretch is over
            gen = agent.walk(side, budget=seconds, until=agent.in_cave() if cave else None, light=lamp_of(own), fear=F) if name == "walk" else agent.cross(side, budget=seconds)
            s0 = None; hit, why = False, "broke"; kk = run.keys
            try:
                s = s0 = tape.sense(); first = first or s0; i = gen.send(None)
                while True:
                    run.count(i); tape.act(i); s = tape.sense(); i = gen.send(s)
            except StopIteration as e:
                hit, why = e.value
            except Stop as e:
                why = str(e)
            except KeyboardInterrupt:
                why = "Ctrl+C"
            finally:
                run.count(Intent()); io.free()
            if s0 is not None:
                row = Row(f"{name} {way}", p[1].format(**f), why, bool(hit), round(s.t - s0.t, 1), run.keys - kk, round(max(0.0, s0.life - max(0.0, s.life)), 1)); run.ledger.add(row); ends.append((round(s0.t, 1), why, row.seconds))
            if not (film and again) or why in ("film over", "Ctrl+C") or s is None or s.t >= start + seconds: break
        if film and again: print(f"\nends on the film (start s, end, seconds): {ends}")
        s0 = first
        # after: let the body come to rest, no key down (looked at, not assumed)
        rest = "unknown"
        try:
            t = time.time(); calm = 0
            while time.time() - t < 1.5 and calm < 3:
                q = io.sense(); calm = calm + 1 if abs(q.vx) < .3 and abs(q.vy) < .5 else 0
            rest = "standing" if calm >= 3 else f"still moving (vx {q.vx:.1f}, vy {q.vy:.1f})"
        except Stop as e:
            rest = f"not seen ({e})"
        tape.close()
        if F is not None:
            if hit: F.succeed(name)
            if live: fearmod.save_proven(F.proven)
            ok_stop, why_not = F.safe_to_stop(); print("fear:     " + fearmod.words(F).replace("\n", "\n          ")); print("stop:     " + ("safe to stop" if ok_stop else "NOT SAFE TO LEAVE: " + "; ".join(why_not)))
        presses = [KEYNAME.get(w, str(w)) for _, w, on in g.keys.log[k0:] if on is True]; gaps = io.gaps or [0.0]
        dt = max(1e-6, (s.t - s0.t)) if s0 else 1e-6
        print(f"\nledger:   {json.dumps(row.__dict__) if row else 'no row: the verb never started'}")
        if row:
            gained = (s.x - s0.x) * side
            print(f"seconds:  {s.t - s0.t:.1f} on the game's clock, {time.time() - t_start:.1f} by the wall clock\nmeasure:  {gained:+.1f} tiles {way}, {gained / dt:+.2f} tiles/s")
        print(f"keys:     {run.keys} changes; presses {dict(collections.Counter(presses))}; {io.resends} re-sends after a keeper gap")
        print(f"life:     lost {f'{max(0.0, s0.life - s.life):.1f}' if s0 else '?'} (of max {g.most:.0f}); hearts hidden on {io.unknown} looks (life kept, not death)")
        print(f"looks:    {len(io.looks)}, {len(io.looks) / max(1e-6, time.time() - t_start):.1f}/s wall; longest gap {max(gaps):.2f} s; ground readings {sum(1 for q in io.looks if q[5])}; same grid dropped {io.same_grid}")
        print(f"ahead():  {dict(ANSWERS)}")
        print(f"tape:     {base}.looks.jsonl  ledger: {base}.ledger.jsonl")
        print(f"film:     {(rec[1] or 'see core/film_me.log') + '.mkv' if rec else 'none (' + where + ')'}")
        print(f"LAST: verb over ({why}); {rest}; keys down: {sorted(KEYNAME.get(k, str(k)) for k in g.keys.down) or 'none'}. What next is the pilot's choice.")
        return dict(row=row, why=why, looks=io.looks, gaps=gaps, answers=dict(ANSWERS), resends=io.resends, unknown=io.unknown, same=io.same_grid, rest=rest, wall=time.time() - t_start)
    finally:
        if rec: record.cut(rec[0])
        g.close()
        if park and not film:
            import gamepad; gamepad.park(); print("parked: the desktop is in front, the game stands still")


def look(film=None, start=0.0):
    """One sense in plain words (a few looks until a ground reading comes, at most 3 s)."""
    import game, little_hands as hands
    g = game.Game(dry=True, life=None, source=film_source(film, start) if film else None)
    if film: g.full = max(1, g.full)
    import fear as fearmod
    io = Live(g, film=bool(film)); t = time.time(); s = None; floor = Floor(); F = fearmod.Fear(live=True, proven=fearmod.load_proven())
    try:
        while time.time() - t < 3 and floor.grid is None:
            s = io.sense(); floor.look(s); F.feed(s, None, now=time.time() if not film else None)
    except Stop as e:
        print("no look:", e); g.close(); return
    lit = hands.lit(); role = ROLE.get(s.slot, f"slot {lit} (no role)") if not film else f"slot {lit}"
    print(f"life:     {s.life:.0f} of {s.full:.0f}" + ("" if s.life_known else " (hearts hidden: last known)"))
    print(f"in hand:  {role}; dark: {s.night}")
    print(f"place:    x {s.x:.1f} y {s.y:.1f} tiles, moving {s.vx:+.1f} {s.vy:+.1f} tiles/s")
    print(f"things:   " + (", ".join(f"{f[0] - s.x:+.1f} {f[1] - s.y:+.1f}" + (" (bar)" if s.bars and s.bars[k] else "") for k, f in enumerate(s.foes)) or "none"))
    if floor.grid is None:
        print("ground:   no reading in 3 s (the reader is blind or slow)")
    else:
        v, c = np.unique(np.asarray(floor.grid), return_counts=True); names = {EMPTY: "air", SOLID: "solid", PLATFORM: "platform", WATER: "water", DARK: "unknown"}
        print("tiles:    " + ", ".join(f"{names.get(int(a), a)} {n}" for a, n in zip(v, c)))
        print(f"ahead:    east '{agent.ahead(floor, s.x, s.y, s.vx, 1, s.vy)}', west '{agent.ahead(floor, s.x, s.y, s.vx, -1, s.vy)}' (as agent.ahead judges at this speed)")
    print("fear:     " + fearmod.words(F).replace("\n", "\n          ") + "\nallows:   " + (", ".join(v for v, tl in fearmod.TOLERATE.items() if F.value <= tl) or "nothing"))
    g.close()


def selftest():
    """The guards without the game: a stand-in Game, keys on paper, the window and the mouse faked. No key reaches Windows."""
    import game, gamepad, terra_io, win32api
    from world import State
    front = [True]; cur = [(500, 500)]
    gamepad.hwnd = lambda: 1; terra_io.is_foreground = lambda h: front[0]; win32api.GetCursorPos = lambda: cur[0]

    class Pic:
        def __init__(self, v): self.v = v
        def crop(self, h, box): return np.full((40, 200, 3), self.v, np.uint8)

    class G:
        def __init__(self): self.keys = game.Keys(True); self.s = Pic(0); self.foe_bars = []; self.queue = []; self.was = None
        def sense(self):
            q = self.queue.pop(0)
            if isinstance(q, Exception): raise q
            return q
        def act(self, i): self.keys.hold({0x44} if i.side > 0 else set())
    ok = True

    def check(good, what):
        nonlocal ok
        ok = ok and good; print(("ok   " if good else "BAD  ") + what)
    g = G(); io = Live(g); grid = np.zeros((3, 3), np.int8)
    g.queue = [State(t=0, life=80, grid=grid), State(t=.1, life=80, grid=grid), State(t=.2, life=0), State(t=.3, life=80)]
    a = io.sense(); b = io.sense(); c = io.sense()
    check(a.grid is grid and b.grid is None and io.same_grid == 1, "the same ground reading twice: the second is None (walk's 'blind' can fire)")
    check(c.life == 80 and not c.life_known and io.unknown == 1, "hearts gone from the picture: life kept at 80, marked unknown, not 0")
    io.act(Intent(side=1)); n = len(g.keys.log); io.last_act -= .6; io.act(Intent(side=1))
    check(len(g.keys.log) == n + 1 and g.keys.log[-1][1:] == (0x44, True) and io.resends == 1, "after .6 s without a key call the held D is sent again (the keeper let it go)")
    io.act(Intent(side=1)); check(len(g.keys.log) == n + 1, "no gap: nothing sent again")
    front[0] = False
    try: io.sense(); check(False, "not in front ends the verb")
    except Stop as e: check(str(e) == "not in front", "not in front ends the verb: " + str(e))
    front[0] = True; cur[0] = (700, 500)
    try: io.sense(); check(False, "a foreign mouse move ends the verb")
    except Stop as e: check(str(e) == "mouse moved", "a foreign mouse move ends the verb: " + str(e))
    cur[0] = io.cursor; io.wall = time.time() - 1
    try: io.sense(); check(False, "the wall clock ends the verb")
    except Stop as e: check(str(e) == "wall clock", "the wall clock ends the verb (State.t may stand still)")
    io.wall = None; g.queue = [game.Away("bag open")]
    try: io.sense(); check(False, "game.Away ends the verb")
    except Stop as e: check(str(e) == "bag open", "game.Game(leave=True) raising Away ends the verb: " + str(e))
    io.free(); check(not g.keys.down and g.keys.log[-1][1:] == (0x44, False), "free(): D let go, nothing down")
    L = lamp_of("Mining Helmet, Shine Potion"); k = (0, 48)
    check(L.step("ground ahead", True, 0.0, k, TORCH) == (None, None) and lamp_of(None).step("ground ahead", True, 0.0, k, TORCH) == (TORCH, None),
          "--own: a worn helmet keeps the torch out of the hand at night; without --own the torch as before")
    src = open(os.path.abspath(__file__), encoding="utf-8").read().lower(); src = src[:src.index("\ndef selftest")] + src[src.index("\ndef main"):]
    check("0x1b" not in src and "vk_escape" not in src, "no Escape key code (0x1B, VK_ESCAPE) in live.py outside this test")
    print("ALL OK" if ok else "SOMETHING IS WRONG"); return ok


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0]); a.add_argument("cmd", choices=["preflight", "look", "walk", "cross", "selftest"]); a.add_argument("way", nargs="?", choices=["east", "west"])
    a.add_argument("--seconds", type=float); a.add_argument("--dry", action="store_true"); a.add_argument("--film"); a.add_argument("--start", type=float, default=0.0); a.add_argument("--cave", action="store_true"); a.add_argument("--front", action="store_true", help="raise the game before the verb"); a.add_argument("--park", action="store_true", help="the desktop in front after the verb (the game stands still)"); a.add_argument("--again", action="store_true", help="film only: the verb again after each end, until --seconds of film are done"); a.add_argument("--life", type=float, help="max life (live default 100, Claude 4; a film reads the hearts)"); a.add_argument("--own", help='light means already on: "Mining Helmet,Shine Potion" (worn or drunk by the pilot; see LIVE.md)')
    o = a.parse_args()
    if o.cmd == "selftest": sys.exit(0 if selftest() else 1)
    if o.front and not o.film:
        import gamepad; gamepad.front()
    if o.cmd == "preflight":
        import game
        g = game.Game(dry=True, life=None, source=film_source(o.film, o.start) if o.film else None)
        if o.film: g.full = max(1, g.full)
        r = preflight(g, film=bool(o.film)); g.close(); print("ALL PASS" if r else "NOT READY")
        if o.park and not o.film: import gamepad; gamepad.park()
        sys.exit(0 if r else 1)
    if o.cmd == "look":
        look(o.film, o.start)
        if o.park and not o.film: import gamepad; gamepad.park()
        return
    if not o.way: a.error("east or west")
    verb(o.cmd, o.way, o.seconds or (20.0 if o.cmd == "walk" else 30.0), dry=o.dry, film=o.film, start=o.start, cave=o.cave, life=o.life, again=o.again, front=o.front, park=o.park, own=o.own)


if __name__ == "__main__":
    main()
