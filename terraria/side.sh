#!/bin/bash
# side.sh A|D COLUMNS    tunnel sideways by exact aim, three tiles high, a step after every column
P=../.venv/Scripts/python.exe; s=12; [ "$1" = A ] && s=-12
x1=$((728+s*3/2)); x2=$((x1+s)); c=""
for i in 1 2; do c="$c @$x1,395:.45 @$x1,407:.45 @$x1,419:.45 @$x2,395:.45 @$x2,407:.45 @$x2,419:.45 ${1}0.4 .1"; done
for n in $(seq 1 $(( ($2+3)/4 ))); do $P little.py brave 2 $c | tail -1; done
