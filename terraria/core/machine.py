"""machine.py - what is different about THIS computer? (23 Dec: the owner asked for autocalibration, to move to another machine.)

    machine.py settings            the game's settings against those my readers were built in (no picture, no game needed)
    machine.py check PICTURE.png   the interface's scale and each part's readiness, from one stored picture

Reports only: nothing refuses, no reader changes. The game's settings file also holds private values: only the keys of
knowledge/machine_known.json are taken from it, and neither its path nor any other key is returned or printed.
Scale: the game anchors the hearts to the top RIGHT corner and draws them UI-scale times as large, whatever the resolution; the
readers expect them at fixed shares of the picture's WIDTH. scale = drawn size / expected size (1.0 = the readers fit)."""
import json, os, sys, types
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE, UP) if p not in sys.path]
import heart_reader as hr

KNOWN = os.path.join(UP, "knowledge", "machine_known.json")
KEYS = ("DisplayWidth", "DisplayHeight", "Fullscreen", "Zoom", "UIScale", "LightingMode", "Language", "AutoPause",
        "PlayWhenUnfocused", "SmartCursorToggle", "PlayerResourcesSet")        # fixed: nothing else is ever taken from the file
SAME, DIFFERENT, UNKNOWN = "same", "DIFFERENT", "unknown"
READY, NOT_READY, NOT_CHECKED = "READY", "NOT READY", "NOT CHECKED"
FITS = .03                                    # a scale this near 1 fits the readers (hearts are searched +-4 film px = 2 % of their place)
SCALES = (.5, 2.2)                            # searched: 3840 wide at UI 100 % = .5; 1280 wide at UI 150 % = 2.25
_none = types.SimpleNamespace(hwnd=lambda: 0)


# ---------------------------------------------------------------- step 1: the settings
def settings(path=None):
    """({key: value} of KEYS only, None) or ({}, why). A key the file lacks is missing from the dict. path: tests only."""
    if path is None:
        import bodies
        p = bodies.profiles_path()                                              # the game's folder, found the way the key bindings are
        if not p: return {}, "the game's settings folder was not found"
        path = os.path.join(os.path.dirname(p), "config.json")
    if not os.path.exists(path): return {}, "settings file missing"
    try:
        with open(path, encoding="utf-8-sig") as f: d = json.load(f)
    except Exception as e: return {}, f"settings file unreadable ({type(e).__name__})"      # the type only: a message may quote the file
    if not isinstance(d, dict): return {}, "settings file unreadable (not a list of keys)"
    return {k: d[k] for k in KEYS if k in d}, None


def _equal(a, b):
    if isinstance(a, bool) or isinstance(b, bool): return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)): return abs(a - b) < .005
    return a == b


def differences(path=None):
    """[dict(key, state, is, expected, breaks, set, why)] for every key, in the fixed order."""
    with open(KNOWN, encoding="utf-8") as f: known = json.load(f)["keys"]
    have, why = settings(path); out = []
    for k in KEYS:
        q = known[k]; name = lambda v: f"{v} ({q['names'][str(v)]})" if str(v) in q.get("names", {}) else str(v)
        row = {"key": k, "state": UNKNOWN, "is": None, "expected": name(q["value"]), "breaks": q["breaks"], "set": q["set"], "why": why or "key missing"}
        if k in have:
            row.update({"state": SAME if _equal(have[k], q["value"]) else DIFFERENT, "is": name(have[k]), "why": None})
        out.append(row)
    return out


def settings_lines(path=None):
    out = []
    for r in differences(path):
        if r["state"] == SAME: out.append(f"{r['key']}: same ({r['is']})")
        elif r["state"] == UNKNOWN: out.append(f"{r['key']}: unknown ({r['why']}); the readers expect {r['expected']}")
        else: out.append(f"{r['key']}: DIFFERENT: is {r['is']}, the readers expect {r['expected']}. Breaks: {r['breaks']}. To change: {r['set']}")
    return out


# ---------------------------------------------------------------- step 2: the interface's scale, from the hearts
def _heart_crop(a, w):
    """The hearts box of a picture `w` wide whose top right corner is a's: what the heart reader would get at scale w / a's width."""
    W = a.shape[1]; h = round(w * hr.REF_H / hr.REF_W); x0, x1 = (int(hr.REF[i] * w / hr.REF_W) + W - w for i in (0, 2))
    if x0 < 0: return None
    return a[int(hr.REF[1] * h / hr.REF_H):int(hr.REF[3] * h / hr.REF_H), x0:x1]


def _fit(g, n):
    """How well the reader's heart patch lies on the first n slots of row 1, at its best offset: summed over the slots (0..n)."""
    maps = hr.classes(g); cols = np.arange(n); best = 0.0
    for dy in hr.SHIFT:
        for dxi in range(len(hr.SHIFT)):
            ring, ins, _ = hr._slots(maps, g.shape, hr.Y0 + dy, dxi, cols)
            best = max(best, float((np.minimum(ring, .8) / .8 + ins).sum() / 2))
    return best


