# Literature review, 17 December 2026: slow brain, fast body

Numbers in [brackets] point to the source list. "Inference" marks my own conclusion. Nothing here was tested by us.

## 1. Slow planner over fast controller

**What worked: a goal with its own ending conditions, held by a fast loop that never waits.**

- Closest to us is JoyTwin [1]: real-time 3D games, planner about 6 s per turn, executor 2.6 times a second. The planner sends a goal, the
  extra actions allowed, a "done" condition and a "help" condition. Every order has a version number; actions from an old version are thrown away
  (1.9 % of them). "Done" or "help" counts only after two equal reports in a row. With the same planner it won 20 of 28 pairings
  against a one-loop harness (lost 6). No ablation; own benchmark.
- Delay alone does the damage. ROAR [2] added delay to one model: score 0.33 at 0 ms, 0.29 at 250 ms, 0.18 at 1 s, 0.12 at 3 s.
  In Orak [3], StarCraft II (hard) went from 75-100 paused to 0 in real time for all three models (20-99 s a step).
- A planner alone acts on old pictures: under time pressure its score fell from 0.92 to 0.05, with a fast thread beside it only from 0.90 to 0.58 [4].
- Robots use language (Hi Robot [5]: high level about once a second, low level 50 Hz) or a learned vector (Helix [6]: 7-9 Hz over 200 Hz).
  Helix is a company post without success rates.
- Real-Time Chunking [7] stays stable with 200 ms extra delay, but only fits diffusion and flow policies.

**Missing:** no controlled comparison of goals, parameters, language and vectors. I did not open GR00T N1 or pi0.5.

## 2. From simulation to the real thing

**Match the real delay and dynamics first, then add measured reading errors. Random noise does not repair a wrong model.**

- Quadruped [8]: without a correct motor model or without simulated delay, controllers "do not work on the real robot". Random pushes on
  top of the poor simulator did not save them. Randomisation costs peak performance; the authors say use it only when necessary. Fewer inputs transferred better.
- Robot hand [9], median successes in a row on the real robot: 13 with everything, 0 with no randomisation, 2 without physics randomisation,
  2 without unmodelled effects (a group that includes action delay). Leaving out observation noise was unclear with motion capture
  (8.5), but clear with **camera** input: 11.5 down to 3.5.
- Smash Bros agents [10]: more delay (steps of 50 ms) clearly lowered learning speed and final reward.

**Measuring it:** run the same policies in both worlds, then compare rankings (Pearson r, and MMRV, which punishes wrong order).
SIMPLER [11]: r = 0.92 with matched visuals against 0.31 for offline error; better matched control also improved the ranking.
But ranking is not level. BT-Agent [12]: only 57 % (168 of 293) of successes in a text world were also successes in a physics simulator with
sight and motion, while 89 % (168 of 188) held the other way. **A cheap simulator is a good filter and a poor proof.**

**Weak:** [8], [9] and [10] concern learned policies. I found no controlled study for hand-written skills in a game.

## 3. Skill libraries

**Checking the result is well supported. Tracking success per skill is plausible, with thin and recent evidence.**

- Voyager [13] keeps a skill once a second GPT-4 agent confirms the task. Without this check, items found fell by 73 %.
  I found no success tracking after a skill is stored.
- Ratchet [14] scores and retires skills. With a floor of 100 trials it gained +0.33; retiring early (20 trials, stricter threshold) ended
  at -0.02, below no skills at all. Coding tasks, one model.
- Behaviour trees with a vision model [15]: checking only **before** the action caught 31 % of failures; watching **during** it
  caught 100 %. Only 16 recorded failure cases.
- Trial counts [16]: separating 56 % from 92 % success took about 17-23 trials; a 9-point gap would need about 500. Testing "until it
  looks good" inflates false success.

**Missing:** no clean test of "same skills, with and without a success book" on a real-time body.

## 4. Reflection and reward

**Reflection helps when something outside the model says what went wrong. Without that it is neutral or harmful.**

- For: Reflexion [17] solved 130 of 134 household tasks with environment feedback, and added 8 points over plain memory of the last try.
- Against, same paper: no gain in WebShop, which needs exploration; and below plain GPT-4 on one code set (77.1 against 80.1), where its own tests
  passed wrong code 16 % of the time.
- Self-correction without feedback lowers accuracy: GPT-4 on maths 95.5 to 91.5 to 89.0. With the true answer as a signal it rises to 97.5 [18].
- "Honest Lying" [19] read Reflexion logs: in 32 % of household tasks the reflections kept repeating; none of 121 named the right object.
  Taking facts from the log by program raised that to 86 %, but solved only 3 of 16 stuck tasks (2 of 16 without memory). Old model, small sample.
- Self-written rewards: Eureka [20] beat human rewards on 83 % of tasks, but a fixed outside score chose the winners. Without
  detailed reward feedback it lost 28.6 %. On a real robot, the plain Eureka reward gave 0.0 m/s against 1.32 for the human one; with safety
  terms and tuned randomisation, 1.66 on average [21].

## 5. LLM agents in long games

**The harness often matters as much as the model; navigation tools and controlled looking have the best evidence.**

- PokeAgent [22]: frontier models with no harness had "effectively 0%" task completion. Failures: false facts that stay in memory,
  swinging between goals, holding a bad plan for hours, thinking while the situation moves on.
