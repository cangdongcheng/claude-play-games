# Side reader from damage numbers and life bars (21 Dec 2026)

`terraria/core/side_reader.py` reads which side a fight is on from three things the game draws: orange damage numbers (my hits), red damage numbers (damage to me or a town person) and the small life bar under a hurt creature. All work was offline, on films claude_53-60. Nothing was sent to the game.

## Verdict

**No.** On its own it is not good enough to steer a sword's side.

- When a fight is already on, the side is usually right. Majority vote over the second before a hit: 13 right, 2 wrong out of 15 hits with a known side.
- Frame by frame it is weak. In the second before a hit, 105 of 230 frames name the right side, 19 name the wrong side, and the rest say "none" or "on me". A reflex that acts on one frame would often act on nothing or on an old mark.
- It sees nothing before the first blow. No mark exists until I hit a creature or it hits someone.
- Red numbers never give a side. They only say *that* I was hit.
- A call takes about 45 ms on a film frame and about 90 ms on a 1920 x 1080 grab. That is too slow for every loop tick at 10 Hz alongside the other readers.

Read the numbers with care. The truth is my own reading by eye, and the 15 usable hits are a small sample. The held-out set is not clean (see below).

## How the three marks look (measured on film, 1280 x 720, 10.67 px a tile)

| mark | colour (blob mean) | size | where | notes |
|---|---|---|---|---|
| (b) orange number, my hit on a creature | about (185-215, 115-140, 55-75); green/red .60-.66, blue/green .45-.55 | digit about 0.8 tile high; 1-3 digits 0.4-2 tiles wide | born over the struck creature, rises 2-4 tiles in about 1 s | full bright with a black outline, also at night |
| (a) red number, damage to a friendly body | about (180-200, 50-60, 55-65); blue about equal to green | the same | over my head, about 1.5-7 tiles up | stays in place in the world, so knockback moves me away from it (it was 3.5 tiles off at hit 14). The Guide's damage is red too (claude_53 at 746 s) |
| (c) life bar | green over half life, yellow, red; blue near 0 | fill up to about 1.6 tiles x 2-3 px; about 6 px with its outline | about 1-1.5 tiles under the creature's middle | dimmed by darkness: max channel 40-70 in the night pit. A creature nobody hit has none |

**Look-alikes found on film:**
- Daylight dirt (180,130,93), wood and sand (175,128,57): refused by hue.
- Torch flames: refused by their yellow-white core.
- "94 Copper" / "89 Copper" pick-up text: paler. Refused in the one case tested; not proven in general.
- White pick-up text ("Dirt Block (13)"): refused.
- The smart cursor's yellow tile box: refused by posts at both ends.
- Grass tops and plant strips in daylight: some still pass as bars.
- Dull olive-brown ground: refused because a yellow strip must be bright.
- My own red hair or shirt and pink cactus flowers: pass as "red over me". The BODY box removes only part of this.
- My breath bubbles: blue, refused.
- The pointer: refused.
- The HUD at the top: never read.

**Not read:**
- My crits. They look like (255,100,30), which is the colour of torch-flame edges.

## Truth by eye and the reader, hit by hit

Hits are the "hit" events of 20261221.events.jsonl inside films 53-60: 27 hits. Time 0 is the event time.

- The truth comes from brightened 0.2 s contact sheets from 2 s before to 0.6 s after each hit. I made them alone, once, and strictly: "on me", "above" or "cannot tell" when unsure.
- **Clear east/west: 15 hits.** Tuned set: 1, 2, 6, 7, 11, 14, 15, 16. Held-out set: 17, 18, 19, 22, 23, 24, 25.
- **Excluded: 12 hits.** On me: 4, 5, 8, 9, 12, 26, 27. Above: 3, 13. Cannot tell: 10, 20, 21.
- Uncertain calls: hit 2 (east, from the second zombie and the knockback), hit 16 (west, the eye in touch; a zombie 2.5 tiles east) and hit 22 (east, a zombie in touch; an eye 2.5 tiles west).
- **The film has gaps** (the recorder skips stretches): hits 3, 4, 5, 9, 10, 19, 22, 25, 26 and 27 have little or no film on one side of the hit.

