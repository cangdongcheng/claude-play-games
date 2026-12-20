"""core/hits.py   The first look after every run with a hit: one frame before each hit, with the keys I held.

    hits.py [FILM] [--any]    FILM = claude_23 or a path; default the newest claude_*.mkv with a .jsonl key log
    hits.py selftest          claude_23: 6 hits, claude_18: 8 (each within 0.5 s of the times found by eye)

Why (20 Dec): after two deaths I blamed a missing ability (no fast enemy reading) and started large builds. The player guessed a
simple cause ("you bump into the enemy and took unnecessary contact damage"); one frame before each hit with the keys held showed it
in five minutes (11 of 14 hits: enemy ahead and in touch while I held the move key into it). So this runs first, before any diagnosis.

Out: runs/hits_<film>[_N].png (pages of 6 hits; each row = 0.5 s before, 0.2 s before, 0.2 s after, 36 x 20 tiles round my body,
enlarged 2x, the keys held under each), runs/hits_<film>.json, one line per hit, and counts the keys alone give.
It reads no enemy: where the enemy was is for the eye on the sheet.
Offline only: reads a film file, sends no key, never touches the game window."""
import glob, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, UP) if p not in sys.path]
VIDEOS = "E:/Claude Play Games/videos"
RUNS = os.path.join(HERE, "runs")
REF_W = 1456                       # the reference window width little_hands.HEARTS is given in
DROP = 6.0                         # life points: the smallest hit (a slime) costs about 6-8; the heart reader's noise at night is 2-4
PRE, POST = (-.4, -.05), (.05, .35)  # seconds round a frame: median life before vs after
GAP = .4                           # drops closer than this are one hit
TILE = 16 * 1280 / REF_W           # film pixels a tile (game at zoom 1 in the 1456-wide window, filmed at 1280)
VIEW = (36, 20)                    # tiles round the screen centre (my body)
AT = (-.5, -.2, .2)                # the three moments of a row
MOVE = {"left", "right"}


def film_path(arg=None, allow_any=False):
    if arg:
        p = arg if arg.endswith(".mkv") else os.path.join(VIDEOS, arg + ".mkv")
    else:
        c = [p for p in glob.glob(os.path.join(VIDEOS, "claude_*.mkv")) if os.path.exists(p[:-4] + ".jsonl")]
        if not c: sys.exit("no claude_*.mkv with a .jsonl key log")
        p = max(c, key=os.path.getmtime)
    name = os.path.splitext(os.path.basename(p))[0]
    if name.startswith("player_") and not allow_any: sys.exit(f"{name}: a player film; pass --any to read it")
    if name == "player_04": sys.exit("player_04 stays unopened")
    return p, name


def life_series(path):
    """[(t, life or None, max)] for every frame, by little_hands.life on the hearts at the top right (the live reader)."""
    import av, little_hands as h
    x0, y0, x1, y1 = h.HEARTS; out = []
    with av.open(path) as c:
        for f in c.decode(video=0):
            a = f.to_ndarray(format="rgb24"); k = a.shape[1] / REF_W
            q = h.life(a[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)])
            out.append((float(f.time), None if q is None else q[0], None if q is None else q[1]))
    return out


def find_hits(series):
    """[(t, life_before, life_after, dead)]: a drop of DROP or more (median before vs after), or every heart dark (death)."""
    t = np.array([s[0] for s in series]); l = np.array([np.nan if s[1] is None else s[1] for s in series])

    def med(i, w):
        m = (t >= t[i] + w[0]) & (t <= t[i] + w[1]) & ~np.isnan(l)
        return float(np.median(l[m])) if m.any() else np.nan
    score = np.full(len(t), -np.inf); dead = np.zeros(len(t), bool); B = np.full(len(t), np.nan); A = np.full(len(t), np.nan)
    for i in range(len(t)):
        B[i], A[i] = med(i, PRE), med(i, POST)
        dead[i] = not np.isnan(l[i]) and l[i] < 1.0 and not np.isnan(B[i]) and B[i] >= 1.0      # hearts went dark (not a film that starts dead)
        score[i] = 1e3 if dead[i] else (B[i] - A[i] if not np.isnan(B[i] - A[i]) else -np.inf)
    out = []
    for i in np.argsort(-score, kind="stable"):    # strongest drops first, one per GAP (non-max suppression)
        if score[i] < DROP: break
        if any(abs(t[i] - o[0]) < GAP for o in out): continue
        b, a = B[i], (0.0 if dead[i] else A[i])
        # the first frame near the peak already below the life before by half the drop: when the life fell
        near = [j for j in range(len(t)) if abs(t[j] - t[i]) <= .3 and not np.isnan(l[j])]
        j = next((j for j in near if l[j] <= b - (b - a) / 2), i)
        out.append((float(t[j]), round(float(b), 1), round(float(a), 1), bool(dead[i])))
    out.sort()
    return out


