# Exploring with light (19 Dec, quiz 3)

The player: "lighting is a big problem. you need to pause and revise how you explore".

## The gap

Expected: digging down finds ore, caves or hearts. Observed: about 45 tiles of shaft, nothing found, and three sensors misread
in the dark (smart cursor box, life, "pickaxe will not light" with the bag open).

## Measured at the bottom of the shaft

Readable means the brightest channel is at least 7 of 255 (`limbs/light.py`).

| In hand | near (0-4 tiles) | middle (4-10) | far (10+) | whole view |
| --- | --- | --- | --- | --- |
| pickaxe | 52 % | 15 % | 3 % | 4.1 % |
| torch | 100 % | 33 % | 3 % | 4.9 % |

The stretched picture shows the cause: **light goes only about 3 tiles into solid rock.** The torches in the shaft light the shaft
and a 3-tile skin of wall, nothing more.

## Causes, ruled in or out

1. **Too little rock is ever lit.** Ruled in. A 2-wide shaft shows a strip about 8 tiles wide; 45 rows = about 360 tiles seen.
   More torches would not change this: torches light air, not rock.
2. **Sensors that use fixed brightness.** Ruled in (box 45/45/15 over 13/9/6; sky behind the hearts). Fix: read changes and
   colour ratios, and always know which part of the view is readable. Unreadable = unknown, never "nothing there".
3. **Digging is the wrong way to search.** Ruled in. A natural cave is open air: light crosses it, and one look shows hundreds
   of wall tiles. Earlier worlds agree: caves found everything good, digging found little.
4. **Torch supply.** Ruled in as a limit for later: 15 torches and 1 gel; the player's demo used 86 torch clicks in 14 minutes.
   Gel comes from slimes, so slimes by day are part of exploring.

## The revised method

- **Search in open space, travel through rock.** Digging is only for getting somewhere: to a cave, down, or home.
- **Find caves where light is free:** by day on the surface (mouths and holes in daylight), and underground by **light leaks**.
  When my light reaches much further in one direction than 3 tiles, there is air there: an opening. A tunnel's sensor watches for that.
- **In a cave:** torch in hand while moving (near view 52 % to 100 %), a torch on the wall every 8-10 tiles as light and a trail
  home, none where it is already light. Keep 4 for the way back and emergencies.
- **Every sense is read with the readable mask.** A count of something seen means "seen among what I could see".
- **Time budgets as before:** a tunnel column about 3 s; light leaks found or not within the budget for the stretch; no cave
  after a whole tunnel = wrong place or wrong depth, so change it, not more of the same.

## Order for quiz 3 now

Night underground is no worse than day underground. Tunnel sideways from the shaft bottom with a torch trail and the leak
sensor (`limbs/tunnel.py`), and turn into any opening found. At dawn: the surface, slimes for gel (torches), cave mouths
in daylight; test chop, fight and walk there.
