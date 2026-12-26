# Life Crystal simulation comparison

The player described checking side passages before committing to a drop, using light while moving, and taking another route when a cave was exhausted.
See [first run](player_eye_run_2026-12-19.md), [second run](player_eye_run_2026-12-21.md), [cases 2 and 12](../terraria/knowledge/cases.md) and [auto-select analysis](../terraria/knowledge/tap_then_act.md).
In the player_08 key log from 900 to 2220 seconds, 99 auto-select holds had a median duration of 1.17 seconds.
Auto-select overlapped 21.7% of lateral movement time. It can also select tools, so these are not confirmed torch counts.

The rehearsal pilot remembers lit floor in eight-tile areas. After three observations with no new areas, it prefers a less explored side and avoids visible nearby water. It keeps an active crystal target, passage event or water recovery in priority. It uses the existing torch-assisted Explore task. The map evaluator never supplies unseen terrain or crystal locations to the pilot.

From terraria/core on Windows, run the following with the project interpreter. Each benchmark pins itself to one logical CPU. Use the local terrain_heart_windows.npz data.

    python cave_benchmark.py --baseline
    python cave_benchmark.py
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