**How the table reads:**
- "Before": all frames from 1 s before the hit up to it.
- "Any / orange / bar": the window's majority side from the nearest mark of that kind, among frames that say east or west.
- "Strict": the last 0.5 s only, counting a mark only within 4 tiles east or west.
- Frame counts: E = east, W = west, M = on me, N = none.

| # | set | film s | truth by eye (what) | frames 1 s before | before: any / orange / bar (median tiles) | strict 0.5 s | frames 0.5 s after | after: any / orange / bar | red over me before / after |
|---|---|---|---|---|---|---|---|---|---|
| 1 | tuned | c53 328.70 | **west** (zombie dropped into the pit from the west, walked into me) | 15 (N6 M1 W8) | west / west / west (2.4) | hit | 8 | none / west / none | 0/15 / 8/8 |
| 2 | tuned | c53 329.42 | **east** (second zombie to the east; I was knocked west) | 15 (E1 M10 W4) | west / west / west (1.1) | tie | 7 | east / east / east | 10/15 / 0/7 |
| 3 | tuned | c53 336.27 | **above** (zombie fell down my shaft onto me; film stops 0.1 s before) | 14 (N13 M1) | none / none / none (None) | - | 0 | none / none / none | 0/14 / 0/0 |
| 4 | tuned | c53 406.03 | **on me** (zombie in the shaft on me; film gap until 1.0 s before) | 2 (M2) | none / east / none (None) | - | 12 | east / none / east | 1/2 / 10/12 |
| 5 | tuned | c53 587.12 | **on me** (zombie on me, more to the east; film gap) | 2 (M2) | none / none / none (None) | - | 10 | east / east / east | 2/2 / 10/10 |
| 6 | tuned | c53 588.27 | **east** (zombie touching me on the east side) | 20 (E8 M12) | east / east / east (0.6) | hit | 7 | none / none / none | 19/20 / 7/7 |
| 7 | tuned | c53 746.90 | **west** (zombie came down the shaft west, walked east into me) | 15 (N5 W10) | west / west / west (4.4) | hit | 8 | west / west / none | 0/15 / 8/8 |
| 8 | tuned | c53 747.70 | **on me** (zombie standing in me) | 15 (N1 M5 W9) | west / west / none (2.9) | - | 8 | none / none / none | 12/15 / 5/8 |
| 9 | tuned | c53 748.42 | **on me** (zombie standing in me) | 15 (N2 M13) | none / none / none (None) | - | 0 | none / none / none | 12/15 / 0/0 |
| 10 | tuned | c53 810.32 | **cannot tell** (only numbers visible; film gap) | 1 (N1) | none / none / none (None) | - | 10 | none / none / none | 1/1 / 9/10 |
| 11 | tuned | c54 229.89 | **east** (zombie climbing out of the pit below-east) | 15 (E14 N1) | east / east / east (1.5) | hit | 7 | east / east / east | 0/15 / 7/7 |
| 12 | tuned | c54 234.84 | **on me** (zombie passed through me west to east) | 15 (E7 N7 W1) | east / east / east (1.8) | - | 8 | east / east / east | 0/15 / 8/8 |
| 13 | tuned | c59 453.47 | **above** (zombie jumped onto me from above-west) | 15 (E10 N5) | east / east / east (10.9) | - | 7 | east / east / east | 0/15 / 0/7 |
| 14 | tuned | c59 471.24 | **west** (Demon Eye from the west) | 15 (N6 W9) | west / west / west (9.1) | hit | 8 | west / west / west | 0/15 / 0/8 |
| 15 | tuned | c59 476.26 | **west** (Demon Eye from the west) | 15 (N11 W4) | west / none / west (8.7) | none | 8 | west / west / none | 0/15 / 0/8 |
| 16 | tuned | c59 486.25 | **west** (Demon Eye touching west (zombie 2.5 tiles east)) | 15 (N12 W3) | west / none / west (5.2) | none | 3 | tie / tie / none | 0/15 / 0/3 |
| 17 | held | c59 1385.57 | **west** (zombie from the west platform) | 15 (N9 W6) | west / west / west (2.7) | hit | 8 | west / west / west | 0/15 / 0/8 |
| 18 | held | c59 1386.26 | **west** (same zombie, touching west) | 15 (M1 W14) | west / west / west (2.6) | hit | 8 | west / west / none | 0/15 / 0/8 |
| 19 | held | c59 1398.14 | **west** (zombie from the west; film stops 0.1 s before) | 15 (N12 W3) | west / west / west (1.4) | hit | 0 | none / none / none | 0/15 / 0/0 |
| 20 | held | c59 1430.71 | **cannot tell** (in water, zombie on or near me) | 12 (W12) | west / west / west (7.4) | - | 8 | west / west / none | 0/12 / 3/8 |
| 21 | held | c59 1431.71 | **cannot tell** (deep in water, things above) | 15 (N2 M3 W10) | west / west / west (2.3) | - | 8 | west / west / none | 3/15 / 1/8 |
| 22 | held | c59 1443.74 | **east** (zombie touching east (eye 2.5 tiles west)) | 15 (E6 N6 M2 W1) | east / east / east (3.7) | hit | 0 | none / none / none | 0/15 / 0/0 |
| 23 | held | c60 232.39 | **east** (Demon Eye from the east (zombie 5 tiles west)) | 15 (E1 M2 W12) | west / west / west (4.8) | none | 8 | west / west / west | 0/15 / 6/8 |
| 24 | held | c60 238.85 | **east** (Demon Eye from the east) | 15 (E11 N3 W1) | east / east / east (21.8) | hit | 8 | east / east / east | 0/15 / 8/8 |
| 25 | held | c60 244.71 | **east** (zombie from the east) | 15 (E7 N7 W1) | east / east / east (8.9) | hit | 0 | none / none / none | 0/15 / 0/0 |
| 26 | held | c60 305.08 | **on me** (zombie in me; film gap) | 2 (E2) | east / east / east (2.4) | - | 6 | none / east / none | 0/2 / 6/6 |
| 27 | held | c60 305.82 | **on me** (zombie in me) | 11 (E1 M10) | east / east / none (1.3) | - | 0 | none / none / none | 11/11 / 0/0 |

