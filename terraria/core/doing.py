"""core/doing.py   What I am doing, this moment: ONE record owned by the body, the same live and on film (design section 10.1, rule 9:
"what I cause is never a finding"). Evidence: of 126 false creature reports sorted by eye on 22 Dec, 91 were my own effects (my
swing 43, the pointer's tile box 19, text over my head 19, a tile I dug 4, my torch 3, dust 3; core/approach.py's header).

    T = doing.Tracker(keys)            keys: the game's bindings ({action: key code}, bodies.bindings()); the same for live and film
    d = T.feed(t, held, pointer, ...)  one moment -> Doing. held: key codes down now (the body's own: VK ints, "L", "R", "X1", "X2");
                                       pointer: (u, v) share of the picture from its top-left (0..1), or None = unknown
    d = doing.Film(film).at(t)         the same Tracker fed from a film's key log (claude_NN.jsonl: t, keys, mouse), so replay and
                                       live give the same record; at(t, picture=a) also reads the text over my head (gametext)
    doing.regions(d, shape, now)       -> [(shape, cause)]: where a change in the picture may be my own effect
    d.row() / Doing.from_row(row)      the compact form the loop writes into its tick trace (key "doing")
    doing.py selftest                  the record from a stand-in body, the film agreement on labelled moments, cost (doing_test.py)

THE RECORD (Doing). Every field may be None = unknown, and unknown is never "not doing".
    t           seconds (the body's clock: wall time live, film time on film)
    pointer     (u, v) share of the picture from its top-left, where the body set the pointer (live) or the log saw it (film)
    trail       [(u, v)] the pointer's places over the last TRAIL_S (the arrow is drawn where it was a picture ago too)
    tilebox     True: the smart cursor's tile box may be shown (smart key held, or a tool / block / torch in hand); False: not (a
                melee item or a staff, smart key up); None: unknown
    keys        {left, right, jump, down, use, alt, shift, cursor: bool}; a key the source cannot see is None
    slot, item, kind   the selected slot (1..10), its name when the bar's names are known, and the kind from the name's words
                (KIND: melee, tool, torch, placeable, staff), None when no word says
    swing       {active, side (+1 east / -1 west / None), reach (tiles), reach_src}: active while use is held and SWING_TAIL after;
                the side is the pointer's side when use went DOWN (the game keeps the first side while use is held: memory
                sword-facing-locked); reach by kind (REACH), else the stated default SWING_R
    changed     [(t, dx, dy, what)] what my hands may have changed in the world, tiles from my body's middle (east +, UP +), kept
                CHANGED_S: use held with a tool, block, torch or an unknown item, at the pointer's tile within reach (else the
                tile at the edge of reach toward the pointer: the smart cursor picks one that way)
    text        [(t, kind, box)] text I caused on screen now: pickup lines and damage numbers (box (u0, v0, u1, v1) share, None
                when the reader gives no place: then the popup column over my head), kept TEXT_S; None = nobody read the picture
    light       tiles of light I carry (torch in hand: TORCH_R), 0 when the item in hand is known and gives none, None unknown
    src         'live' | 'film' | 'stand-in'
    ask         the loop's pointer ask (core/ask.py, layer B), set by the loop: {t, at (tile from my feet), phase 'pointing' | 'read',
                key | answer}, or None. The pointer it moved and the name line the game prints beside it are mine (rule 9)

REGIONS: "explainable by me", NOT "ignore". A sense uses a region to ask: is what I see here what this cause produces? My swing
makes an arc of blade beside me; the pointer, an arrow and a tile box; text, bright outlined glyphs that rise; my light, a glow
round me. A creature walking into my swing is still a creature: a sense may report something inside a region when the evidence
is not what the region's cause produces (it moves across the picture, it has a creature's shape, it was there before the cause).

CONSTANTS (sources; geometry in tiles of the picture: the full picture is 120 tiles wide at zoom 1, units.TILE):
    ME = (728/1456, 405/819)  my body's middle as a share of the picture (units.ME, gamepad.ME); the kill camera's 512 x 192 crop: 256, 128
    TRAIL_S = .5     s: approach.USE_AFTER (a swing lasts 20-25 game ticks, .33-.42 s, wiki useTime, + one picture)
    SWING_TAIL = .5  s: the same (a swing started goes on to its end after use is let go)
    SWING_R = 3.75   tiles from my middle: the farthest of 43 swing parts by eye (approach.SWING_R); used for any item with no reach
    BEHIND = 1.25    tiles behind me the arc reaches (the swing starts over my head, a little behind; by eye on the same parts)
    PTR_R = 2.0      tiles round a pointer place: arrow and tile box by eye at .8-2.0 tiles from the logged place (approach.PTR_R)
    REACH_X, REACH_Y = 6, 5   my tile reach from my middle (Player.tileRange 5 x 4 beyond my body; 19 tile-box / dig / torch parts
                     lay within |dx| 5.6, |dy| 4.4: approach.REACH_X/Y)
    BOX_R = 1.2      tiles: the tile box's half size (one tile + its frame) along the way toward the pointer
    CHANGED_S = 3.0  s: a dug or placed tile's dust and the change itself settle in about this (dust of hits by eye: 3 parts)
    CHANGE_R = 1.2   tiles round a changed tile
    TEXT_S = 1.5     s: popups live 1-2 s, a damage number 1.2 s (gametext.POP_GONE, NUM_LIFE)
    RISE = 4.5       tiles a damage number may rise over the top of my swing while it lives (by eye 22 Dec, claude_65: numbers up to
                     7.5 tiles over my middle = swing reach 3.75 + 3.75)
    LINE_GLYPHS = 4, LINE_H = 10   an unread line is still text I caused when it is white, has at least 4 glyphs and is at least 10 px
                     high at 1080: pickup lines (by eye on the 60 labelled film moments: 21 of 26 text moments had one, 1 of 32
                     without text); the reader (gametext's store, learned at 1080 on w02/w03) reads none of the 720p films
    POPUP = gametext.POPUP   the popup column over my head (512 x 125 px at 1080 from my middle), down to POPUP_DOWN: my pickups
    NEAR_ME = 1.5    tiles round my body's box (2 x 3 tiles): my sprite, my held item, my held torch's flame (approach.NEAR_ME)
    TORCH_R = 4.0    tiles of a held torch's bright glow (a stated default, not measured: the 3 torch parts by eye lay within it)
    LIGHT_R = 2.5    tiles: the glow round me when the light I carry is unknown (stated default)
Sends no input to the game."""
import bisect, json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]

