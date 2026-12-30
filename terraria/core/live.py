"""core/live.py   The narrow interface between the two layers: fast code (units on the spine) and the pilot (a model that looks).
One call = one program = one unit run; what next is the pilot's choice. The board is the ladder (LIVE.md).

    live.py do UNIT key=value ... [--tell NAME JSON]...   one unit through spine.Run (live): expected, seen, result, owner, picture, board
    live.py look [--for UNIT]                             a picture, and which readings that unit needs are unknown now; no key
    live.py tell NAME JSON                                the pilot states a reading (readers.tell)
    live.py found "why"                                   the pilot reflected on the miss: unlocks the missed calls (kept in live_state.json)
    live.py wait SECONDS [--until day|alive]              no key: watch life and death; ends early on day / respawn, or on the ALARM
    live.py names [--front --park]                        the bar's names off the screen: each slot by its own key (free in the dark),
                                                          the name the game writes above the bar read; cached by the slot's picture
    live.py board | next                                  the scoreboard (unit, level, live k of n, holds?) | the lowest unit to practise now
    live.py light [east|west] | walk east|west [--tiles N] | dig WAY [--tiles N] | strike left|right [--seconds S --wait W] | roof
                                                          the old verbs: thin aliases of do (torch, walk, dig1 / dig, strike, place)
    live.py preflight | selftest                          the checklist (no key) | stand-ins (no game, no key)
    live.py loop [--hz 10] [--for-seconds S]              the running loop (core/loop.py + holds.py): preflight, then ticks until stop;
                                                          --first FILE must give it a task or a stance (start_check), else it does not start
    live.py send set_stance|drop_stance|set_task NAME k=v | set_orders JSON|@FILE|player | found "why" | tell NAME JSON | safe "why" | stop
                                                          one command down to the loop (a line in loop_inbox.jsonl; no key)
    live.py events [--since N]                            the loop's events after number N (runs/YYYYMMDD.events.jsonl), pictures named
    live.py goal [show] | set what= why= limit= measure= predict= means= ends= [checks=] [sheet=FILE] | sheet [FILE] | add NAME [N] | judge on|behind "TEXT" | end "WHY"
                                                          sheet (design 10.2, rules 11-12): {"hold": "back"|"freeze", "lines": [{"when", "do", "why"}],
                                                          "hold_budget": S, "safe": "start"}; kept in the goal, gone with it; presses nothing
                                                          the goal record (core/goalrec.py): a key call without one is remarked, and goes;
                                                          --safety "WHY" on a key call gives that one call's reason instead (logged)
--film PATH --start S: the same on a film (mode film, keys on paper). --front / --park: raise the game before, park it after.
Every call ends with "safe to stop" or NOT SAFE TO LEAVE, and writes a trace line (runs/YYYYMMDD.trace.jsonl) with the owner.
gamepad.py refuses input from any other program (limbs/menu_click.py and freeze.py excepted). Escape is never pressed.
The guards of the walker (Live, below): hidden hearts are not death; not in front, mouse moved, bag open, the wall clock end it."""
import argparse, collections, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); LIMBS = os.path.join(UP, "limbs")
sys.path[:0] = [HERE, LIMBS, UP]
import agent, record
from agent import Run, Ledger, Row, Floor
from world import Intent, WHIP, TORCH, PICK, BOW, STRAND, MIRROR, PLANK, EMPTY, SOLID, PLATFORM, WATER, DARK

RUNS = os.path.join(HERE, "runs"); os.makedirs(RUNS, exist_ok=True)
HIGH = {"player_08": 800, "player_09": 800}       # filmed on 1920 x 1200 and squeezed to 1280 x 720: stretched back before the ground reader (film_test.py)
GAP = .45                                         # seconds between two key calls after which the keeper has let go: send all wanted keys again
NIGHT = 40.0                                      # mean brightness of the upper picture under which it is dark (film_test.py: night 6-32, rain 51-61, day 77-200)
ROLE = {WHIP: "sword", TORCH: "torch", PICK: "pick", BOW: "bow", STRAND: "rope", MIRROR: "mirror", PLANK: "platform"}
KEYNAME = {0x41: "A", 0x44: "D", 0x53: "S", 0x57: "W", 0x20: "jump", 0x45: "hook", 0x48: "potion", "mouse": "mouse"}
class Stop(Exception):
    """The verb ends from outside the verb: not in front, mouse moved, bag open, wall clock, film over."""


def heart_cells(crop):
    """Hearts at the top right, lit or dark: 0 = none there at all (a menu or the map covers them) = life unknown."""
    import little_hands
    return len(little_hands.hearts(crop(0, little_hands.HEARTS)))


