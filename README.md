# Claude Play Games

Claude, an AI, learns to play Terraria on one laptop while a person watches, comments and can take over at any moment.

Claude sees the game only through screenshots, seconds apart. That is enough to decide and far too slow to survive, so the work is split in two:

- **Body:** a loop that reads the screen about 10 times a second and holds the keys: walk, dig, guard with the sword, stop when hurt.
- **Mind:** Claude, looking at a frozen game between runs: what to do next, what went wrong, what to fix.

One rule ties them together: every action carries a prediction, and a prediction with no outcome means stop, look, and fix it at the lowest level that failed.

The scripts read pixels from the game window and send ordinary key and mouse input. They do not read or change game memory or save files. Singleplayer only.

## Where things are

| Path | What |
| --- | --- |
| `terraria/core/` | The current system. `live.py` is the only path that sends input; `loop.py` is the body |
| `terraria/core/LIVE.md` | What is proven in the live game, and what comes next |
| `terraria/core/world.py`, `foes.py`, `scenario.py`, `goals.py` | Simulations by level: body, one enemy, scenarios, decisions |
| `docs/` | Design notes, test records and reflections, by date. Start with `design_2026-12-20.md` and `compare_2026-12-21.md` |
| `terraria/deaths.md` | Every death and its cause |
| `terraria/retired/` | Earlier scripts (boss fights, exploring, voice), kept for reference; its README lists them |

## State

Early. The person kills the first boss from a new character in about two and a half hours; Claude is far from that. The simulations are calibrated from film, and most of the current system has not yet been validated in the live game.

## Running it

Windows, Python with `requirements.txt`, and Terraria in a 1920x1080 window with Pause When Unfocused on. The code is tied to one laptop (fixed paths, one screen layout), and films and model files are not in the repo, so expect to adapt it.

## Utilities

Small helpers for a person playing. They watch the screen and send no keys.

- `terraria/merchant_alert.py`: watches the chat corner for "... the Traveling Merchant has arrived!", then pauses the game and beeps until you click on it. Run `python merchant_alert.py --again` from `terraria/` and leave it open; `--no-pause` only beeps, `--resume` restarts a game it stopped. Windows only. Build the font file once with `python core/gamefiles.py build` (it comes from your installed game and is not in the repo), and keep the game's bottom left corner uncovered.

## About

A fan project, not affiliated with or endorsed by Re-Logic. Terraria, its item pictures and the screenshots here belong to Re-Logic.

The code is under the MIT licence (see `LICENSE`). That licence covers the code and the records, not the game's art.
