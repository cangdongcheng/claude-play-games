# Live check, 20 Dec 2026 (Opus pilot), Claude 4 in Claude Test 1

## 1. Start
- purpose: game running, Claude 4 in Claude Test 1, window on the upper screen, recorder on
- measure: names read on screen; window client rect; film file size growing
- success: both names read, client at (3,-1080) area 1920x1080, film grows
- stop: either name missing or unsure -> stop and report
- result:
PASS. Launched by steam://rungameid/105600 at 12:34; it opened borderless 1920x1200 on the laptop screen; a move-only SetWindowPos to (3,-1080) made it 1920x1080 at (3,-1080) on the DELL. Names read on screen: player "Claude 4" (100 HP), world "Claude Test 1". Menu clicks needed a held press (0.15 s); short clicks only hovered. Recorder: E:\Claude Play Games\videos\claude_01.mkv, 40 MB at 12:37 and growing. Entered at NIGHT (dark sky, stars) on the surface. Froze at once; two grabs 4 s apart: 0 px changed (Pause When Unfocused works).

## 2. Selftest, preflight, look
- purpose: the guards and senses on the live picture, before any key
- measure: each PASS/FAIL line; look's life, hand, dark flag
- success: selftest ALL OK, preflight ALL PASS
- stop: a FAIL I may not fix (LIVE.md) -> no key steps
- result:
selftest ALL OK. preflight ALL PASS (window 1920x1080 in front; bar roles sword 1, pick 2, torch 7, slot 10 unknown; sword lit; hearts 680/680 = 100/100; ground reader 2 readings in 4 looks). Note: the bar's names disagree with the screen: slot 1 read "Copper Shortsword" by hotbar.py, "whip" in preflight's role line, the game says "Hurtful Wooden Sword". look: life 100/100, sword in hand, dark: True, things none, tiles air 7 solid 2 unknown 8031 (it sees almost nothing at night), ahead east 'walk' west 'walk'.

## 3. Walk east (dry, real), look: SKIPPED, night (dark: True, stars). LIVE.md: night = not this check.
## 4. Chop: SKIPPED, it walks on the surface at night.

## 5. Dig in
- purpose: get the character off the night surface into a roofed pocket
- measure: screenshot after: closed pocket, roof over the head, life
- success: shaft about 6 deep, roofed, life not lower than 100 - one hit
- stop: life lost twice or under 70 -> freeze, no more key steps
- look round first (frozen picture 12:40): flat grass, trees, no zombie seen; one flying thing (bird or raven) up right ~20 tiles.
- result:
FAIL. `day.py hide 60` twice: both ended "STUCK (dig down): no outcome", 0 hits, life 100. Run 1 also "fought" the Guide (Connor 250/250, standing on me; pictures deaths/hits/124003_stuck.png, 124035_stuck.png). Splitting test: 1.5 s pick held on a dirt tile 4 tiles left: it mined (Dirt Block picked up, smart cursor box seen). So clicks and the pick work; the aim right under the feet, with the Guide on the same tiles, did not. Not proven which (Guide under the pointer, or the smart-cursor flips). No pocket.
That test showed a zombie 8 tiles left. `day.py fight 20`: 3 hits taken (life 100 -> 47 %, "unseen hit from the left" each time: it was on me the moment the world ran), the zombie died (gore, "1 Silver 32 Copper" picked up). My stop rule (life under 70) then held: no more key steps.

## 6. Eye finder on live pictures
- purpose: false finds of eye_film.find_eye on the live window
- measure: finds out of 20 grabs 1 s apart, resized 1280x720
- success: 0 of 20
- stop: none needed (no keys)
- result: 0 of 20 false finds. Live client 1920x1080 at (3,-1080): 16:9, not squeezed. BUT the game was frozen (night, life 47 %), so 18 of 19 consecutive grabs were identical: this is 1-2 distinct night pictures, not 20. Redo by day with the world running.

## 7. End
- Character on the NIGHT SURFACE, not in a pocket: life about 47 of 100, Guide about 30 tiles right, a second zombie about 19 tiles left (frozen picture 12:42). End condition NOT met.
- All keys up (day.py ends with keys free). Game frozen: desktop in front; two grabs 4 s apart, 0 px changed (Pause When Unfocused answer: yes, it freezes). Game left open.
- Recorder stopped (film_me.stop): E:\Claude Play Games\videos\claude_01.mkv (54 MB) + claude_01.jsonl. Deaths: none.
- Whoever unfreezes the game next: the zombie on the left comes at once. Dig in or fight first; do not walk.