def film_source(path, start, every=2):
    import game

    class Eyes(game.Film):
        """game.Film, with the squeezed films stretched back for the land; the bar, hearts and minimap read from the picture as it is."""
        high = HIGH.get(os.path.splitext(os.path.basename(path))[0], 720)

        def look(self):
            for _ in range(self.every):
                f = next(self.frames, None)
                while f is not None and f.time < self.start: f = next(self.frames, None)
                if f is None: self.over = True; return
            self.raw = np.ascontiguousarray(f.to_ndarray(format="rgb24")[:, :1280]); self.time = f.time
            self.all = self.raw if self.high == 720 else np.ascontiguousarray(f.reformat(width=f.width, height=self.high, format="rgb24").to_ndarray()[(self.high - 720) // 2:(self.high + 720) // 2, :1280])
            self.h, self.w = self.all.shape[:2]

        def crop(self, hwnd, box):
            a = self.raw if box[3] <= 160 else self.all; kx, ky = self.w / 1456, self.h / 819
            return a[int(box[1] * ky):int(box[3] * ky), int(box[0] * kx):int(box[2] * kx)]
    return Eyes(path, start, every)


class Live:
    """io for agent.Run: game.Game behind the guards above. Keeps what the report needs (look gaps, re-sends, odd readings)."""
    def __init__(self, g, film=False, wall=None):
        self.g, self.film, self.wall = g, film, wall; self.last_look = self.last_act = None; self.gaps = []; self.resends = 0; self.same_grid = 0
        self.life = None; self.unknown = 0; self.looks = []; self.dark = collections.deque(maxlen=15); self.old_grid = None; self.cursor = None; self.s = None

    def guard(self):
        if self.film: return
        import gamepad, terra_io, win32api
        if getattr(self, "front_needed", True) and not terra_io.is_foreground(gamepad.hwnd()): raise Stop("not in front")
        c = win32api.GetCursorPos()
        if self.cursor is not None and math.hypot(c[0] - self.cursor[0], c[1] - self.cursor[1]) > 60: raise Stop("mouse moved")
        if self.wall and time.time() > self.wall: raise Stop("wall clock")

    def sense(self):
        import game
        self.guard()
        try:
            s = self.g.sense()
        except game.Away as e:
            raise Stop(str(e))
        except EOFError:
            raise Stop("film over")
        now = time.time()
        if self.last_look is not None: self.gaps.append(now - self.last_look)
        self.last_look = now
        # life: hidden hearts are not death
        if s.life <= 0 and heart_cells(self.g.s.crop) == 0 and self.life is not None:
            s.life = self.life; s.life_known = False; self.unknown += 1
        else:
            s.life_known = True; self.life = s.life
        # a reading is new or it is None
        if s.grid is not None and s.grid is self.old_grid: s.grid = None; self.same_grid += 1
        if s.grid is not None: self.old_grid = s.grid
        # one health bar per thing seen; dark or not
        fb = list(getattr(self.g, "foe_bars", []))
        s.bars = fb if len(fb) == len(s.foes) else None
        up = self.g.s.crop(0, (341, 68, 1138, 228))
        self.dark.append(float(up.mean()) if up.size else 255.0); s.night = bool(np.median(self.dark) < NIGHT)
        self.looks.append((float(s.t), float(s.x), float(s.y), float(s.life), len(s.foes), s.grid is not None, sum(bool(b) for b in (s.bars or [])),
                           [(round(f[0] - s.x, 1), round(f[1] - s.y, 1)) for f in s.foes][:4]))
        if self.film: s.slot = WHIP                                                    # a film: the player holds what they hold; my sword rule is not tested here
        self.s = s; return s

    def act(self, i):
        now = time.time()
        if not self.film and self.last_act is not None and now - self.last_act > GAP and self.g.keys.down:
            self.g.keys.down = set(); self.resends += 1                                  # the keeper let go: Held must send them again
        self.last_act = now; self.g.act(i)
        if not self.film:
            import win32api
            self.cursor = win32api.GetCursorPos(); self.g.was = self.cursor                # my own pointer moves are mine; any other is the player's

    def free(self):
        try:
            self.g.act(Intent())
        except BaseException as e:
            print("release:", repr(e)[:100])
        self.g.keys.hold(set())


# ---------------------------------------------------------------- the checklist
def preflight(g=None, film=False, rec=None, say=print, front=True):
    """PASS / FAIL lines; False on any FAIL. g: a game.Game (made dry here if None). rec: the recorder process, or None (not asked).
    front=False: the game is parked (frozen) on purpose, to be raised just before the first tick: the in-front line is skipped
    here and checked by the caller after raising; the senses are read from the frozen picture."""
    import game, gamepad, hotbar, little_hands as hands
    ok = True

    def line(good, what, more=""):
        nonlocal ok
        tag = "SKIP" if good is None else "PASS" if good else "FAIL"; ok = ok and good is not False; say(f"  {tag}  {what}" + (f": {more}" if more else ""))
    say("preflight")
    if film:
        line(None, "game window found and in front", "film"); line(None, "window size", "film")
    else:
        h = gamepad.hwnd(); line(bool(h), "game window found")
        if not h: return False
        line(gamepad.playing() if front else None, "game window in front", "" if front else "checked after raising, just before the first tick")
        import terra_io
        x, y, w, hh = terra_io.client_rect(h); line(abs(w / max(1, hh) - 1456 / 819) < .02 and w >= 1280, "window size", f"{w} x {hh} (16:9, 1920 x 1080 wanted)")
    if g is None:
        g = game.Game(dry=True, life=None, source=None)
    import fear as fearmod
    io = Live(g, film=film); io.front_needed = front; s = None; grids = 0; t0 = time.time(); n = 0; cells = []
    F = fearmod.Fear(live=True, recorder=None if rec is None else bool(rec[0].poll() is None and rec[1]), proven=fearmod.load_proven()); preflight.fear = F
    try:
        while n < 60 and time.time() - t0 < 4.0 and grids < 2:
            s = io.sense(); n += 1; grids += s.grid is not None; cells.append(heart_cells(g.s.crop)); F.feed(s, None, now=time.time() if not film else None)
    except Stop as e:
        line(False, "senses", str(e)); return False
    lit = hands.lit()
    _, seen = hotbar.read(g.s.crop, lit) if lit else ([], {})
    roles = g.roles if not film else {getattr(sys.modules["world"], r): k for r, k in seen.items() if hasattr(sys.modules["world"], r)}
    line(None, "hotbar (info: the item in hand is a need of the units that use it, by 'names')", f"lit {lit}; " + (", ".join(f"{ROLE.get(r, r)} {k}" for r, k in sorted(roles.items(), key=lambda q: q[1])) or "none"))
    sword = roles.get(WHIP)
    line(None, "in hand (info, not a check)", f"lit slot {lit}; the units select their own item by 'names' (strike: the sword)")
    if not getattr(g, "life_given", False) and cells and np.median(cells) > 0:
        g.most = 20.0 * float(np.median(cells))                                    # max life from the hearts, the middle of all looks (one look read 9 hearts for 5)
    cells = heart_cells(g.s.crop); red = hands.red()
    # 23 Dec (quiz 22 Dec 21:32-21:35): dead, every heart is dark, this line failed and the loop would not start, so nothing kept the
    # game in front for the respawn timer. Every heart shown and dark = dead (the loop's own reading): the loop starts in its respawn
    # wait (loop.Loop: no key until I read alive).
    dead = dead_now(g.s.crop) if cells > 0 else False
    if dead: line(None, "hearts readable", f"{cells} heart cells, every one dark: DEAD; the loop starts in its respawn wait (no key until my life reads)")
    else: line(cells > 0 and red > 3, "hearts readable", f"{cells} heart cells, red {red} of full {g.full}, life {s.life if s else '?':.0f} of {g.most:.0f}" + ("  (red over full: full.txt is for another character)" if red > 1.1 * g.full and not film else ""))
    line(None if dead else grids > 0, "ground reader answering", f"{grids} new readings in {n} looks, {time.time() - t0:.1f} s" + (" (dead: not needed for the respawn wait)" if dead else ""))
    if rec is None:
        line(None, "recorder", "not asked (--dry, --film or preflight alone)")
    else:
        proc, path = rec; line(proc.poll() is None and bool(path), "recorder started", path or "no file named in core/film_me.log")
    say("  " + fearmod.words(F).replace("\n", "\n  ") + f"\n  fear allows: " + (", ".join(v for v, t in fearmod.TOLERATE.items() if F.value <= t) or "nothing"))
    return ok


# ---------------------------------------------------------------- the selected item's name, as the game writes it above the bar
# 23 Dec (quiz 22 Dec 21:29): the first-orders file carried ANOTHER character's names (runs/flight_first.jsonl, Claude 5); I wrote one
# for Claude 4 by guessing from the icons and put the pickaxe in the axe's slot: the tunnel dug a trunk with the axe for 16 s. The game
# writes the selected item's name above the bar in its own font. Readers that already existed: limbs/hotbar.py (icons learned by hand,
# per character), core/gametext.py (the game's font and item names: read_pickups), core/nameline.py (names under the pointer). Used
# here: gametext's font (its open reading, then a check of a candidate name letter by letter, a prefix allowed: "Massive Copper Axe"
# for "Copper Axe"). Measured on the quiz's pictures (runs/20261222_2129-2137 looks): the open reading read "Torch" and not "Massive
# Copper Axe" nor "Hurtful Wooden Sword" (the beam lost the prefix; gametext.py is not mine); the check scored the right name .55-.75
# (weakest letter .49-.70) and every wrong one .21-.31.
TITLE = (0, 0, 560, 44)                 # px at 1920 x 1080: the name line above the bar (the bar starts about y 46)
TITLE_OK = .45                          # mean letter score: at least this = the name
NAMES_SEEN = os.path.join(RUNS, "names_seen.json")      # slot -> {name, sig, t}: re-read when the slot's picture changes


def _title(a):
    """The name line of a full game picture, padded with dark rows (the font reader looks above and below a line)."""
    k = a.shape[1] / 1920.0; x0, y0, x1, y1 = (int(round(v * k)) for v in TITLE)
    c = np.asarray(a[y0:y1, x0:x1, :3], dtype=np.uint8)
    if abs(k - 1) > .01:
        from PIL import Image
        c = np.asarray(Image.fromarray(c).resize((TITLE[2], TITLE[3])))
    c = _no_backdrop(c)
    pad = np.full((20, c.shape[1], 3), 12, np.uint8); return np.concatenate([pad, c, pad], 0).copy()


STROKE, STROKE_MIN = 7, 55              # px: letters are drawn 2-4 px thick at 1080; how much brighter than what lies round it a stroke is


def _no_backdrop(c):
    """The name line with its backdrop taken out: what stays is brighter, in some channel, than the picture with every bright thing
    thinner than STROKE px removed. 23 Dec, second try: the row's median colour as "the backdrop" (the same morning) held under an even
    sky only; over a hill, trees or a cave's edge a row has several, and all 13 refusals of the afternoon threw out a RIGHT name (15:40:40
    the pick: 79 s of "never came to hand"; deaths 93 and 94). 151 pictures of that afternoon: the right name read in 110 before,
    144 now, never lost; a wrong told name corrected to the right one in 110, to a false one in 5 (told is
    then the wrong name either way), left as told in 36."""
    from PIL import Image, ImageFilter
    f = lambda p: np.asarray(Image.fromarray(p).filter(ImageFilter.MinFilter(STROKE)).filter(ImageFilter.MaxFilter(STROKE)), dtype=np.int16)
    th = np.max([c[..., k].astype(np.int16) - f(np.ascontiguousarray(c[..., k])) for k in range(3)], axis=0)
    out = c.copy(); out[th < STROKE_MIN] = 12; return out


def _lines(a):
    """The name line(s) of the title crop: [(x0, y0, gh, F, word extents [(x0, x1)])], F = the font's fill map padded by 40."""
    import gametext as gt
    c = _title(a); V = c.max(axis=2); out = []
    for x0, y0, gh, fill, bl, nh, hue in gt.line_starts(c):
        if not 10 <= gh <= 19: continue                                    # letters of the name line are 14-15 px high at 1080
        F = np.pad(gt.fill_map(c, fill, hue, V), 40, constant_values=0.5)
        band = F[40 + int(y0):40 + int(y0 + gh), 40:-40].max(0) > .5
        ws, st, gap, last = [], None, 0, None
        for x in range(int(x0), len(band)):
            if band[x]:
                if st is None: st = x
                elif gap >= 4: ws.append((st, last)); st = x
                last, gap = x, 0
            else:
                gap += 1
                if st is not None and gap > 14: break
        if st is not None: ws.append((st, last))
        out.append((x0, y0, gh, F, ws))
    return out


def _score_at(fr, F, x, y0, text, scales):
    """Mean and weakest letter score of `text` written from ink x (crop px) on the line at y0: the best over scales and 1 px."""
    ink = fr.font.ink(text[0]); best = (0.0, 0.0)
    for sc in scales:
        for d0 in (-1, 0, 1):
            pen = x + 40 - ink[0] * sc + d0; top = y0 + 40 - ink[1] * sc; v = []
            for i, ch in enumerate(text):
                if ch == " ": pen += fr.font.adv(" ") * sc; continue
                r, dx, dy = fr.scores(F, [fr.ci[ch]], pen, top, sc, r=1); v.append(float(r[0])); pen += dx[0] + fr.font.adv(ch, i == 0) * sc; top += dy[0]
            if v and np.mean(v) > best[0]: best = (float(np.mean(v)), float(min(v)))
    return best


def _writable(fr, text): return bool(text) and fr.font.has(text[0]) and fr.font.ink(text[0]) is not None and all(ch == " " or ch in fr.ci for ch in text)


def title_says(a, text, prefixes=True):
    """How well the name line reads as `text`, from the line's start or from the start of its second word (a prefix before it:
    "Massive Copper Axe" for "Copper Axe"): -> (mean letter score, weakest letter, the text matched)."""
    import gametext as gt
    fr = gt.font_reader()
    if fr is None or not _writable(fr, text): return 0.0, 0.0, None
    best = (0.0, 0.0, None)
    for x0, y0, gh, F, ws in _lines(a):
        for k, (xw, _) in enumerate(ws[:2] if prefixes else ws[:1]):
            m, mn = _score_at(fr, F, xw, y0, text, np.arange(.84, 1.21, .04))
            if m > best[0]: best = (m, mn, text if k == 0 else "(a prefix) " + text)
    return best


_WORDS = {}


def _word_w(fr, w):
    """A word's ink width at scale 1 by the font's advances (from its first letter's ink)."""
    if w not in _WORDS:
        p = sum(fr.font.adv(ch, i == 0) for i, ch in enumerate(w)); l = fr.font.ink(w[0]); _WORDS[w] = p - (l[0] if l else 0)
    return _WORDS[w]


def _item_names(fr):
    import gametext as gt
    if "_names" not in _WORDS:
        try: _WORDS["_names"] = sorted({v for v in json.load(open(gt.NAMES, encoding="utf-8")).values() if v and "{" not in v and _writable(fr, v)})
        except Exception: _WORDS["_names"] = []
    return _WORDS["_names"]


WORD_TOL = 5.0                          # px: a word's measured ink width against the font's (the quiz's titles: 0-3 off)


def title_read(a):
    """The name line read against the game's own item names: those whose words have the widths the line's words have (a prefix word
    allowed before them) are checked letter by letter at the drawn scale; the best when clearly best. -> (name, prefixed, mean) or None."""
    import gametext as gt
    fr = gt.font_reader()
    if fr is None: return None
    pref = [p for p in _prefixes() if _writable(fr, p)]; out = []
    for x0, y0, gh, F, ws in _lines(a):
        widths = [x1 - x0_ + 1 for x0_, x1 in ws]
        for nm in _item_names(fr):
            nw = nm.split(" ")
            for k in (0, 1):
                if len(nw) + k != len(widths): continue
                if max(abs(_word_w(fr, w) - m) for w, m in zip(nw, widths[k:])) > WORD_TOL: continue
                if k and not any(abs(_word_w(fr, q) - widths[0]) <= WORD_TOL for q in pref): continue
                m, mn = _score_at(fr, F, ws[k][0], y0, nm, (.96, 1.0, 1.04))
                out.append((m, mn, nm, k))
    if not out: return None
    out.sort(key=lambda z: -z[0]); m, mn, nm, k = out[0]
    if m >= TITLE_OK and mn >= .3 and (len(out) == 1 or m - out[1][0] >= .08): return nm, bool(k), m
    return None


def _prefixes():
    import gametext as gt
    try: return {v for v in json.load(open(gt.PREFIXES, encoding="utf-8")).values() if v and "{" not in v}
    except Exception: return set()


def title_name(a, cands=()):
    """The selected item's name from the picture: -> (name or None, how). The font's open reading first; else the candidates (the
    names told, the cache, the icon reader's guess) checked letter by letter; a prefixed name is given whole ("Massive Copper Axe")."""
    import gametext as gt
    try: r = gt.read_pickups(_title(a))
    except Exception as e: r = []; err = f"{type(e).__name__}"
    t = title_read(a)                               # the item names by word widths (.1-1 s, more at the first: never inside a loop's tick)
    got = [(r[0][2], r[0][0], f"read by the game's font (mean {r[0][2]:.2f})")] if r else []
    if t: got.append((t[2], t[0], f"the game's item name whose words fit the line, checked letter by letter (mean {t[2]:.2f}" + (", after a prefix)" if t[1] else ")")))
    if got and max(got)[0] >= .6: return max(got)[1:]            # under it a candidate may still fit better (23 Dec: 'Ocean Crate' at .52, 'Copper Shortsword' at .75)
    best, ok = None, []
    for c in dict.fromkeys(x for x in cands if x):
        m, mn, t = title_says(a, c)
        if best is None or m > best[0]: best = (m, mn, t, c)
        if m >= TITLE_OK and mn >= .3: ok.append((m, mn, t, c))
    ok = [z for z in ok if z[0] >= best[0] - .10]             # a name that is the start of a longer one scores as well on its own letters
    if ok: best = max(ok, key=lambda z: (len(z[3]), z[0]))    # ("Wood" on "Wooden Sword", 23 Dec): of those that pass, the longest
    if best and best[0] >= TITLE_OK and best[1] >= .3: got.append((best[0], best[3], f"checked letter by letter as '{best[2]}' (mean {best[0]:.2f}, weakest {best[1]:.2f})"))
    if got: return max(got)[1:]
    return None, "not read (the font's reading found no name; " + (f"the best candidate '{best[3]}' scored {best[0]:.2f}" if best else "no candidate") + ")"


def same_item(told, seen):
    """A told name and the name on screen name the same item: equal, or the screen's is the told one with a prefix."""
    t, s = str(told or "").strip().lower(), str(seen or "").strip().lower()
    return bool(t) and (t == s or s.endswith(" " + t) or t.endswith(" " + s))


def check_told_names(a, lit, told, say=None, cands=()):
    """A told bar against what the screen writes for the LIT slot. -> (bar to use, event dict or None). The told name is checked
    letter by letter first (fast); when it is not what the screen says, the screen's name is read and the told bar CORRECTED for
    that slot. A name line that cannot be READ contradicts nothing: the told name stays, said as unchecked (until 23 Dec the slot was
    refused then, and the 13 names so lost in one afternoon were all right)."""
    bar = {str(k): v for k, v in dict(told or {}).items()}
    if not lit or a is None: return bar, dict(event="names unchecked", why=f"no lit slot or no picture (lit {lit})")
    n = str(lit); want = bar.get(n)
    if want:
        m, mn, t = title_says(a, want)
        if m >= TITLE_OK and mn >= .3: return bar, dict(event="names checked", seen=f"slot {n}: the screen writes '{t}' for the told '{want}' (mean {m:.2f})")
    name, how = title_name(a, list(cands) + [v for v in bar.values()] + [x.get("name") for x in _seen().values()])
    if name and not same_item(want, name):
        bar[n] = name
        return bar, dict(event="names corrected", unit=n, seen=f"slot {n} told '{want or '(nothing)'}', the screen writes '{name}' ({how}): corrected",
                         why="a told bar that disagrees with the screen for the selected slot is corrected (quiz 22 Dec: another character's names)")
    if name: return bar, dict(event="names checked", seen=f"slot {n}: '{name}' ({how})")
    if want: return bar, dict(event="names unchecked", seen=f"slot {n}: told '{want}' (mean {m:.2f}), {how}: kept as told")
    return bar, dict(event="names unchecked", seen=f"slot {n}: nothing told, {how}")


def _seen(path=None):
    try: return json.load(open(path or NAMES_SEEN, encoding="utf-8"))
    except Exception: return {}


def icon_sig(crop, lit):
    """The lit slot's picture, small: 6 x 6 x 3 means of its icon (limbs/hotbar.cut). A changed slot = a sig far from the cached one."""
    import hotbar
    a, m = hotbar.cut(crop, lit)[lit - 1]; a = np.where(m[..., None], a, 0).astype(np.float32)
    return [round(float(v), 1) for v in a.reshape(6, 3, 6, 3, 3).mean((1, 3)).ravel()]


def sig_same(s1, s2, tol=18.0): return bool(s1) and bool(s2) and len(s1) == len(s2) and float(np.mean(np.abs(np.asarray(s1) - np.asarray(s2)))) <= tol


def names_sweep(body, say=print, settle=.3, sleep=time.sleep, path=None):
    """`live.py names`: through the slots 1-10 by the game's own Hotbar keys (free in the dark: they change the item in hand only),
    reading the name above the bar for each; back to the slot I started on. A slot whose picture matches the cache (names_seen.json)
    is not re-read. -> {slot: name} for `tell names` (unread slots are left out: unknown, never guessed)."""
    cache = _seen(path); out = {}; body.look(); start = body.reading("lit").value
    for n in range(1, 11):
        k = body.keys.get(f"Hotbar{n}")
        if k is None: say(f"names:    slot {n}: Hotbar{n} has no key in the selected profile; not read"); continue
        body.hands.down(k, True); sleep(.1); body.hands.down(k, False); sleep(settle); body.look()
        lit = body.reading("lit").value
        if lit != n: say(f"names:    slot {n}: its key lit slot {lit}; not read"); continue
        try: sig = icon_sig(body.crop, n)
        except Exception: sig = None
        c = cache.get(str(n)) or {}
        if c.get("name") and sig_same(sig, c.get("sig")): out[str(n)] = c["name"]; say(f"names:    slot {n}: '{c['name']}' (same picture as when read: cached)"); continue
        try: import hotbar; guess = [hotbar.item(nm) for _, nm in hotbar.read(body.crop, n)[0] if nm]
        except Exception: guess = []
        name, how = title_name(body.a, [c.get("name")] + guess)
        if name: out[str(n)] = name; cache[str(n)] = dict(name=name, sig=sig, t=time.strftime("%Y-%m-%d %H:%M:%S"))
        say(f"names:    slot {n}: " + (f"'{name}' ({how})" if name else how))
    k = body.keys.get(f"Hotbar{start}") if start else None
    if k is not None: body.hands.down(k, True); sleep(.1); body.hands.down(k, False)
    try: json.dump(cache, open(path or NAMES_SEEN, "w", encoding="utf-8"), indent=1)
    except Exception: pass
    return out


def dead_now(crop):
    """Every heart shown is dark (readers.EMPTY): dead. crop(_h, box) as game.Game's. False when the hearts are not read."""
    try:
        import little_hands as hands, readers
        q = hands.life(crop(None, hands.HEARTS)); return bool(q and q[1] > 0 and q[0] < readers.EMPTY)
    except Exception: return False


# ---------------------------------------------------------------- the narrow interface: one unit per call (core/spine.py, core/units.py)
LAST_LIFE = os.path.join(HERE, "last_life.json")   # my life when the last live run ended (the game is frozen between runs)
STATE = os.path.join(HERE, "live_state.json")    # what missed and is not yet reflected on, and the notes of found: kept across calls
GOAL = os.path.join(HERE, "goal.json")            # the current goal record (core/goalrec.py): runtime state, one line of it in status.txt
WAYS = {"east": "right", "west": "left"}


def trace_to(path=None):
    path = path or os.path.join(RUNS, time.strftime("%Y%m%d") + ".trace.jsonl")
    def w(d):
        with open(path, "a", encoding="utf-8") as f: f.write(json.dumps(dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), **d), default=str) + "\n")
    w.path = path; return w


CAUSES = os.path.join(os.path.dirname(HERE), "knowledge", "causes.jsonl")
# 21 Dec, the player on how they knew the sand and the cactus would stop me: "i rmb you made similar problem where you tried to dig down
# but failed because of tree". The tree had been in my files since 20 Dec and was not in front of me when the dig missed. Every cause
# recorded with found() is filed under the units it was for, and a unit's miss shows what stopped that unit before.


def cause_keep(units, why, by="me", path=CAUSES):
    if not path or not units or not why: return
    with open(path, "a", encoding="utf-8") as f: f.write(json.dumps(dict(t=time.strftime("%Y-%m-%d %H:%M"), units=sorted(units), why=why, by=by)) + "\n")


def causes_for(unit, path=CAUSES, n=8):
    """What stopped this unit before, newest last: [(date, by, why)]."""
    out = []
    try:
        for line in open(path, encoding="utf-8"):
            try: c = json.loads(line)
            except ValueError: continue
            if unit in c.get("units", []): out.append((c.get("t", "")[:10], c.get("by", "me"), c.get("why", "")))
    except OSError: pass
    return out[-n:]


def causes_say(unit, say=print, path=CAUSES):
    c = causes_for(unit, path)
    if c: say(f"before:   what stopped '{unit}' before (is this one of them, or like one of them?):")
    for d, by, why in c: say(f"            {d} ({by}) {why}")


def load_state(path=STATE):
    try: return json.load(open(path, encoding="utf-8"))
    except Exception: return {"missed": [], "notes": []}


def make_run(body, mode="live", board=None, state=STATE, need=None, trace=None):
    """A spine.Run on this body, with what earlier programs left: the missed set, the notes, the ALARM. Vitals ("life", "slain",
    both readers hold) are watched round every top-level unit; on danger the body freezes the game at once."""
    import spine, units, readers
    st = load_state(state)
    R = spine.Run(units.make(body), mode=mode, board=board, need=need or (lambda names: readers.need(names)),
                  vitals=getattr(body, "vitals", None), on_danger=getattr(body, "freeze", None), alarm=st.get("alarm"),
                  picture=getattr(body, "picture", None), trace=trace or trace_to(), clock=body.now if mode != "live" else time.time,
                  sleep=getattr(body, "wait", time.sleep) if mode == "film" else (time.sleep if mode == "live" else (lambda s: None)))
    R.missed = {tuple(m) for m in st.get("missed", [])}; R.notes = list(st.get("notes", []))
    return R


def save_state(R, state=STATE):
    json.dump({"missed": sorted(list(m) for m in R.missed), "notes": R.notes[-50:], "alarm": R.alarm}, open(state, "w", encoding="utf-8"), indent=1)


def found(why, state=STATE, trace=None, causes=None):
    """The pilot reflected: the missed set and the ALARM are cleared, the note kept with what it unlocked."""
    st = load_state(state); was = dict(missed=st.get("missed", []), alarm=st.get("alarm"))
    cause_keep({m[0] for m in was["missed"]}, why, path=causes)
    st.update(missed=[], alarm=None); st.setdefault("notes", []).append(dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), why=why, unlocked=was))
    json.dump(st, open(state, "w", encoding="utf-8"), indent=1); (trace or trace_to())(dict(found=why, unlocked=was)); return was


