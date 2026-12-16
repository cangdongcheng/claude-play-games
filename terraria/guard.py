"""The bodyguard: runs all the time and keeps little Claude alive while Claude thinks.  guard.py [taxi]

Low health: drink a potion (H), also while another script has the hands.
With "taxi" as a word: very low and no potion may be drunk yet: drink the recall potion in slot 6. Only once there is a
bed or a hut where it lands: without one it threw me back among the zombies twice.
Hurt while no script has the hands: take the shurikens in slot 3 and throw them at whatever moves near us until 3 s pass without a wound.
Does nothing when the game is not in front or the bag is open. Prints one line for every deed.
"""
import sys, time
import win32api, win32con
import autoplay as a, copilot as c, probe_hunter as p, terra_io as t
from little_hands import foe_side, is_busy, red, slot

UP = win32con.KEYEVENTF_KEYUP
end = float("inf"); taxi = "taxi" in sys.argv
view = c.View(a.h); seen = []; drink = wound = home = 0; safe = 999


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def tap(vk, seconds):
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0, 0); time.sleep(seconds)
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), UP, 0)


def fence():
    """Swing to the side where something moves, with a little hop now and then."""
    global wound
    hand = p.Controls(a.h, False); side = 1; health = red(); begin = time.time(); turn = 0
    say(f"wounded at {health}: fencing"); slot(3); hand.press()
    try:
        while time.time() < max(wound + 3, begin + 2) and time.time() < begin + 25:
            if not t.is_foreground(a.h) or is_busy() or hand.user_moved():
                return
            side = foe_side() or -side; hand.aim(728 + 45 * side, 398); time.sleep(.34); turn += 1
            now = red()
            if now < health - 25:
                wound = time.time()
            health = now; sip(now)
            if turn % 5 == 4:
                tap(0x20, .15)
    finally:
        hand.release(); say(f"the fight is over at {red()}")


def flee(health):
    """Home by recall potion; the swing is let go first, because the potion takes a second to drink."""
    global home, safe
    say(f"going home at {health}"); home = time.time() + 20
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); slot(6)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.25)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(1.2)
    safe = red()  # at home: the next potion only once wounded again there, not just for being weak


def sip(health):
    global drink, safe
    if health > 300:
        safe = 999
    if taxi and 15 < health < min(210, safe - 25) and time.time() < drink - 2 and time.time() > home:
        flee(health)
    if 15 < health < 300 and time.time() > drink:
        tap(0x48, .12); drink = time.time() + 61; say(f"drank a potion at {health}")


say("on duty")
while time.time() < end:
    time.sleep(.1)
    if not t.is_foreground(a.h):
        seen = []; continue
    health = red(); seen = (seen + [health])[-8:]
    if health < 15 or view.inventory_open():
        seen = []; continue
    sip(health)
    if health < max(seen) - 25 and not is_busy():
        wound = time.time(); fence(); seen = []
say("off duty")
