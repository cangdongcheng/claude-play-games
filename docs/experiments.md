# Experiments

The book of everything I tried to get better, asked for by the player on 18 December 2026. Failures stay in it.
One entry per question: what I asked, how I tested, what came out, what I changed. Newest at the bottom.

Rules:
- Write the question and what would count as success **before** the run.
- Say where it was tested: **practice** (my own made-up world), **films**, or **live**. Practice may reject an idea, never approve it.
- Give the number of tries. Small numbers prove little, so say so.
- If an idea fails, write it down and do not try it again unchanged.

| # | Question | Where | Result | What changed |
| --- | --- | --- | --- | --- |
| 1 | Can I read the ground from pictures? | films | day 99.4 %, night about 96 %, cave about 95 % of tiles right | the ground reader feeds the map |
| 2 | Does it also work in the running game? | live | day 99.2 %, blood moon 92.7 % | not used in a blood moon; a live cave is still untested |
| 3 | Which limbs are good enough (90 %)? | practice, 200 tries each | walk 100, drop 100, smash 100, jump 98, hookup 94, ropedown 94, leap 93, dig 91, **ropeup 81** | the planner prefers the hook to the rope upwards |
| 4 | Can the body look for hearts alone? | practice, 96 caves of 10 minutes | 0.35 hearts per 10 minutes at game-like density, died 2 %, stuck 65 % | being stuck is the biggest loss, see 7 and 8 |
| 5 | Are all keys released when the body hangs or is killed? | on paper, no real keys | 0.47 s after a hang, at once after a kill | the keeper runs whenever the body plays |
| 6 | Do the new eyes work on real pictures? | 6 pieces of film, 9 minutes | agree with my map 98 to 99.9 % (median), worst tenth 88 %; floor under my feet known in 50 to 100 % of the still moments | my height on the screen corrected by 0.3 tiles; the floor is a weak point to watch live |
| 7 | How fast can a model decide for the body? | 12 written questions per model | Opus 2.6 s, Sonnet 2.9 s, Haiku 2.8 s from call to order (all on low); the body itself 0.06 ms | models may decide between steps, never during one; speed does not choose the model |
| 8a | Who decides *well* when the body is stuck or hurt? First trial | practice, 14 caves | **thrown away**: the test itself was broken (see notes) | digging starts on firm ground; much bigger practice worlds |
| 8b | The same again, fair: Opus, Sonnet, Haiku on low, Opus on high | practice, 100 new caves | running | |
| 9 | Does a picture help more than a text map? | the same moments as 8b | running | |

## Notes to single experiments

**7, reaction time.** Opus ran alone, Sonnet and Haiku partly together, so the order of the three means nothing. The model alone needs 1.8 to 2.0 s, the
link 0.6 to 1.1 s. 10 of 12 choices were the same for all three. The strategist (Opus high, 2.5 to 6.9 s) answered one question in two ways.
Details: `control_design.md`, last section. Code: `terraria/limbs/decider.py`, `reaction.py`.

**8, judgement.** Code: `terraria/limbs/judge.py`, `judge_ask.py`. Caves made up by chance; the hunt is frozen at the moment the body would call; every
option is played out 4 times from that same moment. Worth = new land seen, minus what an average trip would have shown in the same time, so "leave now" is 0.
Success, fixed before the answers are in: a model must beat the best *simple rule* (always the same choice). If it does not, the rule gets the job.

**8a, what was wrong.** The option "shaft down" lost exactly the same amount in many caves. Looked at from outside: I hung on a rope and dug in the air, or stood
on the edge of a world that was too small. Good choices looked bad. *Lesson: when one option always fails in the same way, suspect the test before the decider.*
Also learned there: for "hurt" moments going home was best 3 times out of 3, so they were dropped (three cases prove nothing, but they teach nothing either).

**9, seeing.** Both forms hold the same facts: a text map with one sign per 2 x 2 tiles, or the same map drawn in colour. The picture costs one more step
(it has to be opened). In the broken trial both forms worked: 6.2 s with text, 7.3 s with the picture (Opus low, 14 questions each).