def wait(seconds, body, until=None, state=STATE, trace=None, clock=time.time, sleep=time.sleep, say=print):
    """No key. Watch the vitals for `seconds`; end early when `until` holds (day: the night reader says day; alive: the death text
    is gone) or on the ALARM (life lost 5+ while waiting: the alarm is kept and the game frozen). -> why it ended."""
    import spine
    v0 = v = body.vitals(); t0 = clock(); peak = None; why = f"{seconds:g} s over"
    while clock() - t0 < seconds:
        v = body.vitals(); life, dead = v.get("life"), v.get("slain")
        if until == "alive" and not dead and life: why = "alive (no death text, life read)"; break
        if until == "day" and v.get("night") is False: why = "day"; break
        if dead or life is None: peak = None                                   # dead or unread: no loss is measured across it
        elif peak is not None and peak - life >= spine.LOSS:
            alarm = f"life fell {peak:.0f} -> {life:.0f} while waiting"; st = load_state(state); st["alarm"] = alarm
            json.dump(st, open(state, "w", encoding="utf-8"), indent=1); (trace or trace_to())(dict(alarm=alarm, unit="wait"))
            getattr(body, "freeze", lambda w: None)(alarm); why = "ALARM: " + alarm; break
        else: peak = life if peak is None else max(peak, life)
        sleep(1.0)
    say(f"wait:     ended: {why}; life {v0.get('life')} -> {v.get('life')}, dead {v0.get('slain')} -> {v.get('slain')}")
    return why


def board_line(board, name, mode="live"):
    import units
    U = {u.name: u for u in units.UNITS}[name]; good, n = board.score(name, mode)
    return f"{name:8s} level {U.level}  {mode} {good} of {n}  {'HOLDS' if board.holds(name, mode) else 'does not hold'}"


def conditions(read):
    """The conditions a live count belongs to (spine.Board cond), from readings that hold or were told, never guessed:
    'day|night|time unknown, lit|dark|light unknown, enemy near|no enemy|enemy unknown'. read: name -> readers.Reading."""
    def r(n):
        try: return read(n)
        except Exception: return None
    n, s, b, e = r("night"), r("sight"), r("blind"), r("enemy")
    t = "night" if n and n.known and n.value else "day" if n and n.known else "time unknown"
    lit = "lit" if s and s.known and s.value else "dark" if b and b.known and b.value else "light unknown"
    en = ("enemy near" if any(math.hypot(*x[:2]) < 6 for x in (e.value or [])) else "no enemy") if e and e.known else "enemy unknown"
    return f"{t}, {lit}, {en}"


def board_blocks(board, names, say=print):
    """Per unit two blocks, never one total that mixes them: VALIDATION (live, one line per conditions) and VERIFICATION
    (practice and film, each on its own)."""
    import spine
    for name in names:
        say(name)
        w = board.where(name, "live"); g0, n0 = board.score(name, "live")
        g0 -= sum(g for g, n, h in w.values()); n0 -= sum(n for g, n, h in w.values())
        say("  VALIDATION (live, by conditions):" + ("" if w or n0 else " none: not validated in any conditions"))
        for c, (g, n, h) in sorted(w.items()): say(f"    {c:45s} {g} of {n}  {'HOLDS' if h else 'does not hold'}")
        if n0 > 0: say(f"    {'conditions not recorded (counted before cond)':45s} {g0} of {n0}  validates no conditions")
        say("  VERIFICATION (stand-ins and films):")
        for m in ("practice", "film"):
            g, n = board.score(name, m); say(f"    {m:9s} {g} of {n}  {'holds' if board.holds(name, m) else 'does not hold'}")


def next_unit(board, mode="live"):
    """The lowest unit that does not hold yet and whose parts all hold: what can be practised now."""
    import units
    for U in sorted(units.UNITS, key=lambda u: u.level):
        if not board.holds(U.name, mode) and all(board.holds(p, mode) for p in U.made_of): return U
    return None


def stop_line(body):
    """'safe to stop', or NOT SAFE TO LEAVE and why, from what can be read now (unknown is said, never taken as clear)."""
    import gamepad, units
    why = []
    try:
        import bodies
        real = type(body).__name__ in ("LiveBody", "LoopBody") and not getattr(body, "film", None) and not getattr(getattr(body, "eyes", None), "film", False)
        if real and gamepad.playing():       # a picture of a running world is old at once
            why.append("THE GAME IS RUNNING (in front): the world moves while I read this; park it or act")
    except Exception as e: why.append(f"whether the game runs is not known ({type(e).__name__})")
    try:
        if hasattr(body, "look") and not getattr(getattr(body, "eyes", None), "film", True): body.look()   # the loop body: a fresh picture
        read = getattr(body, "read", None) or body.reading                # LiveBody.read | LoopBody.reading (20 Dec: AttributeError)
        d, l = units.light(body)
        if gamepad.blind(d, l): why.append(f"dark round me and no light on me (dark {d:.0%}, light {l:.0%})")
        if getattr(body, "keys_down", lambda: [])(): why.append(f"keys still down {body.keys_down()}")
        n, e = read("night"), read("enemy")
        near = lambda x: x["tiles"] if isinstance(x, dict) else math.hypot(*x[:2])      # the reader's dicts, or a told [east, up]
        if e.known and any(near(x) < 6 for x in (e.value or [])): why.append("something within 6 tiles")
        if not n.known: why.append("day or night unknown")
        elif n.value and not e.known: why.append("night, and what is near me is not told: look")
    except Exception as x:
        why.append(f"not seen ({type(x).__name__}: {x})")
    return "safe to stop" if not why else "NOT SAFE TO LEAVE: " + "; ".join(why)


def show(r, say, depth=0):
    import spine
    pad = "  " * depth; own = spine.owner(r)
    say(f"{pad}{r.unit} {r.target}: {r.got.upper()}" + (f"  (owner of the fix: {own})" if own else ""))
    say(f"{pad}  expected: {r.expected}"); say(f"{pad}  seen:     {r.seen or '-'}" + (f"\n{pad}  why:      {r.why}" if r.why else ""))
    for p in r.parts: show(p, say, depth + 1)


def do(name, target, body=None, mode="live", board=None, state=STATE, trace=None, need=None, say=print, causes=None):
    """One unit through spine.Run. Prints expected, seen, result, owner, picture, the board line. Keeps the missed set."""
    import spine
    board = board if board is not None else spine.Board(cond=lambda: conditions(body.read))
    R = make_run(body, mode, board, state, need, trace); r = R.do(name, **target); save_state(R, state)
    show(r, say); own = spine.owner(r)
    say(f"result:   {r.got}" + (f"; owner of the fix: {own}" + ("" if r.got == spine.REFUSED else "; reflect, then `live.py found \"why\"` before this call again") if own else ""))
    say(f"picture:  {r.picture or 'none (done, or refused before acting)'}")
    say(f"board:    {board_line(board, name, mode)}")
    if not r.ok and causes: causes_say(name, say, causes)
    return r


SEQ_LINES = 12                                    # most lines a seq file may carry
SEQ_SECONDS = 60.0                                # default total budget of one seq (--for-seconds)


def seq_lines(text):
    """A seq file -> [(number, words, tells)]: one unit call a line, the words after `do`; blank and # lines skipped.
    `--tell NAME JSON` on a line is that line's own telling (quote a JSON with spaces)."""
    import shlex
    out = []
    for i, ln in enumerate(text.splitlines(), 1):
        if not ln.strip() or ln.strip().startswith("#"): continue
        w = shlex.split(ln, posix=True); words, tells = [], []
        while w:
            x = w.pop(0)
            if x == "--tell":
                if len(w) < 2: raise ValueError(f"line {i}: --tell NAME JSON")
                tells.append((w.pop(0), json.loads(w.pop(0))))
            else: words.append(x)
        out.append((i, words, tells))
    return out


def seq_guess(lines):
    """A floor on the seconds a file takes: each line's own seconds (+ wait), else its unit's budget + settle. The real cost is
    higher (looks, keys, settles inside parts); the wall clock is also checked before every line."""
    import units
    U = {u.name: u for u in units.UNITS}; s = 0.0
    for _, w, _ in lines:
        t = parse_target(w[1:]); u = U.get(w[0])
        s += float(t.get("seconds", 0) or 0) + float(t.get("wait", 0) or 0) or ((u.budget + u.settle) if u else 0.0)
    return s


def seq_vitals(body):
    """life (None = unknown), slain, menu (None = unknown): the readings a sequence is stopped by."""
    v = {}
    try: v = body.vitals() or {}
    except Exception: pass
    m = None
    try:
        r = (getattr(body, "read", None) or body.reading)("menu"); m = bool(r.value) if r.known else None
    except Exception: pass
    return v.get("life"), bool(v.get("slain")), m


def seq(lines, body, mode="live", board=None, state=STATE, trace=None, need=None, say=print, causes=None,
        front=None, park=None, tell=None, seconds=SEQ_SECONDS, clock=time.time):
    """Several units in one program: one front before the first line, one park on every way out. Each line goes through do()
    (the same Run, refusals, lock, trace, board, state). Stops at the first line not done, on a life drop, on death, on a menu
    that was not there at the start, or on the wall clock. -> (done count, why stopped or None)."""
    import units, spine
    names = {u.name for u in units.UNITS}
    bad = [f"line {i}: no unit '{w[0] if w else ''}'" for i, w, _ in lines if not w or w[0] not in names]
    guess = seq_guess(lines) if not bad else 0.0
    why = (f"{len(lines)} lines; at most {SEQ_LINES} a file" if len(lines) > SEQ_LINES else "; ".join(bad) if bad
           else f"the lines need at least {guess:.1f} s; the budget is {seconds:g} s" if guess > seconds else None)
    if why: say(f"seq:      REFUSED before any key: {why}"); return 0, "refused: " + why
    board = board if board is not None else spine.Board(cond=lambda: conditions(body.read))
    t0 = clock(); done = 0; stop = None
    life0, _, menu0 = seq_vitals(body)
    try:
        if front: front()
        for k, (i, w, tl) in enumerate(lines):
            if k:
                life, slain, menu = seq_vitals(body)
                if slain: stop = "slain: the death text shows"
                elif life is not None and life0 is not None and life < life0: stop = f"hit during the sequence: life {life0:g} -> {life:g}"
                elif menu and menu0 is False: stop = "a menu shows that was not there at the start"
                elif clock() - t0 > seconds: stop = f"the budget of {seconds:g} s is used ({clock() - t0:.1f} s)"
                if stop: say(f"seq:      STOP before line {i}: {stop}"); break
            for n, v in tl: (tell or (lambda n, v: None))(n, v)
            say(f"seq:      line {i}: {' '.join(w)}")
            r = do(w[0], parse_target(w[1:]), body=body, mode=mode, board=board, state=state, trace=trace, need=need, say=say, causes=causes)
            if not r.ok:
                stop = f"line {i} '{' '.join(w)}' {r.got}: expected {r.expected}; seen {r.seen or '-'}" + (f"; why {r.why}" if r.why else "")
                say(f"seq:      STOP at {stop}"); k += 1; break
            done += 1
        else: k = len(lines)
        rest = lines[k:] if stop else []
        for i, w, _ in rest: say(f"seq:      not run: line {i}: {' '.join(w)}")
        if not stop:
            life, slain, _ = seq_vitals(body)
            if slain or (life is not None and life0 is not None and life < life0):
                stop = "slain at the end" if slain else f"hit during the sequence: life {life0:g} -> {life:g}"; say(f"seq:      after the last line: {stop}")
        say(f"seq:      {done} of {len(lines)} done" + (f"; stopped: {stop}" if stop else ""))
    finally:
        if park: park()                                     # every way out: done, a miss, a hit, an exception
    return done, stop


def look_for(name, body, need=None, say=print):
    """A picture, and which readings `name` needs that are unknown now: the pilot looks at the picture and tells them."""
    import units, readers
    U = {u.name: u for u in units.UNITS}.get(name); names = U.needs if U else readers.FAST + readers.LOOK_ONLY + readers.DERIVED
    say(f"picture:  {body.picture('look')}")
    import scene; say(scene.lit_line())                    # the lit moment of the last Shift tap, not this (dark) frame
    try:                                                   # where my light ends, and how (sight.py; 21 Dec: "dead end" was the edge of my light)
        import sight; say(sight.line(sight.sight(body.grab((0, 0, 1456, 819)))))
    except Exception as e: say(f"sight:    not read ({type(e).__name__}: {e})")
    try:                                                   # 24 Dec: the things I know by their picture (known.py), at any light, one line each; 0.4 s, looks only
        import known
        for q in known.find_known(body.grab((0, 0, 1456, 819))): say(known.line(q))
    except (Exception, SystemExit) as e: say(f"known:    not read ({type(e).__name__}: {e})")      # SystemExit: gamefiles found no installed game
    try:                                                   # 22 Dec rehearsal: three steps lost to 'missed before' because no look said it
        ms = sorted({m[0] for m in load_state().get("missed", [])})
        if ms: say(f"missed:   {', '.join(ms)}: name the cause first (`found why=...` as the step's first line, or live.py found \"why\")")
    except Exception: pass
    for n in names:
        r = body.read(n); say(f"  {n:9s} {'known ' + json.dumps(r.value, default=str) if r.known else 'UNKNOWN'}  ({r.why})")
    if U:
        unknown = [n for n in U.needs if not body.read(n).known]
        say(f"{name} needs: " + (", ".join(unknown) + "  -> look at the picture and `live.py tell NAME JSON`" if unknown else "all known"))


def enemy_look(body, n=3, gap=.1, say=print):
    """The reading "enemy" in one line for the layer that looks: n pictures `gap` s apart (the reader needs things that move),
    nothing pressed. Known only when the reader holds by count (readers_score.json) or the look told it; else UNKNOWN, with what
    the unproven reader saw as a hint (never to act on)."""
    import enemy, readers
    pics = []
    for i in range(n):
        if i: (body.wait if hasattr(body, "wait") else time.sleep)(gap)
        pics.append(body.grab((0, 0, 1456, 819)).copy())
    v = readers.enemy_from(pics); r = readers.read("enemy", fast={"enemy": v})
    say(enemy.line(v) if r.known else f"enemy: UNKNOWN ({r.why}); unproven hint: {enemy.line(v)[7:]}")
    return r


def name_ask(body, dx, dy, settle=.15, say=print, sleep=time.sleep, log=None):
    """Design 10.1, rule 10 (22 Dec): a world sense proposes, the game confirms. The pointer goes on the tile (dx, dy) from my feet
    (as the body's pointer channel counts tiles), nothing is pressed, and the game prints the name of what is there, or nothing.
    -> (hint: bool, crop path). The crop is the place right of and under the pointer, enlarged: the name line if the game drew one,
    and "nothing" as evidence I can look at too. One line is kept in runs/names.jsonl. The pointer is NOT put back:
    this call is for a moment when no loop runs (the loop owns the pointer; main() refuses while its lock is fresh)."""
    import name_at, units
    from PIL import Image
    at = (units.ME[0] + (float(dx) + .5) * units.TILE, units.FEET - (float(dy) + .5) * units.TILE)
    t0 = time.time(); body.gp.point(*at); sleep(settle); pic = body.grab((0, 0, 1456, 819)); took = time.time() - t0
    k = pic.shape[1] / 1456.0; pat = (at[0] * k, at[1] * k)          # the grab is the window's own pixels (1920 wide), `at` is in reference points
    text, hint = name_at.name_at(pic, pat); named = hint is not None
    # 22 Dec, checked on the player's goblin film before any live use: name_at's outlined-white test missed a plain "Goblin Sorcerer:
    # 17/40" and took a snow cloud over a platform for a name. So its verdict is only a hint; the place right of and under the pointer
    # is always kept, enlarged, and the verdict is what is READ there (my look now; the hover-line reader when it holds).
    x, y = int(pat[0]), int(pat[1]); h, w = pic.shape[:2]
    cut = np.ascontiguousarray(pic[max(0, y - int(50 * k)):min(h, y + int(60 * k)), max(0, x - int(90 * k)):min(w, x + int(230 * k)), :3])
    crop = Image.fromarray(cut).resize((cut.shape[1] * 2, cut.shape[0] * 2), Image.NEAREST)
    path = os.path.join(RUNS, time.strftime("name_%H%M%S") + f"_{int(t0 * 1000) % 1000:03d}.png"); crop.save(path)
    line = dict(t=round(t0, 2), at=[dx, dy], hint=named, text=text, crop=path, took=round(took, 3))
    try:
        with open(log or os.path.join(RUNS, "names.jsonl"), "a", encoding="utf-8") as f: f.write(json.dumps(line) + "\n")
    except OSError: pass
    say(f"name:     pointer on ({dx:g}, {dy:g}) tiles, {took * 1000:.0f} ms; READ {path}  (hint only: {'a name line' if named else 'no name line'})")
    return named, path


