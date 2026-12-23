"""machine_test.py - machine.py on made-up settings files and on stored pictures (no game, no screen).

    machine_test.py             both parts        machine_test.py settings | pictures     one of them
(c) of the pictures part redraws only the heart row at another size: it proves the arithmetic, not the real game. A real picture from
another resolution or interface size is still needed."""
import contextlib, glob, io, json, os, sys, tempfile, time
import numpy as np
from PIL import Image
import machine as m

HERE = os.path.dirname(os.path.abspath(__file__)); EVERY = 5; MOST = 125            # every 5th stored look, at most this many
fails = []


def ok(good, what):
    print(("ok    " if good else "WRONG ") + what)
    if not good: fails.append(what)


def settings_test():
    known = {k: v["value"] for k, v in json.load(open(m.KNOWN, encoding="utf-8"))["keys"].items()}
    other = dict(DisplayWidth=2560, DisplayHeight=1440, Fullscreen=False, Zoom=1.25, UIScale=1.33, LightingMode=1, Language="de-DE",
                 AutoPause=True, PlayWhenUnfocused=True, SmartCursorToggle=False, PlayerResourcesSet="Default")
    ok(set(known) == set(m.KEYS) == set(other), "the data file holds exactly the fixed keys")
    d = tempfile.mkdtemp(); p = os.path.join(d, "config.json"); secret = "PRIVATE-7731"
    def run(cfg, raw=None):
        with open(p, "w", encoding="utf-8") as f: f.write(raw if raw is not None else json.dumps(cfg))
        rows = m.differences(p); text = "\n".join(m.settings_lines(p)) + repr(rows) + repr(m.settings(p))
        if secret in text or d in text or "config.json" in text: fails.append("a private value or the path came out")
        return {r["key"]: r["state"] for r in rows}
    base = {**known, "ClientUUID": secret}; same = dict.fromkeys(m.KEYS, m.SAME); unknown = dict.fromkeys(m.KEYS, m.UNKNOWN)
    ok(run(base) == same, "the known settings: no false alarm")
    ok(run({**base, "Zoom": 1, "UIScale": 1}) == same, "1 written for 1.0: no false alarm")
    hit = [k for k in m.KEYS if run({**base, k: other[k]}) == {**same, k: m.DIFFERENT}]
    ok(len(hit) == len(m.KEYS), f"each key changed alone, that one named: {len(hit)} of {len(m.KEYS)}")
    hit = [k for k in m.KEYS if run({q: v for q, v in base.items() if q != k}) == {**same, k: m.UNKNOWN}]
    ok(len(hit) == len(m.KEYS), f"each key missing alone, that one unknown: {len(hit)} of {len(m.KEYS)}")
    ok(run(None, '{"ClientUUID": "' + secret + '", "Zoom": ') == unknown, "broken JSON: all unknown")
    ok(run(None, "[1, 2]") == unknown, "JSON that is no settings file: all unknown")
    os.remove(p); ok(all(r["state"] == m.UNKNOWN for r in m.differences(p)), "missing file: all unknown"); os.rmdir(d)
    ok("a private value or the path came out" not in fails, "no private value and no path in any output")
    lines = m.settings_lines(); print("this machine:"); print("\n".join("   " + l for l in lines))
    ok([l.split(":")[0] for l in lines] == list(m.KEYS), "this machine's file: the fixed keys only")


def load(f): return np.asarray(Image.open(f).convert("RGB"))


def redraw(a, k):
    """Only the heart row, k times as large, anchored to the top right corner as the game anchors it; its old place painted over."""
    H, W = a.shape[:2]; x0, y1 = W - round(308 * W / 1920), round(76 * W / 1920); cut = a[:y1, x0:].copy(); b = a.copy()
    b[:y1, x0:] = np.median(cut[:8].reshape(-1, 3), 0); w, h = round((W - x0) * k), round(y1 * k)
    b[:h, W - w:] = np.asarray(Image.fromarray(cut).resize((w, h), Image.BILINEAR)); return b


def pictures_test():
    size = lambda f: Image.open(f).size
    fs = [f for f in sorted(glob.glob(os.path.join(HERE, "runs", "*_look.png"))) if size(f) == (1920, 1080)][::EVERY][:MOST]
    if not fs: print("no stored pictures here: pictures part not run"); return
    fits = lambda s, k: s["found"] and abs(s["scale"] / k - 1) <= .03
    real, small, none, parts = [], [], [], {}; t0 = time.time()
    for f in fs:
        a = load(f); s = m.interface_scale(a)
        with contextlib.redirect_stdout(io.StringIO()): c = m.check(a)
        for part, (state, _) in c.items(): parts[part, state] = parts.get((part, state), 0) + 1
        if not s["found"]: none.append((os.path.basename(f), c)); continue
        real.append((f, s)); small.append((f, m.interface_scale(np.asarray(Image.fromarray(a).resize((1280, 720), Image.BILINEAR)))))
    print(f"{len(fs)} pictures, {time.time() - t0:.0f} s; hearts found on {len(real)}; none on: {', '.join(n[:15] for n, _ in none) or '-'}")
    print("parts: " + "; ".join(f"{p} {s} {n}" for (p, s), n in sorted(parts.items())))
    for name, rows in (("(a) real size", real), ("(b) whole picture at 1280x720", small)):
        good = sum(fits(s, 1) for _, s in rows); v = [s["scale"] for _, s in rows if s["found"]]
        ok(good >= .98 * len(rows), f"{name}: 1.00 within 3 % on {good} of {len(rows)} (read {min(v)}..{max(v)})")
    ok(all(st != m.READY for _, c in none for st, _ in c.values()), "no hearts found: no part is called ready")
    for k in (.8, 1.1, 1.25, 1.5):
        got = [(f, m.interface_scale(redraw(load(f), k))) for f, _ in real[::4]]; good = sum(fits(s, k) for _, s in got)
        v = [s["scale"] for _, s in got if s["found"]]
        ok(good >= .98 * len(got), f"(c) heart row redrawn x{k}: within 3 % on {good} of {len(got)} (read {min(v)}..{max(v)})")
        for f, s in got:
            if not fits(s, k): print("      ", os.path.basename(f), s)
    with contextlib.redirect_stdout(io.StringIO()): c = m.check(redraw(load(real[0][0]), 1.25))
    ok(c["hearts"][0] == m.NOT_READY, f"hearts at x1.25: {c['hearts']}")


if __name__ == "__main__":
    what = sys.argv[1:] or ["settings", "pictures"]
    if "settings" in what: settings_test()
    if "pictures" in what: pictures_test()
    print("ALL OK" if not fails else f"{len(fails)} WRONG"); sys.exit(bool(fails))
