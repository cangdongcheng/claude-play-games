# Idea: small obstacle and cave games as an open data set (18 December 2026)

The player's idea: people play our small games for fun, their runs teach game AI. "The ImageNet for Terraria." **Nothing is published. Every step outwards needs the player's yes.**

## What exists already (searched on 18 December, about ten minutes, so "not found" is not "does not exist")

| Project | What it holds | Terraria? |
| --- | --- | --- |
| [Open-P2P](https://arxiv.org/html/2601.04575v2) | 8,300+ hours of people playing, real keys and mouse, open | not found in its list (read by a helper in parts, not word for word) |
| [D2E](https://arxiv.org/pdf/2510.05684) | 20 games in its table (Stardew Valley, Minecraft ...), keys guessed from video | not found, same limit |
| [NitroGen](https://arxiv.org/pdf/2601.02427) | 1,000+ games from videos, gamepad only | list only in a picture, **open question** |
| [TerrarAI](https://github.com/dkoleber/TerrarAI) | a mod for reinforcement learning in Terraria, 2019 | yes, but no recordings of people |
| [Terraria wiki questions](https://huggingface.co/datasets/lparkourer10/terraria-wiki), [pictures](https://universe.roboflow.com/test-gd0h5/terraria) | text and pictures | yes, but nobody plays |
| [Craftax](https://arxiv.org/pdf/2402.16801.pdf) | a fast 2D world for learning agents | no, only related |

Not searched: Hugging Face and Kaggle directly (the page did not open).

## What would be new
Not hours of video. **The same cave for everybody**, with exact land, keys and time: so one can compare how a hundred people solve one spot, and how far a machine is from them.
Like ImageNet it needs three things: a task everybody understands (find three hearts in the dark), one way to count (time, deaths, torches), and caves kept back for the test.

## Before anything goes out
- Where runs are collected, who pays and who looks after it. Consent in plain words, no names, age, how to have a run deleted, the licence of the data.
- Our own name and plain blocks, no Terraria pictures or logo; read Re-Logic's rules and the rules of the place where we post.
- Does a better score here make me better in the real game? If not, it is only a nice game. Test that first with the player's own runs.
- Never the shape of the player's own world: caves are made by a seed.

## Decided by the player (18 December, 3:30 AM)
"Prepare the training and I can publish for you to help you train." So: I prepare, **they publish**; I post nothing myself.

To prepare: one page that works alone (obstacles and dark caves), with a fairer cave 2; a button that gives the run as text to copy, so no server is needed at first; plain words about what is
recorded and what for, agreed to before playing; a short text for the post; a script here that checks runs by playing the keys again, so that broken or invented runs fall out.
To ask them in the morning: where to post, and how runs come back to us.

## The page (18 December, 3:45 AM)
`terraria/community/three_hearts_in_the_dark.html`, one file, works without internet: three obstacle courses, six dark caves, gear to switch on, what is recorded and what for before the first click,
"Watch my last run", "Save my runs as a file". A run is a tape of inputs; `check()` plays it again: 36 of 36 random test runs came out the same, two made-up results were found out.
The player thinks of sending it to **one friend who plays Terraria** first. What to learn from that: are the rules clear, does anything feel wrong, is it fun, does the file come back whole.