ME = (728.0 / 1456, 405.0 / 819)
TILES_ACROSS = 120.0
TRAIL_S = .5
SWING_TAIL = .5
SWING_R = 3.75
BEHIND = 1.25
PTR_R = 2.0
REACH_X, REACH_Y = 6.0, 5.0
BOX_R = 1.2
CHANGED_S = 3.0
CHANGE_R = 1.2
TEXT_S = 1.5
RISE = 4.5
LINE_GLYPHS, LINE_H = 4, 10
POPUP = (-256, -128, 256, -3)
POPUP_DOWN = 64             # px at 1080 below my middle: popups stay where they were written while I fall or climb (by eye, 22 Dec:
                            # 'Stone Block (12)' at my feet' level in a shaft, claude_56); the kill camera's crop reaches as far
NEAR_ME = 1.5
TORCH_R = 4.0
LIGHT_R = 2.5

# the game's actions -> my names for the keys (bindings come from the game's input profiles.json, never assumed)
ACT = {"Left": "left", "Right": "right", "Jump": "jump", "Down": "down", "MouseLeft": "use", "MouseRight": "alt",
       "SmartSelect": "shift", "SmartCursor": "cursor"}
KEYNAMES = ("left", "right", "jump", "down", "use", "alt", "shift", "cursor")
# words in an item's name -> its kind (the game's own item classes, by name; first match wins; a name with none of them: None)
KIND = (("torch", "torch"), ("pickaxe", "tool"), ("drill", "tool"), ("hamaxe", "tool"), ("axe", "tool"), ("hammer", "tool"),
        ("chainsaw", "tool"), ("staff", "staff"), ("wand", "staff"), ("rod", "staff"), ("sword", "melee"), ("blade", "melee"),
        ("cutlass", "melee"), ("katana", "melee"), ("saber", "melee"), ("platform", "placeable"), ("block", "placeable"),
        ("wood", "placeable"), ("brick", "placeable"), ("wall", "placeable"), ("dirt", "placeable"), ("stone", "placeable"),
        ("rope", "placeable"), ("ore", "placeable"), ("bar", "placeable"), ("workbench", "placeable"), ("chest", "placeable"))
