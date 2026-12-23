"""gamepad.py   the one place that touches the game's window, keys and mouse (system review, 19 Dec: about 12 key helpers, and 25
files importing the Martian-era autoplay.py only to learn the window handle, which also loaded the whole old stack).

Nothing happens on import: the window is found on first use, and found again if it went away.
    hwnd()                  the game window, or None
    key(vk, down)           one key down or up (with its scan code: what day.py and game.py sent)
    tap(vk, s=.1)           press and let go (tap about 0.1 s: shorter presses are often missed, CLAUDE.md)
    mouse(down)             the left button
    point(x, y)             the pointer to (x, y) in reference points of the 1456 x 819 picture; returns the screen place
    wheel(notches)          turn the wheel (120 per notch)
    front() / park()        raise the game (it runs) / leave the desktop in front (it stays frozen)
    playing()               the game is in front
    Held(dry)               holds a SET of keys and the mouse, and sends only changes (as game.Keys and day.Hands did)
Escape is never pressed: while Claude controls the screen it is Claude's own emergency stop (CLAUDE.md).

THE DARK GUARD (20 Dec: three live runs walked, dug and fought at night with no torch; each reached the keys by a path that skipped
the gate in core/live.py: limbs/day.py, limbs/dig_down.py, which call win32api directly). So the guard sits on win32api itself:
importing gamepad (terra_io imports it too) wraps win32api.keybd_event and win32api.mouse_event in this process, so every key-down
and click of every script passes it, whether it calls gamepad.key or win32api.keybd_event.
    When the view round me is dark and there is no light on me (light_reading: judged by brightness round the body, so a held torch,
    a placed torch, daylight, a helmet or a potion all pass), a key-down / button-down raises Dark, after letting go of the refused
    kind of keys this process holds, EXCEPT what gets light, information or OUT:
      slot keys 1-0, the wheel, the map key (M), Alt (the window raise), pointer moves;
      the JUMP key and the SMART SELECT key (the game's own bindings, bodies.bindings(): read, never assumed): the player, 21 Dec,
      "if you jump and tap shift for torch maybe could have saved you"; a jump moves me without walking into the unseen, Smart
      Select brings the torch to hand;
      the SMART CURSOR toggle (same bindings): it changes how the pointer aims and moves nothing; refused at 23:04 on 21 Dec, which
      cost a dig its first click;
      a left click while the lit slot holds a torch, or while Smart Select is held (placing the torch it brought out);
      SINCE 23 DEC every key bound only to game actions DECLARED to need no sight (terraria/knowledge/actions.json, each with its
      reason: QuickHeal, QuickMana, QuickBuff, QuickMount, the map, the bag, the hotbar keys): the guard exists because moving,
      aiming and placing need sight, so darkness refuses only those. Quiz of 22 Dec 21:37: H (heal) was refused at life 11.
    Still refused in the dark: walking, climbing and dropping keys, digging / attack clicks without light, the right click, throw,
    grapple, and every key whose action is not declared.
    Key-ups always pass.
    THE LOCK MAY NEVER REFUSE EVERYTHING (21 Dec quiz, death 85: in an underground lake no torch can burn, so the one act the guard
    allowed was impossible; it refused the jump key 13 times, the east key 3 times, clicks and the bag key, and I drowned):
      under water (the breath meter, core/water.py, in the same small view) the guard does not refuse: light cannot be made there;
      the answer is getting out. One line in dark_guard.log per episode.
      SELF-OPENING: when it has refused OPEN_N (3) or more acts within OPEN_SPAN (6) s, and in that time a torch attempt was let through
      (a torch click, the Smart Select key, or a torch seen lit in the bar) and I am still blind, the act that should clear the lock has
      been tried and failed: the lock is the fault. It opens for OPEN_FOR (10) s with "light cannot be made here" in dark_guard.log.
    DEFENCE IS NEVER REFUSED (23 Dec quiz, deaths 89, 90: a zombie on me in the dark, and the guard stance was refused). The guard exists to
      stop me EXPLORING blind; an interlock must not cost more than the risk it guards. A key-down sent inside defending(why) passes in the
      dark, one line in dark_guard.log per bout. Who may say so: the body, for a command its stance or task tagged {"for": "defence"}
      (bodies.apply, world._guarded), by the one rule in class Defence: a swing or a drink always; a step only onto ground I have walked
      or seen (KNOWN tiles past it at most). Walking on into unseen ground stays refused whatever it is tagged.
    allow_dark(reason, seconds<=5): the caller's escape hatch, each use appended to dark_overrides.log.
    Cost: one grab of the area round me at most every 0.4 s (CACHE), only when a key goes down and the game is in front.
    Its own errors fail OPEN, loudly: a line in dark_guard.log and on stderr.

ONE PATH (the subtraction, 20 Dec): a key-down, a button-down, the wheel or a pointer move reaches Windows only when the running
program is one of ENTRIES (core/live.py, limbs/menu_click.py, freeze.py). Any other program that imports this module (terra_io
does) and reaches those calls gets NotEntry naming core/live.py. Key-ups and button-ups always pass (letting go is always safe).
Stand-in tests that replace _orig send nothing to Windows and are not checked.
"""
import os, sys, time
import win32api, win32con, win32gui
import terra_io as t, windows