def load_keys(path):
    rows = [json.loads(x) for x in open(path[:-4] + ".jsonl", encoding="utf8") if x.strip()]
    rows = [r for r in rows if "t" in r]
    return np.array([r["t"] for r in rows]), rows


def keys_at(kt, rows, t):
    i = int(np.searchsorted(kt, t, "right") - 1)
    return rows[max(i, 0)] if len(rows) else {"keys": [], "mouse": None}


def describe(keys):
    k = set(keys); mv = "left" if "left" in k and "right" not in k else "right" if "right" in k and "left" not in k else \
        "left+right" if MOVE <= k else "standing"
    return mv, "jump" in k, "use" in k, "smart" in k


def side(mouse):
    """The pointer's side of my body. mouse = offset from the screen middle as a fraction of the screen (eye_film.py: x * 1920 / 16 = tiles)."""
    if not mouse: return "?"
    return "left" if mouse[0] < -.005 else "right" if mouse[0] > .005 else "on body"


def frames_at(path, times):
    """{t: RGB array} for the frame nearest each time."""
    import av
    want = sorted(times); got = {}; prev = None
    with av.open(path) as c:
        for f in c.decode(video=0):
            ft = float(f.time)
            while want and ft >= want[0]:
                w = want.pop(0); got[w] = (f if prev is None or abs(ft - w) <= abs(prev[0] - w) else prev[1]).to_ndarray(format="rgb24")
            if not want: break
            prev = (ft, f)
    return got


def crop(a):
    h, w = a.shape[:2]; cw, ch = int(VIEW[0] * TILE), int(VIEW[1] * TILE); x, y = (w - cw) // 2, (h - ch) // 2
    return a[y:y + ch, x:x + cw]


def sheet(path, name, hits, facts):
    from PIL import Image, ImageDraw, ImageFont
    times = sorted({max(0.0, h[0] + d) for h in hits for d in AT})
    fr = frames_at(path, times)
    try: font = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 20)
    except Exception: font = ImageFont.load_default()
    cw, ch = int(VIEW[0] * TILE) * 2, int(VIEW[1] * TILE) * 2; text_h = 92; pad = 8
    pages = []
    for p in range(0, len(hits), 6):
        part = list(range(p, min(p + 6, len(hits))))
        img = Image.new("RGB", (3 * cw + 4 * pad, len(part) * (ch + text_h + pad) + pad + 30), (20, 20, 20)); d = ImageDraw.Draw(img)
        d.text((pad, 4), f"{name}  hits {p + 1}-{part[-1] + 1} of {len(hits)}   columns: 0.5 s before, 0.2 s before, 0.2 s after; "
                         f"{VIEW[0]}x{VIEW[1]} tiles round my body, x2", fill=(230, 230, 230), font=font)
        for r, i in enumerate(part):
            (t, b, a, dead), f = hits[i], facts[i]; y = 30 + r * (ch + text_h + pad)
            for c, dt in enumerate(AT):
                tt = max(0.0, t + dt); a_ = crop(fr[tt])
                im = Image.fromarray(a_).resize((cw, ch), Image.NEAREST); x = pad + c * (cw + pad)
                img.paste(im, (x, y))
                k = f["moments"][c]
                d.text((x, y + ch + 4), f"{dt:+.1f} s  keys: {' '.join(k['keys']) or '-'}", fill=(255, 220, 120), font=font)
                d.text((x, y + ch + 28), f"move {k['move']}  jump {int(k['jump'])}  swing {int(k['swing'])}  Shift {int(k['shift'])}  "
                                         f"pointer {k['pointer']}", fill=(200, 200, 200), font=font)
            since = "first" if f["since_prev"] is None else f"{f['since_prev']:.1f} s since previous"
            d.text((pad, y + ch + 56), f"#{i + 1}  t {t:.2f} s   life {b:g} -> {a:g}{'  DEATH' if dead else ''}   {since}",
                   fill=(255, 120, 120), font=font)
        out = os.path.join(RUNS, f"hits_{name}{'' if p == 0 else '_' + str(p // 6 + 1)}.png"); img.save(out); pages.append(out)
    return pages


