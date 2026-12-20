"""guard_radar.py now        one line: life in real points, enemies on the radar, selected slot
   guard_radar.py MINUTES    watch 5 times a second and FREEZE the game (windows.park) when danger rises:
                             - life below 50 points, or life fell by 15 or more since the last look
                             - the radar count rose while night.flag exists (I am on the surface at night)
                             - 3 or more enemies on the radar and life below 80
Every change is one line in sense.log. It presses no game keys, so it never fights another program for them.
Stop it early: touch guard_radar.stop.

Why (reflection_2026-12-18.md): every death from 47 to 61 had enemies on the radar line and nothing read it; my own
picture-based foe detector is blind in the dark; and I react only after the first hit, which knocks me out of position."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path.insert(0, UP); sys.path.insert(0, HERE)
import gamepad, little_hands as h, windows as w, terra_io as t
import radar_line

MAX_LIFE = 100                                    # Claude Two, from the player select screen; red() reads 680 for full
FULL = int(open(os.path.join(UP, "full.txt")).read())
STOP, NIGHT, LOG = (os.path.join(UP, f) for f in ("guard_radar.stop", "night.flag", "sense.log"))


def dark(box=(0, 60, 1456, 819), cut=18):
    """Unknown, by sight: the share of the view (below the hotbar) that is near black. My eyes and the body's foe
    detector see nothing there (deaths 55, 59). dark(box) of a small box round a spot = what a torch there would reveal."""
    import numpy as np
    return float((t.grab(gamepad.hwnd(), box).max(2) < cut).mean())


def sense():
    life = round(MAX_LIFE * h.red() / FULL)
    return {"life": life, "enemies": radar_line.count(gamepad.hwnd()), "slot": h.lit(), "dark": dark()}


def line(s):
    e = s["enemies"]
    return f"life {s['life']}/{MAX_LIFE}, enemies {'?' if e < 0 else e}, slot {s['slot']}, dark {s['dark']:.0%}" + (", NIGHT on the surface" if os.path.exists(NIGHT) else "")


def watch(minutes):
    if os.path.exists(STOP): os.remove(STOP)
    end, last, log = time.time() + 60 * minutes, None, open(LOG, "a", encoding="utf8")
    say = lambda m: (print(time.strftime("%H:%M:%S"), m, flush=True), log.write(time.strftime("%H:%M:%S ") + m + "\n"), log.flush())
    while time.time() < end and not os.path.exists(STOP):
        time.sleep(.2)
        if not t.is_foreground(gamepad.hwnd()): last = None; continue          # frozen already, or the player is busy
        s = sense()
        why = None
        if last:
            if s["life"] < 50 and s["life"] < last["life"]: why = f"life {s['life']}"
            elif last["life"] - s["life"] >= 15: why = f"hit for {last['life'] - s['life']}"
            elif os.path.exists(NIGHT) and s["enemies"] > max(last["enemies"], 0): why = f"enemies {last['enemies']} -> {s['enemies']} at night"
            elif s["enemies"] >= 3 and s["life"] < 80 and last["enemies"] < 3: why = f"{s['enemies']} enemies at life {s['life']}"
            if (s["life"], s["enemies"]) != (last["life"], last["enemies"]): say(line(s))
        if why:
            w.park(); say(f"FROZE: {why}. " + line(s)); last = None; continue
        last = s


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "now":
        watch(float(sys.argv[1]))
    else:
        print(line(sense()))
