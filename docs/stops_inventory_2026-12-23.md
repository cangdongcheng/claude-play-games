# Stops inventory, 23 Dec 2026

Method: the live path was read from `terraria/core/live.py`, `step.py` and `loop.py` through their imports (71 files, about 27,600 lines, a few of them tests). live, loop, step, preflight, goalrec, bodies, readers, spine, gamepad, windows, holds, menu_click and powers were read nearly whole; the other files only where a search for refusing, waiting or raising words matched. Triggers, risks and clearing are **read from code** at commit 9df1209; nothing was run. Firing numbers are **counted**: loops from the event logs of 20-23 Dec (282 live loops, film loops left out), `do` calls from the trace logs, dark-guard keys from dark_guard.log. A bout merges firings at most 2 s apart; dN / hN = bouts followed within 60 s by a `dead` / `hit` event. Followed is not caused. Limits: step.py's NOT SENT, the start checklist and the goal intake write no event, so "not logged" is missing, not zero. The logs hold 10 `dead` events, one of them false (23 Dec 10:07:41, life 4). † = the code changed on 23 Dec 11:13 (commit 5c3357f), after the last log: the count is of the old form.

Columns: rounds = separate commands by me; also in = the same rule written again. Within a class the rows go by live firing count.

| # | class | stop; where (line) | blocks | trigger | risk it guards | clears: rounds | visible in | fired live | also in |
|---|---|---|---|---|---|---|---|---|---|
| 1 | SAFETY | **dark guard** `Dark`; gamepad.py:check (358), _kb (396), _me (412) | key-down / click of every action needing sight (walk, dig, attack, right click, throw, grapple) | black share round me >= 50 % and lit share on me < 10 % (newest grab, cached .4 s) | "three live runs walked, dug and fought at night with no torch" (deaths 70-71) | light on me; a hit opens 5 s; `dark=WHY`; defence and breath meter pass; self-opens 10 s after 3 refusals in 6 s + a torch tried. 0-1 | events `body refused`; dark_guard.log | 432 (17 bouts); d2 h4 † | preflight.check (386-408); holds._told_dark; Descend._light, Go._lamp (own cuts .45/.16); units.Open (502); world.py:old_guard_refuses (85); dark_sim.py |
| 2 | SAFETY | **stop order** `frozen: stop`; loop.py:_apply (790) from live.py:run_loop (1211-1222) | the whole game (parked) at the end of every loop, so between every two steps | any loop exit: `send stop`, seconds over, error | "A run never ends with a key down" | the next step: 1 | events | 224; d1 h24 | step.py:run always sends stop (383); `look --park` |
| 3 | SAFETY | **loop time over** `N s over`; live.py:run_loop (1201) | the loop: ends, then the stop order | --for-seconds passed (step.py: (budget + growth) x tasks + 20) | none stated | a new step: 1 | events `loop ended` | 103; d0 h15 | step.py:commands (133) |
| 4 | SAFETY | **go: blocked** `3 jumps, no gain`; holds.py:Go._want (1217) | ends `go` (then `missed before` locks it) | 3 jumps, no 1.5 tile gain, then 1.0 s still | 21 Dec: 3 jumps under an overhang, "pressed on for 6 s more" | a sheet line, else found(why): 0-1 | events `no outcome` | 20; d0 h2 (9 more as tunnel) | Explore (1499); Bridge `BLOCKED` (2501); Ride (1544); agent.walk; loop._stalled |
| 5 | SAFETY | **slow down before a hole**; holds.py:Go._want (1199-1205), _remembered (949) | the walk key while > 4 tiles/s | far line pit <= 14 tiles, or a remembered hole not seen as ground; `wait` <= .6 s with no view | 23 Dec: fell 31 tiles at 8.9 tiles/s; my own pit at spawn | by itself: 0 | only in the outcome's words | 17 walks; d0 h0 (remembered part is newer than the logs) | - |
| 6 | SAFETY | **go: water ahead**; holds.py:Go._water (850), _want (1074-1106) | ends the walk 8 tiles (KEEP) before water | 2 witnesses, 1 twice, or 1 inside a remembered range; not crossed if > 40 wide or far bank unseen | death 86 (drowned) | `cross=WHY`, a sheet line, bridge: 0-1 | events | 16 (4 done, 12 no outcome in 8 bouts); d0 h0 | Explore (1473); Tunnel._legs (1951); Bridge._expect (2222) |
| 7 | SAFETY | **back off and stand after a hit**; holds.py:Go.on_hit (772) | `go`'s legs for up to 15.6 s | a hit, and a reading says the harm is ahead (before 22 Dec night: any hit) | deaths 76, 78: ran into the thing again | by itself, or `fight=0`: 0 | events `task budget` | 16 (9 bouts); d1 h6 | Hold.on_hit (2676); Tunnel._legs (1945) |
| 8 | SAFETY | **holding state did not hold**; loop.py:_end_task (714), _hold (481); holds.py:Hold (2547) | the loop: frozen | `back` fails: mark too far for its 10 s cap (5 of 9), in water 2, hit again 1, walk stopped 1; or an event while holding (2) | "freeze, the last resort"; 22 Dec: `back` walked into the zombies, 100 to 29 | look, step: 1-2 | events | 9 + 2; d1 h2 † | - |
| 9 | SAFETY | **low** at low_at (10 now); loop.py:_watch (762) | the loop: frozen (or the holding state) | life falls to low_at or under; not when started under it | death 80 ("frozen at the third hit, life 56") | found / new loop, or a `low` line: 0-2 | events | 10 as a freeze (23 more answered by an order, 20 Dec); d3 h7 | spine._watch (191), live.wait (513): 5 points lost; Hold.on_hit BLOWS (2689) |
| 10 | SAFETY | **hits** 3 in 15 s; loop.py:_watch (751) | the loop: frozen / holding state | 3 hits within 15 s, no line or order for it | death 80: 8 hits in 27 s on "carry on" | a `hits` line (0), or a new loop (1-2) | events | 8 (one is a single `hit` with no order); d0 h6 | - |
| 11 | SAFETY | **dead: respawn wait**; loop.py:_watch (721), _dead_tick (765) | every key; the task dropped; freeze after 60 s | death text, or all hearts dark 3 looks running | 22 Dec: dead and parked, the respawn timer stood still 3 min | by itself when life reads: 0 | events | 7 freezes (old form) + 3 waits, one on a false `dead` (life 4) | live.preflight (178); start_check (1096) |
| 12 | SAFETY | **go: into water, back out**; holds.py:Go.want (798-821) | ends the walk, legs reversed | breath meter 2 reads (or 3 bubbles), or minimap waist deep 2 reads, > 1 s after the start | death 86 | a sheet line, or found: 0-1 | events | 6; d0 h0. The code's own note calls such reads of 23 Dec false (dry grass) and now asks 2 reads | Explore (1422); Ride (1540); Bridge._fell (2294); Descend (1735) |
| 13 | SAFETY | **too slow**; loop.py:tick (594), live.MAX_DT | the loop: frozen, no line may answer | 5 ticks running slower than .30 s | deaths 73, 74: ticked once a second | a new loop: 1 | events | 5; d0 h0 | - |
| 14 | SAFETY | **menu in the dark**; limbs/menu_click.py through gamepad.check | menu clicks (the bag key is free since 23 Dec) | as dark guard | death 85: the exit to the menu never happened | `dark:WHY` (5 s): 1 when unprepared | traceback; dark_guard.log | 5; d0 h0 | powers.py passes dark:WHY |
| 15 | SAFETY | **go: pit, drop, wall ahead**; holds.py:Go._mark (687), _pit (922) | ends the walk 8 tiles before it | pit > 8 deep or no floor, no lip in jump reach; wall over my jump | death 79 (fall) | leap=, bridge, a line: 0-1 | events | 6 (3 bouts); d0 h0 | Explore (1473) |
| 16 | SAFETY | **senses lost**; loop.py:tick (593); bodies.py:vitals (460) | the loop: frozen | life unread 5 ticks, or the same picture 1.0 s | "one picture for 60 s, two deaths not felt" (73, 74) | a new loop: 1 | events | 2; d0 h0 | - |
| 17 | SAFETY | **go: left the surface**; holds.py:Go._want (1149) | ends the walk | a roof read over a surface walk | none stated beyond "left its route" | a line / new way: 0-1 | events | 2; d0 h0 | - |
| 18 | SAFETY | **descend: water, or a hit**; holds.py:Descend (1713, 1734) | ends the dig | under water, lit water under my feet, or any hit | 21 Dec: "stuck in my own water-filled shaft with 3 bubbles" | a new step: 1 | events | 1 (a hit); d0 h1 | Ride, Explore on_hit |
| 19 | SAFETY | **never two loops** loop.lock; live.py:lock_take (903), lock_beat (921) | loop start; a loop whose lock was taken over | a beat younger than 5 s (30 s while starting) | 21 Dec Journey: every order taken twice | `send stop`, wait: 1 | events, stdout | 1; d0 h0 | step.py:run (321); preflight (258) |
| 20 | SAFETY | **wet gate** `in water ... not started`; holds.py:wet_gate (120) | start of go, explore, ride, bridge | minimap waist deep, 2 reads at the start | 22 Dec: two walks STARTED in the lake; death 86 | `swim=out`: 1 | events | 1; d0 h0 | preflight `in water` (367) |
| 21 | SAFETY | **the game is not in front**; live.py:guarded (1174) | the loop: ends, frozen | another window in front | "the player can always interrupt" | raise it: 1 | events `loop ended` | 1; d0 h0 (58 more only follow my own freeze: parking takes the front) | Live.guard (84); game.mine (207); bodies.front (36) |
| 22 | SAFETY | **the mouse was moved**; live.py:guarded (1176) | the loop: ends, frozen | pointer > 60 px from where I put it | the player's interrupt | 1 | events | 0 | Live.guard (86); game.mine; name_sweep, > 4 px (784) |
| 23 | SAFETY | **one path** `NotEntry`; gamepad.py:entry_check (113) | every input from other programs | program is not live.py, menu_click.py, freeze.py | 20 Dec: runs through day.py skipped the gate | use live.py: 1 | dark_guard.log; exception | 265 lines, none shown to be live: 260 name day.py, the name live.py's selftest fakes | - |
| 24 | SAFETY | **Escape never pressed**; gamepad.py:key (440); menu_click.py (7) | that key | vk 0x1B | Escape is the emergency stop | never | exception | not logged | bodies.VK leaves it out |
| 25 | SAFETY | **did not come to the front**; live.py:raise_game (1686) | loop start (parked again) | not in front .25 s after raising | 20 Dec: the game ran 3.2 s before the first tick | same call again: 1 | events, step output (since 23 Dec) | 0; before 23 Dec stdout only | - |
| 26 | SAFETY | **start checklist** `NOT READY`; live.py:preflight (137), main (1682) | loop start | no window; not 16:9 or < 1280 wide; no hearts or red <= 3; no ground reading in 4 s | none stated; its red > 14 called 4 life unreadable in the 23 Dec quiz | what FAIL names: 1+ | stdout; in step output since 23 Dec; no event | not logged; at least 1 (commit 3b1871e) | senses lost |
| 27 | SAFETY | **second sender**; live.py:second_sender (1621), names (1703), name (1751) | do, seq, wait --front, name, names | a loop's lock is fresh | one owner of the keys | `send`, or wait: 1 | stdout | not logged | never two loops |
| 28 | SAFETY | **nothing to do**; live.py:start_check (1084) | loop start | the first lines hold no task or stance that would go | death 90: stood at night with no task | a set_task / `found` line: 1 | events, step output | 0 (newer than the logs) | _idle_unsafe |
| 29 | SAFETY | **idle, not safe**; loop.py:_idle_unsafe (249) | standing: the holding state starts | 1.0 s no task and hit < 15 s ago, enemy, wet, dark, or night with no roof | death 90 | an `idle` line, or by itself: 0 | events | 0 (newer than the logs) | idle freeze |
| 30 | SAFETY | **safe refused**; loop.py:mark_safe (452) | a safe mark (so `back` has fewer) | my readings say water | 22 Dec 19:14: the start marked safe in the lake | 1 | events | 0 | - |
| 31 | SAFETY | **crossing refused / turned back**; holds.py:Go._water (861), _cross (839) | a chosen crossing | > 40 wide or no far bank; breath <= 5 bubbles or half the breath gone | death 86 | bridge, another way: 1 | in the outcome | refused 8 (3 bouts), turned back 0; d0 h0 | - |
| 32 | SAFETY | **walks past the light**; preflight.py:check (425) | the step line (NOT SENT) | go tiles + tiles before it > lit floor in the last picture + 3 | deaths 85, 86 | `dark=WHY`, explore, shorter: 1 | step output only | not logged | WARN `leaves the light` (429) |
| 33 | SAFETY | **powers.py stops**; open_menu (109), open_sub (119), god (140) | the menu clicks | a known look matches < .70 after the key / two clicks | death 82: a blind toggle | 1 | stdout | not logged | - |
| 34 | SAFETY | **polite**; windows.py (79), by `freeze.py go` | raising the game, up to 90 s | keyboard or mouse used in the last 5 s | "never pull the game over somebody's sentence" | by itself | nowhere | not logged | - |
| 35 | SAFETY | **torch under water**; holds.py:Place.before (2060) | place torch: no key | breath meter says under | death 85 | swim out: 1 | events | 0 | preflight `place: water` (410) |
| 36 | DISCIPLINE | **missed before**; loop.py:why_not (182), kept in live_state.json | the unit with ANY target (orders and sheet lines pass) | that unit ended no outcome with no found(why) since, in any loop or `do` | 21 Dec: a missed tunnel called again with 5, then 8 tiles; no cause written | `found why=` as a line of the same step: 0-1 | events, step output | 31 + 1 `do` (24 bouts); d2 h8 | spine.Run.do (154-158); preflight (363); start_check (1107); rehearse.py (1037) |
| 37 | DISCIPLINE | **needs a look**; loop.py:why_not (186), bodies.need (479), readers.need (172) | descend, dig, tunnel, bridge, `walk`, strike, and units needing names | at night `blind` not told false (5 s; since 23 Dec kept while my light holds); names > 120 s old at a loop's start; ground, position have no reader; enemy 2 s | "unknown is not clear" (the user, 20 Dec) | look, then tell in the same call: 1-2 | events; trace | 6 in loops + 11 `do walk`; d0 h1 † | spine.Run.do (163); preflight (374-383); rehearse.py (1041) |
| 38 | DISCIPLINE | **goal pace question**; goalrec.py:check (402), question (379) | nothing now. Until 23 Dec 11:13: loop start, stances, tasks, and it froze a running loop | 30 % and 60 % of the limit passed; measure by look, or behind | slime quiz: "nobody said at minute 3 that the pace could not make it" | `--judge` / `--change` in the next step: 0 (was 1-2) | events, step output | 14 (9 refusals, 5 freezes; 13 bouts); d1 h1 † | live.goal_gate, step.goalrec_gate |
| 39 | DISCIPLINE | **answer did not work**; loop.py:_end_task (707) | the sheet's own answer: holding state instead | the same `ended ...` line fires a 4th time in 45 s | "an answer that keeps firing has not changed the outcome" | a new line or step: 1 | events | 6; d0 h0 | loop._stalled |
| 40 | DISCIPLINE | **ALARM**; spine.py:Run.do (148), _watch (191); live.wait (513) | every `do` and `seq` (loops pass) | life fell 5+, or death, in a `do` or a wait | 20 Dec: 100 to 26 during ten key taps, nothing noticed | found: 1 | stdout, trace | 4 refusals from 3 alarms; no `dead` event is written there | loop hit / low; preflight (358) |
| 41 | DISCIPLINE | **goal over / no goal**; goalrec.py:refusal (429), pilot_refused (620), Tracker.tick (583) | do, seq, names, loop start, stances, tasks; freezes a running loop | no goal.json, limit passed, or measure reached | rule 7: "no live run starts without the goal's prediction" | `goal set` 1-2, or --safety WHY 0 | events | 4 (3 refusals, 1 freeze); d0 h0 | step.before (186) |
| 42 | DISCIPLINE | **idle freeze**; loop.py:tick (585) | the loop: frozen | 1.0 s no task after one ended, no guard, no `idle` order | 20 Dec: 304 s bare after a task, 19 hits | an idle line / new loop: 0-1 | events | 4; d0 h1 | _idle_unsafe |
| 43 | DISCIPLINE | **parts hold live**; loop.py:_gate (154), spine.Run.do (159) | guard, dig, descend, tunnel, place, bridge; `do` units above `key` | a part under 9 of 10 live (n >= 10), also not in these conditions | deaths 73, 74: select stood at 7 of 10 | practise alone (up to 10) or `override=WHY` (0) | events; trace | 3 refusals (`do`); overridden 18 times (d5 h10). Both parts hold today (select 11/11, key 79/83) | preflight (371) |
| 44 | DISCIPLINE | **sheet `call`**; loop.py:_fire (406) | the loop: frozen | a line's condition turns true | asks my mind once per rise | a new loop: 1 | events | 3; d0 h0 | until |
| 45 | DISCIPLINE | **place: already lit**; preflight.py:check (411), holds.Place.judge (2107) | the step line (NOT SENT); in the loop: no outcome | lit share >= 10 % and black < 30 % | "the torch adds nothing my senses read" | found, or no torch: 1 | step output; events | 3 (loop form); d0 h0 | - |
| 46 | DISCIPLINE | **until**; loop.py:_until (313) | the loop: frozen, or holding state under a sheet | a named reading turns true | "run until something I NAMED turns true" | 1 | events | 1; d0 h0 | sheet conditions |
| 47 | DISCIPLINE | **goal intake** `NOT set`; goalrec.py:make (321), intake (115) | the goal, so every key | no limit / measure / predict; the sum over the limit or over 1.15 x my best rate; target not reached | ocean quiz 22 Dec: the sum was never done | `short=WHY`: 1+ | stdout | not logged | - |
| 48 | DISCIPLINE | **night has no line**; goalrec.py:unplanned (164) | goal set, sheet set | night (or an unknown hour) inside the limit, no dusk / night line | 22 Dec: night fell two minutes in | a line, or `short=`: 1 | stdout | not logged | - |
| 49 | DISCIPLINE | **sheet refused**; goalrec.py:parse_sheet (224), parse_do (203) | the whole sheet | a line without why, unknown unit, dead / stop / senses lost / too slow named, hold box or up | rule 11 | fix the file: 1 | stdout | not logged | - |
| 50 | DISCIPLINE | **aim older than my move**; step.py:before (197) | `use dx=`, open, name after a move | a move line earlier in the step | 19 Dec quiz: blind aim | end the step after the move: 1 | step output only | not logged | rehearse.py (1219) |
| 51 | DISCIPLINE | **a unit goes last**; step.py:before (201) | a loop line after a `do` unit | order of the lines | "comes a look, not another walk" | reorder: 1 | step output only | not logged | - |
| 52 | DISCIPLINE | **the rest not sent**; step.py:run (382, 396) | later lines of the step | any line ended no outcome, refused, replaced or frozen | none stated | next step: 1 | step output only | not logged | live.seq |
| 53 | DISCIPLINE | **seq limits**; live.py:seq (658) | the whole file, or the rest | > 12 lines, over 60 s, a miss, any life drop, a menu | "one front, one park" | split: 1 | stdout | not logged | the rest not sent |
| 54 | DISCIPLINE | **slow** with an order; loop.py:_slow (643) | the task, only if an order says so | under half its expected rate over its span | 21 Dec: "my kill rate" | 0 | events | told 45 times, stopped 0 | _stalled |
| 55 | DISCIPLINE | **flag refused**; live.py:flag_error (1608) | the command | a flag that command does not honour | death 77: `wait --park` did not park | 1 | stderr | not logged | - |
| 56 | DISCIPLINE | **strike: nothing told**; units.py:Strike (378) | the swing | no enemy told within 3 tiles | none stated | look, tell: 1 | trace | 0 | the guard stance has no such gate |
| 57 | DUPLICATE | **go away: side unread**; holds.py:Go (1072) | ends `go away` | no hit side within .5 s | none stated | 1 | events | 2 (1 bout); d0 h1 | merge: Hold.harm_side (2618) |
| 58 | DUPLICATE | **preflight's copies**: missed before, needs a look, parts, in water, dark guard, place: water, loop.lock; preflight.py:check (351-436) | the step line and all after it: NOT SENT | its own copy of each condition, partly from the newest picture | quiz 21 Dec: 9 of 50 min on my own interlocks | as each lock, or --anyway: 1 | step output only: no event | not logged (23 Dec 09:59: the guard refused with a zombie on me) | merge: the lock each predicts; drift below |
| 59 | DUPLICATE | **spine's own** missed, needs, parts; spine.py:Run.do (145-165) | `do` units | as in the loop | 20 Dec rules | found: 1 | trace | counted in the rows above | merge: loop.why_not, _gate |
| 60 | DUPLICATE | **Live.guard, Stop**; live.py (81-97) | `do walk` | not in front, mouse > 60 px, bag open, wall clock | CLAUDE.md: the player can interrupt | 1 | trace | 0 (`do walk` was refused 11 times at needs a look) | merge: run_loop.guarded |
| 61 | DUPLICATE | **agent.walk ends**; agent.py (191-193) | `do walk` | life < 40 % three looks; no ground 1.5 s; budget | none stated | 1 | trace | 0 | merge: Go, low |
| 62 | DUPLICATE | **too dark to open**; units.py:Open (502) | right click on a chest | the dark guard's reading | "refuses first and says so" | light: 1 | trace | 0 | merge: dark guard |
| 63 | DEAD | **fear gate** `afraid`; agent.py:walk (249), fear.py:TOLERATE (63) | a walk | fear above what a verb tolerates for .3 s | deaths 70-71 | - | - | 0; bodies.walk passes no fear, live.preflight only prints it | - |
| 64 | DEAD | **sentinel wait**; gamepad.py:_wait_for_sentinel (74) | every key, click, pointer, up to 20 s | sentinel.flag exists | one fighter at a time | - | nowhere | 0; only retired code names the flag's writer | - |
| 65 | DEAD | **pointer ask yields**; ask.py:hand_needs (85) | the ask | the hand needs the pointer | "the hand is never delayed" | - | - | 0; L.ask is attached only in ask_sim.py | - |
| 66 | DEAD | **preflight FREEZE low_at**; preflight.py (384) | the step line | only with AS_ON_21_DEC (its test) | rebuild of 21 Dec | - | - | 0 | low |
| 67 | DEAD | **Danger**; spine.py (36, 171) | a `do` unit | raised inside act() | "going on would be harmful" | - | - | 0; nothing raises it | ALARM |
| 68 | DEAD | **far speed rule**; holds.py:Go._want (1197) | the walk key | travel.json far_speed_rule = 0 | 24 stops for 1 in the simulator | - | - | 0; switched off | slow down before a hole |
| 69 | DEAD | **the player has the game: I wait**; limbs/game.py:mine (196) | every key, no limit | Game(leave=False) | the player's interrupt | - | stdout | 0; live uses leave=True or dry | guarded |
| 70 | UNSURE | **idle order `nothing`**; orders.json `idle: {drop: []}`, loop.py:_apply (815) | refuses nothing: I stand | 1.0 s without a task | none stated | the next task: 0-1 | events `order applied` | 380; d8 h72. Could not tell which loops were meant to stand | _idle_unsafe overrides it under a sheet since 23 Dec |
| 71 | UNSURE | **not on the bar / names refused**; live.py:check_told_names (356), names_watch (1046); bodies.py:apply (682) | that slot: the weapon or tool never comes to hand | the screen's name line scores < .35 for the told name and no name is read | quiz 22 Dec: another character's names | tell, or `live.py names`: 1 | events | 9 slots dropped, then 307 (1 bout, 52 s); d0 h0. The code names a cause (daylight line unread); could not check it is cured live | units.slot_of (39); Place.on_bar (2045); Bridge (2209) |
| 72 | UNSURE | **no slot lit**; bodies.py:apply (685), _select (626) | the hand: no key | no yellow slot > .6 s after a key | an open bag | close the bag: 0-1 | events | 39 (15 bouts); d10 h11. Could not tell a bag from a reader's miss | waits of .6 s and .15 s delay every item change |
| 73 | UNSURE | **smart cursor box**; holds.py:Dig.want (1590), gamepad.smart_on (567) | `dig` (descend and tunnel dig to find out since 21 Dec) | box not seen before and after one Ctrl tap; holds the loop about 1 s | "no dig without it" | light, or descend: 1 | events | 25; d0 h4 (none after 21 Dec 15:02) | units.Dig1 by dig_toward (587) |
| 74 | UNSURE | **tunnel ends**: stall, NOT a tunnel; holds.py:Tunnel (1935, 1996) | ends, then missed before | nothing gained 7 s (5 on an up aim); depth off by 1.5; faster than 2 tiles/s | 21 Dec: "done" three times, none a tunnel | found: 1 | events | 14 bouts (stall 4, not a tunnel 3, blocked 9, some twice); d0 h0. Could not tell a real stop from a wrong judge | go: blocked |
| 75 | UNSURE | **stance broken / failed**; loop.py:tick (599-608) | the stance: dropped at the 2nd same break, found first | weapon not lit 1.0 s; two light looks that show nothing | a guard with no sword (73, 74) | found, or the order: 1 | events | 14 broken, 0 dropped live; d1 h1 | missed before |
| 76 | UNSURE | **descend stall / time**; holds.py:Descend.want (1776) | ends, then missed before | 2.5 s nothing below, both sides tried; 3 s a tile | 19 Dec: 25 s swinging at nothing | found: 1 | events | 11; d0 h0. Dark-guard refusals came within 10 s before 3 of them | dig_toward, 2.5 s |
| 77 | UNSURE | **place: not confirmed**; holds.py:Place.judge (2101) | ends, then missed before | no patch change > 12, or light not up | "no sense reads a placed block" | look, found: 1 | events | 6; d0 h1. Could not tell placed from not placed | units.Place, Block |
| 78 | UNSURE | **starved** `never got the hand`; loop.py:tick (638) | a task under a held stance | a higher priority kept its channel all its budget | none stated | drop the stance: 1 | events | 4 (20 Dec); d0 h1; quiet_yield is newer | - |
| 79 | UNSURE | **heal: no rise**; holds.py:Heal (1838) | ends; `heal` is then locked by missed before | life not +5 in 1.5 s | death 77 | found: 1 | events | 2; d0 h1. Whether a locked heal cost life: not seen | - |
| 80 | UNSURE | **bridge ends** (blocks, water, placed, blocked); holds.py:Bridge (2208-2502) | the bridge | many named ends; hand lost 20 s | none stated | 1 | events | 1 of 3 uses; d0 h0 | - |
| 81 | UNSURE | **stalled**; loop.py:_stalled (671) | ends a repeating task | no tile past the best for 4 spans + 3 pauses (58.8 s for go) | swarm seed 134: one go ran 118 s | found: 1 | events | 0 | task budget |
| 82 | UNSURE | **frozen / dead refusals**; loop.py:why_not (174-175) | every stance and task | the loop is frozen or dead | none stated | found, or wait: 1 | events | 0 | - |
| 83 | UNSURE | **explore's ends**; holds.py:Explore._walk (1414) | the walk | unlit ground 1.5 s, water, pit, wall, thing, hit, no view 1.5 s | 21 Dec quiz: walked past my light | 1 | events | 5 uses, all `done`; ends not counted | Go's stops |
| 84 | UNSURE | **ride's ends**; holds.py:Ride (1536) | the ride | a hit, .8 s no gain, water | none stated | 1 | events | 0; never used live | Go's stops |
| 85 | UNSURE | **key not bound**; bodies.py:unbound (499), bound (70), apply (652-668) | that action | no readable key in the selected profile | "bind it in the game, never assumed" | the user binds it | events | 0 | - |
| 86 | UNSURE | **recorder wait**; live.py:recorder (857), filmers (845) | each `do` and `seq`: a process listing (cap 20 s), up to 6 s if a filmer starts | every live `do` / `seq` | "a film of every live call" | by itself | stdout | not logged; delay not measurable from events | - |
| 87 | UNSURE | **guard borrows the walk's legs**; holds.py:Guard._lend (370) | the walk while harm is near | harm ahead within the band + 4 tiles, by the enemy reading | deaths 76, 78 | by itself: 0 | events `guard` | 0; the enemy reader does not hold (17 of 37): it needs a telling | back off and stand |