## Scores (hits with a clear east/west truth)

| set | window | any mark | orange only | bar only |
|---|---|---|---|---|
| tuned (8 hits: 53, 54, 59 before 1380 s) | 1 s before | **7 right, 1 wrong** | 5 right, 1 wrong, 2 none | 7 right, 1 wrong |
| tuned | 0.5 s after | 5 right, 1 wrong, 2 none | 6 right, 1 wrong, 1 none | 3 right, 5 none |
| tuned | strict: last 0.5 s, mark within 4 tiles | 5 right, 0 wrong, 1 tie, 2 none | 4 right, 1 tie, 3 none | 3 right, 5 none |
| held-out (7 hits: 59 after 1380 s, 60) | 1 s before | **6 right, 1 wrong** | 6 right, 1 wrong | 6 right, 1 wrong |
| held-out | 0.5 s after | 3 right, 1 wrong, 3 no film | 3 right, 1 wrong, 3 no film | 2 right, 1 wrong, 1 none, 3 no film |
| held-out | strict | 6 right, 0 wrong, 1 none | 6 right, 1 wrong | 5 right, 2 none |

**Frame by frame in the 1 s before (any mark):**
- Tuned: 57 frames right, 4 wrong, out of 125.
- Held-out: 48 right, 15 wrong, out of 105.
- The rest say none or "on me".

**Which hits went wrong:**
- Hit 2 (tuned): the reader said west, from the first zombie's marks. The second zombie, east, had none yet.
- Hit 23 (held-out): the reader said west. A zombie 5 tiles west was hurt; the Demon Eye that hit me from the east carried no mark until my swing.
- Hit 24 (held-out) counts as right, but its nearest mark was 22 tiles away. Only the strict score guards against that.

**Red over me (hit_me)**, 0.5 s after the hit:
- Fires for 14 of the 21 hits with film there.
- Missed in the daylight fights 14-18. There the number was left more than 1.5 tiles away by knockback. (Hits 22 and 25 have no film after the hit.)
- Already on in the second before 9 of 27 hits, because numbers of the hit before linger for about 1 s.

**What the score cannot tell apart:** in most of these hits I had already been swinging at the attacker. So the marks are mostly *of the attacker*, and the reader is really saying "the creature I was fighting is on this side". There was no frame without such a history to test the cold case.

