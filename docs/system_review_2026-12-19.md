# System review, 19 Dec 2026 (evening)

The player asked for a review from the system-design side: is the program getting too big, and what is left over?
Short answer: yes. It grew by adding a new layer for each problem instead of changing the one that was there. Most of
19 Dec's work (reasoners, fighter, two simulators) lives beside the body, not in it, and has never touched the game.

## Size and growth

- 218 Python files, 17,500 lines, 1.0 MB of code (lines are long: about 60 characters of code per line on average, many
  over 150), 208 commits in four days (63, 29, 73, 43 per day).
- Two folders do the work: `terraria/` (119 files, 8,500 lines) and `terraria/limbs/` (75 files, 7,900 lines).
- 140 files are imported by nothing. Many of these are tools I run by hand, so "unused" does not mean dead. But nothing
  says which ones still work with the current character (Claude 3: 100 life, copper tools, no mount, no Shellphone).

## How the layers really stand

Four generations, each added beside the last:

| Era | Controller | Still used? |
|---|---|---|
| 16 Dec, Martians and the Empress | `autoplay.py`, `copilot.py`, `probe_hunter.py`, `empress.py`, `collect.py`, `guard.py`, `turret.py`, `parachute.py` | No, but `autoplay` is imported by 22 new files (see 3) |
| 17 Dec, the first "Claude" | `player.py` (810 lines, `todo.txt`), `little.py`, `forage.py`, `reward.py` | `player.Tracker` is used by the new skills |
| 18 Dec, one body | `limbs/body.py`, `skills.py`, `play.py`, `game.py` + `world.py` (State / Intent), `atlas.py`, `forward.py` | Yes, the cleanest part |
| 19 Dec, skills, reasoning, fights | `limbs/skill.py` + `duel/shaft/tree/tunnel/walk_to.py` (on `day.py`), `reason.py`, `troubleshoot.py`, `fighter.py`, `scenarios.py`, `fightsim.py`, `danger*.py` | Skills live; reasoners and fighter only in simulation |

## Problems, most important first

1. **The new brains never meet the body.** 18 Dec built the right seam: `world.State` / `world.Intent`, and `game.Game`
   gives the live game the same two words, so a skill runs unchanged in practice and live. On 19 Dec I bypassed it:
   `reason.py`, `troubleshoot.py` and `fighter.py` read their own observation dicts from `scenarios.py` and `fightsim.py`,
   which have their own action tuples too. Everything learned this evening (seeing first, knockback planning, active or
   passive) can only reach the game through a new adapter, which has never been written, for each of them.

2. **Three simulators, three different worlds.** The same zombie is life 50 with bites of 13 to 22 in `world.py`,
   life 45 / damage 12 / speed 1.6 in `scenarios.py`, and life 45 / damage 14 / speed 1.3 in `fightsim.py`. My knockback
   is three different rules. None of these numbers is measured from a film, although I have my films and the player's.
   Results from one bench say nothing about another, and every bench rewards fitting my own guesses: the overfitting the
   player warned about, one level up.

3. **The same job written many times, with fixes landing in one copy.**
   - Pressing a key: about 12 separate helpers (`autoplay.key`, `day.key`, `go.key`, `guard.tap`, `player.tap`,
     `turret.press`, `roam.key`, `chop.key`, `stride.key`, `swing.key`, ...).
   - Reading life: about 8 (`little_hands.red` on the 680 scale that confused me, `day.life`, `skill.hearts`,
     `skills.hearts`, `game.red`, `duel.health`, `compass.hearts`, `fight.hearts`).
   - Fighting: about 9 (`copilot`, `fight.py`, `turret`, `guard`, `sentry`, `swing`, `duel`, `day`'s fight, the body's
     reflex) plus the simulated `fighter.py` and the strike level in `troubleshoot.py`.
     The pointer-hides-the-foe lesson, the screen-fixed pointer and knockback planning live only in `fighter.py`.

4. **Hidden coupling.** 22 files in `limbs/` do `import autoplay` only to get the game window (`au.h`). Importing it finds the
   window and also loads `copilot`, `probe_hunter`, `position` and `collect`, the whole Martian stack.
   `day.py`, a chopping script, became the library for keys, hands and senses (imported by 8 files). `player.py` (810 lines)
   is imported for `Tracker`. A change to an old script can break today's skills, and nothing would show it.

