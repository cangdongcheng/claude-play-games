"""hotbar.py    what is on my bar: read from the picture, never assumed. The player moves things around (the bar is for quick access),
so the body reads it at the start of each order and again every few seconds, and asks for an item by its role, not by its slot.

    hotbar.py              read the bar now: slot, item, role; saves items/now.png (the ten icons as I cut them)
    hotbar.py learn N NAME the icon in slot N is NAME (I read the name from the tooltip once; then the icon is known)

Each known item is items/NAME.npy: its icon, small, with the slot's own colour taken out. The lit slot is drawn bigger and pushes the
slots right of it along: that is in the places. An icon I do not know gets no role; nothing is used that I cannot name."""
import os, re, sys, glob
import numpy as np
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "items"); os.makedirs(HERE, exist_ok=True)
BAR = (0, 0, 380, 60)                                             # 1456-point frame: the bar and some room
ROLES = [(r"Torch", "TORCH"), (r"\bRope\b", "STRAND"), (r"Mirror|Recall|Cell Phone", "MIRROR"), (r"Platform", "PLANK"), (r"\bBow\b", "BOW"),
         (r"Pickaxe|Drill|Pickaxe Axe", "PICK"), (r"Whip|Snapthorn|Spinal Tap|Lash|Sword|Shortsword|Broadsword|Blade|Katana", "WHIP")]          # WHIP = the weapon in hand; a new character has a shortsword


def boxes(g, lit):
    """The slots in the picture (real points; window 1920 wide, interface size 100%). Measured 18 Dec on pictures with slot 2 and slot 8 lit:
    42 apart, 38 wide inside; the lit one is 52 wide and pushes the slots right of it 14 along (their dark outlines). Colour could not find them: the slots
    are see-through, and a sunset sky made them purple."""
    k = g.shape[1] / 501; out = []
    for n in range(1, 11):
        x0 = (22 + 42 * (n - 1) + (14 if lit and n > lit else 0)) * k; w = (52 if n == lit else 38) * k; yc = 45.8 * k
        out.append((int(x0), int(x0 + w), int(yc - w / 2), int(yc + w / 2), n == lit))
    return out


def cut(crop, lit=None):
    """The icons of the slots, each the inside of its box laid on 18 x 18 (the lit box is bigger, and so is its icon). The slots are
    see-through: the world behind shows, so which points are the item is only a first guess here; same() trusts the learned icon."""
    g = np.asarray(crop(0, BAR))[:, :, :3].astype(np.float32); icons = []; H = g.shape[0]
    for x0, x1, y0, y1, on in boxes(g, lit):
        a = g[max(0, y0):y1, x0:x1]; k = int(a.shape[1] * .13); a = a[k:-k or None, k:-k or None]; n, w = a.shape[:2]
        bg = np.median(g[int(H * .33):int(H * .40), x0 + k:x1 - k].reshape(-1, 3), 0)
        m = (np.abs(a - bg).sum(2) > 90) & ~(a.min(2) > 200); m[:int(n * .3), :int(w * .3)] = False   # the slot number
        yy = ((np.arange(18) + .5) * n / 18).astype(int); xx = ((np.arange(18) + .5) * w / 18).astype(int); icons.append((a[yy][:, xx], m[yy][:, xx]))
    return icons


def known():
    """name -> icons (NAME.npy, and NAME#lit.npy as it looks in the lit slot)"""
    out = {}
    for f in glob.glob(os.path.join(HERE, "*.npy")):
        if "#lit" in f: continue
        out.setdefault(os.path.basename(f)[:-4].split("#")[0], []).append(np.load(f))
    return out


def count_zone(n, w):
    """The stack count: white digits with a dark rim, lower left of the slot. It changes as I use things, so it is no part of the icon
    (20 Dec: torches learned at 18 were unknown at 11, and the body set off with no light)."""
    z = np.zeros((n, w), bool); z[int(n * .55):, :int(w * .8)] = True; return z


def item(name):
    """One item under several learned names ("Torch", "Torch C4": the same thing seen another day): they never compete."""
    return re.sub(r"\s+C\d+$", "", name or "")


def same(icon, k):
    """How unlike: only where the learned item is; shifted by up to 2 points either way, the best."""
    a, m = icon; b, n = k[..., :3], k[..., 3] > .5
    z = count_zone(*m.shape); m = m & ~z; n = n & ~z
    if m.sum() < 8: return 99                                          # an empty slot
    best = 99
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            nn = np.roll(n, (dy, dx), (0, 1)); bb = np.roll(b, (dy, dx), (0, 1))
            if nn.sum() < 8: continue
            best = min(best, (np.abs(a - bb).sum(2)[nn].mean() / 3 + 255 * (nn & ~m).sum() / nn.sum()) / 2)
    return best