ESC = 0x1B
_hwnd = None


def hwnd():
    global _hwnd
    if not _hwnd or not win32gui.IsWindow(_hwnd): _hwnd = t.find_terraria()
    return _hwnd


_FLAG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sentinel.flag")


def _wait_for_sentinel():
    """While the sentinel fights (limbs/sentinel.py), every other script's keys and clicks wait (at most 20 s), and are let go first."""
    if os.environ.get("SENTINEL_CHILD") or not os.path.exists(_FLAG):
        return
    end = time.time() + 20
    while os.path.exists(_FLAG) and time.time() < end:
        time.sleep(.05)


HERE = os.path.dirname(os.path.abspath(__file__))
OVERRIDES, GUARD_LOG = os.path.join(HERE, "dark_overrides.log"), os.path.join(HERE, "dark_guard.log")
CACHE = .4                 # (task) seconds a reading is reused
DARK_CUT = 18              # (guard_radar.dark, torch.py) a pixel whose brightest channel is under this is black
DARK_SHARE = .5            # (film-measured, dark_guard_test.py) the area round me is dark when at least this share is black
LIT_CUT, LIT_SHARE = 24, .10   # (films, one cut for all: dark_guard_test.py) light on me: >= this share of the 6x6 tiles round my body brighter than LIT_CUT. My dark runs: the brightest tenth there 13-21; the user's cave play with a torch in hand 30-68. (60 blocked a held torch: player_08 1337 s)
TILES_X, TILES_Y = 120, 67.5   # tiles across and down a 1920x1080 view at zoom 1 (a tile is 16 game points)
FREE_VK = set(range(0x30, 0x3A)) | {0x4D, 0x12, 0xA4, 0xA5}     # slot keys 1-0, the map M, Alt (windows.bring_to_front)
MSG = ("dark, no light: free now are the jump key, the Smart Select key (torch to hand), a click with it held or with a torch lit, "
       "slot keys, map; get light or get out (select the torch and place it, then look)")
OPEN_N, OPEN_SPAN, OPEN_FOR = 3, 6.0, 10.0   # refusals / within s / s open: the self-opening (the docstring)


class Dark(RuntimeError):
    pass


class NotEntry(RuntimeError):
    pass


ENTRIES = {os.path.normcase(os.path.join(HERE, *p)) for p in (("core", "live.py"), ("limbs", "menu_click.py"), ("freeze.py",))}


def entry_ok(argv0=None):
    """Is the running program (sys.argv[0]) one of the kept entry points?"""
    a = sys.argv[0] if argv0 is None else argv0
    return bool(a) and os.path.normcase(os.path.abspath(a)) in ENTRIES


def entry_check(what, real):
    """Raise NotEntry when `real` (the true win32 call about to run) would send `what` from a program that is not an entry point."""
    if real is not _REAL.get(getattr(real, "__name__", "")) or entry_ok(): return
    _release_all()
    _say(GUARD_LOG, f"refused {what}: {os.path.basename(sys.argv[0] or '?')} is not an entry point")
    raise NotEntry(f"input refused ({what}): only core/live.py sends keys to the game (also limbs/menu_click.py, freeze.py); "
                   f"{sys.argv[0] or '?'} is retired or offline. Run: core/live.py VERB")


def light_reading(a, cx=None, cy=None, tile_w=None, tile_h=None):
    """(dark, lit) of a picture `a` (H x W x 3) with my body at (cx, cy) (default: the middle) and a tile tile_w x tile_h pixels.
    dark: share of black pixels within 10 tiles across and 7 down of me. lit: share of bright pixels within 3 tiles of me.
    Brightness only, no item names: any light on me shows as lit ground and walls round my body."""
    import numpy as np
    H, W = a.shape[:2]; cx = W / 2 if cx is None else cx; cy = H / 2 if cy is None else cy
    tw = tile_w or W / TILES_X; th = tile_h or H / TILES_Y
    m = a[..., :3].max(2) if a.ndim == 3 else a
    box = lambda nx, ny: m[max(0, int(cy - ny * th)):int(cy + ny * th), max(0, int(cx - nx * tw)):int(cx + nx * tw)]
    outer, inner = box(10, 7), box(3, 3)
    return float((outer < DARK_CUT).mean()), float((inner > LIT_CUT).mean())