- Continual Harness [23]: most of its gain came from the skill library, mainly path-finding (BFS and A*). **Most written skills were never
  used**, as were most memory entries. One agent repeated the same failing call 842 times.
- GameStation [24] has 12 **Terraria** tasks, including "reach 160 life with life crystals" (1,800 s of game time) and the Eye of Cthulhu.
  Its clock pauses while the model thinks, so it is easier than our setting. Its harness gained 23.7 points over another in Terraria.
  Ablation over all games, sensorimotor score: 77.9 full, 66.4 without choosing when to look, 68.5 without its own memory, 58.8 with no harness.
  I could not reach the Terraria scores per task.
- Reflection is mixed [3]. GPT-4o: Minecraft 0 to 50, but StarCraft 50 to 0 and Stardew Valley 34.5 to 15.6. Together with planning: 100 and 81.4.

**Contradiction:** memory was mostly unused in [23] but clearly useful in [24]. **Missing:** no published agent plays Terraria on a live clock, as far as I found.

## What this means for our design

Ordered by value.

1. **Give every order an ending and a number.** Brain to body: goal, limits (life, time, area), done-if, call-me-if, version. The body drops
   anything from an older version and keeps the last valid order while the brain thinks. The "let go after 0.3 s of silence" rule must watch the
   *skill*, never the brain, which is silent for 10 s by nature. [1][4] *Sure: high on the principle, medium on the details.*
2. **Build map and path planner (d) before more skills.** It is the one component with a measured large share of the gain. Start with walk, rope and
   dig as moves of one planner. [23] *Sure: medium; Pokemon is a grid without falling or a live clock.*
3. **Measure the delay from screen to key effect and put it in the simulator (c) first**, with its spread. Then match walking, jump and fall
   against recorded play. Only then add errors. Replay the **real** mistakes of the ground reader (blood moon 92.7 %, around me 91.1 %):
   they come in patches (inference), so independent random tiles are too kind. [8][9][10] *Sure: high for delay, medium for error patterns.*
4. **Simulation may reject a skill, never approve it.** Run hundreds of trials there, then keep simulated and live success side by side for each skill.
   If their ranking disagrees, repair the simulator before the skill. [11][12] *Sure: high.*
5. **"9 of 10" is too weak a gate.** 9 of 10 fits a true rate anywhere from 55 % to 99.7 % (95 % interval), and a 70 % skill passes 15 % of the time
   (my calculation). Use it as entry on probation, fix the number of tries beforehand, and keep counting in play. Being 95 % sure of 90 % takes 29
   successes without a miss. Do not drop a skill after a few failures. [14][16] *Sure: high on the statistics.*
6. **A precondition is not enough, and a skill must not mark its own homework.** The body checks progress during the skill (position, tiles, life) and
   confirms "done" from the world, not from the skill's word. Same action and same result three times: stop, blocked. [13][15][23] *Sure: medium to high.*
7. **Fix the brain's reward (e) outside the brain.** Count only what the game shows: hearts, armour, bosses, new area. Do not change the formula during
   or just after a session. Add milestones (crystal seen, reached, smashed), since strength alone is too rare to learn from. For skills, success rate
   alone rewards easy tries: also log tries refused, seconds and life lost (inference). [20][21][24] *Sure: medium.*
8. **Waste of time, or wrong:**
   - Free-text reflection as the engine of improvement. Each lesson needs a log line as evidence and one change, then a rerun of the failed case
     in the simulator. A lesson without a test should expire. [18][19] *Sure: high that ungrounded reflection fails; medium that this cure works.*
   - A wide skill library, or an automatic retirement system, now: we have too few tries. [14][23] *Sure: medium.*
   - Wide randomisation "to be safe": it makes skills timid. [8] *Sure: medium for hand-written code.*
   - The older review's use of Real-Time Chunking for our action queue. The method does not fit scripts; a closed-loop skill
     replaces the queue. [7] *Sure: high.*

## Sources

All opened; none read as abstract only. Read through a web reader that extracts and quotes; figures and some tables were not visible.

**Full text:** 1 JoyTwin 2612.07498. 2 ROAR 2610.24282. 4 Real-Time Reasoning Agents 2511.04898. 5 Hi Robot 2502.19417. 10 At Human Speed (action delay)
1810.07286. 12 BT-Agent 2610.13862. 13 Voyager 2305.16291. 14 Ratchet 2605.22148. 15 Failure handling with behaviour trees 2503.15202.
17 Reflexion 2303.11366. 18 LLMs Cannot Self-Correct Reasoning Yet 2310.01798. 19 Honest Lying 2605.29463. 22 PokeAgent Challenge 2603.15563.
23 Continual Harness 2605.09998.

**Full text, part not reached:** 3 Orak 2506.03610. 7 Real-Time Chunking 2506.07339. 11 SIMPLER 2405.05941. 16 Is Your Imitation Learning Policy
Better than Mine? 2503.10966. 20 Eureka 2310.12931 (limitations appendix missing). 21 DrEureka 2406.01967. 24 GameStation 2612.05164 (Terraria table missing).

**Method and ablation sections only, read directly:** 8 Agile Locomotion for Quadruped Robots 1804.10332. 9 Dexterous In-Hand Manipulation 1808.00177.

**Company post:** 6 Helix, figure.ai/news/helix. All other numbers are arXiv IDs.
