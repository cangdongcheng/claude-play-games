"""core/fear_film.py   Today's live check (claude_01, 20 Dec) replayed through the live senses and fear.py. No game, no key.

    fear_film.py sense     the live senses (live.film_source + live.Live, as `live.py look --film`) on the whole film -> cache
    fear_film.py           fear over time from the cache and the key log; a short table and the moments it rose

The key log's t and the film's picture time are the same clock (watch_player / film_me write both from one begin).
What the key log gives fear: the Intent just sent (use held = the pick working; left/right = a walk). What the film gives:
the State as the live verbs would get it (life, things seen, ground reading, dark).
"""
import json, os, sys, tempfile, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "limbs"), os.path.dirname(HERE)]

FILM = "E:/Claude Play Games/videos/claude_01"
CACHE = os.path.join(tempfile.gettempdir(), "fear_film_cache"); os.makedirs(CACHE, exist_ok=True)
OUT = os.path.join(CACHE, "claude_01_looks.npz")


def sense(every=2):
    import live, game
    g = game.Game(dry=True, life=100, source=live.film_source(FILM + ".mkv", 0.0, every))
    g.full = 10 ** 6                    # the red count is kept raw (last column); full life = its median while in the world and unhurt (replay)
    io = live.Live(g, film=True); rows = []; grids = []; ats = []; gi = []; foes = []; t0 = time.time()
    try:
        while True:
            s = io.sense()
            rows.append((s.t, s.x, s.y, s.vx, s.vy, s.life, s.life_known, len(s.foes), s.night, float(g.s.time), float(g.red())))
            foes.append([(f[0] - s.x, f[1] - s.y) for f in s.foes][:8])
            if s.grid is not None:
                grids.append(np.asarray(s.grid, np.int8)[:66, :120]); ats.append(s.at); gi.append(len(rows) - 1)
            if len(rows) % 300 == 0: print(f"{s.t:.1f} s film, {time.time() - t0:.0f} s wall, {len(grids)} readings", flush=True)
    except (live.Stop, EOFError):
        pass
    g.close()
    G = np.full((len(grids), 66, 120), 4, np.int8)
    for k, q in enumerate(grids): G[k, :q.shape[0], :q.shape[1]] = q
    np.savez_compressed(OUT, look=np.array(rows, np.float64), grid=G, at=np.array(ats, np.int32), gi=np.array(gi, np.int32),
                        foes=np.array(json.dumps(foes)))
    print("saved", OUT, len(rows), "looks", len(grids), "readings")


if __name__ == "__main__":
    if sys.argv[1:2] == ["sense"]: sense(); sys.exit(0)
    import fear; fear.replay_film(OUT, FILM + ".jsonl")
