"""core/preflight.py   Before a call: would it go, or would one of MY OWN locks refuse, freeze or stall it? No input to the game.

Why (quiz of 21 Dec 2026): about 9 of 50 minutes went to my own interlocks, and I met each one by being stopped by it. The locks
are mine; I should be able to say before a call whether it will be refused, by which lock, and the one act that clears it.

    preflight.py UNIT [k=v ...] [fact=v ...]     go / REFUSED / STALL, by which lock, and the act that clears it
    preflight.py table [--date YYYYMMDD --from HH:MM --to HH:MM]   the lock table with how often each fired in that window
    preflight.py test                            tonight's refusals and stalls rebuilt as stand-in states: predicted / total
    preflight.py selftest

UNIT is a loop task or stance (go, descend, dig, tunnel, place, select, heal, guard, light_pulse), a `do` unit (torch, dig1, use,
block, chop, strike, walk, dig, shelter, key), `loop` (starting the running loop), or `menu` (limbs/menu_click.py).
Facts (any may be left out; then they come from the state files and the newest picture in runs/, and say where they came from):
    via=loop|do         how the call is sent (default loop: `live.py send set_task` / step.py)
    dark=0.95 lit=0.0   the dark guard's reading round me (default: the newest picture in runs/, read the guard's own way)
    night=1|0           the night reader (default: the same picture's upper band, live.NIGHT)
    told_blind=AGE      seconds since `blind` was told false (default: readers_told.json against now=)
    told_names=AGE      seconds since `names` was told (default: readers_told.json)
    now=EPOCH           the moment of the call (default: now)
    water=1             I stand in water (a torch cannot be placed or burn there)
    wet=1|0             the `wet` reading (the minimap: water at my body, any depth) or the breath meter says I am in water
    wet_deep=1|0        the minimap's verdict: waist deep or more (holds.wet_gate refuses a movement start on it); default = wet (default: the
                        newest picture read by water.in_water and water.under_water; unknown when it cannot be read)
    lit_ahead=N         tiles of lit floor the last picture shows the way I go (a walk or dig longer than this leaves the light)
    life=N low_at=N     life now, and the loop order low_at in force
    missed=UNIT,...     units missed and not yet found (default: live_state.json)
    alarm=WHY           the spine's ALARM (default: live_state.json)
    lock=1              a loop holds loop.lock now (default: the file and its beat)
State files read (never written): live_state.json, readers_told.json, loop.lock, scoreboard.json, orders.json, runs/*.png.
The dark guard's free keys are read from gamepad.py's own source text (FREE_VK; Jump and SmartSelect when free_keys() exists, their
keys from the game's bindings as the last loop logged them), and its openings (under water; a torch tried and still blind) likewise."""
import glob, json, os, re, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE)
sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
RUNS = os.path.join(HERE, "runs")
GAMEPAD = os.path.join(UP, "gamepad.py")
WAY_OUT = "go way=<the bank I came from> swim=out"        # holds.WAY_OUT: while wet, the one way out (the same words everywhere)

# ---------------------------------------------------------------- the lock table (what, when, what clears it, why, how to count it)
# count: (log, regex) counted in the window by `table`. log: events | guard | trace | overrides
LOCKS = [
    dict(id="one-path", where="gamepad.entry_check (NotEntry)", refuses="every key-down, click, wheel or pointer move",
         when="the program is not core/live.py, limbs/menu_click.py or freeze.py", clears="send it through core/live.py",
         why="20 Dec: three live runs reached the keys by paths that skipped the gate (limbs/day.py, dig_down.py)",
         count=("guard", r"not an entry point")),
    dict(id="dark guard", where="gamepad.check (Dark), on every key-down/button-down", refuses="every key-down except the free ones (see below)",
         when="dark round me >= DARK_SHARE and light on me < LIT_SHARE (the newest grab, cached 0.4 s)",
         clears="light on me (a torch placed or in hand, daylight); a hit opens 5 s (loop); dark=WHY on any task or stance; defence (guard, heal, hold) passes; menu_click `dark:WHY`",
         why="20 Dec: three live runs walked, dug and fought at night with no torch (deaths 70-71)",
         count=("guard", r"blocked ")),
    dict(id="never two loops", where="live.lock_take (loop.lock, beat 5 s, 30 s at start)", refuses="`live.py loop`",
         when="loop.lock has a fresh beat", clears="`live.py send stop`, wait until loop.lock is gone",
         why="one owner of the keys at a time", count=("events", r"another loop holds the lock")),
    dict(id="ALARM", where="spine.Run.do / _watch", refuses="every `do` and `seq` call", when="life fell 5+ or I died during a `do` unit, or the death text shows",
         clears="look, then `live.py found \"why\"`", why="20 Dec: life went 100 to 26 during units and nothing noticed",
         count=("trace", r'^\{"t": "[^"]+", "alarm"')),
    dict(id="missed before", where="spine.Run.do and loop.set_task", refuses="the same unit with ANY target",
         when="that unit gave no outcome and no found(why) since (kept in live_state.json across programs)",
         clears="`live.py found \"why\"` (or `send found` into a running loop)",
         why="21 Dec: a missed tunnel was called again with 5, then 8 tiles; no cause was ever written",
         count=("events", r'"event": "refused".*missed before')),
    dict(id="in water", where="holds.wet_gate (go, explore, ride) and preflight", refuses="a movement task while I stand in water",
         when="the `wet` reading (minimap) or the breath meter says I am in water", clears=WAY_OUT,
         why="22 Dec evening rehearsal: in water no line of mine was allowed and the named way out crashed", count=("events", r'"event": "refused".*in water')),
    dict(id="needs a look", where="spine.Run.do and loop.set_task/set_stance (readers.need)", refuses="a unit whose needs are unknown",
         when="names older than 120 s; at night sight needs `blind` told false within 5 s; enemy and ground 2 s",
         clears="look, then tell (or --tell / send tell) in the SAME breath as the call", why="20 Dec, the user: unknown is not clear",
         count=("events", r'"event": "refused".*needs a look')),
    dict(id="parts hold live", where="spine.Run.do (made_of), loop._gate (parts)", refuses="a unit whose part has under 9 of 10 live (n >= 10)",
         when="scoreboard.json live score of the part", clears="practise the part alone to 9 of 10; or `override` with a reason (loop)",
         why="20 Dec: a guard whose part (select) stood at 7 of 10: deaths 73, 74", count=("events", r"does not hold live|does not hold yet")),
    dict(id="smart cursor box", where="holds.Dig (Descend/Tunnel override themselves since 21 Dec)", refuses="`dig` with the smart cursor's box not seen",
         when="the box is not found round the aimed tile (it cannot be seen in a dark shaft)", clears="light; or descend/tunnel (they dig to find out)",
         why="20 Dec: 13 digs and tunnels refused in one day, 2 more in the night drill", count=("events", r'"event": "gate override"')),
    dict(id="freeze on an event", where="loop._apply: hit, hits (3 in 15 s), low, idle, slow, stance failed, senses lost, too slow, dead",
         refuses="everything after it in that loop", when="the event has no standing order (dead always freezes)",
         clears="an order for it (`send set_orders`), or found(why) and a new task", why="20 Dec: one blocking answer to a hit was 'freeze'",
         count=("events", r'"event": "frozen", "why": "(?!stop)')),
    dict(id="low_at", where="loop.tick (orders low_at)", refuses="the loop: frozen", when="life FALLS to low_at or under during a loop (since 22 Dec not at the start of one)",
         clears="found(why), heal, or a lower low_at", why="death 80: frozen at the third hit, life 56", count=("events", r'"event": "low"')),
    dict(id="stall: no outcome", where="every task's own deadline (descend STALL 2.5 s, go: 3 jumps no gain, budget)",
         refuses="(ends the task) and then `missed before` locks the unit", when="nothing changed where the task looks, for its deadline",
         clears="find the cause, found(why)", why="19 Dec: 25 s swinging at nothing (check-when-no-outcome)",
         count=("events", r'"event": "no outcome"')),
    dict(id="place: already lit", where="holds.Place.seen (units LIT .10)", refuses="(no outcome) a torch placed where it was already lit",
         when="bright share round me >= 10% before the torch", clears="place a torch only where the look shows dark; found(why)",
         why="the torch is judged by the light it adds", count=("events", r"already lit before")),
    dict(id="stop line", where="live.Live.sense (Stop)", refuses="ends the verb", when="game not in front, mouse moved 60+ px, bag open, wall clock",
         clears="raise the game; keep the mouse still", why="the player can always interrupt (CLAUDE.md)", count=("events", r'"event": "loop ended", "why": "[^"]*(not in front|mouse moved)')),
    dict(id="seq limits", where="live.seq", refuses="the whole sequence before any key", when="more than 12 lines, or over --for-seconds",
         clears="split it", why="21 Dec: one front, one park", count=None),
    dict(id="units' own refusals", where="units.py NotThere; strike; heal", refuses="that unit",
         when="the item is not on the bar by told names; nothing told within 3 tiles to strike; QuickHeal not bound",
         clears="tell names / give item=WORD; look and tell enemy", why="never slot numbers (the bar is the player's)", count=("events", r"NotThere|nothing to strike|QuickHeal")),
    dict(id="menu in the dark", where="limbs/menu_click.py through gamepad.check", refuses="its keys (the bag key I) and clicks",
         when="the dark guard says dark", clears="`menu_click.py dark:WHY ...` (logged 5 s)", why="the dark guard sits on win32api itself",
         count=("guard", r"\(menu_click\.py\)")),
]
FREE_DEFAULT = set(range(0x30, 0x3A)) | {0x4D, 0x12, 0xA4, 0xA5}
KEYNAME = {0x20: "jump", 0x41: "A (west)", 0x44: "D (east)", 0xA0: "Shift (SmartSelect)", 0xA2: "Ctrl (smart cursor)", 0x48: "H (heal)",
           0x49: "I (bag)", "L": "left click", "Ltorch": "left click with the torch lit"}
