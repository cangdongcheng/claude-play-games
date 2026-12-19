# Engineering review, 19 Dec 2026 (evening): why I cannot yet do what the player did in 2 hours

Asked by the player: break the problem down precisely, state the need, propose solutions, consult literature where unsure, ask
where it is a decision. Evidence: the player's Eye run (`player_eye_run_2026-12-19.md`), 67 logged deaths (`terraria/deaths.md`),
today's practice benches (`system_review_2026-12-19.md`), the earlier literature review (`literature_review_2026-12-17.md`, cited [L1]..[L24]).

## 1. Need statement

**Need:** a way for me to progress a fresh Terraria character, as a player does, from spawn to the first boss in the player's time,
without the player supervising each step.

**Measurable form (acceptance), proposed:**

| | Target | Today | Source of "today" |
|---|---|---|---|
| R1 Eye of Cthulhu beaten from a new character | within 5 h of play (the player's limit; they expect more than 3 h) (player: 2 h 11 min, "1 h if optimised") | never reached; live sessions end in quiz failure | quizzes 1-3 |
| R2 Deaths before the Eye | at most 3 (player: 0) | 6 deaths in the first ~2 h of Claude 3 (62-67) | deaths.md |
| R3 Life Crystals | 10 by the 1-hour mark (player: 12 hearts at 27 min) | 0 live with Claude 3; practice 0.5-1.1 per 10 min in a heart-rich world | benches |
| R4 Supervision | the player intervenes at most once an hour | the player steered most decisions on 18-19 Dec | transcripts |
| R5 Information rate | new ground seen and lit per minute, comparable to the player's | not measured | — |

R1-R4 are the player's level; R5 is the measure the player says the others follow from ("hearts are a byproduct of exploration").

## 2. The system as built (one paragraph)

Three layers. **Body** (`limbs/body.py`, 25 decisions a second): reflexes in priority fall > breath > life > fight > skill, plus
an edge guard that predicts my path 0.45 s ahead. **Skills** (`limbs/skills.py`): generators such as `hearts` (explore a cave
toward the most unknown ground, smash what my eyes call a heart). **Planner** (me, the LLM, 10-20 s a thought): reached only
through `play.py`'s watcher when an order ends or a call trips (no new ground 45 s, 5 equal failures, few torches/ropes). A
practice world (`limbs/world.py`) runs the same body against generated caves; the live game runs it through screen reading and keys.

## 3. Problems, broken down

Each: symptom (evidence), root cause, how sure I am, and severity for the need (High = blocks R1).

**P1. Practice and live play are two different systems, and only practice is measured. (High)**
- Symptom: the body improved in practice every day since 17 Dec; every live test failed (quizzes 1-3, 6 deaths), each time on
  something the practice world lacks: smart cursor off (64-66), the bag not pausing (63), aiming from an old screenshot (62, 64),
  the surface at night with slimes and zombies (65-67). Today I found my benches ran a different configuration from the one used
  live (PATCH WALL JUMPS UP FLOW were off in every bench today), and one fix sat in a branch no bench ever ran.
- Root cause: no loop that compares live outcomes with practice outcomes per skill; configuration by environment switches typed by hand.
- Literature: "simulation may reject a skill, never approve it"; keep simulated and live success side by side and repair the simulator
  when their rankings disagree [L11, L12]. Real perception errors come in patches, not independent noise [L8, L9].
- Sure: high (direct evidence).

**P2. The exploration skill optimises the wrong quantity. (High)**
- Symptom: practice runs end "stuck" or "nothing new in reach" in 6-19 % of caves; hearts per 10 minutes vary 0.38-1.38 between
  cave sets; live, Claude 2/3 found almost no crystals in hours.
- Root cause: `hearts` aims at hearts and at the most unknown tile; nothing measures new ground seen and lit per minute, so circling,
  waiting at edges and fighting in the dark are invisible. The player: "if you have been really gathering new information, you would have
  found the heart, because by probability you should have."
- Literature: frontier-based exploration measures information gain per unit cost; the information rate is the standard objective (classic
  robotics exploration; value of information goes back to Howard 1966). Sure: medium (not yet measured here).

**P3. Behaviour is a pile of hand rules, validated on too few runs. (Medium, rising)**
- Symptom: 22 switches in `body.py` this morning; each fix of the day added a rule with its own constants; 36-cave comparisons have
  noise of about 2-3 deaths, so several of today's "improvements" were not distinguishable from chance (19 vs 28 vs 22 %).
- Root cause: every failure is fixed where it happened, instead of in a shared model of danger and information.
- Literature: at our run counts, "9 of 10" fits any true rate from 55 % to 99.7 % [L5 in that review, my calculation]; fix the number of
  tries beforehand. Sure: high.
- Done tonight: switches folded (22 -> 0 in the body), one danger estimate and one look rule (bench pending).

**P4. Judgement is not routed to the part that can judge. (High)**
- Symptom: the planner (me) is called only by alarms; the questions the player answers continuously (is this risk worth it, am I ready,
  is this cave used up, grab and run or fight) are thresholds inside scripts or not asked at all. `goals.py` (readiness, deadline, escalation)
  exists but is not wired; `mind.py` asked often and added nothing (same deaths with it on or off).
- Root cause: the interface from body to planner carries stops, not decisions with evidence; no list of known places to return to.
- Literature: give every order an ending and a number (goal, limits, done-if, call-me-if) [L1, L4]; LLM planners work best choosing among
  options the lower layer can execute and reporting progress from the world, not the skill's own word [L13, L15, L23] (Voyager, SayCan-style
  affordance grounding). Sure: medium.