def blind(dark, lit):
    return (dark >= DARK_SHARE) & (lit < LIT_SHARE)


_seen = {"t": -1e9, "blind": False, "dark": 0.0, "lit": 1.0, "water": False}
_refused = []                 # times of the last refusals (the self-opening counts them)
_tried = {"t": -1e9, "what": ""}   # the last torch attempt let through in the dark
_wet = {"on": False}         # an under-water episode is going on (one log line each)
_free = {}                    # {"jump": vk, "select": vk} from the game's bindings, read once
_override = {"until": 0.0, "reason": ""}
_downs = set()                # keys (vk) and buttons ("L", "R") this process holds down
_orig = {}
_REAL = {}                    # the true win32api functions by name (entry_check applies only to these)
_smart = {"on": False}       # smart cursor confirmed on by its box since the last Ctrl tap (smart_on)
_SMART_KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "core", "smart_state.json")
# 20 Dec: the box cannot be seen in a dark shaft (13 digs and tunnels refused in one day, 2 more in the night drill), and every new
# run forgot that it had been seen. So what was seen is KEPT across runs: on, with the time; any Ctrl tap of mine that is not
# undone forgets it; so does a dig that had no outcome with it taken as on (the dig's own prediction is the check).


def _smart_keep(how):
    import json
    try: json.dump({"on": True, "at": time.time(), "how": str(how)[:200]}, open(_SMART_KEPT, "w", encoding="utf-8"))
    except Exception: pass


def _smart_kept(max_age=1800.0):
    import json
    try:
        k = json.load(open(_SMART_KEPT, encoding="utf-8")); return k if k.get("on") and time.time() - k["at"] < max_age else None
    except Exception: return None


def smart_forget(why=""):
    _smart["on"] = False
    try: os.remove(_SMART_KEPT)
    except Exception: pass


def smart_tap(why=""):
    """One Ctrl tap asked by a dig that got no outcome where the box could not tell me the state (sand is the box's yellow, the
    dark hides it): what I believed about the smart cursor is dropped; the dig's next outcome says what it is."""
    tap(CTRL, .1); time.sleep(.15); smart_forget(why)


def smart_proved(how):
    """A dig broke blocks with the pointer far away: only the smart cursor does that. It is on."""
    _smart["on"] = True; _smart_keep(how)


