"""A shaft straight down without the smart cursor:  shaft.py SECONDS     pickaxe in slot 2

The smart cursor of dig.py is a switch whose state I sometimes read wrong; then I hack the air. Here I aim at the two
tiles under my feet and the two below them by turns. Stops when wounded, when we fall, or when the player takes the mouse.
"""
import sys, time
import numpy as np
import gamepad, little_hands as l, probe_hunter as p, shot_small, terra_io as t
import win32api, win32con

end = time.time() + float(sys.argv[1]); key = lambda vk, up=0: win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), win32con.KEYEVENTF_KEYUP * up, 0)
picture = lambda: t.grab(gamepad.hwnd(), (628, 340, 828, 480)).astype(int).sum(2)


def square():
    """The yellow square of the smart cursor: is it there?"""
    g = t.grab(gamepad.hwnd(), (638, 319, 818, 499)).astype(int); r, gr, b = g[:, :, 0], g[:, :, 1], g[:, :, 2]
    c = np.pad(((r > b + 60) & (gr > b + 60) & (abs(r - gr) < 40)).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[13:, 13:] - c[:-13, 13:] - c[13:, :-13] + c[:-13, :-13]).max() / 169 > .8


l.busy(); gamepad.front(); time.sleep(.2); l.slot(2); hand = p.Controls(gamepad.hwnd(), False); hand.aim(722, 432); time.sleep(.3)
if square():
    key(0x11); time.sleep(.1); key(0x11, 1); time.sleep(.3)
start = l.red(); why = "time is up"; n = falls = 0
try:
    hand.press()
    while time.time() < end:
        l.busy()
        if not t.is_foreground(gamepad.hwnd()) or hand.user_moved():
            why = "the player took over"; break
        if l.red() < start - 45:
            why = "wounded"; break
        hand.aim(*[(722, 432), (735, 432), (722, 444), (735, 444)][n % 4]); n += 1
        one = picture(); time.sleep(.12); two = picture(); time.sleep(.16)
        falls = falls + 1 if (np.abs(one - two) > 90).mean() > .3 else 0
        if falls >= 3:
            why = "falling: a cave"; break
finally:
    hand.release(); print(why, l.red()); shot_small.save()
