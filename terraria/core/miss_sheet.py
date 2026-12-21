"""After a miss: the same unit where it WORKED beside where it MISSED, from the film and the events. Offline; sends nothing.

The player found the sand and the cactus (21 Dec) without a wiki: the unit had worked in dirt and failed on the sand hill, and a cactus
is like the trees that had already stopped me. That is a contrast and a likeness, and both are in my own films. This sheet puts the
contrast in front of me: for each outcome of one unit, the picture as it began and as it ended, with what the unit said.

    miss_sheet.py FILM UNIT [--events FILE] [--out DIR] [--max N]     FILM = path of the film without its ending

It answers nothing itself. The reader asks: what is in every MISSED picture and in no WORKED one (ground, things standing on it, light,
my place in it), and what already-known cause looks like this one.
"""
import os, sys, json, argparse

CORE = os.path.dirname(os.path.abspath(__file__))
BOX = (428, 160, 1028, 660)          # points of the 1456 x 819 view, the player in the middle
CELL = (480, 400)


def outcomes(events, unit, t0, t1):
    out = []
    for line in open(events, encoding="utf-8"):
        try: e = json.loads(line)
        except ValueError: continue
        if e.get("event") in ("done", "no outcome") and e.get("unit") == unit and t0 < e.get("t", 0) < t1 and e.get("seconds") is not None: out.append(e)
    return out


def sheet(rows, title, path):
    from PIL import Image, ImageDraw
    w, h = CELL; pad = 34
    im = Image.new("RGB", (w * 4 + 12, 30 + ((len(rows) + 1) // 2) * (h + pad)), (20, 20, 20)); d = ImageDraw.Draw(im)
    d.text((6, 8), title, fill=(255, 255, 255))
    for i, (e, a, b) in enumerate(rows):
        x, y = (i % 2) * (w * 2 + 12), 30 + (i // 2) * (h + pad)
        for k, f in enumerate((a, b)):
            if f is not None: im.paste(Image.fromarray(f).resize(CELL), (x + k * w, y))
        d.text((x + 4, y + 3), "began", fill=(255, 255, 0)); d.text((x + w + 4, y + 3), "ended", fill=(255, 255, 0))
        d.text((x + 4, y + h + 2), f"{e['wall']}  {json.dumps(e.get('target'))}  {e['seconds']:.1f} s", fill=(255, 255, 255))
        d.text((x + 4, y + h + 16), str(e.get("seen"))[:150], fill=(200, 200, 200))
    im.save(path, quality=80); return path


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("film"); ap.add_argument("unit")
    ap.add_argument("--events"); ap.add_argument("--out", default=os.path.join(CORE, "runs")); ap.add_argument("--max", type=int, default=8)
    o = ap.parse_args()
    sys.path[:0] = [CORE, os.path.dirname(CORE), os.path.join(os.path.dirname(CORE), "limbs")]
    import numpy as np, bodies
    b0 = json.load(open(o.film + ".json"))["begin"]
    keys = o.film + ".jsonl"; last = 0.0
    for line in open(keys, encoding="utf-8"):
        pass
    last = json.loads(line)["t"]
    events = o.events or os.path.join(CORE, "runs", __import__("time").strftime("%Y%m%d", __import__("time").localtime(b0)) + ".events.jsonl")
    ev = outcomes(events, o.unit, b0, b0 + last)
    done, miss = [e for e in ev if e["event"] == "done"][-o.max:], [e for e in ev if e["event"] == "no outcome"][-o.max:]
    want = sorted([(max(0.0, e["t"] - b0 - e["seconds"]), id(e), 0) for e in done + miss] + [(max(0.0, e["t"] - b0 - .05), id(e), 1) for e in done + miss])
    got = {}
    if want:
        fb = bodies.FilmBody(o.film + ".mkv", want[0][0])
        for t, k, which in want:
            fb.seek(t); got[k, which] = np.asarray(fb.crop(None, BOX))[:, :, :3].copy()
    name = os.path.basename(o.film)
    for tag, rows in (("worked", done), ("missed", miss)):
        print(f"{tag.upper()} ({len(rows)}):")
        for e in rows: print(f"  {e['wall']}  {json.dumps(e.get('target'))}  {e['seconds']:.1f} s  {str(e.get('seen'))[:170]}")
        if rows: print("  picture:", sheet([(e, got.get((id(e), 0)), got.get((id(e), 1))) for e in rows], f"{o.unit}: {tag.upper()}  ({name})", os.path.join(o.out, f"{tag}_{o.unit}_{name}.jpg")))
    import live
    live.causes_say(o.unit)
    print("read for: what is in every MISSED picture and in no WORKED one; what known cause looks like this one")


if __name__ == "__main__":
    main()