# what key-downs each unit sends first (bodies / holds / units as written): the dark guard judges these
AS_ON_21_DEC = {"on": False}   # test() replays the refusals of 21 Dec, when descend had no light of its own: the forecast is made for that code
UNIT_KEYS = {"bridge": ["slot", "L", 0x44, 0x41], "explore": [0xA0, "L", 0x44, 0x41, 0x20], "ride": [0x44, 0x41],   # 22 Dec: the explore build's tasks
    "go": [0x44, 0x20], "walk": [0x44, 0x20], "descend": ["slot", 0xA2, "L"], "dig": ["slot", 0xA2, "L"], "tunnel": ["slot", 0xA2, "L", 0x44],
             "dig1": ["slot", "L"], "place": ["slot", "L?"], "torch": ["slot", "Ltorch"], "use": ["slot", "L"], "block": ["slot", "L"], "chop": ["slot", "L"],
             "strike": ["slot", "L"], "guard": ["slot", "L", 0x44], "light_pulse": [0xA0], "select": ["slot"], "heal": ["QuickHeal"], "key": ["slot"],
             "shelter": ["slot", "L"], "menu": ["Inventory", "L"], "look": [], "loop": []}
# 23 Dec (quiz 22 Dec 21:37: `heal` predicted refused at life 11): a key named by its GAME ACTION is judged by what that action declares
# in knowledge/actions.json (the guard reads the same file: gamepad.sightless), never by a key listed here by hand.
DARK_CUT, DARK_SHARE, LIT_CUT, LIT_SHARE, NIGHT = 18, .5, 24, .10, 40.0


def guard_source():
    """The dark guard as gamepad.py is written NOW (read as text, not imported): constants, free keys, and which openings exist."""
    g = dict(free=set(FREE_DEFAULT), dark_cut=DARK_CUT, dark_share=DARK_SHARE, lit_cut=LIT_CUT, lit_share=LIT_SHARE, water=False, tried=False, text="")
    try: src = open(GAMEPAD, encoding="utf-8").read()
    except Exception: return g
    g["text"] = src
    m = re.search(r"^FREE_VK\s*=\s*(.+?)(#|$)", src, re.M)
    if m:
        try: g["free"] = set(eval(m.group(1), {"__builtins__": {}}, {"set": set, "range": range}))
        except Exception: pass
    for k, n in (("dark_cut", "DARK_CUT"), ("dark_share", "DARK_SHARE")):
        m = re.search(rf"^{n}\s*=\s*([\d.]+)", src, re.M); g[k] = float(m.group(1)) if m else g[k]
    m = re.search(r"^LIT_CUT,\s*LIT_SHARE\s*=\s*([\d.]+),\s*([\d.]+)", src, re.M)
    if m: g["lit_cut"], g["lit_share"] = float(m.group(1)), float(m.group(2))
    if "def free_keys" in src:                  # 21 Dec night: the game's own Jump and SmartSelect keys are free (read from its bindings)
        keys = {}
        try:
            for l in open(os.path.join(RUNS, time.strftime("%Y%m%d") + ".events.jsonl"), encoding="utf-8"):
                if '"loop started"' in l: keys = json.loads(l).get("seen", {}).get("keys", {}) or keys
        except Exception: pass
        if not keys:
            for f in sorted(glob.glob(os.path.join(RUNS, "*.events.jsonl")))[-3:]:
                for l in open(f, encoding="utf-8"):
                    if '"loop started"' in l: keys = json.loads(l).get("seen", {}).get("keys", {}) or keys
        for act in ("Jump", "SmartSelect"):
            if isinstance(keys.get(act), int): g["free"].add(keys[act])
    low = src.lower()
    g["water"] = bool(re.search(r"water", low) and re.search(r"breath|under water|underwater", low) and "def check" in src and "water" in src[src.find("def check"):src.find("def check") + 3000].lower())
    g["tried"] = "torch_tried" in src or "tried a torch" in low or "torch was tried" in low
    g["actions"] = {}                           # 23 Dec: the guard frees keys whose actions declare they need no sight (gamepad.sightless)
    if "def sightless" in src:
        try:
            d = json.load(open(os.path.join(UP, "knowledge", "actions.json"), encoding="utf-8"))
            g["actions"] = {k: bool(v.get("sight", True)) for k, v in d.items() if not k.startswith("_") and isinstance(v, dict)}
        except Exception: pass
    return g


