"""core/powers.py   The Journey world's own powers as lab instruments (22 Dec; the player: "Yes, use them"): god mode, time of day.

Why: on 21 Dec I opened this menu by hand with a zombie on me and died in about 3 s (death 82), and the face icon TOGGLES, so a
blind click can switch god mode off. Here every state is READ at one known place with one known look before a click, and after it.

    powers.py state                 what the picture shows now: menu open or not; with the personal submenu open, god mode on or off
    powers.py god on|off [WHY]      opens the menu if closed, opens the personal submenu, reads the face, clicks it only if it differs,
                                    reads again, closes the menu. Prints what it saw at each step.
    powers.py time dawn|noon|dusk|midnight [WHY]   opens the menu if closed, the time submenu, clicks the hour (no toggle), closes.
    powers.py test                  the two readings on held-out film frames of claude_59 (21 Dec), no game needed
    powers.py learn                 cut the six known looks from the film again
WHY is passed to menu_click.py as dark:WHY (the logged 5 s allowance) for use at night. Points: knowledge/menus/journey_powers.json.
The clicks are sent by limbs/menu_click.py (one of the three programs allowed to send); this file itself sends nothing."""
import json, os, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.dirname(HERE)) if p not in sys.path]
P = json.load(open(os.path.join(HERE, "..", "knowledge", "menus", "journey_powers.json"), encoding="utf-8"))
LIMBS = os.path.join(HERE, "..", "limbs")


TPL = os.path.join(HERE, "..", "knowledge", "menus", "journey_powers_looks.npz")     # 24 x 24 grey looks cut from claude_59 at 109 s and 125 s (powers.py learn)
HALF, SLACK, HOLDS = 12, 3, .70      # look half-size (an icon box is about 27 points); search slack for scaling; match that counts (held-out frames
                                     # of claude_59: every right look matched above .8, the crafting window and the land below .5: powers.py test)

def _grey(pic): return np.asarray(pic)[..., :3].astype(np.float32).mean(axis=2)

def _cut(g, at, half=HALF): x, y = int(round(at[0])), int(round(at[1])); return g[y - half:y + half, x - half:x + half]

def _match(g, at, tpl):
    """Best normalised correlation of the known look within SLACK points of its known place (one look, one place)."""
    best = -1.0; t = tpl - tpl.mean(); tn = float(np.sqrt((t * t).sum())) or 1.0
    for dy in range(-SLACK, SLACK + 1):
        for dx in range(-SLACK, SLACK + 1):
            c = _cut(g, (at[0] + dx, at[1] + dy))
            if c.shape != tpl.shape: continue
            c = c - c.mean(); cn = float(np.sqrt((c * c).sum())) or 1.0; best = max(best, float((c * t).sum()) / (cn * tn))
    return best

def looks(): return dict(np.load(TPL))

def menu_open(pic):
    """The left column is on the screen: the gear, the weather and the skull (icons I never select, so never highlighted) at their places."""
    g = _grey(pic); L = looks(); C = P["left_column"]
    return sum(_match(g, C[k], L[k]) >= HOLDS for k in ("research", "weather", "difficulty")) >= 2

def god_on(pic):
    """True / False from the face's ground (yellow = on), only when the personal submenu is really open (its brick icon at its
    place) and the face matches one of its two known looks; else None, and nothing may be clicked on it."""
    g = _grey(pic); L = looks(); S = P["personal_submenu"]
    if _match(g, S["placement_range"], L["placement_range"]) < HOLDS: return None
    on, off = _match(g, S["god_mode"], L["god_on"]), _match(g, S["god_mode"], L["god_off"])
    if max(on, off) < HOLDS: return None
    x, y = S["god_mode"]; a = np.asarray(pic)[y - 12:y + 12, x - 12:x + 12, :3].astype(int)
    yellow = float(((a[..., 0] > 170) & (a[..., 1] > 130) & (a[..., 2] < 120)).mean())
    return yellow > .20 if (on > off) == (yellow > .20) else None      # the look and the colour must agree


def sub_open(pic, name):
    """Is this submenu on the screen now? The game remembers which one was open and a click on its column icon CLOSES it
    (22 Dec flight: twice my next click then landed on the world, with the sword in hand). Read first, click after."""
    g = _grey(pic); L = looks()
    if name == "personal": return _match(g, P["personal_submenu"]["placement_range"], L["placement_range"]) >= HOLDS
    if name == "time": return min(_match(g, P["time_submenu"][k], L["time_" + k]) for k in ("dawn", "rate")) >= HOLDS
    if name == "slider": return min(_match(g, P["spawn_slider"][k + "_label"], L["slider_" + k]) for k in ("x1", "x10")) >= HOLDS
    raise KeyError(name)

