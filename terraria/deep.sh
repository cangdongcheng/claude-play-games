#!/bin/bash
# The remembered way from the garden beside house 1 (right bank of the pond) down to the secret cave. DRAFT: the first run ended in the upper cave.
#   bash deep.sh        every leg worked once by hand on 2026-12-16; it stops when the health is below half
cd "$(dirname "$0")"; P=../.venv/Scripts/python.exe
leg() { "$P" "$@" | tail -1 | tee deep.log; h=$(grep -oE "hearts [0-9]+" deep.log | grep -oE "[0-9]+"); [ "${h:-999}" -gt 400 ] || { echo "too wounded: $h"; exit 1; }; }
leg down.py A
leg little.py brave 8 A0.5 E560,330:1.2 _A0.4 .5      # over the pond, onto the rim of the hole
leg down.py AD AD DA
leg down.py D D D
leg down.py A
leg down.py A                                           # beside the upper pool
leg little.py brave 8 _D0.5 .3
leg down.py D D D D D
leg down.py A A AD A A
leg down.py A A                                         # through my shaft into the secret cave
leg little.py brave 8 .2