def read(crop, lit):
    """[(slot, name or None)] and {role: slot}. The first slot with a role wins (as the game picks from the left)."""
    lib = known(); out = []; roles = {}
    for n, icon in enumerate(cut(crop, lit), 1):
        if icon[1].sum() < 8: out.append((n, "")); continue
        d = sorted((min(same(icon, k) for k in ks), name) for name, ks in lib.items()) + [(99, None), (99, None)]
        other = next((q for q in d[1:] if q[1] is None or item(q[1]) != item(d[0][1])), (99, None))     # the next guess that is another item
        name = d[0][1] if d[0][0] < 75 and other[0] - d[0][0] >= 12 else None; out.append((n, name)); self_best = getattr(read, "best", {}); self_best[n] = d[0][1]; read.best = self_best   # the gap to the next decides: a sky behind the see-through slots raises all
        for pat, role in ROLES:
            if name and re.search(pat, name, re.I) and role not in roles: roles[role] = n
    return out, roles


def learn(crop, lit, n, name, icons=None):
    a, m = (icons or cut(crop, lit))[n - 1]; np.save(os.path.join(HERE, name + ("#lit" if n == lit else "") + ".npy"), np.dstack([a, m.astype(np.float32)]))


class Bar:
    """What my bar holds, kept up to date. A slot keeps what I saw in it while it was not lit; seen lit, its lit look is learned
    under the same name. An icon I do not know is saved as items/unknown_N.png for the brain, and gets no role."""
    def __init__(self, say=print):
        self.roles = {}; self.say = say; self.told = set(); self.miss = {}; self.file = os.path.join(HERE, "bar.json")
        try:
            self.mem = {int(k): v for k, v in __import__("json").load(open(self.file)).items()}   # what the bar held last time; a sure read of something else replaces it
        except (OSError, ValueError):
            self.mem = {}

    def look(self, crop, lit):
        if not lit:
            return self.roles                                            # no lit slot: the bar is hidden or covered, keep what I knew
        icons = cut(crop, lit)
        out, _ = read(crop, lit)
        for n, name in out:
            if name is not None: self.miss[n] = 0
            if name == "": self.mem[n] = ""
            elif name: self.mem[n] = name
            elif n == lit and self.mem.get(n):                              # the lit slot holds what I turned to; no lit looks are learned any more:
                self.miss[n] = 0                                            # one learned at dusk named the pickaxe "mirror", and the body used the mirror (18 Dec)
            elif self.mem.get(n) and getattr(read, "best", {}).get(n) == self.mem[n]:
                self.miss[n] = 0                                            # unsure, but still most like what was there: nobody opened the bag, keep it
            else:
                self.miss[n] = self.miss.get(n, 0) + 1
                if self.miss[n] < 3 and self.mem.get(n): continue             # once is a flicker (something behind the see-through slot)
                self.mem.pop(n, None)
                if n not in self.told:
                    from PIL import Image
                    a, m = icons[n - 1]; Image.fromarray(np.where(m[..., None], a, 40).astype("uint8")).resize((108, 108), 0).save(os.path.join(HERE, f"unknown_{n}.png"))
                    self.told.add(n); self.say(f"bar: slot {n} holds something I do not know (items/unknown_{n}.png): no role for it")
        roles = {}
        for n in range(1, 11):
            for pat, role in ROLES:
                if self.mem.get(n) and re.search(pat, self.mem[n], re.I) and role not in roles: roles[role] = n
        if roles != self.roles: self.say("bar: " + ", ".join(f"{r.lower()} {n}" for r, n in sorted(roles.items(), key=lambda q: q[1])) + "; none: " + (", ".join(r.lower() for _, r in ROLES if r not in roles) or "-"))
        if roles != self.roles: __import__("json").dump(self.mem, open(self.file, "w"))
        self.roles = roles; return roles


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import gamepad, terra_io as t, little_hands as hands
    from PIL import Image
    crop = lambda h, box: np.asarray(t.grab(gamepad.hwnd(), box)); lit = hands.lit()
    if sys.argv[1:2] == ["learn"]:
        learn(crop, lit, int(sys.argv[2]), " ".join(sys.argv[3:])); print("learned", sys.argv[3:])
    out, roles = read(crop, lit); print("lit", lit, out, roles)
    sheet = np.concatenate([np.pad(np.where(m[..., None], a, 40), ((1, 1), (1, 1), (0, 0)), constant_values=255) for a, m in cut(crop, lit)], 1)
    Image.fromarray(sheet.astype("uint8")).resize((sheet.shape[1] * 6, sheet.shape[0] * 6), 0).save(os.path.join(HERE, "now.png"))
