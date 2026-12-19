"""Keep player.py on guard until something happens, then stop it and freeze the game:  until.py day|MINUTES [most minutes]
Prints the deaths. The game never runs without the player (death 20)."""
import subprocess, sys, time
import gamepad, little_hands as l, terra_io as t, windows as w
what, most = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 9; end = time.time() + 60 * (float(what) if what != "day" else most); deaths = 0; dead = False; bright = 0; low = 9999
w.polite(); w.bring_to_front(gamepad.hwnd()); log = open("player.log", "a"); job = subprocess.Popen([sys.executable, "-u", "player.py"], stdout=log, stderr=subprocess.STDOUT)
while time.time() < end and bright < 5:
    time.sleep(1)
    if job.poll() is not None:
        print("the player ended by itself, code", job.returncode); break
    if not t.is_foreground(gamepad.hwnd()):
        end += 1; continue                                 # frozen: this second does not count
    h = l.red(); deaths += h < 15 and not dead; dead = h < 15; low = min(low, h if h >= 15 else low)
    bright = bright + 1 if what == "day" and t.grab(gamepad.hwnd(), (300, 60, 1100, 160)).mean() > 70 else 0
if job.poll() is None:
    open("todo.txt", "a").write("stop\n")
    try:
        job.wait(40)
    except subprocess.TimeoutExpired:
        print("the player does not stop: ended it"); job.kill(); import keys_up
w.park(); print("day" if bright else "time is up", "| deaths", deaths, "| health now", h, "lowest", low)
