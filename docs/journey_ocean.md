# Journey east beach test, 30 December 2026

Claude 5 in The Region of Birthdays, small Journey world. Godmode was already enabled. The daylight session ran from about 18:32:36 to 18:52:33 local time including setup, inspections and calibration. The goal record covers only the last 18:51. One logical CPU (15) for automation.

The original loop paused after 8.9 seconds on a slow update. The supervised movement command samples a small area below the player. For a 55-second east run it recorded 546 intervals, median 94 ms, 95th percentile 110 ms. These are update intervals, not end-to-end reaction times. Terrain movement estimates can be wrong in darkness, water, or with a moving background.

The operator chose the direction, inspected screenshots and intervened at obstacles. In the jungle, Smart Cursor cleared overhead blocks. Precise placement with dirt selected, pointer near (725,443) in 1456 x 819 reference coordinates, jump held 0.42 seconds and released 0.25 seconds, built a pillar. A living tree required horizontal mining with Smart Cursor. These altered terrain in the test world.

The first approach overshot into the ocean. The original swim command returned west to dry sand. The new east-facing minimap check stopped on sand after 20.8, 48.6 and 39.6 estimated tiles on three repeat approaches. Local evidence in core/runs includes 20261230_185052_look.png and 20261230_185133_stride.jpg, 20261230_185158_stride.jpg and 20261230_185224_stride.jpg. The check uses revealed map pixels. It can miss unexplored water or stop at a lake. Only the east beach was tested.

## Supervised use

From terraria/core, use the project Python with the game at 1920 x 1080, 100% zoom and UI scale, inventory closed and the same minimap scale. Only for attended Journey trials with Godmode enabled. No combat, health or inventory checks. The command raises Terraria. Moving the pointer or changing focus stops movement. The game may continue after the command ends.

    python live.py journey-stride east 12 --hold 1.15 --rest 0.32
    python -m unittest journey_stride_test

The up option holds use on the selected item at the current pointer while jumping, for at most five seconds. Confirm the tool, pointer and Smart Cursor state before using it. This is separate from the regular controller.
