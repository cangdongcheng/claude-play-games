# Game plan

Written on 2026-12-16, after eight Martian invasions. The Arc Surge dropped in the 25th, the same morning. Short on purpose. Details are in
`terraria/fresh_start.md` (new character), `terraria/knowledge.md` (wiki) and `docs/agent_ideas.md` (other projects).

## How a player thinks, and what I have for it

| A player... | I have now | Missing |
| --- | --- | --- |
| sees everything at a glance | scripts that each watch one thing: health, position, probe, gold names | one shared picture of the screen: where are enemies, items, ground |
| reacts without thinking | fight, dodge and heal loops at about 20 frames a second | dodging a *particular* attack; today it only keeps moving |
| knows where they are | compass and height readings, good to a few feet | remembering places: chests, doors, dangers |
| notices surprises ("a golden worm!") | `lookout.py` for gold names and merchant messages | anything I did not think of in advance |
| learns from mistakes | rules in `CLAUDE.md`, written by hand | a record of what happened before a mistake |
| has a goal and changes it | the player's wishes, the autopilot's rounds | choosing between goals by myself |

Lesson of the night: most failures were not slow reactions. They were **not looking**: the gold name I could not
read, loot left at the edges, a probe above the screen, a full bag. So better eyes come before faster hands.

## Order of work

1. **Memory of what happened.** Save a small picture and the state with every event. After a death or a miss, look it up.
2. **One "what is around me" reader.** Enemies, dropped items, ground and walls as positions on the screen.
   Fighting, looting and walking then share it, instead of each guessing on its own.
3. **Controls as small moves that check themselves.** Go to a place, jump onto a ledge, use a slot, open a chest, sell.
   Each one ends with a plain result: done, stuck, in danger. `walk.py`, `collect.py` and `inventory.py` are the first.
4. **Boss practice on this strong character.** It survives mistakes, so it is the training ground.
   Start with one slow, readable boss. Goal: win while *using the dodge rule*, not by brute force.
5. **The new character.** Same scripts, now with 100 health, where mistakes count.

## Bosses, easiest lesson first

| Practice | What it teaches | Done when |
| --- | --- | --- |
| ~~Eye of Cthulhu~~ | dodge a straight charge | skipped: too easy for this character, the player wanted a real challenge |
| **Empress of Light** | aim with a radar, read patterns, plan a route | **Done 2026-12-16**: three wins at night, then in daylight without a hit (Terraprisma) |
| Skeletron | change behaviour when the pattern changes | the same |
| The Twins, The Destroyer, Skeletron Prime | several threats at once | a win without healing in an emergency |
| Wall of Flesh, new character | keep running and shooting | a win |

## Rules while the player is away

- Back up the saves first. Nothing that cannot be undone: no new world settings, no deleting, no reforging or spending.
- Do not summon a boss without the player. It is more fun together, and it is the riskiest thing to do alone.
- Sell only what the player has already named. Keep anything new and show it later.
- Stop and freeze the game when something unexpected happens twice.