HANDS = {"tool", "placeable", "torch"}             # kinds whose use changes a tile at the pointer
REACH = {"melee": SWING_R}                          # reach of a swing by kind (tiles from my middle); others: the default
# the film recorder's key names (watch_player.KEYS) -> the key codes the body uses (VK; mouse buttons as LoopBody holds them)
REC = {"left": 0x41, "right": 0x44, "up": 0x57, "down": 0x53, "jump": 0x20, "hook": 0x45, "smart": 0xA0, "cursor": 0xA2,
       "mount": 0x52, "heal": 0x48, "buff": 0x42, "use": "L", "use2": "R", "bag": 0x49, "map": 0x4D,
       **{f"key{n}": 0x30 + n for n in range(10)}, "side1": "X1", "side2": "X2"}
REC_SEES = {"left", "right", "jump", "down", "use", "alt", "shift", "cursor"}      # every key name above is watched by the recorder


def kind_of(item):
    if not item: return None
    s = str(item).lower()
    for w, k in KIND:
        if w in s: return k
    return None


class Doing:
    """One moment of what I am doing (fields: module docstring). None = unknown."""
    __slots__ = ("t", "pointer", "trail", "tilebox", "keys", "slot", "item", "kind", "swing", "changed", "text", "light", "src", "ask")

    def __init__(self, **kw):
        for k in self.__slots__: setattr(self, k, kw.get(k))

    def held(self, k):
        """True / False / None (unknown) for one key name."""
        return None if self.keys is None else self.keys.get(k)

    def row(self):
        """The compact form for the tick trace: short keys, rounded numbers."""
        r = lambda v, n=3: None if v is None else round(v, n)
        sw = self.swing or {}
        return {"t": r(self.t, 2), "p": self.pointer and [r(self.pointer[0]), r(self.pointer[1])],
                "k": None if self.keys is None else "".join(k[0].upper() for k, v in self.keys.items() if v),
                "kn": None if self.keys is None else [k for k, v in self.keys.items() if v is not None],
                "sl": self.slot, "it": self.item, "kd": self.kind, "tb": self.tilebox,
                "sw": [sw.get("active"), sw.get("side"), r(sw.get("reach"), 2)] if self.swing else None,
                "ch": [[r(t, 2), r(dx, 1), r(dy, 1), w] for t, dx, dy, w in self.changed or ()],
                "tx": None if self.text is None else [[r(t, 2), k, b and [r(v) for v in b]] for t, k, b in self.text],
                "li": self.light, "src": self.src, **({"as": self.ask} if self.ask else {})}

    @classmethod
    def from_row(cls, row):
        if not row: return None
        keys = None                     # one letter a key, each unique: l(eft) r(ight) j(ump) d(own) u(se) a(lt) s(hift) c(ursor)
        if row.get("k") is not None:
            known = set(row.get("kn") or ()); keys = {n: (n[0].upper() in row["k"]) if n in known else None for n in KEYNAMES}
        sw = row.get("sw")
        return cls(t=row.get("t"), pointer=tuple(row["p"]) if row.get("p") else None, trail=None, tilebox=row.get("tb"), keys=keys,
                   slot=row.get("sl"), item=row.get("it"), kind=row.get("kd"),
                   swing=dict(active=sw[0], side=sw[1], reach=sw[2]) if sw else None,
                   changed=[tuple(c) for c in row.get("ch") or ()], text=None if row.get("tx") is None else [tuple(x) for x in row["tx"]],
                   light=row.get("li"), src=row.get("src"), ask=row.get("as"))

    def __repr__(self):
        return "Doing(" + json.dumps(self.row(), default=str) + ")"


