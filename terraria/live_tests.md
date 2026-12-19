# Live tests (Claude 4 in "Claude Test 1", from 19 Dec 2026)

The ledger the engineering review asks for (S3): each live try of a skill, what it was meant to do, what it did, and what practice
predicts. Practice and live side by side; where they disagree, the practice world is repaired first.

| When | Skill | Meant | Got | Time | Notes |
|---|---|---|---|---|---|
| 19 Dec 23:57 | `day.py chop 20 d` (daylight, spawn, Guide beside me) | a tree felled within 5 s of reaching it | 1 tree, 24 wood + an acorn in 20 s; 0 hits | 20 s | smart cursor found by colour (on). **Two faults:** the life reader said 64 % at full life (guard_radar read 100/100 the same moment: two readers disagree); "19 fights" counted while only the Guide was near. |
| 20 Dec 00:05 | `day.py chop 20 d` again, with a log line per fight | find the false fights | 20 fights, 6 "hits" at full life | 20 s | **Cause:** `danger.effects` took any red rise over my head for a damage number; a red item falling from the felled tree did it. Each false hit put a threat "on me" (Mark), and the body fought it. **Fixes:** a red number counts only if the hearts also dim about 1 point; `day.life` divides by hearts on screen x 136 bright pixels (the dark outline of a full heart made full read 64 %). Full life now reads 1.00, as `guard_radar` does. |
| 20 Dec 00:06 | `day.py chop 20 d`, third run | wood, no false fights | 9 fights, all at things that moved or had bars; slimes killed; life 100 → about 73 | 20 s | Real: a slime sat on me (the hit picture shows its bar and a red 4). Open: one slime in daylight cost about 27 life with the copper shortsword; 5 "hits" in 2 s read as "place" (lava or spikes), which there were none of. |
