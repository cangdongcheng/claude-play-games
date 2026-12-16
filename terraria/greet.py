"""Right-click points until a conversation opens.   greet.py X,Y [X,Y ...]"""
import sys, time
import win32api, win32con
import autoplay as a, empress as e


def talking():
    """The compass text is hidden while somebody talks (blue sky fools a test for the blue box)."""
    f.x = None
    for _ in range(4):
        f.look()
        if f.x is not None:
            return False
        time.sleep(.05)
    return True


a.front(); a.key('8'); time.sleep(.2)
f = e.Flyer()
for spot in sys.argv[1:]:
    f.hand.aim(*map(float, spot.split(","))); time.sleep(.25)
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0); time.sleep(.15)
    win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTUP, 0, 0); time.sleep(.4)
    if talking():
        print("talking at", spot); break
else:
    print("nobody answered")