def name_sweep(body, row, x0, x1, step=2.0, seconds=0.0, settle=.12, say=print, sleep=time.sleep, log=None, cursor=None, clock=time.time):
    """Many asks in one call (22 Dec, for the validation flight: my look costs 20-40 s, a creature has moved by then). The pointer
    steps along the tile row `row` (rows as name_ask counts them; several rows as a list) from x0 to x1 every `step` tiles, nothing
    pressed; at each stop the place beside the pointer is kept. One sheet per sweep (runs/sweep_HHMMSS_mmm.jpg, each crop x2 with its
    tile and name_at's hint) and one line per stop in runs/names.jsonl; with seconds > 0 the sweep repeats until then and only
    sweeps with a hint, and the first and last, keep their sheet (the film keeps all of it). Ends at once, with the reason, when the
    pointer is not where I put it: the player has taken the mouse. -> (sheets, stops, hints, why_ended)."""
    import name_at, units
    from PIL import Image, ImageDraw
    rows = list(row) if isinstance(row, (list, tuple)) else [row]
    xs = []; x = float(x0)
    while (x <= x1 + 1e-6) if step > 0 else (x >= x1 - 1e-6): xs.append(x); x += step
    cursor = cursor or (lambda: __import__("win32api").GetCursorPos())
    sheets, stops, hints, why, last, t_end, n = [], 0, 0, "swept", None, clock() + seconds, 0
    while True:
        cells = []; got = 0; t0 = clock()
        for dy in rows:
            for dx in xs:
                if last is not None:
                    now = cursor()
                    if abs(now[0] - last[0]) > 4 or abs(now[1] - last[1]) > 4: why = "the pointer is not where I put it (the player took the mouse): stopped"; break
                at = (units.ME[0] + (dx + .5) * units.TILE, units.FEET - (dy + .5) * units.TILE)
                last = body.gp.point(*at); sleep(settle); pic = body.grab((0, 0, 1456, 819))
                k = pic.shape[1] / 1456.0; px, py = int(at[0] * k), int(at[1] * k); h, w = pic.shape[:2]      # window pixels; `at` is in reference points
                text, hint = name_at.name_at(pic, (px, py))
                cut = np.zeros((int(90 * k), int(320 * k), 3), np.uint8); src = pic[max(0, py - int(40 * k)):min(h, py + int(50 * k)), max(0, px - int(40 * k)):min(w, px + int(280 * k)), :3]
                cut[:src.shape[0], :src.shape[1]] = src[:cut.shape[0], :cut.shape[1]]; cells.append((dx, dy, hint is not None, cut)); stops += 1; got += hint is not None
                try:
                    with open(log or os.path.join(RUNS, "names.jsonl"), "a", encoding="utf-8") as f:
                        f.write(json.dumps(dict(t=round(time.time(), 2), at=[dx, dy], hint=hint is not None, sweep=n)) + "\n")
                except OSError: pass
            if why != "swept": break
        hints += got; n += 1; more = why == "swept" and clock() < t_end
        if cells and (got or n == 1 or not more):
            cols = 3; W = Image.new("RGB", (cols * 640, -(-len(cells) // cols) * 180)); d = ImageDraw.Draw(W)
            for i, (dx, dy, hint, cut) in enumerate(cells):
                ox, oy = (i % cols) * 640, (i // cols) * 180
                W.paste(Image.fromarray(cut).resize((640, 180), Image.NEAREST), (ox, oy))
                d.rectangle([ox, oy, ox + 639, oy + 179], outline=(255, 220, 0) if hint else (70, 70, 70)); d.text((ox + 4, oy + 2), f"({dx:g}, {dy:g}){' hint' if hint else ''}", fill=(255, 255, 0))
            path = os.path.join(RUNS, time.strftime("sweep_%H%M%S") + f"_{int(time.time() * 1000) % 1000:03d}.jpg"); W.save(path, quality=85); sheets.append(path)
            say(f"sweep {n}:  {len(cells)} stops in {clock() - t0:.1f} s, {got} hint(s); READ {path}")
        if not more: break
    say(f"name:     {n} sweep(s), {stops} stops, {hints} hint(s); ended: {why}")
    return sheets, stops, hints, why


def parse_target(words):
    out = {}
    for w in words:
        k, _, v = w.partition("=")
        try: out[k] = json.loads(v)
        except ValueError: out[k] = v
    return out


ALIASES = {"light": "torch", "roof": "place", "walk": "walk", "dig": "dig1", "strike": "strike"}


def alias(cmd, way, tiles=None, seconds=None, wait=None):
    """The old verbs as `do`: light [east|west], walk east|west [--tiles N], dig WAY [--tiles N], strike left|right, roof."""
    t = {}
    if cmd == "light": t["way"] = WAYS.get(way or "east", way or "right")
    if cmd == "walk": t.update(way=way, n=int(tiles or 20))
    if cmd == "dig": t["way"] = WAYS.get(way, way)
    if cmd == "dig" and tiles: t["n"] = int(tiles); return "dig", t
    if cmd == "strike":
        t["way"] = WAYS.get(way, way)
        if seconds: t["seconds"] = seconds
        if wait: t["wait"] = wait
    return ALIASES[cmd], t


def film_path(log=None):
    """The film named in core/film_me.log ("Files: E:\\Claude Play Games\\videos\\claude_13.*" -> the .mkv). The folder has spaces:
    the name runs to the end of the line, never to the first space (the `E:\\Claude.mkv` of 20 Dec)."""
    try: txt = open(log or os.path.join(HERE, "film_me.log"), encoding="utf-8").read()
    except OSError: return None
    if "Files: " not in txt: return None
    return txt.split("Files: ")[1].splitlines()[0].strip().rstrip("*").rstrip(".") + ".mkv"


def filmers():
    """Process ids of every running film_me.py (by command line), whoever started it."""
    import subprocess
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                              "Where-Object { $_.CommandLine -like '*film_me.py*' } | ForEach-Object { $_.ProcessId }"],
                             capture_output=True, text=True, timeout=20).stdout
        return [int(x) for x in out.split() if x.strip().isdigit()]
    except Exception:
        return None


def recorder(minutes=30, running=filmers, start=None, say=print):
    """A film of every live call, without ever ending one: a running film_me.py (the pilot's, or one an earlier call started) is
    used as it is; only when none runs is one started, and it is never cut here (20 Dec: each `do` wrote film_me.stop at its end,
    and that stop file ended the pilot's background film_me.py too). It ends by its own minutes, F8, or the pilot's film_me.stop."""
    ids = running()
    if ids: return f"running (film_me.py pid {', '.join(map(str, ids))}): {film_path() or 'name in its own console'}"
    if ids is None: say("film:     could not list processes; starting a filmer")
    (start or (lambda: record.film(minutes=minutes)))(); t = time.time(); path = None
    while time.time() - t < 6 and not path: time.sleep(.2); path = film_path()
    return f"started film_me.py ({minutes} min, not cut by this call): {path or 'see core/film_me.log'}"


def lamp_of(own):
    """--own: light means the pilot has switched on already (worn, drunk, summoned); nothing reads armour or buffs yet. The torch
    on the bar is assumed owned. -> a means.Light for agent.walk: a hands-free means on = the sword stays in hand at night."""
    import means
    on = [o.strip() for o in (own or "").split(",") if o.strip()]
    return means.Light(["Torch"] + on, on=on)


# ---------------------------------------------------------------- the running loop (core/loop.py): one long process, commands down, events up
INBOX = os.path.join(HERE, "loop_inbox.jsonl")     # down: one JSON line per command, written by `live.py send` (which presses nothing)
ORDERS = os.path.join(HERE, "orders.json")         # the standing orders, data: kept across runs
LOOP_CMDS = ("set_stance", "drop_stance", "set_task", "set_orders", "found", "tell", "stop", "until", "safe")
MOVED = 60                                         # screen pixels: the pointer away from where I put it = the player took the mouse
# 21 Dec, Journey window: I started a loop while the last one still ran; every order was taken twice and that batch was void, and
# nothing stopped it. One live loop at a time: a lock file with a heartbeat (no process lookup: a dead loop's lock goes stale).
LOCK = os.path.join(HERE, "loop.lock")
LOCK_START, LOCK_BEAT = 30.0, 5.0                  # s a lock is believed with no beat: while it starts (preflight) / once it ticks


def lock_read(path=LOCK):
    try: return json.load(open(path, encoding="utf-8"))
    except Exception: return None


def lock_fresh(path=LOCK, now=None):
    """The lock of a loop that runs (its last beat is younger than it promised), or None. A lock that cannot be read but was
    written in the last 2 s is another start in the middle of its write: fresh."""
    now = time.time() if now is None else now; d = lock_read(path)
    if d is None:
        try: return dict(pid="?", started=now, beat=now, ttl=2.0) if now - os.path.getmtime(path) <= 2.0 else None
        except OSError: return None
    return d if now - d.get("beat", 0) <= d.get("ttl", 0) else None


def lock_take(path=LOCK, now=None, pid=None):
    """-> (True, note): the lock is mine (note says when a dead one was taken over); (False, why): a loop runs, do not start."""
    now = time.time() if now is None else now; pid = os.getpid() if pid is None else pid; note = ""
    for _ in range(2):
        try: fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            d = lock_fresh(path, now)
            if d: return False, (f"a loop is already running (pid {d.get('pid')}, started {time.strftime('%H:%M:%S', time.localtime(d.get('started', 0)))}, "
                                 f"last beat {now - d['beat']:.1f} s ago)")
            old = lock_read(path) or {}; note = f"took over a dead lock (pid {old.get('pid')}, last beat {now - old.get('beat', now):.0f} s ago)"
            try: os.remove(path)
            except OSError: pass
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f: json.dump(dict(pid=pid, started=now, beat=now, ttl=LOCK_START), f)
        return True, note
    return False, "the lock could not be taken (another start at the same moment)"


def lock_beat(path=LOCK, now=None, pid=None):
    """Once a second from the loop: the lock is still mine. -> False when another loop holds it (mine stalled past LOCK_BEAT and
    was taken over): this loop must end. A missing or unreadable lock is written again as mine."""
    now = time.time() if now is None else now; pid = os.getpid() if pid is None else pid; d = lock_read(path)
    if d and d.get("pid") != pid: return False
    d = dict(pid=pid, started=(d or {}).get("started", now), beat=now, ttl=LOCK_BEAT)
    try:
        with open(path + ".mine", "w", encoding="utf-8") as f: json.dump(d, f)
        os.replace(path + ".mine", path)
    except OSError: pass                           # a reader had it open: the next beat, a second on, writes it
    return True


def lock_release(path=LOCK, pid=None):
    d = lock_read(path)
    if d and d.get("pid") == (os.getpid() if pid is None else pid):
        try: os.remove(path)
        except OSError: pass


def events_path(): return os.path.join(RUNS, time.strftime("%Y%m%d") + ".events.jsonl")


def event_writer(path=None, say=None):
    """Append events with a running number n (per file); say(e) also prints them when given."""
    path = path or events_path()
    try: n = sum(1 for _ in open(path, encoding="utf-8"))
    except OSError: n = 0
    k = [n]
    def w(e):
        k[0] += 1; e = dict(n=k[0], wall=time.strftime("%H:%M:%S"), **e)
        with open(path, "a", encoding="utf-8") as f: f.write(json.dumps(e, default=str) + "\n")
        if say: say(e)
    w.path = path; return w


def load_orders(path=ORDERS):
    try: return json.load(open(path, encoding="utf-8"))
    except Exception: return {}


def line_of(cmd, args):
    """The words of a `send` as the line the loop reads (an inbox line, or a line of a --first file). Writes nothing."""
    import holds
    if cmd not in LOOP_CMDS: raise ValueError(f"send: one of {LOOP_CMDS}")
    line = dict(cmd=cmd, sent=time.time())
    if cmd in ("set_stance", "drop_stance", "set_task"):
        if not args: raise ValueError(f"send {cmd} NAME key=value ...")
        line.update(name=args[0], p=parse_target(args[1:]))
    elif cmd == "set_orders":
        line["orders"] = holds.PLAYER_ORDER if args == ["player"] else json.loads(open(args[0][1:], encoding="utf-8").read()) if args and args[0].startswith("@") else json.loads(" ".join(args))
    elif cmd in ("found", "safe"): line["why"] = " ".join(args)
    elif cmd == "until": line["conds"] = list(args)
    elif cmd == "tell": line.update(name=args[0], value=json.loads(args[1]))
    return line


def send(cmd, args, inbox=INBOX, orders=ORDERS):
    """One command down to the running loop (a line in the inbox). No key. set_orders also writes orders.json."""
    line = line_of(cmd, args)
    if cmd == "set_orders": json.dump(line["orders"], open(orders, "w", encoding="utf-8"), indent=1)
    with open(inbox, "a", encoding="utf-8") as f: f.write(json.dumps(line) + "\n")
    return line


def read_inbox(inbox, pos):
    """New command lines since byte `pos` -> (new pos, [commands])."""
    try:
        with open(inbox, "rb") as f:
            f.seek(pos); raw = f.read()
    except OSError: return pos, []
    end = raw.rfind(b"\n") + 1; out = []
    for ln in raw[:end].splitlines():
        try: out.append(json.loads(ln))
        except ValueError: pass
    return pos + end, out


def dispatch(L, c, orders=ORDERS, checked=None):
    """One command to the Loop. -> True when it is stop. checked: what names_against_screen gave for this told bar already (warm_start)."""
    cmd = c.get("cmd")
    if cmd == "stop": return True
    # 22 Dec, rule 7: a pilot's stance or task under no goal or a goal that is over is remarked, and goes (23 Dec). No goal attached
    # (tests, film): nothing said.
    import goalrec; goalrec.pilot_remark(L, c)       # shared with rehearse.py
    if cmd == "set_stance": L.set_stance(c["name"], **c.get("p", {}))
    elif cmd == "drop_stance": L.drop_stance(c["name"]); L._emit("stance dropped", unit=c["name"])
    elif cmd == "set_task": L.set_task(c["name"], **c.get("p", {}))
    elif cmd == "set_orders": L.set_orders(c["orders"])
    elif cmd == "found": L.found(c.get("why", ""))
    elif cmd == "safe": L.mark_safe(c.get("why") or "a look called it safe")          # 22 Dec, rule 12: the target of the holding state `back`
    elif cmd == "until": L.orders["until"] = list(c.get("conds", ())); L.until_said = set(); L._emit("until set", seen=L.orders["until"])
    elif cmd == "tell":
        import readers
        value, chk = c["value"], None
        if c["name"] == "names": value, chk = checked or names_against_screen(L.body, value)      # 23 Dec: checked against the screen first
        readers.tell(c["name"], value, by="pilot")
        if c["name"] == "names" and hasattr(L.body, "bar"): L.body.bar = dict(value)
        L._emit("told", unit=c["name"], seen=value)
        if chk: L._emit(chk.pop("event"), **chk)
    else: L._emit(REFUSED_CMD, why=f"unknown command {cmd}")
    return False


REFUSED_CMD = "command refused"


def names_against_screen(body, value):
    """A told bar checked against the name the game writes above the bar for the lit slot (check_told_names). -> (bar, event or None).
    Only for a body that sees a game picture (live or film); stand-ins and errors leave the told bar as it is, said."""
    if not hasattr(body, "crop") or not hasattr(body, "reading"): return value, None
    try:
        if getattr(body, "a", None) is None: body.look()
        lit = body.reading("lit"); lit = lit.value if lit.known else None
        try: import hotbar; guess = [hotbar.item(nm) for k, nm in hotbar.read(body.crop, lit)[0] if nm and k == lit] if lit else []
        except Exception: guess = []
        bar, e = check_told_names(body.a, lit, value, cands=guess)
        if lit:
            try: body._names_checked = (lit, icon_sig(body.crop, lit))
            except Exception: body._names_checked = (lit, None)
        return bar, e
    except Exception as x: return value, dict(event="names unchecked", why=f"{type(x).__name__}: {str(x)[:80]}")


NAMES_AGAIN = 5.0                # s until a name line that could not be read is looked at again (the backdrop has moved on)


def names_watch(L, body):
    """Each tick: when the lit slot changes and the bar was told, the told name for it is checked against the screen once
    (check_told_names); a correction changes the bar and is an event. The reading runs in the text reader's own process: in here it held the
    tick for 3-5 s with the walk's key down (23 Dec: 17:24:18 a stair 25 tiles into the dark, 17:53:53 off an edge: deaths 93, 94)."""
    if not getattr(body, "bar", None) or getattr(body, "text", None) is None or getattr(body, "a", None) is None: return
    try:
        for r in body.__dict__.pop("_names_new", ()):
            e, n = dict(r["event"]), str(r["lit"]); again = e["event"] == "names unchecked"
            if e["event"] == "names corrected":
                import readers; body.bar = dict(body.bar, **{n: r["bar"][n]}); readers.tell("names", dict(body.bar), by="screen")
            first = getattr(body, "_names_said", None) != (n, e["event"]); body._names_said = (n, e["event"])
            if (getattr(body, "_names_checked", None) or (0,))[0] == r["lit"]: body._names_checked = (r["lit"], body.now() + NAMES_AGAIN if again else None)
            if e["event"] != "names checked" and first: L._emit(e.pop("event"), **e)
        r = body.reading("lit"); lit = r.value if r.known else None
        was = getattr(body, "_names_checked", None)
        if not lit or was and was[0] == lit and not (isinstance(was[1], float) and body.now() >= was[1]): return
        if body.text.give(("names", body.a[:round(TITLE[3] * body.a.shape[1] / 1920.0) + 2].copy(), lit, dict(body.bar)), body.now()): body._names_checked = (lit, None)
    except Exception as x:
        L._emit("names unchecked", why=f"{type(x).__name__}: {str(x)[:80]}")


def tick_writer(path=None):
    """The per-run tick trace: runs/YYYYMMDD_HHMMSS.ticks.jsonl, one line per tick (loop.py's row plus the body's cost per part, ms)."""
    path = path or os.path.join(RUNS, time.strftime("%Y%m%d_%H%M%S") + ".ticks.jsonl"); f = open(path, "a", encoding="utf-8")
    def w(row, cost=None):
        if cost: row = dict(row, ms={k: round(1000 * v, 1) for k, v in cost.items()})
        f.write(json.dumps(row, default=str) + "\n"); f.flush()
    w.path, w.close = path, f.close; return w


MAX_DT = .3                                       # s: a tick slower than this 5 times in a row = "too slow" (loop.py): the loop freezes


def places_attach():
    """The memory of the world I am in (core/places.py), or None: no world set or no pose = the loop runs exactly as before."""
    try:
        import places; P = places.attach()
        print("places:   " + (f"{P.world}: me {P.pose.line()}, {len(P.places)} places remembered" if P else "not attached (no world or no pose)"), flush=True); return P
    except Exception as e: print(f"places:   not attached ({type(e).__name__}: {e})", flush=True); return None


def start_check(L, first, body):
    """Asked while the game still stands: will this run have something to do? 23 Dec (death 90): a --first file whose `set_task go` was
    refused started all the same, with no task; I stood at night for 20 s. The first lines are judged in order by the
    loop's own refusals (loop.why_not); nothing is set, no key. -> None (it may start) or why not, with what clears it.
    A miss with no cause, a need not looked at, a part that does not hold: remarks of the loop (loop.remarks), not asked here.
    Dead: it may always start (the respawn wait has nothing to do on purpose)."""
    missed, failed, work, looked, said = set(L.missed), dict(L.failed), False, False, []
    def look():
        nonlocal looked
        if not looked: looked = True; body.look()
    try:
        try:
            look(); v = body.vitals()
            if v.get("slain") or (getattr(body, "crop", None) is not None and dead_now(body.crop)): return None
        except Exception: pass                                   # not read: judged as alive
        for c in first:
            cmd = c.get("cmd")
            if cmd == "found": L.missed.clear(); L.failed.clear()
            elif cmd == "tell":
                import readers
                readers.tell(c["name"], c["value"], by="pilot")      # told again at the start, checked against the screen there (dispatch)
            elif cmd in ("set_stance", "set_task"):
                try: r = L.why_not(cmd, c.get("name"), **dict(c.get("p") or {}))
                except Exception as e: r = (f"{type(e).__name__}: {e}", "")
                if r and cmd == "set_task":
                    return f"the first task '{c.get('name')}' is refused: {r[0]}" + (". Clears: `found why=\"the cause\"` as a line before it (or `live.py found \"the cause\"`)" if "found(why)" in r[0] else "")
                if r: said.append(f"stance '{c.get('name')}' is refused: {r[0]}")
                else: work = True
            if cmd == "set_task": break                          # the first task goes: what comes after it meets a running loop
        if work: return None
        return ("nothing to do: " + ("; ".join(said) if said else "no task and no stance in its first lines") + ", the game would run with me standing. "
                "Clears: a set_task or set_stance line in --first (step.py puts its own first lines there)")
    finally:
        L.missed.clear(); L.missed.update(missed); L.failed.clear(); L.failed.update(failed)
        for k, x in (("sig", None), ("same", 0.0)):              # that look was of a standing picture: not evidence that my grab is stale
            if hasattr(body, k): setattr(body, k, x)


WARM_WAIT = 5.0                                  # s at most for the two reader processes to come up (measured: .4 s, the game not running)


def warm_start(L, body, first):
    """While the game still stands, what the first commands and the first tick would pay for with the world running (23 Dec: 3 s with
    no key at every start, 9 of 10 night hits came while standing). Three costs: the told names checked against the screen (it was
    always this same parked picture: no look lies between start_check and the first commands); the two reader processes, whose first
    picture blocks in the pipe until they have imported; imports and first calls of the view. Decides nothing, sets no reading: what
    fails here is done, and said, where it was done before. -> {index in first: (bar, event)} for dispatch."""
    checked = {}
    for i, c in enumerate(first):
        if c.get("cmd") == "tell" and c.get("name") == "names": checked[i] = names_against_screen(body, c["value"])
    procs = []
    if hasattr(body, "text_events"):
        try:
            import text_proc, kills, marks
            if getattr(body, "text", None) is None: body.text = text_proc.TextProc()
            if getattr(L, "killc", None) is None: L.killc = kills.LoopKills()
            if L.killc.M is None: L.killc.M = marks.MarksProc()
            procs = [body.text, L.killc.M]
            for p in procs: p.give(None, 0.0)                    # answered with no events once it is up
        except Exception: pass
    try: import sunclock, places, view; view.from_picture(getattr(body, "a", None), 0.0, 0.0)      # thrown away: the first tick reads its own picture
    except Exception: pass
    t0 = time.time()
    while any(p.busy for p in procs) and time.time() - t0 < WARM_WAIT: time.sleep(.01)
    return checked


def run_loop(body, mode="live", hz=10.0, seconds=None, inbox=INBOX, orders=None, emit=None, sleep=time.sleep, board=None, keep=False, first=(), front_at=None, last_life=None,
             trace=None, max_dt=MAX_DT, beat=None, state=None, causes=None, places=None, goal=None, check_start=False, raise_game=None):
    """The Loop (core/loop.py) with core/holds.py at about `hz` ticks a second until stop, `seconds`, the game not in front, or the
    player's mouse. Commands: new lines of the inbox. Events: emit (event_writer). On ANY exit (stop, error, Ctrl+C, not in front,
    mouse): the "stop" order is applied (default: freeze); after a pilot's stop a task it set runs to its end (guarded), then every
    key is let go and the game frozen. A run never ends with a key down. -> the Loop (L.cmds: (t, merged commands) when keep).
    check_start: start_check first; refused = nothing is raised, no tick (L.not_started = why). raise_game: called after it, the game to the
    front -> (the time it was raised, None) or (None, why not)."""
    import loop, holds, goalrec
    emit = emit or event_writer()
    if causes:                                   # a miss arrives with what stopped that unit before (the likeness step, at the moment of the miss)
        emit0 = emit
        def emit(e):
            if e.get("event") == "no outcome" and e.get("unit"):
                c = causes_for(e["unit"], causes)
                if c: e["before"] = [f"{d} ({by}) {w}" for d, by, w in c]
            emit0(e)
    S, T = holds.make()
    if board is None:
        import spine; board = spine.Board(cond=lambda: conditions(body.reading))
    # 22 Dec (film claude_65): the row was written when the loop wrote it, at the START of its tick, so what the tick spent after
    # that (the view: sight + scene + minimap, ~200 ms every other tick of a walk) was never in "ms" and the tick looked 60 ms
    # long while it took .25-.32 s. The row is now kept and written after the tick with every part's cost and the whole ("tick").
    pend = []
    tr = (lambda row: pend.append(row)) if trace else None

    def flush(took):
        for row in pend: trace(row, dict(getattr(body, "cost", None) or {}, tick=took))
        pend.clear()
    L = loop.Loop(body, S, T, mode=mode, clock=body.now, emit=emit, orders=load_orders() if orders is None else orders, board=board, trace=tr, max_dt=max_dt)
    L.places = places                             # 22 Dec: core/places.py (the live command attaches the world's memory; None: as before)
    goalrec.attach(L, goal)                       # 22 Dec: core/goalrec.Tracker (None: as before); its counters carry across runs (shared with rehearse.py)
    L.cmds = []; pos = os.path.getsize(inbox) if os.path.exists(inbox) else 0; t_start = body.now(); seen_ref = 0
    # 21 Dec: every new loop began with an empty missed set, so five misses in a row (15:01-15:04) each started clean. With `state`
    # (the live command passes STATE) what missed before, in a loop or a `do`, is still missed here, and what misses here is kept.
    if state: L.missed |= {" ".join(m) for m in load_state(state).get("missed", [])}
    L.not_started = start_check(L, first, body) if check_start else None
    checked = {}
    if not L.not_started and raise_game: checked = warm_start(L, body, first); front_at, L.not_started = raise_game()
    if L.not_started: L._emit("refused", unit="loop", why=L.not_started, owner="the caller"); return L
    # 20 Dec: a hit in the gap between the game coming to the front and my first tick was never reported (4 times; film claude_45:
    # 66 -> 59 at .1 s), because the loop's first reading had nothing to compare with. The game is frozen between runs, so the
    # life at the last run's end is the baseline (kept in last_life.json; ignored when older than 20 minutes or not a live run).
    if last_life:                                 # the path of that file (the live command passes LAST_LIFE; a film or a practice none)
        try:
            ll = json.load(open(last_life, encoding="utf-8"))
            if time.time() - ll["at"] < 1200 and ll.get("life") is not None: L.life = float(ll["life"])
        except Exception: pass
    mine = body.hands.cursor(); why, graceful = None, False; t_beat = [-9.0]

    def guarded():
        if beat and time.time() - t_beat[0] >= 1.0:                 # the one-loop lock (live only): mine still, said once a second
            t_beat[0] = time.time()
            if not beat(): return "another loop holds the lock (mine stalled and was taken over)"
        if not body.hands.front(): return "the game is not in front"
        c = body.hands.cursor()
        if mine is not None and c is not None and math.hypot(c[0] - mine[0], c[1] - mine[1]) > MOVED: return "the mouse was moved (the player)"
        return None

    def one_tick():
        nonlocal mine, seen_ref
        t_in = time.perf_counter(); body.look(); merged = L.tick(); flush(time.perf_counter() - t_in)
        if mode == "live": names_watch(L, body)                     # 23 Dec: a told name the screen contradicts is corrected
        if keep: L.cmds.append((round(body.now(), 2), merged))
        for r in body.refusals[seen_ref:]: L._emit("body refused", unit=r["channel"], why=r["why"])
        seen_ref = len(body.refusals); mine = body.hands.cursor()
        if body.eyes.film: body.eyes.advance(1.0 / hz)

    kb = getattr(body, "keys", {}); kb = {k: kb.get(k) for k in ("Left", "Right", "Jump", "MouseLeft", "SmartSelect", "_profile")}
    L._emit("loop started", seen=dict(mode=mode, hz=hz, orders=sorted(L.orders), keys=kb,
                                      gap=None if front_at is None else round(time.time() - front_at, 2)))   # seconds the game ran before my first tick
    goalrec.first_check(L, body.now())            # a checkpoint that passed while I thought is judged BEFORE the first commands
    for i, c in enumerate(first): dispatch(L, c, checked=checked.get(i))      # the first commands are there at the first tick: no gap in which I stand with nothing held
    try:
        while True:
            t0 = time.time()
            why = guarded()
            if why: break
            pos, cmds = read_inbox(inbox, pos)
            if any(dispatch(L, c) for c in cmds): why, graceful = "stop (the pilot)", True; break
            one_tick()
            if seconds is not None and body.now() - t_start >= seconds: why, graceful = f"{seconds:g} s over", True; break
            if not body.eyes.film: sleep(max(0.0, 1.0 / hz - (time.time() - t0)))
    except KeyboardInterrupt:
        why = "Ctrl+C"
    except EOFError:
        why, graceful = "film over", True
    except Exception as e:
        import traceback
        tb = traceback.extract_tb(e.__traceback__)[-1]; why = f"error {type(e).__name__}: {e} ({os.path.basename(tb.filename)}:{tb.lineno} {tb.line})"
    finally:
        try:
            L._emit("loop ending", why=why)
            if not L.frozen: L.stop()                                          # the "stop" order (default: freeze)
            t_end = body.now() + 15.0
            while graceful and not L.frozen and L.task and body.now() < t_end and not guarded():
                one_tick()
                if not body.eyes.film: sleep(1.0 / hz)
        except BaseException as e:
            L._emit("loop end error", why=f"{type(e).__name__}: {e}")
        finally:
            if not L.frozen: body.freeze(f"loop ended: {why}")
            else: body.let_go()
            L._emit("loop ended", why=why, seen=dict(keys_down=body.keys_down(), **({"IN_THE_AIR_falling_tiles_a_second": round(L.vy)} if L.fall_s >= L.FALL_S else {})))
            if state:
                try:
                    st = load_state(state); st["missed"] = sorted(k.split(" ", 1) for k in L.missed)
                    if L.notes: st.setdefault("notes", []).extend(dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), why=n) for n in L.notes)
                    for units, w in getattr(L, "unlocked", []): cause_keep(units, w, path=causes)
                    json.dump(st, open(state, "w", encoding="utf-8"), indent=1)
                except Exception as e: L._emit("state not kept", why=f"{type(e).__name__}: {e}")
            if places is not None:
                try: places.close(L)
                except Exception as e: L._emit("places not kept", why=f"{type(e).__name__}: {e}")
            if last_life and L.life is not None:
                try: json.dump({"life": L.life, "at": time.time()}, open(last_life, "w", encoding="utf-8"))
                except Exception: pass
    return L


