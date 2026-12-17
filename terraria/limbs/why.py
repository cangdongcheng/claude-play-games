"""why.py SKILL [N]   how often which kind of step fails in the caves"""
import sys, collections
from exam import *
if __name__=="__main__":
    v=land(int(sys.argv[2]) if len(sys.argv)>2 else 24,quiet=True); d=collections.defaultdict(list)
    for q in v:
        for r in q["rows"]:
            if r["skill"]==sys.argv[1] and "how" in r:
                h=r["how"]; h=h[1:] if sys.argv[1].startswith("rope") else h; h=(abs(h[0]),*h[1:]); d[h].append(r["end"])
    for k,w in sorted(d.items(), key=lambda q:-len(q[1]))[:22]: print(k,len(w),f"{sum(x=='done' for x in w)/len(w):.0%}",dict(collections.Counter(x for x in w if x!="done")))
