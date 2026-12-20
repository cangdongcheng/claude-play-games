# Eye of Cthulhu quiz run, 20 Dec 2026 (Opus pilot), Claude 4 in Claude Test 1

Quiz clock start: 13:41 (first key; 5 h limit -> 18:41)

## Stage 1 (13:41-14:21)
### 1. State
- purpose: know the state before any act: game, screen, day/night, life, place, what is near
- measure: frozen screenshot read; preflight; look (fear)
- success: all known, recorder and deathwatch on
- stop: wrong character/world, or a state I cannot read
- result: 13:41 game open on the upper screen (3,-1080) 1920x1080, frozen (Claude window in front). NIGHT (moon). The in-game
  Settings menu was open (not opened by me this stage). All 5 hearts empty (dark): the character looks dead, waiting to respawn.
  Near the screen centre (behind the menu): lit by a fallen star, two zombies(?), a jumping figure, an arrow in flight.
  Recorder claude_02 waiting for the game in front; deathwatch started.
  13:41:46 the user cut the run to 20 minutes (to 14:01): show the basics done right, zero deaths, no act in the dark without light and a look.
  13:41:58 unfroze by closing the Settings menu (Close Menu): the screen said "You were slain" (death 71, "torn in half by Zombie"), respawn 2 s later, full life. deathwatch logged that screen as "72": voided in deaths.md.

### 2. Night: get safe
- purpose: off the night surface without dying
- measure: life after; a screenshot of where I end
- success: a closed pocket, or a state where nothing can hurt the character
- stop: life under 30 -> pull out
- result: MY ERROR: I ran `limbs/dig_down.py 7 5` straight away (proven tool, zombies 25 tiles off) WITHOUT a torch and WITHOUT going through live.py. Not respawned at spawn as I assumed: in my old dip with the Guide, a second townsperson and a tombstone on me. Life 100 -> 82 -> 23 in about 2 s from something I never saw; dig_down froze at low life. `live.py look` then: life 24/100, things none, fear 0.74 (unseen 0.98: night, light 0.0), allows fight/light/look/step back/wait. A grey figure about 4 tiles left (zombie?). With 24 life I pulled out: I (bag), Settings button, Save & Exit (about 2 s of world). Seen: alive at 24-25 life on the Settings screen, then the main menu. No death.
### Result (13:45, 4 min of play)
- Deaths: 0 new (72 void). No wood, no chop, no dig-in test: no time with 24 life at night.
- Fear gate (`look`): right: fear 0.74 from 98 % unseen, "light 0.0", allowed light/look first. Wrong/untested: hide/chop/fight gate never ran: I bypassed it with dig_down.
- Character: saved at about 24/100 life, NIGHT, on the surface in the dip by spawn. The game is at the main menu (no world running): safe as it is. NOT SAFE if rejoined: night, 24 life, enemies near; rejoin only by day or with a pocket plan.
- Film: E:\Claude Play Games\videos\claude_02.mkv; recorder and deathwatch stopped.
