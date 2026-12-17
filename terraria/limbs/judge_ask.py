"""judge_ask.py draw FOLDER              every moment of judge.json as a picture, the same facts as the text map
   judge_ask.py ask FOLDER NAME MODE     MODE text or picture; asks through decider.py, answers stay in FOLDER/NAME
   judge_ask.py score FOLDER NAME...     what the choices were worth, beside simple rules
"""
import json, os, sys, time
import numpy as np
from decider import ask, put
HERE = os.path.dirname(os.path.abspath(__file__)); D = lambda: json.load(open(os.environ.get("JUDGE", os.path.join(HERE, "judge.json"))))
COLOUR = {" ": (236, 226, 196), "#": (112, 78, 52), "~": (70, 130, 220), "?": (38, 38, 44)}; CELL = 12


def draw(folder):
    from PIL import Image, ImageDraw
    os.makedirs(os.path.join(folder, "maps"), exist_ok=True)
    for q in D()["moments"]:
        rows = [r.ljust(80, "?") for r in q["map"].split("\n")]; rows = [r if set(r) != {"?"} else "?" * 80 for r in rows]
        im = Image.new("RGB", (80 * CELL, len(rows) * CELL + 26), (255, 255, 255)); d = ImageDraw.Draw(im)
        for j, r in enumerate(rows):
            for i, c in enumerate(r):
                d.rectangle((i * CELL, j * CELL, i * CELL + CELL - 1, j * CELL + CELL - 1), fill=COLOUR.get(c, COLOUR[" "]))
        for j, r in enumerate(rows):
            if "@" in r:
                x, y = (r.index("@") + .5) * CELL, (j + .5) * CELL; d.ellipse((x - 11, y - 11, x + 11, y + 11), fill=(230, 30, 30), outline=(255, 255, 255), width=3)
        y = len(rows) * CELL + 7; x = 8
        for name, c in (("air", " "), ("earth", "#"), ("water", "~"), ("not seen", "?")):
            d.rectangle((x, y, x + 12, y + 12), fill=COLOUR[c], outline=(0, 0, 0)); d.text((x + 18, y), name, fill=(0, 0, 0)); x += 90
        d.ellipse((x, y, x + 12, y + 12), fill=(230, 30, 30)); d.text((x + 18, y), "me", fill=(0, 0, 0)); x += 80; d.line((x, y + 6, x + 5 * CELL, y + 6), fill=(0, 0, 0), width=3); d.text((x + 5 * CELL + 8, y), "10 tiles", fill=(0, 0, 0)); im.save(os.path.join(folder, "maps", f"{q['seed']}.png"))


def question(q, folder, mode, rate):
    s = ("STUCK: nothing new in reach. " if q["kind"] == "stuck" else "HURT during the search. ") + q["facts"] + f" An average trip shows {rate * 60:.0f} new tiles a minute, the way there counted.\nOptions: " + "; ".join(f"{k} {v}" for k, v in q["options"].items()) + "."
    return s + ("\nMap (one sign = 2 x 2 tiles; # earth, ~ water, ? not seen yet, space air, @ me; a short line goes on with ?):\n" + q["map"] if mode == "text" else f"\nLook at this picture first: {folder}/maps/{q['seed']}.png")


def run(folder, name, mode):
    d = D(); f = os.path.join(folder, name); os.makedirs(f, exist_ok=True); rows = []
    while not os.path.exists(os.path.join(f, "ready.json")): time.sleep(.1)
    time.sleep(2)
    old = os.path.join(folder, f"judged_{name}.json"); rows = json.load(open(old)) if os.path.exists(old) else []      # go on where it broke off
    for q in d["moments"]:
        if q["seed"] in [r[0] for r in rows]: continue
        a, s = ask(f, f"{q['seed']}", question(q, folder, mode, d["rate"])); rows.append([q["seed"], a and a["pick"], round(s, 2), a and a["why"]]); put(os.path.join(folder, f"judged_{name}.json"), rows); time.sleep(.5)
    open(os.path.join(f, "over"), "w").close(); print(name, len(rows), "asked, median", np.median([r[2] for r in rows]), "s")


def score(folder, names):
    d = D(); M = {q["seed"]: q for q in d["moments"]}; rnd = np.random.default_rng(1); mean = lambda q, p: float(np.mean(q["worth"][p])) if p in q["worth"] else None
    def line(name, picks, extra=""):
        v = np.array([mean(M[s], p) if mean(M[s], p) is not None else 0 for s, p in picks]); out = []
        for kind in ("stuck", "hurt"):
            w = np.array([x for x, (s, _) in zip(v, picks) if M[s]["kind"] == kind]); b = [rnd.choice(w, len(w)).mean() for _ in range(2000)] if len(w) else [0]
            out.append(f"{kind} {w.mean() if len(w) else 0:6.0f} ({np.percentile(b, 5):.0f} to {np.percentile(b, 95):.0f})")
        print(f"{name:22} {v.mean():6.0f}   " + "   ".join(out) + "   " + extra)
    S = list(M); line("perfect (hindsight)", [(s, max(M[s]["worth"], key=lambda p: mean(M[s], p))) for s in S])
    for p in "ABCDF": line(f"always {p}", [(s, p if p in M[s]["worth"] else "A") for s in S], "(A where it does not exist)" if p in "CDF" else "")
    v = np.mean([np.mean([mean(M[s], p) for p in M[s]["worth"]]) for s in S]); print(f"{'by chance':22} {v:6.0f}")
    for n in names:
        r = json.load(open(os.path.join(folder, f"judged_{n}.json"))); line(n, [(s, p) for s, p, *_ in r], f"{np.median([q[2] for q in r]):.1f} s, picks " + " ".join(f"{p}{sum(q[1] == p for q in r)}" for p in "ABCDF"))


if __name__ == "__main__":
    a = sys.argv[1:]
    {"draw": lambda: draw(a[1]), "ask": lambda: run(*a[1:4]), "score": lambda: score(a[1], a[2:])}[a[0]]() if a else print(__doc__)
