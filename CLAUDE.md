The one live path is `terraria/core/live.py` (since the subtraction of 20 Dec 2026).
Everything else that could send keys is in `terraria/retired/`.
The ladder (what is proven live, and what comes next) is in `terraria/core/LIVE.md`.
# Notes for Claude

> Scripts of the Martian, Empress and first-character days (`autoplay.py`, `empress.py`, `radar.py`, `collect.py`, `sleep.py`, `forage.py`, ...)
> were moved to `terraria/retired/` on 19 Dec 2026 (its README lists them). Window, keys and mouse for new work: `terraria/gamepad.py`.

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

- Right-clicks work when held about 0.15 s from a script (`talk_to.py`). The screen-control tool's are too short.
- A gold critter's name is in gold letters on the rare creatures line, which "lit" does not match. Trust the player's eyes
  over a script that says "nothing there", and look at the picture.
- Key 9 selects nothing here. For slot 9 press 8 and turn the wheel one notch, then check the slot is lit before using it.
- Sell, do not trash. The player corrected this. Howard the Merchant is in town, above the pylon at 64 feet east.
- Do not freeze the game out of habit. The player dislikes pauses; work in parallel and freeze only when in danger.

- The "Martians are invading" message can be missed. While an invasion waits in town no new probe can appear, so a hunt
  that finds nothing may mean it has already started. Look for the panel in town after every lost probe.
- Check the bag after at most two invasions; three filled it, and loot is then left behind.

- The game twice lost the front window just as a chat message with computer use in it ended (probably the hidden windows
  coming back; not proven). Keep the turn open until the round is over, and run `whos_front.py MINUTES` to see who took it.
- "Being fought now" is only true if it was checked after the last thing that could stop it.

- Never steer by a number that was read once. The loot sweep took "1" for 150 in daylight, rejected every correct reading
  after it as a jump, and flew to a sky island at half health. `collect.py` now needs three readings that agree, holds
  still without fresh ones, and ends (and goes home) outside the arena or below 14 hearts. `collect.log` shows its path.
- "Done" must mean checked. The old sweep said it was done even when stretches timed out and loot was left.

- R takes the saucer off as easily as it puts it on. Only press it after seeing that we do not climb, then check again
  (`saucer()` in `autoplay.py`). On foot the co-pilot drifts east of town; `collect.py town` picks up what fell there.

- **The minimap is the best boss sensor.** Her icon is on it even off the screen or behind fireworks, and it shows holes in
  the ground. `radar.py` reads both. Town residents and pylons have icons too, so follow the nearest one to the last place.
- Aim beats everything: blind sword circles took 1,100 health a second from the Empress, aiming with the radar 12,000.
- Film a fight, then look at the pictures just before each hit. Every hit so far had a simple cause (`empress.py`, `Dancer`, `Walls`).
- A place read from a picture is old by the time we move, because we drift on. `empress.picture()` stores where it was taken.
- Stars, the moon and clouds travel with the screen. Real things do not. `chase.py` once chased a star.
- Walk or fly home by looking at the map first. Chests: the shelf in town (45 to 75 feet east), the workshop with the herb
  garden (205 to 250 feet east), and the furry pet, which is a piggy bank full of potions (right-click it).
- Time flies in the town bed (`sleep.py`): one game hour in about 13 seconds. Right-click the half that shows "zzz".
- Everything is frozen while the bag is open: no item works and no chest opens until it is closed.
- **How the daylight Empress was beaten without a hit** (2026-12-16, 17 seconds, one try): start at 3000 feet west, 410 up,
  and run west in long diagonal legs (`Dancer`). Never fly flat, never turn around, aim with the radar. Every turn or level
  flight in the earlier films cost a hit. The sword walls (`Walls`) came as diagonal fans in daylight and never reached us.
- After the win `duel` fought on for 40 seconds against a floating island: the radar held on to a wrong icon. It ends only by time.
- Lacewings: the Water Candle (stands on furniture or platforms, not on grass) raises spawns only close to it, and the Hunter
  Potion makes them glow green. Patrol near the candle, 7:30 PM to midnight. Our burning armour can kill one, which wakes her.
- Keys 2 and 9 do nothing in this game. Turn the mouse wheel and check with `empress.slot_lit(n)`.
- Show excitement out loud when something great happens, right away. The player missed it.
- Speak as one Claude ("I"), and keep talking even when the player is silent.

## The new character "Claude" in "The Jittery Fort" (since 2026-12-16)

