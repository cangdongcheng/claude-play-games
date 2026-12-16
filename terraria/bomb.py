"""Throw one bomb and run:  bomb.py THROW_X THROW_Y A|D [seconds to run, 1.7]      bombs in slot 9

The fuse burns 3 s and the blast reaches 4 tiles: throw it close (a long throw bounces back), let go of the hook with a
jump, run to the other side, wait there for the bang and come back to look. Two traps, learned by hand: a bomb rolls
down a slope behind me (never throw uphill and run downhill, that cost 390), and switching the slot too early throws a second thing.
"""
import subprocess, sys, time
import autoplay, little_hands as l

x, y, way = sys.argv[1], sys.argv[2], sys.argv[3]; run = float(sys.argv[4]) if len(sys.argv) > 4 else 1.7; before = l.red()
go = lambda *w: subprocess.run([sys.executable, "little.py", "brave", *w], capture_output=True, text=True).stdout.strip().splitlines()[-1:]
print(*go("9", ".15", f"@{x},{y}:.08", ".15", "_0.2", f"{way}{run}", "8"))
time.sleep(max(0, 3.6 - run)); after = l.red()
print(f"bang, hearts {before} -> {after}" + ("" if after > before - 60 else "  TOO CLOSE"))
