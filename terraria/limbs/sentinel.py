"""sentinel.py MINUTES    watches while I act by hand (crafting, placing, clicking menus), and fights when an enemy comes.

The player, 20 Dec: "Did you see the slime coming? Why didn't it trigger the fighter?" Nothing watched while my one-off click scripts
ran; the fighter lived only inside a skill. Now: about 15 looks a second with day.py's eyes (danger.py). On evidence of an enemy
(it comes at me within 6 tiles, shows a health bar within 6 tiles, or I was just hit) it writes sentinel.flag and runs
`day.py fight` until 2 s are calm. While the flag is there every other script's keys and clicks wait (gamepad.py), so my hand steps
pause instead of clicking into a fight.

It sleeps while the game is not in front (frozen) and while another program has the hands (the body, play.py: it has its own reflexes).
Stop it early: touch sentinel.stop. Never presses Escape."""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP]
import gamepad, player as pl, terra_io as t, little_hands
import danger, day

FLAG, STOP = os.path.join(UP, "sentinel.flag"), os.path.join(HERE, "sentinel.stop")
TILE = pl.TILE; ME = pl.ME


def threat(dz, now):
    """The nearest enemy by evidence, or None. dz.foes: [(tiles, x, y, track)], nearest first (day.Sense)."""
    if dz.hit_now:
        return "hit"
    for d, x, y, q in dz.foes:
        if d > 6: break
        vx = getattr(q, "vx", 0)
        if getattr(q, "bar", 0) or (ME[0] - x) * vx > 0 and abs(vx) > 20 or type(q).__name__ in ("Mark", "Ghost"):
            return f"{type(q).__name__} at {d:.1f} tiles"
    return None


def main(minutes):
    if os.path.exists(STOP): os.remove(STOP)
    s, dz = pl.Screen(), danger.Danger(); t.grab = s.crop; end = time.time() + 60 * minutes; fights = 0
    day.say(f"sentinel: watching for {minutes:g} min")
    while time.time() < end and not os.path.exists(STOP):
        if not t.is_foreground(gamepad.hwnd()) or little_hands.is_busy() and little_hands.holder() != os.getpid():
            time.sleep(.3); continue
        s.look(); dz.look(s); why = threat(dz, s.time)
        if why:
            fights += 1; day.say(f"sentinel: {why}: I fight"); open(FLAG, "w").write(str(os.getpid()))
            try:
                subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "day.py"), "fight", "6"], env={**os.environ, "SENTINEL_CHILD": "1"}, timeout=40)
            finally:
                if os.path.exists(FLAG): os.remove(FLAG)
            s, dz = pl.Screen(), danger.Danger(); t.grab = s.crop                    # fresh eyes: the fight moved me
        time.sleep(.03)
    day.say(f"sentinel: done, {fights} fights")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 10)