- Deaths and what each one taught: `terraria/deaths.md`. Add a line after every death.
- **No `player.py` running = the game is frozen** (`freeze.py`). Use `until.py`, never read or think while the world runs (deaths 3, 20).
- The game belongs on the upper screen at 1920 x 1080; if it starts on the laptop screen (1920 x 1200), move it before playing.
- Keep rare things (Bloody Tear): the user wants them kept for later, not sold.
- The player's tips: explore wide before deep, quit and rejoin as a free way home, put coins in a chest before a risk,
  let reflex scripts do what must be fast, plan in parallel. Class: summoner.
- The game goes on while I write code. Have `guard.py` running, and stand somewhere safe, or `windows.park()`.
- The bag open freezes the game: items can be moved and crafted, nothing can be placed.
- Crafting takes from chests nearby. When it offers more wood than I carry, a hidden chest is near: that is how I found two.
- A torch needs a wall or a block beside it; some cave backgrounds are only pictures.
- A chest called "Dead Man's Chest" is a trap. A red lump with eyes is a Crimson Altar: craft boss summoners there, never hit it.
- Places: mine under the house; "First Bank" in the desert to the west; flower cave 20 s walk east with two empty chests,
  workbench, furnace, and below it the altar.
- The pick reaches about 4 tiles down and 5 sideways; one lead ore takes 1.5 s with the copper pickaxe.
- `status.txt` is shown on the live stream and in the film: nothing private, nothing rude.

### Lessons of the long stream (2026-12-16)
- Explore natural caves boldly and dig little: the player asked for it, and it found everything good.
- Order of decisions: planner (me, 10-17 s), skills (5-60 s scripts), reflexes (`guard.py`, 0.1 s). Restart `guard.py` after changing it.
- Life Crystals look BLUE under water and in jellyfish light. Look for the heart shape in `dark.png`, not for red.
- Jellyfish: never swim with one. Hang from the hook above the water and shoot.
- Stone right under the feet blocks my arrows; `turret.py` does not recognise skeletons.
- One bomb at a time, 10 tiles away or behind a corner, look at the health between them (death 14).
- "Gravel" in a cave may be cobweb. Loom + cobwebs + wood: Cobwhip (30) and silk for a bed (35). A bed only counts in a real room.
- Furniture will not stand when one floor block is missing: look at the floor first.
- The second Life Crystal: from the pit in the secret cave (deep.sh) through the bombed hole, about 16 tiles right and 20 down,
  on the left shore of a lake with jellyfish. Not fetched yet. A present lies in the blue cave on the left.
- The player's tip: several chests at home, and quick-stack everything into them. No sorting.

### The brain looks at the world (18 Dec, the Traveling Merchant missed)
- Between every two steps, take a full screenshot and look at it as a player: who is in town, what the chat at the bottom left says,
  the time of day, events. A rare visitor or event outranks any plan or fix in progress. I walked past the Traveling Merchant twice
  while reading logs and fixing the bar, and he left at dusk while I was in the wrong shop.
- Name an NPC only after reading it (hover, the name over its head, or its shop list), never from a map icon guessed at.
  Frank with the feather hat is the Merchant; the Traveling Merchant (Rawleigh) is someone else.
- The bag closes without Escape: talk to a townsperson, or open and close the full map (M, held 0.12 s). Chests: right-click
  (held 0.2 s), Quick Stack, Deposit All (the hotbar, coins and ammo stay), shift-click to take back, right-click to close.
- The bar is the player's: they move things. Read it (`limbs/hotbar.py`), never assume slot numbers.
- The player (18 Dec): far too many torches. Place one only where it is really dark, not where there is enough light already.
- The player's verdict on the live hour (18 Dec): "such a pain to watch", "getting nowhere". Their hunt (player_01 on WD_BLACK) is the demo to learn from.
- My tombstones (30 deaths) made a graveyard round the house: zombies, ravens and ghosts even by day. Never send the body out there at night or hurt.

### Control (since 2026-12-16)
- **Before playing: `reward.py`.** It shows the goal (`plan.json`) and the mistakes without a cure (`lessons.json`). Play only for that goal; stuck = change the way.
  After every death: `deaths.md`, then `reward.py why NUMBER TAG`. Every evening: read all deaths of a family together, not one by one.
- **New since 18 December: `terraria/limbs/` (one body, its README first). Tested only in practice and on films; the first live test is at the end of `docs/control_design.md`.** Until it has passed, the next line holds.
- Read `docs/reflection_2026-12-17.md` and `docs/control_design.md` first. `player.py` plays, I only write lines into `todo.txt`. Never kill it: the last order is `stop`.
- The player speaks: answer aloud first (`status.txt`), then act. Name a cause only after looking at the enlarged picture.
- Voice chat: `chat.py --minutes N` and `voice.py N` in the background, and a Monitor on `heard.txt`.

