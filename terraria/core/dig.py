"""core/dig.py   Digging in the film archive (22 Dec): what data exists and what the player's two Eye runs hold. Offline only: reads films
and key logs, sends no input, never starts the game. Never opens player_04 (an exam world, off limits).

    dig.py cat                         every film's size, length, picture size, rate, key log or not, 3 brightness samples
                                       -> runs/dig/catalogue.json
    dig.py keys FILM [T0 T1]           the key log as labels: pointer rests, use onsets, turns, per-minute activity -> runs/dig/keys_FILM.json
    dig.py hover FILM T0 T1 [N]        N pointer rests (no use held) sampled evenly in T0..T1: is the game naming something under the
                                       pointer (name_at's outlined-text test)? -> runs/dig/hover_FILM_T0.json + a contact sheet
    dig.py sheet FILM OUT T [T ...]    whole pictures at these times, pointer ringed from the key log, 4 a row, half size
    dig.py crops FILM OUT T [T ...]    the kill camera's crop (replay.cam_crop) of each time saved as OUT/TTTTT.png (tenths of a second)

Pointer place in the film: the key log's mouse is a share of the game's picture seen from its middle (watch_player.line), so
pixel = ((mx + .5) * W, (my + .5) * H).
"""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
VID = "E:/Claude Play Games/videos"
OUT = os.path.join(HERE, "runs", "dig")
BANNED = "player_04"


def _path(film):
    if BANNED in film: raise SystemExit("player_04 is off limits")
    return film if os.path.isabs(film) else os.path.join(VID, film if film.endswith(".mkv") else film + ".mkv")


def keylog(film):
    p = _path(film)[:-4] + ".jsonl"
    if BANNED in p: raise SystemExit("player_04 is off limits")
    rows = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            try: d = json.loads(ln)
            except ValueError: continue
            if "t" in d and "mouse" in d: rows.append((d["t"], set(d["keys"]), d["mouse"][0], d["mouse"][1]))
    return rows


def grab(film, times):
    """{t: rgb array} at the first picture at or after each t (sorted seeks; one decoder)."""
    import av
    c = av.open(_path(film)); st = c.streams.video[0]; out = {}
    for t in sorted(times):
        c.seek(int(max(0, t - 2.5) / st.time_base), stream=st, backward=True)
        for fr in c.decode(st):
            if fr.pts is None: continue
            if float(fr.pts * st.time_base) >= t - 1e-3: out[t] = fr.to_ndarray(format="rgb24"); break
    c.close(); return out


def pointer_px(rows, t, W, H):
    i = min(range(len(rows)), key=lambda k: abs(rows[k][0] - t)) if len(rows) < 2000 else _bisect(rows, t)
    _, _, mx, my = rows[i]; return (mx + .5) * W, (my + .5) * H


def _bisect(rows, t):
    import bisect
    ts = [r[0] for r in rows] if not hasattr(_bisect, "c") or _bisect.c[0] is not rows else _bisect.c[1]
    _bisect.c = (rows, ts); i = bisect.bisect_left(ts, t); return min(max(i, 0), len(rows) - 1)


# ---------------------------------------------------------------- catalogue
def cat():
    import av
    out = []
    for p in sorted(glob.glob(os.path.join(VID, "*.mkv"))):
        n = os.path.basename(p)[:-4]
        if BANNED in n: continue
        r = {"film": n, "MB": round(os.path.getsize(p) / 1e6), "keys": os.path.exists(p[:-4] + ".jsonl"),
             "srt": os.path.exists(p[:-4] + ".srt") and os.path.getsize(p[:-4] + ".srt") > 0}
        try:
            c = av.open(p); st = c.streams.video[0]
            r.update(w=st.codec_context.width, h=st.codec_context.height, fps=float(st.average_rate or 0),
                     s=round(c.duration / 1e6, 1) if c.duration else None); c.close()
            if r["s"] and r["s"] > 20:
                fr = grab(p, [r["s"] * q for q in (.2, .5, .8)])
                r["lum"] = [round(float(a.mean()), 1) for _, a in sorted(fr.items())]
                r["sky"] = [round(float(a[int(a.shape[0] * .08):int(a.shape[0] * .28), int(a.shape[1] * .23):int(a.shape[1] * .78)].mean()), 1)
                            for _, a in sorted(fr.items())]
        except Exception as e: r["err"] = str(e)[:80]
        out.append(r); print(r, flush=True)
    os.makedirs(OUT, exist_ok=True)
    json.dump(out, open(os.path.join(OUT, "catalogue.json"), "w"), indent=0)


