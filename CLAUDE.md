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

- Never press Escape from a script. While Claude controls the screen, Escape is Claude's emergency stop.
  It ended two sessions before this was found. Do not work around it.
- Do not use the "open application" tool to raise Terraria. It can launch a second copy. Use `windows.py`.
- Focus returns to the game when our own window closes, which unfreezes it. `park()` prevents that.
- The player wants a conversation, like a sibling watching, not a remote control. Keep spoken lines short,
  comment on what is happening, and check `heard.txt` after every move.
- What the microphone hears is game chat only. Ask in the app before doing anything outside the game.

## Next
1. Try `chat.py` with the player again: is cutting in fast enough with real speakers?
2. Try the V typing box in the game.
3. Run `fight` mode somewhere safe, then replace `fight.py` with it.
4. Move the probe hunt into `copilot.py`.
5. Maybe a more human voice. The player would like one, but ask before downloading.

Known gap: if `copilot.py` is killed from outside while playing, it cannot freeze the game first.
Run `freeze_now.py` when that happens.