## Who does what
- `autoplay.py` plays, `copilot.py` fights, a second agent talks using `talk.py`, the main Claude watches and fixes.
- They share small files: `status.txt` (news for the talker), `wishes.txt` (the player's wishes),
  `orders.txt` (`unstuck` or `stop` for the autopilot), `commands.txt` (commands for the co-pilot).
- Read `heard.txt` yourself before announcing an end or a change of plan. The player may just have asked for the opposite.
- Name rare items to the player before trashing them.
- Leave houses by pylon, not by door: the saucer does not fit through doors.

## Next
1. A vitals script that works with 100 health, then mining and boss scripts, if the player wants a new character.
2. Watch the automatic escape work once. It uses the position numbers and has only been compiled, not seen.
3. Try the V typing box in the game.
4. Maybe a more human voice. Ask before downloading.

Known gap: if `copilot.py` is killed from outside while playing, it cannot freeze the game first.
Run `freeze_now.py` when that happens.

## Shops and people (2026-12-16)

- Away from a pylon the full map shows people's faces instead of crystals; enlarge the raw pixels to recognise them.
- The Goblin Tinkerer (Knogs) lives with the Mechanic (Amy) at the cavern pylon, 511 W, 378 ft down. The sky house is boxed in: fly there from above.
- Press key 8 before talking to somebody, or the right click reels in a kite.
- Mount first, then fly. Water throws the player off the mount, and it cannot be called under water.
- A spending limit needs the worst price per try, not the average: I went 2 platinum over mine and had to say so.

### Claude Two (18 Dec afternoon)
- `little_hands.busy()` starts the old reflexes (`guard.py taxi`, `parachute.py`, and turret.py through them). They were made for the
  old character: they grab slot 7 (old mirror) and throw a hook. With Claude Two they switch slots at random and fight nothing.
  Turn them off for Claude Two until they read the new bar. They also explain the "seizure-like" slot switching the player saw.
- The body's foe detector saw "foes 0" with a zombie beside me at night: no fighting, no fleeing. 5 deaths in the first in-game day.
- Doing the moves by hand is too slow (10-30 s a step). The player's verdict: a whole day for 19 wood and 15 torches.
- **Dig in to survive (18 Dec, the player: "the best thing I have ever seen from you play").** At night or when outnumbered:
  move away from spawn, `limbs/dig_down.py N 5` (digs, roofs the shaft with wood after 4 rows), then `hold.py` in the pocket
  until dawn. Deaths 48-53 were all on the open surface at night before this. Stone needs `DIGHOLD=1.9`.
  It only works when finished BEFORE the first enemy arrives: a hit knocks me off the tiles I aim at (the player; deaths 59-61).

### How Claude Two plays (18 Dec evening, after 30 deaths; full reasoning in `docs/reflection_2026-12-18.md`)
- **Claude Two has 100 life**, 5 hearts. `little_hands.red()` reads 680 for full: never reason in its scale. A hit costs 13-15 (damage numbers in my pictures), so about 7 hits kill, but 3-6 enemies at night
  chain them with knockback in seconds.
- **Sense before every act:** `limbs/guard_radar.py now` = life in points, enemies on the radar line (works in the dark),
  slot, and how much of the view is dark. Run `guard_radar.py MINUTES` beside play: it freezes the game when danger rises.
  Touch `night.flag` while on the surface at night, delete it underground.
- **Value information:** each move is scored as information cleared + chance of finding the goal - risk. Dark tiles are unknown;
  radar count above the enemies I can see = unlocated enemies = light and look first. Open the map before choosing a route.
- **Light like the player (demo measured, `docs/analysis_2026-12-18.md`):** accept a dark screen (87 % black in their caves too),
  carry the torch in hand while moving in the dark, drop torches beside me in bursts with Shift held (smart cursor), none where
  it is already lit. Information comes from moving through the dark with light, not from standing still to light up the view.
- **Night: no surface.** Be sealed underground at dusk. Respawn at the graveyard at night: Save & Exit, rejoin, straight down a
  known shaft. No tests, notes or code there.
- **The world never runs unwatched:** freeze or be sealed before writing anything (deaths 55, 56: stream repair and notes).
- **Test a tool by day, in a safe place, and watch it work** before it has to save my life. Tools report what they achieved:
  `dig_down.py` now stops with "NOT DIGGING" when I do not go down. `box.py` is not yet seen working.
- **One goal:** Life Crystals and chests in the big cave under the living tree (about 100 tiles east of spawn, down its trunk).
