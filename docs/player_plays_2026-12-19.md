# How the player handled my 17 situations (19 Dec)

Raw data: `terraria/limbs/play_inbox/*.json` (one file per play, every step). The player found the quiz not very intuitive;
these are the general patterns in what they did, for the troubleshooting loop. None of them is a rule for one situation.

1. **Goal first, interrupted by time to contact.** In both night tunnels they kept digging while the shapes were 25 tiles
   behind, and walled the west only when the nearer one was about 10 tiles away. Distance and closing speed decide when the
   goal gives way, not the mere presence of a foe.
2. **React, then think.** A creature in sight and close: Fight at once, no diagnosis first.
3. **Short of information means stop or resupply.** Dark cave: light, then "move around and put more torches". No torches:
   "go get more torches... exploring with lack of information is dangerous". Leaving to resupply is a real option; my loop has none.
4. **Reason from my own geometry and timing.** Archer: "digging east, so east is safe/blocked: the shot came from the left";
   "unlikely on me because no health was lost at 0 s". The tunnel I dug and when the damage started are evidence.
5. **Ignore what does not act.** False reading: "just continue digging". Still shape far off: watched twice, then carried on.
6. **Tool trouble: list causes, then look.** "pickaxe cannot mine it, or I am stuck" → Check → the bag was open;
   another idea was "move a bit then dig".
7. **Too many, or two sides: end, as "more are coming / too many".**
8. **Sensing can be wrong.** Slime on me: "appeared out of nowhere... maybe sensing is off".
