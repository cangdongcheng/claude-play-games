"""Is my control getting better?  score.py [minutes]     reads hands.log: idle hands, hearts lost, skills used

One number per idea: a change of the control stays only if these get better.
"""
import os, sys, time
from collections import Counter
since = time.time() - 60 * (float(sys.argv[1]) if len(sys.argv) > 1 else 10)
rows = [l.split(" ", 4) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hands.log"), encoding="utf8")]
rows = [(float(b), float(e), int(h0), int(h1), w.strip()) for b, e, h0, h1, w in rows if float(b) > since]
if not rows:
    raise SystemExit("nothing yet")
span = max(r[1] for r in rows) - rows[0][0]; work = sum(e - b for b, e, *_ in rows)
lost = sum(max(0, h0 - h1) for _, _, h0, h1, _ in rows) / 6.8
gaps = sorted((b[0] - a[1] for a, b in zip(rows, rows[1:])), reverse=True)
print(f"{span / 60:.1f} min: hands idle {100 - 100 * work / span:.0f} %, longest pauses {[round(g) for g in gaps[:4]]} s, "
      f"health lost {lost / (span / 60):.0f} per min, {len(rows)} moves")
print(Counter(os.path.basename(r[4].split()[0]) for r in rows).most_common())
