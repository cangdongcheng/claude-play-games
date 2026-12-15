# Claude Play Games

Small helpers that let Claude play games on this laptop while a person watches,
talks and can step in at any moment.

Claude sees the game through occasional screenshots, seconds apart. That is fine for
deciding what to do and far too slow for surviving. So the work is split:

- **Scripts** handle reflexes: they read the screen many times a second, then move, fight, heal and retreat.
- **Claude** handles decisions: what to do next, and what to fix when something goes wrong.
- **The player** can interrupt either one by voice or hotkey.

The scripts only read pixels from the game window and send ordinary key and mouse input.
They do not read or change game memory or save files. They are for singleplayer.

## Terraria

| Script | What it does | Status |
| --- | --- | --- |
| `chat.py` | Natural conversation: hears the player, speaks Claude's replies, V opens a typing box | Heard real speech well; faster interruption tested only in simulation; typing box never tried |
| `copilot.py` | Stays running, obeys commands and hotkeys, freezes the game when unsure | Freezing, resuming and hotkeys work in the game; `fight` mode never run |
| `windows.py` | Freezes and unfreezes the game by changing the front window | Works |
| `listener.ps1` | Offline voice commands for `copilot.py` | 32 of 32 generated test phrases correct; never used with a real voice |
| `fight.py` | Strafes above enemies with the Zenith, retreats when hurt | Cleared a Martian invasion from 26% to the end; the retreat was never triggered |
| `probe_hunter.py` | Clears Harpies, stops attacking when a rare creature appears | Found a Martian Probe without killing it |
| `track_probe.py` | Flies toward a Martian Probe's green light | Never locked on; the probe spotted the player during a search pass |
| `voice_check.py`, `chat_check.py`, `cutin_check.py` | Test speech and interruptions without a microphone | Work |
| `wait_heard.py`, `freeze_now.py` | Small tools Claude uses while playing | Work |
| `read_check.py` | Prints what `copilot.py` reads from the screen | Works |
| `live_check.py` | Tests freezing and hotkeys in the game | All pass; the F9 check needs room to climb |

### Talking to Claude

`chat.py` is the main way: just talk. Whisper (`small`, about 460 MB) turns speech into text on this
computer, which takes about 3.5 seconds a sentence, and Claude reads it between moves.
Talking over Claude cuts it off. A headset makes that much more reliable.

### Fixed commands

These skip Claude, so they act at once. The spoken ones need `copilot.py` without `--no-mic`.

| Say | Key | Effect |
| --- | --- | --- |
| "go up", "fly up" | F9 | Climb and stay high for 10 seconds |
| "go down", "go left", "go right" | | Move that way |
| "heal", "heal now" | F10 | Drink a healing potion |
| "pause", "pause game" | | Freeze the game |
| "resume", "keep going" | | Carry on |
| "stop", "stop playing" | F8 | Freeze the game and quit |

Moving the mouse, or pressing Alt or Win, is also meant to freeze the game.
Do not press Escape to pause: while Claude controls the screen, Escape stops Claude.

The microphone is on only while `chat.py` or `copilot.py` runs. Recognition is offline and audio is not saved.

### Running it

Needs Windows, Python with `requirements.txt`, and Terraria in a 16:9 window.

```powershell
python terraria\copilot.py --minutes 10
```

It waits until told what to do. Add a line such as `fight 60` or `hover 20` to
`terraria\commands.txt` to start a mode. `--no-mic` turns listening off and `--mute` turns speech off.

It assumes this setup:

- **Pause When Unfocused is on** (Settings > General). Without it, freezing does not protect the player.
- The Zenith is in hotbar slot 1, selected with mouse button 5.
- The player is on a flying mount, and W/A/S/D, H and Escape have their default uses.
- The character has 500 health, and the info accessories (Shellphone) show on the right.
