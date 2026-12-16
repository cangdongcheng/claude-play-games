#!/bin/bash
# todepth.sh LEFT SECONDS    dig down until the lowest heart on the compass is only LEFT tiles below me (short bites near the end)
P=../.venv/Scripts/python.exe; end=$((SECONDS+$2))
while [ $((end-SECONDS)) -gt 4 ]; do
  d=$($P -c "
import compass, time
best = []
for _ in range(8):                                     # while I fall between two pixels a heart can flicker
    best = max(best, compass.hearts(), key=len); time.sleep(.12)
print(int(max(y for x, y in best)) if best else '')")
  n=$(( (d-$1)*3/2 )); [ $((d-$1)) -le 0 ] && { echo "there: $d"; break; }; [ $n -gt 40 ] && n=40; [ $n -lt 5 ] && n=5
  r=$($P dig.py down $n | tail -1); echo "$(date +%T) $d $r"
  case "$r" in *falling*|*player*) break;; *wounded*) sleep 4;; esac
done
$P compass.py