class Tracker:
    """Fed one moment at a time (live: each tick; film: each key-log row); keeps what a moment alone cannot say: when use went down
    and on which side, the pointer's trail, what my hands changed, the text I caused. One instance per body."""

    def __init__(self, keys=None, slot_keys=True, src="live"):
        self.code_act = {}
        for act, code in (keys or {}).items():
            if act.startswith("_"): continue
            if act in ACT: self.code_act.setdefault(code, ACT[act])
            elif act.startswith("Hotbar") and act[6:].isdigit(): self.code_act.setdefault(code, int(act[6:]))
        self.sees = {ACT[a] for a in (keys or {}) if a in ACT}        # a key with no binding is a key I cannot know about
        self.slot_keys, self.src = slot_keys, src
        self.prev_use, self.use_down, self.use_up, self.side, self.slot = False, None, None, None, None
        self.trail, self.changed, self.texts, self.text_known, self.t = [], [], [], False, None

    def feed(self, t, held, pointer=None, slot=None, item=None, light=None, sees=None, text=None, mid=ME):
        """held: key codes down now; pointer (u, v) share or None; slot / item: the body's reading of the bar (None: unknown;
        on film the slot follows the Hotbar keys pressed); text: [(t, kind, box)] newly read text I caused (None: not read now);
        sees: the key names the source can see (default: every bound one)."""
        sees = self.sees if sees is None else set(sees)
        down = {self.code_act[c] for c in held if c in self.code_act}
        keys = {k: (k in down) if k in sees else None for k in KEYNAMES}
        if self.slot_keys:
            pressed = [d for d in down if isinstance(d, int)]
            if pressed: self.slot = pressed[-1]
        slot = slot if slot is not None else self.slot
        kind = kind_of(item)
        if pointer is not None:
            self.trail = [(tt, p) for tt, p in self.trail if t - tt <= TRAIL_S] + [(t, tuple(pointer))]
        else:
            self.trail = [(tt, p) for tt, p in self.trail if t - tt <= TRAIL_S]
        use = keys.get("use")
        if use and not self.prev_use:                                     # use went down: the swing's side is fixed now
            self.use_down = t
            self.side = None if pointer is None else (1 if pointer[0] >= mid[0] else -1)
        if self.prev_use and not use: self.use_up = t
        self.prev_use = bool(use)
        active = None if use is None else bool(use or (self.use_up is not None and t - self.use_up <= SWING_TAIL and self.use_down is not None))
        reach = REACH.get(kind)
        swing = dict(active=active, side=self.side if active else None, reach=reach or SWING_R, reach_src="kind" if reach else "default")
        # what my hands changed: use held with something that changes tiles (or an unknown item) at the pointer's tile within reach
        if use and pointer is not None and kind not in ("melee", "staff"):
            dx, dy = to_tiles(pointer, mid)
            k = min(1.0, REACH_X / max(abs(dx), 1e-6), REACH_Y / max(abs(dy), 1e-6))
            dx, dy = round(dx * k), round(dy * k)
            what = {"torch": "torch placed", "placeable": "tile placed", "tool": "tile dug"}.get(kind, "tile used (kind unknown)")
            if keys.get("shift") and kind is None: what = "auto-selected item used (torch or tool)"
            self.changed = [c for c in self.changed if (c[1], c[2]) != (dx, dy)] + [(t, dx, dy, what)]
        self.changed = [c for c in self.changed if t - c[0] <= CHANGED_S][-8:]
        if text is not None:
            self.text_known = True; self.texts += [tuple(x) for x in text]
        self.texts = [x for x in self.texts if t - x[0] <= TEXT_S]
        if light is None and kind is not None: light = TORCH_R if kind == "torch" else 0.0
        tilebox = None
        if keys.get("shift") or kind in HANDS: tilebox = True
        elif kind in ("melee", "staff") and keys.get("shift") is False: tilebox = False
        self.t = t
        return Doing(t=t, pointer=tuple(pointer) if pointer is not None else None, trail=[p for _, p in self.trail], tilebox=tilebox,
                     keys=keys, slot=slot, item=item, kind=kind, swing=swing, changed=list(self.changed),
                     text=list(self.texts) if self.text_known else None, light=light, src=self.src)