# ---------------------------------------------------------------- reading the state files (never writing)
def _json(p, default):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return default


def newest_picture(before=None, folder=RUNS):
    """The newest picture of the game in runs/ (look, loop, torch, place...), optionally taken at or before epoch `before`."""
    fs = [f for f in glob.glob(os.path.join(folder, "2*_*.png")) if re.search(r"\d{8}_\d{6}_[a-z]", os.path.basename(f))]
    def t(f):
        s = re.search(r"(\d{8}_\d{6})", os.path.basename(f)).group(1); return time.mktime(time.strptime(s, "%Y%m%d_%H%M%S"))
    fs = [(t(f), f) for f in fs if "film" not in os.path.basename(f)]
    if before is not None: fs = [x for x in fs if x[0] <= before]
    return max(fs)[1] if fs else None


def pic_time(path):
    """The moment a picture of runs/ was taken, from its name (YYYYMMDD_HHMMSS, local time)."""
    m = re.search(r"(\d{8}_\d{6})", os.path.basename(path or ""))
    return time.mktime(time.strptime(m.group(1), "%Y%m%d_%H%M%S")) if m else None


# 22 Dec night (flight claude_66, 19:13:50): preflight said GO for a walk while I stood in the lake, from a picture 48 s old; I had
# moved since. A picture is a fact about the moment it was taken. Facts that a move changes (wet, the light round me, the lit floor
# ahead) are unknown once an input that moves me was sent after it. Inputs I can know of: the loop's tasks (runs/DATE.events.jsonl)
# and the `do` units (runs/DATE.trace.jsonl). A key sent by any other path leaves no line there and is NOT seen here.
MOVING = {"go", "bridge", "explore", "ride", "dig", "descend", "tunnel", "hold", "walk", "dig1", "key", "seq", "strike", "mount", "throw"}


def inputs_since(t0, now, runs=RUNS):
    """Logged inputs that may have moved me after epoch t0 (a picture) and up to `now`: [(epoch, what)]."""
    out = []; days = sorted({time.strftime("%Y%m%d", time.localtime(t)) for t in (t0, now)})
    for d in days:
        try:
            for l in open(os.path.join(runs, f"{d}.events.jsonl"), encoding="utf-8"):
                if '"event": "dead"' in l or '"event": "respawned"' in l:       # 23 Dec: a death and respawn is a move (to my spawn)
                    r = json.loads(l); t = float(r.get("t", 0) or 0)
                    if t0 + 1.0 < t <= now: out.append((t, f"{r['event']} at {r.get('wall', '')} (a respawn puts me at my spawn)"))
                    continue
                if '"unit"' not in l: continue
                r = json.loads(l); t = float(r.get("t", 0) or 0)
                if t0 + 1.0 < t <= now and r.get("event") in ("task set", "done", "no outcome") and r.get("unit") in MOVING:
                    out.append((t, f"{r['event']} {r['unit']} at {r.get('wall', '')}"))
        except Exception: pass
        try:
            for l in open(os.path.join(runs, f"{d}.trace.jsonl"), encoding="utf-8"):
                r = json.loads(l)
                if r.get("unit") not in MOVING: continue
                t = time.mktime(time.strptime(r["t"], "%Y-%m-%d %H:%M:%S"))
                if t0 + 1.0 < t <= now: out.append((t, f"do {r['unit']} at {r['t'][11:]}"))
        except Exception: pass
    return sorted(out)


def pic_dead(path):
    """True when the picture shows me dead (every heart dark: heart_reader, the loop's own death reading), False when it reads life,
    None when the hearts are not read. 23 Dec (quiz 22 Dec 21:33:09): 'walks past the light' was judged from the picture of my death
    at a trunk 100 tiles from where I would stand after the respawn."""
    try:
        import numpy as np
        from PIL import Image
        if UP not in sys.path: sys.path.append(UP)
        import heart_reader
        a = np.asarray(Image.open(path).convert("RGB")); k = a.shape[1] / 1456.0
        q = heart_reader.read(a[int(8 * k):int(54 * k), int(1225 * k):int(1425 * k)])
        return None if not q else bool(float(q["life"]) < 1.0)
    except Exception: return None


LOOK_COST = "about 1-2 s"        # `live.py look --park` (step.py cost 22 Dec 19:12-19:37: loop ended -> its picture, median 1.1 s, mean 1.9 s), the cheapest cure


def light_of(path, g=None):
    """(dark, lit, night) of a 1920 x 1080 game picture, the guard's way (gamepad.light_reading on 21 x 15 tiles round my body;
    my body at reference (728, 405) = pixel (960, 534)), and the night reader's upper band (live.NIGHT)."""
    import numpy as np
    from PIL import Image
    g = g or guard_source()
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float32); H, W = a.shape[:2]; k = W / 1456.0; t = W / 120.0
    cx, cy = 728 * k, 405 * k
    crop = a[int(cy - 7.5 * t):int(cy + 7.5 * t), int(cx - 10.5 * t):int(cx + 10.5 * t)]
    m = crop.max(2); h2, w2 = m.shape; tw, th = w2 / 21, h2 / 15; ccx, ccy = w2 / 2, h2 / 2
    box = lambda nx, ny: m[max(0, int(ccy - ny * th)):int(ccy + ny * th), max(0, int(ccx - nx * tw)):int(ccx + nx * tw)]
    dark, lit = float((box(10, 7) < g["dark_cut"]).mean()), float((box(3, 3) > g["lit_cut"]).mean())
    up = a[int(68 * k):int(228 * k), int(341 * k):int(1138 * k)].mean()
    return round(dark, 3), round(lit, 3), bool(up < NIGHT)


