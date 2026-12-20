"""Clicks inside the open bag (the game stands still then):  bag.py 112,422*2 247,34 r246,34

    x,y      left click     x,y*3    three left clicks     rx,y     right click (open a present, put armour on)
    sx,y     shift click: moves a thing between bag and open chest at once
Firm clicks of 0.16 s: shorter ones get lost while the game, the stream and the film share the computer.
"""
import re, sys, time
import win32api, win32con
import gamepad, probe_hunter as p

gamepad.front(); time.sleep(.2); hand = p.Controls(gamepad.hwnd(), False)
for w in sys.argv[1:]:
    m = re.fullmatch(r"([rs]?)([\d.]+),([\d.]+)(?:\*(\d+))?", w) or sys.exit(f"what is {w}?")
    down, up = (win32con.MOUSEEVENTF_RIGHTDOWN, win32con.MOUSEEVENTF_RIGHTUP) if m[1] == "r" else (
        win32con.MOUSEEVENTF_LEFTDOWN, win32con.MOUSEEVENTF_LEFTUP)
    gamepad._wait_for_sentinel(); hand.aim(float(m[2]), float(m[3])); time.sleep(.3)        # a fight first (limbs/sentinel.py)
    if m[1] == "s":
        win32api.keybd_event(0x10, win32api.MapVirtualKey(0x10, 0), 0, 0); time.sleep(.08)
    for _ in range(int(m[4] or 1)):
        win32api.mouse_event(down, 0, 0); time.sleep(.16); win32api.mouse_event(up, 0, 0); time.sleep(.3)
    if m[1] == "s":
        win32api.keybd_event(0x10, win32api.MapVirtualKey(0x10, 0), win32con.KEYEVENTF_KEYUP, 0); time.sleep(.08)
hand.aim(700, 700); time.sleep(.2)
