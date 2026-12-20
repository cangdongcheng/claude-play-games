"""core/film_me.py   Film MY play with my key presses, exactly as the player's was filmed: claude_NN.mkv + claude_NN.jsonl + claude_NN.json.
    film_me.py [MINUTES=30]        ends by itself, or when core/film_me.stop appears (core/record.py makes and removes it)

The player, 20 Dec: "Future calibration should also include your own tests playing in the game with key press as well as the
video footage, so you can see what you are doing and what you have been doing, and what is a domain gap between real and simulator."
None of the Claude 4 sessions of 19-20 Dec was filmed. From now on no live run without this.

It is `watch_player.watch`: only while Terraria is in front, only the game's own keys and the mouse (my keys go in through the
same Windows input as the player's, so the same reader sees them). No sound. To the game drive, films.folder()."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
STOP = os.path.join(HERE, "film_me.stop")

MAX = 180.0


def minutes(argv):
    """The one argument, MINUTES (default 30). Anything else is an error, never taken and ignored (20 Dec: live.py wait --park);
    more than MAX is said, not silently cut."""
    if len(argv) > 1: raise SystemExit(f"film_me.py takes one argument, MINUTES; also given: {argv[1:]}")
    if not argv: return 30.0
    try: m = float(argv[0])
    except ValueError: raise SystemExit(f"film_me.py MINUTES must be a number, not {argv[0]!r}")
    if m > MAX: print(f"film_me.py: {m:g} minutes asked, {MAX:g} is the most: filming {MAX:g}", flush=True)
    return min(MAX, m)


if __name__ == "__main__":
    m = minutes(sys.argv[1:])
    import watch_player
    if os.path.exists(STOP): os.remove(STOP)
    watch_player.watch(m, prefix="claude", stop=STOP, light=os.environ.get("FILM_ME_OLD") != "1")      # light since 20 Dec night (the old pipeline slowed the game); FILM_ME_OLD=1: as before