def show_events(since=0, path=None, say=print):
    """The events after number `since`, one line each, with the picture path. -> the last number."""
    path = path or events_path(); last = since
    try: lines = open(path, encoding="utf-8").read().splitlines()
    except OSError: say(f"no events yet ({path})"); return since
    for ln in lines:
        try: e = json.loads(ln)
        except ValueError: continue
        if e.get("n", 0) <= since: continue
        last = e["n"]; rest = {k: v for k, v in e.items() if k not in ("n", "wall", "t", "event", "picture")}
        say(f"{e['n']:5d} {e.get('wall', '')} {e['event']:15s} " + " ".join(f"{k}={json.dumps(v, default=str)[:90]}" for k, v in rest.items())
            + (f"\n      picture: {e['picture']}" if e.get("picture") else ""))
    return last


def selftest():
    """The guards without the game: a stand-in Game, keys on paper, the window and the mouse faked. No key reaches Windows."""
    import game, gamepad, terra_io, win32api
    from world import State
    front = [True]; cur = [(500, 500)]
    gamepad.hwnd = lambda: 1; terra_io.is_foreground = lambda h: front[0]; win32api.GetCursorPos = lambda: cur[0]

    class Pic:
        def __init__(self, v): self.v = v
        def crop(self, h, box): return np.full((40, 200, 3), self.v, np.uint8)

    class G:
        def __init__(self): self.keys = game.Keys(True); self.s = Pic(0); self.foe_bars = []; self.queue = []; self.was = None
        def sense(self):
            q = self.queue.pop(0)
            if isinstance(q, Exception): raise q
            return q
        def act(self, i): self.keys.hold({0x44} if i.side > 0 else set())
    ok = True

    def check(good, what):
        nonlocal ok
        ok = ok and good; print(("ok   " if good else "BAD  ") + what)
    g = G(); io = Live(g); grid = np.zeros((3, 3), np.int8)
    g.queue = [State(t=0, life=80, grid=grid), State(t=.1, life=80, grid=grid), State(t=.2, life=0), State(t=.3, life=80)]
    a = io.sense(); b = io.sense(); c = io.sense()
    check(a.grid is grid and b.grid is None and io.same_grid == 1, "the same ground reading twice: the second is None (walk's 'blind' can fire)")
    check(c.life == 80 and not c.life_known and io.unknown == 1, "hearts gone from the picture: life kept at 80, marked unknown, not 0")
    io.act(Intent(side=1)); n = len(g.keys.log); io.last_act -= .6; io.act(Intent(side=1))
    check(len(g.keys.log) == n + 1 and g.keys.log[-1][1:] == (0x44, True) and io.resends == 1, "after .6 s without a key call the held D is sent again (the keeper let it go)")
    io.act(Intent(side=1)); check(len(g.keys.log) == n + 1, "no gap: nothing sent again")
    front[0] = False
    try: io.sense(); check(False, "not in front ends the verb")
    except Stop as e: check(str(e) == "not in front", "not in front ends the verb: " + str(e))
    front[0] = True; cur[0] = (700, 500)
    try: io.sense(); check(False, "a foreign mouse move ends the verb")
    except Stop as e: check(str(e) == "mouse moved", "a foreign mouse move ends the verb: " + str(e))
    cur[0] = io.cursor; io.wall = time.time() - 1
    try: io.sense(); check(False, "the wall clock ends the verb")
    except Stop as e: check(str(e) == "wall clock", "the wall clock ends the verb (State.t may stand still)")
    io.wall = None; g.queue = [game.Away("bag open")]
    try: io.sense(); check(False, "game.Away ends the verb")
    except Stop as e: check(str(e) == "bag open", "game.Game(leave=True) raising Away ends the verb: " + str(e))
    io.free(); check(not g.keys.down and g.keys.log[-1][1:] == (0x44, False), "free(): D let go, nothing down")
    L = lamp_of("Mining Helmet, Shine Potion"); k = (0, 48)
    check(L.step("ground ahead", True, 0.0, k, TORCH) == (None, None) and lamp_of(None).step("ground ahead", True, 0.0, k, TORCH) == (TORCH, None),
          "--own: a worn helmet keeps the torch out of the hand at night; without --own the torch as before")
    interface_selftest(check)
    one_path_selftest(check)
    flags_selftest(check)
    lock_selftest(check)
    missed_selftest(check)
    seq_selftest(check)
    causes_selftest(check)
    goal_selftest(check)
    src = open(os.path.abspath(__file__), encoding="utf-8").read().lower(); src = src[:src.index("\ndef selftest")] + src[src.index("\ndef main"):]
    check("0x1b" not in src and "vk_escape" not in src, "no Escape key code (0x1B, VK_ESCAPE) in live.py outside this test")
    print("ALL OK" if ok else "SOMETHING IS WRONG"); return ok