def to_tiles(p, mid=ME):
    """(u, v) share -> (dx, dy) tiles from my middle, east +, UP + (the full picture: 120 tiles across, square tiles 16:9)."""
    return (p[0] - mid[0]) * TILES_ACROSS, -(p[1] - mid[1]) * TILES_ACROSS * 9 / 16


# ---------------------------------------------------------------- film
def keylog(film):
    """claude_NN.jsonl beside a film -> [(t, set of recorder key names, mx, my)] (mouse as a share from the picture's middle).
    Never player_04 (an exam world, off limits)."""
    if "player_04" in str(film): raise SystemExit("player_04 is off limits")
    import dig
    return dig.keylog(film)


class Film:
    """The same Tracker fed from a film's key log, row by row (60 a second), so the film's record is built as the live one is.
    names: {slot: item name} when known for that film (a film tells no names by itself: item and kind are then None)."""

    def __init__(self, film=None, rows=None, keys=None, names=None):
        import bodies
        self.rows = rows if rows is not None else keylog(film); self.ts = [r[0] for r in self.rows]
        self.keys = keys if keys is not None else (bodies.bindings() or _CUSTOM)
        self.names = dict(names or {}); self.reset()

    def reset(self): self.T = Tracker(self.keys, src="film"); self.i = 0; self.last = None

    def at(self, t, picture=None, text=None):
        """The record at film time t (rows fed up to t; earlier t starts over 10 s before). picture: the film's picture at t, to
        read the text over my head (read_text); text: already read text events instead."""
        if self.last is not None and t < self.last: self.reset()
        if self.i == 0: self.i = max(0, bisect.bisect_left(self.ts, t - 10.0))
        d = None
        while self.i < len(self.rows) and self.rows[self.i][0] <= t:
            rt, names, mx, my = self.rows[self.i]; self.i += 1
            held = {REC[n] for n in names if n in REC}
            slot = self.T.slot
            d = self.T.feed(rt, held, pointer=(mx + .5, my + .5), item=self.names.get(str(slot)) if slot else None, sees=REC_SEES)
        if text is None and picture is not None: text = read_text(picture, t)
        if d is None or text is not None:
            slot = self.T.slot
            rt = self.rows[self.i - 1] if self.i else None
            held = {REC[n] for n in rt[1] if n in REC} if rt else set()
            d = self.T.feed(t, held, pointer=(rt[2] + .5, rt[3] + .5) if rt else None, item=self.names.get(str(slot)) if slot else None,
                            sees=REC_SEES, text=text)
        self.last = t; return d


_CUSTOM = {"Left": 0x41, "Right": 0x44, "Jump": 0x20, "Down": 0x53, "MouseLeft": "L", "MouseRight": "R", "SmartSelect": 0xA0,
           "SmartCursor": 0xA2, "Hotbar1": "X2", "Hotbar2": "X1", **{f"Hotbar{n}": 0x30 + n for n in range(3, 9)},
           "Hotbar9": 0x32, "Hotbar10": 0x31}   # the player's Custom profile of 20 Dec, used only when the profile file is not found


_reader = None