def knob(pic):
    """Where the spawn slider's knob stands: (y, mark) with mark 'x10' / 'x1' / 'x0' when within 6 points of that end or the
    middle, else 'between'; None when the slider is not on the screen."""
    if not sub_open(pic, "slider"): return None
    S = P["spawn_slider"]; x = S["track_x"]; a = np.asarray(pic)[S["x10_y"] - 8:S["x0_y"] + 9, x - 9:x + 10, :3].astype(int)
    white = ((a.min(axis=2) > 200)).sum(axis=1)                    # the knob is the one white bar across the track
    if white.max() < 8: return None
    y = int(np.flatnonzero(white >= white.max() * .8).mean()) + S["x10_y"] - 8
    for k in ("x10", "x1", "x0"):
        if abs(y - S[k + "_y"]) <= 6: return y, k
    return y, "between"

def _film(t, film="claude_59"):
    import dig
    from PIL import Image
    return np.asarray(Image.fromarray(dig.grab(film, [t])[t]).resize((1456, 819), Image.BILINEAR))

def learn():
    a, b = _grey(_film(109.0)), _grey(_film(125.0)); C, S = P["left_column"], P["personal_submenu"]
    np.savez(TPL, research=_cut(a, C["research"]), weather=_cut(a, C["weather"]), difficulty=_cut(a, C["difficulty"]),
             placement_range=_cut(a, S["placement_range"]), god_on=_cut(a, S["god_mode"]), god_off=_cut(b, S["god_mode"]))
    c, d = _grey(_film(1400.0, "claude_65")), _grey(_film(1428.0, "claude_65")); T = P["time_submenu"]
    np.savez(TPL, **dict(np.load(TPL)), time_dawn=_cut(c, T["dawn"]), time_rate=_cut(c, T["rate"]),
             slider_x1=_cut(d, P["spawn_slider"]["x1_label"]), slider_x10=_cut(d, P["spawn_slider"]["x10_label"]))
    print("learned 6 looks from claude_59 at 109 s and 125 s, 4 from claude_65 at 1400 s and 1428 s ->", TPL)


def grab():
    """The window in REFERENCE points (1456 x 819): the grab is the window's own pixels (1920 wide), every point and look here is not."""
    import gamepad, terra_io
    from PIL import Image
    a = np.ascontiguousarray(terra_io.grab(gamepad.hwnd(), (0, 0, 1456, 819))[..., :3])
    return np.asarray(Image.fromarray(a).resize((1456, 819), Image.BILINEAR))

def click(*args, why=None):
    a = ([f"dark:{why}"] if why else []) + [("%d,%d" % tuple(x)) if isinstance(x, (list, tuple)) else x for x in args]
    r = subprocess.run([sys.executable, "-X", "utf8", "menu_click.py"] + a, cwd=LIMBS, capture_output=True, text=True)
    if r.returncode: print("menu_click failed:", (r.stderr or r.stdout).strip()[-300:]); sys.exit(1)

def open_menu(why):
    if menu_open(grab()): print("menu:     already open"); return
    click("key:ToggleCreativeMenu", why=why); time.sleep(.3)
    if not menu_open(grab()): print("menu:     NOT open after the key: stopped, nothing else clicked"); sys.exit(1)
    print("menu:     opened")

def open_sub(name, why, at=None):
    """The submenu (or the slider) on the screen, checked: read; click its icon only if it is not there; read again."""
    at = at or P["left_column"][name]
    for go in (0, 1, 2):
        if sub_open(grab(), name): return True
        if go == 2: break
        click(at, "h:300,700", why=why); time.sleep(.35)
    print(f"{name}:  NOT open after two clicks on its icon: stopped, nothing else clicked"); return False

def bag_open(pic):
    import copilot
    return bool(copilot.bag_shows(np.asarray(pic)[0:240, 0:400]))

def close_menu(why):
    """The menu key opens the bag with the menu and leaves it open on closing (22 Dec flight: the loop then stood with no slot
    lit and froze itself on 'senses lost'). So: close the menu, then the bag if it still shows, and say what was read."""
    click("key:ToggleCreativeMenu", why=why); time.sleep(.3); pic = grab(); print("menu:     " + ("STILL OPEN" if menu_open(pic) else "closed"))
    if bag_open(pic): click("key:Inventory", why=why); time.sleep(.3); print("bag:      " + ("STILL OPEN" if bag_open(grab()) else "closed"))


