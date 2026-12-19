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

if __name__ == "__main__":
    import watch_player
    if os.path.exists(STOP): os.remove(STOP)
    watch_player.watch(min(180, float(sys.argv[1]) if len(sys.argv) > 1 else 30), prefix="claude", stop=STOP)