def read_text(a, t, mid=ME):
    """The text over my head in picture a (gametext's lines read with its store, in its popup column and round the swing): ->
    [(t, kind, box share)] for pickups and damage numbers. Costs about .1 s: for films and the text process, never a tick."""
    global _reader
    import gametext
    if _reader is None: _reader = gametext.Reader(save_unknown=False)
    H, W = a.shape[:2]; sc = W / 1920.0
    cx, cy = mid[0] * W, mid[1] * H
    x0, y0, x1, y1 = int(cx + POPUP[0] * sc), int(cy + POPUP[1] * sc), int(cx + POPUP[2] * sc), int(cy + POPUP_DOWN * sc)
    x0, y0 = max(0, x0), max(0, y0); crop = a[y0:y1, x0:x1]
    import numpy as np
    crop = np.ascontiguousarray(crop[..., :3]); _reader.scale = sc; out = []
    lns = gametext.lines(crop, sc)
    for ln in lns:
        txt = _reader.read(ln, crop)
        p = gametext.parse(txt, ln.colour, _reader.vocab)
        if p is not None and p[0] == "name": continue
        if p is not None and p[0] == "pickup" and gametext.cut_off(ln, lns): continue
        if p is None:                                 # unread: a line of text all the same (a pickup line), or not text
            if not (ln.colour == "white" and len(ln.glyphs) >= LINE_GLYPHS and ln.href >= LINE_H * sc): continue
            kind = "text (unread)"
        else: kind = "pickup" if p[0] == "pickup" else "damage_" + p[0]
        b = ln.box
        out.append((t, kind, ((b[0] + x0) / W, (b[1] + y0) / H, (b[2] + x0) / W, (b[3] + y0) / H)))
    return out


def text_of_events(events, t, shape, origin):
    """The loop's text events (gametext.Events through text_proc: boxes in the crop round my body) -> [(t, kind, box share)].
    origin: the crop's top-left in picture px. A pickup carries no box: None (the popup column)."""
    H, W = shape[:2]; out = []
    for e in events or ():
        k = e.get("kind")
        if k not in ("pickup", "damage_dealt", "damage_taken"): continue
        b = e.get("box")
        out.append((e.get("t", t), k, None if not b else ((b[0] + origin[0]) / W, (b[1] + origin[1]) / H, (b[2] + origin[0]) / W, (b[3] + origin[1]) / H)))
    return out


# ---------------------------------------------------------------- regions
def geometry(shape):
    """-> (mid x, mid y, px a tile) of a picture: a whole game picture (W >= 1000), or the kill camera's 512 x 192 crop at 1080
    scale (replay.cam_crop: my middle at 256, 128; 16 px a tile)."""
    H, W = shape[:2]
    if W >= 1000: return ME[0] * W, ME[1] * H, W / TILES_ACROSS
    return 256.0, 128.0, 16.0


def _px(p, shape):
    """(u, v) share of the whole picture -> px in this picture (the crop: its offset in a 1920 x 1080 picture)."""
    H, W = shape[:2]
    if W >= 1000: return p[0] * W, p[1] * H
    return p[0] * 1920 - (ME[0] * 1920 - 256), p[1] * 1080 - (ME[1] * 1080 - 128)


