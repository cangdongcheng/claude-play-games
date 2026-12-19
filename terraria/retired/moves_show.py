"""Print the last filmed fight's path: moves_show.py [every N rows]"""
import csv, glob, os, sys
f = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "log", "empress_*")))[-1]
print(f)
for x in list(csv.reader(open(os.path.join(f, "moves.csv"))))[1::int(sys.argv[1]) if len(sys.argv) > 1 else 14]:
    print(*x)
