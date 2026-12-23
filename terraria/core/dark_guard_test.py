"""core/dark_guard_test.py   Acceptance tests of the dark guard in gamepad.py. Offline: no game, no key, no mouse reaches Windows.

    dark_guard_test.py read      read every key frame (~1/s) of the films -> a cache of (t, dark, lit, scene)   [slow: player_08 is 2 h]
    dark_guard_test.py films     A: the user's films (player_08, player_09), B: my failed runs today (claude_01, claude_02)
    dark_guard_test.py shots     save 5 blocked moments of the user's play as pictures, to look at by eye
    dark_guard_test.py stand     C: stand-in checks of the guard itself (win32api is replaced by a recorder; the reading is forced)
                                 (21 Dec night: jump and Smart Select free, water, the self-opening; "a jump must raise" was dropped)
    dark_guard_test.py far       the user's pointer distance from the body while use is held >= 1.5 s (player_08, player_09 key logs)
    dark_guard_test.py dig       stand-in checks of gamepad.dig_toward: pointer far, no dig without smart cursor seen, no outcome stops

Film geometry: the user's films were taken at 1920x1200 and squeezed to 1280x720 (a tile 10.67 x 9.6 film pixels), mine are true
16:9 (10.67 x 10.67). The camera keeps the body in the middle. A key-down moment = a key in a log row that was not in the row before;
it is judged by the nearest key frame within 0.6 s. Keys that pass in the dark (as in gamepad.FREE_VK): map, key1-key0 (slot keys),
'cursor' (not judged: unknown binding). 'use' passes when the lit slot holds a torch: the logs do not say the slot, so a 'use' is
counted as a light act when the light on me rose within 1.5 s after it (lit +0.08) -- a guess, reported apart.
Scene of a frame (a guess, for the report only): day = the upper third of the frame is bright (mean > 70); else night surface when the
upper third is mostly not black (sky or stars, black share < .5); else cave.
"""
import json, os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [UP, os.path.join(UP, "limbs")]
import gamepad

V = "E:/Claude Play Games/videos/"
USER = ["player_08", "player_09"]                                    # never player_04
MINE = ["claude_01", "claude_02"]
TILE = {"player": (1280 / 120, 720 / 75), "claude": (1280 / 120, 720 / 67.5)}
CACHE = os.path.join(tempfile.gettempdir(), "dark_guard_cache"); os.makedirs(CACHE, exist_ok=True)
PASS = {"map", "cursor"} | {f"key{n}" for n in range(10)}


def scene(a):
    top = a[:240].max(2)
    if top.mean() > 70: return "day"
    return "night surface" if (top < gamepad.DARK_CUT).mean() < .5 else "cave"


def read(name, t0=0.0, t1=1e9):
    """Key frames of [t0, t1) -> CACHE/name[@t0].npy (saved every 300 frames, so a long film can be read in parts at once)."""
    import av
    tw, th = TILE[name.split("_")[0]]; dst = os.path.join(CACHE, name + (f"@{t0:.0f}" if t0 or t1 < 1e9 else "") + ".npy")
    c = av.open(V + name + ".mkv"); s = c.streams.video[0]; s.codec_context.skip_frame = "NONKEY"; s.thread_type = "AUTO"; out = []
    if t0: c.seek(int(t0 / s.time_base), stream=s, backward=True)
    for fr in c.decode(s):
        t = float(fr.pts * s.time_base)
        if t < t0: continue
        if t >= t1: break
        a = fr.to_ndarray(format="rgb24"); d, l = gamepad.light_reading(a, tile_w=tw, tile_h=th)
        out.append((t, d, l, ["day", "night surface", "cave"].index(scene(a))))
        if len(out) % 300 == 0: np.save(dst, np.array(out)); print(name, t0, len(out), round(t), flush=True)
    np.save(dst, np.array(out)); print(name, "done", len(out), flush=True)


