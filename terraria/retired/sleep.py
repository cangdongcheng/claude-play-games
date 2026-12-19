"""Go to town and lie down in the bed, so time runs about five times faster."""
import subprocess, sys, time
import autoplay as a, copilot as c, position, probe_hunter as p

a.home_then_pylon(1136, 415)
time.sleep(1)
a.key(p.SAFE_SLOT)
a.key("W", .5); time.sleep(.5)                            # on the saucer we hang in the air now, else we fall back
one = a.height(); time.sleep(.5)
if one is not None and one > 275 and a.height() == one:
    a.key("R"); time.sleep(.8)                            # off the saucer
a.key(" ", .1); a.key("D", .45); time.sleep(.8)           # out of the dip, beside the bed
print("at", position.read(a.h))
subprocess.run([sys.executable, "talk_to.py", "705", "404"], cwd=c.HERE)      # the half that shows "zzz"