### Held-out set: what I saw before scoring (not clean)

Tuning was frozen before the final scoring.

**What I saw from the held-out set while building it:**
- Debug sheets of hits 17 and 23. These showed the daylight ground strips that I then refused by brightness and flatness.
- Colour samples at claude_59 1385.6 s and claude_60 239.1 s, used for the orange and red hue ranges.

**Afterwards:**
- After the first full score I changed one thing: the cursor-box post test. A 1.5x selftest case had failed. The rescore did not change any hit verdict.
- So the held-out numbers are optimistic to an unknown degree. A clean test needs films from another day.

## False alarms

Quiet daylight film: claude_56 from 1860.7 to 1921 s. That is 840 frames (60 s; the film has no gap there). I walked and mined in the desert edge, and no creature or bar was near me when I looked.

**Side said in 9 frames (1.1 %):**
- They fall in 6 of 57 one-second slots.
- All were 7-27 tiles away. They were grass or plant strips taken for bars (seen at 1894 s and 1908 s).
- None was within 4 tiles. So with a 4-tile reach this set gives 0 side alarms.

**"Hit on me" said in 20 frames (2.4 %):**
- The ones I looked at were pink cactus flowers above my head and my own head above the BODY box.
- I did not check every frame. Some may be real fall damage: at 1810 s a red 5 over me looked real.

**Two other daylight stretches I tried were not quiet, so they are left out of the false-alarm rate:**
- claude_56 from 490 to 540 s: a hurt white creature with a yellow bar was beside me. The reader's 163 "west" frames there were true bars.
- claude_56 from 420 to 467 s: 12 frames. 6 were a real orange "6" over me while mining (my hit on something I could not see). 6 were bars from the cursor box and dirt, before the post test was added.

## Speed

Measured with `side_reader.py time`, one core, numpy only:
- About 45 ms a call on 1280 x 720.
- About 90 ms on 1920 x 1080.
- With 4 film workers in parallel, the median was 55-70 ms a frame.

The cost is pixel masks over the whole view plus the grouping in Python.

## What fooled it

- **Old marks:** numbers live about 1 s and bars stay until the creature heals or dies. The nearest mark is often of the creature I hit before, not the one about to hit me (hits 2 and 23).
- **No mark yet:** a fresh creature carries nothing (hit 23's eye, hit 2's second zombie).
- **Daylight strips:** grass and plant tops, flat ground highlights and dark red-brown dirt pass as bars.
- **Red near my head:** my hair and pink flowers pass as red numbers. Real red numbers left behind by knockback are missed.
- **Film gaps:** hits 3, 4, 5, 9, 10, 19, 22 and 25-27 had partial windows.

## What would be needed before it could steer a sword

1. **Track over time.**
   - Count a number only when it is new: it was not there 0.1-0.2 s before and is now rising. Its birth place is the creature's place now.
   - Count a bar only if it moves the way a body moves. A grass strip stays put in the world.
   - This addresses old marks and daylight strips together.
2. **Read near me only.** Use a window of about 15 x 9 tiles round my middle. That cuts the 45-90 ms to a few ms and drops the far false bars.
3. **Treat it as a second voice.** "The fight I am in is west" is useful together with a reader that sees creatures before any blow. It cannot be the only reader; it is blind to the first contact.
4. **Test on another day's films and on one live grab per scene** (night, day, water) before any wiring. The held-out set here is not clean.

## What I did not check

- Live grabs at 1920 x 1080. Only a 1.5x blow-up of a film crop is in the selftest.
- Underground caves other than the night pit; snow, jungle, corruption and crimson.
- Lava, fire, red torches and sunset, which are possible orange/red look-alikes.
- Crits, both mine and damage to me.
- Every "red over me" frame on the quiet set.
- A second person's truth for the 27 hits.

## Files

- `terraria/core/side_reader.py`: the reader. `side_reader.py selftest` gives 8 of 8; `side_reader.py time` gives the call cost.
- `terraria/core/runs/side_reader_cases/`: 7 central film crops (640 x 360 PNG, 616 KB in all) and `cases.json`.
- The evaluation scripts (sheets, scoring, false-alarm run) are in the session scratchpad, not in the repo. They are named in the report to the coordinator.