5. **No one check for everything.** Each bench (`bench.py`, `exam.py`, `fight.py`, `scenarios.py`, `fightsim.py`,
   `danger_sim.py`, `forward_test.py`, ...) runs on its own. A change to `world.py` or `day.py` is checked only by the
   bench I happen to run.

6. **Generated files in git.** `docs/scenarios_2026-12-19.html` (2.9 MB), `web_scenarios/data.json` and `fights.json` (3.3 MB)
   are rewritten by each export. Across 14 commits so far, `.git` is 16 MB and grows by megabytes per export.

7. **Knowledge is scattered and the always-loaded part is stale.** `CLAUDE.md` is 16 KB and loaded every session. It mixes
   three characters' eras: Martian saucers, the Empress, Claude Two's 680 scale, and a "Next" list from 16 Dec. Beside it
   are 24 docs and 18 memory notes. Current rules compete with retired ones for attention.

8. **Loose ends.**
   - The claude.ai copy of the play page is out of date, and its saves never worked for the player. Retire it or update it.
   - Two local servers I started are still running: 8767 (the player's page) and 8768 (my test copy).
   - `box.py` has never been seen working; the copilot kill gap is still open (`CLAUDE.md`).
   - Files not mine to commit (`day.py` changes, item pictures, `judge_*.json`, replays, `sentry.stop`) still sit in the
     working tree. They need the player's word.
   - The fighter's weapon tactics are sword-shaped (the player's point): bow, whip and yoyo want their own rules, bosses and
     swarms their own layer.

## Plan (each step small, nothing deleted)

1. **Stop the growth.** No new top-level scripts. New code goes into `limbs/` behind State / Intent, or into a bench.
2. **One hands module** (`limbs/hands.py`): the window, keys, mouse, wheel, freeze and park. It replaces the 12 key
   helpers and every `import autoplay`.
3. **One observation.** Extend `world.State` with what the reasoners need: the red number and push felt, creatures seen
   with names, a light profile, shots seen, the hazard ahead. Then `reason.py`, `troubleshoot.py` and `fighter.py` read
   State and write Intent, and the same brain runs in practice, in the fight bench and live.
4. **One brain stack**, as discussed: the goal level (`troubleshoot`) and the fighter as a layer that takes the body by
   urgency, with the goal setting its mode.
5. **One creature model** (`limbs/creatures.py`) shared by every simulator, with numbers measured from films where I have
   them and marked as guesses where I do not. `scenarios.py` and `fightsim.py` share light, sight and knockback with it.
6. **Retire, don't delete.** Use `git mv` to move the Martian and Empress scripts into `terraria/retired/`, with a one-line
   index. The README lists the live entry points.
7. **One `check.py`**: a two-minute run of every bench, the gate before each commit.
8. **Generated files out of git**: build on demand, or commit one copy at a milestone.
9. **Split `CLAUDE.md`**: a short page of rules for Claude 3 now, with the eras moved into a history doc.

