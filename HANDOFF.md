# Terraria handoff for ChatGPT and Codex

Use branch `redesign/body-executive`. Last code commit at handoff is `000f4f5`. Testing stopped for the day. Wait for the user to resume. Keep updates short and use simple English.

## Goal and design

Defeat the Eye of Cthulhu. First make early-game travel and cave exploration reliable. Start at the surface, enter caves and collect Life Crystals along the way. Track survival, exploration and actual collection separately. The longer-term target is 15 crystals.

Keep navigation simple. The planner can reconsider the route about every 10 seconds. The body must react locally about 10 times per second, brake early, recover from stalls and release inputs on failure. Full autonomy is still unproven.

## Latest evidence

- See [east beach notes](docs/journey_ocean.md) for the earlier supervised run.
- Reached the west waterline under supervision with chatgpt Journey in Dead Soil of Severed Heads, a small Journey world. Original chatgpt is Classic. Wings unequipped, finch dismissed, enemy spawning at zero, time frozen at noon. Two drowning deaths preceded enabling Godmode. This validates a route under calibration conditions only.
- Chop trees and craft platforms early. For a cliff, step away from the lip, check overhead clearance and place platforms underfoot while jumping. Use a running jump for short gaps. Smart Cursor and horizontal mining cleared a flooded overhang and giant tree trunks. Avoid blind jumps into water.
- The successful run left 98 stride screenshots on the original laptop. It lacks continuous video and key logs. The earlier claude_94 recording is a different session. Do not assume recordings, game saves, local bindings or the Python environment came with the clone.

## Next session

1. Use one logical CPU for automation and recording. Choose an available CPU on this laptop. Leave the game's affinity unchanged. Check Windows bindings, display scaling and the 1920x1080 game client before input. Keep wings and finch off. Check again after respawn.
2. Require synchronized gameplay video and game-key logs for every calibration. Reuse film_me.py and watch_player.py. Check the MKV, JSONL and clock JSON in the folder selected by terraria/films.py. Verify actual playback and key timing. Stop if capture fails. Record only foreground Terraria gameplay.
3. Read terraria/core/LIVE.md and journey_stride.py. Use live.py journey-stride for movement. The new recording guard covers this command and limbs/menu_click.py. Check other entry points before use.
4. Last offline check passed 14 tests in record_test and journey_stride_test. The recording guard, target braking and sideways retry still need live verification. Start with short measured stops on flat ground, then approach an edge. Compare requested distance with position after coasting. Test both directions.
5. Replay the stuck case. The user's five-second demo showed no horizontal progress. Footwork tries one short reverse step, releases movement, jumps vertically and then moves forward. Verify safe footing behind before retreating. The dirt color check cannot identify every cliff. If still stuck, return control to the planner.
6. Prioritize drowning prevention and cave selection next. Compare changes on the same simulation maps before live trials. Keep assisted results separate from survival runs.
