"""Strafe above the Martians with the Zenith; retreat upward when hurt."""
import math, sys, time
import win32api, win32con
import terra_io as t
import probe_hunter as p

h = t.find_terraria()
c = p.Controls(h, False)
held = {}

def setkey(ch, on):
    if held.get(ch, False) == on or (on and not t.is_foreground(h)): return
    vk = ord(ch)
    win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 0 if on else win32con.KEYEVENTF_KEYUP, 0)
    held[ch] = on

def freeall():
    c.release()
    for k in "WASD": setkey(k, False)

def hold(ch, s):
    setkey(ch, True); time.sleep(s); setkey(ch, False)

def hearts():
    return sum(p.heart_full(h, i) for i in range(20))

def main(secs):
    t0 = time.time(); last_sel = last_heal = -99.0; n = 0; min_h = 20
    c.aim(728, 500); c.select_weapon(); last_sel = t0
    while time.time() - t0 < secs:
        n += 1; now = time.time()
        if win32api.GetAsyncKeyState(p.VK_F8) & 0x8000: return "F8"
        if not t.is_foreground(h): return "lost focus"
        if c.user_moved():
            p.log("cursor", win32api.GetCursorPos(), "expected", c.pos)
            freeall(); hold("W", 1.5)          # leave the player somewhere safe
            return "user moved the mouse"
        if n % 5 == 0:
            hp = hearts(); min_h = min(min_h, hp)
            if hp < 14 and now - last_heal > 15:
                c.release(); c.key("H"); last_heal = now
            if hp < 9:
                freeall(); p.log("retreating at hearts", hp); hold("W", 1.6)
                t1 = time.time()
                while time.time() - t1 < 45 and hearts() < 17:
                    if win32api.GetAsyncKeyState(p.VK_F8) & 0x8000: return "F8 while healing"
                    if not t.is_foreground(h): return "lost focus while healing"
                    if c.user_moved(): return "user moved the mouse while healing"
                    if time.time() - last_heal > 15: c.key("H"); last_heal = time.time()
                    time.sleep(0.5)
                hp = hearts(); p.log("healed to hearts", hp)
                if hp < 14: return "health not recovering"
                hold("S", 1.5)
                continue
        if not p.weapon_selected(h):
            c.release()
            if now - last_sel > 0.6: c.select_weapon(); last_sel = now
            continue
        left = int(now / 1.1) % 2 == 0
        setkey("A", left); setkey("D", not left)
        a = now * 3.0                          # sweep mostly below the player
        c.aim(728 + 400 * math.cos(a), 470 + 170 * math.sin(a * 1.7))
        c.press(); time.sleep(0.02)
    freeall(); hold("W", 1.0)
    return "time limit (min hearts %d)" % min_h

try:
    r = main(float(sys.argv[1]))
finally:
    freeall()
p.log("FIGHT STOP:", r, "| hearts", hearts())
p.snapshot(h, "fight.png")