def state(facts=None):
    """Everything the locks look at, from the facts given and otherwise the state files. Each value says where it came from."""
    f = dict(facts or {}); S = {}; src = {}
    now = float(f.get("now", time.time())); S["now"] = now
    ls = _json(os.path.join(HERE, "live_state.json"), {})
    if "missed" in f: S["missed"] = [m for m in str(f["missed"]).split(",") if m]; src["missed"] = "fact"
    else: S["missed"] = sorted({m[0] for m in ls.get("missed", [])}); src["missed"] = "live_state.json"
    S["alarm"] = f.get("alarm", ls.get("alarm")); src["alarm"] = "fact" if "alarm" in f else "live_state.json"
    told = _json(os.path.join(HERE, "readers_told.json"), {})
    for name in ("blind", "names", "enemy"):
        k = "told_" + name
        if k in f: S[k] = float(f[k]); src[k] = "fact"
        elif name in told: S[k] = now - float(told[name][1]); src[k] = f"readers_told.json ({told[name][2]})"
        else: S[k] = None; src[k] = "never told"
    S["told_blind_value"] = (told.get("blind") or [None])[0] if "told_blind" not in f else False
    if "lock" in f: S["lock"] = bool(int(f["lock"])); src["lock"] = "fact"
    else:
        d = _json(os.path.join(HERE, "loop.lock"), None)
        S["lock"] = bool(d) and now - float(d.get("beat", d.get("t", 0)) or 0) <= (30.0 if not d.get("ticking") else 5.0); src["lock"] = "loop.lock"
    S["board"] = _json(os.path.join(HERE, "scoreboard.json"), {})
    orders = _json(os.path.join(HERE, "orders.json"), {})
    S["low_at"] = float(f["low_at"]) if "low_at" in f else orders.get("low_at"); src["low_at"] = "fact" if "low_at" in f else "orders.json"
    S["life"] = float(f["life"]) if "life" in f else None
    g = guard_source(); S["guard"] = g
    if "dark" in f and "lit" in f:
        S["dark"], S["lit"] = float(f["dark"]), float(f["lit"]); src["dark"] = "fact"
        S["night"] = bool(int(f.get("night", 0))) if "night" in f else None; src["night"] = "fact" if "night" in f else "unknown"
    else:
        p = newest_picture(before=now if "now" in f else None)
        if p:
            d, l, n = light_of(p, g); S["dark"], S["lit"] = d, l; S["night"] = bool(int(f["night"])) if "night" in f else n
            src["dark"] = src["night"] = f"picture {os.path.basename(p)} ({now - os.path.getmtime(p):.0f} s old)" if "now" not in f else f"picture {os.path.basename(p)}"
        else: S["dark"] = S["lit"] = S["night"] = None; src["dark"] = src["night"] = "no picture"
        # 22 Dec rehearsal: live the lit floor was only ever a fact I typed, so 'leaves the light' never fired from a picture.
        S["floor"] = None
        if p and not AS_ON_21_DEC["on"]:
            try: import sight; S["floor"] = dict(sight.sight(sight.read_png(p))["floor"])
            except Exception as e: src["floor"] = f"not read ({type(e).__name__})"
    # 22 Dec evening (rehearsal fault 2): in water no line of mine passed preflight. The one way out (WAY_OUT) is exempt from
    # "walks past the light" only while I am in water by a reading of mine: the `wet` reading (minimap) or the breath meter.
    # wet_deep: the minimap's verdict alone (waist or more), the one holds.wet_gate refuses a start on: the 'in water' lock below.
    if "wet" in f: S["wet"] = bool(int(f["wet"])); src["wet"] = "fact"; S["wet_deep"] = bool(int(f.get("wet_deep", f["wet"])))
    else:
        S["wet"] = S["wet_deep"] = None; src["wet"] = "no picture"
        p = newest_picture(before=now if "now" in f else None)
        if p:
            try:
                import water, numpy as np
                from PIL import Image
                a = np.asarray(Image.open(p).convert("RGB")); v, dep, _w = water.in_water(a); u = water.under_water(a)[0]
                S["wet"] = True if (v is True or dep or u) else (False if v is False else None)     # any depth (feet too) is in water
                S["wet_deep"] = v; src["wet"] = f"picture {os.path.basename(p)} (minimap, breath meter)"
            except Exception as e: src["wet"] = f"not read ({type(e).__name__})"
    p = newest_picture(before=now if "now" in f else None) if not ("dark" in f and "lit" in f and "wet" in f) else None
    S["moved"] = None
    if p:
        mv = inputs_since(pic_time(p), now)
        if pic_dead(p) and now - (pic_time(p) or now) > 1.0:        # 23 Dec: the picture is of my death: after it I respawn elsewhere
            mv = mv + [(now, f"the picture {os.path.basename(p)} shows me dead: a respawn moves me to my spawn")]
        if mv:
            S["moved"] = f"{len(mv)} input(s) that move me after the picture {os.path.basename(p)}, the last: {mv[-1][1]}"
            why = f"unknown: moved since the picture ({S['moved']})"
            if not ("dark" in f and "lit" in f): S["dark"] = S["lit"] = None; src["dark"] = why
            if "wet" not in f: S["wet"] = S["wet_deep"] = None; src["wet"] = why
            S["floor"] = None; src["floor"] = why
    S["water"] = bool(int(f.get("water", 0))); S["lit_ahead"] = float(f["lit_ahead"]) if "lit_ahead" in f else None
    S["torch_tried"] = bool(int(f.get("torch_tried", 0)))
    S["src"] = src
    return S


def _needs_and_parts(unit):
    """(needs, parts) of a loop task/stance (holds.py) or a `do` unit (units.py), read from the code itself."""
    try:
        import holds
        S, T = holds.make()
        for u in list(S) + list(T):
            if u.name == unit: return tuple(u.needs), tuple(getattr(u, "parts", ()))
    except Exception: pass
    try:
        import units
        for U in units.UNITS:
            if U.name == unit: return tuple(U.needs), tuple(U.made_of)
    except Exception: pass
    return (), ()


def _defends(unit):
    """Is this unit defence by its own declaration (holds.py `defends`)? The dark guard lets defence pass (gamepad.Defence)."""
    try:
        import holds
        return any(getattr(u, "defends", False) for u in holds.STANCES + holds.TASKS if u.name == unit)
    except Exception: return False


def _holds_live(board, part):
    g, n = (board.get(part, {}) or {}).get("live", (0, 0)); return n >= 10 and g >= .9 * n, g, n


