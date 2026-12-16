# One leg after the other until I am hurt, taken home or did not get on:  leg.sh "forage.py 14 D known" "little.py ..."
P=../.venv/Scripts/python.exe; homes=$(grep -c "going home" guard.log)
for leg in "$@"; do
  r=$($P $leg | tail -1); h=$($P -c "import autoplay, little_hands as l; print(l.red())"); echo "$leg -> $r [$h]"
  if [ -z "$r" ] || [ "$h" -lt 420 ] || [ "$homes" != "$(grep -c "going home" guard.log)" ] || [[ "$r" == *" 0 tiles down, +0 side"* ]]; then echo "stopped: look"; exit 1; fi
done