def run(arg=None, allow_any=False, draw=True, quiet=False):
    path, name = film_path(arg, allow_any)
    hits = find_hits(life_series(path))
    kt, rows = load_keys(path) if os.path.exists(path[:-4] + ".jsonl") else (np.array([]), [])
    facts = []
    for n, (t, b, a, dead) in enumerate(hits):
        m = []
        for dt in AT:
            r = keys_at(kt, rows, t + dt); mv, j, s, sh = describe(r.get("keys", []))
            m.append(dict(at=round(dt, 1), keys=sorted(r.get("keys", [])), move=mv, jump=j, swing=s, shift=sh, pointer=side(r.get("mouse"))))
        air = any("jump" in keys_at(kt, rows, t - x / 30).get("keys", []) for x in range(0, 16))   # jump held in the 0.5 s before
        facts.append(dict(t=round(t, 2), life_before=b, life_after=a, death=dead, since_prev=None if n == 0 else round(t - hits[n - 1][0], 2),
                          jump_in_last_half_s=air, moments=m))
    os.makedirs(RUNS, exist_ok=True)
    pages = sheet(path, name, hits, facts) if draw and hits else []
    c = lambda pred: sum(1 for f in facts if pred(f))
    k = lambda f: f["moments"][1]                     # the keys 0.2 s before the hit
    counts = dict(hits=len(facts), deaths=c(lambda f: f["death"]), moving=c(lambda f: k(f)["move"] != "standing"),
                  standing=c(lambda f: k(f)["move"] == "standing"), jump_in_last_half_s=c(lambda f: f["jump_in_last_half_s"]),
                  swing_held=c(lambda f: k(f)["swing"]), shift_held=c(lambda f: k(f)["shift"]),
                  within_1s_of_previous=c(lambda f: f["since_prev"] is not None and f["since_prev"] <= 1.0))
    json.dump(dict(film=path, hits=facts, counts=counts, pages=pages, counts_at="keys held 0.2 s before each hit"),
              open(os.path.join(RUNS, f"hits_{name}.json"), "w"), indent=1)
    if not quiet:
        print(f"{name}: {len(facts)} hits")
        for f in facts:
            q = f["moments"][1]
            print(f"  {f['t']:6.2f} s  life {f['life_before']:5.1f} -> {f['life_after']:5.1f}{' DEATH' if f['death'] else '      '}  "
                  f"{q['move']:9s} jump {int(q['jump'])} (in last 0.5 s {int(f['jump_in_last_half_s'])})  swing {int(q['swing'])}  "
                  f"Shift {int(q['shift'])}  pointer {q['pointer']}")
        N = counts["hits"]
        print(f"of {N} hits (keys 0.2 s before): {counts['moving']} holding a move key, {counts['standing']} standing, "
              f"{counts['jump_in_last_half_s']} with jump held in the last 0.5 s (air), {counts['swing_held']} with the swing held, "
              f"{counts['shift_held']} with Shift, {counts['within_1s_of_previous']} within 1 s of the previous hit; {counts['deaths']} death(s)")
        for p in pages: print("  sheet", p)
    return facts, counts


def selftest():
    want = {"claude_23": [15.6, 17.0, 18.8, 19.8, 22.1, 26.3], "claude_18": [20.0, 25.9, 26.7, 27.5, 28.5, 30.2, 31.2, 38.4]}
    ok = True
    for name, ts in want.items():
        got = [f["t"] for f in run(name, draw=False, quiet=True)[0]]
        good = len(got) == len(ts) and all(abs(a - b) <= .5 for a, b in zip(got, ts))
        print(f"{name}: {'ok' if good else 'FAIL'}  want {ts}  got {got}"); ok &= good
    print("selftest", "passed" if ok else "FAILED"); return ok


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if a[:1] == ["selftest"]: sys.exit(0 if selftest() else 1)
    run(a[0] if a else None, allow_any="--any" in sys.argv)
