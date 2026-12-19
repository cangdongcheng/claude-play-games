"""Climb straight up on blocks placed under the own feet: pillar.py SLOT TILES

Short jumps with the button held at the feet, like a person does it. Stand still on firm ground first.
Stops when the player takes the mouse, when the game loses focus or when a heart is lost. Ends with now.png.
"""
import sys, time
import win32api, win32con
import gamepad, little_hands as l, probe_hunter as p, shot_small, terra_io as t

UP = win32con.KEYEVENTF_KEYUP


def jump(down):
    win32api.keybd_event(0x20, win32api.MapVirtualKey(0x20, 0), 0 if down else UP, 0)


l.busy(); gamepad.front(); time.sleep(.2); l.slot(int(sys.argv[1]))
hand = p.Controls(gamepad.hwnd(), False); start = l.red(); why = "done"
try:
    hand.aim(728, 437); hand.press()
    for _ in range(int(sys.argv[2])):
        if not t.is_foreground(gamepad.hwnd()) or hand.user_moved():
            why = "the player took over"; break
        if l.red() < start - 100:
            why = "wounded"; break
        jump(True); time.sleep(.22); jump(False); time.sleep(.45)
finally:
    jump(False); hand.release(); time.sleep(.2); print(why, l.red()); shot_small.save()
