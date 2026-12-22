"""core/water_sense_test.py   The water senses' marks on the labelled store (water_cases.json; replay_water.py build first).
Offline. Prints both splits; fails (exit 1) only on the TUNED split's marks, held out is reported, never tuned on:
    B  minimap water edge within 1 tile in 8 of 10, never more than 2 too far
    C  water.in_water: waist or deeper found 9 of 10, dry moments read wet at most 1 in 40
    cost: water.in_water under 5 ms on the store's pictures (measured at build time is not stored; timed here on the looks)"""
import os, sys, time, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import replay_water as RW, water, minimap


def main():
    bad = []
    b = RW.edge(say=lambda *x: print(*x) if len(x) == 1 else None)
    for k, q in b.items():
        ok = q["near"] >= .8 * q["n"] and q["far"] == 0
        print(f"B {k}: {'PASS' if ok else 'FAIL'}"); bad += [] if ok or k != "tuned" else ["B"]
    c = RW.wet(say=lambda *x: print(*x) if len(x) == 1 else None)
    for k, q in c.items():
        ok = q["hit"] >= .9 * q["pos"] and q["false"] <= max(1, q["neg"] / 40)
        print(f"C {k}: {'PASS' if ok else 'FAIL'}"); bad += [] if ok or k != "tuned" else ["C"]
    ms = []
    for p in sorted(glob.glob(os.path.join(HERE, "runs", "20261222_1[12]*_look.png")))[:20]:
        a = np.asarray(Image.open(p).convert("RGB")); minimap.locate(a)
        t = time.perf_counter(); water.in_water(a); ms.append((time.perf_counter() - t) * 1000)
    print(f"cost: in_water median {np.median(ms):.1f} ms, max {max(ms):.1f} ms on {len(ms)} looks at 1920x1080")
    if max(ms) > 5: bad.append("cost")
    print("water senses:", "tuned marks met" if not bad else f"FAILED {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
