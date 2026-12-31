"""core/holds.py   The first stances and tasks of the running loop (core/loop.py), from the player's words (knowledge/cases.md;
web_labels/labels_2026-12-20b.txt n8, n11, n14): exposed at night, "light: torch or flare, then switch to the sword and swing, keep
moving, jump, move away"; light is checked "almost constantly while moving"; the look is a tap of the auto-select key ("tap shift
allows torch temporarily").

    stance guard        hand: the weapon the caller names (item=WORD), use held; pointer toward side=WAY; side=auto (the default):
                        the nearest enemy when the reading "enemy" is known, else the side the last
                        hit came from (the land threw me the other way). guards = True: a hit while held is guard's miss.
                        22 Dec night: melee at the weapon's reach (knowledge/weapons.json, knowledge/creatures/melee.json): faces
                        the harm, keeps it in the weapon's band by taps, away after a hit, light first in the dark, pauses a walk
                        for harm ahead, yields every channel a task names while no harm is near (quiet_yield); events: guard
                        (its state), outmatched, harm unknown, no torch, stance yields / retakes. Tested on core/melee_test.py.
    stance light_pulse  hand: the look (the auto-select key) for `lasts` s every `every` s (caller; default 3 s, .4 s).
    task explore        legs+hand: way=east|west tiles=N: walks only on lit floor, the torch in hand in the dark, a torch placed every
                        trail tiles; ends standing on water / pit / wall / unlit ground / a thing ahead, with the reason (21 Dec night)
    task bridge         legs+hand+pointer: way=east|west [item=NAME] [tiles=N] [have=N]: a row of blocks at foot level over water, tile
                        by tile to the reach found by outcome, onto it, again; ends "far bank reached" or a named stop (23 Dec)
    task ride           legs: way=east|west tiles=N while mounted (units.mount): ends on a hit, no gain for .8 s, the breath meter
    task go             legs: way=east|west|away for tiles=N, or until=READING turns true; a jump when progress stops.
                        In water: along the floor the way, one fresh jump each time I stand (Go._swim); the outcome says "out of water", or
                        after SWIM_TRIES jumps with no tile gained "NO WAY OUT <way>", with how high they took me.
    task dig            hand: item (default pick), use held; pointer FAR toward way; smart cursor confirmed first (gamepad.smart_on).
    task descend        hand+pointer: tiles=N (default 4) down by digging down, down_east, down_west in turn; done when body.y() grew N.
                        Makes its own light (a torch placed beside me before the dark guard's limit); stops at water (breath meter,
                        or lit water right below) with "dug into water: stopped at N tiles".
    task heal           hand: the game's Quick Heal key (QuickHeal in the selected profile) tapped once (.1 s); life +5 within 1.5 s.
    task place          hand+pointer: item=torch|a block's bar name at=(dx, dy)|list|"beside"|"roof": one use tap per thing, the
                        hand back; torch: brightness round me up after; block: the patch toward it changed (else "not confirmed").
                        A torch under water is refused at once, no key: "under water: no torch burns here; get out first".

Every check reads a reading that holds (lit, life, night by readers.py) or the picture (brightness round me, the patch ahead,
the sliding land); none knows a creature or an item beyond the word the caller gives. Each says in `weak` what it cannot tell apart.
The body is bodies.LoopBody (or a stand-in with the same methods)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
from loop import Stance, Task

TILE = 1456 / 120                    # one tile in reference points (units.TILE)
DARK_GAIN, DARK_MUCH = .03, .30      # (guesses, 22 Dec) a torch that takes this much black out of the view worked; a view this black is worth a torch
LIT = .10                            # (units.LIT, the dark guard's cut) a bright share round me at least this = already lit
CHANGED = 12.0                       # (units / gamepad.dig_toward) mean change of the patch ahead that counts as "it changed"
OPP = {"east": "west", "west": "east"}


def last_hit_side(L):
    """The side the last hit came from: the land threw me one way (body.knock), the blow came from the other. None if unread."""
    hits = [e for e in L.events if e["event"] == "hit"]
    if not hits: return None
    thrown = L.body.knock(hits[-1]["t"])
    return OPP.get(thrown)


def enemy_side(L):
    """The side of the nearest enemy by the reading "enemy" (core/enemy.py through readers.py), only when it is known (a reader
    that holds by count, or a fresh telling by the look). None otherwise: the guard then keeps its old rule."""
    try: r = L.body.reading("enemy")
    except Exception: return None
    if not r.known or not r.value: return None
    e = r.value[0]
    return e.get("side") if isinstance(e, dict) else ("east" if e[0] >= 0 else "west")     # told as [east, up] tiles also works


def scene_now(L):
    """The remembered scene (core/scene.py through readers.py: the last lit look, shifted by my slide, gone after scene.KEEP s), only
    when the reading is known (its reader holds by count on held-out moments). None otherwise: every user keeps its old rule."""
    try: r = L.body.reading("scene")
    except Exception: return None
    return r.value if r.known and r.value else None


def water_now(L):
    """(under water, bubbles left) by the breath meter (core/water.py through readers.py), only when the reading is known; else
    (None, None). 21 Dec quiz (death 85): torches tried in a lake, the jump refused; units must know water before they act."""
    try: r = L.body.reading("water")
    except Exception: return None, None
    if not r.known or not isinstance(r.value, dict): return None, None
    return bool(r.value.get("under")), r.value.get("bubbles")


def wet_now(L):
    """(wet, depth) by the minimap beside my icon (water.in_water through readers.py, "wet"): True = water at my waist or higher
    beside me, False = not water at my body's height there, None = unknown (reader not proven, no minimap, both sides hidden).
    A different fact from the breath meter (head under): never ORed with it. None is never dry and never wet."""
    try: r = L.body.reading("wet")
    except Exception: return None, None
    if not r.known or not isinstance(r.value, dict): return None, None
    v = r.value.get("wet"); return (v if v is True or v is False else None), r.value.get("depth")


# 22 Dec (film claude_65, 4 walks into the desert lake; two STARTED in it unknown to me: god mode hides the breath meter). The
# minimap's "wet" is weighed by agreement: WET_AGREE reads running (False resets, None keeps the count: unknown is no evidence).
# WET_AGREE, measured 22 Dec offline (in_water on every film frame read at 3 a second): 68 min of dry film (claude_65 before the lake,
# claude_56, claude_59 outside its lake) gave 0 True reads in 6,396, so no single flicker was seen there; in the water (claude_65,
# 63) the True runs were 2 to 31 reads long, and the held-out lake (claude_63, 720p) flickered True/False/True at 7.5 reads a second.
# 2 is chosen by construction, not by a seen flicker: one false read can never stop a walk, and the stop still comes on the 2nd tick.
# A lasting false True (standing on a platform over water, water_cases claude_61@1846) is NOT helped by agreement: it stops a walk.
WET_AGREE = 2
UNDER_AGREE, UNDER_SURE = 2, 3      # the breath meter: reads running, or bubbles in one read, before "under water" is taken (23 Dec)


def water_q(u, L, now):
    """Both water witnesses for this tick, once per tick per hold (Explore calls Go.want inside its own tick): a dict with under,
    bub (breath meter), wet, depth (minimap) and agreed (wet True WET_AGREE reads running)."""
    q = getattr(u, "_wq", None)
    if q is not None and q[0] == now: return q[1]
    under, bub = water_now(L); wet, depth = wet_now(L)
    u.wet_run = (getattr(u, "wet_run", 0) + 1) if wet is True else (0 if wet is False else getattr(u, "wet_run", 0))
    # 23 Dec (live, film claude_78 at 328.9 s): one tick read "under water, 1 bubble" while I jumped in front of the blue-green
    # forest background, and the walk ended "walked into water" on dry grass, 9 times in 14 s. The breath meter is weighed like
    # the minimap: UNDER_AGREE reads running, or a row of UNDER_SURE bubbles in one read (the meter comes up full and drains).
    u.under_run = (getattr(u, "under_run", 0) + 1) if under is True else (0 if under is False else getattr(u, "under_run", 0))
    under = under if (under is not True or u.under_run >= UNDER_AGREE or (bub or 0) >= UNDER_SURE) else False
    q = dict(under=under, bub=bub, wet=wet, depth=depth, agreed=u.wet_run >= WET_AGREE); u._wq = (now, q); return q


# 22 Dec evening (rehearsal fault 2): in water every line of mine was refused or crashed, and each refusal named a different way.
# While wet there is ONE way out, named the same by every refusal (here, preflight.py, the loop): a swim back to ground I know.
WAY_OUT = "go way=<the bank I came from> swim=out"


def wet_gate(u, q, what, swim=None):
    """A movement hold does not START while I stand in water (the minimap): True while its start is held (one read said wet: wait
    a tick, no key, for a second read) or refused (two running: it ends, budget 0, the reason in u.refused). swim= (the caller knows
    I am in water and orders the way out) lets it start. Once a start read is not wet (dry or unknown) the gate is passed."""
    if getattr(u, "refused", None): u.budget = 0.0; return True
    if getattr(u, "gate_done", False) or swim: return False
    if q["wet"] is True:
        if q["agreed"]:
            u.refused = (f"in water: {q['depth'] or 'waist'} deep by the minimap ({WET_AGREE} reads running) at the start: {what} not "
                         f"started, no key pressed. Not ground: the way out is {WAY_OUT}")
            u.budget = 0.0
        return True
    u.gate_done = True; return False


def wet_say(u):
    """How the water of this episode was felt, for the outcome."""
    if getattr(u, "wet_by", None) == "minimap": return f"{getattr(u, 'wet_depth', None) or 'waist'} deep by the minimap"
    return f"{getattr(u, 'wet_bub', None)} bubbles then"


def not_while_wet(L, ok, saw):
    """A movement hold never says done, or standing, while the minimap says I stand in water (one read is enough to refuse it)."""
    w, d = wet_now(L)
    if w is not True: return ok, saw
    d = d or "waist"
    saw = saw.replace("(standing)", f"(IN WATER, {d} deep)").replace(", standing", f", IN WATER ({d} deep by the minimap)")
    if ok or "IN WATER" not in saw: saw = (f"NOT done: IN WATER ({d} deep by the minimap); " if ok else f"IN WATER ({d} deep by the minimap); ") + saw
    return False, saw


def scene_side(L, within=8):
    s = scene_now(L)
    if s is None: return None
    import scene; return scene.nearest_side(s, within)


# ---- melee at the weapon's reach (22 Dec night, after the ocean quiz: 19 hits, 14 standing, my swing faced the attacker in 5;
# core/runs/ocean/hits_table.md and melee_spec_data.md). What a weapon reaches and how a creature moves are KNOWLEDGE in stores
# (knowledge/weapons.json, knowledge/creatures/melee.json, each number with its source); no weapon or creature is named here.
CRAWL_V = 4.0                        # tiles/s (groundline.CRAWL): a speed that stops inside the near view's 9 columns
KNOW = os.path.join(os.path.dirname(HERE), "knowledge")


def _store(rel):
    S = _store.__dict__.setdefault("c", {})
    if rel not in S:
        import json
        try: S[rel] = json.load(open(os.path.join(KNOW, rel), encoding="utf-8"))
        except Exception: S[rel] = {}
    return S[rel]


def _facts(store, key):
    """{field: value} of `key` in a knowledge store over the store's _default -> (facts, listed: bool)."""
    val = lambda d: {k: (v.get("value") if isinstance(v, dict) else v) for k, v in (d or {}).items()}
    E = store.get(key) if key and not str(key).startswith("_") else None
    out = val(store.get("_default")); out.update(val(E) if isinstance(E, dict) else {})
    return out, isinstance(E, dict)


def weapon_name(L, item):
    """The bar's name of the slot the hand's word names (the caller's 'sword' -> the name the bar shows), by the names reading."""
    try:
        s = L.body.slot_for(item)
        if s is None: return None
        bar = getattr(L.body, "bar", None)
        if callable(bar): bar = bar()
        if not bar:
            r = L.body.reading("names"); bar = r.value if getattr(r, "known", False) and isinstance(r.value, dict) else {}
        return bar.get(str(s)) or bar.get(s)
    except Exception: return None


def weapon_facts(L, item):
    """-> (facts, name, how): band [lo, hi] tiles, swing_s, contact (knowledge/weapons.json by the bar's name). An unlisted or
    unread name gets the store's _default, which errs safe (keep the harm just outside contact, a long use), said in `how`."""
    n = weapon_name(L, item); f, listed = _facts(_store("weapons.json"), n)
    how = (f"{n}: band {f.get('band')} tiles, one use {f.get('swing_s')} s (knowledge/weapons.json)" if listed else
           f"'{n or item}' not in knowledge/weapons.json: the default rule, band {f.get('band')} tiles, one use {f.get('swing_s')} s (errs safe)")
    return f, n, how


def creature_facts(name): return _facts(_store(os.path.join("creatures", "melee.json")), name)


def _harm_entry(e):
    sd = None
    if isinstance(e, dict):
        dx, sd = e.get("east"), e.get("side")
        if dx is None and e.get("tiles") is not None: dx = float(e["tiles"]) * (1 if sd == "east" else -1)
        up, name, fly = float(e.get("up") or 0.0), e.get("name"), e.get("flying")
    else: dx, up, name, fly = e[0], float(e[1]) if len(e) > 1 else 0.0, None, None
    dx = float("nan") if dx is None else float(dx)            # a side with no distance: faced, but no band and no walk pause (nan compares False)
    if fly is None:
        cf, listed = creature_facts(name)
        fly = cf.get("flying") if listed else None
    if fly is None: fly = up >= Guard.FLY_UP
    side = sd if sd in OPP and (dx != dx or dx == 0) else ("east" if dx >= 0 else "west")
    return dict(side=side, dx=dx, dist=abs(dx), up=up, flying=bool(fly), name=name, known=True)


def harm_now(L):
    """The nearest harm by the reading "enemy" (readers.py; today enemy.py's entries {side, tiles, up, east, moving}, nearest first,
    or [east, up] tiles; an entry may also carry name and flying). -> None: the reading is unknown; {}: known, nothing near; else
    dict(side, dx (tiles east, signed), dist (|dx|: the blade reaches sideways), up, flying, name, known, sides) where sides holds
    the nearest entry on each side. flying: the entry's own word, else the creature store's by its name, else up >= Guard.FLY_UP."""
    try: r = L.body.reading("enemy")
    except Exception: return None
    if not getattr(r, "known", False): return None
    if not r.value: return {}
    E = [_harm_entry(e) for e in r.value]
    sides = {}
    for e in E:
        if e["side"] not in sides or e["dist"] < sides[e["side"]]["dist"]: sides[e["side"]] = e
    h = dict(min(E, key=lambda e: math.hypot(e["dx"], e["up"]) if e["dx"] == e["dx"] else 1e9)); h["sides"] = sides
    return h


HURT_S = .8                          # s a bar's place is believed: two readings of the marks reader (kills.LoopKills.EVERY) and the time each takes


def hurt_now(L):
    """The nearest creature I have hurt, as harm_now gives a harm: the game itself draws a life bar under it (marks.py's creature_at, kept on the
    loop by kills.LoopKills), the place moved by what I walked since. Seen in two readings running (one alone is often no bar: 154 lost for 32
    kills on film). {} when there is none. A creature I have not hurt has no bar: it is not located here."""
    # Known gaps (the review of 24 Dec): a hurt flyer is taken for a walker (flying=False); known=True also in the dark, so no torch first.
    if not getattr(L, "hurt", None): return {}
    t, x, bars, before = L.hurt
    if L.clock() - t > HURT_S: return {}
    E = [dict(_harm_entry(dict(east=b["dx"] - (L.body.x() - x) / TILE, up=b["dy"], flying=False)), bar=(b["id"], b.get("fill") or 0.0)) for b in bars if b["id"] in before]
    return dict(min(E, key=lambda e: e["dist"]), hurt=True, sides={}) if E else {}


def side_dark(L, side):
    """-> (True | False | None, how): the harm's side too dark to read. The body's luminance on that side when it has the reader
    (body.light_side(side): mean 0-255 of the tiles there; another agent's, 22 Dec night) under Guard.DARK_SIDE; else at night (the
    reading) the bright share round me under LIT. Day by the reading: False. Unknown: None (no light first on no evidence)."""
    try: n = L.body.reading("night"); night = n.value if n.known else None
    except Exception: night = None
    if night is False: return False, "day"
    f = getattr(L.body, "light_side", None)
    if f and side in OPP:
        try:
            v = f(side)
            if v is not None: return v < Guard.DARK_SIDE, f"{side} side luminance {v:.1f} (dark under {Guard.DARK_SIDE:g})"
        except Exception: pass
    if night:
        try: b = L.body.light()[1]
        except Exception: return None, "night, brightness unread"
        return b < LIT, f"night, bright share round me {b:.0%} (dark under {LIT:.0%})"
    return None, "night unknown"


def quiet_yield(st, L, w, quiet, why=""):
    """Any stance that guards (22 Dec night, rehearse ocean seed 202: a hit at 57.4 s raised `stance guard`, the harm was gone, and at
    90.3 s the tunnel the sheet set ended "'pick' never came to hand ... never got the hand (held by guard)"). The loop gives a channel
    to the highest priority that claims it, every tick, for as long as it is held; a guard is held for the run. So: while `quiet` (no
    harm near by my readings, no hit for a while) the stance does not claim a channel the running task names: the task has it. The
    stance retakes it the tick harm returns (a hit, the reading near). -> the claims to make. Said once each way: 'stance yields' with
    the channels and the task, 'stance retakes' with why."""
    k = getattr(L, "task", None); T = getattr(L, "T", {}).get(k["name"]) if k else None
    need = tuple(c for c in (getattr(T, "channels", ()) or ()) if c in w) if T is not None else ()
    was = getattr(st, "yielded", None); e = getattr(L, "_emit", None)
    if getattr(T, "shares_hand", False): e = None                           # a torch shown for .7 s every 3 s: not said each time
    if quiet and need:
        if was != (T.name, need):
            st.yielded = (T.name, need)
            if e: e("stance yields", unit=st.name, seen=f"{', '.join(need)} to {T.name}", why=why or "no harm near")
        return {c: v for c, v in w.items() if c not in need}
    if was:
        st.yielded = None
        if e: e("stance retakes", unit=st.name, seen=", ".join(was[1]), why=("harm returned: " + why) if not quiet else f"{was[0]} no longer runs")
    return w


class Guard(Stance):
    name, channels, priority, guards, needs, parts = "guard", ("hand", "pointer", "legs"), 1, True, ("names",), ("select",)
    defends = True                   # its commands are defence: the dark guard never refuses them (gamepad.Defence; preflight reads this)
    holds = ("the named weapon in hand, use held, FACING the harm (or the side named / of the last hit); the nearest harm kept inside the "
             "weapon's band (knowledge/weapons.json) by taps toward and away; after a hit, away first; in the dark, light first (a torch "
             "by Smart Select), then the fight; a harm ahead of a walk within the band pauses the walk, the legs given back when it is gone; "
             "one behind a walk that the creature store says is slower than my run is left behind; a flyer: faced only")
    weak = ("'in hand' is the lit slot against the bar's names, kept from one telling for the run (the player may move things); "
            "sure=True is the caller's word, not checked: wrong, and I swing at a wall while the thing is behind me; "
            "the side of the last hit is read from the land's slide, which my own walking also makes; "
            "my FACING is not seen: it is inferred from the keys sent (a move key held across a use's end turns me: frames of 3 turns, "
            "a spear and the Starfury, not yet the Wooden Sword); the swing's phase (when a short tap does not turn me) is my count "
            "from use going down, not seen; the band needs the enemy reading's distance (it held in 3 of 19 hits of the quiz); "
            "the torch's light is judged by brightness only; a flyer gets no band (the data: one fight, n 1); "
            "the creature store has two names, every other is 'speed unknown' and never left behind")
    GRACE = 1.0                      # seconds the hand may take to bring the weapon out (the key loop is one step per tick)
    TICK = .1                        # s: the loop's tick (validated live 0.10 s, sim.DT): no key can be shorter
    # The turn (22 Dec night, frames of player_10 1806.1-1806.7 s, player_12 856.7 and 858.4 s; scratch sheets t1806*.jpg, t856.jpg,
    # t858.jpg): use held throughout, the pointer and the move key to the new side together; the running use finished on its OLD side
    # and the NEXT use faced the new side, 0.40 s after the move key went down, with no release of use. Weapons there: a spear and
    # the Starfury (on a mount); a sword's side is the body's facing (21 Dec live: the pointer alone did not turn it). So: no release;
    # the move key is HELD toward the new side for one use + TURN_EXTRA (0.333 + .07 = the .40 s seen), pointer that way too.
    TURN_EXTRA = .07
    TAP_S = .1                       # s: a tap toward the harm (the player's median .13 s, n 18, F1; one loop tick is the nearest)
    GAP_S = .2                       # s between taps (the player's median gap .20 s, F1)
    AWAY_S = .1                      # s: the tap away after a hit (the player: .16 s at +.1 s, F1 1588.7); one tick, ended inside a use
    PHASE_MARGIN = .1                # s: my count of a use's start is from the key sent, and the game may start it a tick later (the lane:
                                     # 1 tick off after the hand came back from the torch): a short tap keeps a tick clear of a use's ends
    AHEAD = 4.0                      # tiles past the band's far edge: a harm ahead of a walk this near pauses the walk: my coast from a run
                                     # (3 tiles, memory body-step-table; the live odometer's scale, checked on film within 3 %) + one tick at
                                     # 11 t/s; once paused, held while it is ahead within LEAVE
    LEAVE = 8.0                      # tiles: farther than this the harm is "knocked far" (the player left when dead or knocked far; the
                                     # Wooden Sword's one throw was 4.8 tiles in F1 at the wrong film scale = 6.3 at 10.67 px a tile):
                                     # not chosen from more data
    SWITCH = 1.0                     # tiles: the harm on the other side must be this much nearer before I turn to it (one turn ~ .4 s)
    LEAVE_S = 1.0                    # s the harm stays gone (none near, or beyond LEAVE) before the legs go back
    QUIET_S = 3.0                    # s with no hit and no harm read near: the bout is over (the reading unknown is not 'near')
    FLY_UP = 2.5                     # tiles above me: a harm this high is a flyer when neither the reading nor the store says (a walker is
                                     # about 2.5 tall, its centre near mine: zombie_calib body_height 2.4-2.6)
    DARK_SIDE = 5.0                  # 0-255 mean luminance on the harm's side under which it is too dark to read (a PARAMETER until the
                                     # enemy agent gives its threshold): the player's night fights 9.1-35.4 there, mine 0.1-0.9 (melee_spec_data 9)
    LIGHT_MAX, LIGHT_AGAIN = 2, 4.0  # torches a bout at most, and s between two (the player: 0-2 torches in the 30 s before a fight)
    LIGHT_SEE = 2.0                  # s after the light: the harm still unknown -> "harm unknown" (the sheet's to choose)
    OUT_N, OUT_S = 3, 6.0            # hits taken while FACING their side, this many in this many s -> "outmatched" (30 a minute: 4x
                                     # the player's pooled 7.5 a minute in their fights; my quiz: 5 in 3.6 s)
    LEND_STEP = 2.0                  # s added at a time to a walk's budget (and its stall clock) while the guard has its legs
    SHORE = 4                        # tiles: water or a hole this near on the side I step to: I stand and swing (the coast is 3: travel.json)
    CHASE_S = 6.0                    # s of going after one I hurt with no hit landed: then no more, until I land one or its bar is gone for LEAVE_S
    TURN_GAP = 3.0                   # s after a turn by a hit (harm unread) in which further hits do not turn me again (one bout)

    def __init__(self):
        self.chase_t = self.chase_seen = -9.0; self.chase_b = (None, 0.0); self.off = None; self.said = False; self.face = self.mv = self.use_t0 = self._pt = None; self.mv_s = self.v = 0.0
        self.bout = False; self.far_t = None; self.hit_t = -9.0; self.hits = []; self.state = None; self.lending = None
        self.tap_till = -9.0; self.tap_end = -9.0; self.tap_way = None; self.away_due = False; self.light_n = 0; self.light_t = None
        self.seq = None; self.torches = 0; self.told = set(); self.w_said = False; self.turn_side = None

    # -- what the stance says: a state on change ("guard" events), a named outcome once a bout (its own event, for the sheet)
    def _state(self, L, state, why=""):
        if state == self.state: return
        self.state = state; e = getattr(L, "_emit", None)
        if e: e("guard", unit=self.name, seen=state, why=why)

    def _tell(self, L, event, why):
        if event in self.told: return
        self.told.add(event); e = getattr(L, "_emit", None)
        if e: e(event, unit=self.name, why=why)
        has = getattr(L, "_has", None)
        if has and has(event): L._apply(event)                   # a line or an order for it acts; else it is only told (not frozen for)

    def _track(self, L, now, turn_s):
        """My facing and the use's start, from the keys sent last tick (body.last_cmd: what the loop applied). A move key held while no
        use runs turns me at once (a walk); with use held only one held for turn_s (across a use's end) does (the frames above)."""
        c = getattr(L.body, "last_cmd", None) or {}
        lg, hd = c.get("legs") or {}, c.get("hand") or {}
        m = {"right": "east", "left": "west"}.get(lg.get("move"), lg.get("move"))
        use = bool(hd.get("use")) and not hd.get("look")
        dt = (now - self._pt) if self._pt is not None else 0.0; self._pt = now; x = L.body.x()
        if dt: self.v = abs(x - self._px) / TILE / dt                             # tiles/s
        self._px = x
        if use and self.use_t0 is None: self.use_t0 = now - dt
        if not use: self.use_t0 = None
        if m in OPP:
            if self.mv != m: self.mv, self.mv_s = m, 0.0
            self.mv_s += dt
            if dt and (not use or self.mv_s >= turn_s - 1e-6): self.face = m
        else: self.mv, self.mv_s = None, 0.0

    def _phase_ok(self, now, swing, tap):
        """A short tap now ends inside the running use (so it moves me without turning me)."""
        if self.use_t0 is None: return True
        ph = (now - self.use_t0) % swing
        return ph >= self.PHASE_MARGIN and swing - ph >= tap + self.PHASE_MARGIN     # not at a use's start (a key then turns me) nor across its end

    def _lend(self, L, now, T, k, why):
        if self.lending is None or self.lending[1] is not T:
            self.lending = (now, T, 0.0); self._state(L, "walk paused", f"{T.name} {getattr(T, 'way', '')}: {why}; the legs are the guard's until the harm is gone")
        t0, _, added = self.lending
        if now - t0 + self.LEND_STEP > added:                     # the task's own deadline and its stall clock (loop._stalled) do not count the lend
            T.budget = float(getattr(T, "budget", 0.0)) + self.LEND_STEP; added += self.LEND_STEP
            T.budget_why = f"the legs lent to the guard ({why}): {self.LEND_STEP:g} s more"
            if isinstance(k, dict) and "best_t" in k: k["best_t"] += self.LEND_STEP
            self.lending = (t0, T, added)

    def _lend_end(self, L, now, why):
        if self.lending is None: return
        t0, T, _ = self.lending; self.lending = None
        self._state(L, "legs back", f"to {T.name} after {now - t0:.1f} s: {why}")

    def want(self, L, now, item="sword", side=None, sure=False):
        W, wname, whow = weapon_facts(L, item)
        lo, hi = (W.get("band") or (1.5, 2.0))[:2]; swing = float(W.get("swing_s") or .5); turn_s = swing + self.TURN_EXTRA
        if self.w_said != (wname or item): self.w_said = wname or item; self._state(L, "weapon", whow)       # said aloud: known or the default
        self._track(L, now, turn_s)
        named = side not in (None, "auto", "ahead")
        if side in (None, "auto"):                                   # auto (the default): the nearest enemy, when the reading is known
            side = enemy_side(L) or scene_side(L)                  # else the nearest thing the last lit look showed within 8 tiles
        # 20 Dec, films claude_18 and claude_23 (deaths 76, 78), the frame before each of 14 hits: 11 times the thing was AHEAD of
        # me, in touch, while I held the move key into it and pointed the sword behind (walkers behind are slower than I am). With no
        # reading, the guard of a body on the move points the way it goes: side="ahead", and the default when a task has a way.
        k = getattr(L, "task", None); T = getattr(L, "T", {}).get(k["name"]) if k else None
        way = getattr(T, "way", None) if T is not None else None
        if side in (None, "ahead"): side = way if way in OPP else (None if side == "ahead" else side)
        side = side or last_hit_side(L) or getattr(self, "side", None) or "east"
        # 20 Dec, death 78: told "west", hit 5 times in 7 s from the other side. With the harm unread a hit while I guard one side
        # turns the guard round (on_hit), unless the caller is sure (a wall at my back: 21 Dec, death 82, the lean-to).
        if getattr(self, "turned", False) and enemy_side(L) is None and not sure: side = OPP[side]
        # 23 Dec night (the slime hunt): the enemy reading is unknown live, and what I had struck rested behind me out of reach. The bar over it is
        # the game's own word. Only a walk that asked (chase=1) or a standing guard is turned by it (a journey between two zombies died of it: review of 24 Dec); a chase that lands no hit for CHASE_S is given up.
        h = harm_now(L)
        if not h and getattr(T, "chase", T is None): h = hurt_now(L) or h
        if (h or {}).get("hurt"):
            i, fill = h["bar"]; j, was = self.chase_b
            if now - self.chase_seen >= self.LEAVE_S or i == j and fill < was - .05: self.chase_t = now      # gone a while, or its bar fell: my hit
            self.chase_seen, self.chase_b = now, h["bar"]
            if now - self.chase_t > self.CHASE_S: h = {}
        # the bout: a harm read near, or a hit within QUIET_S. It ends when the harm is gone (none near / beyond LEAVE) for LEAVE_S.
        near = bool(h) and h["dist"] <= self.LEAVE
        # raised (set or set again: the sheet's line, an order) is the mind's word that harm is about: a bout for QUIET_S as a hit is
        held = (getattr(L, "held", {}) or {}).get(self.name) or {}
        if near or now - self.hit_t < self.QUIET_S or now - held.get("since", -9.0) < self.QUIET_S:
            if not self.bout: self.bout, self.torches, self.light_t, self.hits = True, 0, None, []; self.told -= {"outmatched", "harm unknown", "no torch"}
            self.far_t = None
        elif self.bout:
            self.far_t = now if self.far_t is None else self.far_t
            if now - self.far_t >= self.LEAVE_S - 1e-6:
                self.bout = False
                gone = "dead or out of the reading" if h == {} else (f"{h['dist']:.1f} tiles, beyond {self.LEAVE:g}" if h else "unread, and no hit")
                self._lend_end(L, now, f"the harm gone ({gone}) for {self.LEAVE_S:g} s"); self._state(L, "harm gone", gone)
        # who has the legs. Standing (no task with a way, or one above me): mine. Under a walk below me (go: priority 0) only for a
        # fight: a harm AHEAD within the band (+AHEAD) pauses the walk (I would run into it: deaths 76, 78); one BEHIND that the
        # creature store says is slower than my run is left behind (the player runs on; travel.json run_speed); one behind of unknown
        # speed is fought only once it is within the band. Explore, hold, heal, place are above me: they keep the legs anyway.
        walk = way in OPP and T is not None and getattr(T, "priority", 0) < self.priority and getattr(T, "name", "") != "ride"
        fight, why = not walk, ""
        if walk and h and not h["flying"] and (h["dist"] <= hi + self.AHEAD or h.get("hurt") or (self.lending is not None and h["side"] == way and near)):
            if h.get("hurt"): fight, why = near, f"what I hurt {h['dist']:.1f} tiles {h['side']}"
            elif h["side"] == way: fight, why = True, f"harm AHEAD {h['dist']:.1f} tiles, inside the band {lo:g}-{hi:g} (+{self.AHEAD:g})"
            else:
                v = creature_facts(h.get("name"))[0].get("speed"); run = travel("run_speed", 11.36)
                if v is not None and float(v) < run: self._state(L, "left behind", f"{h.get('name')} {h['dist']:.1f} tiles behind, {float(v):g} t/s against my run {run:g} t/s (knowledge): the walk goes on")
                elif h["dist"] <= hi: fight, why = True, f"harm BEHIND {h['dist']:.1f} tiles of unknown speed ({h.get('name') or 'unnamed'}), inside the band"
        # a harm on me (under half a tile across) has no side worth a turn: the side I had is kept (both_sides lane: turns flapped)
        if fight and h and not named and not (h["dist"] < .5 and getattr(self, "side", None) in OPP): side = h["side"]
        # one on each side (the both_sides lane: a turn each time the other came a little nearer, .4 s each, and hits from behind): the
        # side I face is kept while a harm there is within LEAVE and the other is not nearer by SWITCH tiles; the band is kept on it
        prev = getattr(self, "side", None); other = (h or {}).get("sides", {}).get(prev) if h and prev in OPP else None
        if fight and h and not named and prev in OPP and side != prev and other and other["dist"] <= self.LEAVE and other["dist"] <= h["dist"] + self.SWITCH:
            side, h = prev, dict(other, sides=h["sides"])
        if h: self.read_t = now
        self.side = side
        if walk and fight and self.bout: self._lend(L, now, T, k, why)
        elif walk and fight: fight = False                           # no bout (nothing near, no hit): the walk keeps its legs
        elif self.lending is not None: self._lend_end(L, now, why or "no fight for the guard here")
        hand = {"item": item, "use": True}; ptr = {"toward": side, "far": False}; legs = None
        # LIGHT FIRST (the player in every night fight: a torch placed beside the zombies (F2), a torch held, flares; I fought 10-40x
        # darker): in a bout, dark by side_dark and the harm unread or its side dark. The hand: Smart Select (the look) brings the torch
        # out (tick 1, pointer toward the harm's side, near), use pressed while it is held places it (ticks 2-3; the dark guard lets
        # that click through: bodies.apply, gamepad), then the look key comes up and the hand is the weapon's slot again. Cost: 3 ticks
        # (.3 s) with no swing, and up to bodies.SETTLE_SEL (.6 s) before the slot reads lit and the weapon swings: about .4-.9 s.
        dark, dhow = side_dark(L, side)
        if self.seq is None and self.bout and dark and (not h or not h.get("known")) and self.torches < self.LIGHT_MAX \
                and (self.light_t is None or now - self.light_t >= self.LIGHT_AGAIN):
            sf = getattr(L.body, "slot_for", None)
            if sf is not None and sf("torch") is None: self._tell(L, "no torch", f"dark ({dhow}) and the harm unread, but no torch on the bar: fighting blind")
            else: self.seq = 0; self._state(L, "light first", f"{dhow}; the harm {'unread' if not h else 'on a dark side'}: a torch toward {side}, then the weapon")
        if self.seq is not None:
            self.seq += 1
            hand = {"look": True, "use": self.seq >= 2}
            if self.seq >= 3: self.seq = None; self.torches += 1; self.light_t = now
        if self.bout and self.light_t is not None and not h and now - self.light_t >= self.LIGHT_SEE and getattr(self, "read_t", -9.0) < self.light_t:
            self._tell(L, "harm unknown", f"{now - self.light_t:.1f} s after the light ({self.torches} torch(es)) the enemy reading still places nothing")
        # FACE: the harm's side (or the named / last hit's), use kept held (below). Under a walk that keeps its legs the walk's key
        # faces me its way; nothing to do.
        if fight and self.face != side:
            # the move key toward the new side ACROSS the running use's end (the frames: the next use faces the key's side), use kept
            # held; only the tick before the end and the one after it, not the whole .40 s the player held (that walks 2.6 tiles in:
            # the step table). No use running (the first swing of a hold): one tick of the key with use up turns me at once.
            if self.turn_side != side: self.turn_side, self.turn_till = side, None; self._state(L, f"facing {side}", f"turning: the move key across the end of the running use, use held")
            if self.use_t0 is None: hand = dict(hand, use=False); legs = {"move": side, "jump": False}
            else:
                left = swing - (now - self.use_t0) % swing
                if self.turn_till is None and left <= self.TICK + self.PHASE_MARGIN: self.turn_till = now + left + self.TICK + self.PHASE_MARGIN
                if self.turn_till is not None and now < self.turn_till - 1e-6: legs = {"move": side, "jump": False}
                elif self.turn_till is not None: self.turn_till = None; self.face = side           # held across the end (+- a tick): turned
        elif fight and h and h["flying"]:
            # a flyer (the player, Y1 n 1: stood, use held, the pointer on the eye): faced, pointer up toward it when high; no band
            if h["up"] >= self.FLY_UP: ptr = {"toward": "up_" + side, "far": False}
            self._state(L, "flyer", f"{h.get('name') or 'a flyer'} {h['dist']:.1f} tiles {side}, {h['up']:+.1f} up: faced only (no band: one fight of data)")
        elif fight:
            if self.turn_side == side: self._state(L, f"facing {side}", "turned (by the keys sent)")
            self.turn_side = self.turn_till = None
            if now < self.tap_till: legs = {"move": self.tap_way, "jump": False}
            elif self.away_due and self._phase_ok(now, swing, self.AWAY_S):
                self.away_due = False; legs = self._tap(now, OPP[side], self.AWAY_S); self._state(L, "away after a hit", f"a tap {OPP[side]} {self.AWAY_S:g} s inside the use")
            elif h and not h["flying"] and h["dist"] <= self.LEAVE and now - self.tap_end >= self.GAP_S:
                # within LEAVE only: a standing guard does not walk to a harm far off. "Too far" past the middle of the hits' upper half
                # (Wooden Sword: 3.4 + .5 = 3.9): the player's hits at 2.5-4.4 came from taps that kept it nearer than the edge
                d = h["dist"]; med = float(W.get("hit_median") or (lo + hi) / 2); far = med + .5 * (hi - med)
                if d > far: legs = {"move": side, "jump": False} if h.get("hurt") else self._tap(now, side, self.TAP_S); self._state(L, "too far", f"{d:.1f} tiles > {far:.2f}: taps {side}")
                elif d < lo:
                    if self._phase_ok(now, swing, self.TAP_S): legs = self._tap(now, OPP[side], self.TAP_S)
                    self._state(L, "too near", f"{d:.1f} tiles < {lo:g}: taps {OPP[side]} inside the use")
                else: self._state(L, "in band", f"{d:.1f} tiles in {lo:g}-{hi:g}: standing, swinging")
        w = {"hand": dict(hand, **{"for": "defence", "why": f"the guard's swing with '{item}'"}) if not hand.get("look") else hand, "pointer": ptr}
        if legs is not None and (h or {}).get("hurt") and legs["move"] in OPP:      # my own steps after one I hurt stop at water and holes, as a walk's do; at a run, sooner
            import view
            d = no_ground(L, legs["move"])
            if d is not None and d <= max(self.SHORE, view.FIRST + Go.STOP * self.v): legs = None
        if legs is not None and (fight or not walk): w["legs"] = dict(legs, **{"for": "defence", "why": "the guard faces what is on me, or steps out of its touch"})
        quiet = not self.bout and self.seq is None
        return quiet_yield(self, L, w, quiet, why=(f"no harm read within {self.LEAVE:g} tiles, no hit for {self.QUIET_S:g} s" if quiet else
                                                   (f"a hit {now - self.hit_t:.1f} s ago" if now - self.hit_t < self.QUIET_S else "the enemy reading near")))

    def _tap(self, now, way, s):
        self.tap_way, self.tap_till, self.tap_end = way, now + s - 1e-6, now + s
        return {"move": way, "jump": False}

    def on_hit(self, L, now):
        self.hit_t = now; self.away_due = True
        k = getattr(L, "task", None); way = getattr(getattr(L, "T", {}).get(k["name"]), "way", None) if k else None
        # standing with the harm unread: the thing may be behind me, so a hit turns me round, once a bout (TURN_GAP); on the move it
        # is ahead (film claude_32, 3 hits of 3), no turn (21 Dec, claude_53: turning on each of one zombie's hits cost .3 s each).
        if way not in OPP and now - getattr(self, "turn_at", -1e9) >= self.TURN_GAP:
            self.turned = not getattr(self, "turned", False); self.turn_at = now
        # outmatched: hits keep coming while I FACE their side (the reading's side, else the throw): the weapon does not hold this off
        h = harm_now(L); hs = (h or {}).get("side")
        if hs is None:
            try: th = L.body.knock(now); hs = OPP.get(th)
            except Exception: hs = None
        if hs is not None and self.side == hs and self.turn_side is None:
            # I am not seen facing: a hit from the side I believe I face may be a wrong belief (a tap that crossed a use's end): the
            # belief is dropped, the next ticks turn me again toward it (one use at most). Counted for "outmatched" all the same.
            self.face = None
            self.hits = [t for t in self.hits if now - t <= self.OUT_S] + [now]
            if len(self.hits) >= self.OUT_N:
                self._tell(L, "outmatched", f"{len(self.hits)} hits in {now - self.hits[0]:.1f} s while facing {hs} with use held: the weapon does not hold this off")

    def broken(self, L, now, item="sword", side=None, sure=False):
        mine = (L.body.last_cmd.get("hand") or {}).get("item") == item          # the hand was mine last tick (not lent to the pulse)
        ok = L.body.lit_is(item)
        if not mine or ok is not False: self.off = None; self.said = False; return None
        self.off = self.off if self.off is not None else now
        if now - self.off >= self.GRACE and not self.said:
            self.said = True
            why = next((r["why"] for r in reversed(L.body.refusals) if r["channel"] == "hand"), "")
            return f"'{item}' not in hand {now - self.off:.1f} s after asking" + (f" ({why})" if why else "")
        return None