Recommended order: 2, 3, 4 first (they are what keeps this evening's work out of the game), with 6 alongside because it is
cheap. Then 5 and 7, then 8 and 9.

## Progress (19 Dec, late evening)

Done:
- **Plan step 2.** `terraria/gamepad.py` is the one place for the window, keys and mouse. Nothing in `limbs/`, nor `player.py` or
  `little_hands.py`, imports `autoplay` any more. `game.Keys` and `day.key` use gamepad.
  `copilot` still loads through `player.py` (it is used for `bag_shows`).
- **Plan step 3.** `limbs/percept.py` (`Obs`, `Act`) is read by the reasoners and the fighter and produced by both benches. Every
  bench number is unchanged; fights.json is regenerated byte-identical.
  `limbs/game_obs.py` builds an `Obs` from the live `State` and turns an `Act` into an `Intent`.
- **Plan step 7, started.** `limbs/check.py` runs the imports, both benches with fixed seeds and the film chain in about 1.5 minutes.
- **A bug I made and caught.** My own find-and-replace wrote `self.gamepad.hwnd()` in four places of `game.py`. That broke the
  "does the player have the game?" check, the pointer and the radar. They are live-only paths, so no test reached them; fixed.
  Lesson: a test on films does not cover the code that only runs live.

The first meeting of brains and body (`brain_body.py`, practice world, 4 caves x 90 s, 20 creatures a minute):
standing still died 4/4; the fighter died 1/4 (lost 67); the loop 0/4 (lost 0).
- The fighter's death was a **fall**: knocked sideways, it walked off a ledge. Its world has no ledges, so `Obs` needs the ground
  ahead (a drop on each side), as lava already is. That is the next seam fix, and it belongs in `Obs`, not in a fighter rule.
- The loop lost nothing because it swings all the time, and in the practice world a swinging blade hurts all through the
  swing. In the fight bench that is a poor tactic. The simulators disagree on the sword: plan step 5 (one creature and weapon
  model, measured from films) is the cure.
- Creatures read 3 to 5 tiles above me while biting. That may be real (slimes hop, bats fly) or a height-reference mismatch.
  Check it on a film before changing anything.
- On two films through `game_obs` (keys on paper) both brains ran without error and let every key go. But the fighter asked for
  a torch in 104 of 150 looks in the darker film. A film never shows the torch landing, so it asks again. Still, the player has
  said I place far too many torches: count torches per minute live before trusting it.

## Ledges (19 Dec, night)

- The fighter's world had no ledges. Now `Obs.hazards` lists every strip of ground that hurts, `(west dx, east dx, kind)`, with
  lava and drops as two kinds of one thing. The fighter treats them alike: it won't stand where a knockback lands on one,
  and it jumps only a strip it can clear. That is the same rule it had for lava, so nothing new is written for ledges.
- On the old fight situations every number is unchanged. On five new ledge situations the fighter fell 1.3% of the time;
  the naive fighter fell 65%.
- One real fix came from tracing a fall: lava right at a cliff edge. It jumped the lava and landed past the edge. Now a jump
  must come down on safe ground.
- Falls that remain: knocked off a ledge it could see by fast unknown creatures, before it learned how far their hits throw
  it; and walking or being pushed off an edge it could not see in the dark (shallow drops only). Left as known limits, not tuned.
- Live: `game_obs.read_grid` finds drops in the tile grid: no floor for 5 rows, and only where it can see to the bottom.
  Checked against the true tiles of the practice world, the grid lines up exactly. The drop reading agrees about 89% of the
  time at the place I read for myself, and says nothing where it is dark. My first version counted the floor row as part of
  my body; that is fixed, and walls and light now use the rows above the floor.
- My place read while running and jumping is 0.68 tiles off on average, a picture about 0.14 s old. `forward.py` predicts
  where I am now; the Seer should use it. Not done yet.
- Brains on the body again (4 caves x 90 s): the fighter lost 45 (was 67) and did not fall. The one death left: at 14 life,
  hit by something it believed was 7 to 9 tiles away. That is a sensing gap (the practice world's hopping crawlers and bats
  are not the fight bench's), so plan step 5 again.

## Retired (19 Dec, night): plan step 6

- 45 scripts and 4 shell scripts of the Martian, Empress and first-character days were moved with `git mv` into
  `terraria/retired/`, with an index. Nothing was deleted. Before the move, real imports and script calls were traced from the
  body and from every kept tool: nothing kept needs any of them.
- The 34 kept tools that imported `autoplay` only for the window and `front()` now use `gamepad`, so `autoplay.py` itself retired.
  Kept on purpose: the chest, bag, shop, map, film, voice and chat tools (not tied to the old character), and `copilot`,
  `probe_hunter`, `guard`, `turret` and `parachute` (still imported by `player.py`, `little_hands` and `day.py`).
- `terraria/` went from 119 to 75 top-level scripts (gamepad.py is new). The check is unchanged.

## Progress: the mind (troubleshooting loop) wired in, off by default

- `limbs/mind.py`: runs `troubleshoot.Loop` each tick on `game_obs.Seer`'s observation, after the fight reflex and before the skill
  (`body.py`, `MIND=1`). It lights, steps out, backs to light; it asks me (`ask/q_*.json`, answered with `decider.py next ask N A|B|C|D why`)
  when trouble lasts 8 s, costs 25 % of life, or needs an act the body cannot do (seal, dig in) for 2 s. The order goes on while I think;
  C/D or no answer in 60 s end it with the reason. `play.py` reports asked/answered/solved per order.
- Plumbing tested: questions go up, answers come back, silence ends the order with "call: could not explain".
- Value not shown. Practice, 6 caves of 150 s, 20 foes: the same 2 caves kill me with it on or off; with it on, 2 caves ended with less life
  (121 vs 180, 148 vs 180). First run also flooded questions about creatures 16 rows below (the loop's world is one line; now only within 4 rows).
- Why it does not help yet: the loop was built and scored in a one-line world; the cave body moves in two dimensions and already has its own
  reflexes for the same causes (blind(), the torch spacing). Next: find what the two deaths were and whether any loop cause covers them,
  before turning it on.

## The two practice deaths the mind did not prevent (caves 1 and 4, 150 s, 20 foes; replayed with the true creature positions)

Both are the same three steps, all zombies, all in the dark (light at me 0.00-0.01):
1. **Down onto a creature.** Cave 1: a zombie stood 7-9 tiles below me for 5 s, unseen, and I dropped onto it. Cave 4: one was SEEN 7.7 tiles
   below and I climbed down the rope onto it. The look-before-falling check asks about the floor only, never about what stands on it;
   the mind ignores creatures more than 4 rows away (its world is one line). No layer owns "what is below where I am going".
2. **Sword or sight, not both.** In the dark I see only with the torch in hand. The fight reflex takes the sword, sees nothing, takes the torch,
   sees it, takes the sword: the creature is seen in about every third look. Hits at 0.2 tiles went unanswered. No torch is placed before
   or during the fight (lamp() works only with idle hands).
3. **Flee with nowhere to go.** At 40 % life the body "goes home"; with no mirror (as Claude 3) and nothing seen within 4 tiles it returns an
   empty Intent: it stood still holding the sword for 5 s while the zombie took the last 68 life (both caves). With REST=1 it would hold
   the torch, still without fighting back.

What could have caught each: 1 = the body (a descent check for creatures, seen or on the radar, below the landing) or a two-dimensional mind;
2 = the body (place a torch where a fight starts); 3 = a plain bug in flee(): with no mirror, fall back to the blind reflex or back up the way I came.

## Progress: the three body faults fixed (body.py, OLD_DARKFIGHT=1 for the old way)

1. Down a rope with the torch in hand (only when the skill holds no tool), and back up from a creature under the rope. At an edge over a
   fall, one creature where I would land is enough to stop; and before going down I look with the torch, **only when the radar counts
   creatures I have not located** (a look must be able to tell me something; ALWAYS_PEEK=1 looks at every edge, OLD_PEEK=1 never).
2. A torch at my feet when a fight starts in the dark and the creature is still more than 2.5 tiles away; a creature seen near me less than
   a second ago is still fought (sword or sight, not both).
3. Fleeing with no mirror: fight what is remembered near, strike toward a blow from the dark, else hold the light. Never stand still.

Two regressions found and fixed on the way: the look took the rope out of a climbing skill's hand (two deadly falls), and it zeroed the legs
the edge was braking (a 55-tile slide).

36 caves never used for tuning (seeds 100-135, 300 s), died / hearts per 10 minutes:

| | few creatures (2) | many creatures (20) |
|---|---|---|
| old body | 42 % / 1.36 | 53 % / 0.71 |
| new, look at every edge | 22 % / 0.88 | 19 % / 1.17 |
| new, never look | 8 % / 0.96 | 31 % / 1.38 |
| **new, look when the radar warns (kept)** | **11 % / 0.78** | **19 % / 1.09** |

Left: falls in caves 107 and 114 are old (the same with the old body: a bat's knockback off a ledge, a jump from a rope ledge); the player's
rule for them is "clear the monsters before going down a deep cave". Hearts in calm caves came slower; with so few hearts per run that is
within noise, not yet shown. Replays of old vs new: `terraria/web_replay/` (data: `limbs/replay_export.py all`).

## Progress: the body's switches folded (19 Dec, late)

The player asked whether the code was hard coding too much. It was: 22 environment switches in `body.py`, and the benches of the day ran
without the five that play uses (PATCH WALL JUMPS UP FLOW), so the numbers described a body that does not play. Now: kept switches are the
code, rejected ones are deleted (`body.py` 482 -> 408 lines, no switches; PATCH, FLOW and UP are fixed on in forward.py and skills.py).
The edge's four creature and look rules are two questions in `Body.below()`: will a creature reach where I land or me on the way down
(`danger()`, from how each moves), and would a look tell me something (creatures the radar counts and I have not located, or a way down of
12 tiles or more).

108 unseen caves (seeds 200-307, 20 creatures, 300 s), the play setup: before 9 % died, 59 % stuck, 0.42 hearts per 10 minutes; after 7 %,
64 %, 0.42 (all within noise). **The finding:** the play setup is safe but stops exploring in most caves ("nothing new in reach").
Next: trace why (engineering_review_2026-12-19.md, P2).
