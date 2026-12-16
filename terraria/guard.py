"""The bodyguard: runs all the time and keeps little Claude alive while Claude thinks.  guard.py [taxi]

Low health: drink a potion (H), also while another script has the hands.
With "taxi" as a word: very low and no potion may be drunk yet: use the magic mirror in slot 7. Only once there is a
bed or a hut where it lands: without one it threw me back among the zombies twice.
Hurt while no script has the hands: let turret.py fight for 5 s. Badly hurt while one has them (building, digging):
snatch the hands from it first. Emergency beats everything; I once hammered on at a roof until I was dead.
Three air bubbles left: home by mirror at once, whoever has the hands.
Does nothing when the game is not in front or the bag is open. Prints one line for every deed.
"""
import os, subprocess, sys, time
import win32api, win32con
import autoplay as a, copilot as c, probe_hunter as p, terra_io as t
from little_hands import Lungs, air, is_busy, job, red, slot, snatch

UP = win32con.KEYEVENTF_KEYUP
end = float("inf"); taxi = "taxi" in sys.argv
view = c.View(a.h); seen = []; drink = wound = home = 0; safe = 999


def say(text):
    print(time.strftime("%H:%M:%S"), text, flush=True)


def tap(vk, seconds):
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0, 0); time.sleep(seconds)
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), UP, 0)


def fence():
    """Let the turret fight: it looks where the foe is. (My own blind swings shot 90 arrows into the sky.)"""
    say(f"wounded at {red()}: turret")
    fight = subprocess.Popen([sys.executable, "turret.py", "5"], cwd=os.path.dirname(os.path.abspath(__file__)))
    while fight.poll() is None:                            # the potions stay my job
        sip(red()); time.sleep(.1)
        if lungs.left(air()) <= 3:
            fight.terminate(); break
    say(f"the fight is over at {red()}")


def flee(health):
    """Home by magic mirror (slot 7; it takes 1.5 s). First it takes the hands away from whatever I am doing: death 15 was
    my own hook script, which went on and changed the slot under the mirror. Then it looks whether the world changed."""
    global home, safe
    if is_busy():
        snatch(); time.sleep(.05)
    before = t.grab(a.h, (300, 100, 1200, 800))[::20, ::20].astype(int)
    say(f"going home at {health}"); home = time.time() + 20
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); slot(7)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTDOWN, 0, 0); time.sleep(.3)
    win32api.mouse_event(win32con.MOUSEEVENTF_LEFTUP, 0, 0); time.sleep(1.6)
    if abs(t.grab(a.h, (300, 100, 1200, 800))[::20, ::20].astype(int) - before).mean() < 25:
        say("the mirror did not work: again"); home = 0
    safe = red()  # at home: the next potion only once wounded again there, not just for being weak


def sip(health):
    global drink, safe
    if health > 470:
        safe = 999
    if taxi and 15 < health < min(330, safe - 25) and time.time() < drink - 2 and time.time() > home:
        flee(health)
    if 15 < health < 470 and time.time() > drink:
        tap(0x48, .12); drink = time.time() + 61; say(f"drank a potion at {health}")


lungs = Lungs()
say("on duty")
while time.time() < end:
    time.sleep(.1)
    if not t.is_foreground(a.h):
        seen = []; continue
    health = red(); seen = (seen + [health])[-8:]
    if health < 15 or view.inventory_open():
        seen = []; continue
    sip(health); breath = lungs.left(air())
    if taxi and breath <= 3 and time.time() > home:          # deaths 12 and 13
        say(f"{breath:.0f} bubbles left"); snatch(); flee(health); seen = []; lungs = Lungs(); continue
    lost = max(seen) - health; work = job()
    if lost > 55 and work and work in ("build.py", "dig.py", "pillar.py", "drop.py") and air() is None:   # the others are my own quick moves
        snatch(); say(f"emergency: took the hands from {work}"); fence(); seen = []
    elif lost > 25 and not work and air() is None:
        fence(); seen = []
say("off duty")