def interface_scale(a):
    """dict(found, scale, confidence, hearts, why). scale: how large the hearts are drawn against what the readers expect at this
    picture's width. confidence 0..1: the mean fit of the heart patch over the slots. found False: no Fancy hearts at any scale."""
    a = np.asarray(a)[..., :3]; W = a.shape[1]; got = []
    for w in range(int(W * SCALES[0]) // 16 * 16, int(W * SCALES[1]) + 16, 16):          # the reader rounds a picture's width to 16
        g = _heart_crop(a, w) if w else None
        q = hr.read(g) if g is not None else None
        if q: got.append((_fit(g, q["rows"][0]), w / W, q))
    if not got: return dict(found=False, scale=None, confidence=0.0, hearts=0, why="not found: no row of Fancy hearts at any scale (a menu, the full map, something over them, or another health style)")
    top = max(f for f, _, _ in got); near = [(f, s) for f, s, _ in got if f >= top - .02 * top]          # a flat top: its middle
    f, _, q = max(got, key=lambda t: t[0])
    return dict(found=True, scale=round(float(np.mean([s for _, s in near])), 3), confidence=round(min(1.0, f / q["rows"][0]), 2), hearts=len(q["fills"]), why="")


def lit_slots(a):
    """Every slot little_hands.lit() calls lit in this picture. Its own code runs on the picture instead of the screen; a slot found
    is hidden and the reader asked again, for it stops at the first."""
    import bodies, little_hands
    crop = bodies.Frame(a).crop; seen = []
    def grab(_h, box):
        n = round((box[0] - 19) / 32.3) + 1; g = crop(0, box)
        return np.zeros_like(g) if n in seen else g
    lit = types.FunctionType(little_hands.lit.__code__, {"t": types.SimpleNamespace(grab=grab), "gamepad": _none, "__builtins__": __builtins__})
    while (n := lit()) is not None: seen.append(n)
    return seen


def minimap_box(a):
    """minimap.locate on this picture alone (its memory of the last place is put aside)."""
    import minimap
    keep = dict(minimap._cache); minimap._cache.clear()
    try: return minimap.locate(np.ascontiguousarray(a))
    finally: minimap._cache.clear(); minimap._cache.update(keep)


def check(a, say=print):
    """One line per part; returns {part: (state, cause)}. NOT CHECKED = nothing to judge by: never ready."""
    import bodies, minimap
    a = np.asarray(a)[..., :3]; H, W = a.shape[:2]; s = interface_scale(a); out = {}
    size = "" if abs(W / H - 16 / 9) < .02 else f"the picture is {W} x {H}, not 16:9"
    off = f"interface drawn at {s['scale']:.2f} of the size the readers expect" if s["found"] and abs(s["scale"] - 1) > FITS else ""
    if not s["found"]: out["hearts"] = (NOT_CHECKED, s["why"])
    elif off or size: out["hearts"] = (NOT_READY, off or size)
    elif not hr.read(bodies.Frame(a).crop(0, hr.REF)): out["hearts"] = (NOT_READY, "the reader finds no legal row at its usual place")
    else: out["hearts"] = (READY, f"{s['hearts']} hearts, scale {s['scale']:.2f}, confidence {s['confidence']:.2f}")
    lit = lit_slots(a)
    if len(lit) == 1 and not off and not size: out["lit slot"] = (READY, f"slot {lit[0]}")
    elif not s["found"]: out["lit slot"] = (NOT_CHECKED, f"no hearts to say the game is on screen; slots that look lit: {lit or 'none'}")
    elif not lit and not off and not size: out["lit slot"] = (NOT_CHECKED, "no slot looks lit: the bag is open, I am dead, or the bar is elsewhere; close the bag and take another picture")
    else: out["lit slot"] = (NOT_READY, off or size or f"{len(lit)} slots look lit, one expected")
    box = minimap_box(a); k = H / 1080; want = [W - minimap.STD_1080[0] * k, minimap.STD_1080[1] * k, W - minimap.STD_1080[2] * k, minimap.STD_1080[3] * k]
    if box and max(abs(p - q) for p, q in zip(box, want)) <= max(2, 4 * k) and not size: out["minimap"] = (READY, "frame at its usual place and size")
    elif not s["found"]: out["minimap"] = (NOT_CHECKED, "no hearts to say the game is on screen" + ("; a frame-like box elsewhere" if box else "; no frame"))
    elif box: out["minimap"] = (NOT_READY, size or f"frame {box[2] - box[0]} px wide, {want[2] - want[0]:.0f} expected, or moved")
    else: out["minimap"] = (NOT_READY, off or size or "no frame found: minimap hidden, covered or in another style")
    for part, (state, why) in out.items(): say(f"{part}: {state} ({why})")
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["settings"]: print("\n".join(settings_lines()))
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        from PIL import Image
        check(np.asarray(Image.open(sys.argv[2]).convert("RGB")))
    else: print(__doc__)
