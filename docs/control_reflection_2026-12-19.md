# The control system, reflected (19 Dec, after quiz 3 night 1)

The player: "information gathering also works at the same level because it helps you to lower down probability for wrong
diagnosis and fixing the wrong problem. torch for example, is one of the means." And their way with the slime: something is
hitting me even if I did not see it; pull out first, find the target again, then kill or go away. At night, light to see what is
hitting me and whether the place is safe.

## What my loop does now

sense -> one belief (seen / not seen, binary) -> act on it -> on a missed outcome, check one fixed thing (sword lit, pick lit).
- "Not seen" is taken as "not there". Nothing in the loop says "I do not know".
- When two senses disagree (life falls, the eyes say no foe), the loop believes the eyes and goes on: death 64 (swung at
  nothing for 25 s while life went 5 hearts to 0), 66 (slime on my head), 67 (zombie on me counted as killed).
- No action exists whose purpose is to learn. A torch is a trail or room light, never a question I ask the world.
- My own diagnosis afterwards repeats this: I named the part that misread, patched it, and moved on: still blind at the root.

## What it should do

1. **Keep the doubt.** The state is a guess with a weight, not a fact: "a foe somewhere left, likely; unseen".
2. **Contradiction = I am in the dark.** Life falls but no foe seen; dig held but nothing mined; a kill but still hurt: the
   senses disagree, so my picture of the world is wrong. That outranks the task.
3. **Then gather, before acting:** pick the cheapest move that best splits the likely causes, and that also lowers the danger:
   - hit, nothing seen: **pull out** (step away from the side the knockback came from). Distance takes me out of its reach AND
     makes it visible: a foe on me or under my pointer comes out of the blank. Then look.
   - dark: **light** (torch in hand, or one on the wall) to see what is there and whether the place is safe.
   - tool gives nothing: look at the exact spot in the picture before any theory.
4. **Then act on what is now seen:** kill it, or leave if it cannot be killed here (above me, too many, too strong).
5. **Check the outcome with a second sense:** a kill is its bar gone AND no more hits; a dig is depth AND blocks.

The same loop at every level: reflex (pull out, 0.2 s), skill (relight, find, fight or leave, seconds), plan (is this
place safe, is my strategy right, minutes). At each, information is an action with a value: the chance of a wrong diagnosis it
removes, against its cost in time, torches or risk.

## Next in code (not built yet)

- Reflex in every skill: life falls with no foe in sight -> stop the task, step away from the knockback side, light if dark,
  look; resume only once the hitter is seen and dealt with.
- duel.py: a "foe on me" is not swung at blindly: pull out first, then re-find it.
- tunnel and shaft: a torch on any stop, so the next look sees.

## Checked in simulation (`limbs/scenarios.py`, `limbs/reason.py`; results in `limbs/bench/scenarios_2026-12-19.txt`)

17 scenarios, 100 runs each, each with a TRUTH (the right diagnosis). The world knows everything; the reasoner gets only what my
senses report live (red damage number, push, life reading, creatures in light and outside my body and pointer blanks, light).
Three reasoners: `Old` (how I reasoned today), `New` (the design above), `Revised` (after the simulator showed New's faults).
`python limbs/scenarios.py trace NAME SEED old|new|rev` prints every step: what was sensed, the diagnosis, the action, and the truth.

| | Old | New | Revised |
| --- | --- | --- | --- |
| deaths: dark bat without torch, hot floor, night zombies, archer | 95 %, 100 %, 47 %, 0 % (84 life lost) | 7 %, 0, 0, 100 % | 6 %, 0, 0, 0 (28 lost) |
| situations mostly diagnosed right first, of 17 (two truths widened after review: a slime seen after the hit, a bat seen after lighting) | 8 | 17 | 17 |
| night tunnel, foes from my open shaft | 32 life lost | 0 (sealed the road) | 0 |
| tool gives nothing | 26 s of retry and guessing | 7 s (looked first) | 7 s |

### What the simulator showed about MY reasoning (New), and the revisions

1. **No memory of tests.** Archer in the dark: hit, pull out, nothing follows, back to work, shot again, six times, the same
   diagnosis each time; died every run. A hypothesis that was tested and failed must stay refuted, and unexplained hits from one
   side must add up. Revised: "on me" refuted after a pull-out with nothing following, then "remote shooter": wall that side.
2. **No object permanence.** A foe out of sight for one look (8 % of looks) became "nothing hostile". Revised keeps what was
   seen in the last 2 s. Cost found: about 3 swings at a foe already dead; memory must also be released by evidence.
3. **No context prior.** Night surface, three zombies seen one at a time: never "too many", and I walked toward shapes in the
   dark. Revised: night on the surface and anything coming = dig in now; never walk toward something I cannot name.
4. **My own pointer hides my target.** Aiming 2.5 tiles past it put the pointer where the knockback throws it. The swing only
   needs the right side: point below the floor on that side.
5. **Rules need budgets too (adversarial scenario).** "Let the unnamed shape come into the light" waited 20 s on a statue.
   Revised: it has 2.5 s to show it is coming; then carry on and keep it in view.
6. **Default hostile is wrong.** New struck a statue 55 times: everything not on a short harmless list was a foe. Revised: a foe
   must show it: a known hostile kind, it hurt me, or it came at me by its OWN motion.
7. **I cannot tell its motion from mine without my own place.** Distance shrinking as I walk looked like it coming. Revised
   tracks things in world places (my place from the Feel sense + offset).
8. **A wall needs time.** Sealing with a zombie 2.5 tiles off put it on my side (they walk through me). Seal only beyond 3 tiles.

### Known weak spots (not fixed)

- Hot floor: when the push is not sensed (dark, 20 %), a burn looks like a hidden foe; a third sense (the glow under me, hits
  tied to a place) would split them.
- (fixed) The bat-in-the-dark "right" score was 0 % for New and Revised only because they light up before any hit and see the bat:
  that is the intended behaviour, and the truth label is too narrow.
- I wrote both the scenarios and the reasoner, so they share my blind spots. Scenarios 15-16 were made to break my rules and
  did (points 5-8). More of those are worth more than more of the others.

### What the live body needs before Revised can run on it

Senses it uses that do not exist live yet: the red damage number over me (the second sense of a hit), creature names (hover
text) or "unknown", my own place every look (Feel, which needs looks under 0.5 s apart). Existing: life, push (Feel), light
(`light.py`), creatures (`player.Tracker`).

### The quiz page (`docs/scenarios_2026-12-19.html`, built by `limbs/scenarios_export.py`)

25 questions in four levels: reflex (under a second), skill (seconds), plan (tens of seconds), goal (minutes to an hour). 17 are
simulated: answer from what my senses reported, then see Old / New / Revised, the truth, a "what should I do" question graded by
the outcomes over 100 runs, and a replay (what I sensed vs what was true). 8 are real failures from the death log and notes,
with what I concluded at the time, how the real cause was found, and the cure. The simulator covers only reflex to plan level;
goal-level reasoning has real cases only.