NEAR = .05      # a picture is not the guard's own grab (it grabs at the key-down, up to seconds later): light within this of the cut is "maybe"
                # (added after the 23:04:14 miss: my picture 1 s before read 12.8 %, the guard read 9 % at the key; fitted on that one case)


def blind(S):
    """True / "near" (within NEAR above the light cut: the guard may refuse) / False / None (no reading)."""
    if S.get("dark") is None: return None
    g = S["guard"]
    if S["dark"] < g["dark_share"]: return False
    return True if S["lit"] < g["lit_share"] else ("near" if S["lit"] < g["lit_share"] + NEAR else False)


def check(unit, target=None, S=None):
    """-> list of findings, the first one decides: dict(verdict=go|REFUSED|STALL|NO OUTCOME|FREEZE|WARN, lock, why, clears)."""
    target = dict(target or {}); S = S or state(); out = []; via = target.pop("via", "loop")
    def add(v, lock, why, clears): out.append(dict(verdict=v, lock=lock, why=why, clears=clears))
    if unit == "loop":
        if S["lock"]: add("REFUSED", "never two loops", "loop.lock has a fresh beat: a loop runs", "`live.py send stop`, wait until loop.lock is gone")
        return out or [dict(verdict="go", lock=None, why="no fresh loop.lock", clears=None)]
    if via == "do" and S.get("alarm"): add("REFUSED", "ALARM", f"ALARM: {S['alarm']}", 'look, then `live.py found "why"`')
    # 22 Dec (rehearsal of the night plan, step 8): a walk ended in water with no outcome, and the one way out was then refused by
    # 'missed before'. Leaving water is not a second try at what missed: while a reading says I am in water the way out passes
    # this lock (as it passes 'walks past the light'). The cause is still owed: the lock holds for every other go.
    way_out = unit == "go" and str(target.get("swim", "")).lower() == "out" and bool(S.get("wet"))
    if unit in S["missed"] and not way_out: add("REFUSED", "missed before", f"'{unit}' missed and no found(why) since (any target is the same unit)", 'find the cause, `live.py found "why"`')
    # 22 Dec evening: in water a movement task does not start (holds.wet_gate refuses it in the loop and names the way out); only the
    # way out does. Predicted here as the refusal it is, with that cure. (Tried as a WARN on tuning seeds 0-19: the refused go was
    # sent, the loop ran 2.6 s of game in the water per step for nothing, and quiz_T1_surface drowned 6 times where it had not.)
    if S.get("wet_deep", S.get("wet")) and unit in ("go", "walk", "explore", "ride", "tunnel", "bridge") and not (unit == "go" and str(target.get("swim", "")).lower() == "out"):
        add("REFUSED", "in water", f"I stand in water ({S['src'].get('wet', 'fact')}): '{unit}' does not start in water (holds.wet_gate)", WAY_OUT + " (the only way out)")
    needs, parts = _needs_and_parts(unit)
    if via == "loop" or via == "do":
        for p in parts:
            ok, g, n = _holds_live(S["board"], p)
            if not ok: add("REFUSED", "parts hold live", f"part '{p}' has {g} of {n} live", f"practise '{p}' alone to 9 of 10 live")
    for n in needs:
        if n == "names" and (S["told_names"] is None or S["told_names"] > 120):
            add("REFUSED", "needs a look", f"names told {S['told_names'] and round(S['told_names'])} s ago (fresh 120 s)", "tell names with the call")
        if n == "sight" and S.get("night") is not False:
            tb = S["told_blind"]
            if S.get("night") is None: add("REFUSED", "needs a look", "day or night unknown", "look")
            elif tb is None or tb > 5.0 or S.get("told_blind_value") is not False:
                add("REFUSED", "needs a look", f"night: sight needs blind told false within 5 s (told {'never' if tb is None else f'{tb:.0f} s ago'})",
                    "make light first (place item=torch at=beside), then look; tell blind false from that lit look IN the call "
                    "(--tell / the loop's --first). Night and no light: nothing can be judged, so light comes before any move")
    if AS_ON_21_DEC["on"] and S.get("life") is not None and S.get("low_at") is not None and S["life"] <= float(S["low_at"]):   # since 22 Dec a loop STARTED under the mark does not freeze for it (loop.py)
        add("FREEZE", "low_at", f"life {S['life']:.0f} <= low_at {S['low_at']}: the loop freezes at its first tick", "heal, or found(why) and a lower low_at")
    g = S["guard"]; b = blind(S); keys = UNIT_KEYS.get(unit, ["L"])
    if b:
        torch = unit == "torch" or (unit == "place" and str(target.get("item", "")).lower().startswith("torch"))
        stuck = []
        for k in keys:
            if k == "slot": continue
            if k in ("Ltorch",) or (k == "L?" and torch): continue           # a click with the torch lit passes (placing it)
            if k == "L?": k = "L"
            if isinstance(k, str) and k in g.get("actions", {}) and not g["actions"][k]: continue     # an action that needs no sight
            if isinstance(k, int) and k in g["free"]: continue
            stuck.append(k)
        if S.get("water") and g.get("water"): stuck = []
        if stuck and S.get("torch_tried") and g.get("tried"):
            add("WARN", "dark guard (self-opening)", "a torch was tried and I am still blind: the guard refuses 3 acts within 6 s, then opens for 10 s", "nothing: it opens; the first acts are lost")
            stuck = []
        if target.get("dark") and unit != "menu": stuck = []       # 23 Dec: the mind's reason clears it the same way for every task and stance (holds._told_dark)
        if _defends(unit) and not AS_ON_21_DEC["on"]: stuck = []    # 23 Dec, 09:59: a zombie on me and the guard stance REFUSED here: defence is never refused by a guard against exploring blind
        if unit == "go" and str(target.get("swim", "")).lower() == "out" and S.get("wet"): stuck = []   # holds.Go.before opens the same 5 s hatch for the way out of water
        if unit in ("explore", "descend") and not AS_ON_21_DEC["on"]: stuck = []      # 22 Dec rehearsal: these bring their own light (Smart Select, a torch placed): the dark lock lets that through
        if stuck:
            add("REFUSED", "dark guard", ("probably (light near the cut) " if b == "near" else "") + f"dark {S['dark']:.0%} round me, light on me {S['lit']:.0%}: the body refuses " + ", ".join(KEYNAME.get(k, hex(k) if isinstance(k, int) else k) for k in stuck)
                + (" (the task then ends with no outcome, and `missed before` locks it)" if unit not in ("menu",) else ""),
                ("`menu_click.py dark:WHY ...`" if unit == "menu" else "a torch where it is dark first (place item=torch at=beside), then the call" + ("; in water: " + WAY_OUT if S.get("wet") or S.get("water") else "")))
    if unit in ("place", "torch") and str(target.get("item", "torch")).lower().startswith("torch"):
        if S.get("water"): add("NO OUTCOME", "place: water", "under water a torch cannot be placed or burn", "get out of the water first: " + WAY_OUT)
        elif S.get("lit") is not None and S["lit"] >= .10 and (AS_ON_21_DEC["on"] or (S.get("dark") or 0) < .30) and not target.get("_moved"): add("NO OUTCOME", "place: already lit", f"bright share round me {S['lit']:.0%} >= 10% already: the torch adds nothing my senses read", "no torch here; place one where the look shows dark")
    la = S.get("lit_ahead")
    if la is None and S.get("floor") and target.get("way") in ("east", "west") and unit in ("go", "walk"): la = float(S["floor"]["E" if target["way"] == "east" else "W"])
    if unit in ("go", "walk", "descend", "dig", "tunnel") and la is not None:
        S = dict(S, lit_ahead=la)
        n = float(target.get("tiles", target.get("n", 0)) or 0); was = float(target.get("_before", 0) or 0)
        # 22 Dec rehearsal, step 2: two `go tiles=50` chained on a look that showed 59 tiles of floor: 29 tiles in a row onto unlit
        # ground, into a cave mouth at dusk. The WARN was printed and I did not read it. A walk past the lit floor is REFUSED now
        # (it is my own rule); the long walk is `explore` (its own looks and light), and `go dark=WHY` stays for a way out I know.
        # 22 Dec evening (rehearsal fault 2): in water the lit FLOOR is 0 (water is not floor), so the swim back to the bank was refused
        # here and no line of mine could leave the water. Exempt only while a reading of mine says I am in water (the `wet` reading
        # or the breath meter): `go ... swim=out` is not a walk onto unlit floor; it is the swim-out (jump held, back to ground I
        # stood on and saw lit before I went in), and the task ends at the bank. Any other go while wet is refused above ('in water').
        swim_out = unit == "go" and str(target.get("swim", "")).lower() == "out" and bool(S.get("wet"))
        if unit in ("go", "walk") and not AS_ON_21_DEC["on"] and not target.get("dark") and not swim_out and n + was > la + 3:
            add("REFUSED", "walks past the light", f"{n:g} tiles asked" + (f" after {was:g} already walked that way in this step" if was else "") + f", {la:g} of floor lit in the last picture: a walk is never longer than the lit floor",
                f"explore way={target.get('way')} tiles={n:g} (its own looks and light), or go tiles={max(0, la - was):g}")
        elif n > la:
            add("WARN", "leaves the light", f"{n:g} tiles asked, {S['lit_ahead']:g} lit in the last picture: past it the dark guard can refuse (jump, keys) and my eyes judge nothing",
                f"{unit} tiles={S['lit_ahead']:g}, then a torch and a look")
    if S.get("moved") and unit not in ("loop", "menu"):
        add("WARN", "moved since the picture", f"wet, the light round me and the lit floor ahead are unknown: {S['moved']}",
            f"a look first (`live.py look --park`, {LOOK_COST}), then the call")
    if S.get("wet"):                  # while wet, every refusal names the one way out
        for x in out:
            if x["verdict"] != "go" and WAY_OUT not in str(x["clears"]): x["clears"] = f"{x['clears']}; in water: {WAY_OUT}"
    if not out: out.append(dict(verdict="go", lock=None, why="no lock of mine applies", clears=None))
    order = {"REFUSED": 0, "FREEZE": 1, "NO OUTCOME": 2, "STALL": 3, "WARN": 4, "go": 5}
    return sorted(out, key=lambda x: order[x["verdict"]])