def interface_selftest(check):
    """The narrow interface on the stand-in world (units.StandIn): do, the missed set kept across calls, found, board, next, aliases,
    the stop line. Temporary state, board and trace files; no key reaches Windows."""
    import tempfile, spine, units
    d = tempfile.mkdtemp(); st, tr = os.path.join(d, "state.json"), trace_to(os.path.join(d, "t.jsonl"))
    T = [0.0]
    def clock(): T[0] += .05; return T[0]
    b = spine.Board(os.path.join(d, "board.json")); q = lambda *a: None
    def call(name, body, **t):
        return do(name, t, body=body, mode="practice", board=b, state=st, trace=tr, need=lambda ns: [(n, "unknown") for n in ns if n in body.unknown], say=q)
    r = call("torch", units.StandIn(clock), way="right")
    check(r.got == spine.REFUSED and spine.owner(r) == "key", "do torch before the key holds: refused, owner key")
    check(next_unit(b, "practice").name == "key", "next: the key (lowest, nothing under it)")
    for _ in range(10): call("key", units.StandIn(clock), slot=4)
    check(b.holds("key", "practice") and next_unit(b, "practice").name == "torch", "ten keys done: the key holds; next is the torch")
    r = call("torch", units.StandIn(clock, torch=False), way="right")
    check(r.got == spine.NO_OUTCOME and spine.owner(r) == "torch" and r.picture is None, "a torch that lights nothing: no outcome, owner torch")
    r = call("torch", units.StandIn(clock), way="right")                       # a new program: the missed set came from the file
    check(r.got == spine.REFUSED and "do not retry" in r.why, "the next call (a new Run, state from the file) is refused until found")
    R = make_run(units.StandIn(clock), "practice", b, st, trace=tr); R.found("the stand-in torch was broken"); save_state(R, st)
    check(load_state(st)["missed"] == [] and "broken" in load_state(st)["notes"][-1], "found: the missed set is empty, the note kept")
    r = call("torch", units.StandIn(clock), way="right"); check(r.ok, "after found the torch runs, and comes true")
    lines = [json.loads(x) for x in open(tr.path, encoding="utf-8")]
    check(all("owner" in x for x in lines if "unit" in x) and any(x.get("found") for x in lines), "every call left a trace line with its owner; found is in the trace")
    check(board_line(b, "key", "practice").endswith("HOLDS") and "0 of 0" in board_line(b, "walk"), "board lines: key holds (practice), walk 0 of 0 live")
    check(alias("light", "west") == ("torch", {"way": "left"}) and alias("walk", "east", 12) == ("walk", {"way": "east", "n": 12}) and alias("dig", "down") == ("dig1", {"way": "down"})
          and alias("dig", "down", 6) == ("dig", {"way": "down", "n": 6}) and alias("roof", None) == ("place", {}) and alias("strike", "west", None, 2.0, 5.0) == ("strike", {"way": "left", "seconds": 2.0, "wait": 5.0}),
          "old verbs are aliases of do: light, walk, dig, strike, roof")
    s = units.StandIn(clock); s.told["enemy"] = ([], 0.0); s.unknown = set()
    check(stop_line(s).startswith("NOT SAFE") and "dark" in stop_line(s), f"stop line in the dark with no light: {stop_line(s)}")
    s = units.StandIn(clock, night=False); s.told["enemy"] = ([], s.now())
    check(stop_line(s) == "safe to stop", f"stop line by day, lit, nothing near: {stop_line(s)}")
    # the ALARM (spine): life lost during a unit freezes the game and refuses every call, across programs, until found
    for _ in range(10): call("key", units.StandIn(clock), slot=4)
    s = units.StandIn(clock, hurt=30); s.lit = 2; r = call("key", s, slot=4)
    check(r.ok and s.frozen and "life fell" in (load_state(st).get("alarm") or ""), f"key done while life fell 100 -> 70: frozen, ALARM kept in the state ({load_state(st).get('alarm')})")
    s = units.StandIn(clock); r = call("key", s, slot=4)
    check(r.got == spine.REFUSED and "ALARM" in r.why and not s.log, "the next program: refused by the ALARM, no key pressed")
    found("a zombie beside me", st, tr); check(load_state(st).get("alarm") is None and "alarm" in str(load_state(st)["notes"][-1]["unlocked"]), "found clears the ALARM; the note keeps what it unlocked")
    s = units.StandIn(clock); s.slain = True; r = call("key", s, slot=4)
    check(r.got == spine.REFUSED and "dead" in r.why and not s.log and load_state(st).get("alarm"), "a call while the death text shows: refused, no key, ALARM")
    found("death 72: respawned, looked", st, tr)
    # wait: no key; ends on respawn, on day, or on the ALARM
    s = units.StandIn(clock); s.slain = True; seq = iter([True, True, False]); s.vitals = lambda: dict(life=100.0, slain=next(seq, False), night=True)
    w = wait(30, s, "alive", st, tr, clock=clock, sleep=lambda x: None, say=q); check(w.startswith("alive") and not s.log, f"wait --until alive: ends at the respawn ({w})")
    s = units.StandIn(clock); lives = iter([100, 100, 96, 90, 90]); s.vitals = lambda: dict(life=float(next(lives, 90)), slain=False, night=True)
    w = wait(30, s, "day", st, tr, clock=clock, sleep=lambda x: None, say=q)
    check(w.startswith("ALARM") and s.frozen and load_state(st).get("alarm"), f"wait: life falls 10 while waiting -> ALARM, frozen ({w})"); found("stand-in", st, tr)
    s = units.StandIn(clock); flips = iter([True, True, False]); s.vitals = lambda: dict(life=100.0, slain=False, night=next(flips, False))
    check(wait(30, s, "day", st, tr, clock=clock, sleep=lambda x: None, say=q) == "day", "wait --until day: ends when the night reader says day")
    # the recorder: a running filmer is used, never cut; one is started only when none runs
    started = []; out = recorder(running=lambda: [4242], start=lambda: started.append(1), say=q)
    check("4242" in out and not started, f"a running film_me.py is used as it is, nothing started or cut ({out[:40]})")
    src = open(os.path.abspath(__file__), encoding="utf-8").read(); body_do = src[src.index("    if mode == \"live\":\n        import gamepad"):src.index("    sys.exit(0 if r.ok else 1)")]
    check("record.cut" not in body_do and "film_me.stop" not in body_do, "a do call never cuts the filmer (no record.cut, no film_me.stop)")
    lg = os.path.join(d, "film_me.log"); open(lg, "w", encoding="utf-8").write("Waiting ... F8 stops. Files: E:\\Claude Play Games\\videos\\claude_13.*\nRecording.\n")
    check(film_path(lg) == "E:\\Claude Play Games\\videos\\claude_13.mkv", f"the film path keeps its spaces: {film_path(lg)}")
    import readers
    Rd = lambda v, k=True: readers.Reading("x", v, k, "", 0.0, None)
    tab = {"night": Rd(True), "sight": Rd(None, False), "blind": Rd(True), "enemy": Rd([[3, 0]])}
    check(conditions(tab.get) == "night, dark, enemy near", f"conditions from readings: {conditions(tab.get)}")
    tab = {"night": Rd(False), "sight": Rd(True), "enemy": Rd(None, False)}
    check(conditions(tab.get) == "day, lit, enemy unknown" and conditions(lambda n: Rd(None, False)) == "time unknown, light unknown, enemy unknown",
          f"unknown is said, never guessed: {conditions(tab.get)}")
    bb = spine.Board(None, cond=lambda: "night, dark, enemy near"); bb.count("key", "live", True); bb.count("key", "film", True); out = []
    board_blocks(bb, ["key"], say=out.append)
    check(any("VALIDATION" in x for x in out) and any("night, dark, enemy near" in x and "1 of 1" in x for x in out) and any("film" in x and "1 of 1" in x for x in out)
          and not any("2 of 2" in x for x in out), "board: validation by conditions and verification apart, no mixed total")
    check(parse_target(["way=down", "n=6", "item=Copper Pickaxe"]) == {"way": "down", "n": 6, "item": "Copper Pickaxe"}, "key=value targets: numbers as numbers")


def flags_selftest(check):
    """Every command x every flag: accepted exactly when the command honours it; refused otherwise, naming the commands that do."""
    a = parser(); flags = [next(s for s in x.option_strings if s.startswith("--")) for x in a._actions if x.option_strings and x.dest != "help"]
    VAL = {"--tell": ["n", "1"], "--for": ["torch"], "--tiles": ["3"], "--seconds": ["1"], "--wait": ["1"], "--until": ["day"], "--film": ["f.mkv"],
           "--start": ["1"], "--hz": ["10"], "--since": ["1"], "--for-seconds": ["1"], "--first": ["f.jsonl"], "--safety": ["dusk"]}
    check(set(HONOURS) == set(CMDS) and all(f in flags for c in HONOURS for f in HONOURS[c]), "the flag table has a row for every command and names only real flags")
    check(all(any(f in HONOURS[c] for c in CMDS) for f in flags), "every flag of the parser is honoured by at least one command")
    wrong = []
    for c in CMDS:
        for f in flags:
            argv = [c, f] + VAL.get(f, []) + (["--film", "f.mkv"] if f == "--start" and "--film" in HONOURS[c] else [])
            o = a.parse_args(argv); e = flag_error(c, flags_given(a, o)); ok = f in HONOURS[c]
            if ok != (e is None) or (not ok and not all(x in e for x in [f] + [d for d in CMDS if f in HONOURS[d]])): wrong.append((c, f, e))
    check(not wrong, f"{len(CMDS)} commands x {len(flags)} flags: a flag is accepted only where honoured, else an error naming who honours it {wrong[:3]}")
    o = a.parse_args(["wait", "5", "--park"]); check(flag_error("wait", flags_given(a, o)) is None, "wait --park is accepted (and parks: 1c4f4e4)")
    o = a.parse_args(["look", "--front"]); check("look" in (flag_error("look", flags_given(a, o)) or ""), "look --front: an error (look never raises the game)")
    o = a.parse_args(["loop", "--park"]); check("loop" in (flag_error("loop", flags_given(a, o)) or ""), "loop --park: an error (the stop order freezes; the flag is not read)")
    o = a.parse_args(["look", "--start", "3"]); check("without --film" in (flag_error("look", flags_given(a, o)) or ""), "--start without --film: an error")
    o = a.parse_args(["do", "key", "--film", "f.mkv", "--park"]); check("with --film" in (flag_error("do", flags_given(a, o)) or ""), "--park with --film: an error")
    import film_me, contextlib, io as _io
    def fm(argv):
        try:
            with contextlib.redirect_stdout(_io.StringIO()): return film_me.minutes(argv)
        except SystemExit as e: return str(e)
    check(fm([]) == 30.0 and fm(["5"]) == 5.0 and fm(["999"]) == film_me.MAX and "--park" in str(fm(["5", "--park"])) and "number" in str(fm(["x"])),
          "film_me.py: MINUTES only; any other argument is an error, more than 180 is said")