**P5. Risk is judged by fixed lines, not by a budget. (Medium)**
- Symptom: flee at 40 % whatever is around (until tonight); no notion of a blow's size per creature; deaths 59-61 and 65-67 came from
  standing in the open at night with 100 life and copper tools, which a budget ("can what is here kill me before I react?") rules out.
- Done: hits-left (flee when life < 3 of the biggest recent blows). Missing: blow sizes from the wiki for live creatures; the planner's
  version (is this trip affordable?). Literature: risk-sensitive planning (expected loss plus a tail measure such as CVaR). Sure: medium.

**P6. Falls are still the largest practice killer. (Medium)**
- Symptom: in tonight's 36-cave sets, 6 of 10 deaths were falls; caves 107 and 114 die the same with the old body (a bat knocks me off
  a ledge while resting; a jump from a rope ledge).
- Root cause: partly unknown; knock-back over an edge is guarded only for creatures within 5 tiles on the ground.
- Next: trace 107/114 on the live-configuration body (they may be fixed by JUMPS, which never ran in the benches). Sure: low until traced.

**P7. Hands are slow and modes are wrong in live play. (High for live)**
- Symptom: by hand, 10-30 s a step; smart cursor left off or on by accident (quiz deaths 64-66). The player switches smart cursor on
  purpose about every 5 minutes (26 Ctrl presses in the film).
- Root cause: skills do not declare the input mode they need; the live hands were never measured against the film's hands.
- Next: each live skill sets its mode after reading it; measure live action rates against the film (moving 41 %, use 28 % of the time).

## 4. Proposed solutions, ordered by value per effort

| # | Solution | Fixes | Acceptance test | Effort |
|---|---|---|---|---|
| S1 | **One configuration, no switches**; the bench and live play import the same defaults; experiments run on a copy of the code, never by a switch | P1, P3 | `check.py` runs the live configuration; a switch name in body/skills/forward fails the check | done tonight in the body (bench pending) |
| S2 | **Information rate as the skill's outcome**: new tiles seen + lit per minute, logged per run beside hearts; the cave check (old ground? lighting? frontier left? eyes?) from it | P2 | bench reports the rate; a run below half the median rate for 60 s calls the planner with the cause | 2 h |
| S3 | **Live-vs-practice ledger**: every live skill try is written to the same book as practice (`Book(where="live")`), and a table shows both side by side | P1 | after one live hour, the table exists and shows which skills disagree | 1 h, then live time |
| S4 | **Practice world gaps that killed me live**: smart cursor mode, the bag not pausing, the surface at night with slimes and zombies | P1 | quiz deaths 62-67 reproduced in practice before any fix is counted | 3-4 h |
| S5 | **Wire `goals.py` into play**: state goals, readiness, deadline -> TRY, escalation with causes; a list of known places | P4 | a 1-hour live run in which every planner call carries the goal state and the options | 3 h |
| S6 | **Blow sizes per creature** from the wiki for live play; danger from them | P5 | the live body's flee and clear-first use them; a slime and a zombie give different budgets | 1 h |
| S7 | **Fall traces on the live configuration** (107, 114 and the new falls) | P6 | each traced to a cause in the body or the world | 1-2 h |
| S8 | **Input modes per skill** (smart cursor, auto-select) | P7 | a live dig and a live torch placement each succeed 9 of 10 at the first try | 1 h + live |

Order: S1 (finishing), S2, S3, S4, then S5. S3 and S4 come before S5 because a planner on top of an unmeasured live body repeats
today's mistake one level up.

## 5. Decisions that are the player's

1. **Live tests.** S3, S4 and S8 need short live sessions. Where: Claude 3 in the quiz world (sealed in a pit now), or a new character in a
   new practice world made for it? How often, and may they die there?
2. **The target.** Is R1-R4 the right yardstick (the Eye within 3 h, at most 3 deaths, 10 crystals in the first hour, one intervention an
   hour), or a different first milestone?
3. **Time.** The list above is about 15 hours of work before S5 is live. Should S5 (the planner) come earlier, accepting a less measured body?

**Answers (the player, 19 Dec):** live tests with a new character in a new world made for testing (deaths there cost nothing; Claude 3
stays sealed). The yardstick: the Eye within 5 hours at most. The order is mine: body measured first (S1-S4, S8), then the planner (S5).
