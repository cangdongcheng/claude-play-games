# Life Crystal simulation comparison

The player described checking side passages before committing to a drop, using light while moving, and taking another route when a cave was exhausted.
See [first run](player_eye_run_2026-12-19.md), [second run](player_eye_run_2026-12-21.md), [cases 2 and 12](../terraria/knowledge/cases.md) and [auto-select analysis](../terraria/knowledge/tap_then_act.md).
In the player_08 key log from 900 to 2220 seconds, 99 auto-select holds had a median duration of 1.17 seconds.
Auto-select overlapped 21.7% of lateral movement time. It can also select tools, so these are not confirmed torch counts.

The rehearsal pilot remembers lit floor in eight-tile areas. After three observations with no new areas, it prefers a less explored side and avoids visible nearby water. It keeps an active crystal target, passage event or water recovery in priority. It uses the existing torch-assisted Explore task. The map evaluator never supplies unseen terrain or crystal locations to the pilot.

From terraria/core on Windows, run the following with the project interpreter. Each benchmark pins itself to one logical CPU. Use the local terrain_heart_windows.npz data.

    python cave_benchmark.py --baseline
    python cave_benchmark.py --memory
    python -m unittest cave_survey_test cave_search_test

The six development samples start on the surface with 30 simulated minutes including planning. The clock can pass the deadline during a decision. The score counts distinct original underground open tiles in a local 25 by 25 view above the renderer light threshold. Sampling occurs at task checks about every half second of game time. Newly mined rock does not count. Rates use actual elapsed simulation time.

| Sample | Before | After | Before per minute | After per minute | Collected in both | Deaths in each |
|---|---:|---:|---:|---:|---|---:|
| 0 | 1568 | 1569 | 51.4 | 52.2 | No | 1 |
| 1 | 2992 | 2992 | 97.9 | 98.6 | No | 1 |
| 2 | 1866 | 2582 | 61.4 | 85.6 | No | 0 |
| 3 | 2588 | 2588 | 86.3 | 86.3 | No | 2 |
| 4 | 347 | 347 | 11.5 | 11.5 | No | 0 |
| 5 | 1247 | 1247 | 56.8 | 56.8 | Yes | 1 |

Sample 2 accounts for 716 of 717 extra tiles. Both policies collected one crystal in six runs and had five deaths. A broader policy that ranked every fork lost the only pickup and was discarded. These are development runs on saved terrain. They do not establish a higher pickup rate or live performance.

## Ten additional surface starts

Tested revision 05fadfe on logical CPU 15. Selected the first ten seeds after 5 that mapped to distinct terrain windows outside the original six. All samples still come from the same two source worlds. Both versions had the same 30-minute budget per start. No settings changed during the comparison.

| Seed | Original tiles | Memory tiles | Difference | Original deaths | Memory deaths |
|---|---:|---:|---:|---:|---:|
| 6 | 1918 | 2159 | 241 | 0 | 0 |
| 7 | 1676 | 1676 | 0 | 0 | 1 |
| 9 | 738 | 738 | 0 | 0 | 0 |
| 11 | 1129 | 1177 | 48 | 2 | 2 |
| 12 | 3052 | 1847 | -1205 | 0 | 3 |
| 13 | 1444 | 929 | -515 | 1 | 0 |
| 14 | 528 | 528 | 0 | 0 | 0 |
| 15 | 2831 | 2831 | 0 | 1 | 1 |
| 17 | 462 | 462 | 0 | 0 | 0 |
| 19 | 1575 | 1553 | -22 | 3 | 1 |
| Total | 15353 | 13900 | -1453 | 7 | 8 |

Memory increased coverage on two starts, tied on five and reduced it on three. Mean coverage fell from 50.65 to 45.82 new tiles per simulated minute. All 20 runs timed out with no crystal sighting. Both versions had six drownings. The original had one fatal fall and the memory version had two. Sample 12 accounts for 1205 of the net 1453 tiles lost.

The original policy is the better baseline for further tests. The earlier gain did not generalize. The [raw records](cave_survey_extra.jsonl) contain the settings and results for each seed.

To repeat, use the project interpreter from terraria/core.

    python cave_benchmark.py --baseline 6 7 9 11 12 13 14 15 17 19
    python cave_benchmark.py --memory 6 7 9 11 12 13 14 15 17 19
