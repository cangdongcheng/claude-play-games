# Cases: how the player thinks (their words; consulted by the looking layer, never turned into rules)

Each case: the situation, what they did or would do, why (their words), and what it is an example of (axis B in `docs/task_spectrum.md`).

| # | Situation | What they do | Why, in their words | Example of |
|---|---|---|---|---|
| 1 | Exposed at night, low life, a zombie near | Sword and autoswing; tap Shift now and then; escape to a place with few zombies, such as a cave; then keep exploring | "i move faster than them and they can be despawned" | B7 where to be, B9 standing orders, A4 several at once |
| 2 | Needing to see while moving | Tap Shift: the torch comes out for a moment | "allows me to see my surrounding without paying more time to place torch precisely onto ground or even auto cursor place"; "information is the basis for decision" | B1 notice; a look is chosen by its cost in time |
| 3 | Is it safe enough to stop running? | Judge from what the light shows | "i think its knowledge that tell me if its safe enough" | B2 knowing; a judgement, not a sensor |
| 4 | West ocean: came to fish, found the sleeping Angler | Built his house on the spot, for a later pylon | "because it saves me time in the long run" | B3 value in time, B4 goal changed, B8 invest |
| 5 | The same, without the Angler | "i would have built a fishing platform for myself. and its sunset, so maybe a walled off fishing port that is enough to block off zombies is necessary" | the time of day shapes the option | B6 breaks, B8 invest |
| 6 | Something interesting off the route | "a bit of everything, by rare items or rare events usually comes first" | "because i cannot control when they occur and its usually time costly then i have to actively search for them" | B3: value = what it costs in time to get another way |
| 7 | Many small goals before a boss | "i dropped smaller goals for boss fight preparation, such as looking for mobility items" | the main goal prunes the optional ones | B4 web of goals |
| 8 | Thinking while doing | "i often think about the next goal when i am doing something, and if anything i am doing now can be used for later, and if random events breaks my goal" | | B5 think ahead, B6 breaks |
| 9 | Demon Eyes chasing me while I run | "based on the trajectory of the eye, they move faster than you, so maybe jumping is not a good idea. but this is not certain rule for you" | knowledge to weigh, not a rule | B2 know: threat by what the creature can do |
| 10 | My deaths 73-77: respawn at night in my own graveyard, swarmed each time | "getting swarmed is also a difficult situation to be in, so i personally try to avoid that... you have low health capacity - you get killed - you spawn in difficult place and get swarmed - you get killed and end up in the same place... if i were you, i will try not be there at the first place; i will be in the caves or have built myself a shelter. i think you can fight off them and retreat more easily if you have 10 hearts health." | a cycle is a planning fault: change the situation, not the reflex | B7 where to be, B5 think ahead (dusk), B8 invest (life capacity) |

## Case 11 (20 Dec, the player): a block under a tree cannot be dug
"if there is wood or tree on top of the block you want to dig you just cannot dig it." Film claude_30: use held, pointer down-west, no smart cursor box at all, a trunk standing on the block under my west foot. Not a fault of the dig: move over, or chop the tree first. A dig site is chosen clear of trunks (two tiles for my width).

## Case 12 (20 Dec, the player): shafts, ledges, rope, and where caves are found
- "yes a 1 tile can hold you and slime": a one-tile ledge in a shaft wall holds me. What I took for something hidden in my old shaft (twice) was a ledge.
- "it will take you much longer time to dig and find caves than just find from the surface"; a hole I dug myself has "nothing there".
- "i would rather use a rope down if i cannot judge if its safe". No rope and the floor not in sight: do not go down.
- A shaft I must go down: "stand on the edge and dig 1 tile width and always on safe 1 tile to go down safely. if you are skillful enough, you can jump between the protruding 1 tiles".
- Side buttons (found from my own logs, as told to): the profile binds Hotbar1 to Mouse5 and Hotbar2 to Mouse4; my press of Mouse5 lit slot 1 in every selection today but one missed tap.

## Case 13 (21 Dec, the player): one zombie in a tunnel, Wooden Sword only
Asked what they do with their feet: "if its only 1 zombie i kill it safely by knock off, standing still is ok and moving slowly and keeping up with knock off speed is also ok".
So: one zombie is killed by the knock-back alone; feet still, or forward no faster than it is pushed. Said for ONE zombie only.
Mine to check: my simulator has no knock-back and no swing lock yet, so this cannot be tried on paper before it is built.

## Case 14 (21 Dec, the player): how they knew the sand and the cactus would stop me
"i rmb you made similar problem where you tried to dig down but failed because of tree. i told you that you cannot dig down with a tree on the block you want to dig because its game mechanics i learnt. i thought its very likely you gonna have same problem with sand and cactus, and looking at the picture, looks like so, but i didnt check you diagnosis and video"
So: a remembered earlier failure of mine plus a mechanic they knew, carried over to things like it, then one look at the picture. No film, no wiki.
The tree was in this file as case 11 the whole time; it was not in front of me when the dig missed (now: `causes.jsonl`, shown at a unit's miss).

## Case 15 (21 Dec, the player): when a shortfall is bad luck
"i think i attribute to bad luck for not clearing the eye in 2 hours from experience and the amount of effort vs my estimation of my own strength"
My reading, not their words: luck is what is left when the result falls short of what their strength and effort should have given by their experience. It needs an estimate of my own strength made BEFORE the result; I have none yet.

## Case 16 (21 Dec, the player): curiosity about new things
"do you have curiosity programmed? i mean not fear for the dark or seeking information, but asking what new things are, and maybe something that will lead you to wiki? for example i had the new mount and was happy to experiment with it and integrated it into my control. i think curiosity to ask 'what is it? and how can i use it' is important, because terraria has tons of content and interesting things"
The mount (21 Dec night): "I never saw this item before, and I think it looks like an egg or something, so I just dug it".
Mine: `core/things.py` keeps what I met and have not asked about; an open question is shown at every look.