def relit(name, old_cut=60, old_share=.12):
    """The first cache was read with light on me = share > 60 brighter >= .12. A lower cut only adds light, so only the key frames that
    were blind then can be blind now: those are read again (seek to each) and their dark and lit put in at the present constants.
    (Frames not blind then keep their old lit, a lower bound: still not blind.)"""
    import av, glob
    tw, th = TILE[name.split("_")[0]]
    for p in sorted(glob.glob(os.path.join(CACHE, name + "*.npy"))):
        f = np.load(p); was = (f[:, 1] >= gamepad.DARK_SHARE) & (f[:, 2] < old_share)
        if not was.any(): continue
        c = av.open(V + name + ".mkv"); s = c.streams.video[0]; s.codec_context.skip_frame = "NONKEY"
        for i in np.nonzero(was)[0]:
            c.seek(int(max(0, f[i, 0] - .05) / s.time_base), stream=s, backward=False)
            for fr in c.decode(s):
                if float(fr.pts * s.time_base) >= f[i, 0] - .01: break
            f[i, 1], f[i, 2] = gamepad.light_reading(fr.to_ndarray(format="rgb24"), tile_w=tw, tile_h=th)
        np.save(p, f); print(p, int(was.sum()), "re-read; blind now", int(gamepad.blind(f[:, 1], f[:, 2]).sum()), flush=True)


def load(name):
    """The cache of a film, joined from its parts."""
    import glob
    parts = sorted(glob.glob(os.path.join(CACHE, name + "@*.npy")), key=lambda p: float(p.split("@")[1][:-4])) or [os.path.join(CACHE, name + ".npy")]
    a = np.concatenate([np.load(p) for p in parts]); return a[np.argsort(a[:, 0])]


def downs(name):
    prev, out = set(), []
    for line in open(V + name + ".jsonl", encoding="utf-8"):
        r = json.loads(line); k = set(r["keys"])
        for key in k - prev: out.append((r["t"], key))
        prev = k
    return out


def judge(name):
    f = load(name); T = f[:, 0]; rows = []
    for t, key in downs(name):
        i = int(np.clip(np.searchsorted(T, t), 1, len(T) - 1)); i = i if abs(T[i] - t) < abs(T[i - 1] - t) else i - 1
        if abs(T[i] - t) > .6: continue
        _, d, l, sc = f[i]; blind = gamepad.blind(d, l)
        later = f[(T > t) & (T <= t + 1.5)]
        lights = key == "use" and len(later) and later[:, 2].max() >= l + .08
        rows.append(dict(t=t, key=key, scene=int(sc), blind=blind, dark=d, lit=l,
                         blocked=blind and key not in PASS and not lights, light_act=bool(blind and lights)))
    return rows


def films():
    import glob
    names = ["day", "night surface", "cave"]
    for group, label in ((USER, "A  the user's play"), (MINE, "B  my failed runs today")):
        print(f"\n{label}")
        for name in group:
            if not glob.glob(os.path.join(CACHE, name + "*.npy")): print(f"  {name}: not read yet (dark_guard_test.py read)"); continue
            r = judge(name); n = len(r); b = [x for x in r if x["blocked"]]
            print(f"  {name}: {n} key-down moments, blocked {len(b)} = {len(b) / max(1, n):.1%}; light acts in the dark let through {sum(x['light_act'] for x in r)}")
            for k, sc in enumerate(names):
                rr = [x for x in r if x["scene"] == k]; bb = [x for x in rr if x["blocked"]]
                print(f"     {sc:14s} {len(rr):6d} moments, blocked {len(bb) / max(1, len(rr)):.1%}")
            act = [x for x in r if x["key"] in ("use", "left", "right", "jump", "down", "use2")]; ba = [x for x in act if x["blocked"]]
            print(f"     walk/dig/fight downs {len(act)}, blocked {len(ba) / max(1, len(act)):.1%}" + (f"; first blocked at {b[0]['t']:.1f} s ({b[0]['key']})" if b else ""))
            f = load(name); bl = gamepad.blind(f[:, 1], f[:, 2])
            print(f"     key frames blind {bl.mean():.1%}" + (f", first blind second {f[bl][0, 0]:.1f}" if bl.any() else ""))