def _say(path, line):
    try:
        with open(path, "a", encoding="utf8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + line + "\n")
    except Exception:
        pass


def free_keys():
    """{"jump": vk, "select": vk}: the game's own Jump and SmartSelect keys (core/bodies.bindings(), the selected profile), read once.
    A key not readable is simply not freed (never assumed)."""
    if "read" not in _free:
        _free["read"] = True
        try:
            if os.path.join(HERE, "core") not in sys.path: sys.path.append(os.path.join(HERE, "core"))
            import bodies
            b = bodies.bindings()
            for name, act in (("jump", "Jump"), ("select", "SmartSelect"), ("smart", "SmartCursor")):
                if isinstance(b.get(act), int): _free[name] = b[act]
        except Exception as e:
            _say(GUARD_LOG, f"DARK GUARD: bindings not read ({type(e).__name__}: {e}): jump and Smart Select are not freed")
    return {k: v for k, v in _free.items() if k in ("jump", "select", "smart")}


ACTIONS = os.path.join(HERE, "knowledge", "actions.json")     # the game's actions: which need sight (23 Dec: QuickHeal refused at life 11)


def action_sight(path=None):
    """{action: (needs sight, why)} as declared in knowledge/actions.json. An action not declared needs sight (unknown is not clear);
    {} when the file is not read (then only FREE_VK and the Jump/SmartSelect/SmartCursor keys are free, as before)."""
    try:
        import json
        d = json.load(open(path or ACTIONS, encoding="utf-8"))
        return {k: (bool(v.get("sight", True)), str(v.get("why", ""))) for k, v in d.items() if not k.startswith("_") and isinstance(v, dict)}
    except Exception as e:
        _say(GUARD_LOG, f"DARK GUARD: {os.path.basename(path or ACTIONS)} not read ({type(e).__name__}: {e}): only the fixed free keys pass"); return {}


def sightless(b=None, decl=None):
    """{vk: [actions]} of the keys bound ONLY to actions that need no sight (the rule follows the reason: the guard exists because moving,
    aiming and placing need sight; an action that does none of these, e.g. drinking a potion, is not refused by darkness). A key bound
    to one action that needs sight (or to one not declared) is not in it. b: the bindings ({action: key}); decl: action_sight()."""
    decl = action_sight() if decl is None else decl
    if b is None:
        try:
            if os.path.join(HERE, "core") not in sys.path: sys.path.append(os.path.join(HERE, "core"))
            import bodies; b = bodies.bindings()
        except Exception: b = {}
    by = {}
    for act, k in (b or {}).items():
        if act.startswith("_") or not isinstance(k, int): continue
        by.setdefault(k, []).append(act)
    return {k: sorted(acts) for k, acts in by.items() if decl and all(a in decl and not decl[a][0] for a in acts)}


def _free_vks():
    if "sightless" not in _free: _free["sightless"] = set(sightless())
    return set(free_keys().values()) | _free["sightless"]


def _water(a):
    try:
        if os.path.join(HERE, "core") not in sys.path: sys.path.append(os.path.join(HERE, "core"))
        import water
        return bool(water.under_water(a, tile=16)[0])
    except Exception as e:
        _say(GUARD_LOG, f"DARK GUARD: breath meter unread ({type(e).__name__}: {e})"); return False


def look_now():
    """The guard's reading of the live game (cached CACHE s): dict(blind, dark, lit, water)."""
    now = time.time()
    if now - _seen["t"] < CACHE: return _seen
    h = hwnd()
    if not h or not t.is_foreground(h):
        _seen.update(t=now, blind=False, dark=0.0, lit=1.0, water=False); return _seen        # the game is not in front: these keys do not reach it
    _, _, cw, ch = t.client_rect(h)
    hx, hy = 10.5 * 16 * t.REF_W / cw, 7.5 * 16 * t.REF_H / ch                  # a tile is 16 client pixels (zoom 1)
    a = t.grab(h, (t.REF_W / 2 - hx, t.REF_H / 2 - hy, t.REF_W / 2 + hx, t.REF_H / 2 + hy))
    d, l = light_reading(a, tile_w=16, tile_h=16); b = blind(d, l)
    _seen.update(t=now, blind=b, dark=d, lit=l, water=_water(a) if b else False); return _seen


_torch = {"t": -1e9, "v": False}


def _torch_lit_cached():
    """lit_slot_is_torch reads item names (about 1 s). 20 Dec, film claude_21: every refused key in the dark cost a whole tick of the
    loop (1.07 s, 'too slow', frozen in the dark). One reading serves for 2 s."""
    now = time.time()
    if now - _torch["t"] > 2.0: _torch.update(t=now, v=lit_slot_is_torch())
    return _torch["v"]


def lit_slot_is_torch():
    if os.path.join(HERE, "limbs") not in sys.path: sys.path.append(os.path.join(HERE, "limbs"))
    import little_hands, hotbar
    lit = little_hands.lit()
    if not lit: return False
    out, _ = hotbar.read(lambda _h, box: t.grab(hwnd(), box), lit)
    name = dict(out).get(lit) or ""
    return "Torch" in name or "Glowstick" in name or "Flare" in name


def allow_dark(reason, seconds=3.0):
    """The one escape hatch: for a real emergency, act in the dark for at most 5 s. Logged."""
    seconds = min(5.0, max(0.0, float(seconds)))
    _override.update(until=time.time() + seconds, reason=str(reason))
    _say(OVERRIDES, f"allow_dark {seconds:.1f} s: {reason} (by {os.path.basename(sys.argv[0] or '?')})")


_defence = {"why": None, "said": -1e9}
DEF_SAY = 5.0                 # s: one log line per bout of defending in the dark


class defending:
    """with defending(why): the key-downs inside are defence (swing at what is on me, step out of contact): the dark guard lets them pass."""
    def __init__(self, why): self.why = str(why) if why else None
    def __enter__(self): self.was, _defence["why"] = _defence["why"], self.why
    def __exit__(self, *a): _defence["why"] = self.was


class Defence:
    """Which commands of a tick are defence: the one rule for the live body and the simulated one (tiles, x east +, y down +).
    A hand command tagged {"for": "defence"} always is (a swing or a drink moves me nowhere). A legs command tagged so is while the way it
    goes is ground I know: walked in this run (trail: column -> my y there), or read lit by the newest view (seen), KNOWN tiles past
    that at most. In the dark only a walk makes ground known, not a step made as defence nor a throw, or the rule would let me back off for ever."""
    KNOWN = 2.0                # tiles past known ground a defensive step may reach: my body is 2 wide
    LEVEL = 6.0                # tiles: the same column walked at another height is other ground (a shaft I fell down); places.FALL_MIN
    JUMP = 5.0                 # tiles between two ticks that no legs make: the view moved (a respawn): the trail starts again

    def __init__(self): self.trail, self.at = {}, None

    def walked(self, x, y, blind=False, by_me=True):
        """by_me: a walk key is down that is not defence (it passed the guard). Where a blow threw me in the dark is not ground I know."""
        if self.at is not None and (abs(x - self.at[0]) > self.JUMP or abs(y - self.at[1]) > 2 * self.JUMP): self.trail.clear()
        self.at = (x, y)
        if not blind or by_me or not self.trail: self.trail[int(round(x))] = y

    def knows(self, way, seen=()):
        """seen: the view's codes that way, outward from 2 tiles off (ints = lit ground)."""
        if self.at is None or way not in ("east", "west"): return False
        x, y = self.at; s = 1 if way == "east" else -1
        level = [c for c, h in self.trail.items() if abs(h - y) <= self.LEVEL]
        if any((c - x) * s >= -self.KNOWN + 1 for c in level): return True       # known ground from here to at least one tile on
        return bool(seen) and isinstance(seen[0], int) and abs(seen[0]) <= self.LEVEL

    def why(self, cmds, channel, seen=()):
        c = (cmds or {}).get(channel) or {}
        if c.get("for") != "defence": return None
        if channel == "legs" and c.get("move") and not self.knows(c["move"], seen): return None
        return c.get("why") or "defending myself"


def _release_all(keep=()):
    """Let go of every key and button this process holds (keep: those not let go, e.g. a held jump while a walk key is refused)."""
    for k in list(_downs):
        if k in keep: continue
        try:
            if k == "L": _orig["me"](win32con.MOUSEEVENTF_LEFTUP, 0, 0)
            elif k == "R": _orig["me"](win32con.MOUSEEVENTF_RIGHTUP, 0, 0)
            elif k in XBUTTON: _orig["me"](XUP, 0, 0, XBUTTON[k])
            else: _orig["kb"](k, win32api.MapVirtualKey(k, 0), win32con.KEYEVENTF_KEYUP, 0)
        except Exception:
            pass
        _downs.discard(k)
    if not keep: _downs.clear()


def torch_tried(what):
    """A torch attempt was let through in the dark (a torch click, Smart Select, a torch seen lit): the self-opening counts it."""
    _tried.update(t=time.time(), what=str(what))


def check(what, free_if_torch=False):
    """Raise Dark if `what` (a key-down or button-down) would act in the dark. Fails open on the guard's own errors, loudly.
    Never refuses under water, and opens itself when refusing has outlived a failed torch attempt (the module's docstring)."""
    now = time.time()
    if now < _override["until"]: return
    try:
        s = look_now()
        if not s["blind"]: _wet["on"] = False; return
        if _defence["why"]:
            if not -1e-9 <= now - _defence["said"] < DEF_SAY: _say(GUARD_LOG, f"defence passes in the dark ({what}): {_defence['why']} (dark {s['dark']:.0%}, lit {s['lit']:.0%})"); _defence["said"] = now
            return
        if s.get("water"):
            if not _wet["on"]:
                _wet["on"] = True
                _say(GUARD_LOG, f"under water (breath meter seen), dark {s['dark']:.0%}: not refusing, light cannot be made here; get out ({what})")
            return
        _wet["on"] = False
        if free_if_torch:
            sel = free_keys().get("select")
            if sel is not None and sel in _downs: torch_tried(f"{what} with Smart Select held"); return
            if _torch_lit_cached(): torch_tried(f"{what} with a torch lit"); return
        _refused[:] = [x for x in _refused if now - x <= OPEN_SPAN] + [now]
        if len(_refused) >= OPEN_N and now - _tried["t"] > OPEN_SPAN and _torch_lit_cached():
            torch_tried("a torch lit in the bar while refusing")              # a torch in hand and still blind: it does not burn here
        if len(_refused) >= OPEN_N and now - _tried["t"] <= OPEN_SPAN:
            _override.update(until=now + OPEN_FOR, reason="light cannot be made here")
            msg = (f"OPENED for {OPEN_FOR:.0f} s: light cannot be made here ({len(_refused)} refusals in {OPEN_SPAN:.0f} s after a torch "
                   f"attempt that left me blind: {_tried['what']}); letting {what} through")
            _say(GUARD_LOG, msg); _say(OVERRIDES, "self-opening: " + msg); print("DARK GUARD " + msg, file=sys.stderr, flush=True)
            _refused.clear(); return
    except Exception as e:
        msg = f"DARK GUARD ERROR, failing open for {what}: {type(e).__name__}: {e}"
        _say(GUARD_LOG, msg); print(msg, file=sys.stderr, flush=True); return
    _release_all(keep=_free_vks())
    _say(GUARD_LOG, f"blocked {what}: dark {s['dark']:.0%}, lit {s['lit']:.0%} ({os.path.basename(sys.argv[0] or '?')})")
    raise Dark(f"{MSG} (blocked {what}; dark {s['dark']:.0%} round me, light on me {s['lit']:.0%})")


def _kb(vk, scan=0, flags=0, extra=0):
    up = bool(flags & win32con.KEYEVENTF_KEYUP)
    if not up and vk in (0x11, 0xA2, 0xA3): smart_forget("a Ctrl tap")        # any Ctrl tap: smart cursor state unknown again (smart_on keeps it anew)
    if up: _downs.discard(vk)
    else:
        entry_check(f"key 0x{vk:02X}", _orig["kb"])
        fv = free_keys()
        if vk == fv.get("select") and vk not in _downs:
            try:
                if look_now()["blind"]: torch_tried("the Smart Select key")       # the look: brings the torch out
            except Exception: pass
        if vk not in FREE_VK and vk not in _free_vks(): check(f"key 0x{vk:02X}")      # 23 Dec: free = keys whose actions need no sight (knowledge/actions.json)
        if vk not in FREE_VK: _downs.add(vk)
    return _orig["kb"](vk, scan, flags, extra)


def _me(flags, dx=0, dy=0, data=0, extra=0):
    if flags & win32con.MOUSEEVENTF_LEFTUP: _downs.discard("L")
    if flags & win32con.MOUSEEVENTF_RIGHTUP: _downs.discard("R")
    if flags & ~(win32con.MOUSEEVENTF_LEFTUP | win32con.MOUSEEVENTF_RIGHTUP | win32con.MOUSEEVENTF_MIDDLEUP): entry_check(f"mouse 0x{flags:X}", _orig["me"])
    if flags & win32con.MOUSEEVENTF_LEFTDOWN: check("left click", free_if_torch=True); _downs.add("L")
    if flags & win32con.MOUSEEVENTF_RIGHTDOWN: check("right click"); _downs.add("R")
    if flags & XUP: _downs.discard(next((k for k, v in XBUTTON.items() if v == data), None))
    if flags & XDOWN and data in XBUTTON.values(): _downs.add(next(k for k, v in XBUTTON.items() if v == data))   # a slot button: free, as slot keys are
    return _orig["me"](flags, dx, dy, data, extra)


def _sc(pos):
    entry_check("pointer move", _orig["sc"])
    return _orig["sc"](pos)


def install():
    """Wrap win32api's key, button and pointer calls in this process (once)."""
    if "kb" in _orig: return
    _orig["kb"], _orig["me"], _orig["sc"] = win32api.keybd_event, win32api.mouse_event, win32api.SetCursorPos
    _REAL.update({f.__name__: f for f in _orig.values()})
    win32api.keybd_event, win32api.mouse_event, win32api.SetCursorPos = _kb, _me, _sc


install()


def key(vk, down):
    if vk == ESC: raise ValueError("never press Escape from a script")
    if down: _wait_for_sentinel()
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if down else win32con.KEYEVENTF_KEYUP, 0)


