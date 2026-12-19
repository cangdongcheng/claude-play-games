# Danger identification, redesigned (19 Dec)

Why: deaths 62-66 were all slimes, the weakest enemy. The old sensor (player.Tracker) only knows "something moves over the land".
It loses a creature the moment it touches me (my body box is left out), the moment I point the mouse at it (the pointer box is left
out), and, until today, any slime at half life in the dark (its bar colour lay in the "dirt gap"). On the player's film 06 it saw
nothing within 6 tiles before 6 of 22 real hits. Later attacks are far more diverse: arrows, magic, lasers, bats, flying eyes,
worms through the ground, bosses larger than the screen, things in the dark. A sensor built from "what an enemy looks like" will
always be one enemy behind.

## Principle: what every attack does to me, then what comes before it

1. **Effects (any attack, after it lands).** A hit always: takes life (hearts), pushes me away from where it came from (knockback:
   my own movement jumps without my keys), and shows a number over my head. These say *that* I am hit and *from which side*,
   whatever the attacker looks like. Unseen + hit = it is on me or it came from the knockback side.
2. **Warnings (before contact).** Each channel is cheap and covers a family; one is enough to raise a threat:
   - motion: what moves over the land (player.Tracker), the big family;
   - fast small: projectiles of a few points that cross the screen at 15-60 tiles a second (Tracker drops blobs this small);
   - bars: a wounded creature carries a health bar, even when it stands still or sits on me;
   - memory: a creature that came at me and vanished is presumed on me (inside my body box) for 0.8 s.
3. **Threat** = position, distance, closing speed, source, confidence. The body acts on the nearest confident threat; an effect
   without a threat makes one on the knockback side.

## Testing: a swarm of simulated attacks on real backgrounds

`terraria/limbs/danger_sim.py` draws synthetic attackers into real frames from the player's films 05-07 (day, night, caves,
moving camera, the player's own animation), with known truth per frame, and runs thousands of scenarios on all 16 cores.
Kinds: slime hop onto me, walker, flyer, bat, projectile, laser, worm through the ground, dark creature, translucent ghost,
boss larger than the view, falling from above. At contact it also draws the effects (darker heart, red number, knockback shift).
Measured per kind: warned (and how long before contact), knew at contact, direction error, and false alarms on the same clip
without an attacker. Real films 06-07 (24 real hits) stay the final check, since a simulation can flatter.

## Not knowing what hit me, and sound (the player, 19 Dec)

"Sometimes you may not know what is hitting you." A hit is classed by what came with it: a threat near (fight it); knockback but
nothing seen (an unseen attacker: one strike to the knockback side, then step away, no swinging at air); repeated small drops with
no knockback (the place or a poison: lava, spikes, cactus, burning; fighting is useless, leave back the way I came).

"Sometimes I tell danger by sound." Terraria pans sounds by where they come from, so a groan, a shot or a worm digging gives a side
even in the dark. The player's films 05-07 have no sound track, and live loopback (soundcard, installed) hears every app, not only
the game. The player: pure vision for now, sound later.