# ---------------------------------------------------------------- key log as labels
def keys(film, t0=0, t1=1e9, rest_s=.4, still=.006):
    rows = [r for r in keylog(film) if t0 <= r[0] <= t1]
    rests, onsets, turns, minute = [], [], [], {}
    i = 0; side = None; prev_use = False
    for k, (t, ks, mx, my) in enumerate(rows):
        m = minute.setdefault(int(t // 60), {"n": 0, "side": 0, "use": 0, "jump": 0, "still_ptr": 0})
        m["n"] += 1; m["side"] += bool(ks & {"left", "right"}); m["use"] += "use" in ks; m["jump"] += "jump" in ks
        u = "use" in ks
        if u and not prev_use: onsets.append((round(t, 2), mx, my))
        prev_use = u
        s = "left" if "left" in ks and "right" not in ks else "right" if "right" in ks and "left" not in ks else None
        if s and side and s != side: turns.append((round(t, 2), s))
        if s: side = s
    # pointer rests: the pointer within `still` (share of the picture) for >= rest_s, use not held at any point
    j = 0
    while j < len(rows):
        k = j
        while k + 1 < len(rows) and abs(rows[k + 1][2] - rows[j][2]) < still and abs(rows[k + 1][3] - rows[j][3]) < still \
                and "use" not in rows[k + 1][1] and rows[k + 1][0] - rows[k][0] < .2:
            k += 1
        if rows[k][0] - rows[j][0] >= rest_s and "use" not in rows[j][1]:
            mx, my = rows[j][2], rows[j][3]
            if abs(mx) > .04 or abs(my) > .06:            # not on my own body
                rests.append((round(rows[j][0], 2), round(rows[k][0] - rows[j][0], 2), mx, my))
        j = k + 1
    for m in minute.values():
        n = max(1, m["n"]); m.update({q: round(m[q] / n, 2) for q in ("side", "use", "jump")}); del m["still_ptr"]
    res = {"film": film, "t0": t0, "t1": t1, "rows": len(rows), "use_onsets": len(onsets), "turns": len(turns), "rests": len(rests),
           "rest_s": rest_s, "minutes": minute, "rest_list": rests, "onset_list": onsets, "turn_list": turns}
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, f"keys_{film}.json"), "w"))
    print(film, t0, t1, "rows", len(rows), "use onsets", len(onsets), "turns", len(turns), "pointer rests", len(rests))
    return res