class LightPulse(Stance):
    name, channels, priority, needs = "light_pulse", ("hand",), 2, ()
    every, lasts = 3.0, .7             # 20 Dec live (claude_21, 22): under a held sword swing taps of .3-.4 s lit 4 of 6, of .7 s 10 of 11
    # 20 Dec, 20 Shift taps on films claude_14..18: the ground round me shows lit .1-.45 s after the key goes down, and stays lit
    # about .15 s after it comes up; a tick's picture is ~.1 s older than its keys. Judged on the pictures inside the look only, it
    # read "0% during" on looks the film shows lit. So pictures up to SETTLE s after the look count too (every > lasts + SETTLE).
    SETTLE = .3
    holds = "during each look the bright share round me is higher than just before (or it is day, or already lit)"
    # A passing look renews the dark allowance (body.allow_dark) for min(every + lasts, 5) s: sword and legs may act in the dark
    # because the look showed the ground. A look that showed nothing gives none: they stay blocked and the stance is broken.
    weak = ("brightness only: a torch already in hand, a lit cave or text beside me leave nothing to add, and a pulse then reads "
            "as broken; by day it is not judged at all")

    def __init__(self): self.k = None

    def want(self, L, now, every=3.0, lasts=.7): return {"hand": {"look": True}}

    def keep(self, L, now):
        """The brightest picture of this look so far: a reference to the tick's picture (no copy), with its time and my place."""
        v = L.body.light()[1]
        if self.best is None or v > self.best: self.pic = (getattr(L.body, "a", None), now, L.body.x())
        self.best = max(self.best or 0.0, v)

    def broken(self, L, now, every=3.0, lasts=.7):
        self.every = float(every)                                   # the loop reads these for the phase (set before its first use)
        self.lasts = min(1.0, float(lasts) * 2, self.every - self.SETTLE - .1) if getattr(self, "again", False) else float(lasts)
        h = L.held.get(self.name)
        if not h: return None
        k, ph = divmod(now - h["since"], self.every)
        if ph < self.lasts:
            if self.k != k: self.k, self.before, self.best, self.judged, self.pic = k, L.body.light()[1], None, False, None   # before the key goes down
            else: self.keep(L, now)
            return None
        if self.k is None or self.judged: return None
        n = L.body.reading("night")
        day, lit = n.known and not n.value, self.before >= LIT
        shown = self.best is not None and self.best > self.before + .01
        if not (day or lit or shown) and self.best is not None and ph < self.lasts + self.SETTLE:
            self.keep(L, now); return None                              # the game's light comes late: keep looking, judge after
        self.judged = True
        # the brightest picture of the look goes to the short memory (core/scene.py) and runs/last_lit.jpg: what the look showed
        # is kept for scene.KEEP s, not only the one number that judged it
        rem = getattr(L.body, "remember", None)
        if rem and getattr(self, "pic", None) and self.pic[0] is not None: rem(*self.pic)
        allow = getattr(L.body, "allow_dark", None)
        if not day and not lit:
            why = None
            if self.best is None: why = f"no picture inside the look ({self.lasts:.2f} s): make it last longer than a tick"
            elif self.best <= self.before + .01:
                why = f"bright share round me {self.before:.0%} before the look, at most {self.best:.0%} during it and {self.SETTLE:.1f} s after: it showed nothing more"
            if why:
                # 20 Dec, film claude_21: 2 of 6 Shift taps fell inside a sword swing and changed nothing; the one miss blocked my legs in
                # the dark mid-flight. A look that showed nothing is first looked again, at once and twice as long; only a second miss
                # in a row is a break. The legs keep going for that one retry.
                if not getattr(self, "again", False):
                    self.again = True; h["since"] = now; self.k = None
                    if allow: allow(1.5, "one look showed nothing: looking again at once, longer")
                    return None
                self.again = False; return why + " (twice in a row, the second look twice as long)"
        self.again = False
        # the check passed (day, already lit, or the share rose): the information allows acting in the dark until the next look
        if allow: allow(min(self.every + self.lasts, 5.0), "the last look showed the ground")
        return None


def travel(key, default):
    """A number of knowledge/travel.json (what a walk may count on, each with its source: the wiki pages read 22 Dec, my own
    measures); `default` when the store or the key is missing (said nowhere: the store is the place to change it)."""
    T = getattr(travel, "_T", None)
    if T is None:
        import json
        try: T = json.load(open(os.path.join(os.path.dirname(HERE), "knowledge", "travel.json"), encoding="utf-8"))
        except Exception: T = {}
        travel._T = T
    try: return T[key]["value"]
    except Exception: return default


def far_bank(v, way, moved=0.0):
    """The minimap's water ahead (view's "mm" codes, 1 tile a column): (tiles to it, tiles wide, far bank in view) or None. The far
    bank is in view when the run of water ends in ground (an int) inside what the minimap shows; else the width is a lower bound."""
    codes = (v or {}).get("mm") and v["mm"].get("E" if way == "east" else "W")
    if not codes: return None
    k = next((i for i, c in enumerate(codes) if c == "water"), None)
    if k is None: return None
    j = k
    while j < len(codes) and codes[j] in ("water", "icon"): j += 1
    return (k + 1 - moved, j - k, j < len(codes) and isinstance(codes[j], int))


def gap_at(L, way):
    """The nearest hole ahead with no floor in view: (tiles to it, its width, far lip seen), from the ground line (core/groundline.py)
    and the view's 9 near columns; None = none seen."""
    v = view_now(L)
    if not v: return None
    import view, groundline
    deep = int(travel("floor_seen_deepest", 8)); gone = (L.body.x() - v.get("x", L.body.x())) * (1 if way == "east" else -1) / TILE; got = None
    A = view.ahead(v, way, gone) or []
    hole = lambda c: c in ("drop", "deep") or isinstance(c, int) and c <= -deep - 1
    i = next((i for i, c in enumerate(A) if hole(c)), None)
    if i is not None:
        j = i
        while j < len(A) and hole(A[j]): j += 1
        got = (i + view.FIRST, j - i, j < len(A) and isinstance(A[j], int))
    if v.get("far"):
        e = next((e for e in groundline.events(v["far"], way) if e["kind"] == "pit" and "far" in e), None)
        if e and e.get("far") is not None and e["far"] < -deep: e = dict(e, far=None)       # a floor deep down is no far lip
        if e and (got is None or not got[2] and e["d"] - gone <= got[0] + 4): got = (e["d"] - gone, e["size"], e.get("far") is not None)
    return got


def no_ground(L, way):
    """Tiles to the nearest place that way with no safe ground: water (far_bank) or a hole (gap_at), what a walk stops for. None = none seen."""
    v = view_now(L); gone = (L.body.x() - (v or {}).get("x", L.body.x())) * (1 if way == "east" else -1) / TILE
    return min((f[0] for f in (far_bank(v, way, gone), gap_at(L, way)) if f), default=None)


NOTES = "; on the way: "          # what a walk did to keep going: description, cut off before a sheet line is matched (loop._line_ended)


