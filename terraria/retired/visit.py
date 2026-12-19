"""Go to the merchant in town and open his shop: pylon, hop onto the shelf, right-click until it opens."""
import subprocess, sys, time
import win32api
import autoplay as a, copilot as c, position

was = win32api.GetCursorPos(); time.sleep(4)
if win32api.GetCursorPos() != was:
    sys.exit("somebody is using the mouse")
a.home_then_pylon(1136, 415)
a.key("R"); time.sleep(.5); a.key(" ", .3); time.sleep(1)
print("at", position.read(a.h))
for y in (350, 358, 345, 354, 362):
    subprocess.run([sys.executable, "talk_to.py", "671", str(y)], cwd=c.HERE)
    if subprocess.run([sys.executable, "inventory.py", "sell"], cwd=c.HERE, capture_output=True).returncode == 0:
        print("shop open"); break
    time.sleep(1)
else:
    sys.exit("could not open the shop")