def tap(vk, s=.1):
    key(vk, True); time.sleep(s); key(vk, False)


def mouse(down):
    if down: _wait_for_sentinel()
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN if down else win32con.MOUSEEVENTF_LEFTUP, 0, 0)


def point(x, y):
    _wait_for_sentinel()
    l, u, w, h = t.client_rect(hwnd())
    at = int(l + x / t.REF_W * w), int(u + y / t.REF_H * h)
    win32api.SetCursorPos(at)
    return at


XDOWN, XUP = 0x0080, 0x0100                   # MOUSEEVENTF_XDOWN / XUP; data names the button
XBUTTON = {"X1": 1, "X2": 2}                   # the side buttons (Terraria's Mouse4 = X1, Mouse5 = X2): the player binds hotbar slots to them


def xbutton(name, down):
    """A mouse side button ("X1" | "X2") down or up, through the guarded mouse_event like every other input."""
    if down: _wait_for_sentinel()
    win32api.mouse_event(XDOWN if down else XUP, 0, 0, XBUTTON[name])


def wheel(notches):
    win32api.mouse_event(0x0800, 0, 0, int(120 * notches))


def front():
    """Raise the game (it runs), hide the old co-pilot's "Paused by Claude" label if it shows, and give the game a moment (as autoplay.front did)."""
    ok = windows.bring_to_front(hwnd())
    label = win32gui.FindWindow("Static", "Paused by Claude")
    if label: win32gui.ShowWindow(label, win32con.SW_HIDE)
    time.sleep(.3)
    return ok