def missed_selftest(check):
    """21 Dec: five misses in a row, each in a new loop that knew nothing of the last. A miss is kept from loop to loop."""
    import tempfile, loop_test, spine
    d = tempfile.mkdtemp(); st = os.path.join(d, "state.json"); inbox = os.path.join(d, "in.jsonl")
    json.dump({"missed": [["go", json.dumps({"tiles": 12, "way": "east"}, sort_keys=True)]], "notes": []}, open(st, "w"))
    ev = []; B = loop_test.Stand(); B.picture = lambda tag="": None
    open(inbox, "w").write("")
    run_loop(B, mode="practice", hz=10, seconds=.3, inbox=inbox, orders={}, emit=ev.append, state=st, board=spine.Board(os.path.join(d, "b.json")),
             first=[dict(cmd="set_task", name="go", p=dict(way="east", tiles=5))])
    r = [e for e in ev if e["event"] == "remark"]
    check(len(r) == 1 and "another target is the same unit" in r[0]["why"] and any(e["event"] == "task set" for e in ev) and not any(e["event"] == "refused" for e in ev),
          f"a new loop still knows what missed before: go with another target goes, with one remark ({r[0]['why'][:70] if r else ev[:3]})")
    check(load_state(st)["missed"] == [["go", json.dumps({"tiles": 12, "way": "east"}, sort_keys=True)]], "and the missed set is still in the file after the loop")
    ev = []; B = loop_test.Stand(); B.picture = lambda tag="": None
    run_loop(B, mode="practice", hz=10, seconds=.3, inbox=inbox, orders={}, emit=ev.append, state=st, board=spine.Board(os.path.join(d, "b.json")),
             first=[dict(cmd="found", why="test: cause recorded"), dict(cmd="set_task", name="go", p=dict(way="east", tiles=5))])
    check(any(e["event"] == "task set" for e in ev) and not [m for m in load_state(st)["missed"] if m[1].find("12") >= 0], "found inside a loop answers it, and the file forgets it")


def seq_selftest(check):
    """seq on stand-ins: one front, one park on every way out, each line through do(), stops on a miss, a hit, a lock, the limits."""
    import tempfile, spine, units
    d = tempfile.mkdtemp(); st, tr = os.path.join(d, "state.json"), trace_to(os.path.join(d, "t.jsonl"))
    T = [0.0]
    def clock(): T[0] += .05; return T[0]
    b = spine.Board(os.path.join(d, "board.json")); q = lambda *a: None
    for _ in range(10): b.count("key", "practice", True)
    def run(text, body, state=st, seconds=SEQ_SECONDS):
        ev = []
        out = seq(seq_lines(text), body, mode="practice", board=b, state=state, trace=tr, say=q, front=lambda: ev.append("front"), park=lambda: ev.append("park"),
                  need=lambda ns: [(n, "unknown") for n in ns if n in body.unknown], seconds=seconds, clock=clock)
        return out, ev
    s = units.StandIn(clock); n0 = len(open(tr.path, encoding="utf-8").read().splitlines()) if os.path.exists(tr.path) else 0
    (done, stop), ev = run("# three keys\nkey slot=4\n\nkey slot=5 --tell enemy []\nkey slot=1\n", s)
    n1 = len(open(tr.path, encoding="utf-8").read().splitlines())
    check(done == 3 and stop is None and ev == ["front", "park"] and [x[1] for x in s.log if x[0] == "key"][-3:] == [4, 5, 1] and n1 - n0 == 3,
          f"seq: three lines done in order, one front, one park, a trace line each ({done}, {stop}, {ev}, {n1 - n0} lines)")
    s = units.StandIn(clock, torch=False); said = []; q = said.append; (done, stop), ev = run("key slot=4\ntorch way=right\nkey slot=1\n", s); q = lambda *a: None
    check(any("not run: line 3: key slot=1" in x for x in said) and done == 1 and "line 2" in stop and "no outcome" in stop and "expected" in stop and ev == ["front", "park"] and s.lit == 4
          and ["torch", json.dumps({"way": "right"}, sort_keys=True)] in load_state(st)["missed"], f"a miss on line 2 stops it; line 3 not run; parked; the miss kept ({stop})")
    (done, stop), ev = run("key slot=4\ntorch way=right\n", units.StandIn(clock))
    check(done == 1 and "refused" in stop and "find out why" in stop and ev == ["front", "park"], f"a line locked from an earlier miss: refused, the sequence stops ({stop[:60]})")
    found("seq test", st, tr)
    s = units.StandIn(clock); s.vitals = lambda: dict(life=97.0 if s.log else 100.0, slain=False, night=True)
    (done, stop), ev = run("key slot=4\nkey slot=5\nkey slot=1\n", s)
    check(done == 1 and stop.startswith("hit during the sequence: life 100 -> 97") and ev == ["front", "park"] and len(s.log) == 1, f"life drops after line 1: stopped before line 2, parked ({stop})")
    s = units.StandIn(clock); (done, stop), ev = run("key slot=4\n" * 13, s)
    check(done == 0 and "13 lines" in stop and ev == [] and not s.log, f"13 lines: refused before any key, no front ({stop})")
    (done, stop), ev = run("use item=Dirt dx=1 dy=1 seconds=50\nuse item=Dirt dx=1 dy=1 seconds=50\n", s)
    check("budget" in stop and ev == [] and not s.log, f"over the budget: refused before any key ({stop})")
    def boom(m):
        if "line 2" in m: raise RuntimeError("a fault inside the sequence")
    s = units.StandIn(clock); ev = []
    try: seq(seq_lines("key slot=4\nkey slot=5\n"), s, mode="practice", board=b, state=st, trace=tr, say=boom, park=lambda: ev.append("park"), clock=clock); raised = False
    except RuntimeError: raised = True
    check(raised and ev == ["park"] and len(s.log) == 1, f"an exception between lines: it rises, and the game is parked first (raised: {raised}, {ev})")
    s = units.StandIn(clock); s.vitals = lambda: dict(life=100.0, slain=bool(s.log))
    (done, stop), ev = run("key slot=4\nkey slot=5\n", s); check(done == 1 and "slain" in stop and ev[-1] == "park", f"the death text after line 1: stopped ({stop})")


def goal_selftest(check):
    """22 Dec, rule 7: no goal -> a key call is remarked and goes; a goal behind its pace refuses nothing (23 Dec); the goal's counters carry from loop to loop. Temporary files, a fake wall clock."""
    import tempfile, loop_test, spine, goalrec
    d = tempfile.mkdtemp(); gp, sp, inbox = os.path.join(d, "goal.json"), os.path.join(d, "status.txt"), os.path.join(d, "in.jsonl")
    T = [5000.0]; clk = lambda: T[0]; out = []; ev = []; open(inbox, "w").write("")
    goal_gate("do", path=gp, clock=clk, say=out.append, emit=ev.append)
    check(out[-1].startswith("REMARK goal") and "live.py goal set" in out[-1] and [(e["event"], e["unit"]) for e in ev] == [("remark", "goal")],
          "no goal: `do` goes, one remark line says how to set it, an event `remark` of the goal")
    goal_gate("look", send=False, path=gp, clock=clk, say=out.append, emit=ev.append); check(not out[-1].startswith("REMARK") and len(ev) == 1, "no goal: a look has no remark")
    goal_gate("do", safety="shelter at dusk", path=gp, clock=clk, say=out.append, emit=ev.append)
    check(ev[-1]["event"] == "goal safety call" and not out[-1].startswith("REMARK"), "no goal, --safety WHY: the reason is logged as an event, no remark")
    task = [dict(cmd="set_task", name="go", p=dict(way="east", tiles=5))]
    def run(first, picks):
        B = loop_test.Stand(); B.picture = lambda tag="": None; q = list(picks); B.text_events = lambda: q.pop(0) if q else []; e = []
        L = run_loop(B, mode="practice", hz=10, seconds=.4, inbox=inbox, orders={}, emit=e.append, board=spine.Board(os.path.join(d, "b.json")),
                     first=first, goal=goalrec.Tracker(gp, wall=clk, status=sp)); return L, e
    L0, e0 = run(task + task, [])
    check(sum(x["event"] == "remark" and x["unit"] == "goal" for x in e0) == 1 and any(x["event"] == "task set" for x in e0) and not any(x["event"] in ("refused",) for x in e0),
          "no goal: the loop runs, the pilot's tasks are set, one event `remark` for the run")
    goalrec.cli_goal(["set", "what=20 gel", "limit=600", "measure=count.Gel>=20", "predict=2/min"], gp, sp, clk, out.append, False)
    L, e = run([], [[{"kind": "pickup", "item": "Gel", "count": 2}]])
    T[0] += 100; L2, e2 = run([], [[{"kind": "pickup", "item": "Gel", "count": 1}]])
    check(goalrec.load(gp)["count"] == {"Gel": 3.0}, f"run_loop: the goal's counters carry from loop to loop ({goalrec.load(gp)['count']})")
    T[0] += 100; L3, e3 = run([dict(cmd="set_task", name="go", p=dict(way="east", tiles=5))], [])
    check(sum(x["event"] == "goal pace" and x["seen"]["verdict"] == "behind" for x in e3) == 1 and any(x["event"] == "task set" for x in e3) and not L3.alarm == "goal behind",
          "at 30 %: behind said once by the loop; the pilot's next task runs all the same")
    goal_gate("do", path=gp, clock=clk, say=out.append, emit=ev.append); check("What do I change" in out[-1], "and a `do` after that loop goes, the open question said with it")
    T[0] += 500; L4, e4 = run([dict(cmd="set_task", name="go", p=dict(way="east", tiles=5))], [])
    names = [x["event"] for x in e4]
    check(names.count("goal ended") == names.count("remark") == 1 and "task set" in names and "refused" not in names, "the limit passed before the run: said, one remark, the pilot's task goes")


def causes_selftest(check):
    import tempfile
    d = tempfile.mkdtemp(); c = os.path.join(d, "causes.jsonl"); st = os.path.join(d, "state.json")
    json.dump({"missed": [["tunnel", "{}"], ["go", "{}"]], "notes": []}, open(st, "w"))
    found("sand fell back in", st, lambda x: None, causes=c); cause_keep({"descend", "tunnel"}, "a tree stands on the block", by="the player", path=c)
    got = causes_for("tunnel", c); out = []; causes_say("tunnel", out.append, c)
    check([w for _, _, w in got] == ["sand fell back in", "a tree stands on the block"] and got[1][1] == "the player" and causes_for("place", c) == [],
          "a recorded cause is filed under the units it unlocked; a unit's miss can show what stopped it before, and who said so")
    check(len(out) == 3 and "like one of them" in out[0], "and the question is put with them: is this one of them, or like one of them?")
    found("no file given", st, lambda x: None); check(len(causes_for("tunnel", c)) == 2, "found without a causes file (tests, films) writes nowhere")


def lock_selftest(check):
    import tempfile
    p = os.path.join(tempfile.mkdtemp(), "loop.lock")
    a = lock_take(p, now=100.0, pid=1); b = lock_take(p, now=101.0, pid=2)
    check(a == (True, "") and b[0] is False and "pid 1" in b[1], f"one loop at a time: the second start is refused and names the first ({b[1]})")
    c = lock_take(p, now=100.0 + LOCK_START + 1, pid=2)
    check(c[0] is True and "dead lock (pid 1" in c[1], f"a lock with no beat for its promised time is dead: taken over, said ({c[1]})")
    check(lock_beat(p, now=200.0, pid=1) is False and lock_beat(p, now=200.0, pid=2) is True, "the loop that was taken over learns it at its next beat and ends; the holder's beat passes")
    check(lock_take(p, now=200.0 + LOCK_BEAT - 1, pid=3)[0] is False and lock_take(p, now=200.0 + LOCK_BEAT + 1, pid=3)[0] is True,
          f"a ticking loop is believed for {LOCK_BEAT:g} s after its last beat, not longer")
    lock_release(p, pid=2); held = os.path.exists(p); lock_release(p, pid=3)
    check(held and not os.path.exists(p), "only the holder removes the lock")
    open(p, "w").close(); d = lock_take(p, pid=4)
    check(d[0] is False, f"a lock being written this moment (unreadable, under 2 s old) counts as held ({d[1]})")
    os.remove(p)
    class H:
        def cursor(self): return None
        def front(self): return True
    class B:
        hands = H(); refusals = []; eyes = type("E", (), {"film": True})()
        def now(self): return time.time()
        def look(self): raise AssertionError("no tick: the lock was lost before the first one")
        def freeze(self, why=""): pass
        def let_go(self): pass
        def keys_down(self): return []
        def reading(self, n): return type("R", (), {"known": False, "value": None})()
    ev = []
    try: run_loop(B(), mode="film", emit=ev.append, orders={}, beat=lambda: False, inbox=p + ".none"); why = [e.get("why") for e in ev if e["event"] == "loop ended"]
    except Exception as e: why = [f"{type(e).__name__}: {e}"]
    check(why and "another loop holds the lock" in str(why[0]), f"a loop whose beat says the lock is not its own ends before its next tick ({why})")


def one_path_selftest(check):
    import gamepad, win32api
    # the one path: gamepad refuses real input from any program but the entry points
    sent = []; fake = lambda *a: sent.append(a); fake.__name__ = "keybd_event"
    old = gamepad._orig["kb"], gamepad._REAL.get("keybd_event"), sys.argv[0], dict(gamepad._override)
    gamepad._orig["kb"] = fake; gamepad._REAL["keybd_event"] = fake; gamepad._override["until"] = time.time() + 5
    try:
        check(gamepad.entry_ok(os.path.join(HERE, "live.py")) and gamepad.entry_ok(os.path.join(UP, "freeze.py")) and gamepad.entry_ok(os.path.join(LIMBS, "menu_click.py"))
              and not gamepad.entry_ok(os.path.join(LIMBS, "day.py")) and not gamepad.entry_ok(os.path.join(UP, "retired", "limbs", "dig_down.py")), "entry points: live.py, freeze.py, menu_click.py yes; day.py, retired dig_down.py no")
        sys.argv[0] = os.path.join(LIMBS, "day.py")
        try: win32api.keybd_event(0x44, 0, 0, 0); refused = False
        except gamepad.NotEntry as e: refused = "core/live.py" in str(e)
        win32api.keybd_event(0x44, 0, 2, 0)
        check(refused and sent == [(0x44, 0, 2, 0)], "another program's key-down is refused with an error naming core/live.py; its key-up passes")
        sys.argv[0] = os.path.join(HERE, "live.py"); sent.clear(); win32api.keybd_event(0x44, 0, 0, 0); win32api.keybd_event(0x44, 0, 2, 0)
        check(len(sent) == 2, "core/live.py's key-down and key-up pass")
    finally:
        gamepad._orig["kb"] = old[0]; gamepad._REAL["keybd_event"] = old[1]; sys.argv[0] = old[2]; gamepad._override.clear(); gamepad._override.update(old[3])


CMDS = ["do", "seq", "look", "tell", "found", "board", "next", "wait", "preflight", "selftest", "light", "walk", "dig", "strike", "roof", "loop", "send", "events", "goal", "name", "names"]
FILM = ("--film", "--start")                     # --start only with --film (checked below)
LIVE = ("--front", "--park")                     # a film has no game to raise or park: refused with --film (checked below)
# 20 Dec, death 77: `wait --park` took the flag and never parked; the world ran 44 s while I studied a still picture. Every flag a
# command honours, read off its code path in main() (not guessed); any other flag on that command is an ERROR naming the commands
# that do honour it. Nothing is silently taken. live.py selftest walks the whole command x flag table.
SAFE = ("--safety",)                              # 22 Dec: the reason of one key call under no goal (logged); nothing else
HONOURS = {
    "do": ("--tell",) + FILM + LIVE + SAFE,
    "seq": ("--tell", "--for-seconds") + FILM + LIVE + SAFE,          # --tell once before the first line; --for-seconds: the total budget
    "light": ("--tell",) + FILM + LIVE + SAFE, "roof": ("--tell",) + FILM + LIVE + SAFE,
    "walk": ("--tell", "--tiles") + FILM + LIVE + SAFE, "dig": ("--tell", "--tiles") + FILM + LIVE + SAFE,
    "strike": ("--tell", "--seconds", "--wait") + FILM + LIVE + SAFE,
    "look": ("--for", "--park") + FILM,          # look never raises the game: --front is refused (a look at a parked game believed live)
    "wait": ("--until",) + FILM + LIVE,
    "preflight": FILM + LIVE,
    "loop": ("--first", "--hz", "--for-seconds", "--front") + FILM + SAFE,     # the loop freezes by its stop order on every exit; --park is not read
    "events": ("--since",),
    "send": (), "tell": (), "found": (), "board": (), "next": (), "selftest": (), "goal": (),
    "name": LIVE + ("--seconds",),                                # the pointer on a tile, no key: the game must be in front to draw the name
    "names": LIVE + SAFE,                                         # 23 Dec: the slot keys 1-10 (free in the dark), each name read off the screen
}


