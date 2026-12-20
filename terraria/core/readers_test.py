"""core/readers_test.py   Level 1 (READING) by count: every one-picture reader against my truth by eye (readers_truth.json).

    readers_test.py            score all readers; per reader and per condition (day / night / cave / menu)
    readers_test.py --show     also one line per missed frame and reader (truth -> read)
    Sets: 'first' (the 44 frames scored first), 'fresh' (10 more, added after the fixes), 'death_tune' / 'death_held' (20 Dec night:
    33 frames by eye, the first second after 6 deaths and alive at low life; "slain" = dead; tuned on the first, scored on the second).

No game, no key: frames come from the films on E: (film_second in the truth file). Each frame is made into the LIVE view the readers
expect (1920 x 1080 client, terra_io.grab's 1456 x 819 reference boxes scaled to it):
  my films claude_01/02    1280 x 720, a true 16:9 capture of the live window -> resized to 1920 x 1080
  player_08/09             1920 x 1200 squeezed to 1280 x 720 -> stretched back to 1920 x 1200; the top 211 rows (bar, hearts) as they
                           are, the rest the middle 1080 rows (the game centres the world, the interface sticks to the top)
A reader HOLDS at 90% or better."""
import json, os, sys, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); LIMBS = os.path.join(UP, "limbs")
sys.path[:0] = [HERE, LIMBS, UP]
FILMS = "E:/Claude Play Games/videos"
TRUTH = os.path.join(HERE, "readers_truth.json")
W, H = 1920, 1080


def frame(name):
    import av
    film, t = name.rsplit("_", 1); t = float(t)
    b = av.open(f"{FILMS}/{film}.mkv"); v = b.streams.video[0]; b.seek(int(t * 1e6), backward=True)
    for f in b.decode(v):
        if f.time >= t - 1e-3:
            if film.startswith("player_"):
                s = f.reformat(width=W, height=1200, format="rgb24").to_ndarray(); top = int(160 * H / 819)
                out = s[60:1140].copy(); out[:top] = s[:top]; return out
            return f.reformat(width=W, height=H, format="rgb24").to_ndarray()


def patch(view):
    """terra_io.grab and gamepad.hwnd read the view instead of the screen."""
    import terra_io, gamepad
    def grab(_h, box):
        x0, y0, x1, y1 = (int(box[0] / terra_io.REF_W * W), int(box[1] / terra_io.REF_H * H), int(box[2] / terra_io.REF_W * W), int(box[3] / terra_io.REF_H * H))
        return np.ascontiguousarray(view[max(0, y0):y1, max(0, x0):x1])
    terra_io.grab = grab; gamepad.hwnd = lambda: 1
    return lambda _h, box: grab(None, box)


def read_all(view):
    """Every reader, as the live code calls it: core/readers.py holds them behind one contract."""
    import readers
    return readers.fast_all(patch(view))


def judge(key, truth, got, lib):
    """None = not scored; else (good, attempts) for this frame."""
    t = truth.get(key)
    if key == "names":
        if not t: return None
        import hotbar
        good = 0
        for n, real in t.items():
            r = got["names"].get(n)
            known = any(hotbar.item(k) == real for k in lib)
            good += (hotbar.item(r) == real) if known else (not r)                               # an item I never learned: "unknown" is right
        return good, len(t)
    if t is None or t == "skip": return None
    if key == "life": return int(abs(got["life"] - t[0]) <= t[2]), 1
    return int(got[key] == t), 1


def main(show=False, which="first"):
    import hotbar
    T = json.load(open(TRUTH))["frames"]; lib = list(hotbar.known()); score = collections.defaultdict(lambda: [0, 0])
    keys = ["lit", "names", "life", "slain", "night", "blind", "menu"]
    for name, truth in T.items():
        if truth.get("set", "first") != which and which != "all": continue
        got = read_all(frame(name))
        for k in keys:
            j = judge(k, truth, got, lib)
            if j is None: continue
            for c in (truth["cond"], "all"):
                score[k, c][0] += j[0]; score[k, c][1] += j[1]
            if show and j[0] < j[1]:
                print(f"  MISS {name:16s} {k:6s} truth {truth[k]}  read {got[k] if k != 'names' else {n: got['names'].get(n) for n in truth['names']}}" + (f" {got['dark_lit']}" if k == "blind" else ""))
    print(f"{'reader':8s} {'all':>9s} " + " ".join(f"{c:>9s}" for c in ("day", "night", "cave", "menu")))
    res = {}
    for k in keys:
        a = score[k, "all"]; res[k] = tuple(a)
        print(f"{k:8s} {a[0]:>3d} of {a[1]:<3d} " + " ".join(f"{score[k, c][0]:>3d} of {score[k, c][1]:<3d}" if score[k, c][1] else f"{'-':>9s}" for c in ("day", "night", "cave", "menu"))
              + ("  HOLDS" if a[1] and a[0] >= .9 * a[1] else "  fails"))
    return res


if __name__ == "__main__":
    for w in ("first", "fresh", "death_tune", "death_held"):
        print(f"== {w} frames" + {"first": " (20 Dec, before the fixes: the first 44)", "fresh": " (10 more, after the fixes)",
                                  "death_tune": " (the hearts rule tuned on these)", "death_held": " (scored once, after tuning)"}[w])
        main(show="--show" in sys.argv, which=w)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()): res = main(which="all")
    path = os.path.join(HERE, "readers_score.json")
    try: old = json.load(open(path))
    except Exception: old = {}
    old.update({k: list(v) for k, v in res.items()}); json.dump(old, open(path, "w"), indent=1)     # core/readers.py reads it; "enemy" is enemy_test.py's