def park():
    return windows.park()


def playing():
    return bool(hwnd()) and t.is_foreground(hwnd())


class Held:
    """What is held down now; only changes are sent. dry: send nothing (practice, films). log: the last 400 changes."""
    def __init__(self, dry=False):
        self.dry, self.down, self.log = dry, set(), []

    def send(self, what, on):
        self.log = self.log[-400:] + [(time.time(), what, on)]
        if self.dry: return
        if what == "mouse": mouse(on)
        else: key(what, on)

    def hold(self, wanted):
        wanted = set(wanted)
        for k in self.down - wanted: self.send(k, False)
        for k in wanted - self.down: self.send(k, True)
        self.down = wanted

    def free(self):
        self.hold(set())


# ---------------------------------------------------------------- digging and chopping with smart cursor: point FAR, then hold
# The user (19-20 Dec): "point to a direction far", "I typically at least point 1/4 screen away"; "for auto cursor dig, you are
# still pointing very near the body" (day.py hide held the pick 2 tiles under my feet for 34 s and mined nothing).
# Their films (core/dark_guard_test.py far): while use is held >= 1.5 s, the pointer is a median 10 tiles from the body (middle half
# 6-17, 90th percentile 25) = 0.09 of the picture width from the middle; a quarter or more in only 5 % of those moments. So the
# measured way is far, but mostly nearer than a quarter; the user's own floor (a quarter) is kept, as they asked.
ME = (728, 405)                    # (player.ME) my body in the 1456 x 819 picture
FAR = .25                          # (the user) the pointer at least this share of the picture away, along the wanted direction
CTRL = 0xA2                        # smart cursor toggle (the user's bindings: Toggle mode)


