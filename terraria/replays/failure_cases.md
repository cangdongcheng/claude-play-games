# Simulated failure cases (18 Dec, for the player to solve)

The practice world, made-up caves, Claude Two's setup: 100 life, 15 torches, no rope, enemies at density 6, goal: Life Crystals.
On 48 caves (9400-9447): 17 deaths (8 crawlers, 6 bats, 3 falls), 22 gave up and went home, 2 hearts in total.
Every run starts with "torch: no place for a torch", the same as live (44 of 51 torch tries failed on 18 Dec).
Films: `practice_SEED.mp4`. Left: only what the eyes read at that moment. Right: the body's memory map. Red ring: an enemy;
filled = the body can see it, outline = it stands in the dark. Full decision log: `practice_SEED.txt`.

## 1. 9419: killed by enemies it never sees, 28 s
Drops down a dark cave. At 17.9 s a bat hits; then crawlers and bats hit 10 times in 10 s. "Foes seen 0" the whole time, while
the radar shows 2-3. It keeps walking and jumping ("jump: no jump", "walk") and never fights, flees or lights the place.

## 2. 9422: stuck digging while hit, 38 s
Explores well for 24 s. Then a dig ("carve") that is too slow, 7 s at one spot, while 5 bat hits land (30-34 s). It places a
torch only after that, and crawlers finish it. The whole fight happens to it while it digs or plans: "go: no way" took 18 s.

## 3. 9445: falls to death after a long descent, 43 s
Goes down well: 13 drops and a bridge in 30 s, no hits. Then it walks left at the edge of what it knows: a 40-life fall, then a
69-life fall. It never saw the bottom; it does not treat an unseen drop as risk.

## 4. 9421: gives up after 15 s
6 bat hits in 6 s (103 damage; it survives only on healing over time) while it drops and carves; "walk: no floor". The danger rule
then sends it home: the run ends with nothing found. 22 of 48 runs end like this.

## 5. 9428: stuck with no enemies, 14 s
No hits at all. After a 7-tile drop it cannot climb back ("rise: platforms do not hold") and finds "no way" anywhere:
ends "nothing new in reach". Lots of unexplored dark around it, and 15 torches unused.
