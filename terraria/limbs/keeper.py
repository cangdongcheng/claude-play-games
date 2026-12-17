"""The keeper: a small program of its own that lets go of every key when the body goes silent.

The body sends it one byte per decision. No byte for SILENT seconds (a skill hangs, a thought is too long) or the body is killed (its pipe
closes): all keys and the mouse button go up. Until 17 December a killed player left A pressed, and the next one ran into a shaft (death 19).
    Keeper().beat()      from the body, after every decision        keeper.py            the program itself
    keeper.py test       proof without touching a key: a list on paper plays the keyboard
"""
import os, subprocess, sys, threading, time

SILENT = .5
KEYS = (0x41, 0x44, 0x53, 0x57, 0x20, 0x45, 0x48)                   # A D S W jump hook potion


def let_go(paper=None):
    if paper:
        with open(paper, "a") as f:
            f.write(f"{time.time():.3f} all up\n")
        return
    import win32api
    for vk in KEYS:
        win32api.keybd_event(vk, win32api.MapVirtualKey(vk, 0), 2, 0)
    win32api.mouse_event(4, 0, 0)


class Keeper:
    def __init__(self, paper=None):
        self.p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "guard"] + ([paper] if paper else []), stdin=subprocess.PIPE, creationflags=0x08000000)

    def beat(self):
        try:
            self.p.stdin.write(b"."); self.p.stdin.flush(); return True
        except OSError:
            return False                                                # the keeper is gone: the body must not go on without it

    def bye(self):
        try:
            self.p.stdin.write(b"x"); self.p.stdin.close(); self.p.wait(3)
        except (OSError, subprocess.TimeoutExpired):
            pass


def guard(paper):
    last = [time.time()]; over = threading.Event()

    def listen():
        while True:
            c = os.read(0, 1)
            if c in (b"", b"x"):
                over.set(); return
            last[0] = time.time()
    threading.Thread(target=listen, daemon=True).start(); up = True
    while not over.wait(.05):
        if time.time() - last[0] > SILENT:
            if not up:
                let_go(paper); up = True
        else:
            up = False
    let_go(paper)


def test():
    import tempfile
    paper = os.path.join(tempfile.mkdtemp(), "paper.txt"); lines = lambda: open(paper).read().splitlines() if os.path.exists(paper) else []
    k = Keeper(paper); time.sleep(.5)
    for _ in range(40):
        k.beat(); time.sleep(.04)
    print("ok" if not lines() else "BAD", "while I beat, it keeps still"); t = time.time(); time.sleep(1)
    d = float(lines()[0].split()[0]) - t if lines() else 9; print("ok" if d < .65 and len(lines()) == 1 else "BAD", f"the body hangs: all up after {d:.2f} s, once"); k.beat(); time.sleep(.1); k.bye(); n = len(lines()); print("ok" if n == 2 else "BAD", "a good end: all up", n)
    body = subprocess.Popen([sys.executable, "-c", f"import sys,time; sys.path.insert(0,{os.path.dirname(os.path.abspath(__file__))!r}); from keeper import Keeper; k=Keeper({paper!r}); print('go',flush=True)\nwhile True: k.beat(); time.sleep(.04)"], stdout=subprocess.PIPE)
    body.stdout.readline(); time.sleep(1); n = len(lines()); t = time.time(); body.kill(); time.sleep(1); d = float(lines()[-1].split()[0]) - t if len(lines()) > n else 9
    print("ok" if d < .65 else "BAD", f"the body is killed: all up after {d:.2f} s")


if __name__ == "__main__":
    test() if sys.argv[1:2] == ["test"] else guard(sys.argv[2] if len(sys.argv) > 2 else None) if sys.argv[1:2] == ["guard"] else print(__doc__)