def shots(n=5):
    import av
    from PIL import Image
    r = [x | dict(film=name) for name in USER for x in judge(name) if x["blocked"]]
    if not r: print("nothing blocked in the user's films"); return
    pick = [r[int(k)] for k in np.linspace(0, len(r) - 1, min(n, len(r)))]
    for k, x in enumerate(pick):
        c = av.open(V + x["film"] + ".mkv"); s = c.streams.video[0]; c.seek(int(max(0, x["t"] - 2) / s.time_base), stream=s, backward=True)
        for fr in c.decode(s):
            if float(fr.pts * s.time_base) >= x["t"]: break
        p = os.path.join(CACHE, f"blocked_{k}_{x['film']}_{x['t']:.0f}s_{x['key']}.png"); Image.fromarray(fr.to_ndarray(format="rgb24")).save(p)
        print(p, f"dark {x['dark']:.0%} lit {x['lit']:.0%}")


def stand():
    """C. win32api's real calls are replaced by a recorder, so nothing reaches Windows. The jump and Smart Select keys are the game's
    own bindings (bodies.bindings(), the file only: no input is sent)."""
    import time, win32con
    sent = []; gamepad._orig["kb"] = lambda *a: sent.append(("kb",) + a); gamepad._orig["me"] = lambda *a: sent.append(("me",) + a)
    import win32api, bodies
    state = {"blind": True, "torch": False, "water": False}
    gamepad.look_now = lambda: {"blind": state["blind"], "dark": .9 if state["blind"] else .1, "lit": 0.0 if state["blind"] else .5,
                                "water": state["water"]}
    gamepad.lit_slot_is_torch = lambda: state["torch"]
    gamepad.OVERRIDES = os.path.join(CACHE, "overrides_test.log"); gamepad.GUARD_LOG = os.path.join(CACHE, "guard_test.log")
    for p in (gamepad.OVERRIDES, gamepad.GUARD_LOG):
        if os.path.exists(p): os.remove(p)
    def fresh():                                           # a new episode: no refusals, no torch attempt, no override, no cache
        gamepad._refused.clear(); gamepad._tried.update(t=-1e9, what=""); gamepad._override["until"] = 0; gamepad._torch["t"] = -1e9
        for k in list(gamepad._downs): win32api.keybd_event(k, 0, win32con.KEYEVENTF_KEYUP, 0) if isinstance(k, int) else None
        gamepad._downs.clear()
    def raises(f):
        try: f(); return False
        except gamepad.Dark as e: assert "select the torch and place it" in str(e) and "jump" in str(e) and "Smart Select" in str(e); return True
    D, U = win32con.MOUSEEVENTF_LEFTDOWN, win32con.MOUSEEVENTF_LEFTUP
    b = bodies.bindings(); fk = gamepad.free_keys()
    assert fk.get("jump") == b.get("Jump") and fk.get("select") == b.get("SmartSelect"), (fk, b.get("Jump"), b.get("SmartSelect"))
    JUMP, SEL = fk["jump"], fk["select"]; EAST = b.get("Right", 0x44)
    # dark + sword swing -> Dark; walking -> Dark (unchanged)
    fresh(); win32api.keybd_event(0x31, 0, 0, 0)          # slot 1 (the sword): passes
    assert raises(lambda: win32api.keybd_event(EAST, 0, 0, 0)), "walk east in the dark must raise"
    assert raises(lambda: win32api.mouse_event(D, 0, 0)), "a swing (dig click without a torch) in the dark must raise"
    # CHANGED 21 Dec (quiz, death 85): the jump was refused 13 times in a lake. Jump is free in the dark now (it was "must raise")
    fresh(); sent.clear(); gamepad.key(JUMP, True); gamepad.key(JUMP, False)
    assert ("kb", JUMP, win32api.MapVirtualKey(JUMP, 0), 0, 0) in sent, "jump must pass in the dark"
    # Smart Select (the player's "tap shift for torch") is free, and a click while it is held is free (placing what it brought out)
    fresh(); sent.clear(); win32api.keybd_event(SEL, 0, 0, 0); win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0)
    win32api.keybd_event(SEL, 0, win32con.KEYEVENTF_KEYUP, 0)
    assert [x[:2] for x in sent if x[0] == "kb"][0] == ("kb", SEL) and ("me", D, 0, 0, 0, 0) in sent, sent
    assert raises(lambda: win32api.mouse_event(D, 0, 0)), "a click with Smart Select let go (no torch lit) must raise"
    # still refused: the right click (aimed). CHANGED 23 Dec (quiz 22 Dec 21:37, heal refused at life 11): a key whose actions are all
    # declared to need no sight (knowledge/actions.json) passes: QuickHeal, the bag (its danger is time, not darkness)
    fresh(); assert raises(lambda: win32api.mouse_event(win32con.MOUSEEVENTF_RIGHTDOWN, 0, 0)), "a right click in the dark must raise"
    for act in ("QuickHeal", "Inventory"):
        if isinstance(b.get(act), int):
            fresh(); sent.clear(); win32api.keybd_event(b[act], 0, 0, 0); win32api.keybd_event(b[act], 0, win32con.KEYEVENTF_KEYUP, 0)
            assert any(x[:2] == ("kb", b[act]) for x in sent), f"{act} needs no sight: it must pass in the dark"
    # a refused key lets go of held refused keys, but not of a held jump (swimming up while a walk is refused)
    fresh(); state["blind"] = False; win32api.keybd_event(0x41, 0, 0, 0); win32api.keybd_event(JUMP, 0, 0, 0); state["blind"] = True; sent.clear()
    assert raises(lambda: win32api.mouse_event(D, 0, 0)) and ("kb", 0x41, win32api.MapVirtualKey(0x41, 0), win32con.KEYEVENTF_KEYUP, 0) in sent, "held keys let go"
    assert not any(x[:2] == ("kb", JUMP) and x[3] == win32con.KEYEVENTF_KEYUP for x in sent), "a held jump is kept"
    # key-ups, the wheel, pointer moves, slot keys, the map pass in the dark
    fresh(); win32api.keybd_event(0x44, 0, win32con.KEYEVENTF_KEYUP, 0); win32api.mouse_event(U, 0, 0); win32api.mouse_event(0x0800, 0, 0, 120)
    win32api.keybd_event(0x39, 0, 0, 0); win32api.keybd_event(0x4D, 0, 0, 0)
    # dark + torch lit + place -> allowed; then lit -> everything allowed
    fresh(); state["torch"] = True; win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0)
    # the first walk key after it still raises (one refusal does not open the lock; the light may still be coming)
    assert raises(lambda: win32api.keybd_event(0x44, 0, 0, 0)), "with a torch in hand but still dark, walking still raises (once)"
    state["blind"] = False; state["torch"] = False
    win32api.keybd_event(0x44, 0, 0, 0); win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0); gamepad.tap(0x20, 0)
    # UNDER WATER (the breath meter): nothing is refused, one log line for the episode
    fresh(); state.update(blind=True, water=True); sent.clear()
    for _ in range(3): win32api.keybd_event(EAST, 0, 0, 0); win32api.keybd_event(EAST, 0, win32con.KEYEVENTF_KEYUP, 0)
    win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0)
    assert sum(1 for x in sent if x[:2] == ("kb", EAST) and x[3] == 0) == 3 and ("me", D, 0, 0, 0, 0) in sent, "under water: free"
    assert sum("under water" in l for l in open(gamepad.GUARD_LOG, encoding="utf8")) == 1, "one log line per episode"
    state["water"] = False
    # SELF-OPENING: a torch tried (click with the torch lit) and still blind -> after 3 refusals within 6 s the lock opens 10 s
    fresh(); state.update(blind=True, torch=True); win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0)   # torch click: let through
    state["torch"] = False
    assert raises(lambda: win32api.keybd_event(EAST, 0, 0, 0)) and raises(lambda: win32api.keybd_event(EAST, 0, 0, 0))
    sent.clear(); win32api.keybd_event(EAST, 0, 0, 0)                                  # the 3rd: opens instead of refusing
    assert ("kb", EAST, 0, 0, 0) in sent, "the lock must open after 3 refusals and a failed torch"
    assert "light cannot be made here" in open(gamepad.GUARD_LOG, encoding="utf8").read()
    assert 9.5 < gamepad._override["until"] - time.time() <= 10.01
    win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0)                      # open: a dig click passes too
    # ... the torch lit in the bar (held) and still blind, with no click, counts as the attempt too
    fresh(); state.update(blind=True, torch=True)
    assert raises(lambda: win32api.keybd_event(EAST, 0, 0, 0)) and raises(lambda: win32api.keybd_event(EAST, 0, 0, 0))
    sent.clear(); win32api.keybd_event(EAST, 0, 0, 0); assert ("kb", EAST, 0, 0, 0) in sent
    state["torch"] = False
    # NO torch tried: refusals never open it (walking east in the dark, dig click without a torch stay refused)
    fresh(); state["blind"] = True
    for _ in range(6): assert raises(lambda: win32api.keybd_event(EAST, 0, 0, 0)), "walking east in the dark, no torch tried: refused"
    assert raises(lambda: win32api.mouse_event(D, 0, 0)), "a dig click without a torch: refused"
    # a torch tried longer ago than 6 s does not count
    fresh(); gamepad._tried.update(t=time.time() - 7, what="old")
    for _ in range(4): assert raises(lambda: win32api.keybd_event(EAST, 0, 0, 0))
    # the override is logged and ends after its seconds (at most 5)
    fresh(); state["blind"] = True
    gamepad.allow_dark("stand-in: zombie on me, swing back", .3); win32api.mouse_event(D, 0, 0); win32api.mouse_event(U, 0, 0)
    time.sleep(.35); assert raises(lambda: win32api.mouse_event(D, 0, 0)), "the override must end"
    gamepad.allow_dark("too long", 60); assert gamepad._override["until"] - time.time() <= 5.01
    log = open(gamepad.OVERRIDES, encoding="utf8").read(); assert "zombie on me" in log and "5.0 s: too long" in log
    # DEFENCE (23 Dec quiz, deaths 89, 90): an enemy on me in the dark: the swing and the step out of contact pass, recorded; the same keys
    # not called defence stay refused, and so does the next one after the defending is over (a cave's meaning unchanged)
    fresh(); state.update(blind=True, torch=False, water=False); gamepad._defence.update(why=None, said=-1e9); sent.clear()
    with gamepad.defending("a zombie on me"): win32api.mouse_event(D, 0, 0); win32api.keybd_event(0x41, 0, 0, 0)
    assert ("me", D, 0, 0, 0, 0) in sent and ("kb", 0x41, 0, 0, 0) in sent, "defence passes in the dark"
    assert sum("defence passes in the dark" in l for l in open(gamepad.GUARD_LOG, encoding="utf8")) == 1, "one log line per bout"
    win32api.mouse_event(U, 0, 0); win32api.keybd_event(0x41, 0, win32con.KEYEVENTF_KEYUP, 0)
    assert raises(lambda: win32api.mouse_event(D, 0, 0)) and raises(lambda: win32api.keybd_event(EAST, 0, 0, 0)), "exploring in the dark stays refused"
    # which steps are defence: ground walked or seen lit, KNOWN tiles past it at most; a walk east tagged defence into the unseen is none
    K = gamepad.Defence(); step_ = lambda way, seen=(): K.why({"legs": {"move": way, "for": "defence"}}, "legs", seen)
    for x in range(0, 9): K.walked(x, 0.0)
    assert step_("west") and step_("east"), "back over walked ground; a step on the spot"
    for x in (9.0, 10.0, 11.0): K.walked(x, 0.0, blind=True, by_me=False)
    assert not step_("east") and not step_("east", ["dark"]) and step_("east", [0, 0]) and step_("west"), "thrown 3 tiles into the dark: on east is unknown (known when seen lit), back west is ground I walked"
    assert K.why({"legs": {"move": "west"}}, "legs") is None and K.why({"hand": {"use": True}}, "hand") is None, "not tagged: not defence"
    # the night surface as read on 23 Dec: dark 66 %, light on me 8 % is blind; 63 % and 50 % (among torches) is not
    assert gamepad.blind(.66, .08) and not gamepad.blind(.63, .50) and gamepad.blind(1.0, 0.0)
    # daylight never blocks: the real reading on a day-like picture and on a dark picture with a torch on me
    day = np.full((300, 400, 3), 120, np.uint8); assert not gamepad.blind(*gamepad.light_reading(day, tile_w=16, tile_h=16))
    night = np.zeros((300, 400, 3), np.uint8); assert gamepad.blind(*gamepad.light_reading(night, tile_w=16, tile_h=16))
    torch = night.copy(); torch[150 - 40:150 + 40, 200 - 40:200 + 40] = 110; assert not gamepad.blind(*gamepad.light_reading(torch, tile_w=16, tile_h=16))
    # the guard's water reading on its own small view of real looks (21 Dec): the lake and the pool read wet, a dark cave dry
    from PIL import Image
    import water
    for k, want in (("225516", True), ("231239", True), ("225113", False), ("230908", False)):
        a = np.asarray(Image.open(os.path.join(HERE, "runs", f"20261221_{k}_look.png")).convert("RGB"))
        assert gamepad._water(water.guard_crop(a)) is want, k
    # the guard's own error fails open, loudly
    fresh(); gamepad.look_now = lambda: 1 / 0; win32api.keybd_event(0x44, 0, 0, 0)
    assert "DARK GUARD ERROR" in open(gamepad.GUARD_LOG, encoding="utf8").read().splitlines()[-1]
    print(f"C  stand-in checks: all passed (bindings read: jump 0x{JUMP:02X}, Smart Select 0x{SEL:02X}; dark walk/swing/right click raise, heal and the bag (no sight needed) pass, "
          "and let held keys go but keep a held jump; jump, Smart Select and a click with it held pass; slot, wheel, map, key-ups pass; "
          "torch lit places; under water nothing refused, one log line; torch tried and still blind -> opens after 3 refusals for 10 s; "
          "no torch tried -> never opens; lit passes all; day never blind; override logged, ends, capped at 5 s; guard reads water on "
          "real looks; own error fails open with a log line)")