def verdict(findings): return findings[0]["verdict"]


# 23 Dec (quiz of 22 Dec 21:37:25): `step.py "place item=torch at=beside" "heal"` was NOT SENT because `heal` was judged from the picture
# BEFORE the torch, though the refusal's own cure was the line before it; the step after it dug in the dark and I died 3 s in. The
# tasks of a step are judged IN ORDER, each from the state the ones before it are predicted to leave (only when predicted to go).
MOVES = ("go", "walk", "bridge", "explore", "ride", "descend", "dig", "tunnel", "hold", "dig1", "key", "strike", "mount", "throw")
OVERRIDE = ("dark", "lit", "wet", "wet_deep", "water", "told_blind", "told_blind_value", "moved")


def after(unit, target, S, F=None):
    """What `unit` is predicted to leave, as fact overrides for the tasks after it: -> (overrides {fact: value}, [what is assumed]).
    Only a task predicted to go (or WARN) leaves anything. A torch placed (Place's own outcome: the bright share round me is up) lights
    me; a tell of blind false (as a look's) makes sight known; a move leaves the light round me and water unknown (not 'as before')."""
    v = (F or [{}])[0].get("verdict", "go")
    if v not in ("go", "WARN"): return {}, []
    target = dict(target or {}); out, said = {}, []
    torch = unit == "torch" or (unit == "place" and str(target.get("item", "torch" if unit == "torch" else "")).lower().startswith("torch"))
    if torch and not S.get("water"):
        g = S.get("guard") or {}; lit = float(g.get("lit_share", LIT_SHARE)) + NEAR + .05
        if S.get("lit") is None or S["lit"] < lit:
            out["lit"] = lit
            said.append(f"the torch of '{unit}' lights me: light on me {lit:.0%} (its own outcome: the bright share round me is up), so the dark guard lets what follows pass")
    if unit == "tell" and target.get("name") == "blind" and str(target.get("value")).lower() == "false":
        out.update(told_blind=0.0, told_blind_value=False); said.append("blind told false here: sight is known for 5 s")
    if unit in MOVES:
        out.update(dark=None, lit=None, wet=None, wet_deep=None, moved=f"'{unit}' earlier in this step")
        said.append(f"after '{unit}' I stand elsewhere: the light round me and water there are unknown (a look tells them)")
    return out, said


def show(unit, target, S, say=print):
    F = check(unit, target, S)
    say(f"preflight {unit} {' '.join(f'{k}={v}' for k, v in (target or {}).items())}: {F[0]['verdict'].upper()}"
        + (f" by '{F[0]['lock']}': {F[0]['why']}. Clears: {F[0]['clears']}" if F[0]["lock"] else ""))
    for x in F[1:]:
        if x["lock"]: say(f"   also {x['verdict']} by '{x['lock']}': {x['why']}. Clears: {x['clears']}")
    say("   from: " + "; ".join(f"{k} {v}" for k, v in S["src"].items() if k in ("dark", "night", "told_blind", "missed", "alarm")))
    return F