## Totals per class

| class | rows |
|---|---|
| SAFETY | 35 |
| DISCIPLINE | 21 |
| DUPLICATE | 6 |
| DEAD | 7 |
| UNSURE | 18 |
| all | 87 |

A row is one rule in one place of the code. Preflight's seven copies are one row.

## Cost in live time (estimate from events)

Seconds from the stop to the next task, stance or `do` in the logs, overlaps merged, gaps over 400 s left out as breaks. My own looking and thinking is inside these seconds, so they are an upper bound on what a stop cost. "Quizzes" = five windows: 21 Dec 22:19-23:15; 22 Dec 08:17-08:30, 08:50-09:10, 21:25-21:41; 23 Dec 09:54-10:10.

| rank | stop | bouts | seconds, four days | seconds, quizzes |
|---|---|---|---|---|
| 1 | holding state did not hold (with events during a hold) | 12 | 1,353 | 745 |
| 2 | low | 10 | 1,283 | 609 |
| 3 | dark guard | 17 | 1,208 | 257 |
| 4 | go: blocked | 20 | 1,084 | 262 |
| 5 | goal pace question (old form, which refused and froze) | 13 | 866 | 405 |

- Next: smart cursor box 811 (0 in quizzes), missed before 794 (344), no slot lit 782 (0), answer did not work 771 (0), hits 597 (8), place 319 (319).
- The rows overlap: `low while holding` at 09:57:41 on 23 Dec is in ranks 1 and 2, and the 383 s after it hold two goal refusals of rank 5 (09:59:00, 10:03:05).
- Not ranked, because it refuses nothing: the stop order that parks the game at the end of every step, 224 times, 8,397 s (2,202 s in quizzes). From one loop's end to the next start the median is 31 s.
- The opposite of a stop: about 3,900 s in which a loop ran on with no task after `idle`, with 65 hits in them. Some of those loops were set up to stand.

