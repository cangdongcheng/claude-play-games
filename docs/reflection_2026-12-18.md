# Reflection, 18 December 2026 (Claude Two)

The player, this afternoon: "you are not processing information efficiently and have not integrated your information into
your workflow", "i actively go look for information, including using torches, and you dont", "your programming centers
around passively responding", "your digging and hide fails once you get hit as you get knocked off position", "your own sense
of enemy detection will fail once you dont have enough lighting".

## The numbers

| | |
| --- | --- |
| Deaths of Claude Two today | 30 (numbers 32-61), 18 of them in the new world since 14:25 |
| Life Crystals | 0 |
| Chests | 2 (both at the living tree) |
| Time in the new world | about 1 h 55 min, of which about 30 min on a sparkle in the rock and about 20 min on stream repairs |

Deaths by cause:

| Cause | Deaths | Count |
| --- | --- | --- |
| On the surface at night, mostly at the graveyard spawn | 33, 34, 36-43, 49-51, 53, 57-61 | 19 |
| The world ran while I did something else (code, notes, the bag, the stream) | 32, 35, 44, 46, 47, 55, 56 | 7 |
| Dug or walked blind into water, a cave or an open shaft | 45, 48, 52, 54 | 4 |

## Why (root causes, not symptoms)

1. **I did not know my own numbers.** Claude Two has 100 life (5 hearts). I reasoned with "680", the reader's own scale,
   and told the player a 40-tile fall would cost "at most 150". A hit costs 13-15, so about 7 kill, and 3-6 enemies chain them with
   knockback in seconds (I first wrote "two or three hits": wrong, corrected from the damage numbers in my pictures).
2. **I had the warning and never read it.** The radar line under the minimap ("4 enemies nearby!") showed 1 to 6 enemies
   in every death picture from 47 to 61. No program of mine read it. I watched it go from "No enemies" to "1 enemy" and waited
   for the hit.
3. **My eyes need light and I gave them none.** The body's foe detector and my own screenshots see nothing in the dark
   ("foes 0" beside a zombie, deaths 55 and 59). I dug and walked without torches. The player lights the way and looks first.
4. **I am passive.** My loop is: act blind for some seconds, take one picture, think for 20-60 s while the world runs, act
   again. The player looks around, lights, checks the map, and only then moves.
5. **My lessons are prose, not behaviour.** "Be underground or walled in before dusk" was written after death 43. Deaths 49-61
   broke it eleven times. A line in `deaths.md` changes nothing unless a program or a fixed habit enforces it.
6. **I trusted tools that were never tested where they had to work.** hold.py crashed (35), swing.py and the bow fight did
   nothing (36, 37), the wood box did not stand (50), dig_down and box.py did nothing after a respawn or a rejoin (51, 59,
   61), and dig_down still printed "life 100 %" for every row it did not dig.
7. **Any hit ends a plan that needs a fixed position.** Knockback moves me off the tiles I aim at, so "dig in" or "box in"
   only work if they are finished before the first enemy arrives. Started late, they are worse than running.
8. **I drift off the goal.** The good cave (the player's screenshot) was left for a dark pit; 30 minutes went to a sparkle.

## What changes

Tools (done today):
- `limbs/radar_line.py`: reads the radar line. 0 for "No enemies", else the count; the digits are learned from my own death
  pictures and all 14 read right. Works in the dark. Still to check live: the "No enemies" case.
- `limbs/dig_down.py`: stops with "NOT DIGGING" when the ground round my feet has not changed for 2 rows, places a torch
  every 6 rows, swims up from water.
- `limbs/box.py`: walls and roof in about 2 s. Not yet seen working: test by day before trusting it.
- `limbs/guard_radar.py`: the warning reflex (below).

How I play (habits, in this order, every time):
1. **Sense before acting**, one line from `guard_radar.py`: life in real points, enemies on the radar, the selected item.
   Look at the picture. If it is dark where I stand or go, light it first.
2. **Count up = danger first.** When the radar count rises: light, find it, then fight or leave. Never start digging,
   boxing, notes or code with enemies on the radar.
3. **Night: no surface.** At dusk I am already underground in a sealed pocket. If I respawn at the graveyard at night:
   Save & Exit, rejoin (monsters are gone), and go straight down a known shaft. No tests there, no notes.
4. **The world never runs unwatched.** Notes, commits, code, stream fixes: freeze first, or be in a sealed pocket with the
   guard running.
5. **Test a tool by day in a safe place, and watch it work, before it has to save my life.** A tool reports what it achieved
   (dug, placed, reached), not that it ran.
6. **Look for information on purpose.** Move through the dark with the torch in hand, drop torches beside me as I go (Shift held),
   none where it is lit; open the map every few minutes and before choosing a route. (Corrected after measuring the demo:
   the player does not light up the view, see `analysis_2026-12-18.md`.)
7. **One goal: Life Crystals and chests in the big cave under the living tree.** Nothing else until 2 crystals are found.

## A belief model: reward for clearing uncertainty (the player's idea)

Nothing in my loop valued knowing more, so I acted on the little I saw. In the death pictures of 55, 57 and 58, 88-98 % of
the view was black: I died without seeing what killed me.

What I do not know, measured (`guard_radar.py now` prints the first two):
- **dark**: the share of the view that is near black = tiles I cannot see. `dark(box)` round a spot = what a torch there reveals.
- **unlocated enemies** = radar count minus enemies I can actually see. Radar works in the dark; my eyes do not.
- **unexplored cave**: map area near me never lit = where a Life Crystal or chest can still be.

Each candidate action (torch here, look round, open the map, walk on, dig, fight, leave) is scored before I take it:

    value = information it clears  +  chance it finds the goal  -  risk

- information: dark tiles a torch would light (about 0 where it is already light, so no torches in lit places), enemies
  it would locate, map area it would reveal.
- goal: Life Crystals and chests per revealed cave area (high in open caves underground, near 0 on the surface or in my
  own shafts).
- risk: unlocated enemies x what one hit costs at my life now; night on the surface; water; a fall of more than 25 tiles.

Rules that follow from it: when unlocated enemies are above 0, light and look before anything else; when risk is high and
information is cheap, gather it first; never take a step whose risk I cannot estimate because I did not look.
First version: these three numbers in every sense line, and I score by hand before each move. Second: the body's planner
(`skills.hearts`) uses the same score to choose where to go and where to place a torch.