def main(argv):
    cmd = argv[0] if argv else "state"; why = " ".join(argv[2:]) or None
    if cmd == "test": return test()
    if cmd == "learn": learn(); return 0
    if cmd == "state":
        pic = grab(); print(f"menu open: {menu_open(pic)}; god mode: {god_on(pic)} (None = the personal submenu is not open)"); return 0
    if cmd == "god" and argv[1] in ("on", "off"):
        want = argv[1] == "on"; open_menu(why); open_sub("personal", why); s = god_on(grab())
        if s is None: print("god mode: the face is not readable (submenu not open?): nothing clicked"); close_menu(why); return 1
        print(f"god mode: read {'ON' if s else 'OFF'}")
        if s != want:
            # 22 Dec, first live use: with the pointer left on the face its tooltip covered the icons and the reading failed
            click(P["personal_submenu"]["god_mode"], "h:300,700", why=why); time.sleep(.3); s = god_on(grab()); print(f"god mode: clicked; now read {'ON' if s else 'OFF' if s is False else 'UNREADABLE'}")
        close_menu(why); print(f"god mode: {'ON' if s else 'OFF'}" + ("" if s == want else "  NOT AS WANTED")); return 0 if s == want else 1
    if cmd == "time" and argv[1] in ("dawn", "noon", "dusk", "midnight"):
        open_menu(why)
        if not open_sub("time", why): close_menu(why); return 1
        click(P["time_submenu"][argv[1]], "h:300,700", why=why); time.sleep(.3); close_menu(why)
        print(f"time:     clicked {argv[1]} (no toggle; check the sky in the next look)"); return 0
    if cmd == "spawn" and (len(argv) == 1 or argv[1] in ("x10", "x1", "x0")):
        S = P["spawn_slider"]; open_menu(why)
        if not (open_sub("personal", why) and open_sub("slider", why, at=P["personal_submenu"]["spawn_rate"])): close_menu(why); return 1
        k = knob(grab()); print(f"spawn:    the knob stands at {k}")
        if len(argv) > 1 and (k is None or k[1] != argv[1]):
            click((S["track_x"], S[argv[1] + "_y"]), "h:300,700", why=why); time.sleep(.3); k = knob(grab()); print(f"spawn:    clicked {argv[1]}; the knob now stands at {k}")
        close_menu(why); return 0 if len(argv) == 1 or (k and k[1] == argv[1]) else 1
    print(__doc__); return 2


def test():
    """Held out: none of these moments is one the looks were cut from (109 s, 125 s). Labels by eye (runs/dig/c59_states.jpg)."""
    import dig
    from PIL import Image
    want = {97.0: (False, None), 101.0: (True, True), 105.0: (True, True), 113.0: (True, False), 117.0: (True, False), 121.0: (True, False),
            129.0: (True, False), 133.0: (True, False), 137.0: (False, None), 201.0: (True, None), 205.0: (True, None), 209.0: (False, None),
            53.0: (False, None), 141.0: (False, None), 165.0: (False, None), 229.0: (False, None)}
    pics = dig.grab("claude_59", sorted(want)); ok = True
    for t in sorted(want):
        a = np.asarray(Image.fromarray(pics[t]).resize((1456, 819), Image.BILINEAR)); got = (menu_open(a), god_on(a))
        ok &= got == want[t]; print(f"  {t:5.0f} s  menu open {got[0]!s:5}  god {got[1]!s:5}  {'ok' if got == want[t] else 'WRONG, want ' + str(want[t])}")
    # 22 Dec flight (claude_65): which submenu is open, the slider and its knob. The looks were cut at 1400 s and 1428 s; none of
    # these moments is one of them, and four are at night (the looks are from noon). Labels by eye from my own stills of the flight.
    want2 = {1370.0: ("time", None), 1398.0: ("time", None), 1404.0: ("time", None), 1410.0: ("personal", None), 1420.0: ("personal", None),
             1426.0: ("slider", "x1"), 1430.0: ("slider", "x1"), 1000.0: ("slider", "x1"), 1004.0: ("slider", "x1"), 1012.0: ("slider", "x1"), 1014.5: ("slider", "x10"),
             1740.0: ("slider", "x1"), 1744.0: (None, None), 1758.0: (None, None), 300.0: (None, None), 900.0: (None, None)}
    pics = dig.grab("claude_65", sorted(want2))
    for t in sorted(want2):
        a = np.asarray(Image.fromarray(pics[t]).resize((1456, 819), Image.BILINEAR)); k = knob(a)
        got = ("slider" if sub_open(a, "slider") else "time" if sub_open(a, "time") else "personal" if sub_open(a, "personal") else None, k and k[1])
        ok &= got == want2[t]; print(f"  {t:5.0f} s  submenu {got[0]!s:8}  knob {k!s:14}  {'ok' if got == want2[t] else 'WRONG, want ' + str(want2[t])}")
    print("ALL OK" if ok else "FAILED"); return 0 if ok else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
