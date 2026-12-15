# Notes for Claude

## Rules
- Never leave the player unattended in danger. Pause the game, or be high up, before thinking.
- The player can always interrupt. If they move the mouse or switch windows, freeze the game and let go.
- Before any click, check which item is selected. The same click with the Shellphone teleports the player.
- Read key bindings, do not assume them. Do not change bindings or settings without asking.
- Identify an item by its tooltip before trashing it. The trash slot is emptied on exit.
- The microphone is used only while the helper runs, and audio is never stored.
- Singleplayer only. Pixels in, key and mouse input out.

## Lessons
- Tap keys for about 0.1 s. Shorter presses and clicks are often missed by the game.
- Standing on the town pylon puts the player in a one-tile dip, where sideways flight does nothing.
  Fly up first. This nearly killed the character.
- Keep moving above the enemies. Standing still among Martians cost about 125 health in 10 seconds.
- The Lifeform Analyzer line on the right is the best sensor for a Martian Probe.
- Screen grabs take about 16 ms each, so take one large grab per frame and slice it.
- Dictation as a noise filter made recognition worse. Fixed phrases alone worked better.

## Next
1. Finish `live_check.py`. Seen so far: F9 registers and "pause" freezes the game.
   Not confirmed: "resume", freezing on a mouse nudge, F8.
2. Try the microphone with the player's real voice and game sound, in `hover` mode.
3. Run `fight` mode somewhere safe, then replace `fight.py` with it.
4. Move the probe hunt into `copilot.py`.

Known gap: if `copilot.py` is killed from outside, it cannot pause the game first.
Terraria's "Pause When Unfocused" option (off now) might cover this; ask the player before turning it on.