## Interactions: pairs within 10 s

Bouts merged at 10 s; the stop order and plain notices are left out. The counts are small.

| first | then | times |
|---|---|---|
| smart cursor box | missed before | 4 |
| dark guard | descend stall | 3 |
| go: blocked | holding state did not hold | 3 |
| go: blocked | needs a look (the sheet's tunnel) | 3 |
| stance broken | go: blocked | 2 |
| no slot lit | stance broken | 2 |
| descend stall | smart cursor box | 2 |
| dark guard | go: blocked | 2 |
| answer did not work | holding state did not hold | 2 |

The longest chain took about 1 s (23 Dec 10:05:19): go blocked, the sheet's tunnel refused (needs a look), hold `back` refused (mark 70 tiles away), frozen. The walk's miss then locked `go` at 10:07:01 and the loop stood.

## Found while reading (from code, not tested)

- **A refused key lets go of the others, silently.** gamepad.check calls `_release_all` before it raises: every held key that is not free goes up in Windows, the swing and the walk key too. bodies.LoopBody still has them in its own `held`, so apply() does not press them again until the command drops them and asks anew. One refused walk key in the dark can end a held swing; the events show only the refused key.
- **preflight disagrees with the locks it predicts.** Sight: it wants `blind` told within 5 s, the loop keeps a telling while my light holds. Parts: it reads the lump score, the loop also accepts the present conditions. loop.lock: it looks for a field `ticking` that the lock never has, so it believes a dead lock for 30 s, not 5. Each makes step.py say NOT SENT where the loop would go.
- `found` in a running loop clears every missed unit, every failed stance and the freeze at once.

## State files written at run time, and which stop reads them

| file (in terraria/core unless said) | read by |
|---|---|
| live_state.json | missed before (loop, `do`, preflight), ALARM |
| goal.json | goal over / no goal, pace question, and the sheet: holding state, call, answers |
| readers_told.json | needs a look (blind, names, enemy), not on the bar |
| orders.json | low, idle, hit, hits, stance failed: what each event does |
| scoreboard.json | parts hold live |
| loop.lock (JSON inside) | never two loops, second sender, preflight |
| last_life.json | the first hit or low of a loop (life at the last loop's end, under 20 min old) |
| sunclock_state.json | night has no line; the sheet's dusk and night conditions |
| smart_state.json (absent now) | smart cursor box (seen on in the last 30 min) |
| keymap.json | bringing an item to hand (which digit lights which slot) |
| runs/names_seen.json | names refused (candidate names) |
| ../knowledge/worlds/ (*.jsonl, *.pose.json) | slow down before a hole, water and drop expectations, `back`'s remembered mark |

readers_score.json and water_score.json (which readings count as known) are written by tests, not at run time; needs a look depends on them.