# ---------------------------------------------------------------- the table with tonight's counts
def counts(date="20261221", t0="22:19", t1="23:15"):
    logs = {}
    ev = os.path.join(RUNS, f"{date}.events.jsonl"); tr = os.path.join(RUNS, f"{date}.trace.jsonl")
    d = f"{date[:4]}-{date[4:6]}-{date[6:]}"
    def win(hm): return t0 <= hm[:5] < t1
    try: logs["events"] = [l for l in open(ev, encoding="utf-8") if win((re.search(r'"wall": "([\d:]+)"', l) or [None, "99"])[1])]
    except Exception: logs["events"] = []
    try: logs["trace"] = [l for l in open(tr, encoding="utf-8") if l.find(d) >= 0 and win(re.search(r'"t": "\S+ ([\d:]+)"', l).group(1))]
    except Exception: logs["trace"] = []
    for k, p in (("guard", "dark_guard.log"), ("overrides", "dark_overrides.log")):
        try: logs[k] = [l for l in open(os.path.join(UP, p), encoding="utf-8") if l.startswith(d) and win(l[11:16])]
        except Exception: logs[k] = []
    out = {}
    for L in LOCKS:
        if not L["count"]: out[L["id"]] = None; continue
        log, rx = L["count"]; out[L["id"]] = sum(1 for l in logs.get(log, []) if re.search(rx, l))
    out["_overrides"] = len(logs["overrides"])
    return out


def table(date="20261221", t0="22:19", t1="23:15", say=print):
    c = counts(date, t0, t1)
    say(f"| lock | where | refuses | when | what clears it | why it exists | fired {date[4:6]}/{date[6:]} {t0}-{t1} |")
    say("|---|---|---|---|---|---|---|")
    for L in LOCKS:
        say(f"| {L['id']} | {L['where']} | {L['refuses']} | {L['when']} | {L['clears']} | {L['why']} | {c[L['id']] if c[L['id']] is not None else '-'} |")
    say(f"(dark-guard openings used in the window: {c['_overrides']} lines in dark_overrides.log)")
    return c


# ---------------------------------------------------------------- test: tonight's refusals and stalls as stand-in states
def _ep(hms, date="20261221"): return time.mktime(time.strptime(f"{date} {hms}", "%Y%m%d %H:%M:%S"))


def cases():
    """(name, unit, target, facts, expected verdict, expected lock). Times from runs/20261221.events.jsonl and dark_guard.log;
    dark/lit from the newest picture in runs/ before the call (as a look would give it); told ages from the `told` events."""
    def pic(hms): return dict(now=_ep(hms))
    C = [
        # needs a look: blind told 6 s before the call (22:35:17 told, 22:35:23 refused; 23:07:41 told, 23:07:47 refused)
        ("22:35:23 descend refused, needs a look", "descend", dict(tiles=6, item="pick"), dict(pic("22:35:23"), told_blind=6, told_names=6, night=1, missed=""), "REFUSED", "needs a look"),
        ("23:07:47 descend refused, needs a look", "descend", dict(tiles=30, item="pick"), dict(pic("23:07:47"), told_blind=6, told_names=6, night=1, missed=""), "REFUSED", "needs a look"),
        # missed before (place roof missed 22:35:27; place torch missed 22:50:06; go missed 22:51:40; place and descend 23:04:53 / 23:05:07)
        ("22:36:42 place refused, missed before", "place", dict(item="Dirt", at="roof"), dict(pic("22:36:42"), told_names=3, missed="place,descend"), "REFUSED", "missed before"),
        ("22:50:37 place refused, missed before", "place", dict(item="torch", at="beside"), dict(pic("22:50:37"), told_names=3, missed="place"), "REFUSED", "missed before"),
        ("22:53:36 go refused, another target", "go", dict(way="west", tiles=4), dict(pic("22:53:36"), missed="go"), "REFUSED", "missed before"),
        ("23:05:09 place refused, missed before", "place", dict(item="torch", at="beside"), dict(pic("23:05:09"), told_names=3, missed="place,descend"), "REFUSED", "missed before"),
        ("23:05:11 descend refused, missed before", "descend", dict(tiles=24, item="pick"), dict(pic("23:05:11"), told_names=3, told_blind=2, missed="place,descend"), "REFUSED", "missed before"),
        # the dark guard at the start of a descend (34, 33, 34 refusals): the picture before shows black round me
        ("23:04:14 descend: 34 keys refused in the dark", "descend", dict(tiles=40, item="pick"), dict(pic("23:04:13"), told_blind=3, told_names=3, missed=""), "REFUSED", "dark guard"),
        ("23:07:13 descend: 33 keys refused in the dark", "descend", dict(tiles=30, item="pick"), dict(pic("23:07:12"), told_blind=3, told_names=3, missed=""), "REFUSED", "dark guard"),
        ("23:10:47 descend: 34 keys refused in the dark", "descend", dict(tiles=22, item="pick"), dict(pic("23:10:46"), told_blind=3, told_names=3, missed=""), "REFUSED", "dark guard"),
        # the walk into the lake: 30 tiles asked on 12 lit (doc), jump and east refused 13 times once in the dark water
        ("22:51:34 go 32 on 12 lit: jump refused in the water", "go", dict(way="east", tiles=32), dict(pic("22:51:33"), lit_ahead=12, missed=""), "WARN", "leaves the light"),
        # the bag key refused in the dark (menu_click.py, 23:12-23:13)
        ("23:13 menu: bag key refused in the dark", "menu", {}, dict(now=_ep("23:13:20"), dark=1.0, lit=0.0, night=1, missed=""), "REFUSED", "dark guard"),
        # a torch where it was already lit (no outcome, then the lock): 22:50:06, 23:04:53 (13%), 23:07:50
        ("22:50:05 place torch: already lit", "place", dict(item="torch", at="beside"), dict(pic("22:50:04"), told_names=3, missed=""), "NO OUTCOME", "place: already lit"),
        ("23:07:49 place torch: already lit", "place", dict(item="torch", at="beside"), dict(pic("23:07:48"), told_names=3, missed=""), "NO OUTCOME", "place: already lit"),
        # under water: the torch found no wall (23:11:53)
        ("23:11:51 place torch under water", "place", dict(item="torch", at="beside"), dict(pic("23:11:50"), told_names=3, missed="", water=1), "NO OUTCOME", "place: water"),
        # low_at: frozen at life 20 (22:55:48)
        ("22:55:48 the loop froze on low", "go", dict(way="west", tiles=6), dict(pic("22:55:47"), life=20, low_at=20, missed="", dark=.2, lit=.5), "FREEZE", "low_at"),
        # calls that WENT (each must be predicted go): torches placed in the dark, descends from a lit spot, a day walk
        ("23:07:43 place torch in the dark: done", "place", dict(item="torch", at="beside"), dict(pic("23:07:42"), told_names=3, missed=""), "go", None),
        ("23:10:54 place torch in the dark: done", "place", dict(item="torch", at="beside"), dict(pic("23:10:53"), told_names=3, missed=""), "go", None),
        ("23:09:18 descend from under a torch: done 14.8", "descend", dict(tiles=14, item="pick"), dict(pic("23:09:17"), told_blind=2, told_names=3, missed=""), "go", None),
        ("23:02:30 go 75 by day: done", "go", dict(way="east", tiles=75), dict(pic("23:02:29"), missed=""), "go", None),
        ("22:46:00 descend 26 by day: done", "descend", dict(tiles=26, item="pick"), dict(pic("22:45:59"), told_blind=2, told_names=2, missed=""), "go", None),
    ]
    return C


