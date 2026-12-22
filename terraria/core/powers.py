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


def _film(t, film="claude_59"):
    import dig
    from PIL import Image
    return np.asarray(Image.fromarray(dig.grab(film, [t])[t]).resize((1456, 819), Image.BILINEAR))

def learn():
    a, b = _grey(_film(109.0)), _grey(_film(125.0)); C, S = P["left_column"], P["personal_submenu"]
    np.savez(TPL, research=_cut(a, C["research"]), weather=_cut(a, C["weather"]), difficulty=_cut(a, C["difficulty"]),
             placement_range=_cut(a, S["placement_range"]), god_on=_cut(a, S["god_mode"]), god_off=_cut(b, S["god_mode"]))
    print("learned 6 looks from claude_59 at 109 s and 125 s ->", TPL)


def grab():
    import gamepad, terra_io
    return terra_io.grab(gamepad.hwnd(), (0, 0, 1456, 819))

def click(*args, why=None):
    a = ([f"dark:{why}"] if why else []) + [("%d,%d" % tuple(x)) if isinstance(x, (list, tuple)) else x for x in args]
    r = subprocess.run([sys.executable, "-X", "utf8", "menu_click.py"] + a, cwd=LIMBS, capture_output=True, text=True)
    if r.returncode: print("menu_click failed:", (r.stderr or r.stdout).strip()[-300:]); sys.exit(1)

def open_menu(why):
    if menu_open(grab()): print("menu:     already open"); return
    click("key:ToggleCreativeMenu", why=why); time.sleep(.3)
    if not menu_open(grab()): print("menu:     NOT open after the key: stopped, nothing else clicked"); sys.exit(1)
    print("menu:     opened")

def close_menu(why):
    click("key:ToggleCreativeMenu", why=why); time.sleep(.3); print("menu:     " + ("STILL OPEN" if menu_open(grab()) else "closed"))


def main(argv):
    cmd = argv[0] if argv else "state"; why = " ".join(argv[2:]) or None
    if cmd == "test": return test()
    if cmd == "learn": learn(); return 0
    if cmd == "state":
        pic = grab(); print(f"menu open: {menu_open(pic)}; god mode: {god_on(pic)} (None = the personal submenu is not open)"); return 0
    if cmd == "god" and argv[1] in ("on", "off"):
        want = argv[1] == "on"; open_menu(why); click(P["left_column"]["personal"], why=why); time.sleep(.3); s = god_on(grab())
        if s is None: print("god mode: the face is not readable (submenu not open?): nothing clicked"); close_menu(why); return 1
        print(f"god mode: read {'ON' if s else 'OFF'}")
        if s != want:
            click(P["personal_submenu"]["god_mode"], why=why); time.sleep(.3); s = god_on(grab()); print(f"god mode: clicked; now read {'ON' if s else 'OFF' if s is False else 'UNREADABLE'}")
        close_menu(why); print(f"god mode: {'ON' if s else 'OFF'}" + ("" if s == want else "  NOT AS WANTED")); return 0 if s == want else 1
    if cmd == "time" and argv[1] in ("dawn", "noon", "dusk", "midnight"):
        open_menu(why); click(P["left_column"]["time"], P["time_submenu"][argv[1]], why=why); time.sleep(.3); close_menu(why)
        print(f"time:     clicked {argv[1]} (no toggle; check the sky in the next look)"); return 0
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
    print("ALL OK" if ok else "FAILED"); return 0 if ok else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
