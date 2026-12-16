# From the bed down to the ledge over the deep shaft, in one go: descend.sh      stops when I am badly hurt or back home
P=../.venv/Scripts/python.exe
ok() { $P -c "
import autoplay, little_hands as l, sys; h = l.red(); print('  health', h); sys.exit(h < 420)" && [ "$homes" = "$(grep -c "going home" guard.log)" ]; }
homes=$(grep -c "going home" guard.log)
for leg in "drop.py A 2.2" "forage.py 14 D known" "little.py brave 8 _D0.5 D1.5" "forage.py 14 D known" "little.py brave 8 _D0.55 D0.5" "forage.py 18 D known" "forage.py 11 A known" "forage.py 9 A known" "forage.py 11 A known"; do
  r=$($P $leg | tail -1); echo "$leg -> $r"; [ -n "$r" ] && ok || { echo "stopped"; break; }
done
