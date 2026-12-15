# Ideas from public LLM game-playing projects

Written 2026-12-16 from web pages only (GitHub pages, GitHub API metadata, a few papers). Nothing was cloned or run.
"inferred" = my own reading, not stated by the project. "Last activity" = the repo's last push date from the GitHub API.
Our rule: singleplayer, pixels in, keys out, no memory reading, no game mods.

## Projects (10)

### 1. Voyager (Minecraft)
- Link: https://github.com/MineDojo/Voyager
- What: GPT-4 writes JavaScript programs for a Minecraft bot, stores the ones that work in a skill library, and picks new tasks itself.
- License: MIT. Last activity: 2024-04-03 (7.4k stars, not maintained much since).
- Our rule: NO. It drives the bot through Mineflayer and needs Fabric mods in the game.
- Borrow: (a) each skill is saved only after a check says it worked; failures return error text to the model for another try.
  (b) the curriculum picks the next task from what the agent already has and can do.

### 2. Cradle (general computer control)
- Link: https://github.com/BAAI-Agents/Cradle
- What: a vision-language model sees screenshots and sends keyboard and mouse input. Games: Red Dead Redemption 2, Stardew Valley, Cities: Skylines, Dealer's Life 2, plus desktop apps.
- License: MIT. Last activity: 2024-11-07 (README's newest dated news item is 2024-06-27).
- Our rule: YES (screenshots in, simulated input out). I saw no sign of memory reading or mods on the page.
- Borrow: (a) a per-game registry of small "atomic" skills and "composite" skills, with a JSON list generated from it for the model.
  (b) it pauses the real-time game while the model thinks, then unpauses to act. We already do this with `windows.py`, so this confirms our design.
  Also has self-reflection and task-inference prompt steps (page gives few details).

### 3. GamingAgent / LMGame Bench (lmgame-org)
- Link: https://github.com/lmgame-org/GamingAgent
- What: benchmark and "harness" for LLM/VLM agents in Sokoban, Tetris, 2048, Candy Crush, Mario, Ace Attorney, Pokemon Red; also a `computer_use` folder for PC games.
- License: MIT. Last activity: 2025-11-16.
- Our rule: mostly yes for the computer-use part (screen region crop, key presses). The Pokemon and Gym games use emulator interfaces (not pixels only; inferred).
- Borrow: (a) compare "with harness" and "without harness" runs of the same task to see what our scripts actually add.
  (b) it crops a fixed capture region and keeps annotated debug crops in a cache folder. (c) logs can be turned into replay videos.
  It also has settings for how fast workers start and how late a model reply may be, which matches our slow-brain, fast-reflex split.

### 4. BALROG
- Link: https://github.com/balrog-ai/BALROG
- What: benchmark of long-horizon text and vision game environments for LLM agents, with a leaderboard.
- License: MIT. Last activity: 2026-04-09 (279 stars).
- Our rule: not a pixels-only tool; the page does not name its games (I could not confirm which).
- Borrow: separate limits for how many past screenshots and how many past text lines go to the model each turn (`max_image_history`, `max_text_history`).

### 5. Orak (KRAFTON)
- Link: https://github.com/krafton-ai/Orak
- What: benchmark of 12 games (includes Minecraft, Pokemon Red, Stardew Valley; no Terraria) with game servers, agent logic and a client split into three MCP parts.
- License: MIT. Last activity: 2025-06-17.
- Our rule: NO for us. Game state arrives as text through per-game servers (page does not say how each server reads the game; inferred: often game APIs).
- Borrow: keep three layers apart: game I/O, strategy prompts, loop. Our `copilot.py` mixes reading and fighting in one file (inferred).

### 6. ClaudePlaysPokemonStarter (David Hershey)
- Link: https://github.com/davidhershey/ClaudePlaysPokemonStarter
- What: small starter where Claude plays Pokemon Red in an emulator through function calls.
- License: none shown. Last activity: 2025-04-03 (4 commits).
- Our rule: NO. It reads emulator memory as well as screenshots.
- Borrow: little in the code. The shape is useful: screenshot plus compact state text per step, tool calls for button presses.
  Could not confirm its tool list or any history summarising from the page. Anthropic's own "Claude Plays Pokemon" harness: I found no public repo.

### 7. GeminiPlaysPokemonLive (nichosta)
- Link: https://github.com/nichosta/GeminiPlaysPokemonLive
- What: third-party harness for Gemini on FireRed/LeafGreen/Emerald in mGBA, with Twitch chat advice fed into the prompt. Not the official Gemini Plays Pokemon code.
- License: MIT. Last activity: not confirmed (page shows 166 commits, 7 stars, no dates).
- Our rule: NO. It reads emulator RAM and screenshots.
- Borrow: viewer advice goes into a plain text file the model reads each turn (`twitch_chat.txt`). Same idea as our `wishes.txt` and `heard.txt`.
  The official Gemini Plays Pokemon paper "Continual Harness" (arXiv 2605.09998) describes the agent rewriting its own prompt, skills and memory during play; the abstract page gave no code link, so I could not confirm released code.

### 8. Mindcraft (kolbytn)
- Link: https://github.com/kolbytn/mindcraft
- What: LLM-driven Minecraft bots on Mineflayer; optional separate vision model.
- License: MIT. Last activity: 2026-12-14 (the most active project here).
- Our rule: NO (bot library, not pixels).
- Borrow: the model ends a reply with one fenced command block holding the action; only that block runs, prose never does. Arguments are positional and listed in one commands folder.

### 9. NitroGen (MineDojo / NVIDIA)
- Link: https://github.com/MineDojo/NitroGen
- What: 500M-parameter model trained on gameplay video; takes one screen frame, outputs gamepad inputs. Windows games, started by process name.
- License: marked "Other" by the API (could not read the text); research use. Last activity: 2026-01-25.
- Our rule: pixels in and inputs out, so YES in spirit. But it outputs gamepad input, and Terraria support is unconfirmed.
- Borrow: only the idea that a fast pixel-to-action loop can sit under a slower planner. We already have that.

### 10. TerrarAI (dkoleber)
- Link: https://github.com/dkoleber/TerrarAI
- What: reinforcement learning platform for Terraria that reports internal game state, can set up game state and automate entering/leaving a world.
- License: MIT-style text in the repo (API shows none). Last activity: 2019-11-20 (17 stars).
- Our rule: NO. It has a `mod` folder (inferred: a game mod) and reports internal state.
- Borrow: nothing in code. The only idea: a script to get back into the world after a death or crash. We would do that with pixels.

## What to copy into this repo (ranked, value for effort)

1. Decision log with screenshots. New `terraria/runlog.py`: each time Claude acts, write a small JPEG, the action, the hearts, and the script's last result into `logs/<date>/`. (From GamingAgent replays, BALROG logs.)
   Test: play 5 minutes with `mine.py`, then open the folder and explain the last 3 hearts drops without asking the player. Later: a death needs no guessing.
2. Result line for every script. Each of `mine.py`, `survive.py`, `arena_fight.py` (planned in fresh_start.md) prints one final line to a file such as `last_result.txt`: `ok`, or `stopped: lava ahead`, `stopped: hearts low`, `stuck`. Claude reads it before choosing. (Voyager's checked skills.)
   Test: aim `mine.py` at a lava test spot in a creative or throwaway world; the file must say `lava`. Stage a stuck case; must say `stuck`.
3. A skill menu. New `terraria/skills.py`: a table of script name, arguments, one-line purpose, when not to use it; a tiny function writes `skills.json` for Claude to read at session start. (Cradle's registry.)
   Test: from a cold start, ask Claude for "dig down 10 tiles safely" and check it picks `mine.py` with the right arguments without reading the code. Inferred: this saves tokens and mistakes.
4. One command per line, strict grammar. Extend `commands.txt` handling in `copilot.py` so only lines like `mine down 20` parse; unknown names or bad arguments write a reason into `status.txt` instead of being guessed. (Mindcraft's command block.)
   Test: write 10 good and 10 bad lines (typos, missing numbers) to a test file and check each outcome; no key is sent for bad lines.
5. Turn-history limits and a notes file. New `terraria/notes.md` read at the start of each session: house position, chest places, current stage from fresh_start.md, what killed us. Per turn, send only the last 2 screenshots and last 10 status lines. (BALROG's separate image/text limits; Continual Harness idea of self-edited notes, inferred.)
   Test: end a session, start a new one with no chat history, and see whether Claude resumes the right stage from the notes alone.
6. Stage checklist with "done when" tests. Turn the table in `fresh_start.md` section 1 into `terraria/stages.json` (goal, check Claude can verify from a screenshot, next stage). (Voyager's curriculum, inferred as a loose fit because ours is hand-written.)
   Test: show Claude 5 screenshots from different points of a run; it must name the right stage and the missing item.

## Not worth it here

- Voyager and Mindcraft code: both need a game API or mods. Only their ideas apply.
- TerrarAI: mod-based, 2019, no maintenance.
- Pokemon projects that read emulator memory (Starter, GeminiPlaysPokemonLive, `adenta/fire_red_agent` which I saw only through a Hacker News post and its API page). Rule breaker.
- NitroGen: gamepad output, unclear license, no Terraria support seen, a large model on a laptop (inferred).
- BALROG, Orak, GamingAgent as benchmarks: designed to score models, not to keep one character alive. Terraria is in none of them (confirmed only for Orak).
- "Game agent skills" collections (e.g. awesome-gamedev-agent-skills, ag-kit, Claude-Code-Game-Studios): I saw only third-party listings, not the repos. They appear to help build games, not play them. Nothing found for playing.

## Could not confirm

- Any LLM or pixel-based Terraria agent: searches found only TerrarAI (2019) and a 2016 hobby repo. None found does what we do.
- Last-commit dates for Cradle, BALROG and others come from the API "pushed_at" field, which can count branch pushes, not only releases.
- Official Gemini Plays Pokemon and Claude Plays Pokemon code: no public repo link found.
- Last-push date for GeminiPlaysPokemonLive.
- NitroGen license text and whether it runs well on this laptop.
- Cradle's skill examples for RDR2 and Stardew were not visible on the README page.