# ---------------------------------------------------------------- hover names at pointer rests
def hover(film, t0, t1, n=40):
    import name_at
    res = keys(film, t0, t1); rows = keylog(film)
    rs = res["rest_list"]
    if not rs: print("no rests"); return
    pick = [rs[int(i * len(rs) / n)] for i in range(min(n, len(rs)))]
    times = [r[0] + min(.3, r[1] / 2) for r in pick]
    fr = grab(film, times); out = []; tiles = []
    for (t0r, dur, mx, my), t in zip(pick, times):
        a = fr.get(t)
        if a is None: continue
        H, W = a.shape[:2]; px, py = (mx + .5) * W, (my + .5) * H
        _, crop = name_at.name_at(a, (px, py))
        out.append({"t": round(t, 2), "rest": dur, "ptr": [round(px), round(py)], "text": crop is not None})
        x0, y0 = int(max(0, px - 90)), int(max(0, py - 60)); c = Image.fromarray(a[y0:y0 + 130, x0:x0 + 260])
        d = ImageDraw.Draw(c); d.ellipse((px - x0 - 6, py - y0 - 6, px - x0 + 6, py - y0 + 6), outline=(255, 0, 255), width=2)
        d.rectangle((0, 0, 120, 14), fill=(0, 0, 0)); d.text((2, 1), f"{t:.1f} {'TEXT' if crop else '-'}", fill=(255, 255, 0))
        tiles.append(c)
    sheet = Image.new("RGB", (260 * 5, 130 * ((len(tiles) + 4) // 5)))
    for i, c in enumerate(tiles): sheet.paste(c, (260 * (i % 5), 130 * (i // 5)))
    os.makedirs(OUT, exist_ok=True); tag = f"{film}_{int(t0)}"
    sheet.save(os.path.join(OUT, f"hover_{tag}.jpg"), quality=85)
    json.dump(out, open(os.path.join(OUT, f"hover_{tag}.json"), "w"), indent=0)
    print("rests", len(rs), "sampled", len(out), "with text", sum(o["text"] for o in out), "->", f"runs/dig/hover_{tag}.jpg")


def sheet(film, out, times, half=True):
    rows = None
    try: rows = keylog(film)
    except OSError: pass
    fr = grab(film, times); tiles = []
    for t in times:
        a = fr.get(t)
        if a is None: continue
        im = Image.fromarray(a); d = ImageDraw.Draw(im)
        if rows:
            px, py = pointer_px(rows, t, a.shape[1], a.shape[0]); d.ellipse((px - 9, py - 9, px + 9, py + 9), outline=(255, 0, 255), width=3)
        d.rectangle((0, 0, 150, 22), fill=(0, 0, 0)); d.text((4, 4), f"{film} {t:.1f}", fill=(255, 255, 0))
        if half: im = im.resize((im.width // 2, im.height // 2))
        tiles.append(im)
    w, h = tiles[0].size; S = Image.new("RGB", (w * 4, h * ((len(tiles) + 3) // 4)))
    for i, c in enumerate(tiles): S.paste(c, (w * (i % 4), h * (i // 4)))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True); S.save(out, quality=85); print("->", out)


def crops(film, out, times):
    import replay
    fr = grab(film, times); os.makedirs(out, exist_ok=True)
    for t, a in fr.items():
        Image.fromarray(replay.cam_crop(a)).save(os.path.join(out, f"{int(round(t * 10)):05d}.png"))
    print(len(fr), "->", out)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == "cat": cat()
    elif a[0] == "keys": keys(a[1], *(float(x) for x in a[2:4]))
    elif a[0] == "hover": hover(a[1], float(a[2]), float(a[3]), int(a[4]) if len(a) > 4 else 40)
    elif a[0] == "sheet": sheet(a[1], a[2], [float(x) for x in a[3:]])
    elif a[0] == "crops": crops(a[1], a[2], [float(x) for x in a[3:]])


# ---------------------------------------------------------------- first swings: use pressed after >= GAP s without use
def first_swings(film, t0, t1, gap=3.0, n=30, before=0.0, tag=""):
    """use onsets that follow >= gap s with no use, pointer not in the bag's corner (top-left quarter): the player's reaction to
    something. A sheet of the middle 840 x 470 of the picture `before` s before each onset (0: at the onset), pointer ringed."""
    rows = [r for r in keylog(film) if t0 - gap <= r[0] <= t1]; last_use = -1e9; on = []
    for t, ks, mx, my in rows:
        if "use" in ks:
            if t - last_use >= gap and t >= t0 and not (mx < -.2 and my < -.15): on.append((t, mx, my))
            last_use = t
    pick = [on[int(i * len(on) / n)] for i in range(min(n, len(on)))]
    times = [p[0] - before for p in pick]; fr = grab(film, times); tiles = []; meta = []
    for (t, mx, my), tt in zip(pick, times):
        a = fr.get(tt)
        if a is None: continue
        H, W = a.shape[:2]; px, py = (mx + .5) * W, (my + .5) * H
        im = Image.fromarray(a[H // 2 - 235:H // 2 + 235, W // 2 - 420:W // 2 + 420]); d = ImageDraw.Draw(im)
        qx, qy = px - (W // 2 - 420), py - (H // 2 - 235); d.ellipse((qx - 10, qy - 10, qx + 10, qy + 10), outline=(255, 0, 255), width=3)
        d.rectangle((0, 0, 170, 20), fill=(0, 0, 0)); d.text((3, 3), f"#{len(tiles)} {tt:.1f}", fill=(255, 255, 0))
        tiles.append(im.resize((420, 235))); meta.append({"i": len(meta), "t_onset": round(t, 2), "t_pic": round(tt, 2), "ptr": [round(px), round(py)]})
    S = Image.new("RGB", (420 * 4, 235 * ((len(tiles) + 3) // 4)))
    for i, c in enumerate(tiles): S.paste(c, (420 * (i % 4), 235 * (i // 4)))
    os.makedirs(OUT, exist_ok=True); name = f"swings_{film}_{int(t0)}{tag}"
    S.save(os.path.join(OUT, name + ".jpg"), quality=82); json.dump({"onsets_total": len(on), "shown": meta}, open(os.path.join(OUT, name + ".json"), "w"), indent=0)
    print(film, t0, t1, "first swings", len(on), "shown", len(tiles), "->", name)


if __name__ == "__main__" and sys.argv[1:2] == ["swings"]:
    a = sys.argv[2:]; first_swings(a[0], float(a[1]), float(a[2]), n=int(a[3]) if len(a) > 3 else 24, before=float(a[4]) if len(a) > 4 else 0.0)


def strip(film, t0, t1, step, boost=1.0, cols=4, tag="", half_w=420, half_h=235):
    """a contact sheet of the middle (2*half_w x 2*half_h) of the picture every `step` s, pointer ringed, brightened by `boost`."""
    rows = keylog(film); times = list(np.arange(t0, t1 + 1e-6, step)); fr = grab(film, times); tiles = []
    for t in times:
        a = fr.get(t)
        if a is None: continue
        H, W = a.shape[:2]; px, py = pointer_px(rows, t, W, H)
        c = a[H // 2 - half_h:H // 2 + half_h, W // 2 - half_w:W // 2 + half_w].astype(np.float32) * boost
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        qx, qy = px - (W // 2 - half_w), py - (H // 2 - half_h); d.ellipse((qx - 10, qy - 10, qx + 10, qy + 10), outline=(255, 0, 255), width=2)
        d.rectangle((0, 0, 150, 20), fill=(0, 0, 0)); d.text((3, 3), f"{film[-2:]} {t:.1f}", fill=(255, 255, 0)); tiles.append(im)
    w, h = tiles[0].size; S = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)))
    for i, c in enumerate(tiles): S.paste(c, (w * (i % cols), h * (i // cols)))
    os.makedirs(OUT, exist_ok=True); p = os.path.join(OUT, f"strip_{film}_{int(t0)}_{int(t1)}{tag}.jpg"); S.save(p, quality=85); print("->", p)


if __name__ == "__main__" and sys.argv[1:2] == ["strip"]:
    a = sys.argv[2:]; strip(a[0], float(a[1]), float(a[2]), float(a[3]), float(a[4]) if len(a) > 4 else 1.0, tag=a[5] if len(a) > 5 else "")


def labsheet(film, t0, t1, step, boost=1.0, name="lab"):
    """kill-camera crops (512 x 192, replay.cam_crop) every `step` s, brightened, a 64 px grid with numbers, 2 a row, for labelling
    by eye in the truth files' pixels. Also saves the raw crops under runs/dig/NAME/TTTTT.png (replay's folder source)."""
    import replay
    times = [round(float(t), 2) for t in np.arange(t0, t1 + 1e-6, step)]; fr = grab(film, times)
    d0 = os.path.join(OUT, name); os.makedirs(d0, exist_ok=True); tiles = []
    for t in times:
        a = fr.get(t)
        if a is None: continue
        c = replay.cam_crop(a); Image.fromarray(c).save(os.path.join(d0, f"{int(round(t * 10)):05d}.png"))
        im = Image.fromarray(np.clip(c.astype(np.float32) * boost, 0, 255).astype(np.uint8)).resize((768, 288), Image.NEAREST)
        d = ImageDraw.Draw(im)
        for x in range(0, 512, 64): d.line((x * 1.5, 0, x * 1.5, 288), fill=(0, 90, 160)); d.text((x * 1.5 + 2, 278), str(x), fill=(0, 200, 255))
        for y in range(0, 192, 64): d.line((0, y * 1.5, 768, y * 1.5), fill=(0, 90, 160)); d.text((2, y * 1.5 + 2), str(y), fill=(0, 200, 255))
        d.rectangle((640, 0, 768, 14), fill=(0, 0, 0)); d.text((644, 1), f"{t:.1f}", fill=(255, 255, 0)); tiles.append(im)
    for k in range(0, len(tiles), 8):
        S = Image.new("RGB", (768 * 2, 288 * 4))
        for i, c in enumerate(tiles[k:k + 8]): S.paste(c, (768 * (i % 2), 288 * (i // 2)))
        S.save(os.path.join(OUT, f"{name}_{k // 8}.jpg"), quality=88)
    print(name, len(tiles), "crops, sheets", (len(tiles) + 7) // 8)


if __name__ == "__main__" and sys.argv[1:2] == ["labsheet"]:
    a = sys.argv[2:]; labsheet(a[0], float(a[1]), float(a[2]), float(a[3]), float(a[4]), a[5])


def zoom(film, times, name, box=(320, 180, 960, 540), boost=1.0):
    """box (film px) of each time at full size, a grid every 64 film px numbered in film px, 2 a row: for reading text and
    placing labels in the film's own pixels."""
    fr = grab(film, times); tiles = []; x0, y0, x1, y1 = box
    for t in times:
        a = fr.get(t)
        if a is None: continue
        im = Image.fromarray(np.clip(a[y0:y1, x0:x1].astype(np.float32) * boost, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for x in range((x0 // 64 + 1) * 64, x1, 64): d.line((x - x0, 0, x - x0, y1 - y0), fill=(0, 70, 130)); d.text((x - x0 + 2, y1 - y0 - 12), str(x), fill=(0, 200, 255))
        for y in range((y0 // 64 + 1) * 64, y1, 64): d.line((0, y - y0, x1 - x0, y - y0), fill=(0, 70, 130)); d.text((2, y - y0 + 2), str(y), fill=(0, 200, 255))
        d.rectangle((0, 0, 110, 14), fill=(0, 0, 0)); d.text((3, 1), f"{film[-2:]} {t}", fill=(255, 255, 0)); tiles.append(im)
    w, h = tiles[0].size; S = Image.new("RGB", (w * 2, h * ((len(tiles) + 1) // 2)))
    for i, c in enumerate(tiles): S.paste(c, (w * (i % 2), h * (i // 2)))
    S.save(os.path.join(OUT, name + ".jpg"), quality=90); print("->", name)


if __name__ == "__main__" and sys.argv[1:2] == ["zoom"]:
    a = sys.argv[2:]; zoom(a[0], [float(x) for x in a[2:]], a[1])


def hoverscan(film, t0, t1, step=2.0, tag=""):
    """every `step` s: is the game naming something under the pointer (name_at), pointer outside the bag's corner (x < 45 % and
    y < 32 % of the picture)? A sheet of every crop found (x3 as name_at gives it, cut to 360 x 60) with its time."""
    import name_at, av
    rows = keylog(film); c = av.open(_path(film)); st = c.streams.video[0]; hits = []; n = 0
    c.seek(int(max(0, t0 - 2) / st.time_base), stream=st, backward=True); nxt = t0
    for fr in c.decode(st):
        if fr.pts is None: continue
        t = float(fr.pts * st.time_base)
        if t < nxt: continue
        if t > t1: break
        nxt = t + step
        i = _bisect(rows, t); _, ks, mx, my = rows[i]
        if mx < -.05 and my < -.18: continue
        a = fr.to_ndarray(format="rgb24"); H, W = a.shape[:2]; n += 1
        _, im = name_at.name_at(a, ((mx + .5) * W, (my + .5) * H))
        if im is not None: hits.append((round(t, 1), [round((mx + .5) * W), round((my + .5) * H)], "use" in ks, im))
    c.close()
    tiles = []
    for t, p, u, im in hits:
        im = im.crop((0, 0, min(im.width, 360), min(im.height, 60))); T = Image.new("RGB", (420, 62)); T.paste(im, (60, 1))
        ImageDraw.Draw(T).text((2, 20), f"{t:.0f}", fill=(255, 255, 0)); tiles.append(T)
    if tiles:
        S = Image.new("RGB", (420 * 4, 62 * ((len(tiles) + 3) // 4)))
        for i, T in enumerate(tiles): S.paste(T, (420 * (i % 4), 62 * (i // 4)))
        S.save(os.path.join(OUT, f"hoverscan_{film}_{int(t0)}{tag}.jpg"), quality=88)
    json.dump({"film": film, "t0": t0, "t1": t1, "step": step, "looked": n, "found": [(t, p, u) for t, p, u, _ in hits]},
              open(os.path.join(OUT, f"hoverscan_{film}_{int(t0)}{tag}.json"), "w"))
    print(film, t0, t1, "looked", n, "named-at-pointer", len(hits))


if __name__ == "__main__" and sys.argv[1:2] == ["hoverscan"]:
    a = sys.argv[2:]; hoverscan(a[0], float(a[1]), float(a[2]), float(a[3]) if len(a) > 3 else 2.0)
