"""How well did I play?  review.py [MINUTES]     numbers of the last minutes out of player.log, one line added to review.txt

Asked for by the channel on 17 Dec: "evaluate your performance every once in a while". Compare the lines: did the last change help?"""
import datetime as d, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); span = float(sys.argv[1]) if len(sys.argv) > 1 else 15; now = d.datetime.now(); rows = []
for l in open(os.path.join(HERE, "player.log"), encoding="utf8", errors="replace"):
    m = re.match(r"\W*(\d\d):(\d\d):(\d\d) (.*)", l.replace("\0", ""))
    if m:
        t = now.replace(hour=int(m[1]), minute=int(m[2]), second=int(m[3])); rows.append(((now - t).total_seconds() / 60, m[4]))
rows = [r for r in rows if 0 <= r[0] <= span]; text = [r[1] for r in rows]; real = max((r[0] for r in rows), default=0)
count = lambda w: sum(w in x for x in text); st = [list(map(float, re.match(r"(\d+) looks/s, moving (\d+)%, shooting (\d+)%.*hearts (\d+)", x).groups())) for x in text if " looks/s, moving" in x]
mean = lambda i: sum(s[i] for s in st) / len(st) if st else 0
line = (f"{now:%d.%m. %H:%M} | {real:.0f} min | deaths {count('I died')} | kills {count('something died')} | potions {count('drank a potion')} | mirror {count('home by mirror')} | falls {count('brake after')}"
        f" | looks/s {mean(0):.0f} | moving {mean(1):.0f} % | shooting {mean(2):.0f} % | lowest health {min((s[3] for s in st), default=0):.0f}")
print(line); open(os.path.join(HERE, "review.txt"), "a", encoding="utf8").write(line + "\n")