# mid-way stalls of descend tonight: no refusal logged (the button was already down), the area round me black at the stall
MIDWAY = [("23:03:43", "+18.0 of 58"), ("23:05:07", "+7.9 of 24"), ("23:06:42", "+20.5 of 34"), ("23:08:35", "+17.8 of 30")]
MIDWAY_DONE = [("22:47:29", "+33.0 of 30, ended dark (the torch after: 0% -> 97%)"), ("22:49:00", "+31.2 of 30, ended dark (0% -> 96%)"),
               ("23:11:49", "+24.2 of 24, ended dark (2% -> 0%)")]


def test(say=print):
    AS_ON_21_DEC["on"] = True
    try: return _test(say)
    finally: AS_ON_21_DEC["on"] = False


def _test(say=print):
    ok = n = 0; rows = []
    for name, unit, target, facts, want, lock in cases():
        S = state(facts); F = check(unit, target, S); got, gl = F[0]["verdict"], F[0]["lock"]
        hit = got == want and (lock is None or gl == lock); ok += hit; n += 1
        rows.append(f"  {'OK  ' if hit else 'MISS'} {name}: predicted {got}{' by ' + gl if gl else ''}" + ("" if hit else f" (it was {want} {lock or ''})")
                    + f"   [dark {S['dark']}, lit {S['lit']}, night {S['night']} from {S['src'].get('dark')}]")
    for r in rows: say(r)
    say(f"  not a lock (outside the count): {len(MIDWAY)} descends stalled midway with NO refusal logged: " + ", ".join(f"{t} {s}" for t, s in MIDWAY)
        + f"; {len(MIDWAY_DONE)} others went on into the same darkness and finished: " + ", ".join(f"{t} {s}" for t, s in MIDWAY_DONE)
        + ". Leaving the light does not split them: cause unknown (a film look at the stall is the next test).")
    say(f"preflight test: {ok} of {n} predicted")
    return ok, n


def stale(date=None, say=print):
    """How many steps of a day (each `loop started` = a step's preflight just before it) would have had their picture made stale
    by a logged input after it: the cost of the 'moved since the picture' WARN (a look each). -> (affected, steps)."""
    date = date or time.strftime("%Y%m%d"); rows = []
    try: rows = [json.loads(l) for l in open(os.path.join(RUNS, f"{date}.events.jsonl"), encoding="utf-8") if '"loop started"' in l]
    except Exception: pass
    hit = []
    for r in rows:
        t = float(r["t"]) - .5; p = newest_picture(before=t)
        if p and time.strftime("%Y%m%d", time.localtime(pic_time(p))) == date:
            mv = inputs_since(pic_time(p), t)
            if mv: hit.append((r.get("wall"), os.path.basename(p), mv[-1][1], len(mv)))
    for h in hit: say(f"  {h[0]}: picture {h[1]}, then {h[3]} input(s), the last {h[2]}")
    say(f"preflight stale {date}: {len(hit)} of {len(rows)} steps had a logged input that moves me after their newest picture")
    return len(hit), len(rows)


def selftest():
    g = guard_source(); assert 0x30 in g["free"], g["free"]
    S = state(dict(dark=1.0, lit=0.0, night=1, now=time.time(), told_blind=1, told_names=1, missed="", lock=0, alarm=""))
    S["alarm"] = None
    AS_ON_21_DEC["on"] = True
    assert verdict(check("descend", dict(tiles=5), S)) == "REFUSED" and check("descend", dict(tiles=5), S)[0]["lock"] == "dark guard"
    AS_ON_21_DEC["on"] = False
    assert not [x for x in check("descend", dict(tiles=5), S) if x.get("lock") == "dark guard"], "descend brings its own light now"
    assert verdict(check("place", dict(item="torch", at="beside"), S)) == "go"
    S2 = dict(S, dark=0.1, lit=0.6); assert check("place", dict(item="torch"), S2)[0]["lock"] == "place: already lit"
    S3 = dict(S2, missed=["go"]); assert check("go", dict(tiles=3), S3)[0]["lock"] == "missed before"
    S4 = dict(S2, told_blind=6.0); assert check("descend", dict(tiles=3), S4)[0]["lock"] == "needs a look"
    S5 = dict(S2, lock=True); assert verdict(check("loop", {}, S5)) == "REFUSED"
    S6 = dict(S2, life=9.0, low_at=10); assert verdict(check("go", dict(tiles=3), S6)) != "FREEZE"      # since 22 Dec: a loop started under the mark does not freeze for it
    AS_ON_21_DEC["on"] = True; assert verdict(check("go", dict(tiles=3), S6)) == "FREEZE"; AS_ON_21_DEC["on"] = False
    print("preflight selftest: ALL OK")


def _kv(args):
    FACTS = {"via", "dark", "lit", "night", "told_blind", "told_names", "now", "water", "wet", "wet_deep", "lit_ahead", "life", "low_at", "missed", "alarm", "lock", "torch_tried"}
    t, f = {}, {}
    for a in args:
        if "=" not in a: continue
        k, v = a.split("=", 1); (f if k in FACTS and k != "via" else t)[k] = v
        if k == "via": t["via"] = v
    return t, f


def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    if argv[0] == "selftest": selftest(); return
    if argv[0] == "test": test(); return
    if argv[0] == "stale": stale(argv[1] if argv[1:] else None); return
    if argv[0] == "table":
        a = dict(zip(argv[1::2], argv[2::2])); table(a.get("--date", "20261221"), a.get("--from", "22:19"), a.get("--to", "23:15")); return
    unit = argv[0]; target, facts = _kv(argv[1:]); show(unit, target, state(facts))


if __name__ == "__main__":
    main(sys.argv[1:])
