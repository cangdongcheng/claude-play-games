"""replay.py SEED [SECONDS] [FOES] [old]   film one practice run as an MP4 (made-up caves only: "true" caves are never drawn).
Left: only what the eyes returned at that moment (the first version drew the whole cave dimly, which looked as if the body saw it: it did not); foes in red, outlined only when they stand in the dark (the body cannot see them);
hearts pink, torches yellow, me white. Right: what the body believes (its atlas): black = unknown.
Top: time, life, radar count, foes seen, hits taken, hearts, the skill running. Written for the player's question:
"show me a replay of your training in simulation ... then we can decide if its a domain gap problem or sth else"."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
import av

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
seed = int(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 180; foes = float(sys.argv[3]) if len(sys.argv) > 3 else 6
os.environ["NEW_REFLEX"] = "1" if "new" in sys.argv else ""
import exam, body, skills
from world import EMPTY, SOLID, PLATFORM, WATER, DARK, ROPE, HEART

W, H, P = 64, 40, 10                                                  # tiles shown, pixels per tile
COL = {EMPTY: (70, 60, 50), SOLID: (150, 120, 90), PLATFORM: (170, 140, 60), WATER: (40, 80, 200), DARK: (0, 0, 0), ROPE: (200, 200, 120), HEART: (255, 60, 140)}
OUT = os.path.join(HERE, "..", "replays"); os.makedirs(OUT, exist_ok=True)
path = os.path.join(OUT, f"practice_{seed}{'_new' if 'new' in sys.argv else ''}.mp4")

KIND = "deep" if "deep" in sys.argv else "made"
w, put = exam.world(seed, KIND, foes); w.life = w.full = 100; w.torches, w.ropes = (50, 100) if "kit" in sys.argv else (15, 0)          # Claude Two's gear, or the player's (kit)
b = body.Body(exam.Practice(w), exam.Book())
box = av.open(path, "w"); vs = box.add_stream("libx264", rate=10); vs.width, vs.height = 2 * W * P + 10, H * P + 40; vs.pix_fmt = "yuv420p"
state = {"next": 0.0, "hits": 0}


def frame(wd):
    t = wd.tick / 60
    if t < state["next"]: return
    state["next"] = t + .1
    cx, cy = int(wd.x // 16) - W // 2, int(wd.y // 16) - H // 2 - 2
    img = Image.new("RGB", (vs.width, vs.height), (20, 20, 25)); d = ImageDraw.Draw(img)
    for i in range(W):
        for j in range(H):
            c, r = cx + i, cy + j
            g, (gx, gy) = state.get("view", (None, (0, 0)))
            if g is not None and 0 <= r - gy < g.shape[0] and 0 <= c - gx < g.shape[1] and g[r - gy, c - gx] != DARK:
                col = COL.get(int(g[r - gy, c - gx]), (255, 0, 255))        # what the eyes returned this moment, errors included
                d.rectangle([i * P, 40 + j * P, i * P + P - 1, 40 + j * P + P - 1], fill=col)
            bk = b.atlas.at(c, r); bc = COL.get(bk, (255, 0, 255)) if bk != DARK else (0, 0, 0)
            d.rectangle([W * P + 10 + i * P, 40 + j * P, W * P + 10 + i * P + P - 1, 40 + j * P + P - 1], fill=bc)
    for (c, r) in wd.lamps:
        for ox in (0, W * P + 10):
            x, y = ox + (c - cx) * P, 40 + (r - cy) * P
            if 0 <= x - ox < W * P and 40 <= y < vs.height: d.ellipse([x + 2, y + 2, x + P - 3, y + P - 3], fill=(255, 220, 60))
    seen = 0
    for f in wd.foes:
        x, y = (f["x"] / 16 - cx) * P, 40 + (f["y"] / 16 - cy - 1) * P
        lit = wd.light[int(np.clip(f["x"] // 16, 0, wd.w - 1)), int(np.clip(f["y"] // 16 - 1, 0, wd.h - 1))] > .1
        seen += lit
        if 0 <= x < W * P and 40 <= y < vs.height:
            d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(230, 40, 40) if lit else None, outline=(230, 40, 40), width=2)
    for ox in (0, W * P + 10):
        x, y = ox + (wd.x / 16 - cx) * P, 40 + (wd.y / 16 - cy) * P
        d.rectangle([x - 6, y - 30, x + 6, y], fill=(255, 255, 255))
    radar = sum(1 for f in wd.foes if np.hypot(f["x"] - wd.x, f["y"] - wd.y) < 50 * 16)
    sk = b.book.rows[-1]["skill"] if getattr(b, "book", None) and b.book.rows else ""
    d.text((6, 6), f"{t:5.1f} s   life {max(0, wd.life):3.0f}/100   radar {radar}   foes seen {seen}   hits {len(wd.hurt)}   hearts {wd.got}/{put}   "
                   f"{'DEAD: ' + wd.dead if wd.dead else ''}", fill=(255, 255, 255))
    d.text((6, 22), f"practice cave {seed} ({KIND}), body {'new reflexes' if 'new' in sys.argv else 'as used live'}        LEFT: what the eyes read this moment (black = unreadable)      "
                    f"RIGHT: what the body believes (black = unknown)", fill=(190, 190, 190))
    for p in vs.encode(av.VideoFrame.from_image(img)): box.mux(p)


_read = w.read


def read():
    g, at, h = _read(); state["view"] = (g, (int(at[0]), int(at[1]))); return g, at, h


w.read = read
b.io.film = frame
try:
    end = b.run(skills.hearts(b, secs, want=min(2, put)), secs + 20)
except Exception as e:
    end = "CRASH " + repr(e)
for p in vs.encode(): box.mux(p)
box.close()
print(path, "|", end, "| died:", w.dead, "| hits:", len(w.hurt), "| hearts:", w.got, "of", put, "| time:", round(w.tick / 60), "s")
with open(path[:-4] + ".txt", "w", encoding="utf8") as f:                                         # what the body decided, skill by skill
    f.write(f"practice cave {seed}: {end}; died: {w.dead}; hearts {w.got} of {put}; {round(w.tick / 60)} s\n")
    for h in w.hurt: f.write(f"  hurt at {h[0]:6.1f} s by {h[1]} ({h[2]})\n")
    for r in b.book.rows: f.write("  " + " ".join(f"{k}={v}" for k, v in r.items() if k not in ("where",)) + "\n")