class Go(Task):
    name, channels, priority, needs = "go", ("legs",), 0, ()
    expect = ("N tiles gained that way by the sliding land (or the named reading turned true) before the deadline; or, short of N, "
              "standing KEEP tiles before an obstacle seen ahead (water, a drop, a wall, a pit), named with how far short (under 1 tile gained: no outcome)")
    weak = ("my place is the land's slide (player.Feel), not a map: a long fall, a teleport or a scrolling backdrop fool it; "
            "no 'sight' need: it relies on light_pulse for the dark (the caller's choice)")
    budget = 5.0

    def before(self, L, way="east", tiles=10, until=None, jump="blocked", fight=None, leap=None, dark=None, leap_after=None, swim=None, cross=None, chase=None):
        # 22 Dec evening (rehearsal fault 3): want and seen took swim=, before did not: `go ... swim=out`, the one way out of water that
        # the wet gate's own refusal names, crashed with a TypeError before a key. swim= is read in want (wet_gate, the swim-out).
        self.way = way if way in ("east", "west") else None; self.t0 = L.clock()
        # 22 Dec night (the ocean quiz, 21:27:17): a pond about 20 wide, its far bank in view, ended the walk and I had no way in.
        # cross=REASON (the caller's choice, logged as dark= is): water ahead whose far bank the minimap shows, no wider than
        # cross_max_w (knowledge/travel.json: a third of the breath at the water speed), is walked through: in, along the bottom with
        # the move key and a jump each time I stand (_swim; no swimming up without Flippers: the wiki; death 86), out on the far bank, and on. Its guard:
        # the breath meter at cross_turn_bubbles or less (or half the breath gone by the clock) and not out = back by the bank I came from.
        self.cross = str(cross) if cross else None; self.crossed, self.cross_no, self.crossing = 0, None, False
        if self.cross:
            try: L._emit("gate override", unit=self.name, why=f"cross= {self.cross}: water ahead with its far bank in view and no more than {float(travel('cross_max_w', 40)):g} wide may be walked through", owner="the caller")
            except Exception: pass
        self.ran_on, self.drops_ok, self.gaps = 0, 0, 0     # hits run through, drops with their floor seen walked, gaps jumped at a run
        if str(swim or "").lower() == "out" and not dark and (wet_now(L)[0] is True or wet_now(L)[1] or water_now(L)[0]):
            # the way out of water works in dark water too: the same logged 5 s hatch as dark= (under the breath meter the guard opens
            # by itself; waist deep it did not). Only while a reading of mine says wet.
            try: L.body.allow_dark(5.0, "the way out of water: " + WAY_OUT)
            except Exception: pass
        if dark:                                      # 21 Dec quiz: the logged 5 s escape hatch (gamepad.allow_dark), for getting out of water in the dark
            try: L.body.allow_dark(5.0, "emergency named by the caller: " + str(dark))
            except Exception: pass
        self.leap = float(leap) if leap else None     # 21 Dec quiz: jump held for this long from the start, to clear a narrow pit I looked at
        self.fight = self.FIGHT if fight is None else float(fight); self.fight_till = -9.0
        self.chase = bool(float(chase or 0))          # 24 Dec: a hunt asks the guard to go after what I hurt (holds.hurt_now); a journey does not
        self.budget = float(tiles) / 4.0 + 3.0 + (self.AWAY if way == "away" else 0.0)
        # 22 Dec rehearsal (a zombie 13 tiles ahead at a night spawn; walking into it with the sword cost 7 hits in 10 s): the player's
        # way is "jump over it at a run". leap_after=S delays the leap by S seconds of run: S = (its distance - 3) / 15 from the look.
        self.jump_from = self.t0 + (float(leap_after) if leap_after and self.leap else 0.0)
        self.still, self.jumps, self.jump_till, self.last = 0.0, 0, (self.jump_from + self.leap if self.leap else -9.0), None
        self.phase, self.stopped, self.presses, self.press_till, self.calm, self.vlast = "start", False, 0, -9.0, 0, None
        self.budget += 1.5           # the stop: coasting to a stand, and up to PRESSES short presses
        self.jumped = 0              # every jump I started (blocked, ahead of a step, the hop after a hit); `jumps` is only the blocked streak
        self.back_till, self.hop, self.jumpmode = -9.0, False, jump
        self.ahead, self.pre = None, 0; self.expect_seen = None
        self.rise_pre, self.rise_blocked, self.rise_last = 0, 0, None     # jumps before a rise (seen) / after being blocked (the fallback)
        self.wet_t = self.out_t = self.wet_bub = None; self.t_begin = None; self.back_out = False; self.water_ahead = None; self.wet_seen = 0; self.wet_read = None
        self.wet_run, self._wq, self.refused, self.gate_done, self.wet_by, self.wet_depth = 0, None, None, False, None, None
        self.swim = self.no_way = None
        self.roof = self.left = None # core/opensky.py: has this walk left the surface?
        self.ground = self.far_pit = None; self.slowed = 0; self.slow_why = ""      # core/groundline.py: this walk's own far line and count
        self.lamp, self.channels = None, type(self).channels; self.over_till, self.over_n, self.over_said, self.floor_seen = -9.0, {}, None, set()
        self.unseen, self.t_legs, self.roof_t = 0.0, None, None
        self.obst = None             # (kind, cap: tiles from the start I may walk, at: tiles from the start where it begins, detail)
        x = L.body.x(); return dict(x=x, best=x)

    # 22 Dec night (flight claude_66, 19:12:54): `go east 30` saw a lake 12 tiles ahead and ended at once, +0 tiles, "no outcome",
    # and the 'missed before' lock took `go`. A travel task walks TO what it sees ahead and stands before it. ONE rule for every
    # obstacle the walk sees ahead (water, a drop, a wall above my jump, a pit): walk on to KEEP tiles before its near edge, stop
    # standing (the precise stop), end with what stopped me and how far short of N. The class is Explore's (holds.Explore.seen,
    # the same day): at least GAIN_MIN tiles gained = done; less = no outcome, "NO GAIN" (the lock then holds the identical call).
    # KEEP from the labelled water edges (water_cases.json by `view.py cases`, 13 found, both splits): the reported edge lay at most
    # 5 tiles PAST the edge by eye (claude_63@219: 16 against 11), + 1 tile of my stop's error (the step table: within ~1 tile
    # standing) + 2 (an edge 2 tiles off is the next column: feet still dry) = 8.
    KEEP = 8.0
    GAIN_MIN = 1.0
    OBST = {"water": "WATER about {n} tiles ahead", "drop": "a DROP about {n} tiles ahead", "wall": "a WALL above my jump about {n} tiles ahead",
            "pit": "a PIT deeper than 6 about {n} tiles ahead", "roof": "ROOF AHEAD about {n} tiles ahead"}

    def _mark(self, L, before, kind, d, detail, clearance=None):
        """An obstacle seen d tiles ahead of me now: the walk may go on to KEEP tiles before it (the nearest one seen counts)."""
        if kind == "pit": detail += self._pit_wide(L)
        got = (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE
        at = got + float(d); cap = at - (self.KEEP if clearance is None else clearance)
        if self.obst is None or cap < self.obst[1]: self.obst = (kind, cap, at, detail)

    def _pit_wide(self, L):
        """How wide the hole ahead is by my eyes (gap_at): wider than a jump at a run takes, or no far lip = a floor is laid over it."""
        try: g = gap_at(L, self.way)
        except Exception: g = None
        if g is None: return ""
        W = int(travel("gap_jump_max", 4))
        return f"; {g[1]} wide, its far lip in view" if g[2] and g[1] <= W else f"; {g[1]} or more wide, " + ("its far lip in view" if g[2] else "no far lip in view") + ": bridge-it (task bridge)"

    # The rate the loop checks (loop._slow; 21 Dec, the player: "just by looking at my kill rate"): tiles gained my way a second.
    # 4 is what the budget above already assumes; under half of it over 3 s the loop says "slow" once. Not while I back off or stand
    # to fight after a hit (that is not walking), and not for "away" before its side is known.
    rate = dict(expect=4.0, span=3.0, unit="tiles")
    @property
    def pause(self):                 # s the loop allows with no gain on top of its stall spans (loop._stalled): one back-off and stand after a hit
        return self.BACK + float(getattr(self, "fight", self.FIGHT))

    def progress(self, L, before, way="east", **_):
        if not self.way or L.clock() < self.fight_till or (self.precise and getattr(self, "phase", "run") != "run"): return None
        return (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE

    # 21 Dec, fourth window, checked by stills before and after each walk (14 walks): asked 1, 3, 6, 12 tiles I went 5.5-6.1,
    # 8.4-9.3, 11.4-12.4, 15.1-18.2. On film my place reading was right (12.3 against 12.4); the unit said "done" at N while I ran
    # at about 12 tiles a second, the key came up a tick later and I coasted 3 more. So: let go EARLY (what is left <= STOP x my
    # speed), wait until I stand, then close what is left with presses from the step table (press length -> tiles, measured by
    # stills, the same both ways: .05 s .1, .1 s .2, .15 s .4, .2 s .45, .3 s 1.4, .4 s 2.6), and say done only standing.
    precise = True                   # Tunnel: False (it creeps; its own check is what it dug)
    COAST = 3.0                      # tiles run on after the key is up at full speed (the step table)
    FAR_SLOW = 14.0                  # tiles before a hole the far ground line named: from here at a crawl (the stop from a full run is 5.4)
    STOP = .45                       # s: tiles still covered after the reading that decides, per tile/s of speed (5.4 at 12, 3.7 at 8)
    OVER = .3                        # tiles past N that I aim for: "N tiles gained" stays true standing (a mark at N is crossed)
    REACH = 3.2                      # tiles: at most this far is closed by one press, further by running again
    STEPS = ((.3, .1), (.9, .2), (2.0, .3), (9.9, .4))       # (what is left up to, the press in s): .2 / .45 / 1.4 / 2.6 tiles
    PRESSES = 4

    def _press(self, now, left):
        hold = next(h for d, h in self.STEPS if left <= d)
        self.phase, self.press_till, self.presses = "press", now + hold - .05, self.presses + 1          # -.05: the tick nearest its end
        return {"legs": {"move": self.way, "jump": False}}

    def _stop(self, now, before, x, side, tiles):
        """-> the legs' command while I stop (coast, press), or None while I run on."""
        left = tiles + self.OVER - (x - before["x"]) * side / TILE - getattr(self, "unseen", 0.0)
        v = 0.0 if self.vlast is None else (x - self.vlast[1]) * side / TILE / max(1e-3, now - self.vlast[0]); self.vlast = (now, x)
        if self.phase == "start":
            if 0 < left <= self.REACH: return self._press(now, left)
            self.phase = "run"
        if self.phase == "run":
            if left > max(self.TICK * float(travel("run_speed", 11.36)) if getattr(self, "unseen", 0.0) else 0.0, self.STOP * v): return None      # not seen: a tick's run early
            self.phase, self.calm = "coast", 0
        if self.phase == "press":
            if now < self.press_till: return {"legs": {"move": self.way, "jump": False}}
            self.phase, self.calm = "coast", 0
        self.calm = self.calm + 1 if abs(v) < .5 else 0                 # coasting: nothing held until I stand (two ticks)
        if self.calm >= 2:
            if left <= (self.REACH if getattr(self, "unseen", 0.0) > self.COAST else self.OVER): self.stopped = True      # no presses to a mark I do not see
            elif left <= self.REACH and self.presses < self.PRESSES: return self._press(now, left)
            else: self.phase, self.t0, self.last, self.still = "run", now, None, 0.0; return None
        return {}

    BACK = .6                        # seconds of backing off after a hit taken while moving

    # 22 Dec night (meet_compare.py, 8040 simulated meetings, the real loop): 737 of 879 hits on a walk with the guard came while I
    # RAN INTO the creature again after the 2.5 s stand (it in front, my blade toward it). Standing on: 15 s as good as 30 (zombie
    # 3.2 -> 1.0 hits a meeting, two zombies 5.0 -> 1.0, slime 2.3 -> 1.7); the player, 21 Dec: "i kill it safely by knock off,
    # standing still is ok". Simulator only (zombie throw n=1, no swing lock in it; the order held in both variants).
    FIGHT = 15.0                     # seconds standing with the guard ahead after the back-off, before going on (fight=0: flee, no stand)
    # 20 Dec, film claude_32: back-off and hop were seen live, and I walked straight back into the same slime twice (3 hits in 9 s).
    # Standing guard runs the same hour: 3 slimes gone at 1 hit. So what stopped me is dealt with before I press on.

    # 22 Dec night, the ocean quiz's walk 4 (21:36:24-21:37:00, trace runs/20261222_213621.ticks.jsonl): six hits in 36 s; after each the
    # walk backed off .6 s and stood (the last stand 15 s): 25 s of 36 with no move key, and 4 of the 6 hits came while I stood or backed
    # off. The night hid which side they came from (no knock read; the frames before the hits show nothing lit but me). A stop under
    # attack is the worst place to stand (the player: jump over it at a run, do not stop and stand). So: only when a reading SAYS the
    # harm is ahead (thrown back against my way, or the enemy reading on my way) the old back-off and stand (a fight is the sheet's);
    # else the walk runs on with a hop. A knock read late (within AWAY s) that says "ahead" still turns it into the old stand.
    def _harm_ahead(self, L):
        return bool(self.way) and (last_hit_side(L) == self.way or enemy_side(L) == self.way)

    def on_hit(self, L, now):
        if not self.way: return
        self.budget += self.BACK + getattr(self, "fight", self.FIGHT)          # the deadline as before (the step's wait follows it)
        if self.name == "go" and not self._harm_ahead(L):
            self.hop = getattr(self, "jumpmode", "blocked") != "never"; self.ran_on = getattr(self, "ran_on", 0) + 1
            self.decide_till = now + self.AWAY; self.phase, self.vlast = "run", None
            return
        self.back_till, self.hop = now + self.BACK, getattr(self, "jumpmode", "blocked") != "never"
        self.fight_till = self.back_till + getattr(self, "fight", self.FIGHT)
        self.phase, self.vlast = "run", None

    AHEAD, PRE = 3, 2                # tiles of the remembered ground read ahead; a step this near (or nearer) is jumped at once
    START = .8                       # seconds from a standstill in which "not moving" is not "blocked"
    AWAY = .5                        # seconds after the hit in which the land's slide must say which way I was thrown

    def want(self, L, now, before, way="east", tiles=10, until=None, jump="blocked", fight=None, leap=None, dark=None, leap_after=None, swim=None, cross=None, chase=None):
        # 21 Dec quiz (death 85, the player: "why not jumping in the dark?"): under water, light cannot be made and walking in the
        # dark is not the danger, drowning is. So: the way out of water (_swim: the way, and fresh jumps from the floor), nothing else
        # judged, until the breath meter is gone ("out of water", said in the outcome).
        # 22 Dec (death 86, drowned): the way stayed WEST across a lake 32 tiles wide and jump held did not lift me for 38 s. Water
        # I walked into is left by the bank I came from (ground I know), and the task ends there. Only a walk that STARTS wet
        # keeps its way (then the way is my order out).
        # 22 Dec (claude_65): the minimap's "wet" (waist deep or more) is a second witness with its own rules: a walk does not start
        # in water (wet_gate: refused, so that I am called), and wet on the way (WET_AGREE reads running) opens the same swim-out
        # as the breath meter, backing out the way I came. Whichever witness opened the episode must close it (the other must not
        # say "in water"); an unknown reading never closes it.
        q = water_q(self, L, now); wet, bub = q["under"], q["bub"]
        if getattr(self, "t_begin", None) is None: self.t_begin = now
        # 23 Dec 15:35 (film claude_86): on an islet at the waterline the walk with cross= was "not started: in water" and the
        # swim-out met the next pond: four answers in 45 s, no key pressed. cross= is my word that this water is to be walked.
        if self.way and wet_gate(self, q, "the walk", swim or cross): return {}
        if getattr(self, "wet_t", None) is None and (wet or q["agreed"]):
            self.wet_t = now; self.wet_bub = bub; self.wet_by = "breath" if wet else "minimap"; self.wet_depth = q["depth"]
            late = now - self.t_begin > self.WET_START if self.wet_by == "breath" else not swim     # minimap: the gate already held the start
            if getattr(self, "cross", None) and not getattr(self, "crossing", False) and self.way:     # in before the view judged it: judge now
                fb = far_bank(view_now(L), self.way)
                if fb and fb[2] and fb[1] <= float(travel("cross_max_w", 40)): self.crossing = True; self.cross_seen = (0, fb[1])
            self.back_out = bool(self.BACK_OUT and self.way and late and not getattr(self, "crossing", False))
            if getattr(self, "crossing", False): self.cross_t0 = now
        inside = getattr(self, "wet_t", None) is not None and (wet or q["wet"] is True
                                                                or (self.wet_by == "minimap" and q["wet"] is None and getattr(self, "out_t", None) is None))
        if inside:
            self.out_t = None; self.last = None
            if self.way and getattr(self, "crossing", False) and not self.back_out:
                c = self._cross(L, now, q)
                if c: return c
            return self._swim(L, now, OPP[self.way] if self.way and getattr(self, "back_out", False) else self.way)
        if getattr(self, "swim", None): self.swim["rose"] = max(self.swim["rose"], self.swim["y"] - L.body.y())      # over the water: the same jump
        if getattr(self, "wet_t", None) is not None and getattr(self, "out_t", None) is None and self._dry(q): self.out_t = now
        if getattr(self, "back_out", False) and getattr(self, "out_t", None) is not None:
            # the head out at the top of a jump is not the bank: out is out for that long AND not falling
            if now - self.out_t < self.CLIMB + .3 or abs(getattr(L, "vy", 0.0)) > 2.0: return {"legs": {"move": OPP[self.way], "jump": now - self.out_t < self.CLIMB + .3}}
            self.budget = 0.0; return {}
        if getattr(self, "crossing", False) and getattr(self, "out_t", None) is not None and now - self.out_t >= self.CLIMB:
            # out on the far bank and up: the crossing is done, the walk goes on and watches for the next water as before
            self.crossed += 1; self.crossing = False; self.wet_t = self.out_t = self.wet_by = self.water_ahead = None; self.wet_seen = self.wet_run = 0
            if getattr(self, "obst", None) is not None and self.obst[0] == "water": self.obst = None
        self._legs_count(L, now)
        c = self._want(L, now, before, way, tiles, until, jump, fight, leap, dark, to=True)      # to: walk TO what is seen ahead (Explore and Tunnel call _want without it)
        c = self._lamp(L, now, c or {}, q)
        if getattr(self, "out_t", None) is not None and now - self.out_t < self.CLIMB:      # just out: keep jumping onto the bank
            c = dict(c or {}); lg = dict(c.get("legs") or ({"move": self.way} if self.way else {})); lg["jump"] = True; c["legs"] = lg
        return c

    def _legs_count(self, L, now):
        """23 Dec (`go tiles=37` went about 60 at a dark cave mouth): where the land is not read, a walk is as long as the legs can make it: the
        seconds the move key was down at the full run. unseen: those tiles, added to what the land tells when the stop is judged (_stop)."""
        t0, self.t_legs = getattr(self, "t_legs", None), now; f = getattr(L.body, "land_read", None)
        k = (getattr(L.body, "last_cmd", None) or {}).get("legs") or {}
        if t0 is not None and f is not None and k.get("move") == self.way and not f(): self.unseen += min(now - t0, getattr(L.body, "LEGS_BLIND", 1.0)) * float(travel("run_speed", 11.36))

    def _dry(self, q):
        """The episode's opener says out of water and the other witness does not say in."""
        if getattr(self, "wet_by", None) == "minimap": return q["wet"] is False and not q["under"]
        return q["under"] is False and q["wet"] is not True

    # 23 Dec (death 91, film claude_87; the same as death 86): the swim-out held jump for 40 s at a wall and never rose. Without flippers
    # water gives one jump for each FRESH press while I stand on the floor: 8.1 tiles up in .95 s with the key held, about 6 with .3 s,
    # then I sink, about a second. Each jump that lifts my head out also fills the breath again (4 bubbles to 9, twice on that film).
    SWIM_UP, SWIM_LAND, SWIM_WAIT = .9, .4, 1.5      # s: the key held; after it at least this long before I can stand again; the longest wait for it
    SWIM_BACK = .6                   # s of steps back before the next jump, after one that hardly rose (twice as long after two): something is over my head
    SWIM_TRIES = 3                   # jumps running with no tile gained: this way is no way out, said while breath is left (4 to 7 s)

    def _swim(self, L, now, way):
        """One tick of the way out of water: along the floor `way`, a fresh jump each time I stand; ends the task when that gains nothing."""
        side = 1 if way == "east" else -1
        try: x, y = L.body.x() * side / TILE, L.body.y()                       # y: tiles, down is positive
        except Exception: x, y = L.body.x() * side / TILE, 0.0
        s = getattr(self, "swim", None)
        if s is None or s["way"] != way: s = self.swim = dict(way=way, n=0, none=0, best=x, high=0.0, rose=0.0, y=y, down=False, t=now - self.SWIM_WAIT, back=False); self.budget += 2.0 * self.SWIM_TRIES      # the time its verdict takes
        s["rose"] = max(s["rose"], s["y"] - y)
        if s["down"] and now - s["t"] >= self.SWIM_UP - 1e-6: s["down"], s["t"] = False, now
        elif not s["down"] and now - s["t"] >= self.SWIM_LAND and (abs(getattr(L, "vy", 0.0)) < 1.0 or now - s["t"] >= self.SWIM_WAIT):
            if s["n"] and not s["back"]:                                       # the jump before this one, judged where it landed
                s["high"] = max(s["high"], s["rose"])
                if x >= s["best"] + 1.0: s["best"], s["none"] = x, 0
                else: s["none"] += 1
                if way and s["none"] >= self.SWIM_TRIES: self.no_way = self._no_way(L, s); self.budget = 0.0; return {}
                if way and s["rose"] < 1.5 and s["none"]:
                    s["back"] = True; s["t"] = now + self.SWIM_BACK * s["none"] - self.SWIM_LAND
                    return {"legs": {"move": OPP[way], "jump": False}}
            s.update(down=True, t=now, n=s["n"] + 1, y=y, rose=0.0, back=False)
        if way is None: return {"legs": {"jump": s["down"]}}
        return {"legs": {"move": OPP[way] if s["back"] and not s["down"] and now < s["t"] + self.SWIM_LAND else way, "jump": s["down"]}}

    def _no_way(self, L, s):
        """Why this way is no way out, with what I can do instead."""
        hs = []
        try:
            import view
            hs = [c for c in (view.ahead(view_now(L), s["way"]) or ())[:10] if isinstance(c, int) and not isinstance(c, bool)]
        except Exception: pass
        h = max(hs, default=0)
        what = (f"the bank is a wall at least {h} tiles over my feet" if h > max(s["high"], 1) else "something is over my head" if s["high"] < 1.5 else
                f"the bank is a wall higher than that, or closed over me")
        return (f"NO WAY OUT {s['way']}: {s['none']} jumps from the floor with no tile gained, the highest {s['high']:.0f} tiles: {what}. "
                f"Not again this way: the other bank ({OPP[s['way']]}), or blocks under my feet")

    def _cross(self, L, now, q):
        """One tick of a chosen crossing, in water: _swim's way along the bottom; the breath guard, or no gain, turns me back. None = back."""
        half = float(travel("breath_s", 23.33)) / 2.0; bub = q["bub"]
        if q["under"] and (bub or 0) >= 9: self.cross_t0 = now                  # a jump took my head out: the breath is full again (film claude_87)
        low = bool(q["under"]) and bub is not None and bub <= float(travel("cross_turn_bubbles", 5))
        if low or now - getattr(self, "cross_t0", now) > half:
            self.back_out = True
            self.cross_no = (f"turned back in the water: the breath meter at {bub} bubbles" if low else f"turned back in the water: {half:.0f} s in it, half my breath") + \
                ", not yet out on the far side"
            return None
        b = self.budget; c = self._swim(L, now, self.way)
        if getattr(self, "no_way", None) is None: return c
        self.cross_no, self.no_way, self.budget, self.back_out = "turned back in the water: " + self.no_way, None, b, True
        return None

    def _water(self, L, before, v, gone, d, detail):
        """Water seen ahead by a travel walk: crossed when the caller chose a crossing (cross=) and the minimap shows its far bank no
        further than cross_max_w; else the stop KEEP before it, as before, its outcome saying whether the far bank is in view."""
        fb = far_bank(v, self.way, gone); W = float(travel("cross_max_w", 40))
        bank = (f"its far bank in view, {fb[1]} tiles of water on the minimap" if fb and fb[2] else
                f"its far bank NOT in view (at least {fb[1]} tiles of water on the minimap)" if fb else "its far bank unknown (no minimap)")
        if getattr(self, "cross", None):
            if fb and fb[2] and fb[1] <= W:
                self.crossing = True; self.cross_no = None; self.cross_seen = (round(d), fb[1])
                if getattr(self, "obst", None) is not None and self.obst[0] == "water": self.obst = None
                return
            self.cross_no = "not crossed: " + bank + (f", wider than {W:g} (a third of my breath at the water speed: knowledge/travel.json)" if fb and fb[2] else "")
        elif fb and fb[2] and fb[1] <= W:
            bank += f": walkable: a crossing is possible, the caller's choice: go ... cross=\"why\" (at most {W:g} wide)"
        # 23 Dec (events 114-127): "water far bank" on the sheet fitted a lake 45 wide that this walk refuses at 40: its answer, the same
        # walk again, was refused 3 times. The two waters end by different words now: walkable | bridge-it (too wide, or no far bank in view)
        if fb and not (fb[2] and fb[1] <= W): bank += ": bridge-it (task bridge): not to be walked under"
        # A 34-tile lake plus the normal 8-tile buffer exceeds the
        # 40-column minimap. Approach on level, lit ground to read again.
        clearance = self.KEEP
        if getattr(self, "cross", None) and fb and not fb[2] and 4 < d <= self.KEEP and abs(L.body.x() - before["x"]) <= TILE:
            ground = v.get("E" if self.way == "east" else "W", [])[:4]
            if len(ground) == 4 and all(type(h) is int and h == 0 for h in ground):
                clearance = 4
        self._mark(L, before, "water", d, f"{detail}; {bank}", clearance)

    def _run_said(self):
        """What the walk did to keep going, for the outcome (only what happened)."""
        out = []
        if getattr(self, "crossed", 0): out.append(f"crossed {self.crossed} water(s) by the bottom (cross= {self.cross})")
        if getattr(self, "cross_no", None) and not getattr(self, "obst", None): out.append(self.cross_no)
        if getattr(self, "ran_on", 0): out.append(f"ran on after {self.ran_on} hit(s) whose side was not ahead (no stand)")
        if getattr(self, "slowed", 0): out.append(f"slowed {self.slowed} tick(s) before something seen far ahead ({str(getattr(self, 'slow_why', ''))[:90]})")
        if getattr(self, "over_said", None): out.append(f"jumped {sum(self.over_n.values())} time(s) by memory (event 'remembered')")      # not its words: a sheet line would answer them
        lp = getattr(self, "lamp", None)
        if lp and (lp["works"] or lp["off"]): out.append("light: " + "; ".join(t for t in (lp["works"], lp["off"], lp["said"]) if t))
        if getattr(self, "unseen", 0.0) >= 1.0: out.append(f"{self.unseen:.1f} tiles at most by the legs' count, where the land was not read")
        if getattr(self, "drops_ok", 0): out.append(f"walked on over {self.drops_ok} drop(s) with the floor in the picture (under {travel('fall_free', 25)} tiles: no harm, wiki Fall_damage)")
        if getattr(self, "gaps", 0): out.append(f"jumped {self.gaps} gap(s) with no floor at a run, the far lip in view")
        if getattr(self, "rise_pre", 0) or getattr(self, "rise_blocked", 0):
            out.append(f"{getattr(self, 'rise_pre', 0)} jump(s) before the rise, {getattr(self, 'rise_blocked', 0)} after being blocked")
        return (NOTES + "; ".join(out)) if out else ""

    RISE_MIN = 2                     # tiles: a step of 1 the game walks up by itself (no jump, no speed lost); 2 or more stops the body
    TICK = .1                        # s: my loop's tick, between the reading and the key

    def _rise(self, L, s, side, x):
        """The nearest rise ahead that needs a jump: (tiles from my front edge to its face, its height over my feet) or None.
        Read from both the remembered scene and the newest view, columns in order outward; a rise is a column 2 or more above the one
        before it (a stair of ones is walked) and its top lit. Nothing past a dark, water or drop column (unknown: no jump into the
        dark), and nothing for a rise above my jump (the named WALL stop stays its own)."""
        top = travel("jump_height", 6.12) - 1.0              # my head must clear the edge: a rise to 5 at most
        best = None
        def scan(cols):
            prev = 0
            for d, h in cols:
                if not isinstance(h, int) or isinstance(h, bool) or h <= -9: return None
                if h - prev >= self.RISE_MIN: return (d, max(h, h - prev)) if h <= top else None
                prev = h
            return None
        if s is not None:                                    # scene: dx 2 is the first column ahead (view.FIRST)
            g = s.get("ground", {})
            r = scan([(max(0.0, k - 1.5), g.get(k * side)) for k in range(1, 10)])
            if r: best = r
        v = view_now(L)
        if v:
            import view
            A = view.ahead(v, self.way, (x - v.get("x", x)) * side / TILE)
            r = scan([(i + .5, c) for i, c in enumerate(A or [])])
            if r and (best is None or r[0] < best[0]): best = r
        return best

    def _lead(self, h):
        """Tiles before a rise of h to press jump: the top of the jump over its face. Time from the key to the top: my tick + the legs'
        response + half the air time (knowledge/travel.json), at my speed now; never under the distance covered before I am h up."""
        air = travel("jump_air_s", .892); jh = travel("jump_height", 6.12); lag = self.TICK + travel("legs_response", .16)
        v0, g = 4 * jh / air, 8 * jh / air ** 2
        up = (v0 - math.sqrt(max(0.0, v0 * v0 - 2 * g * (h + .3)))) / g        # s from leaving the ground to h (+ a margin) up
        return max(getattr(self, "vnow", 0.0) * (lag + air / 2), getattr(self, "vnow", 0.0) * (lag + up)) + .5

    def _pit(self, L, now, s, a, side):
        """The remembered scene's pit ahead on a travel walk: None when it is no stop (its floor is in the picture and shallower than
        the free fall: walk on; or no floor but its far lip in view within the jump at my speed: jump now, at a run), else `a`."""
        deep = int(travel("floor_seen_deepest", 8))
        if -a[1] <= deep and -a[1] < float(travel("fall_free", 25)):
            k = round(L.body.x() / TILE) + a[2]
            if k not in getattr(self, "_drops", set()): self._drops = getattr(self, "_drops", set()) | {k}; self.drops_ok = len(self._drops)
            return None
        g = s.get("ground") or {}; d0 = abs(a[2]); air = float(travel("jump_length_run", 10.24)) / float(travel("run_speed", 11.36))
        reach = getattr(self, "vnow", 0.0) * air
        for e in range(d0 + 1, d0 + int(travel("gap_jump_max", 4)) + 1):
            h = g.get(e * side)
            if isinstance(h, int) and h >= -2:
                if e + 2 > reach: return a                                      # too slow to clear it (my body is 2 wide): the stop, as before
                if d0 > 2: return None                                          # on toward the lip: the jump is taken AT it (a step down
                if now > self.jump_till:                                        # before it would eat an early one: rehearsal seed 3)
                    self.jump_till = now + .45; self.jumped = getattr(self, "jumped", 0) + 1
                    k = round(L.body.x() / TILE) + a[2]
                    if k not in getattr(self, "_gapk", set()): self._gapk = getattr(self, "_gapk", set()) | {k}; self.gaps = len(self._gapk)
                return None
            if not (h is None or (isinstance(h, int) and h <= -(deep + 1))): return a
        return a

    OVER_S = .45                     # s jump is held over a remembered hole (go leap=.45 cleared the pit at spawn live, 22 and 23 Dec)
    EYES_S = .6                      # s from the start in which no view is "not read yet", after it "cannot be read"
    OVER_MAX = 2                     # jumps at one remembered hole in a walk

    def _remembered(self, L, now, v, x, side, before, tiles):
        """23 Dec (quiz, walk 1: the pit at my feet east of spawn, remembered, walked into in half a second): the ground memory knows
        is used where the eyes do not see it. A remembered hole (places.Tracker.holes) can only be where the view shows no level lit
        ground: that range less the columns read as ground is where it may be. (The view's first column is 2 tiles off: what lies at my
        feet it never shows, by day either.) None left wide enough for me to fall in: my eyes have cleared it, memory says nothing. Else:
            ("over",)      narrow enough for a jump from here at my speed, and I am at its edge: jump now
            ("wait",)      at my feet and my eyes have not read yet (the first view comes a tick or two after the start): no key till then
            ("slow", why)  on the way to it, or somewhere in here and deep enough to hurt: a crawl, so that the near eyes can decide
            None           nothing; or the hole marked as an obstacle ahead (a stop before it, by its name)
        A hole known worse than places.SURE_U never jumps and never stops me."""
        P = getattr(L, "places", None); f = getattr(P, "holes", None)
        if now < getattr(self, "over_till", -9.0): return ("over",)
        if f is None or not self.way: return None
        try: H = f(self.way)
        except Exception: return None
        if not H: return None
        if getattr(L, "fall_s", 0.0) > 0 or abs(getattr(L, "vy", 0.0)) > 2.0: return None        # in the air nothing is judged
        import places, view
        deep = int(travel("floor_seen_deepest", 8)); vnow = getattr(self, "vnow", 0.0)
        gone = (x - v.get("x", x)) * side / TILE if v else 0.0; prev = 0
        X = x * side / TILE; G = self.floor_seen = getattr(self, "floor_seen", None) or set()      # columns of the land read as ground on this walk
        for i, c in enumerate(view.ahead(v, self.way, gone) or ()) if v else ():
            if isinstance(c, int) and not isinstance(c, bool) and c - prev >= -deep: G.add(int(round(X + i + view.FIRST))); prev = c
            elif c == "water": G.add(int(round(X + i + view.FIRST)))
        got = (x - before["x"]) * side / TILE
        for h in H:
            lo, hi = max(1, int(math.floor(h["near"] - h["u"]))), int(math.ceil(h["far"] + h["u"])); run = []
            for k in range(lo, hi + 1):
                if int(round(X + k)) in G:
                    if len(run) >= 2 or run and run[0] == 1: break          # column 1 alone: the view's blind column, my feet's edge: a hole may begin there
                    run = []
                else: run.append(k)
            if not run or len(run) < 2 and run[0] != 1: continue
            a, n = run[0], len(run); sure = h["u"] <= places.SURE_U
            if v is None and sure and a <= 3 and now - (self.t_begin or now) < self.EYES_S: return ("wait",)
            what = f"{h['kind']} remembered {max(0, h['near']):.0f}-{h['far']:.0f} tiles {self.way} (±{h['u']:.0f}, {h['how']}" + (f", {h['deep']:g} deep" if h["deep"] else "") + "), no ground seen there"
            if got + a > tiles + 1: continue                                 # the walk ends before it
            air = float(travel("jump_air_s", .892)); acc = float(travel("run_accel", 18.5)); top = float(travel("run_speed", 11.36))
            reach = min(float(travel("jump_length_run", 10.24)), vnow * air + .5 * acc * max(0.0, 1 - vnow / top) * air ** 2)
            edge = a - 1.0 <= vnow * (self.TICK + float(travel("legs_response", .16))) + .5
            if sure and a + n <= reach - .5 and got + a + n <= tiles + 1:
                c = self.over_n
                if not edge: return ("slow", what) if a <= 4 and h["u"] > 2.0 else None      # at it soon: the edge is taken from a speed I can judge
                if c.get(h["id"], 0) < self.OVER_MAX:
                    c[h["id"]] = c.get(h["id"], 0) + 1; self.over_till = now + self.OVER_S; self.jumped = getattr(self, "jumped", 0) + 1; self.over_said = what
                    try: L._emit("remembered", unit=self.name, seen=what, why=f"jumped: {n} column(s) from {a} with no ground seen, my jump from here covers {reach:.1f} tiles")
                    except Exception: pass
                    return ("over",)
                continue
            blind = not v or (v.get("night_dark") is not None) or any(c == "dark" for c in (view.ahead(v, self.way, gone) or ())[:4])
            if not blind: continue                                           # the eyes work here: the near view, the scene and the far line decide
            if sure and a <= 3:
                if self.obst is None: self._mark(L, before, "drop", a, what + f"; {n} columns, too wide to jump from here")
                return None
            if a - 1.0 <= self.FAR_SLOW and (sure or (h["deep"] or 0) >= places.FALL_FREE): return ("slow", what)
        return None

    # ---- its own light (23 Dec: a night walk of 230 tiles with 0 % light on me; the player: light is a need, a torch is one means of
    # many, check that sight improved). The need: the view round me dark (Descend's trigger, a little before the guard's). The means:
    # means.choose("ground ahead") among what the bar holds. A means held in the hand is brought out by Smart Select (the look), as
    # Explore does; one that is worn or drunk is the pilot's to switch on (said once). The check: light on me up, or less black, within
    # LAMP_CHECK s of the key; twice nothing = this means does not work here, said in the outcome. The hand is the guard's in a fight.
    lights, shares_hand = True, False
    LOW_DARK, LOW_LIT = .45, .16     # (Descend.LOW_DARK, LOW_LIT)
    LAMP_CHECK, LAMP_AGAIN, LAMP_TRIES = 1.0, 3.0, 2

    def _lamp(self, L, now, c, q):
        """The walk's command with a light in the hand when it needs one -> the command."""
        if self.name != "go" or not self.lights or not self.way: return c
        lp = getattr(self, "lamp", None)
        if lp is None: lp = self.lamp = dict(on=None, off="", failed=0, works=None, until=-9.0, said="")
        fight = any(getattr(getattr(L, "S", {}).get(n), "bout", False) or getattr(getattr(L, "S", {}).get(n), "seq", None) is not None for n in getattr(L, "held", {}))
        if lp["off"] or q["under"] or q["wet"] is True or fight or now < lp["until"]: return self._lamp_down(c)
        try: dark, lit = L.body.light()
        except Exception: return self._lamp_down(c)
        if lp["on"] is None:
            if not (dark >= self.LOW_DARK and lit < self.LOW_LIT): return self._lamp_down(c)
            import means
            names = Descend._owned(None, L); failed = set()
            while True:
                what, r = means.choose("ground ahead", names, dict(moving=True, failed=failed))
                if what != "use" or r["on"] == "hold": break
                lp["said"] = lp["said"] or f"'{r['name']}' ({r['on']}) would leave my hand free: the pilot's to switch on"; failed.add(r["name"])
            if what != "use": lp["off"] = f"no light I can hold ({r})"; return self._lamp_down(c)
            lp.update(on=now, name=r["name"], before=(dark, lit), held=0.0, t=now)
            self.channels = ("legs", "hand", "pointer")                      # a guard with no harm near yields a hand the task names (quiet_yield), from the next tick
            return c
        mine = bool((getattr(L.body, "last_cmd", None) or {}).get("hand", {}).get("look"))
        if mine: lp["held"] += now - lp["t"]
        lp["t"] = now
        better = lit >= lp["before"][1] + DARK_GAIN or dark <= lp["before"][0] - DARK_MUCH
        if better and lp["works"] is None:
            lp["works"] = f"{lp['name']} in hand: light on me {lp['before'][1]:.0%} -> {lit:.0%}, dark {lp['before'][0]:.0%} -> {dark:.0%}"
            try: L._emit("light", unit=self.name, seen=lp["works"])
            except Exception: pass
        if not better and lp["held"] >= self.LAMP_CHECK and lp["works"] is None:
            lp["failed"] += 1; lp["on"] = None; lp["until"] = now + self.LAMP_AGAIN
            if lp["failed"] >= self.LAMP_TRIES: lp["off"] = f"{lp['name']} held {self.LAMP_TRIES} times showed nothing more (light on me {lit:.0%})"
            return self._lamp_down(c)
        # One hand for the sword and the torch. With a guard held they share it as the player does ("sword + autoswing, Shift pulses for
        # information"): the look for LightPulse.lasts of every LightPulse.every s, the sword between. With no guard the torch stays out.
        # Rehearsed 23 Dec, a black night, 6 seeds of 20 min: torch always out 43 deaths (3 falls), shared 37 (2), no light 31 (5), the code
        # before 37 (5): light does not pay in hits there (a sword that is down hits nothing), it pays in holes seen. Few seeds: weak.
        if any(getattr(getattr(L, "S", {}).get(n), "guards", False) for n in getattr(L, "held", {})):
            self.shares_hand = True; ph = (now - lp["on"]) % LightPulse.every
            if ph >= LightPulse.lasts:
                self.channels = Go.channels if ph < LightPulse.every - 1.5 * self.TICK else ("legs", "hand", "pointer")      # named a tick early: the guard yields what is named
                return c
        else: self.shares_hand = False
        self.channels = ("legs", "hand", "pointer")
        return dict(c, hand={"look": True}, pointer={"toward": "up_" + self.way, "far": False})     # the pointer in the air: the game's Smart Select then takes the torch, not a tool

    def _lamp_down(self, c): self.channels = Go.channels; return c

    BACK_OUT = True                  # water met on the way: back out by the bank I came from (Explore has its own)
    WET_START = 1.0                  # s: wet within this of the start = I started in the water, the way is my order
    # (the reach of the water judgement is view.REACH)
    CLIMB = .6                       # s of jump kept after the breath meter went: the head is out, the bank is still above

    def _want(self, L, now, before, way="east", tiles=10, until=None, jump="blocked", fight=None, leap=None, dark=None, leap_after=None, to=False):
        if not self.way and way == "away":
            s = last_hit_side(L)
            if s: self.way = OPP[s]; before["x"] = before["best"] = L.body.x()
            elif now - self.t0 > self.AWAY: self.budget = 0.0
        if not self.way: return {}
        # 22 Dec: a lake is an obstacle with a price, not ground. Water ahead ends the walk standing before it when two witnesses
        # agree (sight and the game's minimap: view.water_ahead), or one witness alone says so in two reads running; where the
        # minimap shows ground under sight's "water", the game's own tile data wins and I walk on (counted, said in the outcome).
        v = view_now(L)
        if v and getattr(self, "wet_t", None) is None and v.get("t") != getattr(self, "wet_read", None):
            self.wet_read = v.get("t"); import view
            sd = 1 if self.way == "east" else -1; gone = (L.body.x() - v.get("x", L.body.x())) * sd / TILE
            w = view.water_ahead(v, self.way, gone)
            if w and w[0] == "vetoed": self.wet_vetoed = getattr(self, "wet_vetoed", 0) + 1
            if to and w and w[0] in ("agree", "sight alone", "map alone") and getattr(self, "cross", None) and not getattr(self, "crossing", False):
                self._water(L, before, v, gone, w[1], f"{w[2]} tiles wide; {w[3]}, one read (a crossing was chosen)")   # the caller looked: one read
            self.wet_seen = getattr(self, "wet_seen", 0) + 1 if w and w[0] in ("sight alone", "map alone") else 0
            P = getattr(L, "places", None)        # 22 Dec, core/places.py: what I remember raises an expectation; it never stops me by itself
            if w and (w[0] == "agree" or (w[0] in ("sight alone", "map alone") and self.wet_seen >= 2)):
                first = getattr(self, "water_ahead", None) is None
                self.water_ahead = (round(w[1]), w[2], w[3] if w[0] == "agree" else f"{w[0]}, twice running: {w[3]}")
                if P and first:
                    try: P.saw(L, "water", self.way, w[1], w[2], how="seen by two senses" if w[0] == "agree" else f"seen by {w[0]}, twice running")
                    except Exception: pass
                if not to: self.budget = 0.0; return {}
                self._water(L, before, v, gone, w[1], f"{w[2]} tiles wide; {self.water_ahead[2]}")
            # ONE witness (sight alone, the minimap alone, sight where the minimap is blind) is enough INSIDE the range where I
            # remember water this way; the same witness outside any expectation is weighed as before (two reads running).
            if P and w and w[0] in ("sight alone", "map alone", "unchecked"):
                ex = P.expected(L, "water", self.way, w[1])
                if ex:
                    first = getattr(self, "water_ahead", None) is None
                    self.water_ahead = (round(w[1]), w[2], f"{w[0]}, one read, inside what I remember: {ex['say']}")
                    if first:
                        try: P.saw(L, "water", self.way, w[1], w[2], how=f"seen by {w[0]} inside the remembered range")
                        except Exception: pass
                    if not to: self.budget = 0.0; return {}
                    self._water(L, before, v, gone, w[1], f"{w[2]} tiles wide; {self.water_ahead[2]}")
            # a drop: the view's codes ahead ('drop', 'deep', or a fall deeper than DROP_MAX) are read for it ONLY inside a range where I
            # remember one (without memory this walk never stopped on them: unchanged).
            # (not with leap=: the caller looked and chose to jump what is ahead, as for the remembered scene's pit below)
            if P and not self.leap and any(a["looks"] == "drop" and a["way"] == self.way for a in getattr(P, "active", {}).values()):
                for i, c in enumerate(view.ahead(v, self.way, gone) or ()):
                    # 22 Dec night (walk 2, 21:26:31): '-6' ended the walk on a slope I could walk; a floor IN the picture is no stop
                    # on a travel walk (the free fall is 25 tiles: knowledge/travel.json); only no floor ('drop', 'deep', '-9') is
                    if c in ("drop", "deep") or (isinstance(c, int) and c <= -(int(travel("floor_seen_deepest", 8)) + 1 if to else view.DROP_MAX)):
                        d = i + view.FIRST; ex = P.expected(L, "drop", self.way, d)
                        if ex:
                            why = f"the view shows '{c}' there, one read, inside what I remember: {ex['say']}"
                            if not (to and self.obst is not None and self.obst[0] == "drop"):
                                try: P.saw(L, "drop", self.way, d, how="seen by the view inside the remembered range")
                                except Exception: pass
                            if not to: self.expect_seen = ("drop", d, why); self.budget = 0.0; return {}
                            self._mark(L, before, "drop", d, why)
                        break
        # a hit while I press this way: I ran into it (see Guard). Do not press in again: back off to the sword's reach for BACK
        # seconds, unless the land threw me forward (the blow came from behind: keep going), then go on with a jump over it.
        if now < getattr(self, "back_till", -9):
            if last_hit_side(L) == OPP[self.way]: self.back_till = -9
            else: self.last = None; return {"legs": {"move": OPP[self.way], "jump": False, "for": "defence", "why": "back out of touch after a hit, the way I came"}}
        if now < getattr(self, "fight_till", -9): self.last = None; self.t0 = now; return {}      # stand: the guard has the hand
        if now < getattr(self, "decide_till", -9) and self._harm_ahead(L):      # the knock came late and says: ahead. The old stand.
            self.decide_till = -9; self.ran_on -= 1; self.back_till = now + self.BACK; self.fight_till = self.back_till + getattr(self, "fight", self.FIGHT)
            self.last = None; return {"legs": {"move": OPP[self.way], "jump": False, "for": "defence", "why": "back out of touch after a hit, the way I came"}}
        if getattr(self, "hop", False): self.hop = False; self.jump_till = now + .4; self.jumped = getattr(self, "jumped", 0) + 1
        x = L.body.x(); side = 1 if self.way == "east" else -1
        pv = getattr(self, "_pv", None)                                            # my speed now (tiles/s), for a jump at a run
        if pv and now > pv[0]: self.vnow = .5 * getattr(self, "vnow", 0.0) + .5 * abs(x - pv[1]) / TILE / (now - pv[0])
        self._pv = (now, x)
        fg = None                                   # 23 Dec (fell 31 tiles into a chasm in view 25 tiles ahead at 8.9 tiles/s): the far ground
                                                    # line marks a hole two readings agree on, and gives the speed my reading allows
        if to and not self.leap and v and "far" in v:
            import groundline
            if getattr(self, "ground", None) is None: self.ground = groundline.Walk()
            fg = self.ground.read(v, self.way, x / TILE, now, gap=int(travel("gap_jump_max", 4)))      # what _pit jumps at a run is left to it
            # The far line CUES, the near eyes DECIDE (layered sensing; 23 Dec rehearsal: ending the walk at every hole it named, 0 of
            # 6 seeds reached: it cannot tell a chasm from a drop whose floor is unlit). Its hole is where I slow to a crawl (below), so
            # that the near view's 9 columns are enough to stop in.
            if fg["pit"]: self.far_pit = (x * side / TILE + fg["pit"][0], fg["pit"][1])
        self._fg = fg
        if to and v and "sky" in v and until is None:      # a surface walk under a roof has left its route (core/opensky.py)
            import opensky
            if getattr(self, "roof", None) is None: self.roof = opensky.Walk()
            self.left = self.roof.read(v, self.way, x / TILE)
            if self.left: self.budget = 0.0; return {}
            r = self.roof.ahead(v, self.way, x / TILE) if self.wet_t is None else None         # the mouth seen BEFORE I am in it (death 92)
            if r and r["t"] != getattr(self, "roof_t", None): self.roof_t = r["t"]; self._mark(L, before, "roof", r["d"], f"a cave mouth or a deep overhang: {r['say']}; my way is over it")
            if self.roof.weak and getattr(self, "vnow", 0.0) > CRAWL_V and now > self.jump_till:      # one weak reading: slow, the next decides
                self.slowed += 1; self.slow_why = "a roof, one weak reading"; self.last = None; return {}
        if to and not self.leap:                    # the remembered scene's wall or pit (below) is marked before the stop is judged
            s0 = scene_now(L)
            if s0 is not None:
                import scene
                a0 = scene.step_ahead(s0, side, self.AHEAD)
                if a0 and a0[0] == "pit": a0 = self._pit(L, now, s0, a0, side)
                if a0 and a0[0] in ("wall", "pit"): self._mark(L, before, a0[0], abs(a0[2]), f"the last lit look shows a {a0[0]} of {a0[1]:+d} tiles")
        hole = self._remembered(L, now, v, x, side, before, float(tiles)) if to and not self.leap and until is None and jump != "never" else None
        if hole is not None and hole[0] == "wait": self.last = None; return {}
        if hole is not None and hole[0] == "over": self.last = None; return {"legs": {"move": self.way, "jump": True}}
        if hole is not None and hole[0] == "slow" and getattr(self, "vnow", 0.0) > CRAWL_V and now > self.jump_till:
            self.slowed = getattr(self, "slowed", 0) + 1; self.slow_why = "by memory"; self.last = None; return {}
        cap = self.obst[1] if to and getattr(self, "obst", None) is not None else None          # an obstacle seen ahead: walk to KEEP before it
        if cap is not None and self.stopped: self.budget = 0.0; return {}
        if cap is not None and self.phase == "start" and cap <= (x - before["x"]) * side / TILE:     # inside KEEP before a key: end now, no key
            self.stopped = True; self.budget = 0.0; return {}
        if self.precise and (until is None or cap is not None):
            c = self._stop(now, before, x, side, float(tiles) if cap is None else (min(float(tiles), cap) if until is None else cap))
            if self.stopped and (cap is not None or getattr(self, "unseen", 0.0)): self.budget = 0.0
            if c is not None: self.last = None; return c
        # the remembered scene (the last lit look), each use a prediction that can fail: a step of 1-3 up within the next tiles is
        # jumped BEFORE I am stopped against it (the player: "anticipate the block and jump beforehand"); a pit deeper than 6 or a
        # wall higher than my jump ahead ends the task with no outcome that names it (the caller decides). Unknown: as before.
        s = scene_now(L)
        if s is not None:
            import scene
            a = scene.step_ahead(s, side, self.AHEAD)
            if to and a and a[0] == "pit" and not self.leap: a = self._pit(L, now, s, a, side)
            if a and a[0] in ("wall", "pit") and not self.leap:
                if not to: self.ahead = a; self.budget = 0.0; return {}
                self._mark(L, before, a[0], abs(a[2]), f"the last lit look shows a {a[0]} of {a[1]:+d} tiles")
        # 23 Dec (the ocean quiz, walk 2: twice stopped dead against a rise with the key held, then a jump, ~1 s to regain speed; the
        # player: "jump over it at a run"): a rise of 2 or more seen ahead is jumped BEFORE the body meets it, timed from my speed.
        r = self._rise(L, s, side, x) if jump != "never" else None
        face = x * side / TILE + r[0] if r else None                              # where its face is (tiles along my way): one jump a rise
        if r and now > self.jump_till + .3 and r[0] <= self._lead(r[1]) and (self.rise_last is None or abs(face - self.rise_last) > 2):
            self.jump_till = now + .4; self.pre = getattr(self, "pre", 0) + 1; self.jumped = getattr(self, "jumped", 0) + 1
            self.rise_pre = getattr(self, "rise_pre", 0) + 1; self.rise_last = face
        fp = getattr(self, "far_pit", None)
        if fp is not None:
            import groundline
            left = fp[0] - x * side / TILE
            if left < -2: self.far_pit = None
            elif left <= self.FAR_SLOW and getattr(self, "vnow", 0.0) > groundline.CRAWL and now > self.jump_till:
                self.slowed = getattr(self, "slowed", 0) + 1; self.slow_why = fp[1]; self.last = None; return {}
        if self.last is not None:
            dt = max(1e-3, now - self.last[0]); moved = abs(x - self.last[1]) / TILE / dt          # tiles a second (agent.walk)
            # not while I am still getting up to speed (20 Dec, films claude_16/17: every start began with a needless jump, and 3 of my
            # 5 hits from Demon Eyes came in the air); and the caller may forbid jumping (the player: the eyes are faster than I am)
            ok = jump != "never" and now - self.t0 > self.START
            self.still = self.still + dt if ok and moved < 1.0 and now > self.jump_till else 0.0
            if (x - before["best"]) * side > 1.5 * TILE: before["best"] = x; self.jumps = 0
            if self.still > .25 and self.jumps < 3:
                self.jump_till = now + .4; self.jumps += 1; self.still = 0.0; self.jumped = getattr(self, "jumped", 0) + 1
                self.rise_blocked = getattr(self, "rise_blocked", 0) + 1         # the fallback: the eyes did not see it, or the timing failed
            # 21 Dec: 3 jumps under a sand overhang gained nothing and I pressed on for 6 s more. Blocked is an outcome: say it now.
            if self.jumps >= 3 and self.still > 1.0: self.budget = 0.0; return {}
        self.last = (now, x)
        return {"legs": {"move": self.way, "jump": getattr(self, "jump_from", 0.0) <= now < self.jump_till}}

    def seen(self, L, before, way="east", tiles=10, until=None, jump="blocked", fight=None, leap=None, dark=None, leap_after=None, swim=None, cross=None, chase=None):
        if getattr(self, "refused", None): return False, self.refused
        ok, saw = self._seen(L, before, way, tiles, until, jump, fight, leap, dark, leap_after)
        saw += self._run_said()
        ok, saw = not_while_wet(L, ok, saw)
        P = getattr(L, "places", None)                  # what memory expected this way, and what came of it (core/places.py)
        if P:
            try: saw += P.report(self.way)
            except Exception: pass
        return ok, saw

    def _seen(self, L, before, way="east", tiles=10, until=None, jump="blocked", fight=None, leap=None, dark=None, leap_after=None):
        if not self.way: return False, "away from what? the side of the last hit was not read (no hit, or the land did not slide)"
        lf = getattr(self, "left", None)
        if lf:
            got = (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE
            return got - lf["back"] >= self.GAIN_MIN, (f"{got:+.1f} tiles {self.way} of {float(tiles):g} asked; ended: LEFT THE SURFACE: under a roof ({lf['say']}), "
                    f"open sky {lf['back']} tiles back {OPP[self.way]}. Not my route: back to the open sky, then over it")
        ob = getattr(self, "obst", None)
        if ob is not None and getattr(self, "wet_t", None) is None and (until is not None or ob[1] < float(tiles)):
            got = (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE
            what = self.OBST[ob[0]].format(n=max(0, round(ob[2] - got))) + f" ({ob[3]})" + (f"; {self.cross_no}" if ob[0] == "water" and getattr(self, "cross_no", None) else "")
            if not self.stopped: return False, f"{got:+.1f} tiles {self.way}; walking on to stand {ob[2] - ob[1]:g} tiles before {what}"
            said = (f"{got:+.1f} tiles {self.way} of {float(tiles):g} asked ({float(tiles) - got:.1f} short), standing, {self.presses} press(es); "
                    f"ended: {what}: stopped {ob[2] - ob[1]:g} tiles before it. Not ground: the caller decides (bridge, go round, another way)")
            if got < self.GAIN_MIN: return False, said.replace("; ended: ", "; NO GAIN, not done; stopped by: ", 1)
            return True, said
        if getattr(self, "expect_seen", None):
            k, d, why = self.expect_seen; got = (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE
            return False, f"{got:+.1f} tiles {self.way}; a {k.upper()} about {d} tiles ahead ({why}): stopped before it. The caller decides (bridge, go round, another way)"
        if getattr(self, "ahead", None):
            k, h, dx = self.ahead
            return False, (f"the last lit look shows a {k} of {h:+d} tiles {abs(dx)} tile(s) {self.way}: not run into; the caller decides "
                           "(dig, go round, another way)")
        side = 1 if self.way == "east" else -1; got = (L.body.x() - before["x"]) * side / TILE
        if getattr(self, "water_ahead", None) and getattr(self, "obst", None) is None and not getattr(self, "crossing", False):      # (a walk TO it: the obstacle branch above)
            return False, (f"{got:+.1f} tiles {self.way}; WATER about {self.water_ahead[0]} tiles ahead, {self.water_ahead[1]} tiles wide "
                           f"({self.water_ahead[2]}): stopped before it. Not ground: bridge it at the surface (blocks), or go round")
        if getattr(self, "no_way", None):
            wet, bub = water_now(L)
            return False, f"{got:+.1f} tiles {self.way}, {f'UNDER WATER ({bub} bubbles left)' if wet else 'IN WATER'}: {self.no_way}"
        if getattr(self, "back_out", False):
            wet, bub = water_now(L); w2 = wet_now(L)[0]
            return False, (f"{got:+.1f} tiles {self.way}; walked into water ({wet_say(self)}): "
                           + (f"STILL UNDER ({bub} bubbles): on the way back {OPP[self.way]}" if wet else
                              f"STILL IN WATER (the minimap): on the way back {OPP[self.way]}" if w2 is True else f"back out {OPP[self.way]}, the way I came")
                           + ". Not ground: bridge it or go round")
        if getattr(self, "wet_t", None) is not None:
            wet, bub = water_now(L)
            if wet: return False, f"{got:+.1f} tiles {self.way}, UNDER WATER ({bub} bubbles left): on the way out, a jump each time I stand"
            if wet_now(L)[0] is True: return False, f"{got:+.1f} tiles {self.way}, IN WATER ({wet_now(L)[1] or 'waist'} deep by the minimap): on the way out, a jump each time I stand"
            out = getattr(self, "out_t", None)
            dry = (f"out of water {L.clock() - out:.1f} s ago" if out is not None else "out of water")
            if until is None:
                there = got >= float(tiles)
                return there, f"{got:+.1f} tiles {self.way} by the sliding land; {dry} (was in it: {wet_say(self)})"
        if until:
            r = L.body.reading(until)
            if r.known and r.value: return True, f"'{until}' turned true after {got:+.1f} tiles {self.way}"
        there = (self.stopped and got >= float(tiles)) if self.precise and until is None else got >= float(tiles)
        u = getattr(self, "unseen", 0.0); there = there or bool(self.stopped and until is None and u <= self.COAST and got + u >= float(tiles))
        if self.stopped and not there and until is None and u: return False, (f"ENDED BY THE LEGS' COUNT, standing: {got:+.1f} tiles {self.way} by the sliding land, and at most {u:.1f} more with the "
                    f"key down while the land was not read (dark, or nothing to read by): {float(tiles):g} asked, {self.COAST:g} over at worst. My place is not known: look")
        return there, f"{got:+.1f} tiles {self.way} by the sliding land, {getattr(self, 'jumped', self.jumps)} jumps" + ((", IN THE AIR (falling)" if getattr(L, "fall_s", 0) >= getattr(L, "FALL_S", 9) else ", standing") + f", {self.presses} press(es)" if self.precise and until is None else "") + (" (blocked: 3 jumps, no gain)" if self.jumps >= 3 else "")


def view_now(L):
    """The newest view ahead (core/view.py live, world.World.view in the sims): body.view() through try/except; None = unknown."""
    f = getattr(L.body, "view", None)
    if not f: return None
    try: return f()
    except Exception: return None


class Explore(Go):
    """Walk a long stretch of cave one way in ONE call, never onto ground that was not lit when I stepped (21 Dec night, after the
    quiz: one step of mine costs 41 s of clock for 5.8 s of game; the player: "not enough torch ... violation of information
    principle"; their way, measured from their films: accept a dark screen, carry the torch in hand while moving in the dark (the
    Smart Select key held), drop a torch where it is really dark, none where it is lit).

        explore way=east|west [tiles=60] [trail=13] [things=1] [through=1]

    Legs: Go's (its jumps, its blocked count, its precise stop at N tiles), but only while the lit floor ahead (the view: core/view.py
    live, world.World.view in the sims; shifted by how far I went since it was read) is longer than my stopping way at this speed
    (BRAKE x speed + MARGIN): else the legs let go and I coast to a stand inside what was lit. Hand: once the light ahead ends in the
    dark ("dark" or "drop" within LIGHT_AT tiles) or the light on me falls toward the guard's limit, Smart Select is held for the rest
    of the call (the torch in hand: the dark guard lets walking through because I am lit), and every `trail` tiles walked so a use tap
    places a torch beside me (a trail back; never under water). It ends at once, standing, with the reason:
        done     tiles reached | water ahead at N | a pit deeper than 6 at N | a wall above my jump at N | the ground ahead stays
                 unlit with the torch in hand (unknown is not floor) | something stands out at (dx, dy) | blocked (3 jumps, no gain)
        no outcome  any named stop above with under GAIN_MIN (1) tile gained ("NO GAIN, not done; stopped by: ...") | a hit (the loop's orders take over) | fell into water (breath meter: swims back out first, as go) | the view
                 unreadable | out of time
    The result is what I read instead of a picture: "explore east: +34 tiles, 3 torch taps, 21 s; ended: water ahead at 5 tiles".
    NOT VALIDATED LIVE: the stand-ins and world.py's light (guesses) are all it has met.

    through=1 (24 Dec; my order to dig, off by default): the call PRESSES ON. In real caves a walk ends after 6-7 tiles at a wall and each
    ending cost me 35 s. A wall above my jump, three jumps with no gain or PRESS_S s with none is then dug by Tunnel's own motion, level, in
    this same call, a torch placed when the light on me falls; the walk goes on where the view shows a room (OPEN lit columns). It comes back
    for: a known thing newly in sight (the body's reading "in_sight", with where it is), water, a drop with no floor in sight, unlit ground,
    a hit, N tiles, its time, or nothing giving where it digs."""
    name, channels, priority, needs = "explore", ("legs", "hand", "pointer"), 3, ()     # 3: the hand is the torch's (above guard, pulse)
    expect = ("walks lit ground that way until N tiles or a named stop (water, pit, wall, unlit ground, a thing), standing at the end; "
              "never more than 3 tiles onto ground that was not lit when I stepped")
    weak = (Go.weak + "; the view is sight.py + scene.py (scene's ground held 15 of 19; a lit pit lip over a dark bottom may read as level "
            "where scene saw no drop); 'things' include text and flames I did not place; a torch tap is counted, not seen (the held "
            "torch's light hides the placed one); the light numbers of the sims are guesses (world.py)")
    BRAKE, MARGIN = .6, 1.0          # tiles of stopping way per tile/s of speed (Go.STOP .45 + a tick of reaction), + one tile
    LIGHT_AT = 6                     # the light ahead ends this near: bring light (hold Smart Select)
    LOW_LIT = .16                    # light on me under this (the guard's limit is .10): bring light (Descend.LOW_LIT)
    BACK_OUT = False                 # Explore turns back out of water itself (below)
    KEEP_OFF = 2.5                   # tiles kept off a seen water, pit or wall beyond my stopping way (sim 21 Dec night: at 1.0 I stood on a pit's lip)
    CAP, OLD = 5.0, .6               # tiles/s at most on uneven ground or on an old view; s after which a view is old (VIEW_EVERY .3 + its age)
    GAIN = 2.0                       # tiles/s my speed may still grow in a tick and the key's lag (world: 0 to full in .62 s)
    AIR = .6                         # s after a jump in which no torch is tapped (in the air nothing holds it in the world; live: unknown)
    LIGHT_WAIT = 1.5                 # s standing with the torch in hand before "the ground ahead stays unlit" ends the call
    VIEW_WAIT = 1.5                  # s with no view at all before "the view unreadable" ends it
    JUMP, DROP = 5, 6                # scene.JUMP; scene.step_ahead's pit
    rate = dict(expect=3.0, span=4.0, unit="tiles")
    GAIN_MIN = 1.0                   # tiles: less gained than this by a named stop is no gain (one unit, as loop._stalled counts it)
    PRESS_S, OPEN, PAST, SIGHT_EVERY = 2.5, 5, 3.0, .5      # through=: s with no tile gained = dig; lit columns that are a room to walk in, PAST tiles from where the dig began; s between asks for a known thing

    def before(self, L, way="east", tiles=60, trail=13, things=1, through=0, **_):
        b = Go.before(self, L, way=way, tiles=tiles)
        self.press = str(through) not in ("0", "", "None"); self.dig = None; self.digs = 0; self.kind = ""; self.known0 = self.lamp_x = None; self.sight_t = -9.0
        self.DROP = int(travel("floor_seen_deepest", 8)) if self.press else type(self).DROP      # a drop whose floor I see is walked down (the free fall is 25)
        self.rate = Tunnel.rate if self.press else type(self).rate
        self.budget = self.full = float(tiles) * (Tunnel.PER_TILE if self.press else .5) + 12.0; self.t_start = L.clock(); self.gain = (0.0, self.t_start)
        self.dark, self.dark_tiles, self.taps, self.tap_now, self.torch_x = False, 0.0, 0, False, []
        self.end = None; self.hit = False; self.braking = False; self.stand = 0; self.wait_t = None; self.noview_t = None
        self.last_ph = None; self.end_kept = None; self.hit_pending = False          # 24 Dec review: one Explore serves the whole loop; a call cut short while its end torch went down left these behind (TypeError in the next call)
        self.seen0 = None; self.cand = {}; self.prev_x = L.body.x(); self.speed = 0.0; self.stop_at = None; self.out_phase = False
        return b

    def progress(self, L, before, **_): return None if (self.braking or self.dark and self.wait_t is not None) else Go.progress(self, L, before, way=self.way)

    def on_hit(self, L, now):
        # 22 Dec rehearsal (seed 303, step 19): hit in the dark, the call ended at once, the guard took the hand: a BLACK look with
        # something beside me. Light first: the end torch goes down before the hit is told (about .7 s with the hand off the sword).
        if self.dark and getattr(self, "last_said", None) is None and getattr(self, "last_ph", None) is None and not self.end:
            wet, _b = water_now(L)
            if not wet: self.hit_pending = True; self.budget = (now - self.t_start) + 2.5; return
        self.hit = True; self.budget = 0.0

    def _got(self, L, before): return (L.body.x() - before["x"]) * (1 if self.way == "east" else -1) / TILE

    def _say_end(self, L, before, why):
        secs = L.clock() - self.t_start
        return f"explore {self.way}: {self._got(L, before):+.0f} tiles, {self.taps} torch tap(s), {secs:.0f} s" + (f", dug through {self.digs} time(s)" if self.digs else "") + f"; ended: {why}"

    def _things(self, v, moved):
        """New things in the view: not there at the start (the caller saw those), not within 1.5 tiles of a torch I placed, not on me,
        seen in two reads in a row at about the same place (by my place: x tiles). -> (dx, dy, what) or None."""
        side = 1 if self.way == "east" else -1; here = self.prev_x / TILE
        pts = [(round(here + e["dx"] - moved * side), round(e["dy"]), e.get("what", "?"), e["dx"], e["dy"]) for e in (v.get("things") or []) if abs(e["dx"]) > 1.5]
        if self.seen0 is None: self.seen0 = {(p[0], p[1]) for p in pts}; return None
        out = None; now = {}
        for X, Y, what, dx, dy in pts:
            if any(abs(X - (s[0] + o)) <= 1 and abs(Y - s[1]) <= 1 for s in self.seen0 for o in (-1, 0, 1)): continue
            if any(abs(X - tx) <= 1.5 for tx in self.torch_x): continue
            now[(X, Y)] = (what, dx, dy)
            if (X, Y) in self.cand and out is None: out = (dx, dy, what)
        self.cand = now; return out

    STEADY = .25                     # tiles my height may change over .3 s for a view to count (a view read in a jump or a fall is not used)

    def _steady(self, L, now, v):
        """The view only when I stood steady (by body.y(), the sliding land) around the time it was read: its heights are from my feet
        then (sim 21 Dec night: a view read mid-jump showed every column ahead as a wall). Else the last steady one."""
        ys = self.ys = [(t, y) for t, y in getattr(self, "ys", []) if now - t <= 2.0] + [(now, L.body.y())]
        if v is None: return getattr(self, "v_ok", None)
        if v is getattr(self, "v_seen", None): return getattr(self, "v_ok", None)
        self.v_seen = v; vt = v.get("t", now)
        near = [y for t, y in ys if vt - .3 <= t <= vt + .05]
        if near and max(near) - min(near) <= self.STEADY:
            if "y" not in v: v = dict(v, y=near[-1])
            self.v_ok = v
        return getattr(self, "v_ok", None)

    # 22 Dec rehearsal (seed 202, steps 4, 8, 11, 22): every explore that ended in the dark left me a BLACK look (the task over, the
    # guard took the hand back to the sword, the held torch gone) and cost a second 40 s step for one torch; and its trail taps
    # placed nothing (pointer ahead in the air; 2 taps, 0 torches). An ending is a decision point: it needs the picture. So when it
    # ends dark and dry, before the end is told: stand, point "beside" as place does, hold use LAST_PRESS s with Smart Select held,
    # and say in the result whether the light stayed once the hand let go. The trail taps aim "beside" the same way.
    LAST_AIM, LAST_PRESS, LAST_SETTLE = .16, .2, .35
    LAMP_NEAR = 4.0                  # tiles: a torch I placed on the way (through=) this near needs no second one at the end
    TORCH_LAG = .5                   # s from Smart Select's key to the torch in hand (.1-.45 on film, LightPulse): the aim lasts this long where the pick was in it

    def want(self, L, now, before, **kw):
        if not self.way: return {}
        if wet_gate(self, water_q(self, L, now), "explore"): return {}
        if getattr(self, "last_ph", None) is None:
            if getattr(self, "hit_pending", False) and not self.end:
                self.end = (False, self._say_end(L, before, "a hit (the loop's orders take over)")); c = {"legs": {}}
            else: c = (self._press_on if self.press else self._walk)(L, now, before, **kw)
            if not self.end or self.hit or not self.dark or getattr(self, "last_said", None) is not None: return c
            if self.lamp_x is not None and self._got(L, before) - self.lamp_x <= self.LAMP_NEAR: self.last_said = "my last torch lights where I stand"; self.end = (self.end[0], self.end[1] + "; " + self.last_said); return c
            wet, _b = water_now(L); wb = getattr(L.body, "water_below", None)
            if wet or wet_now(L)[0] is True or (wb and wb()): self.last_said = "no torch at the end (water)"; self.end = (self.end[0], self.end[1] + "; " + self.last_said); return c
            self.end_kept, self.end = self.end, None; self.last_ph, self.last_t = "aim", now
            self.budget = (now - self.t_start) + self.LAST_AIM + self.LAST_PRESS + self.LAST_SETTLE + .6
        aim = {"at": "beside", "toward": OPP[self.way], "far": False}; el = now - self.last_t
        if self.last_ph == "aim":
            if el >= (self.TORCH_LAG if self.dig else self.LAST_AIM): self.last_ph, self.last_t = "press", now
            return {"legs": {}, "hand": {"look": True}, "pointer": aim}
        if self.last_ph == "press":
            if el >= self.LAST_PRESS: self.last_ph, self.last_t = "settle", now
            return {"legs": {}, "hand": {"look": True, "use": True}, "pointer": aim}
        if el >= self.LAST_SETTLE and self.dig: self.last_ph = None            # a torch on the way through: dig on
        elif el >= self.LAST_SETTLE:                                           # the hand has let go: what light is left is the placed torch's
            d, l = L.body.light(); ok = l >= LIT
            self.last_said = f"a torch placed where I stand (light on me {l:.0%} with the hand off)" if ok else f"NO light where I stand with the hand off ({l:.0%}): the end torch did not hold; place one before reading the look"
            self.end = (self.end_kept[0], self.end_kept[1] + "; " + self.last_said); self.last_ph = None; self.budget = 0.0
        return {"legs": {}}

    def _pace(self, L, now):
        x = L.body.x(); side = 1 if self.way == "east" else -1
        step = (x - self.prev_x) * side / TILE; dt = max(1e-3, now - getattr(self, "t_prev", now - .1)); self.t_prev = now
        raw = abs(step) / dt; self.speed = max(raw, .5 * self.speed + .5 * raw); self.prev_x = x      # never under the last tick's
        return x, side, step

    def _ahead(self, L, v, x, side):
        """-> the view's columns ahead of where I am now, how many of them I can walk, what ends them (kind, tiles) or None."""
        moved = (x - v["x"]) * side / TILE
        dy = L.body.y() - v.get("y", L.body.y())                                # tiles I went down since it was read: the ground ahead rises by it
        A = [(c + int(round(dy))) if isinstance(c, int) else c for c in (__import__("view").ahead(v, self.way, moved) or [])]
        # each column against the one before it (from my feet): a rise over my jump is a wall, a drop over DROP a pit; a stair is walkable
        n, prev = 0, 0
        while n < len(A) and isinstance(A[n], int) and -self.DROP <= A[n] - prev <= self.JUMP: prev = A[n]; n += 1
        stop = None
        if n < len(A):
            c = A[n]
            k = c if not isinstance(c, int) else ("wall" if c - prev > self.JUMP else "deep")
            stop = (k, n + 1)                                                    # (what ends the lit floor, at how many tiles)
        return moved, A, n, stop

    def _need(self): return self.BRAKE * (self.speed + self.GAIN) + self.MARGIN if self.speed >= .5 else self.MARGIN + .5      # lit columns I need to stop inside them

    def _in_sight(self, L, now):
        """A known thing (the body's reading "in_sight": [{what, dx, dy}], dy down) that was not in sight when I was sent, or None."""
        if now - self.sight_t < self.SIGHT_EVERY: return None
        self.sight_t = now; r = L.body.reading("in_sight"); X, Y = L.body.x() / TILE, L.body.y()
        P = [(t, (X + t["dx"], Y + t["dy"])) for t in r.value] if r.known and r.value else []
        if self.known0 is None: self.known0 = [p for _, p in P]
        return next((t for t, p in P if all(math.dist(p, q) > 3 for q in self.known0)), None)

    def _press_on(self, L, now, before, tiles=60, **kw):
        """One tick of through=: the walk; where it ends at what a pick opens, Tunnel's motion, until the view shows a room again."""
        say = lambda ok, kind, why: (setattr(self, "kind", kind), setattr(self, "end", (ok, self._say_end(L, before, why))), setattr(self, "dig", None), setattr(self, "budget", 0.0), {})[-1]
        t = self._in_sight(L, now); got = self._got(L, before)
        if t and not self.end: return say(False, "known", f"IN SIGHT: {t['what']} at ({t['dx']:+.0f}, {t['dy']:+.0f}) tiles from me (east, down)")
        if got >= self.gain[0] + 1.0: self.gain = (got, now)
        q = water_q(self, L, now)
        if self.dig and (q["under"] or q["agreed"]): self.dig = None               # the walk's own way out of water
        if not self.dig:
            c = self._walk(L, now, before, tiles=tiles, **kw)
            if self.water_ahead and not self.end:                              # water far off (the minimap shows 20 tiles) is no end yet: on to KEEP before it
                if self.water_ahead[0] <= self.KEEP: return say(True, "water", f"water ahead at {self.water_ahead[0]} tiles ({self.water_ahead[2]})")
                self.water_ahead, self.budget = None, self.full
            stuck = not self.end and now - self.gain[1] >= self.PRESS_S and not self.braking and not self.out_phase
            wall = self.stop_at and self.stop_at[0] == "wall"                  # no need to stand before what I dig through
            if not (stuck or wall or self.end and self.kind in ("wall", "blocked")): return c
            self.dig = d = Tunnel(); self.dig0 = d.before(L, way=self.way, tiles=tiles); self.dig_x = got; self.digs += 1
            self.end = self.stop_at = self.ahead = self.last = self.wait_t = None; self.budget, self.kind, self.braking, self.dark, self.phase = self.full, "", False, True, "run"
            self.still, self.jumps, self.stand = 0.0, 0, 0; return {}
        x, side, step = self._pace(L, now); v = self._steady(L, now, view_now(L)); d = self.dig
        _, A, n, stop = self._ahead(L, v, x, side) if v else (0, [], 0, None); k = stop[0] if stop else None
        if got >= float(tiles): self.stopped = True; self.budget = 0.0; return {}
        if (got >= self.dig_x + self.PAST and k != "wall" and n >= self.OPEN
                or got >= self.dig_x + 1.0 and k in ("water", "deep", "drop") and n < self._need()):      # a room, or no floor behind what I dug: the walk's, torch in hand (where the dig began the walk has judged)
            self.dig = None; self.gain = (got, now); return {}
        if L.body.light()[1] < self.LOW_LIT:
            if self.lamp_x is not None and got < self.lamp_x + 1.0: return say(False, "dark", "no light where I dig: the torch did not hold, or none is left")
            self.lamp_x = got; self.taps += 1; self.end_kept, self.last_ph, self.last_t = None, "aim", now; return {}
        c = d.want(L, now, self.dig0, way=self.way, tiles=tiles)
        if d.stalled: _smart_miss(d, L); return say(False, "nothing gives", f"nothing gives: neither walk, jump nor dig gained a tile ({d.STALL:g} s with the pick on it: it does not break, or it is out of reach)")
        if d.water_ahead and d.water_ahead[0] <= self.KEEP: return say(True, "water", f"water ahead at {d.water_ahead[0]} tiles (sight and the minimap)")
        d.water_ahead, d.budget = None, self.full
        return c

    def _walk(self, L, now, before, way="east", tiles=60, trail=13, things=1, **_):
        x, side, step = self._pace(L, now)
        if self.end: return {}
        # under water (the breath meter) or waist deep (the minimap, WET_AGREE reads running): Go's swim out (_swim, back the way
        # I came: that ground was lit), then end. Go.want opens and closes the episode by the same witnesses.
        q = water_q(self, L, now); wet, bub = q["under"], q["bub"]
        if wet or q["agreed"] or self.out_phase:
            if not self.out_phase: self.out_phase, self.way0 = True, self.way; self.way = OPP[self.way0]
            c = Go.want(self, L, now, before, way=self.way, tiles=1e6)
            if getattr(self, "no_way", None):
                self.way = self.way0; self.end = (False, self._say_end(L, before, f"fell into water ({wet_say(self)}): {self.no_way}")); self.budget = 0.0; return {}
            if getattr(self, "out_t", None) is not None and self._dry(q) and now - self.out_t >= self.CLIMB + .3 and abs(getattr(L, "vy", 0.0)) <= 2.0:
                self.way = self.way0; self.end = (False, self._say_end(L, before, f"fell into water ({wet_say(self)}): swam back out the way I came"))
                self.budget = 0.0; return {}
            return c
        if self.dark and step > 0: self.dark_tiles += step
        hand = {"look": True} if self.dark else None
        if self.dark and self.dark_tiles >= float(trail) and not self.tap_now and now > self.jump_till + self.AIR:
            wb = getattr(L.body, "water_below", None)
            if not (wb and wb()):
                self.tap_now = True; self.taps += 1; self.dark_tiles = 0.0; self.torch_x.append(x / TILE)
        tapping = False
        if self.tap_now and hand:
            self.tap_n = getattr(self, "tap_n", 0) + 1; tapping = True
            if self.tap_n >= 2: hand = {"look": True, "use": True}            # tick 1: the pointer goes beside; ticks 2-3: use held
            if self.tap_n >= 3: self.tap_now = False; self.tap_n = 0
        cmd = {"hand": hand, "pointer": ({"at": "beside", "toward": OPP[self.way], "far": False} if tapping else {"toward": self.way, "far": False})} if hand else {}
        v = self._steady(L, now, view_now(L))
        if v is None:
            self.noview_t = self.noview_t if self.noview_t is not None else now
            if now - self.noview_t >= self.VIEW_WAIT: self.end = (False, self._say_end(L, before, "the view unreadable (no lit look to read): nothing walked on it")); self.budget = 0.0
            self.last = None; return {"hand": {"look": True}, "pointer": {"toward": self.way, "far": False}}   # 22 Dec rehearsal: no view yet is not "dark" (it dropped a torch every 13 tiles by day)
        self.noview_t = None; moved, A, n, stop = self._ahead(L, v, x, side)
        if not self.dark and ((stop and stop[0] in ("dark", "drop") and stop[1] <= self.LIGHT_AT) or L.body.light()[1] < self.LOW_LIT):
            self.dark = True; cmd = {"hand": {"look": True}, "pointer": {"toward": self.way, "far": False}}      # stays for the call
        if int(things) and self.stop_at is None:
            t = self._things(v, moved)
            if t: self.stop_at = ("thing", f"something stands out at ({t[0]:+.0f}, {t[1]:+.0f}) tiles from me: {t[2]}")
        # my stopping way: at a run, the speed I may have by the time the key is up; from a stand, a creep of one tick (sim 21 Dec
        # night, dim torches: standing 3-5 tiles off an unlit drop with a reach too short to show its floor; one tile off, it showed)
        need = self._need()
        if stop and stop[0] in ("water", "deep", "wall") and n < need + self.KEEP_OFF: need = max(need, n + 1.0)   # a seen hazard: kept off
        # sim 21 Dec night (rough floor, seed 8): a jump onto a step, then 9 t/s down a stair of 1-tile drops: in the air nothing slows
        # me, I coasted 10 tiles into a pool. On uneven lit ground, or on a view older than OLD s, no pressing above CAP tiles/s.
        hs = [0] + [h for h in A[:n] if isinstance(h, int)]
        rough = any(b - a <= -1 or b - a >= 2 for a, b in zip(hs, hs[1:]))
        if (rough or now - v.get("t", now) > self.OLD) and self.speed > self.CAP: need = max(need, n + 1.0)
        if self.stop_at is None and stop and stop[0] in ("water", "deep", "wall") and n < need + self.KEEP_OFF:
            self.stop_at = (stop[0], {"water": f"water ahead at {stop[1]} tiles", "deep": f"a pit deeper than {self.DROP} at {stop[1]} tiles",
                                      "wall": f"a wall above my jump at {stop[1]} tiles"}[stop[0]])
        if self.stop_at is not None or n < need:
            # brake: let go, coast to a stand inside the lit floor
            self.braking = True; self.last = None
            self.stand = self.stand + 1 if self.speed < .5 else 0
            if self.stand >= 2:
                if self.stop_at is not None:
                    said = self.stop_at[1]
                    if self.stop_at[0] != "thing" and stop and stop[0] == self.stop_at[0]: said = said.rsplit(" at ", 1)[0] + f" at {stop[1]} tiles (standing)"
                    self.kind = self.stop_at[0]; self.end = (True, self._say_end(L, before, said)); self.budget = 0.0; return cmd
                if stop and stop[0] in ("dark", "drop") and self.dark:
                    self.wait_t = self.wait_t if self.wait_t is not None else now
                    if now - self.wait_t >= self.LIGHT_WAIT:
                        if stop[0] == "drop":
                            L._emit("unlit drop", unit=self.name, way=self.way, distance=stop[1])
                        what = "a drop whose floor is not lit" if stop[0] == "drop" else "the ground"
                        self.end = (True, self._say_end(L, before, f"{what} at {stop[1]} tiles stays unlit with the torch in hand: unknown is not floor"))
                        self.budget = 0.0
            return cmd
        self.braking = False; self.wait_t = None
        if self.stand: self.t0 = now; self.stand = 0                     # from a stand: no needless jump (Go.START)
        c = dict(Go._want(self, L, now, before, way=self.way, tiles=tiles) or {})
        # sim 21 Dec night: creeping toward the end of my light read as "blocked" and Go jumped; mid-jump every column read as a wall.
        # The view says what is next: no jump unless the next column is a step up (1 is taken by walking) or unknown
        if c.get("legs") and A and isinstance(A[0], int) and A[0] <= 1 and not self.leap: c["legs"] = dict(c["legs"], jump=False); self.still = 0.0
        if getattr(self, "ahead", None):
            k, h, dx = self.ahead; self.kind = k; self.end = (True, self._say_end(L, before, f"the remembered look shows a {k} of {h:+d} tiles {abs(dx)} tile(s) ahead"))
        elif self.jumps >= 3 and self.still > 1.0:
            self.kind = "blocked"; self.end = (True, self._say_end(L, before, "blocked: 3 jumps, no gain (a wall I cannot jump, or something unseen)")); self.budget = 0.0
        c.update(cmd); return c

    def seen(self, L, before, way="east", tiles=60, trail=13, things=1, **_):
        if not self.way: return False, "explore needs way=east or west"
        if getattr(self, "refused", None): return False, self.refused
        if self.hit: return False, self._say_end(L, before, "a hit (the loop's orders take over)")
        if self.end:
            ok, saw = self.end
            # 22 Dec evening (rehearsal fault 5): explore said "done" at +0 tiles ("water ahead at 1", "a wall above my jump at 1") and
            # the same call was made again and again: a done is never "missed", so the 'missed before' lock (loop._end_task) never
            # fired. A task that gained nothing is not done: no outcome, "NO GAIN" with the reason it stopped; the lock then holds
            # the identical call until found(why).
            if ok and self._got(L, before) < self.GAIN_MIN:
                ok, saw = False, saw.replace("; ended: ", "; NO GAIN, not done; stopped by: ", 1)
            return not_while_wet(L, ok, saw)
        got = self._got(L, before)
        if self.stopped and got >= float(tiles): return not_while_wet(L, True, self._say_end(L, before, f"{tiles} tiles done"))
        return False, self._say_end(L, before, "out of time" if L.clock() >= self.t_start + self.budget - .05 else "still going")


class Ride(Task):
    """Hold the way while mounted (21 Dec night; units.mount puts me in a minecart: the wiki, NOT tried live): legs that way, no jump.
    Ends: done at N tiles by the sliding land; no outcome on a hit, on no gain for NOGAIN s (off the track, the cart stopped, a key
    the dark guard refused), on the breath meter (the wiki: water throws me off a mount)."""
    name, channels, priority, needs = "ride", ("legs",), 0, ()
    expect = "N tiles gained that way by the sliding land, the way key held, no jump"
    weak = ("the sliding land (player.Feel) refuses a slide over about 34 tiles/s: a cart at full speed reads short, and a long ride may "
            "end as 'no gain' while it goes on; at the end the key is let go and a cart coasts on (how it stops is not known); it rides "
            "into what it has not lit: the track is the only promise; walking keys are refused by the dark guard at key-down in the dark")
    NOGAIN, START = .8, 1.0          # s without half a tile gained = no gain; s from the start before that is judged
    def before(self, L, way="east", tiles=40):
        self.way = way if way in OPP else None; self.t0 = L.clock(); self.trail = []; self.why = None
        self.wet_run, self._wq, self.refused, self.gate_done = 0, None, None, False
        self.budget = float(tiles) / 10.0 + 4.0; return L.body.x()
    def on_hit(self, L, now): self.why = "a hit (the loop's orders take over)"; self.budget = 0.0
    def want(self, L, now, before, way="east", tiles=40):
        if not self.way or self.why: return {}
        q = water_q(self, L, now); wet, bub = q["under"], q["bub"]
        if wet_gate(self, q, "the ride"): return {}
        if wet: self.why = f"under water ({bub} bubbles left): off the mount, get out: {WAY_OUT}"; self.budget = 0.0; return {}
        if q["agreed"]: self.why = f"in water: {q['depth'] or 'waist'} deep by the minimap: off the mount, get out: {WAY_OUT}"; self.budget = 0.0; return {}
        x = L.body.x(); self.trail = [(t, v) for t, v in self.trail if now - t <= self.NOGAIN] + [(now, x)]
        side = 1 if self.way == "east" else -1
        if now - self.t0 >= self.START and now - self.trail[0][0] >= self.NOGAIN - .05 and (x - self.trail[0][1]) * side / TILE < .5:
            r = next((r["why"] for r in reversed(getattr(L.body, "refusals", [])) if r.get("channel") == "legs"), "")
            self.why = f"no gain for {self.NOGAIN} s (off the track, the cart stopped, or the key not taken{': ' + r if r else ''})"; self.budget = 0.0; return {}
        return {"legs": {"move": self.way, "jump": False}}
    def seen(self, L, before, way="east", tiles=40):
        if not self.way: return False, "ride needs way=east or west"
        if getattr(self, "refused", None): return False, self.refused
        got = (L.body.x() - before) * (1 if self.way == "east" else -1) / TILE; secs = max(.1, L.clock() - self.t0)
        if self.why: return False, f"ride {self.way}: {got:+.0f} tiles in {secs:.1f} s ({got / secs:.0f} tiles/s); ended: {self.why}"
        return not_while_wet(L, got >= float(tiles), f"ride {self.way}: {got:+.0f} tiles in {secs:.1f} s ({got / secs:.0f} tiles/s)")


class Select(Task):
    """The lowest rung of everything held in the hand, validated alone before anything is built on it (deaths 73, 74)."""
    name, channels, needs = "select", ("hand",), ("names",)
    expect, budget = "the slot that holds the named item is lit", 2.0
    weak = "'the slot that holds it' comes from the told bar names; lit is a reader that holds (38 of 42 on film)"
    def want(self, L, now, before, item="sword"): return {"hand": {"item": item, "use": False}}
    def seen(self, L, before, item="sword"):
        ok = L.body.lit_is(item); return ok is True, f"'{item}' lit: {ok}"


def _smart_miss(self, L):
    """A dig, descend or tunnel that had the smart cursor as on and got no outcome: what was kept about it is forgotten, so the
    next one looks for its box again (gamepad keeps 'seen on' across runs; this is its check by outcome)."""
    if getattr(self, "smart", None):
        f = getattr(L.body, "smart_forget", None)
        if f: f(f"{self.name}: no outcome with the smart cursor taken as on")


def hand_first(L, c):
    """A digger's legs go only while its hand HAS its tool this tick (deaths 93, 94): without it (not come yet, lost to the guard, the bar
    unread) walking is walking, into whatever is there. Legs that are defence pass."""
    if (c.get("legs") or {}).get("move") and not c["legs"].get("for") and L.body.lit_is(c["hand"]["item"]) is not True: c = {k: v for k, v in c.items() if k != "legs"}
    return c


class Dig(Task):
    name, channels, priority, needs, parts = "dig", ("hand", "pointer"), 0, ("names", "sight"), ("select",)
    on_miss = _smart_miss
    expect = "the patch just ahead of me that way changed (a block broke, or I sank and the view moved)"
    weak = "any change ahead counts (a creature passing, falling sand); how much broke is not read; smart cursor is confirmed once by its box"
    budget = 4.5                     # item to hand (about .5 s), smart cursor confirmed (about 1 s), then gamepad.dig_toward's 2.5 s

    # 20 Dec, first live dig (film claude_26): the smart cursor's box was looked for with the SWORD still in hand; the game draws
    # that box only for a tool. Order of the steps: the item to hand and seen lit, then the smart cursor confirmed, then the dig.
    def before(self, L, way="down", item="pick"):
        self.smart, self.patch0 = None, None; return None

    def want(self, L, now, before, way="down", item="pick"):
        if self.smart is None:
            if L.body.lit_is(item) is not True: return {"hand": {"item": item, "use": False}}
            self.smart = L.body.smart(way); self.patch0 = L.body.patch(way)
        if not self.smart: return {}
        return {"hand": {"item": item, "use": True}, "pointer": {"toward": way, "far": True}}

    def seen(self, L, before, way="down", item="pick"):
        if self.smart is None: return False, f"'{item}' never came to hand (not seen lit): no dig"
        if not self.smart: return False, f"smart cursor not confirmed on with '{item}' in hand: no dig ({getattr(getattr(L.body, 'hands', None), 'said', '')})"
        import units
        c = units.change(self.patch0, L.body.patch(way)); return c > CHANGED, f"the patch ahead ({way}) changed {c:.0f}"


class Descend(Task):
    """Go down N tiles by digging. Rewritten on the night of 20 Dec from the player's two notes on watching me:
    "you don't point it directly downwards and hold still. You sort of swing left and right. This actually slows you down", and
    "be mindful of standing between 2 bricks to dig down efficiently, not 3".
    So: the item to hand and seen lit, the smart cursor confirmed once (Dig's proven order); then my FOOTING is read from the
    smart cursor's box (units.footing): on three tiles I take one short step onto two; then the pointer goes STRAIGHT DOWN and stays
    there, my legs still. (Until then I pointed down, down_east, down_west in turn, believing that `down` takes one column: the
    drill pictures of 20 Dec show `down` alone sinking me a whole tile across my width, twice, and the side pointers taking wall
    tiles.) The sides are tried only when straight down has had no outcome for STALL seconds: then something holds an edge of me
    that the pointer does not reach. Its own prediction is the drop itself (body.y(): the land sliding up)."""
    name, channels, priority, needs, parts = "descend", ("legs", "hand", "pointer"), 0, ("names", "sight"), ("select",)
    on_miss = _smart_miss
    expect = "body.y() (tiles down by the sliding land) grew by at least N"
    weak = ("y is the land's slide: a jump or a knockback moves it too, a fall into a cave counts as going down; a change is the "
            "patch below or a drop, so a creature passing reads as a change; the footing is read only where the smart cursor's box "
            "is seen (not in the dark); the step onto two tiles is .2 s of a key, its length not measured live yet (read again after it); "
            "stone (up to 2.4 s a block) may need longer, and the game's tile damage may fade when I switch away")
    DIRS = ("down", "down_east", "down_west")
    SUB = .6                         # s between looks at the outcome (dirt broke in .4 s live, claude_30/31, slowed game)
    STALL = 2.5                      # s straight down with no change: only then the sides, once each
    PER_TILE, SETUP = 3.0, 1.5       # budget: 2 blocks a tile at .4-2.4 s each (3.0 s typical with misses) + item and smart cursor
    SETTLE, NUDGE, NUDGES = .3, .2, 2  # s for the box to show / s of one step sideways / steps at most (then dig as I stand)
    # 22 Dec night, 19:23:27-19:24:06 in sand (film claude_66 694.5 s): I stood 4 tiles down with one foot on a ledge while the hole
    # beside it went 16 deep: "down 22 of 52 changed" and the land's slide said +3.9, both TRUE. Two witnesses of going down disagreed
    # (the hole changes, my body does not sink) and nothing acted on it. Now: HANG s with HANG_CH changes below and no sinking of
    # RISE_S = I am not over my hole: a short step (HSTEP s) to one side, then the other, at most HSTEPS; said in the outcome.
    HANG, HANG_CH, HSTEP, HSTEPS, SINK = 3.0, 3, .2, 4, .5

    # The rate the loop checks: tiles sunk a second while digging. The player's hand: 0.9 (7 tiles in 7.8 s, copper pickaxe, dirt,
    # 21 Dec); my old left-right unit: 0.6-0.8. Under half of 0.9 over 6 s is "slow" (stone, a root, a missed column): longer than
    # this unit's own STALL check, which names a dead stop first and more exactly.
    rate = dict(expect=.9, span=6.0, unit="tiles down")

    def progress(self, L, before, **_): return (L.body.y() - before) if self.phase == "dig" and self.smart and not self.lighting else None

    # ---- its own light (21 Dec quiz: five stalls 8-18 tiles under the last torch, each the dark guard refusing the pick's click,
    # and I placed torches by hand in separate calls). The light round me is watched every tick; when it falls toward the guard's
    # blind limit (gamepad: dark share >= .5 and light on me < .10) a light is made BEFORE it is reached: the means is chosen by
    # means.choose("shaft", what the bar holds, hands busy) (a worn light needs the pilot; a torch is placed: select, one use tap
    # beside me, the pick back), then digging goes on. Never under water (no flame burns there: the dig stops first, below).
    LOW_DARK, LOW_LIT = .45, .16     # the trigger: a little before the guard's .5 / .10
    RETRY = 3.0                      # tiles further down before a light that did not raise the light is tried again
    GIVE_UP = 3                      # lights in a row that raised nothing: no more tries in this call (the guard's self-opening is next)
    LSEL, LGAP, LSETTLE = 2.0, .3, .3  # s: at most for the item to come to hand; after the tap; for the light to show

    def _light(self, L, now, item):
        """-> a command while a light is being made, else None (dig on)."""
        lg = self.lighting
        aim = lambda: {"at": "beside", "toward": lg["side"], "far": False}
        if lg is None:
            if self.light_off: return None
            dark, lit = L.body.light()
            if not (dark >= self.LOW_DARK and lit < self.LOW_LIT): return None
            y = L.body.y()
            if self.light_y is not None and self.light_failed and y - self.light_y < self.RETRY: return None
            names = self._owned(L)
            import means
            what, r = means.choose("shaft", names, dict(hands_busy=True, moving=True))
            if what != "use": self.light_off = f"no light I can make while digging ({r})"; return None
            if r["on"] != "place": self.light_off = f"'{r['name']}' ({r['on']}) is the means, and switching it on is the pilot's"; return None
            word = "torch" if r["name"] == "Placed Torch" else r["name"].lower()
            self.lighting = lg = dict(ph="sel", t=now, t0=now, word=word, before=lit, side="east" if self.lights % 2 == 0 else "west")
            self.light_y = y
        if lg["ph"] == "sel":
            if L.body.lit_is(lg["word"]) is True: lg["ph"], lg["t"] = "tap", now
            elif now - lg["t"] > self.LSEL: return self._light_end(L, now, item, f"'{lg['word']}' never came to hand")
            else: return {"hand": {"item": lg["word"], "use": False}, "pointer": aim()}
        if lg["ph"] == "tap":
            lg["ph"], lg["t"] = "gap", now
            return {"hand": {"item": lg["word"], "use": True}, "pointer": aim()}
        if lg["ph"] == "gap":
            if now - lg["t"] < self.LGAP: return {"hand": {"item": lg["word"], "use": False}, "pointer": aim()}
            lg["ph"], lg["t"] = "back", now
        if lg["ph"] == "back":
            if L.body.lit_is(item) is not True and now - lg["t"] <= self.LSEL: return {"hand": {"item": item, "use": False}}
            lg["ph"], lg["t"] = "settle", now
        if now - lg["t"] < self.LSETTLE: return {"hand": {"item": item, "use": False}}
        lit = L.body.light()[1]
        return self._light_end(L, now, item, None if lit > lg["before"] + .03 else f"light on me {lg['before']:.0%} -> {lit:.0%}")

    def _light_end(self, L, now, item, failed):
        lg, self.lighting = self.lighting, None
        self.budget += now - lg["t0"]; self.lights += 1
        if failed: self.light_failed += 1; self.light_said = failed
        else: self.light_failed = 0; self.placed += 1
        if self.light_failed >= self.GIVE_UP: self.light_off = f"{self.GIVE_UP} lights in a row raised nothing ({failed})"
        self.last_change = now
        if self.sub: self._start(L, now)
        return {"hand": {"item": item, "use": False}}

    def _owned(self, L):
        sf = getattr(L.body, "bar", None)
        names = list(sf.values()) if isinstance(sf, dict) and sf else []
        if not names:
            try:
                r = L.body.reading("names"); names = list(r.value.values()) if r.known and isinstance(r.value, dict) else []
            except Exception: names = []
        if not names and getattr(L.body, "slot_for", None) and L.body.slot_for("torch") is not None: names = ["Torch"]
        out = [str(n) for n in names]
        if any("torch" in n.lower() for n in out): out.append("Placed Torch")         # a torch on the bar can be placed
        return out

    def before(self, L, tiles=4, item="pick", cave=False):
        self.lighting, self.light_off, self.light_y, self.light_failed, self.light_said = None, None, None, 0, ""
        self.passage = None
        self.lights = self.placed = 0; self.wet = None
        self.smart, self.hit, self.i, self.sub = None, False, 0, None
        self.tried = {d: 0 for d in self.DIRS}; self.changed = {d: 0 for d in self.DIRS}
        self.last_change = None; self.stuck = False; self.unsure = self.toggled = self.untapped = False
        self.phase, self.t_foot, self.feet, self.nudges, self.nudge = "foot", None, [], 0, None      # nudge: (way, until)
        self.t_sink = self.y_sink = self.hstep = None; self.hang_ch = self.hang_all = 0; self.hsteps = []
        self.budget = self.SETUP + self.SETTLE + self.NUDGES * (self.NUDGE + self.SETTLE) + self.PER_TILE * float(tiles)
        return L.body.y()

    def on_hit(self, L, now): self.hit = True; self.budget = 0.0          # let go: the standing order decides

    def _start(self, L, now): d = self.DIRS[self.i]; self.sub = (d, now, L.body.patch(d), L.body.y()); self.tried[d] += 1

    def _foot(self, L, now, aim):
        """The footing phase: the pointer straight down, the tool in hand and NOT used, so the box shows where the tiles are."""
        if self.nudge:
            way, till = self.nudge
            if now < till - .02: return hand_first(L, {**aim, "legs": {"move": way, "jump": False}})          # .02: a tick landing ON the end is the end
            self.nudge = None; self.t_foot = now; return aim                # let go and stand before reading again
        if now - self.t_foot < self.SETTLE: return aim
        f = getattr(L.body, "footing", lambda: None)(); self.feet.append(f)
        if f and f["tiles"] == 3 and f.get("nudge") and self.nudges < self.NUDGES:
            self.nudges += 1; self.nudge = (f["nudge"], now + self.NUDGE); return hand_first(L, {**aim, "legs": {"move": f["nudge"], "jump": False}})
        self.phase = "dig"; self.last_change = now; self._start(L, now); return None

    def want(self, L, now, before, tiles=4, item="pick", cave=False):
        if self.hit or self.stuck or self.wet: return {}
        # 21 Dec quiz, 23:11: I dug on into a pool's floor and was stuck in my own water-filled shaft with 3 bubbles. Water is a stop,
        # at once: the breath meter (my head is under), or lit water seen right below my feet (before my head is under; the picture
        # shows it only where it is lit)
        wet, bub = water_now(L)
        if wet: self.wet = f"under water ({bub} bubbles left): stopped at {L.body.y() - before:+.1f} tiles"; self.budget = 0.0; return {}
        wb = getattr(L.body, "water_below", None)
        if wb and self.smart and wb():
            L._emit("water below", unit=self.name)
            self.wet = f"dug into water: stopped at {L.body.y() - before:+.1f} tiles (water seen right below my feet, my head above it)"
            self.budget = 0.0; return {}
        # Leave the previous room before accepting a new passage. Five lit
        # columns are enough to try Explore, which checks each step again.
        if cave and L.body.y() - before >= 12:
            view = view_now(L) or {}
            for side in ("E", "W"):
                floor = view.get(side, [])[:5]
                if len(floor) == 5 and all(type(v) is int and -2 <= v <= 2 for v in floor):
                    self.passage = "east" if side == "E" else "west"
                    L._emit("passage", unit=self.name, way=self.passage)
                    return {}
        if self.smart is None:
            if L.body.lit_is(item) is not True: return {"hand": {"item": item, "use": False}}
            self.smart = L.body.smart("down"); self.t_foot = now
            # 21 Dec, fourth window: the box was under my feet (on), and the detector took sand 5 tiles off for it; in the dark it
            # sees none. The box's check cannot tell everywhere, so the dig finds out: with the pointer FAR only the smart cursor
            # breaks anything. Nothing breaks -> ONE tap of the toggle and again; then the outcome has said which it was.
            if not self.smart:
                self.smart = self.unsure = True
                L._emit("gate override", unit="descend", why="smart cursor's box not confirmed: digging to find out (no outcome: one tap of its toggle, then again)", owner="descend")
        if not self.smart: self.budget = 0.0; return {}
        if self.phase == "foot":
            c = self._foot(L, now, {"hand": {"item": item, "use": False}, "pointer": {"toward": "down", "far": True}})
            if c is not None: return c
        c = self._light(L, now, item)
        if c is not None: return c
        d, t0, p0, y0 = self.sub
        dig = {"hand": {"item": item, "use": True}, "pointer": {"toward": d, "far": True}}
        if self.hstep:                                                                   # off the ledge: a short step, digging on
            if now < self.hstep[1] - .02: return hand_first(L, {**dig, "legs": {"move": self.hstep[0], "jump": False}})
            self.hstep = None
        if self.t_sink is None: self.t_sink, self.y_sink = now, L.body.y()
        if now - t0 >= self.SUB:
            import units
            ch = units.change(p0, L.body.patch(d)) > CHANGED
            if L.body.y() - self.y_sink >= self.SINK: self.t_sink, self.y_sink, self.hang_ch = now, L.body.y(), 0
            elif ch: self.hang_ch += 1; self.hang_all += 1
            if now - self.t_sink >= self.HANG and self.hang_ch >= self.HANG_CH and len(self.hsteps) < self.HSTEPS:
                side = ("west", "east")[len(self.hsteps) % 2]; self.hsteps.append(side)
                self.hstep = (side, now + self.HSTEP); self.t_sink, self.hang_ch = now, 0; self.last_change = now
                L._emit("descend off a ledge", unit="descend", why=f"the hole below changed while I did not sink for {self.HANG:g} s: a step {side}", owner="descend")
                self._start(L, now); return hand_first(L, {**dig, "legs": {"move": side, "jump": False}})
            if ch or L.body.y() - y0 >= .25:
                self.changed[d] += 1; self.last_change = now; self.i = 0                 # an outcome: straight down again
            elif d == "down":
                if now - self.last_change >= self.STALL: self.i = 1                      # no outcome straight down: the sides, once each
            else: self.i = (self.i + 1) % len(self.DIRS)                                 # this side gave nothing: the other, then down again
            if now - self.last_change >= self.STALL + 2 * self.SUB and all(self.tried.values()):
                if self.unsure and not self.toggled and not sum(self.changed.values()) and L.body.smart_tap("descend: nothing broke with the box unconfirmed"):
                    self.toggled = True; self.last_change = now; self.i = 0; self.tried = {d: 0 for d in self.DIRS}
                    self.budget += self.STALL + 3 * self.SUB
                else: self.stuck = True; self.budget = 0.0; return {}
            self._start(L, now); d = self.sub[0]
        return {"hand": {"item": item, "use": True}, "pointer": {"toward": d, "far": True}}

    def ledge_said(self):
        st = getattr(self, "hsteps", [])
        if not st and not getattr(self, "hang_all", 0): return ""
        return (f"; the hole below changed {self.hang_all} time(s) while I did not sink (the dig and my body disagree: one foot on a ledge)"
                + (f", stepped {', '.join(st)}" if st else ""))

    def footing_said(self):
        if not self.feet: return "footing not read"
        say = lambda f: "box not seen" if not f else f"{f['tiles']} tiles (edges {f['edges']} px from my centre)"
        return "footing: " + " -> ".join(say(f) for f in self.feet) + (f", {self.nudges} step(s) sideways" if self.nudges else "")

    def light_said_(self):
        n = getattr(self, "placed", 0); k = getattr(self, "lights", 0)
        t = f"lights made {n}" + (f" of {k} tried" if k != n else "")
        if getattr(self, "light_off", None): t += f"; no more lights: {self.light_off}"
        return t

    def seen(self, L, before, tiles=4, item="pick", cave=False):
        got = L.body.y() - before
        if getattr(self, "wet", None): return False, self.wet + f"; {self.light_said_()}"
        if self.passage:
            return True, f"{got:+.1f} tiles down, lit passage {self.passage}"
        if got >= float(tiles):
            if getattr(self, "unsure", False): L.body.smart_proved("descend sank with the pointer far" + (" after one tap of the toggle (it had been off)" if self.toggled else ""))
            return True, (f"{got:+.1f} tiles down by the sliding land{self.ledge_said()}; {self.footing_said()}; sides used {self.tried['down_east'] + self.tried['down_west']} time(s); {self.light_said_()}"
                          + ((", smart cursor found OFF by the dig, turned on" if self.toggled else ", smart cursor found on by the dig") if getattr(self, "unsure", False) else ""))
        if getattr(self, "toggled", False) and not getattr(self, "untapped", False) and (self.stuck or self.hit):
            self.untapped = True; L.body.smart_tap("descend: nothing broke after the tap either: tapped back")       # the state as I found it
        if self.hit: return False, f"a hit at {got:+.1f} tiles down: let go (the standing order decides)"
        if self.smart is None: return False, f"'{item}' never came to hand (not seen lit): no dig"
        if not self.smart: return False, f"smart cursor not confirmed on with '{item}' in hand: no dig ({getattr(getattr(L.body, 'hands', None), 'said', '')})"
        per = ", ".join(f"{d} {self.changed[d]} of {self.tried[d]} changed" for d in self.DIRS)
        lead = f"nothing changed straight down for {self.STALL} s, nor to either side" if self.stuck else "out of time"
        return False, (f"{got:+.1f} of {tiles} tiles down{self.ledge_said()}; {lead} ({per}); {self.footing_said()}; {self.light_said_()}: a tree on the block, stone needing longer, "
                       "out of reach, or the dark guard refusing the pick (look at the refusals); not told apart: look at the picture")


class Heal(Task):
    """20 Dec, death 77: 13 s standing at 5 life with mushrooms in the bag. The game's own Quick Heal (the key bound to QuickHeal in
    the selected profile; refused when none is bound) tapped once; the guard has the hand back the tick after."""
    name, channels, priority, needs = "heal", ("hand",), 3, ("life", "key:QuickHeal")      # above guard (1) and light_pulse (2)
    defends = True
    expect, budget = "life rises by at least 5 within 1.5 s of the key", 1.5
    weak = ("life only: a heal and a hit in the same 1.5 s cancel out; the cause of no rise is not told apart (nothing that heals "
            "in the bag, the game's healing cooldown, the key not taken)")
    TAP, RISE = .25, 5.0             # held for two ticks, counted from the first tick that asks for it

    def before(self, L):
        self.t0 = L.clock(); self.t1 = None; r = L.body.reading("life"); return r.value if r.known else None

    # 20 Dec, live (36 -> 36): the key was held in 0 of 10 ticks. The .1 s window ran from before(), and the first tick came later
    # than that: the key was never pressed. The window now starts at the first want().
    def want(self, L, now, before):
        if self.t1 is None: self.t1 = now
        return {"hand": {"press": "QuickHeal", "for": "defence", "why": "heal"}} if now - self.t1 < self.TAP else {}

    def seen(self, L, before):
        r = L.body.reading("life"); now = r.value if r.known else None
        if before is None or now is None: return False, f"life unread (before {before}, now {now})"
        if now >= before + self.RISE: return True, f"life {before:.0f} -> {now:.0f}"
        return False, (f"life {before:.0f} -> {now:.0f} (not +{self.RISE:.0f}): nothing that heals in the bag, the game's healing "
                       "cooldown still running, or the key not taken; not told apart: look at the bag and the buffs")


class Tunnel(Go):
    """Walk one way while digging the way I point (20 Dec: 16 tiles down my own shaft with no rope; the player: "point far in a
    direction and hold use to dig that way"). Its own legs (_legs: a digger's, since 22 Dec night) and Go's prediction (tiles gained that way by the sliding land), plus
    Dig's proven order for the hand: the tool to hand and seen lit, the smart cursor confirmed once, the pointer far along `aim`
    (a way of bodies.WAYXY, e.g. up_east for a stair up; default: the way I walk)."""
    name, channels, priority, needs, parts = "tunnel", ("legs", "hand", "pointer"), 0, ("names", "sight"), ("select",)
    on_miss = _smart_miss
    precise = False
    expect = ("N tiles gained that way by the sliding land, AND it was a tunnel: something stopped me and I got on past it (a block "
              "broke), at a digging pace, and my depth is what the aim says (level: kept; up / down: that way, at most 2 for each tile on)")
    weak = (Go.weak + "; a broken block is read as 'stood, then got on': a creature in my way that dies reads the same; the depth is the "
            "land's slide (body.y); a block that cannot be dug (a tree on it) shows as no outcome; FREE and HELD are from 2 real and 4 "
            "false tunnels on film (21 Dec), with the Copper and Iron Pickaxe in dirt: a faster pick may need them again")
    # 21 Dec, Journey window: "done" three times and none was a tunnel: twice I walked over open ground with the pick out, once the
    # jump (blocked 0.25 s, which in a tunnel is just digging) was flight with the Journey wings and took me out of the shaft.
    HELD, STEP = .3, .3              # s standing with use held = stopped by something / tiles gained past that place = through it
    FREE = 2.0                       # tiles a second from the first dig tick: faster than this is walking, not digging (see weak)
    STALL = 7.0                      # s with no STEP gained while digging: something here does not break (21 Dec: 34 s under a palm)
    LEVEL = 1.5                      # tiles my depth may differ on a level aim (a step, the land's slide's own drift)
    SLOPE = 2.0                      # tiles up (or down) for each tile on that a stair may make (a hillside climbed after it came out)
    PER_TILE = 2.5                   # s a tile: about 3 blocks of my height at .4-.8 s each (dirt, live 20 Dec), with misses
    rate = dict(expect=.4, span=8.0, unit="tiles")      # 1 / PER_TILE; under half of it over 8 s is "slow"
    # 22 Dec night (film claude_66 19:28:55-19:30:13, four stair calls +2.6/+1.4/+6.0/+1.0 tiles, each "blocked: 3 jumps, no gain"):
    # the legs were Go's, and Go's "3 jumps and no gain = blocked" is a WALKER's stop: in a stair, standing while a riser is dug is the
    # work itself. Go's other walker stops (a remembered drop or a '-9' in the view ahead, a wall or pit in the remembered scene) are
    # "floor ends / wall ahead": a digger goes through what is ahead, so none of them apply here (19:25:18, my own sand shaft's wall read
    # as a drop stopped a stair at 0.0 tiles). The digger's own stops: nothing gives where I dig (TURN / STALL), water ahead, a hit.
    TURN = 5.0                       # s DUG on an up aim (_digging) with no tile gained and no rise: nothing changes where I dig: the next try
    RISE = .5                        # tiles up that count as the stair's progress (a riser climbed)
    JUMP_AFTER = 1.0                 # s standing on the aim straight UP before a short jump (the hole over my head); never "blocked".
    # On a sideways-up aim no jump: a riser of 1 is climbed by the legs alone (the game's auto-step), and a jump moves the box and starts
    # the block's damage again (stand-in shaft, shaft_test.py: with a jump after .5 s standing the first riser took 5 s, not 2)
    OPEN_S, OUT_RISE = .6, 1.0       # out: after rising OUT_RISE, OPEN_S s at walking pace (> FREE) = open ground, nothing in my way
    OPEN_TILES = 2.5                 # ... and at least this far in that time: a riser climbed gives 1 tile, never this

    def aims(self, aim):
        """The aims a stair tries in turn when nothing changes where it digs: the asked one, then straight up. Never the other side
        (23 Dec 15:09, film claude_85: sent east, the third aim walked me 41 tiles west out of the cave): that is the caller's choice."""
        return [aim, "up"] if aim.startswith("up_") else [aim]

    def progress(self, L, before, **kw):
        if not self.smart: return None
        g = Go.progress(self, L, before, **kw)
        if g is None or not self.aim.startswith("up") or getattr(self, "y0", None) is None: return g
        return g + max(0.0, self.y0 - L.body.y())                            # a stair's work is rise as well as way

    def before(self, L, way="east", tiles=10, aim=None, item="pick", jump="blocked", fight=None, until=None, smart=None):
        self.aim = aim or way
        # a jump is for a step up. On a level or downward aim standing still is digging, not being blocked: no jump unless asked
        # (jump="always-blocked" is not a setting: pass jump="blocked" with an up aim, the default there)
        self.jmode = jump if self.aim.startswith("up") else "never"
        b = Go.before(self, L, way=way, tiles=tiles, until=until, jump=self.jmode, fight=fight)
        self.plan = self.aims(self.aim); self.ai, self.turned = 0, []
        self.smart = None; self.budget = 4.0 + self.PER_TILE * float(tiles) + self.TURN * (len(self.plan) - 1)
        self.y0 = self.t_dig = self.x_dig = None; self.stood, self.mark, self.through, self.t_seen = 0.0, None, 0, None
        self.stalled = self.unsure = self.toggled = self.tapped = False       # toggled: the smart cursor is not as I found it; tapped: on this aim
        self.ytop, self.trail, self.out, self.sunk, self.jump_till = None, [], None, None, -9.0; self.nothing = None
        return b

    def _digging(self, L):
        """Was I digging on this aim since the last tick: use asked for with the pointer on the aim (what the loop applied), and its button
        down? (The time counts from when that command was given, t_seen in want(), not from its tick's start.)"""
        c = getattr(L.body, "last_cmd", None)
        if c is None: return True                                              # a stand-in that does not keep it
        if not (c.get("hand") or {}).get("use") or (c.get("pointer") or {}).get("toward") != self.aim: return False
        k, held = (getattr(L.body, "keys", None) or {}).get("MouseLeft"), getattr(L.body, "held", None)
        return k is None or held is None or k in held                          # refused (the dark guard, a slot not lit): not digging

    def _next_try(self, L, lim):
        """Nothing changed where I dug for `lim` s: the smart cursor's other state on this same aim (only while its state is not confirmed
        and nothing has broken), then the next aim. False when none is left."""
        x = L.body.x() * (1 if self.way == "east" else -1) / TILE - self.x_dig; old = self.aim
        if self.unsure and not self.tapped and not self.through and L.body.smart_tap("tunnel: nothing broke with the box unconfirmed"):
            self.tapped, self.toggled = True, not self.toggled; self.budget += lim; to = "the smart cursor's toggle tapped, the same aim"
        elif self.ai + 1 < len(self.plan): self.ai += 1; self.aim = to = self.plan[self.ai]; self.tapped = False
        else: return False
        self.turned.append(f"{old} gave nothing for {lim:g} s at {x:+.1f} {self.way}, {L.body.y() - self.y0:+.1f} down -> {to}")
        L._emit("tunnel turned", unit="tunnel", why=self.turned[-1], owner="tunnel")
        self.stood, self.trail = 0.0, []; return True

    def _evidence(self, L, now):
        """Each dig tick: was I stopped (HELD s without gaining) and then STEP tiles past that place? One block (or column) broke.
        On an up aim a rise of RISE is progress too, and OPEN_S s at walking pace after rising is "out" (open ground)."""
        side = 1 if self.way == "east" else -1; x = L.body.x() * side / TILE; y = L.body.y()
        if self.t_dig is None: self.t_dig, self.x_dig, self.y0, self.mark, self.t_seen, self.ytop = now, x, y, x, now, y; return
        dt, self.t_seen = now - self.t_seen, now
        up = self.aim.startswith("up")
        # 23 Dec (film claude_87: 23 tiles down a cave slope at 15:44, off the ledge to the pond's floor at 16:02): with nothing solid in
        # reach the legs carry me through open space, and that went down. Down is against an up aim: end now, not at the last tile.
        if up and y - self.y0 > self.LEVEL: self.sunk = (y - self.y0, x - self.x_dig); self.budget = 0.0; return
        # 23 Dec (deaths 92-93, film claude_89 17:24:18): at a cave mouth nothing solid was in reach, the legs ran 25 tiles into the dark,
        # and the depth above comes from the sliding land, which the dark does not show. A stair that has neither risen nor broken a
        # block after OPEN_TILES of way is not a stair: end while I can still see where I am.
        if up and not self.through and self.y0 - y < self.RISE and x - self.x_dig >= self.OPEN_TILES:
            self.nothing = x - self.x_dig; self.budget = 0.0; return
        if x > self.mark + self.STEP:
            if self.stood >= self.HELD: self.through += 1
            self.mark, self.stood = x, 0.0
        elif up and y < self.ytop - self.RISE and abs(getattr(L, "vy", 0.0)) < 1.0:     # landed higher (a jump's top is not a rise)
            self.ytop, self.stood = y, 0.0
        elif now >= getattr(self, "fight_till", -9) and self._digging(L): self.stood += dt      # backing off or standing to fight is not digging
        if up:
            self.trail = [p for p in self.trail if now - p[0] <= self.OPEN_S] + [(now, x, y)]
            t0, x0, y0 = self.trail[0]
            if self.y0 - y >= self.OUT_RISE and now - t0 >= self.OPEN_S - .15 and x - x0 >= self.OPEN_TILES and (x - x0) / max(.1, now - t0) > self.FREE and abs(y - y0) <= self.RISE:
                self.out = (self.y0 - y, x - self.x_dig, (x - x0) / max(.1, now - t0)); self.budget = 0.0; return
        lim = self.TURN if up else self.STALL
        if self.stood >= lim and not self._next_try(L, lim):
            self.stalled = True; self.budget = 0.0                             # say so now, not after the whole budget
            if self.toggled: L.body.smart_tap("tunnel: nothing broke after the tap either: tapped back")            # the state as I found it

    def _legs(self, L, now):
        """A digger's legs: on along the way, a short jump after JUMP_AFTER s standing on the aim straight up; after a hit Go's back-off and
        stand; water ahead (sight and the minimap agree) is the one thing seen ahead that ends it. Never Go's walker stops."""
        if now < getattr(self, "back_till", -9): return {"legs": {"move": OPP[self.way], "jump": False, "for": "defence", "why": "back out of touch after a hit, the way I dug"}}
        if now < getattr(self, "fight_till", -9): return {}
        v = view_now(L)
        if v and v.get("t") != getattr(self, "wet_read", None):
            self.wet_read = v.get("t"); import view
            w = view.water_ahead(v, self.way, (L.body.x() - v.get("x", L.body.x())) * (1 if self.way == "east" else -1) / TILE)
            if w and w[0] == "agree": self.water_ahead = (round(w[1]), w[2], w[3]); self.budget = 0.0; return {}
        if self.aim == "up" and self.jmode != "never" and self.stood >= self.JUMP_AFTER and now > self.jump_till + .3:
            self.jump_till = now + .4; self.jumped = getattr(self, "jumped", 0) + 1
        return {"legs": {"move": self.way, "jump": now < self.jump_till}}

    def want(self, L, now, before, way="east", tiles=10, aim=None, item="pick", jump="blocked", fight=None, until=None, smart=None):
        if self.smart is None:
            if L.body.lit_is(item) is not True: return {"hand": {"item": item, "use": False}}
            # smart="reason": the caller says it is on and why (logged), for where its box cannot be seen: in the dark the box
            # is not found (live, 21:15), and it was confirmed on and dug 8 tiles one run earlier with no toggle since
            if smart: self.smart = True; L._emit("gate override", unit="tunnel", why=f"smart cursor taken as on: {smart}", owner="the caller")
            else: self.smart = L.body.smart(self.aim)
            if not self.smart:                    # as Descend (21 Dec): the box cannot tell everywhere; the dig finds out
                self.smart = self.unsure = True
                L._emit("gate override", unit="tunnel", why="smart cursor's box not confirmed: digging to find out (no outcome: one tap of its toggle, then again)", owner="tunnel")
            self.t0 = now
        if not self.smart: self.budget = 0.0; return {}                 # say so now, not after the whole budget (39 s live)
        if self.way: self._evidence(L, now)
        if getattr(self, "out", None) or self.budget <= 0: return {"hand": {"item": item, "use": False}}
        w = self._legs(L, now) if self.way else {}
        # 23 Dec 15:09: the smart cursor's check blocks 2.9 s inside this tick and was counted as digging: the asked aim got 2.3 s of its 5
        if self.way: self.t_seen = max(now, L.clock())
        w["hand"] = {"item": item, "use": True}; w["pointer"] = {"toward": self.aim, "far": True}; return hand_first(L, w)

    def seen(self, L, before, way="east", tiles=10, aim=None, item="pick", jump="blocked", fight=None, until=None, smart=None):
        if self.smart is None: return False, f"'{item}' never came to hand (not seen lit): no tunnel"
        if not self.smart: return False, f"smart cursor not confirmed on with '{item}' in hand: no tunnel ({getattr(getattr(L.body, 'hands', None), 'said', '')})"
        tn = ("; turned: " + "; ".join(self.turned)) if getattr(self, "turned", None) else ""
        if getattr(self, "out", None):
            r, g, p = self.out
            return True, (f"OUT, standing on open ground: rose {r:.1f} tiles, {g:+.1f} tiles {self.way}, then {self.OPEN_S:g} s at {p:.1f} tiles/s "
                          f"(walking pace, nothing in my way); {self.through} time(s) stopped then through" + tn)
        if getattr(self, "nothing", None):
            return False, (f"NOTHING TO DIG on aim '{self.aim}': {self.nothing:+.1f} tiles {self.way} with no block broken and no rise: nothing solid "
                           "is in reach of the pick from this floor. NOT a stair. Look: rise to the rock first (blocks), or start where it is in reach" + tn)
        if getattr(self, "sunk", None):
            d, g = self.sunk
            return False, (f"WENT DOWN on aim '{self.aim}': depth {d:+.1f} tiles over {g:+.1f} {self.way}, "
                           + ("nothing solid was in reach where I dug: I walked through open space with the pick out" if not self.through else
                              f"after {self.through} time(s) stopped then through: past those nothing solid was in reach") + ": NOT a stair. Look: the way up from here is not this" + tn)
        ok, saw = Go.seen(self, L, before, way=way, tiles=tiles, until=until, jump=self.jmode, fight=fight)
        if getattr(self, "stalled", False) and not ok:
            lim = self.TURN if self.aim.startswith("up") else self.STALL
            return False, saw + (f"; stopped at {L.body.x() * (1 if self.way == 'east' else -1) / TILE - self.x_dig:+.1f} tiles {self.way}, {L.body.y() - self.y0:+.1f} down: nothing changed where I dug (no tile gained, no rise) for {lim:g} s "
                                 f"on the last aim '{self.aim}' ({self.through} time(s) through before that){tn}: a block here does not break "
                                 "(a tree or a cactus stands on it: knowledge/blocks.md; or it needs a better pick); not told apart: look at the picture")
        if not ok or self.t_dig is None: return ok and self.t_dig is not None, saw
        side = 1 if self.way == "east" else -1; got = L.body.x() * side / TILE - self.x_dig
        secs = max(.1, (self.t_seen or self.t_dig) - self.t_dig); pace = got / secs; dy = L.body.y() - self.y0          # + is down
        saw += f"; {self.through} time(s) stopped then through, {pace:.1f} tiles/s digging, depth {dy:+.1f}"
        # 21 Dec, fourth window: a stair that came out on a hillside and climbed it rose 12.1 tiles over 8.3 east; my first bound
        # (no further than N) called that a miss. A slope of 2 in 1 is allowed; what an up aim must not do is sink.
        if self.aim.startswith("up"): deep = -self.SLOPE * float(tiles) - self.LEVEL <= dy <= self.LEVEL
        elif self.aim.startswith("down"): deep = -self.LEVEL <= dy <= self.SLOPE * float(tiles) + self.LEVEL
        else: deep = abs(dy) <= self.LEVEL
        if not deep:
            self.budget = 0.0; return False, saw + f": NOT a tunnel: my depth changed {dy:+.1f} tiles on aim '{self.aim}' (level: within {self.LEVEL:g}; up or down: that way, at most {self.SLOPE:g} for each tile on). A fall, or flight: with wings the jump key flies"
        if self.through < 1 or pace > self.FREE:
            self.budget = 0.0; return False, saw + (": NOT a tunnel: nothing stopped me" if self.through < 1 else f": NOT a tunnel: faster than digging ({self.FREE:g} tiles/s)") + \
                " (I walked through open space with the pick out)"
        if self.unsure: L.body.smart_proved("tunnel dug with the pointer far" + (" after one tap of the toggle (it had been off)" if self.toggled else ""))
        return True, saw + ((", smart cursor found OFF by the dig, turned on" if self.toggled else ", smart cursor found on by the dig") if self.unsure else "") + tn


class Place(Task):
    """Put something down: a torch, or a block (21 Dec night, scenario shaft_at_dusk, 30 seeds: sword alone 30 of 30, sword + my
    light pulse 2 of 30: the pulse and the sword share one hand. A torch PLACED once lights and gives the hand back; a block over a
    shaft keeps walkers out). Nothing here is validated live.

        item  "torch" or a block's bar name ("dirt", ...): found on the bar by its told names (body.slot_for / the "names" reading)
        at    (dx, dy) tiles from my feet's centre (the tile holding that point; my body covers dx -1..1, dy 0..3), a list of them
              (one tap each, in order), or a word: "beside" = the spot at head height next to a wall nearest me (the game's smart
              cursor picks it: the pointer is sent with the word); "roof" = the 2-wide opening over my head, (-1, 3) then (0, 3)
        back  the item the hand returns to (default: what the hand was asked to hold the tick before I started)

    The hand selects the item and it is seen lit, the pointer goes on the tile, ONE use tap (one tick, ~.1 s) per thing, GAP s
    between taps, then the hand back to `back` and seen lit, SETTLE s, then the prediction is judged. A miss is tried ONCE more
    (the whole round again); never a third time. Not on the bar: no keys at all, ended at once with "not done"."""
    name, channels, priority, needs, parts = "place", ("hand", "pointer"), 3, ("names",), ("select",)   # above guard and light_pulse: the hand is lent for ~1-2 s
    expect = ("torch: the bright share round me is up (at least LIT, and above what it was before) AFTER the hand is back on the old item; "
              "block: the picture patch toward the tile changed (units.change > CHANGED)")
    weak = ("torch: brightness only (holds.LIT): by day, beside another torch or in a lit cave there is nothing to add, so it is 'not "
            "confirmed', not 'missed'; a torch that fell, or one placed out of my light radius, are not told apart from none. "
            "block: no reader knows a block (no map, the bar's count has no reader: readers.LOOK_ONLY 'counts'); the patch is a "
            "picture: in the dark a placed block shows nothing (not confirmed), and a creature passing changes it too. "
            "The pointer on a TILE is not a command the live body has (bodies.LoopBody points only along a way: 'toward'); "
            "placing reach is not measured (4 tiles, a placeholder); which spot the smart cursor picks for 'beside' is not read")
    TAP, GAP, SETTLE, SEL = .1, .3, .3, .6   # s: the use tap (CLAUDE.md: keys ~.1 s); between taps (placeholder, > the world's
    #                                          place time); light settles (LightPulse.SETTLE); an item to hand (world select .45 + a tick)

    @staticmethod
    def targets(at):
        if at == "roof": return [(-1, 3), (0, 3)]
        if at == "beside": return ["beside"]
        if isinstance(at, (list, tuple)) and len(at) == 2 and all(isinstance(v, (int, float)) for v in at): return [tuple(at)]
        return [tuple(a) if isinstance(a, (list, tuple)) else a for a in (at or [])]

    @staticmethod
    def way_of(t):
        """The way the patch (and the live pointer) looks for a target: up for a roof, else the side of it."""
        if t == "beside": return None
        dx, dy = t
        return "up" if dy >= 3 else "down" if dy < 0 else ("east" if dx >= 0 else "west")

    def on_bar(self, L, item):
        sf = getattr(L.body, "slot_for", None)
        if sf: return sf(item) is not None, None
        try: r = L.body.reading("names")
        except Exception: return None, "the bar's names unreadable"
        if not r.known or not isinstance(r.value, dict): return None, "the bar's names unknown"
        return any(item.lower() in str(v).lower() for v in r.value.values()), None

    def before(self, L, item="torch", at="beside", back=None):
        self.tg = self.targets(at); self.torch = item.lower() == "torch"
        self.back = back or (L.body.last_cmd.get("hand") or {}).get("item")
        if self.back == item: self.back = None
        self.refused, self.ok, self.said, self.tries = None, False, "", 1
        on, why = self.on_bar(L, item)
        if on is not True: self.refused = f"not done: '{item}' is not on the bar ({why or 'by its told names'}): no key pressed"
        if self.torch and water_now(L)[0]:                           # 21 Dec quiz: torches tried in the lake (22:55) and the pool (23:11)
            self.refused = f"under water: no torch burns here; get out first: {WAY_OUT} (no key pressed)"
        if not self.tg: self.refused = f"not done: no tile named by at={at!r}: no key pressed"
        self.ways = sorted({w for t in self.tg for w in ((self.way_of(t),) if t != "beside" else ("east", "west")) if w})
        self._round(None)
        self.budget = 0.0 if self.refused else 2 * (2 * self.SEL + len(self.tg) * (self.TAP + self.GAP) + self.SETTLE) + .5
        return dict(light=L.body.light()[1], dark=L.body.light()[0], patch={w: L.body.patch(w) for w in ([] if self.torch else self.ways)})

    def _round(self, now):
        self.phase, self.i, self.t_ph = "select", 0, now

    def _aim(self, t):
        if t == "beside": return {"at": "beside", "toward": "east", "far": False}
        return {"at": list(t), "toward": self.way_of(t) if self.way_of(t) != "up" else "up", "far": False}

    def want(self, L, now, before, item="torch", at="beside", back=None):
        if self.refused or self.ok or self.phase == "end": return {}
        if self.t_ph is None: self.t_ph = now
        if self.phase == "select":
            if L.body.lit_is(item) is True: self.phase, self.t_ph = "tap", now
            else: return {"hand": {"item": item, "use": False}, "pointer": self._aim(self.tg[self.i])}
        if self.phase == "tap":                                         # one tick of use: one thing
            self.phase, self.t_ph = "gap", now
            return {"hand": {"item": item, "use": True}, "pointer": self._aim(self.tg[self.i])}
        if self.phase == "gap":
            if now - self.t_ph < self.GAP: return {"hand": {"item": item, "use": False}, "pointer": self._aim(self.tg[self.i])}
            self.i += 1
            if self.i < len(self.tg): self.phase, self.t_ph = "tap", now; return self.want(L, now, before, item, at, back)
            self.phase, self.t_ph = "back", now
        if self.phase == "back":
            if self.back and L.body.lit_is(self.back) is not True: return {"hand": {"item": self.back, "use": False}}
            self.phase, self.t_ph = "settle", now
        if self.phase == "settle":
            if now - self.t_ph < self.SETTLE: return {"hand": {"item": self.back, "use": False}} if self.back else {}
            self.ok, self.said = self.judge(L, before, item)
            if not self.ok:
                if self.tries < 2 and not self.said.startswith("not confirmed"):
                    self.tries += 1; self._round(now); self.said += " (trying once more)"
                else: self.phase = "end"; self.budget = 0.0           # say so now, not after the budget
        return {"hand": {"item": self.back, "use": False}} if self.back else {}

    def judge(self, L, before, item):
        if self.torch:
            b0, b1 = before["light"], L.body.light()[1]; d0, d1 = before.get("dark", 0.0), L.body.light()[0]
            # 22 Dec rehearsal: in a tunnel with 16 % light on me and 61 % of the view black, a torch for the dark AHEAD was "already
            # lit". Light on me is not light where I am going. The torch is judged by what it adds to the whole view as well.
            if d0 - d1 >= DARK_GAIN: return True, f"dark share of the view {d0:.0%} -> {d1:.0%} (light on me {b0:.0%} -> {b1:.0%}) with the hand back on '{self.back}'"
            if b0 >= LIT and d0 < DARK_MUCH: return False, f"not confirmed: already lit before ({b0:.0%} round me): a placed torch adds nothing my senses read"
            if b1 >= LIT and b1 > b0 + .01: return True, f"bright share round me {b0:.0%} -> {b1:.0%} with the hand back on '{self.back}'"
            return False, f"bright share round me {b0:.0%} -> {b1:.0%} with the hand back on '{self.back}': no torch lights me (no wall in reach, too far, or not placed)"
        import units
        ch = {w: units.change(before["patch"][w], L.body.patch(w)) for w in self.ways}
        txt = ", ".join(f"{w} {c:.0f}" for w, c in ch.items())
        if any(c > CHANGED for c in ch.values()): return True, f"the patch toward it changed ({txt}): something is there now"
        return False, (f"not confirmed: the patch toward it did not change ({txt}); no sense reads a placed block (dark, or not placed: "
                       "not told apart)")

    def seen(self, L, before, item="torch", at="beside", back=None):
        if self.refused: return False, self.refused
        if self.ok: return True, self.said + (" (second try)" if self.tries > 1 else "")
        if self.said: return False, self.said
        return False, f"{self.phase} (thing {self.i + 1} of {len(self.tg)}, try {self.tries}): '{item}' " + ("never came to hand" if self.phase == "select" else "placed, not yet judged")


class Ladder(Place):
    """Straight up on platforms (23 Dec, the user: platforms, not solid blocks). From where I stand a column of platforms goes up through my
    own body with Place's hand: a platform is laid where I stand, the first touches the floor under me, each next one the one below. Then
    jump held, no move key: up through them, down onto the highest. Again until `up` tiles, or until a rise does not come.

        up     tiles to rise        item   a platform's name or a word of it on the bar
    Ends: "LADDER: standing N tiles up" (done); "LADDER ENDED: standing N tiles up; ..." with what was seen."""
    name, channels, priority, parts = "ladder", ("legs", "hand", "pointer"), 0, ("select",)      # 0, as bridge: the guard has the hand while harm is near
    expect = "after each jump I stand as many tiles higher as platforms were laid"
    weak = "judged by my own height alone (the land's slide): where the land is not read a true rise is not seen; one platform that did not take shortens the rise; a roof overhead is not looked for"
    LEAN = (.15, .5)                 # s of the jump with the way key held: about 1.5 tiles sideways, onto a column 2 wide
    ROWS, HOLD, AIR, HAND_S = 5, .6, 1.0, 5.0      # tiles a round (the usual reach up; my jump is 6.12); s jump held; s until I am down again; s for the item to come

    def before(self, L, up=5, item="Wood Platform", back=None, way="west"):
        # 23 Dec 18:40, first live use: 5 clicks in my own tile laid nothing, 3 beside me were laid. The column stands beside me, 2 wide,
        # on the side `way`, and the jump leans into it (a platform is no wall from the side).
        self.up, self.got, self.t_hand, self.side = float(up), 0.0, None, (1 if way == "east" else -1)
        word = next((n for n in bar_names(L).values() if str(item).lower() in n.lower()), str(item))
        b = Place.before(self, L, item=word, at=self._rows(), back=back); self.word, self.end = word, None
        if not self.refused and "platform" not in word.lower(): self.refused = f"not done: '{word}' is no platform: a solid block cannot be laid where I stand (no key pressed)"
        self.budget = 0.0 if self.refused else self.HAND_S + math.ceil(self.up / self.ROWS) * (self.ROWS * (self.TAP + self.GAP + .1) + 4.0)
        return dict(b, y=L.body.y())

    def _rows(self):
        # whole rounds only (live 18:47 and the stand-in agree): after a round of 2 rows the jump's top is 4 over the column, the longer fall
        # carries the lean past it and I come down beside it. A ladder may end up to ROWS - 1 over what was asked.
        self.nrows = self.ROWS
        return [(self.side * d, r + .5) for r in range(-1, self.nrows) for d in (1.5, 2.5)]      # from the row I stand on (it joins my floor) upward

    def _end(self, ok, words):
        self.end = (ok, f"{'LADDER' if ok else 'LADDER ENDED'}: standing {self.got:.0f} tiles up{words}"); self.budget = 0.0; return {}

    def want(self, L, now, before, up=5, item="Wood Platform", back=None, way="west"):
        if self.refused or self.end: return {}
        hand = {"item": self.word, "use": False}; y = L.body.y()
        if self.phase in ("select", "tap", "gap"):
            if self.t_hand is None or L.body.lit_is(self.word) is True: self.t_hand = now
            elif now - self.t_hand > self.HAND_S: return self._end(False, f"; '{self.word}' did not come to hand in {self.HAND_S:.0f} s")
            else: self.phase = "select"                              # another has the hand: this tile again when it is back
            if not (self.phase == "gap" and now - self.t_ph >= self.GAP and self.i + 1 >= len(self.tg)): return Place.want(self, L, now, before, self.word)
            self.phase, self.t_ph, self.yb, self.y_was, self.t_still = "jump", now, y, y, now
        if abs(y - self.y_was) > .1: self.y_was, self.t_still = y, now
        if now - self.t_ph < self.HOLD: return {"hand": hand, "legs": {"move": way if self.LEAN[0] <= now - self.t_ph < self.LEAN[1] else None, "jump": True}}
        if now - self.t_ph < self.AIR or now - self.t_still < .3 and now - self.t_ph < 2.5: return {"hand": hand, "legs": {"move": None, "jump": False}}
        rose, n = self.yb - y, self.nrows; self.got = before["y"] - y
        if self.got >= self.up - .5: return self._end(True, "")
        if rose < n - .6:
            read = getattr(L.body, "land_read", lambda: True)()
            return self._end(False, f" of {self.up:.0f}; {n} rows of platforms clicked, a rise of {n} expected, {rose:+.1f} seen" + ("" if read else " (the land is not read here: I may stand higher)"))
        self.tg = self._rows(); self._round(now); return {"hand": hand}

    def seen(self, L, before, up=5, item="Wood Platform", back=None, way="west"):
        if self.refused: return False, self.refused
        return self.end or (False, f"BUDGET: LADDER ENDED: standing {before['y'] - L.body.y():.0f} tiles up, at {self.phase}")


def bar_names(L):
    """{slot: name} of the bar as told to the loop or read (the body's own bar first), {} when unknown."""
    b = getattr(L.body, "bar", None)
    try: b = b() if callable(b) else b
    except Exception: b = None
    if not b:
        try: r = L.body.reading("names"); b = r.value if r.known and isinstance(r.value, dict) else {}
        except Exception: b = {}
    return {str(k): str(v) for k, v in b.items() if v}


def placeable(name):
    """-> ("place" | "keep" | None, why) for a name on the bar, by knowledge/placeables.json and falling_blocks.json."""
    import re
    S, n = _store("placeables.json"), str(name or "").strip()
    hit = lambda k: next((e for e in S.get(k, []) if re.search(e["match"], n, re.I)), None)
    if any(n.lower() == b["name"].lower() for b in _store("falling_blocks.json").get("blocks", [])): return None, "it falls when nothing holds it (knowledge/falling_blocks.json)"
    e = hit("not")
    if e: return None, e["why"]
    e = hit("keep")
    if e: return "keep", e["why"]
    return ("place", "") if hit("place") else (None, "not known as placeable floor (knowledge/placeables.json)")


def tile_patch(L, at):
    """The picture of one tile (dx, dy from my feet's centre, as the pointer's "at"), a little under its top edge: there a block and a platform
    both show. (23 Dec, film player_10 at 2660 s, a level row of Wood Platforms against the empty tiles over and under it: the tile's middle
    differs by 2-13, under CHANGED; here by 16-38. A platform is only the top 5 px or so of its tile.)"""
    f = getattr(L.body, "tile_patch", None)
    if f: return f(*at)
    import units
    return units.patch(L.body, units.ME[0] + (float(at[0]) + .5) * units.TILE, units.FEET - (float(at[1]) + .75) * units.TILE, 3)


class Bridge(Go):
    """A floor over water, laid as I go (23 Dec: the walk east stopped at a lake 42 tiles wide, too wide to walk under; death 86; the
    player: "why not platforms? in case you want to fish later?"). Standing at the floor's end I lay the row of tiles at my feet's level
    outward, one click a tile, each touching the last; look which tiles changed; walk to about 2 tiles before the row's end; again.

        way    east | west     item  a word or name on the bar (default: the most plentiful placeable thing that is not on the keep
        rise   1 = a stair up a lip higher than my jump: from under a roof back to the open sky first, room for one step a column, two
               tiles a step, up, the last few tiles jumped: "top reached" | "NO LIP" | "NO ROOM"; tiles= the most steps
        With no water ahead the row goes over a hole with no floor in view: "far side reached"; with tiles=, over any fall ahead.
        It walks to the floor's end itself (_edge), never past the last block it saw laid unless ground at the row's own level is seen
        beyond it (_lands; 23 Dec, film claude_88 16:55:39: a lake read 4 wide for 18 "was" bridged by 5 blocks, 8 over the water, and I
        walked off their end). A far side lower than that, or never in view: level blocks up to tiles=, then "WALKWAY LAID", standing on it.
        tiles  at most this many tiles of row (default 200)          list of knowledge/placeables.json; counts by the reading "counts")
        have   how many I carry, when I read it from the slot (no reader of mine reads a slot's count)

    The reach is found by outcome: the farthest tile that took. Ends, each by its words: "far bank reached" (done); "NOT ENOUGH BLOCKS"
    (before any key: the far bank in view and the told count too small; with tiles= I go anyway); "OUT OF BLOCKS"; "FELL IN"; "NOT PLACED"
    (a tile did not appear twice in a row); "BUDGET"; "WALKWAY LAID" (tiles= laid: done)."""
    name, channels, priority, needs, parts = "bridge", ("legs", "hand", "pointer"), 0, ("names", "sight"), ("select",)      # 0, as tunnel: a guard yields the hand while no harm is near, and has it back when one is
    expect = "each clicked tile of the row changes in the picture; the row meets the far bank (the minimap shows no water before its end) and I stand on the bank, dry"
    weak = ("a tile is judged by its picture's change (CHANGED): a creature or a cloud passing there changes it too, and an unlit row shows nothing; where the water is comes from the "
            "minimap alone (none = refused); an empty stack and a click not taken look the same unless the count was told; block swap may replace a ground tile at the row's start")
    rate = dict(expect=.6, span=10.0, unit="tiles")
    budget_why = "the water's width by the first look, waits for the hand, or a hit"
    pause = 0.0
    CLICK, UP = .15, .1              # s: use held on a tile (live 23 Dec: .15 took 3 of 3 on empty tiles), then up: over .25 together (use time 15 ticks: the wiki)
    PARK_S = .3                      # s: the pointer away from the row before the picture of it is judged (its icon hangs over the tiles)
    PARK = (0, 7)                    # the tile over my head where the pointer waits
    BATCH = 6                        # tiles laid between two judgements while the reach is still unknown
    BACK_OFF = 1.5                   # tiles from the last laid tile's aimed point to my centre when I stop: its end is 1.5-2.5 ahead
    NEAR = 14.0                      # tiles: water farther than this is walked to first (go), not bridged from here
    FELL = 1.5                       # tiles lower than the row = off it
    LAND = 2                         # tiles: ground this little under the row's level is stepped onto; lower is no far side
    STAND = 2.5                      # tiles from my centre to the floor's end when I lay the first tile
    PER = CLICK + UP + 1.1           # s a tile: the click, and a share of the looks and short walks (usual reach: about 3 tiles a stand)
    DEFAULT = 200

    def before(self, L, way="east", item=None, tiles=None, have=None, rise=None, dark=None):
        self.way = way if way in OPP else None; self.sd = 1 if way == "east" else -1
        self.cap = float(tiles or self.DEFAULT); self.partial = tiles is not None
        self.refused = self.end = self.say_expect = None; self.placed = self.misses = self.bad = self.stands = 0; self.why_miss = ""
        self.front = self.floor_end = self.reach = self.far = None; self.creeps = 0; self.lost_t = 0.0; self.t_last = None
        self.st, self.t_st, self.pics, self.aims, self.i = "select", None, {}, [], 0
        self.t0 = L.clock(); self.gate_done = False; self.wet_run = 0; self._wq = None; self.t_first = self.t_end = None
        self.item, self.n = None, None; self.budget = 0.0; self.y0 = L.body.y(); x = L.body.x(); b = dict(x=x, best=x); self.x0 = x * self.sd / TILE
        if dark:                                     # as go's dark=: the caller's reason opens the logged 5 s hatch (out from under a roof)
            try: L.body.allow_dark(5.0, "emergency named by the caller: " + str(dark))
            except Exception: pass
        self.rise = bool(rise); self.kind = "stair" if rise else None      # else "water" or "gap", by what is ahead
        self.steps, self.backs, self.N, self.H = 0, 0, 0, None; self.p0 = self.face = self.line = self.prof = None; self.solid = False
        if not self.way: self.refused = "way= east or west"; return b
        bar = bar_names(L); cnt = {}
        try:
            r = L.body.reading("counts")
            if r.known and isinstance(r.value, dict): cnt = {str(k): v for k, v in r.value.items()}
        except Exception: pass
        amount = lambda s, n: cnt.get(s, cnt.get(n))
        if item:
            s = next((s for s, n in sorted(bar.items(), key=lambda e: int(e[0])) if str(item).lower() in n.lower()), None)
            if s is None: self.refused = f"NO BLOCKS: '{item}' is not on the bar by its names {bar or '(unknown)'}"; return b
            ok, why = placeable(bar[s])
            if not ok: self.refused = f"NO BLOCKS: '{bar[s]}' is no floor: {why}"; return b
        else:
            good = [(s, n) for s, n in bar.items() if placeable(n)[0] == "place"]
            if not good: self.refused = f"NO BLOCKS: nothing placeable that is not kept on the bar {bar or '(unknown)'} (knowledge/placeables.json)"; return b
            s, _ = min(good, key=lambda e: (-(amount(*e) or 0), int(e[0])))
        self.item, self.n = bar[s], have if have is not None else amount(s, bar[s])
        self.budget = self.LOOK_S + 1.0; return b

    LOOK_S = 1.5                     # s: the view (read every .3 s) may not be there on the first tick

    def _expect(self, L, now):
        """Before the first key: the water that way, what it needs, what I have -> "wait" | "end" | "go"."""
        if self.rise:
            if view_now(L) is None and now - self.t0 < self.LOOK_S: return "wait"
            self.say_expect = "a stair up the lip ahead"; self.budget = 25.0; return "go"
        fb = self._water_at(L)
        if fb is None or fb[0] > self.NEAR and self.kind is None:
            g = self._gap_at(L)
            if g and g[0] <= self.NEAR: fb, self.kind = g, "gap"
        if fb is None and self.partial:                              # a walkway of tiles= blocks over whatever is below the floor's end
            d = self._edge(L)
            if d is not None: fb, self.kind = (d, 1, False), "gap"
        if fb is None:
            if now - self.t0 < self.LOOK_S: return "wait"
            self.refused = "NO WATER and no hole seen that way: nothing to bridge"; return "end"
        self.kind = self.kind or "water"; thing, bank = ("water", "far bank") if self.kind == "water" else ("hole", "far side")
        if fb[0] > self.NEAR: self.refused = f"the {thing} is {fb[0]:.0f} tiles away: walk to it first (go way={self.way})"; return "end"
        need = fb[1] + 2
        self.say_expect = (f"{thing} from {fb[0]:.0f} tiles {self.way}, " + (f"{fb[1]} wide, the {bank} in view: about {need} blocks" if fb[2] else f"at least {fb[1]} wide, no {bank} in view: blocks needed unknown")
                           + f"; I lay '{self.item}', " + (f"{int(self.n)} of them" if self.n is not None else "count not told (have=N)"))
        if fb[2] and self.n is not None and self.n < need and not self.partial:
            self.refused = f"NOT ENOUGH BLOCKS: {self.say_expect}. No key pressed; tiles=N lays a part anyway"; return "end"
        self.budget = 15.0 + self.PER * min(self.cap, need if fb[2] else self.cap, self.n if self.n is not None else 1e9)
        try: L._emit("bridge expects", unit=self.name, seen=self.say_expect + f"; at most {self.budget:.0f} s")
        except Exception: pass
        return "go"

    # places along my way in tiles, from where the body's x was 0: X(L) mine, front the aimed point of the last tile laid
    def X(self, L): return L.body.x() * self.sd / TILE
    def at(self, k):
        if isinstance(k, tuple): return ((k[0] - .5) if self.sd > 0 else -(k[0] + .5), k[1])          # (tiles to the aimed point, row over my feet)
        return (k if self.sd > 0 else -(k + 1), -1)

    def _gap_at(self, L): return gap_at(L, self.way)

    def _water_at(self, L, fb=None):
        if self.kind == "gap":
            if fb is None: fb = self._gap_at(L)
        elif fb is None:
            v = view_now(L); fb = far_bank(v, self.way, self.X(L) - (v or {}).get("x", L.body.x()) * self.sd / TILE) if v else None
        if fb and fb[2] and not (self.kind == "gap" and self.far is not None): self.far = self.X(L) + fb[0] - .5 + fb[1]         # where the far bank begins
        return fb

    def progress(self, L, before, **_): return None if self.st == "back" else self.placed + max(0.0, self.X(L) - self.x0)

    def on_hit(self, L, now):                   # thrown perhaps: look again from where I stand; the guard has the hand while harm is near
        self.budget += 5.0; self._go("park", now)

    def _go(self, st, now): self.st, self.t_st = st, now

    def _done(self, ok, words): self.end = (ok, words); self.budget = 0.0; return {}

    def _start_walk(self, L, now, to, whole=False):
        x = self.X(L)                    # a run of 3-9 tiles from a stand overshoots by up to 2 (the stop is measured at full speed): by presses, a leg at a time
        self.to = to if whole or not self.REACH < to - x < 9.0 else x + self.REACH - .2; self.phase, self.stopped, self.presses, self.calm, self.vlast = "start", False, 0, 0, None
        self.t0, self.last, self.still = now, None, 0.0; self.walk0 = L.body.x(); self.x_gain, self.t_gain, self.jump_t = self.X(L), now, -9.0; self._go("walk", now)

    def _fell(self, L, now):
        """Under by the breath meter; or wet by the minimap AND lower than where I began: my own height tells a fall. (23 Dec, film
        claude_87 at 851 and 1052 s: on a ledge at the waterline the first tiles lay, I had not moved, and the minimap's late "waist" ended
        it as fallen, twice; the tiles left there, uncounted, then roofed the ledge I was to climb out by.)"""
        q = water_q(self, L, now); low = L.body.y() - self.y0
        return bool(q["under"]) or (q["agreed"] and low > self.FELL)

    def want(self, L, now, before, way="east", item=None, tiles=None, have=None, rise=None, dark=None):
        if self.refused or self.end: self.budget = 0.0; return {}
        q = water_q(self, L, now)
        if wet_gate(self, q, "the bridge"): return {}
        if self._fell(L, now): return self._done(False, "FELL IN: in water")
        if self.say_expect is None:
            r = self._expect(L, now)
            if r != "go": self.budget = 0.0 if r == "end" else self.budget; return {}
        if self.t_st is None: self.t_st = now
        dt = 0.0 if self.t_last is None else now - self.t_last; self.t_last = now
        hand = {"item": self.item.lower(), "use": False}; park = {"at": list(self.PARK), "toward": "up", "far": False}
        idle = {"hand": hand, "pointer": park}
        if self.front is not None and self.st != "over" and L.body.y() - self.y0 > self.FELL + 1.0 and getattr(L, "vy", 0.0) < 1.0:
            return self._done(False, f"OFF THE ROW: {L.body.y() - self.y0:.1f} tiles lower")
        if self.st == "back": return dict(idle, **self._back(L, now))
        if self.st in ("walk", "over"): w = self._walk(L, now); return dict(idle, **w) if self.end is None else {}
        if L.body.lit_is(self.item.lower()) is not True:                # the item not in hand (not yet, or the guard has it): nothing is laid, nothing judged
            self.budget += dt; self.lost_t += dt
            if self.st != "select": self._go("park", now)
            if self.lost_t > 20: return self._done(False, f"'{self.item}' never came to hand (20 s)")
            return idle
        if self.st == "select": self._go("park", now)
        if self.st == "park":
            if now - self.t_st < self.PARK_S: return idle
            if self.front is None: self.y0 = L.body.y()
            return (self._plan_stair if self.rise else self._plan)(L, now, idle)
        if self.st == "lay":
            el = now - self.t_st
            if el >= self.CLICK + self.UP - .01:
                self.i += 1; self.t_st = now; el = 0.0
                if self.i >= len(self.aims): self._go("judge", now); return idle
            return {"hand": dict(hand, use=el < self.CLICK - .01), "pointer": {"at": list(self.at(self.aims[self.i])), "toward": self.way, "far": False}}
        if self.st == "judge":
            if now - self.t_st < self.PARK_S: return idle
            (self._judge_stair if self.rise else self._judge)(L, now)
            return idle if self.end is None else {}
        return idle

    def _plan(self, L, now, idle):
        """Standing, the item in hand, the pointer off the row: end, walk, or lay the next tiles."""
        x = self.X(L); fb = self._water_at(L); self._profile(L, now)
        if self.front is not None:
            if self._lands(L): return self._over(L, now) or idle
            if self.placed >= self.cap:
                if self.front - x > self.BACK_OFF + .6 and self.bad < 2: self._start_walk(L, now, self.front - self.BACK_OFF); return idle
                return self._done(True, "WALKWAY LAID, standing at its end")
            if self.far is not None and self.front >= self.far - .5: self.far = None     # the far bank was not there: a lower one, or a misread width
        elif self._nearer(L, now, fb): return idle
        if self.n is not None and self.placed >= self.n: return self._done(False, "OUT OF BLOCKS")
        k0 = self._floor_ends(L, fb) if self.front is None else max(0, math.ceil(self.front - x) - 1)
        if self.front is not None:
            to = self.front - self.BACK_OFF
            room = (self.reach + 1 - (self.front - x)) if self.reach is not None else 9
            if room < 2.5 and to - x > .4: self._start_walk(L, now, to); return idle
        last = k0 + self.BATCH - 1 if self.reach is None else max(k0 + 1, self.reach + 1)       # one past the known reach: it may have been a miss then
        if self.front is not None:
            left = min(self.cap, self.n if self.n is not None else 1e9) - self.placed; last = min(last, k0 + max(1, int(left)))
        if self.far is not None: last = min(last, max(k0, math.ceil(self.far - x)))
        self.aims = list(range(k0, last + 1)); self.i = 0; self.stands += 1
        self.pics = {k: tile_patch(L, self.at(k)) for k in self.aims}; self._go("lay", None)       # the first click starts on the next tick, whole
        if self.t_first is None: self.t_first = now
        return idle

    def _edge(self, L):
        """Tiles from my centre to the first column ahead that is no floor to walk on, by the near eyes: not seen, water, a hole, or a fall of
        3 or more within two columns (a slope is floor). None: floor as far as they see."""
        import view
        v = view_now(L); A = view.ahead(v, self.way, self.X(L) - v.get("x", L.body.x()) * self.sd / TILE) if v else None; last = [0]
        for i, c in enumerate(A or ()):
            if c == "wall": break
            if not isinstance(c, int) or c - max(last[-2:]) <= -3: return i + view.FIRST
            last.append(c)
        return None

    def _nearer(self, L, now, fb):
        """Before the first tile: walk to the floor's end, a short leg and a look at a time, on floor I see only. -> True: walking."""
        import view
        d = self._edge(L); d = view.VIEW_SPAN + view.FIRST if d is None else d
        if fb and not self.solid: d = min(d, fb[0])                 # the map's water may be nearer; where nothing took, something solid is there: the eyes alone
        if d - self.STAND < 1.2 or self.creeps >= 10: return False
        self.creeps += 1; self.budget += 3.0
        self._start_walk(L, now, self.X(L) + min(d - self.STAND, self.REACH - .2)); return True

    def _floor_ends(self, L, fb):
        """The first tile to try before any is laid: two before the floor's end ahead, at the latest the minimap's water."""
        d = self._edge(L); return max(0, min(int(fb[0]) if fb and not self.solid else 6, 99 if d is None else d) - 2)

    def _profile(self, L, now):
        """The ground line, remembered while I go: my map icon hides the columns near me, which were read from farther away."""
        import groundline
        v = view_now(L); f = (v or {}).get("far")
        if self.line is None:
            g = getattr(getattr(L, "T", {}).get("go"), "ground", None); self.line = g.line if g is not None else groundline.Line()     # what the walk here read
        self.prof = (v.get("x", L.body.x()) / TILE, self.line.update(dict(f, h=dict(f["h"]), code=dict(f["code"]), src=dict(f["src"])), v.get("x", L.body.x()) / TILE, now)) if f else None
        return self.prof

    def _lands(self, L, first=1):
        """Is there ground at the row's own level (LAND lower at most) in the columns first..3 past the row's end? By the ground line; where it
        knows nothing, by the near eyes; unknown = no: the row goes on."""
        import view
        v = view_now(L); A = view.ahead(v, self.way, self.X(L) - v.get("x", L.body.x()) * self.sd / TILE) if v else None
        for j in range(first, 4):
            c = None
            if self.prof: d = int(round(self.front + j - self.prof[0] * self.sd)); c = self.prof[1]["code"].get(d if self.sd > 0 else -d - 1)
            i = int(round(self.front + j - self.X(L))) - view.FIRST
            if c is None and A and 0 <= i < len(A): c = A[i]
            if c != "wall" and not (isinstance(c, int) and c >= -self.LAND): return False
        return True

    def _over(self, L, now): self._start_walk(L, now, self.front + 2.5, whole=True); self.st = "over"

    def _judge(self, L, now):
        import units
        x = self.X(L); ch = {k: units.change(self.pics[k], tile_patch(L, self.at(k))) for k in self.aims}
        took = []
        for k in self.aims:
            if ch[k] > CHANGED: took.append(k)
            elif took: break                                            # a row: the first that did not take ends it (the next had nothing to touch)
        lead = took[0] - self.aims[0] if took else 0
        if took and self.front is not None and lead > 2: took = []      # a change past a gap is no tile of the row
        short = bool(took) and took[-1] < self.aims[-1]
        if took:
            if self.front is None: self.floor_end = x + took[0]
            self.front = x + took[-1] + .5; self.placed += len(took); self.bad = 0; self.budget += self.PER * len(took)       # the width was a guess; the blocks are not
            if short:
                if self.reach is not None and took[-1] < self.reach - 1: self._miss(f"tile {took[-1] + 1} ahead did not appear", bad=False)
                self.reach = max(self.reach or 0, took[-1])
            elif self.reach is not None: self.reach = max(self.reach, took[-1])
            return self._go("park", now - self.PARK_S)
        if self.front is not None and self._lands(L, 2): self._over(L, now); return      # nothing changed because the far side's ground is there
        if self.front is None:                                          # nothing took: solid there, or out of my reach: nearer to the floor's end
            self.solid = True
            if self._nearer(L, now, None): return
        if self.front is not None and self.front - x > 2.5:             # the row's end is beyond my reach from here
            self._start_walk(L, now, self.front - self.BACK_OFF); return
        self._miss(f"tiles {self.aims[0]}..{self.aims[-1]} ahead: changes " + ", ".join(f"{ch[k]:.0f}" for k in self.aims[:6]) + f" (a laid tile is over {CHANGED:g})")
        if self.bad >= 2: self._done(False, "NOT PLACED twice in a row"); return
        self._go("park", now - self.PARK_S)

    # ---- the stair (rise=): each step one column on and one up; the body walks up a rise of one tile by itself (live: LIVE walks, holds.RISE_MIN)
    # A tile must touch another by a side (wiki Placement), so a step is two tiles: one level with the last step, one on top of it.
    LIP_JUMP = 4                     # tiles: what is left of the lip over the last step is jumped (under my jump, 6.12, with a margin)
    LEVEL_ON = 2                     # tiles laid level after the last step: the face is read to about 1 tile, a gap before it would drop me
    CLEAR = 2.5                      # tiles from my centre to the aimed point of the first step: its tile must be clear of my body (a tile where I stand is refused)
    STEP_BATCH = 3                   # steps laid from one stand while standing 1.5-2.5 tiles before the first of them

    def _lip(self, L, now):
        """The lip ahead from the ground line (core/groundline.py, remembered while I walk): (its face along my way, its top over my feet) or None."""
        import groundline
        p = self._profile(L, now)
        if not p: return None
        x0, r = p
        for e in groundline.events(r, self.way, 40):
            if e["kind"] not in ("wall", "rise") or e["size"] <= self.LIP_JUMP: continue
            top = [r["h"].get(d if self.sd > 0 else -d - 1) for d in range(e["d"], e["d"] + 3)]; top = max([h for h in top if h is not None], default=0)
            if top > self.LIP_JUMP: return x0 * self.sd + e["d"], top       # (the far rim of a hollow, at or under my own height, is no lip: 5 of 26 looks of 23 Dec)
        return None          # d = 1 is the first column beside mine: its near edge about d - .5 from my centre

    def _back_to(self, now, to): self.to, self.t_gain, self.x_gain, self.v_b = to, now, None, None; self._go("back", now)

    def _back(self, L, now):
        """Away from the lip to `to`, a jump when stopped by something; standing there = look again. The ground line is read all the way."""
        self._lip(L, now)
        x = self.X(L); v = 0.0 if self.v_b is None else (self.v_b[1] - x) / max(1e-3, now - self.v_b[0]); self.v_b = (now, x)
        if self.x_gain is None or x < self.x_gain - .3: self.x_gain, self.t_gain = x, now
        if x - self.to > max(.3, self.STOP * v) and now - self.t_gain < 3.0: return {"legs": {"move": OPP[self.way], "jump": .5 < (now - self.t_gain) % 1.2 < .9}}
        if abs(v) < .5 and now - self.t_st > .5:
            if self.steps == 0: self.y0 = L.body.y()
            self._go("park", now)
        return {}

    def _plan_stair(self, L, now, idle):
        x = self.X(L); v = view_now(L) or {}
        if self.p0 is None and self.backs < 3:
            sky = v.get("sky") or {}; b = (sky.get("back") or {}).get(OPP[self.way])
            if sky.get("state") == "under" and b: self.backs += 1; self._back_to(now, x - b - 3.0); return idle       # under the roof: out to the open sky first
            lip = self._lip(L, now)
            if lip is None and self.backs < 2: self.backs += 1; self._back_to(now, x - 8.0); return idle                    # too near to see its face: from farther
            if lip:
                self.face, self.H = lip; n = max(1, min(int(self.H), int(self.cap)))
                if self.face - n - 3.0 < x - .5: self.backs += 1; self._back_to(now, self.face - n - 4.0); return idle       # room for a step a column
        if self.steps == 0 and self.p0 is None:
            if self.face is None: return self._done(False, "NO LIP seen that way on the ground line: nothing to climb")
            n = min(int(self.H), int(self.cap), max(1, int(self.face - x - self.CLEAR + .5)))
            if self.H - n > self.LIP_JUMP: return self._done(False, f"NO ROOM: the lip is {self.H} over me, {self.face - x:.0f} tiles ahead: {n} steps fit")
            if self.n is not None and self.n < 2 * n - 1 and not self.partial: return self._done(False, f"NOT ENOUGH BLOCKS: {2 * n - 1} for {n} steps")
            self.N = n; self.p0 = max(self.face - n, x + self.CLEAR); self.budget += 10.0 + 4.0 * n
            self.say_expect = f"a lip {self.H} over me, {self.face - x:.0f} tiles {self.way}: a stair of {n} steps, {2 * n - 1} '{self.item}' or a few more"
            try: L._emit("bridge expects", unit=self.name, seen=self.say_expect)
            except Exception: pass
        if self.steps == 0 and self.p0 < x + self.CLEAR: self.p0 = x + self.CLEAR; self.N = max(1, min(self.N, int(self.face - self.p0 + .5)))      # I stopped a little far: the stair starts there
        if self.steps >= self.N + self.LEVEL_ON:
            self._start_walk(L, now, self.face + 2.0, whole=True); self.st = "over"; return idle
        if self.n is not None and self.placed >= self.n: return self._done(False, "OUT OF BLOCKS")
        at = self.p0 + self.steps                                      # the aimed point of the next step's column
        if at - x > 3.3: self._start_walk(L, now, at - self.CLEAR - .4); return idle
        up = int(round(self.y0 - L.body.y())); self.aims, self.s_of = [], []
        for i in range(self.steps, min(self.N + self.LEVEL_ON, self.steps + self.STEP_BATCH)):
            for row in (i - 1, i):                                     # row 0 stands on the ground I started from
                self.aims.append((self.p0 + i - x, min(row, self.N - 1) - up)); self.s_of.append(i + 1)
        self.i = 0; self.stands += 1; self.pics = {k: tile_patch(L, self.at(k)) for k in self.aims}; self._go("lay", None)
        if self.t_first is None: self.t_first = now
        return idle

    def _judge_stair(self, L, now):
        """A step stands when its upper tile changed (or a later tile, that could touch nothing else, did)."""
        import units
        ch = [units.change(self.pics[k], tile_patch(L, self.at(k))) > CHANGED for k in self.aims]
        last = max((j for j, c in enumerate(ch) if c), default=None); self.placed += sum(ch); done = self.steps
        if last is not None: done = self.s_of[last] if last % 2 else self.s_of[last] - 1
        if done > self.steps: self.steps, self.bad = done, 0; self.front = self.p0 + done - 1; self.reach = max(self.reach or 0, math.floor(self.front - self.X(L)))
        elif self.steps >= self.N: self.steps = self.N + self.LEVEL_ON      # nothing to lay on the level: the face is there
        else:
            self._miss(f"step {self.steps + 1} of {self.N}: its tiles changed {[bool(c) for c in ch[:2]]}")
            if self.bad >= 2: self._done(False, "NOT PLACED twice in a row"); return
            at = self.p0 + self.steps
            if at - self.X(L) < self.CLEAR + .1: self._back_to(now, at - self.CLEAR - .6); return          # its tile is where I stand: a step back, once more
        self._go("park", now - self.PARK_S)

    def _miss(self, why, bad=True): self.misses += 1; self.bad += bad; self.why_miss = why

    def _walk(self, L, now):
        """Short presses (Go's precise stop) to `to`; back at once if I come within a tile of the row's end; on the far bank a jump when stopped."""
        x = self.X(L); over = self.st == "over"
        if x > self.x_gain + .3: self.x_gain, self.t_gain = x, now
        if not over and self.front is not None and x > self.front - .4: return {"legs": {"move": OPP[self.way], "jump": False}}
        if not over and self.front is not None and L.body.y() - self.y0 > self.FELL: return self._done(False, f"OFF THE ROW: {L.body.y() - self.y0:.1f} tiles lower, not in water")
        lim = 3.0 + (self.to - x) / 3.0
        if self.phase != "done" and not self.stopped and now - self.t_gain < 2.5:
            c = self._stop(now, dict(x=self.walk0), L.body.x(), self.sd, self.to - self.walk0 * self.sd / TILE - (0 if over else self.OVER))
            if c is None: c = {"legs": {"move": self.way, "jump": False}}
            if over and c.get("legs") and now - self.t_gain > .5: self.jump_t = now + .4 if now > self.jump_t + .5 else self.jump_t; c = {"legs": {"move": self.way, "jump": now < self.jump_t}}
            if not self.stopped: return c
        if over:
            if x >= self.to - 1.0 and wet_now(L)[0] is not True: self.t_end = now; return self._done(True, {"water": "far bank reached", "gap": "far side reached", "stair": "top reached"}[self.kind])
            return self._done(False, "STOPPED at the row's end: could not step onto the far side")
        if self.to - x > 1.0:
            self.bad += 1; self.why_miss = f"walked {x - self.walk0 * self.sd / TILE:+.1f} of {self.to - self.walk0 * self.sd / TILE:.1f} tiles: something stands in my way"
            if self.bad >= 2: return self._done(False, "BLOCKED on the row")
        self._go("park", now - self.PARK_S); return {}

    def _tally(self, L):
        x = self.X(L); got = x - self.x0; s = max(.1, (self.t_end or L.clock()) - (self.t_first or L.clock()))
        t = f"{self.placed} blocks laid, {got:+.1f} tiles {self.way}, {self.misses} miss(es), {self.stands} stand(s), reach " + (f"{self.reach + .5:g} tiles from my centre" if self.reach is not None else "not found")
        if self.t_first is not None: t += f", {self.placed / s:.2f} blocks a second over {s:.0f} s"
        if self.rise: t += f"; {min(self.steps, self.N)} of {self.N} steps, {self.y0 - L.body.y():+.0f} tiles up"
        elif self.far is not None and self.front is not None and self.front < self.far - .5: t += f"; {self.far - self.front:.0f} tiles still open to the far side"
        elif self.far is None: t += "; the far side never in view"
        return t + (f"; last miss: {self.why_miss}" if self.why_miss else "")

    def seen(self, L, before, way="east", item=None, tiles=None, have=None, rise=None, dark=None):
        if self.refused: return False, self.refused
        if self.end: return self.end[0], f"{self.end[1]}: {self._tally(L)} ({self.say_expect})"
        return False, f"BUDGET: still at it ({self.st}): {self._tally(L)}"


def safe_dx(L, harm=None):
    """(tiles east to the nearest safe mark, how it is known, its body x or None), or None. 22 Dec afternoon: the run's marks first
    (L.marks, places.RunMarks: the body's own marks as it went, the run's start and a look's `safe`), the nearest BEHIND me (the way
    the last task went); else this run's look mark (L.safe); else the world's memory (core/places.py: Tracker.safe, in the pose's
    tiles, with the pose's drift).
    harm ('east' | 'west', 23 Dec): the side the harm is on, by my readings (Hold.harm_side). A mark on that side is not safe NOW
    (quiz 22 Dec 21:30:52: 'back' walked me west into the zombies, 100 to 29 in 5 s): only marks on the other side, or at my feet, count;
    None when there is none (the hold then stands here with the guard up)."""
    try: x = float(L.body.x())
    except Exception: x = None
    away = (lambda dx: dx is not None and (dx * (1 if harm == "east" else -1) <= Hold.AT)) if harm in OPP else (lambda dx: True)
    M = getattr(L, "marks", None)
    if M is not None and x is not None:
        if harm in OPP:
            c = [(m, (m["bx"] - x) / TILE) for m in M.marks if m.get("bx") is not None]
            c = [p for p in c if away(p[1])]
            n = min(c, key=lambda p: abs(p[1])) if c else None
        else: n = M.nearest(x, getattr(L, "last_way", None))
        if n: return n[1], f"{n[0]['by']} mark: {n[0]['why']}" + (f" (away from the harm {harm})" if harm in OPP else ""), n[0]["bx"]
    s = getattr(L, "safe", None)
    if s and s.get("bx") is not None and x is not None and away((float(s["bx"]) - x) / TILE):
        return (float(s["bx"]) - x) / TILE, s.get("why", ""), float(s["bx"])
    P = getattr(L, "places", None)
    if P is not None and getattr(P, "safe", None) and away(float(P.safe["x"]) - float(P.pose.x)):
        return float(P.safe["x"]) - float(P.pose.x), f"{P.safe.get('why', '')} (memory, my pose ±{P.pose.ux:.0f})", None
    return None


class Hold(Task):
    """Design 10.2, rule 12 (22 Dec, accepted by the player): what the run's sheet did not foresee ends in a holding state, not in a
    decision. The loop sets this task (means=the sheet's hold) on an event or an `until` that has no sheet line and no order.

        means=back   go back to the NEAREST safe mark behind me (safe_dx: the body's own marks of this run, the start, a look's):
                     Go's own walk does it (swim="out": in water the way to the mark is the order, Go's swim-out does it), so
                     there is ONE walker. Checked outcome: within AT tiles of it, not wet (the minimap or the breath meter), not
                     falling, READS reads running.
        Budget (22 Dec afternoon, no longer a fixed 5 s): START_S + STOP_S + MARGIN x the distance at the body's run speed measured in
        this run (places.RunMarks.speed; before one is measured places.SPEED, 12 tiles/s by the 21 Dec stills). More than the cap
        (the sheet's hold_budget, else CAP): no outcome at once, with why; no mark, or the walk blocked / stopped before water: the
        same. The loop then falls through to freeze (the last resort).
        On the way (22 Dec afternoon, the swarm): an overshoot or a knock off the mark is walked again (TRIES); a hit is answered as Go
        answers one and lengthens the budget by that, unless the hold is for harm and life is down to BLOWS of the run's biggest
        blow (then it ends: freeze); a walk that stopped (blocked, no gain for STUCK_S) holds HERE when my own reads say what a
        mark's would for HERE_S (dry, on ground, not hit, lit, life steady, still).
    `freeze` is not a task: the loop freezes. `box` and `up` are not built (NOT_BUILT says why); a sheet naming them is refused."""
    name, channels, priority, needs = "hold", ("legs",), 4, ()      # above guard (1, it holds the legs too) and explore (3)
    defends = True
    MEANS = ("back", "freeze")
    NOT_BUILT = {"box": "Place puts blocks only at the smart cursor's spot ('beside') or by a tile pointer the live body does not have, "
                        "and no sense reads a placed block (holds.Place.weak), so 'boxed: 4 sides read solid' cannot be checked",
                 "up": "no task climbs to a platform above reach; not built"}
    expect = "back: within AT tiles of the nearest safe mark behind me, dry, not falling, READS reads running, within the budget"
    weak = ("my place is the land's slide (Go.weak) or the world's memory with its drift; a mark is what my reads said there, not "
            "re-read; the speed is this run's median run speed, the way back may be slower (water, a step)")
    BUDGET = 5.0                     # s: kept for callers that read it; the budget now follows the distance (see above)
    CAP = 10.0                       # s: "within a few seconds" (design 10.2): no hold further than this; a sheet's hold_budget replaces it
    START_S, STOP_S = .8, 1.5        # s: Go.START (getting up to speed) and Go's own allowance for the stop (coast + presses)
    MARGIN = 1.5                     # the walk back may take half as long again as the measured speed says (a step, a turn)
    WET_S = 3.0                      # s more when the hold starts in water: the swim-out to ground took 2.4-2.5 s (swarm seeds 0 and 96,
                                     # from wet to feet on ground), before any tile toward the mark counts
    NEAR_S = 1.0                     # s: the budget when I already stand at the mark (READS reads, a tick each)
    AT = 1.5                         # tiles: my body is 2 wide (places.FELT_U); within this I am at the place
    READS = 2                        # reads running at the place, dry: one read is not an outcome (as WET_AGREE)

    def before(self, L, means="back", why="", budget=None):
        self.refused = self.ended = None; self.reads = 0; self.go = self.gb = None; self.tbx = None; self.how = ""; self.tries = 0; self.plan = ""
        self.means, self.done_go, self.t_start, self.here_t, self.here_life = means, False, L.clock(), None, None; self.budget = self.NEAR_S
        self._px = self._still = None; self.why = why; self.here_mode = False
        if means != "back": self.refused = f"hold '{means}' is not a walking hold (freeze is the loop's; {', '.join(self.NOT_BUILT)} not built)"
        # 23 Dec (quiz 22 Dec 21:30:52): after 'hits' the hold walked to the nearest mark behind me, west, where the zombies came from:
        # 100 to 29 in 5 s. Held for harm, the hold first asks my readings where the harm is; a mark on that side is not safe now.
        self.harm, self.harm_how = self.harm_side(L) if (means == "back" and str(why).split(":")[0] in self.HARM) else (None, "")
        s = safe_dx(L, harm=self.harm) if not self.refused else None
        if not self.refused and s is None and self.harm in OPP:
            # no mark away from the harm: stand HERE with the guard up toward it (rule 12's 'safe': not walking into it). Its outcome is
            # the place reading as a mark would for HERE_S (_here: on ground, not hit, life steady), within HERE_WAIT; a further hit while
            # it holds is the loop's 'did not hold' (freeze, the game paused). Not said at once: in the swarm (23 Dec) a stand said at
            # once was judged in the air, a zombie in contact.
            self.here_mode = True; self.budget = self.HERE_S + self.HERE_WAIT
            self.plan = (f"HERE: the harm is {self.harm} ({self.harm_how}); no safe mark away from it" + (f" (the nearest is toward it)" if safe_dx(L) else "")
                         + f": I stand with the guard up toward {self.harm}, not walking into it" + self._guard_up(L))
            return dict(dx0=None)
        if not self.refused and s is None: self.refused = "back: no safe place known (no mark of this run, no look called a place safe, none in memory)"
        if s is not None:
            dx, self.how, self.tbx = s
            import places
            M = getattr(L, "marks", None); v = M.speed() if M is not None else None
            self.vs = f"{v:.1f} tiles/s measured this run" if v else f"{places.SPEED:g} tiles/s (places.SPEED: none measured yet)"; self.v = v or places.SPEED
            cap = float(budget) if budget else self.CAP
            wet0 = wet_now(L)[0] is True or water_now(L)[0] is True
            need = self._need(dx) + (self.WET_S if wet0 else 0.0)
            self.plan = f"{abs(dx):.1f} tiles at {self.vs}: {need:.1f} s with margin x{self.MARGIN:g}" + (f" and {self.WET_S:g} s to swim out" if wet0 else "")
            if need > cap: self.refused = f"back: the nearest safe mark is {abs(dx):.1f} tiles {'east' if dx > 0 else 'west'} ({self.how}); {self.plan}, more than the {cap:g} s cap"
            else:
                self.budget = need
                if abs(dx) > self.AT: self._walk(L, dx)
        if self.refused: self.budget = 0.0
        return dict(dx0=None if s is None else s[0])

    def harm_side(self, L):
        """Where the harm is, by my readings: -> ('east'|'west', how) or (None, why not). The enemy reading when it is known (seen);
        else the side the blows of this bout came from (the land's throw, body.knock, the other way: two in three agree); else the
        nearest thing the last lit look showed within 8 tiles. The guard's own side is NOT evidence: under side=auto it is the way
        the task walks (21:30:52: it pointed east along the tunnel, then west along the hold's own walk)."""
        e = enemy_side(L)
        if e in OPP: return e, "the enemy reading (seen)"
        import loop as _l
        now = L.clock(); votes = []
        for h in [x for x in getattr(L, "events", []) if x.get("event") == "hit" and now - x["t"] <= _l.HITS[1]]:
            try: k = L.body.knock(h["t"])
            except Exception: k = None
            if k in OPP: votes.append(OPP[k])
        if votes:
            w = max(OPP, key=votes.count)
            if 3 * votes.count(w) >= 2 * len(votes): return w, f"{votes.count(w)} of {len(votes)} blows of this bout threw me {OPP[w]}"
        sc = scene_side(L)
        if sc in OPP: return sc, "the last lit look showed something within 8 tiles"
        return None, "no reading places it (enemy unknown, no throw read, nothing in the last lit look)"

    def _guard_up(self, L):
        """The guard up toward the harm (the run's guard stance, its item kept), when this loop has one. -> words for the plan."""
        if "guard" not in getattr(L, "S", {}): return "; this loop has no guard stance"
        p = dict((L.held.get("guard") or {}).get("p") or {}); p["side"] = self.harm
        try: r = L.set_stance("guard", **p)
        except Exception as e: return f"; the guard not set ({type(e).__name__})"
        return "" if r and r.get("event") == "stance set" else f"; the guard not set ({(r or {}).get('why', '?')})"

    def _need(self, dx): return self.START_S + self.STOP_S + self.MARGIN * abs(dx) / self.v if abs(dx) > self.AT else self.NEAR_S

    def _dx(self, L):
        if self.tbx is not None:
            try: return (self.tbx - float(L.body.x())) / TILE
            except Exception: return None
        s = safe_dx(L); return None if s is None else s[0]

    TRIES = 3                        # walks toward the mark: the first, and up to two more to close what a coast, a swim-out or a knock overshot

    STUCK_S = 2.0                    # s with no tile gained toward the mark (not falling): the walk has stopped (Go's own "blocked" takes 3 jumps)

    def _walk(self, L, dx):
        self.way = "east" if dx > 0 else "west"; self.tiles = abs(dx); self.go = Go(); self.go.lights = False; self.done_go = False; self.tries += 1; self.best = None
        self.gb = self.go.before(L, way=self.way, tiles=self.tiles, fight=0, swim="out")      # the same walk as want and seen (swim="out")

    STILL_X = 1.0                    # tiles/s sideways: more is still running or coasting, not standing (swarm seed 88: "held" at 11 tiles/s,
                                     # one tick before the run carried me off a step)

    def _standing(self, L):
        import places
        if abs(getattr(L, "vy", 0.0)) > places.RunMarks.GROUND_V or getattr(L, "fall_s", 0.0) >= getattr(L, "FALL_S", 9): return False
        try: now, x = L.clock(), float(L.body.x())
        except Exception: return False
        c = getattr(self, "_still", None)
        if c and c[0] == now: return c[1]                                     # once per tick (want, seen and _here all ask)
        p = getattr(self, "_px", None); self._px = (now, x)
        ok = p is not None and now > p[0] and abs(x - p[1]) / TILE / (now - p[0]) <= self.STILL_X
        self._still = (now, ok); return ok

    def on_hit(self, L, now):
        """22 Dec afternoon (swarm, 16 of 26 holds that did not hold came after hits): the walk back ran into what was behind me and was
        thrown off the way for its whole budget, fight=0. A hit on the way back is answered as Go answers one (back off, then stand
        while a guard is held: Go.FIGHT), and the budget grows by exactly that, as Go's does."""
        if self.refused or self.ended: return
        if str(getattr(self, "why", "")).split(":")[0] in self.HARM and L.life is not None:
            # swarm seed 121: after "hits" at life 26 the walk back met two more blows and died (fighting on, as below). Held for harm
            # and hurt again with no more life than another burst of hits takes (HITS[0] of the biggest blow this run): this hold is
            # not holding; it ends now (the loop freezes: the game paused is safe). Tuning seeds 0-199: fighting on always = 1 death
            # (seed 121); ending at every such hit = 18 of these freezes; at 3 blows 14; at 2 blows 12, no death (BLOWS).
            import loop as _l
            worst = self.BLOWS * float(getattr(L, "hit_max", 0.0) or 0.0)
            if L.life <= worst:
                self.ended = (f"back: hit again while holding after '{self.why}', life {L.life:.0f}, at most what {self.BLOWS} blows of "
                              f"{L.hit_max:.0f} take: the harm goes on"); self.budget = 0.0; return
        if getattr(self, "here_mode", False): self.here_t = self.here_life = None; return      # standing HERE: the reads start again
        f = Go.FIGHT if any(getattr(L.S.get(n), "guards", False) for n in L.held) else 0.0
        self.budget += Go.BACK + f
        if self.go is not None and not self.done_go: self.go.fight = f; self.go.on_hit(L, now)

    def want(self, L, now, before, means="back", why="", budget=None):
        if self.refused or self.ended or getattr(self, "here_mode", False): return {}
        if self.go is None or self.done_go:
            # 22 Dec afternoon (swarm seeds 0, 53): Go's walk said done in the air after a swim-out (its water branch counts tiles, not a
            # stand) and coasted 2.3 tiles past the mark; a hit's knock threw me 5 tiles off a mark I stood at. The hold then waited
            # out its budget. Standing, dry, off the mark: walk to it again, with the budget that walk needs from here.
            dx = self._dx(L)
            if dx is None or abs(dx) <= self.AT or not self._standing(L) or wet_now(L)[0] is True or self.tries >= self.TRIES: return {}
            self._walk(L, dx); self.budget = max(self.budget, now - self.t_start + self._need(dx))
        g = self.go
        ok, saw = g.seen(L, self.gb, way=self.way, tiles=self.tiles, swim="out")
        if ok: self.done_go = True; return {}
        d = self._dx(L)                                       # swarm seed 94: in a pit 6 deep, jumping at the wall until the budget ran out
        if d is not None and (self.best is None or abs(d) <= self.best[0] - 1.0): self.best = (abs(d), now)
        if self.best is not None and now - self.best[1] >= self.STUCK_S and getattr(L, "fall_s", 0.0) == 0.0:
            g.budget = 0.0; saw = f"no tile gained toward the mark for {now - self.best[1]:.1f} s ({saw})"
        if g.budget == 0.0:                                   # Go ended itself: blocked, water ahead, ...; or no gain (above)
            self.ended = f"back: the walk stopped: {saw}"
            self.budget = now - self.t_start + self.HERE_S + .5; return {}
        c = g.want(L, now, self.gb, way=self.way, tiles=self.tiles, swim="out")
        if c and c.get("legs"): c = dict(c, legs=dict(c["legs"], **{"for": "defence", "why": f"back to the safe mark ({str(self.why)[:40]})"}))      # over ground I walked
        return c

    HARM = ("hit", "hits", "low")    # holds caused by harm: a hit during them may end them (on_hit)
    BLOWS = 2                        # ... when life is at most this many of the run's biggest blows (on_hit: the swarm's numbers there)
    HERE_WAIT = 3.0                  # s: a stand HERE (harm placed, no mark away from it) gets this long to read as a mark
    HERE_S = 1.0                     # s: places.RunMarks.STRETCH; where I stand reads safe this long = a mark here (the walk to one stopped)

    def _here(self, L, now):
        """22 Dec afternoon (swarm seeds 75, 94, 151, 157: fallen into a pit 6 deep or blocked by a wall, the mark above out of reach): a
        pose that reads as a mark would (places.RunMarks.good: dry, on ground, not hit, lit; life steady; y still) for HERE_S is a
        safe mark where I stand. Only once the walk to the nearest mark has stopped. -> True when held here."""
        M = getattr(L, "marks", None)
        ok = M is not None and M.good(L, now)[0] and self._standing(L) and (self.here_life is None or (L.life or 0) >= self.here_life)
        if not ok: self.here_t = self.here_life = None; return False
        if self.here_t is None: self.here_t, self.here_life = now, L.life
        return now - self.here_t >= self.HERE_S - 1e-6

    def seen(self, L, before, means="back", why="", budget=None):
        if self.refused: return False, self.refused
        if getattr(self, "here_mode", False):
            if self.ended: return False, self.ended
            if self._here(L, L.clock()): return True, f"{self.plan}; held: {self.HERE_S:g} s of my reads as a mark (dry, on ground, not hit, lit, life steady)"
            return False, f"{self.plan}; not yet {self.HERE_S:g} s of reads as a mark (on ground, not hit, life steady)"
        dx = self._dx(L)
        wet = wet_now(L)[0] is True or water_now(L)[0] is True
        falling = not self._standing(L)
        at = dx is not None and abs(dx) <= self.AT and not wet and not falling
        self.reads = self.reads + 1 if at else 0
        if self.reads >= self.READS: return True, f"back: at the safe mark ({dx:+.1f} tiles from it), dry, standing, {self.reads} reads ({self.how}; {self.plan})"
        if self.ended:
            if self._here(L, L.clock()): return True, (f"back: {self.ended[6:]}; HERE instead: {self.HERE_S:g} s of my reads as a mark (dry, on ground, "
                                                     f"not hit, lit, life steady), {'unknown' if dx is None else f'{abs(dx):.1f}'} tiles from the mark")
            return False, self.ended
        return False, (f"back: {'unknown' if dx is None else f'{dx:+.1f}'} tiles from the safe mark" + (", IN WATER" if wet else "") + (", not standing (falling or y moving)" if falling else ""))


class Travel(Task):
    """One surface destination. Delegate motor control to the existing skills."""
    name, channels, parts = "travel", Bridge.channels, ("go", "bridge")
    expect = "net horizontal distance reached on dry ground"
    rate = Go.rate

    def before(self, L, way="east", tiles=50, item=None):
        self.way, self.item = way, item
        self.start, self.sign = L.body.x(), 1 if way == "east" else -1
        self.last_build = None
        self.error = None
        try:
            self.distance = float(tiles)
        except (TypeError, ValueError):
            self.distance = 0
        if way not in ("east", "west") or not 1 <= self.distance <= 1000:
            self.error, self.budget = "expected east or west and 1..1000 tiles", 0
            return
        self.budget = 30 + self.distance
        self.begin(L, Go(), tiles=min(40, self.distance))

    def progress(self, L, before, **target):
        return (L.body.x() - self.start) * self.sign / TILE

    def begin(self, L, skill, **params):
        self.skill = skill
        self.rate = skill.rate
        self.params = dict(way=self.way, **params)
        self.started = L.clock()
        self.state = skill.before(L, **self.params)
        L._emit("travel stage", unit=skill.name, target=self.params,
                seen=f"{self.progress(L, None):.1f} tiles gained")

    def want(self, L, now, before, **target):
        if self.error:
            return {}
        command = self.skill.want(L, now, self.state, **self.params)
        # Brake before momentum carries us past the near view. Bridge checks
        # the actual edge before placement. Keep ordinary Go unchanged.
        s = self.skill
        pit = getattr(s, "far_pit", None)
        if s.name == "go" and pit and not s.obst:
            ahead = pit[0] - L.body.x() * self.sign / TILE
            if 0 < ahead <= s.KEEP + 5:
                s._mark(L, self.state, "pit", ahead, pit[1])
                return {}
        return command

    def fail(self, reason):
        self.error, self.budget = reason, 0
        return False, reason

    def seen(self, L, before, **target):
        if self.error:
            return False, self.error
        s = self.skill
        ok, report = s.seen(L, self.state, **self.params)
        gain = self.progress(L, before)
        status = f"{gain:.1f}/{self.distance:g} tiles {self.way}, {s.name}: {report}"
        if not ok and L.clock() - self.started < s.budget:
            return False, status
        if ok and gain >= self.distance:
            return True, status
        # Go can complete short of its target, or report no gain at the lip.
        obstacle = s.obst[0] if s.name == "go" and s.obst and s.stopped else None
        if obstacle and gain < self.distance:
            if obstacle not in ("water", "pit", "wall") or not self.item:
                return self.fail(status)
            if self.last_build is not None and gain < self.last_build + 1:
                return self.fail("no forward progress after building: " + status)
            if L._in_water() or L.body.need(Bridge.needs):
                return self.fail("cannot verify bridge conditions: " + status)
            self.last_build = gain
            self.begin(L, Bridge(), item=self.item, rise=obstacle == "wall")
        elif ok:
            self.begin(L, Go(), tiles=min(40, self.distance - gain))
        else:
            return self.fail(status)
        return False, status


STANCES, TASKS = (Guard, LightPulse), (Go, Travel, Bridge, Select, Dig, Descend, Tunnel, Heal, Place, Ladder, Explore, Ride, Hold)


DARK_EVERY = 4.5                     # s between two openings of the dark guard while a unit told dark= runs (one opening is at most 5 s: gamepad)


def _told_dark(u):
    """dark="reason" given by the mind clears the dark guard THE SAME WAY for every task and stance (23 Dec quiz: it did for `go` and
    `bridge`, was no word of the guard stance, and even go's own opened 5 s at its start only: a key let go later in the walk was asked again
    in the dark). While the unit runs the opening is renewed (each one a line in dark_overrides.log) and said once in the trace. A unit
    with its own dark= keeps it (its first opening is its own)."""
    import inspect
    def names(f):
        try: return set(inspect.signature(f).parameters)
        except (TypeError, ValueError): return set()
    st = dict(t=None, said=None, own="dark" in names(getattr(u, "before", None)) if getattr(u, "before", None) else False)
    def opens(L, dark, start=False):
        if not dark: return
        now = L.clock()
        if start: st["t"], st["said"] = (now if st["own"] else None), None
        if st["said"] != dark:
            st["said"] = dark; e = getattr(L, "_emit", None)
            if e: e("gate override", unit=u.name, why=f"dark= {dark}: the dark guard is open while this runs", owner="the caller")
        if st["t"] is None or now - st["t"] >= DARK_EVERY or now < st["t"]:
            st["t"] = now
            try: L.body.allow_dark(5.0, f"the mind's reason for '{u.name}': {dark}")
            except Exception: pass
    def wrap(name, f):
        takes = "dark" in names(f)
        def g(L, *a, dark=None, **kw):
            if name in ("before", "want"): opens(L, dark, start=name == "before")
            if takes and dark is not None: kw["dark"] = dark
            return f(L, *a, **kw)
        return g
    for name in ("before", "want", "seen", "progress", "broken"):
        f = getattr(u, name, None)
        if callable(f): setattr(u, name, wrap(name, f))
    return u


def make(): return [_told_dark(S()) for S in STANCES], [_told_dark(T()) for T in TASKS]


PLAYER_ORDER = {"hit": {"stances": [["light_pulse", {}], ["guard", {}]], "task": ["go", {"way": "away", "tiles": 12}]},
                "stop": {"freeze": True}}
"""The player's standing order after an unseen hit (labels n11): light, sword, keep moving, move away."""