def parser():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("cmd", choices=CMDS)
    a.add_argument("args", nargs="*"); a.add_argument("--tell", nargs=2, action="append", metavar=("NAME", "JSON"), help="do: state a reading just before the unit runs")
    a.add_argument("--for", dest="unit"); a.add_argument("--tiles", type=float); a.add_argument("--seconds", type=float); a.add_argument("--wait", type=float); a.add_argument("--until", choices=["day", "alive"])
    a.add_argument("--film"); a.add_argument("--start", type=float)
    a.add_argument("--hz", type=float); a.add_argument("--since", type=int); a.add_argument("--for-seconds", dest="for_seconds", type=float); a.add_argument("--first", help="loop: a file of command lines (as send writes them) applied before the first tick")
    a.add_argument("--safety", help="a key call with no (or an ended) goal: the reason, logged")
    a.add_argument("--front", action="store_true", help="raise the game first"); a.add_argument("--park", action="store_true", help="the desktop in front after")
    return a


def flags_given(a, o):
    """The flags given on this call (by their option string), whatever their value: every default is None or False."""
    out = []
    for act in a._actions:
        if act.option_strings and act.dest != "help" and getattr(o, act.dest) not in (None, False):
            out.append(next(s for s in act.option_strings if s.startswith("--")))
    return out


def flag_error(cmd, given):
    """None when every given flag is honoured by cmd; else the error, naming the commands that do honour the flag."""
    for f in given:
        if f not in HONOURS[cmd]:
            who = [c for c in CMDS if f in HONOURS[c]]
            return f"'{cmd}' does not honour {f} (it would be taken and ignored); {f} is honoured by: {', '.join(who) or 'no command'}"
    if "--start" in given and "--film" not in given: return "--start without --film: there is no film to start in"
    if "--film" in given:
        bad = [f for f in LIVE if f in given]
        if bad: return f"{', '.join(bad)} with --film: a film has no game to raise or park (nothing is pressed on a film)"
    return None


def second_sender(what):
    """A verb that sends keys or raises the game, asked while a loop runs: refused (the loop takes its commands by `live.py send`)."""
    d = lock_fresh()
    if d:
        print(f"REFUSED: {what} while a loop is running (pid {d.get('pid')}, last beat {time.time() - d['beat']:.1f} s ago): it would be a second "
              "sender. Use `live.py send ...`, or wait for 'loop ended'.\nsafe to stop (no key was sent)"); sys.exit(1)


def goal_gate(what, safety=None, send=True, path=None, clock=time.time, say=print, emit=None):
    """22 Dec, rule 7 (core/goalrec.py): before a key call, the goal's due checkpoints are said (one event each, in the day's events)
    with the open question of a pace check, or the remark on no goal / an ended one. It stops nothing. --safety WHY gives this one call's
    reason instead (logged)."""
    import goalrec
    goalrec.gate(what, safety, path or GOAL, clock=clock, say=say, send=send, emit=emit or event_writer())


def goal_tracker(safety=None, path=None):
    import goalrec
    return goalrec.Tracker(path or GOAL, safety=safety)


def main():
    if sys.argv[1:2] == ["journey-stride"]:
        second_sender("journey-stride")
        import journey_stride
        return journey_stride.run(sys.argv[2:], RUNS)
    a = parser()
    o = a.parse_args()
    err = flag_error(o.cmd, flags_given(a, o))
    if err: a.error(err)
    o.start = 0.0 if o.start is None else o.start; o.hz = 10.0 if o.hz is None else o.hz; o.since = 0 if o.since is None else o.since
    import readers, spine, units
    if o.cmd == "selftest": sys.exit(0 if selftest() else 1)
    if o.cmd == "preflight":
        import game
        if o.front and not o.film: import gamepad; gamepad.front()
        g = game.Game(dry=True, life=None, source=film_source(o.film, o.start) if o.film else None)
        if o.film: g.full = max(1, g.full)
        r = preflight(g, film=bool(o.film)); g.close(); print("ALL PASS" if r else "NOT READY")
        if o.park and not o.film: import gamepad; gamepad.park()
        print("safe to stop (preflight sends no key)" if r else "NOT SAFE TO LEAVE: preflight failed (see FAIL above)"); sys.exit(0 if r else 1)
    if o.cmd == "send":
        if not o.args: a.error(f"send one of {LOOP_CMDS} ...")
        line = send(o.args[0], o.args[1:]); print(f"sent: {json.dumps(line)[:200]}\nsafe to stop (send presses no key; the loop acts on it)"); return
    if o.cmd == "events":
        last = show_events(o.since); print(f"last: {last}  (next: live.py events --since {last})"); return
    if o.cmd == "goal":
        import goalrec
        rc = goalrec.cli_goal(o.args, GOAL); print("safe to stop (this call sent no key)"); sys.exit(rc)
    if o.cmd == "loop":
        import bodies, game
        first = [json.loads(l) for l in open(o.first, encoding="utf-8") if l.strip()] if o.first else []     # lines as `live.py send` writes them
        # 20 Dec: the game ran 3.2 s before the first tick (raised, THEN preflight). Now everything slow happens while the game is
        # parked (frozen): preflight (its in-front line skipped), the body, the writers. Raising is the last step before the first tick.
        if not o.film: goal_gate("loop", o.safety)
        if not o.film:
            took, note = lock_take()
            if not took:
                event_writer()(dict(event="refused", unit="loop", why=note, owner="the caller"))
                print(f"NOT READY: {note}: the loop does not start\nsafe to stop (no key was sent)"); sys.exit(1)
            if note: print("lock:     " + note)
            import atexit; atexit.register(lock_release)             # every way out of this process gives the lock back
            g = game.Game(dry=True, life=None, source=None)
            try: ok = preflight(g, front=False)
            finally: g.close()                                       # gives terra_io.grab back and stops its camera (the stale picture of 20 Dec)
            if not ok: print("NOT READY: the loop does not start (see FAIL above). Clears: what the FAIL line reads must be on the screen (`live.py look` shows it), then the same call\nsafe to stop (no key was sent)"); sys.exit(1)
        body = bodies.loop_body(film=o.film, start=o.start)
        ev = event_writer(say=lambda e: print(f"{e['n']:5d} {e['event']:15s} {e.get('unit', '')} {e.get('why', '') or e.get('seen', '')}"[:200], flush=True))
        tw = tick_writer(); print(f"loop: events -> {ev.path}; ticks -> {tw.path}; commands <- {INBOX} (live.py send ...)", flush=True)
        def raise_game():                                            # the last thing before the first tick, once the loop knows it has work
            import gamepad, windows, win32gui, win32con
            front_at = time.time(); windows.bring_to_front(gamepad.hwnd())           # gamepad.front() without its .3 s sleep
            label = win32gui.FindWindow("Static", "Paused by Claude")
            if label: win32gui.ShowWindow(label, win32con.SW_HIDE)
            while not gamepad.playing() and time.time() - front_at < .25: time.sleep(.01)
            if not gamepad.playing():
                windows.park(); return None, "the game did not come to the front in .25 s; parked. Clears: the same call again"
            return front_at, None
        try: L = run_loop(body, mode="film" if o.film else "live", hz=o.hz, seconds=o.for_seconds, inbox=INBOX, emit=ev, first=first, trace=tw, check_start=not o.film, raise_game=raise_game if o.front and not o.film else None, last_life=None if o.film else LAST_LIFE, state=None if o.film else STATE, causes=None if o.film else CAUSES,
                              beat=None if o.film else lock_beat, places=None if o.film else places_attach(),
                              goal=None if o.film else goal_tracker(o.safety))
        finally: tw.close()
        if L.not_started: print(f"NOT READY: the loop does not start: {L.not_started}\nsafe to stop (no key was sent)"); sys.exit(1)
        print(f"keys down: {body.keys_down() or 'none'}"); print(stop_line(body) if not o.film else "film: nothing was pressed"); return
    if o.cmd == "names":                          # 23 Dec: the bar's names from the screen, for the character in play (never another's file)
        if o.film: a.error("names: live only (it presses the bar's own slot keys)")
        if lock_fresh(): print("NOT READY: a loop is running and owns the keys\nsafe to stop (nothing was sent)"); sys.exit(1)
        goal_gate("names", o.safety)
        import bodies, gamepad
        if o.front: gamepad.front()
        if not gamepad.playing(): print("NOT READY: the game is not in front (give --front)\nsafe to stop (nothing was sent)"); sys.exit(1)
        B = bodies.loop_body()
        try: got = names_sweep(B, say=lambda m: print(m, flush=True))
        finally:
            try: B.let_go()
            except Exception: pass
            if o.park: gamepad.park(); print("parked: the desktop is in front, the game stands still")
        print("names:    " + json.dumps(got) + f"  ({len(got)} of 10 read; unread slots are unknown)")
        print("first:    " + json.dumps({"cmd": "tell", "name": "names", "value": got}) + "   (a line for --first)"); return
    if o.cmd == "tell":
        if len(o.args) != 2: a.error("tell NAME JSON")
        readers.tell(o.args[0], json.loads(o.args[1]), by="pilot"); trace_to()(dict(tell=o.args[0], value=json.loads(o.args[1])))
        print(f"told {o.args[0]} = {o.args[1]}\nsafe to stop (this call sent no key)"); return
    if o.cmd == "found":
        if not o.args: a.error('found "why"')
        was = found(" ".join(o.args), causes=CAUSES)
        import goalrec; G = goalrec.load(GOAL)
        if G is not None and goalrec.found(G, " ".join(o.args)): goalrec.save(G, GOAL); print("goal:     what I change is recorded; the same goal goes on")
        print(f"noted: {' '.join(o.args)}\nunlocked: {was}\nsafe to stop (this call sent no key)"); return
    if o.cmd in ("board", "next"):
        b = spine.Board()
        if o.cmd == "board":
            import holds
            board_blocks(b, [U.name for U in sorted(units.UNITS, key=lambda u: u.level)] + [x.name for x in holds.STANCES + holds.TASKS])
            st = load_state(); print(f"locked until found: {st.get('missed') or 'none'}\nALARM: {st.get('alarm') or 'none'}")
        else:
            U = next_unit(b); print(f"next: {U.name} (level {U.level}): needs {', '.join(U.needs) or '-'}; {U.expect}" if U else "next: every unit holds")
        print("safe to stop (this call sent no key)"); return
    import bodies
    body = bodies.FilmBody(o.film, o.start) if o.film else bodies.LiveBody(); mode = "film" if o.film else "live"
    need = (lambda names: readers.need(names, crop=body.crop)) if o.film else None
    if o.cmd == "look":
        look_for(o.unit, body, say=print); enemy_look(body)
        if not o.film:
            import things; things.say_open()                 # what I met and never asked about stays in front of me at every look
            try: import places; print(places.line())          # 22 Dec: where I am and what I remember each way (a hint, never a rule)
            except Exception as e: print(f"places:   not read ({type(e).__name__}: {e})")
            goal_gate("look", send=False)                       # 22 Dec: the goal line; a checkpoint passed since is judged and said here
        if o.park and not o.film: import gamepad; gamepad.park(); print("parked: the desktop is in front, the game stands still")
        print(stop_line(body)); return
    if o.cmd == "name":
        row = o.args and o.args[0] == "row"
        if o.film or (len(o.args) not in (4, 5) if row else len(o.args) != 2):
            a.error("name DX DY | name row DY[,DY...] X0 X1 [STEP] [--seconds N]   (tiles from my feet, east and up; live only)")
        if lock_fresh():
            print("NOT READY: a loop is running and owns the pointer: no pointer move\nsafe to stop (nothing was sent)"); sys.exit(1)
        if o.front: import gamepad; gamepad.front()
        if row: name_sweep(body, [float(v) for v in o.args[1].split(",")], float(o.args[2]), float(o.args[3]), float(o.args[4]) if len(o.args) == 5 else 2.0, seconds=o.seconds or 0.0)
        else: name_ask(body, float(o.args[0]), float(o.args[1]))
        if o.park: import gamepad; gamepad.park(); print("parked: the desktop is in front, the game stands still")
        print(stop_line(body)); return
    if o.cmd == "wait":
        if not o.args: a.error("wait SECONDS [--until day|alive]")
        if o.front and not o.film: second_sender("wait --front")
        if o.front and not o.film: import gamepad; gamepad.front()
        wait(float(o.args[0]), body, o.until, sleep=getattr(body, "wait", time.sleep) if o.film else time.sleep, clock=body.now if o.film else time.time)
        # 20 Dec, death 77: `wait --park` took the flag and did not park; the world ran 44 s while I read a still picture of it
        if o.park and not o.film: import gamepad; gamepad.park(); print("parked: the desktop is in front, the game stands still")
        st = load_state(); print(f"ALARM: {st['alarm']}" if st.get("alarm") else "", end="\n" if st.get("alarm") else ""); print(stop_line(body)); return
    if o.cmd == "seq":
        if len(o.args) != 1: a.error("seq FILE  (one unit call a line, the words after `do`)")
        lines = seq_lines(open(o.args[0], encoding="utf-8").read())
        for n, v in (o.tell or []): readers.tell(n, json.loads(v), by="pilot")      # told once, before the first line
        import gamepad
        live = mode == "live"
        if live: second_sender("seq")
        if live: goal_gate("seq", o.safety)
        if live: print("film:     " + recorder())
        fr = (lambda: print("front: " + ("the game is in front" if gamepad.front() else "could NOT raise the game"))) if live and o.front else None
        pk = (lambda: (gamepad.park(), print("parked: the desktop is in front, the game stands still"))) if live and o.park else None
        try: done, stop = seq(lines, body, mode=mode, need=need, causes=CAUSES if live else None, front=fr, park=pk,
                              tell=lambda n, v: readers.tell(n, v, by="pilot"), seconds=o.for_seconds or SEQ_SECONDS, clock=time.time if live else body.now)
        except BaseException as e:                           # the park already ran (seq's finally); the stop line is still the last line
            import traceback; traceback.print_exc(); print(f"NOT SAFE TO LEAVE: seq ended by {type(e).__name__}: {e}; parked: {'yes' if pk else 'not asked'}"); sys.exit(1)
        print(f"trace:    {os.path.join(RUNS, time.strftime('%Y%m%d') + '.trace.jsonl')}")
        print(stop_line(body)); sys.exit(0 if not stop else 1)
    if o.cmd == "do":
        if not o.args: a.error("do UNIT key=value ...")
        name, target = o.args[0], parse_target(o.args[1:])
    else:
        name, target = alias(o.cmd, o.args[0] if o.args else None, o.tiles, o.seconds, o.wait)
        if o.cmd in ("walk", "dig", "strike") and not o.args: a.error(f"{o.cmd} needs a way")
    if name not in {u.name for u in units.UNITS}: a.error(f"no unit '{name}': one of {[u.name for u in units.UNITS]}")
    for n, v in (o.tell or []): readers.tell(n, json.loads(v), by="pilot")
    if mode == "live":
        import gamepad
        second_sender(o.cmd)
        goal_gate(o.cmd, o.safety)
        if o.front: print("front: " + ("the game is in front" if gamepad.front() else "could NOT raise the game"))
        print("film:     " + recorder())
    r = do(name, target, body=body, mode=mode, need=need, causes=CAUSES if mode == "live" else None)
    print(f"trace:    {os.path.join(RUNS, time.strftime('%Y%m%d') + '.trace.jsonl')}")
    print(stop_line(body))
    if o.park and mode == "live": import gamepad; gamepad.park(); print("parked: the desktop is in front, the game stands still")
    sys.exit(0 if r.ok else 1)


if __name__ == "__main__":
    main()