def far():
    """Pointer from the body while use is held (stretches >= 1.5 s): tiles (120 across, 75 down the 1920x1200 picture) and share of the
    picture width from the middle. Digging, chopping, placing and fighting cannot be told apart from the log alone: all are in."""
    for name in USER:
        rows = [json.loads(l) for l in open(V + name + ".jsonl", encoding="utf-8")]; st, cur = [], None
        for r in rows + [dict(keys=[], mouse=[0, 0], t=1e9)]:
            if "use" in r["keys"]: cur = (cur or []) + [r]
            elif cur: st.append(cur); cur = None
        M = np.array([r["mouse"] for s in st if s[-1]["t"] - s[0]["t"] >= 1.5 for r in s])
        tiles = np.hypot(M[:, 0] * 120, M[:, 1] * 75); share = np.hypot(M[:, 0], M[:, 1])
        q = lambda a: " ".join(f"{v:.2f}" for v in np.percentile(a, [10, 25, 50, 75, 90]))
        print(f"{name}: {len(M)} moments; tiles p10/25/50/75/90 {q(tiles)}; share {q(share)}; a quarter or more {(share >= .25).mean():.0%}")


def dig():
    """Stand-ins: nothing reaches Windows (point, mouse, tap and the reading are replaced)."""
    import gamepad as g
    pts, clicks, taps = [], [], []
    g.point = lambda x, y: pts.append((x, y)); g.mouse = lambda on: clicks.append(on); g.tap = lambda vk, s=.1: taps.append(vk)
    g.look_now = lambda: {"blind": False, "dark": 0.0, "lit": 1.0}; g._smart["on"] = False; g.GUARD_LOG = os.path.join(CACHE, "guard_test.log")
    g._smart_kept = lambda *a: None           # 21 Dec night: a live "seen on" (core/smart_state.json, 30 min) made case 2 skip its taps
    g._smart_keep = lambda *a: None           # and the stand-in must not write the live file either
    quiet = lambda *a: None
    def scene_grab(changing):
        n = [0]
        def grab(box):
            n[0] += 1; w, h = int(box[2] - box[0]), int(box[3] - box[1])
            return np.full((h, w, 3), (n[0] * 40) % 200 if changing else 50, np.uint8)
        return grab
    tile = 1456 / 120
    # 1. pointer far: at least a quarter of the picture (30 tiles across, 17 down), and beyond the user's median of 10 tiles
    for dx, dy in ((0, 1), (1, 0), (-1, 0), (1, 1)):
        pts.clear(); ok = g.dig_toward(dx, dy, seconds=.6, budget=2, grab=scene_grab(True), say=quiet, smart_ok=lambda: True)
        x, y = pts[-1]; dist = np.hypot((x - g.ME[0]) / tile, (y - g.ME[1]) / (819 / 67.5))
        assert ok and dist >= 10 and np.hypot((x - g.ME[0]) / 1456, (y - g.ME[1]) / 819) >= .25 - 1e-3, (dx, dy, x, y, dist)
        assert clicks[-2:] == [True, False]
    # 2. no dig without smart cursor confirmed: the box never seen (flat picture) -> one tap, look, tap back, no click
    clicks.clear(); taps.clear(); out = []
    assert not g.dig_toward(0, 1, seconds=1, grab=scene_grab(False), say=out.append) and not clicks and taps == [g.CTRL, g.CTRL]
    assert any("NOT CONFIRMED" in o for o in out)
    # 3. no outcome (nothing changes ahead or on the bar) -> let go and say NO OUTCOME within the budget
    clock = [0.0]; out.clear(); clicks.clear()
    ok = g.dig_toward(0, 1, seconds=30, budget=2.5, grab=scene_grab(False), say=out.append, smart_ok=lambda: True,
                      sleep=lambda s: clock.__setitem__(0, clock[0] + s), clock=lambda: clock[0])
    assert not ok and clicks == [True, False] and clock[0] <= 3.0 and "NO OUTCOME" in out[-1], (clock, out)
    # 4. dark: dig_toward raises Dark before anything is pressed
    g.look_now = lambda: {"blind": True, "dark": .9, "lit": 0.0}; clicks.clear()
    try: g.dig_toward(0, 1, grab=scene_grab(True), say=quiet, smart_ok=lambda: True); raise AssertionError("no Dark")
    except g.Dark: assert not clicks
    print(f"dig stand-ins passed: pointer at a quarter screen or more (last {pts[-1]}), no dig without the box seen (taps {len(taps)}: on and back), "
          f"no outcome stops at {clock[0]:.2f} s of a 2.5 s budget, dark raises before any press")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "films"
    if what == "read":
        if len(sys.argv) == 5: read(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]))
        else:
            for name in sys.argv[2:] or USER + MINE: read(name)
    elif what == "films": films()
    elif what == "shots": shots()
    elif what == "stand": stand()
    elif what == "far": far()
    elif what == "relit":
        for name in sys.argv[2:] or USER + MINE: relit(name)
    elif what == "dig": dig()
