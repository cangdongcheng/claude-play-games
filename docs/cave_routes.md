# Water and cave routes

In [the ocean demonstration](../terraria/knowledge/ocean_demo_player13.json), the player crossed a shallow lake roughly 34 tiles wide. The player_13 key log around 462 to 475 seconds shows sustained right movement with short jumps. In [the first Eye run](player_eye_run_2026-12-19.md), the player took a nearby cave and preferred side passages before costly drops. The [second run](player_eye_run_2026-12-21.md) also used a hillside entrance.

The rehearsal pilot now checks for a visible downhill route once near the surface. A slope is a clue, not proof of a cave. When water blocks descent, it checks for a dry side route. It keeps a crystal target if it has one.

At a lake it can move closer on level ground to see the far bank. The existing width and breath limits still apply. When underwater it keeps the escape direction while it makes horizontal progress. If blocked, it tries to dig upwards, then turns if that fails. After climbing, the pilot keeps a previously chosen downhill direction. Otherwise it follows the climb away from the pool. This is a recovery rule, not a recorded player action.

## Method

Each terrain window has the same surface start, initial direction and 30 simulated minutes as in the [original runs](cave_survey.md). The comparison uses those saved original scores, with both survey memory and routing off. The new runs use routing alone. The [new records](cave_routes.jsonl) include the commands selected by the route rules. A command alone does not show whether it succeeded.

The evaluator counts distinct lit tiles in existing underground openings within each run. The run stops on pickup. These are development cases from two worlds, with no underground enemies. Results do not establish live performance.

From terraria/core with the project interpreter and local terrain data, run each command separately. Each uses one logical CPU.

    python cave_benchmark.py --baseline 0 1 2 3 4 5 6 7 9 11 12 13 14 15 17 19
    python cave_benchmark.py 0 1 2 3 4 5 6 7 9 11 12 13 14 15 17 19
    python -m unittest cave_route_test cave_search_test cave_survey_test
    python travel_test.py

## Results

The ten runs that never chose a downhill approach use the uphill recovery test. The six that chose a slope were rerun with the rule that preserves that direction. The rule has no effect until the pilot chooses a slope. All 16 starts were used for development.

| Map | Original tiles | New tiles | Original deaths | New deaths | Original pickups | New pickups |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 1568 | 677 | 1 | 0 | 0 | 0 |
| 1 | 2992 | 2992 | 1 | 2 | 0 | 0 |
| 2 | 1866 | 1358 | 0 | 0 | 0 | 0 |
| 3 | 2588 | 2753 | 2 | 1 | 0 | 0 |
| 4 | 347 | 1796 | 0 | 0 | 0 | 0 |
| 5 | 1247 | 1590 | 1 | 0 | 1 | 1 |
| 6 | 1918 | 1918 | 0 | 0 | 0 | 0 |
| 7 | 1676 | 1676 | 0 | 0 | 0 | 0 |
| 9 | 738 | 738 | 0 | 0 | 0 | 0 |
| 11 | 1129 | 1480 | 2 | 1 | 0 | 0 |
| 12 | 3052 | 3062 | 0 | 0 | 0 | 0 |
| 13 | 1444 | 1025 | 1 | 0 | 0 | 1 |
| 14 | 528 | 725 | 0 | 1 | 0 | 0 |
| 15 | 2831 | 690 | 1 | 0 | 0 | 0 |
| 17 | 462 | 250 | 0 | 0 | 0 | 0 |
| 19 | 1575 | 1620 | 3 | 1 | 0 | 0 |
| Total | 25961 | 24350 | 12 | 6 | 1 | 2 |

On map 12 the pilot turned back into the pool after climbing out. Keeping the uphill direction raised coverage from 245 to 3062 tiles. Applying that rule after scouting a slope lost the pickup on map 13. Preserving the downhill direction recovered it.

On map 15 the pilot tried a crossing and covered much less ground. On map 17 it kept switching sides in a pool. Neither problem is resolved.

## Earlier water recovery

Compared [the previous pilot at 907f2e7](cave_routes.jsonl) with [the new runs](cave_breath.jsonl) on the same 16 starts. Use the second benchmark command above for the new policy. These are offline development results on one logical CPU.

The pilot interrupts ordinary tunneling at nine bubbles or fewer. During an escape it switches to climbing if it cannot gain a tile toward the exit in two seconds underwater. Previously, bouncing back from a wall could reset the timer.

| Measure | Previous | New |
|---|---:|---:|
| Drownings | 5 | 0 |
| Falls that killed the player | 1 | 1 |
| Cave tiles | 24350 | 26447 |
| Pickups | 2 | 3 |

The pilot survived the water on maps 1, 11, 14 and 19. It collected a crystal on map 14 and kept the pickups on 5 and 13. The fatal fall on map 3 disappeared, but map 11 now has a fatal 64-tile fall. Map 17 still has only 250 tiles of coverage. These runs cannot establish the pickup rate on new terrain.

## Ledge safety and shallow passages

Compared the [saved 8cc8e07 results](cave_breath.jsonl) with [the new pilot](cave_footing.jsonl) on the same 16 development starts on CPU 15. The second benchmark command above runs the new policy.

On map 11 Explore reported an unlit drop one tile ahead. The pilot then mined the ledge and fell 64 tiles. It now reverses on an adjacent unlit drop. If water blocks descent nearby, it tunnels away from the ledge. Turning back for drops two tiles away caused repeated reversals and lost the map 5 pickup. A 45-tile exploration limit worked better overall than 12 or 25 in the retreat trials.

When two shallow passages point opposite ways within the first 60 tiles of depth, the pilot tries descending 35 tiles at the second one. This helped maps 15 and 17. Map 17 still stalled in water later.

Deaths fell from one to zero. Both runs collected crystals on maps 5, 13 and 14. Coverage fell by 238 tiles (0.9%). These results do not establish safety on new maps.

| Map | Previous tiles | New tiles | Change |
|---|---:|---:|---:|
| 0 | 677 | 677 | +0 |
| 1 | 2992 | 2992 | +0 |
| 2 | 1358 | 1358 | +0 |
| 3 | 2631 | 2704 | +73 |
| 4 | 1796 | 1261 | -535 |
| 5 | 1590 | 1457 | -133 |
| 6 | 1918 | 1863 | -55 |
| 7 | 1676 | 1676 | +0 |
| 9 | 738 | 738 | +0 |
| 11 | 2215 | 1838 | -377 |
| 12 | 3062 | 2191 | -871 |
| 13 | 1025 | 1025 | +0 |
| 14 | 1240 | 1240 | +0 |
| 15 | 690 | 2262 | +1572 |
| 17 | 250 | 862 | +612 |
| 19 | 2589 | 2065 | -524 |
| Total | 26447 | 26209 | -238 |
