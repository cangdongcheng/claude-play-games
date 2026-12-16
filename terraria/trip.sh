# A known way as one move: trip.sh "D 54" "D 54" ...   runs go.py legs; stops at the first leg that ends in a surprise
P=../.venv/Scripts/python.exe
for leg in "$@"; do
  for try in 1 2 3; do
    r=$($P go.py $leg | tail -1); echo "$leg -> $r"
    case "$r" in there*) break;; wounded*|falling*|*wall*) case "$r" in wounded*) $P turret.py 5 >/dev/null;; *wall*) $P little.py brave _${leg%% *}0.8 .2 >/dev/null;; esac;  set -- $leg; d=$(echo "$r" | sed 's/.*: \(-\?[0-9]*\) sideways.*/\1/'); n=$(( $2 - ${d#-} )); [ $n -lt 7 ] && break; leg="$1 $n";; *) exit 1;; esac
  done
done