def regions(d, shape, now=None):
    """-> [(shape, cause)]: the parts of the picture where a change may be MY OWN effect, each with its cause. shape:
    ("box", x0, y0, x1, y1) or ("disc", x, y, r) in this picture's px.
    EXPLAINABLE BY ME, NOT "IGNORE": a sense may still report something inside a region when the evidence is not what that cause
    produces (a creature that walks into my swing is real: it came from outside, it keeps moving, it has a creature's shape).
    An unknown field gives the region its cause COULD make (unknown is never "not doing"): unknown text -> the popup column."""
    if d is None: return []
    now = d.t if now is None else now
    mx, my, tp = geometry(shape); out = []
    # me: my sprite, my held item, the flame of a held torch
    out.append((("box", mx - (1 + NEAR_ME) * tp, my - (1.5 + NEAR_ME) * tp, mx + (1 + NEAR_ME) * tp, my + (1.5 + NEAR_ME) * tp), "me"))
    sw = d.swing or {}
    if sw.get("active") is not False:                                     # active or unknown
        r = (sw.get("reach") or SWING_R) * tp; side = sw.get("side")
        why = "my swing" if sw.get("active") else "my swing (unknown)"
        if side in (1, -1):
            x0, x1 = (mx - BEHIND * tp, mx + r) if side == 1 else (mx - r, mx + BEHIND * tp)
            out.append((("box", x0, my - r, x1, my + r), why))
        else:
            out.append((("disc", mx, my, r), why))
        # a damage number rises off what I hit (always: no reader of numbers holds on every film)
        out.append((("box", mx - r, my - r - RISE * tp, mx + r, my - r * .3), "my hit's number"))
    pts = list(d.trail or ([d.pointer] if d.pointer else []))
    for p in pts[-6:]:
        x, y = _px(p, shape); out.append((("disc", x, y, PTR_R * tp), "pointer"))
    if d.pointer is not None and d.tilebox is not False and d.kind not in ("melee", "staff"):
        dx, dy = to_tiles(d.pointer)                                      # the tile box: toward the pointer, within reach
        k = min(1.0, REACH_X / max(abs(dx), 1e-6), REACH_Y / max(abs(dy), 1e-6)); n = max(1, int(math.hypot(dx * k, dy * k)))
        why = "tile box" if d.tilebox else "tile box (unknown)"
        for i in range(1, n + 1):
            f = k * i / n; out.append((("disc", mx + dx * f * tp, my - dy * f * tp, BOX_R * tp), why))
    for t, dx, dy, what in d.changed or ():
        if now - t <= CHANGED_S: out.append((("disc", mx + dx * tp, my - dy * tp, CHANGE_R * tp), what))
    H, W = shape[:2]
    sc = (W / 1920.0) if W >= 1000 else 1.0
    col = ("box", mx + POPUP[0] * sc, my + POPUP[1] * sc, mx + POPUP[2] * sc, my + POPUP_DOWN * sc)
    if d.text is None:
        out.append((col, "my text (unknown)"))
    elif any(now - c[0] <= CHANGED_S for c in d.changed or ()):      # my hands changed a tile: its pickup line is expected
        out.append((col, "my pickup (expected)"))
    else:
        for t, k, b in d.text:
            if now - t > TEXT_S: continue
            if b is None: out.append((col, "my " + k)); continue
            (x0, y0), (x1, y1) = _px(b[:2], shape), _px(b[2:], shape); pad = .5 * tp
            out.append((("box", x0 - pad, y0 - pad - RISE * tp, x1 + pad, y1 + pad), "my " + k))
    if d.ask and now - d.ask.get("t", now) <= TEXT_S and d.pointer is not None:   # my ask: the game's name line right of and under the pointer
        x, y = _px(d.pointer, shape)                                  # (nameline.read's window: 8 px left .. 470 right, 0 .. 80 down at 1920)
        out.append((("box", x - 8 * sc, y, x + 470 * sc, y + 80 * sc), "my ask's name line"))
    if d.light is None: out.append((("disc", mx, my, LIGHT_R * tp), "my light (unknown)"))
    elif d.light: out.append((("disc", mx, my, d.light * tp), "my light"))
    return out


def mask(regs, shape):
    import numpy as np
    H, W = shape[:2]; m = np.zeros((H, W), bool); yy, xx = np.ogrid[:H, :W]
    for s, _ in regs:
        if s[0] == "box":
            x0, y0, x1, y1 = (int(round(v)) for v in s[1:]); m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
        else:
            _, x, y, r = s; m |= (xx - x) ** 2 + (yy - y) ** 2 <= r * r
    return m


def causes_at(regs, x, y):
    """The causes whose region holds the point (x, y) px: what could explain a change there."""
    out = []
    for s, c in regs:
        if s[0] == "box" and s[1] <= x <= s[3] and s[2] <= y <= s[4]: out.append(c)
        elif s[0] == "disc" and (x - s[1]) ** 2 + (y - s[2]) ** 2 <= s[3] ** 2: out.append(c)
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "selftest":
        import doing_test; sys.exit(0 if doing_test.main() else 1)
    if len(sys.argv) > 2 and sys.argv[1] == "at":
        F = Film(sys.argv[2]); print(F.at(float(sys.argv[3])))
    else:
        print(__doc__)
