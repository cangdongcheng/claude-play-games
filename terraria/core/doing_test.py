"""core/doing_test.py   The record of what I am doing (core/doing.py), offline: no game, no key.

    doing_test.py            all three below, then ALL OK / SOMETHING IS WRONG
    (1) stand   the live record from a stand-in loop body (loop_test.Stand: LoopBody on paper) matches what the body was told:
                walk, swing held and turned (side locked), dig, torch placed, pointer moved, nothing held; the compact row round-trips
    (2) film    60 moments of claude_44 / 56 / 65 labelled by eye BEFORE any record (doing_labels.json): the record from the key log
                (+ the text read from the picture) agrees on swing visible, pointer place (within PTR_R tiles) and text near me
                in at least 9 of 10 of each
    (3) regions cover the labelled swing, pointer and text in at least 9 of 10, and cover at most 15 % of the picture on average
    (4) cost    one LoopBody.doing() call (feed + row) under 1 ms
Pictures: runs/doing/frames/mNN.png (cached from the films; grabbed again from the film when missing)."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), "limbs"), os.path.dirname(HERE)) if p not in sys.path]
import numpy as np
import doing

LABELS = os.path.join(HERE, "doing_labels.json")
FRAMES = os.path.join(HERE, "runs", "doing", "frames")


def stand(check):
    import loop_test
    B = loop_test.Stand()
    B.keys = dict(B.keys, Down=0x53, MouseRight="R")          # the stand-in profile, with the two keys it lacks
    def tick(cmds, n=1):
        d = None
        for _ in range(n): B.apply(cmds); B.e.advance(.1); d = B.doing()
        return d
    d = tick({"legs": {"move": "east"}}, 2)
    check(d.keys["right"] and not d.keys["left"] and not d.keys["use"] and d.swing["active"] is False, f"walk east: right held, nothing else, no swing ({d.row()['k']})")
    sw = {"hand": {"item": "sword", "use": True}}
    d = tick(dict(sw, pointer={"toward": "east"}), 4)
    side0 = d.swing["side"]
    d = tick(dict(sw, pointer={"toward": "west"}), 3)
    check(d.keys["use"] and d.swing["active"] and side0 == 1 and d.swing["side"] == 1 and d.pointer[0] < .5 and d.kind == "melee" and d.item == "Wooden Sword",
          f"swing held, pointer turned west: the side stays east (locked), melee from the bar's name ({d.swing}, pointer {d.pointer})")
    d = tick({"pointer": {"toward": "west"}}, 1); a1 = d.swing["active"]
    d = tick({"pointer": {"toward": "west"}}, 6)
    check(a1 and d.swing["active"] is False and not d.keys["use"], "use let go: the swing goes on SWING_TAIL, then ends")
    d = tick(dict(sw, pointer={"toward": "west"}), 2)
    check(d.swing["side"] == -1, f"use down again with the pointer west: the new swing is locked west ({d.swing['side']})")
    d = tick({"hand": {"item": "pick", "use": True}, "pointer": {"at": [2, 1]}}, 5)
    ch = [c for c in d.changed if c[3] == "tile dug"]
    tx = doing.to_tiles(d.pointer)
    check(d.kind == "tool" and ch and abs(ch[-1][1] - tx[0]) <= 1 and abs(ch[-1][2] - tx[1]) <= 1 and d.tilebox,
          f"dig at tile (2, 1): 'tile dug' recorded at the pointer's tile ({ch[-1:] if ch else None}, pointer {tuple(round(v, 1) for v in tx)}), tile box shown")
    d = tick({"hand": {"item": "torch", "use": True}, "pointer": {"at": [-1, 0]}}, 5)
    check(d.kind == "torch" and any(c[3] == "torch placed" for c in d.changed) and d.light == doing.TORCH_R, f"torch placed: recorded, light {d.light} tiles")
    p0 = d.pointer; d = tick({"pointer": {"toward": "up", "far": True}}, 2)
    check(d.pointer != p0 and d.pointer[1] < .3 and not d.keys["use"], f"pointer moved far up: recorded ({tuple(round(v, 2) for v in d.pointer)})")
    d = tick({}, 35)
    check(not any(v for v in d.keys.values()) and d.swing["active"] is False and not d.changed, "nothing held: no key, no swing, the changes forgotten after CHANGED_S")
    r = d.row(); back = doing.Doing.from_row(json.loads(json.dumps(r)))
    check(back.keys == d.keys and back.pointer == tuple(r["p"]) and back.swing["active"] == d.swing["active"], f"row round-trips through json ({json.dumps(r)[:120]}...)")
    # (4) cost: one call of the body's hook
    tick({"hand": {"item": "sword", "use": True}, "legs": {"move": "east"}, "pointer": {"toward": "east"}}, 3)
    n = 300; t0 = time.perf_counter()
    for _ in range(n): B.doing().row()
    ms = (time.perf_counter() - t0) / n * 1000
    check(ms < 1.0, f"one doing() + row: {ms:.3f} ms (limit 1 ms)")
    return ms


def frame(m):
    from PIL import Image
    p = os.path.join(FRAMES, f"m{m['i']:02d}.png")
    if os.path.exists(p): return np.asarray(Image.open(p).convert("RGB"))
    import dig
    return dig.grab(m["film"], [m["t"]])[m["t"]][:, :1280]


def film(check):
    L = json.load(open(LABELS, encoding="utf-8"))["moments"]
    films = {}; tally = {k: [0, 0] for k in ("swing", "pointer", "text")}; cover = {k: [0, 0] for k in ("swing", "pointer", "text")}
    areas, miss = [], []
    for m in sorted(L, key=lambda m: (m["film"], m["t"])):
        F = films.setdefault(m["film"], doing.Film(m["film"]))
        a = frame(m); d = F.at(m["t"], picture=a); H, W = a.shape[:2]; tp = W / doing.TILES_ACROSS
        regs = doing.regions(d, a.shape); mk = doing.mask(regs, a.shape); areas.append(mk.mean())
        def agree(k, ok):
            tally[k][0] += bool(ok); tally[k][1] += 1
            if not ok: miss.append(f"{k} #{m['i']} {m['film']} {m['t']}")
        def covered(k, pts):
            for x, y in pts:
                ok = mk[min(H - 1, max(0, int(y))), min(W - 1, max(0, int(x)))]; cover[k][0] += bool(ok); cover[k][1] += 1
                if not ok: miss.append(f"{k} not covered #{m['i']} at {x},{y}")
        if m["swing"] is not None: agree("swing", bool(d.swing and d.swing["active"]) == m["swing"])
        px = d.pointer and (d.pointer[0] * W, d.pointer[1] * H)
        agree("pointer", px is not None and np.hypot(px[0] - m["pointer"][0], px[1] - m["pointer"][1]) <= doing.PTR_R * tp)
        if m["text"] is not None: agree("text", bool(d.text) == m["text"])
        if m["menu"]: continue
        covered("pointer", [m["pointer"]])
        if m["swing_at"]: covered("swing", [m["swing_at"]])
        covered("text", m["text_at"])
    for k, (a, n) in tally.items(): check(n and a >= .9 * n, f"film record agrees with the eye on {k}: {a} of {n}")
    for k, (a, n) in cover.items(): check(n and a >= .9 * n, f"regions cover the {k} seen by eye: {a} of {n}")
    share = float(np.mean(areas)); check(share <= .15, f"regions cover {100 * share:.1f} % of the picture on average (at most 15 %; max {100 * max(areas):.1f} %)")
    for x in miss: print("     miss:", x)
    return tally, cover, share


def main():
    ok = True
    def check(good, what):
        nonlocal ok; ok = ok and bool(good); print(("ok   " if good else "BAD  ") + what, flush=True)
    t0 = time.time(); stand(check); film(check)
    print(f"({time.time() - t0:.1f} s)")
    print("doing_test: ALL OK" if ok else "doing_test: SOMETHING IS WRONG"); return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