def far_point(dx, dy, frac=FAR):
    """The pointer place FAR along (dx, dy) from my body: a quarter of the picture across (30 tiles) or down (17 tiles), on the ellipse."""
    import math
    d = math.hypot(dx, dy) or 1.0; ux, uy = dx / d, dy / d
    x, y = ME[0] + ux * frac * t.REF_W, ME[1] + uy * frac * t.REF_H
    return min(max(x, 330.0), 1130.0), min(max(y, 90.0), 760.0)            # never on the bar or the minimap (day.Hands.aim)


def _near(grab, r=6):
    """Real pixels round my body (r tiles in each direction)."""
    return grab((ME[0] - r * 12.2, ME[1] - r * 12.2, ME[0] + r * 12.2, ME[1] + r * 12.2)).astype("int16")


def _yellow(a):
    import numpy as np
    return np.minimum(a[..., 0], a[..., 1]) - a[..., 2]                     # the box is see-through yellow (skill.yellowness)


def _box(y, size=15, level=40, fill=.8):      # level 40: the box in a shaded shaft is dimmer (221 of 225 at 40, 44 at 80; film claude_34)
    """Where the smart cursor's box is in a yellowness picture of the 1456-wide frame: the top-left (x, y) of the fullest size x size
    square with at least `fill` of its pixels above `level`, or None. 20 Dec, by day: the box measured 213 pixels above 100 in a
    15 x 15 square (max 173); scenery near me (a pet's outline, flowers) had up to 89 such pixels, but scattered."""
    import numpy as np
    m = (y > level).astype("int32"); c = np.pad(m.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    w = c[size:, size:] - c[:-size, size:] - c[size:, :-size] + c[:-size, :-size]
    i = int(w.argmax()); r, q = divmod(i, w.shape[1])
    return (q, r) if w[r, q] >= fill * size * size else None


def smart_seen(dx, dy, grab=None, settle=.2):
    """Is smart cursor ON, by SEEING its box, with no toggle: point far along the work, far across it, and far along again. With it on,
    the box sits on the next block toward the pointer: there along (twice, at one place), and gone or elsewhere across.
    Returns (on, along, across): the box's places. (Until 20 Dec this counted every yellowish change near me: by day the scenery
    made more change than the box, and a dig with the smart cursor ON was refused twice, film claude_27/28.)"""
    grab = grab or (lambda box: t.grab(hwnd(), box))
    point(*far_point(dx, dy)); time.sleep(settle); a = _box(_yellow(_near(grab)))
    point(*far_point(-dy or 1, dx)); time.sleep(settle); b = _box(_yellow(_near(grab)))
    point(*far_point(dx, dy)); time.sleep(settle); c = _box(_yellow(_near(grab)))
    same = lambda p, q: p is not None and q is not None and abs(p[0] - q[0]) <= 3 and abs(p[1] - q[1]) <= 3
    return same(a, c) and not same(a, b), a, b


def smart_on(dx, dy, grab=None, say=print, tap_s=.1):
    """Smart cursor ON, confirmed by its box (the tool must be in hand). Seen on: done. Not seen: ONE Ctrl tap, then look again;
    seen on now: it had been off. Still not seen: tap back (the state is as before) and return False: no dig without it."""
    if _smart["on"]: return True                                          # seen on, and no Ctrl tap since
    k = _smart_kept()
    if k:                                                                 # seen on in an earlier run, no tap of mine since: the dig's outcome checks it
        say(f"smart cursor: taken as on (its box was seen at {time.strftime('%H:%M:%S', time.localtime(k['at']))}; no Ctrl tap of mine since)"); _smart["on"] = True; return True
    on, m, n = smart_seen(dx, dy, grab)
    if on: say(f"smart cursor: on (box moved {m}, back {n})"); _smart["on"] = True; _smart_keep("box seen"); return True
    tap(CTRL, tap_s); time.sleep(.15)
    on, m2, n2 = smart_seen(dx, dy, grab)
    if on: say(f"smart cursor: was off (box {m}/{n}); turned on, box seen ({m2}/{n2})"); _smart["on"] = True; _smart_keep("box seen"); return True
    tap(CTRL, tap_s); time.sleep(.15)
    # 20 Dec, in my shaft: the box stood on one tile whichever way I pointed (one block in reach), so "it moves" failed; the tap
    # made it vanish. A box that is there, and gone exactly when Ctrl is tapped, was the smart cursor's: it was on, and is on again.
    if m is not None and m2 is None and n2 is None:
        say(f"smart cursor: on (box {m} did not move, but vanished on a tap: tapped back)"); _smart["on"] = True; _smart_keep("box seen"); return True
    say(f"smart cursor NOT CONFIRMED (box {m}/{n}, after a tap {m2}/{n2}): tapped back, no dig"); return False


def dig_toward(dx, dy, seconds=3.0, budget=2.5, grab=None, say=print, sleep=time.sleep, clock=time.time, smart_ok=None):
    """Dig or chop along (dx, dy) with smart cursor: light (the dark guard), smart cursor confirmed on, pointer FAR, hold use.
    Outcome: the ground ahead of me changes (a block broke, or I sank and the view scrolled) or the bar changes (an item picked up).
    No outcome within `budget` s of the start or of the last outcome: let go, say NO OUTCOME, return False.
    Returns True when `seconds` passed with outcomes. smart_ok: a callable instead of smart_on (stand-ins)."""
    import numpy as np
    grab = grab or (lambda box: t.grab(hwnd(), box))
    check("dig: before smart cursor")                                       # light first: raises Dark with what to do
    if not (smart_ok or (lambda: smart_on(dx, dy, grab, say)))():
        say("NO DIG: smart cursor not confirmed on"); return False
    d = max(1e-6, (dx * dx + dy * dy) ** .5); ux, uy = dx / d, dy / d
    ahead = lambda: grab((ME[0] + ux * 30 - 40, ME[1] + uy * 30 - 40, ME[0] + ux * 30 + 40, ME[1] + uy * 30 + 40)).astype("int16")
    bar = lambda: grab((0, 0, 380, 60)).astype("int16")
    x, y = far_point(dx, dy); point(x, y)
    a0, b0 = ahead(), bar(); start = last = clock(); got = 0
    mouse(True)
    try:
        while clock() - start < seconds:
            sleep(.25); a, b = ahead(), bar()
            if np.abs(a - a0).mean() > 12 or (np.abs(b - b0).max(2) > 60).sum() >= 6:
                got += 1; last = clock(); a0, b0 = a, b
            if clock() - last > budget:
                say(f"NO OUTCOME: held use {clock() - start:.1f} s toward ({dx:+.0f}, {dy:+.0f}), pointer at ({x:.0f}, {y:.0f}), nothing broke and nothing came: stopped"); return False
    finally:
        mouse(False)
    say(f"dug toward ({dx:+.0f}, {dy:+.0f}) {seconds:.1f} s: {got} outcomes"); return True
