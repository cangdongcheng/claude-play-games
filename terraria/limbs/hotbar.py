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
         (r"Pickaxe|Drill|Pickaxe Axe", "PICK"), (r"Whip|Snapthorn|Spinal Tap|Lash", "WHIP")]


def boxes(g):
    """The slots, found by colour (blue inside, the lit one yellow; the world shows between them). Their middles are on one line."""
    H = g.shape[0]; band = g[int(H * .33):int(H * .40)].astype(int); blue = np.abs(band - (66, 70, 171)).sum(2) < 45
    yellow = (band[..., 0] > 235) & (band[..., 1] > 190) & (band[..., 2] < 150); on = (blue | yellow).mean(0) > .5; out = []; x = 0
    while x < len(on):
        if on[x]:
            e = x
            while e < len(on) and on[e]: e += 1
            if e - x > g.shape[1] * .04: out.append((x, e, yellow[:, x:e].mean() > .5))
            x = e
        else: x += 1
    yc = H * .576; return [(int(x0), int(x1), int(yc - (x1 - x0) / 2), int(yc + (x1 - x0) / 2), lit) for x0, x1, lit in out]


def cut(crop, lit=None):
    """The icons of the slots, each cut to its own outline and laid on 18 x 18: where it sits and how big it is drawn do not matter."""
    g = np.asarray(crop(0, BAR))[:, :, :3].astype(np.float32); icons = []
    for x0, x1, y0, y1, on in boxes(g)[:10]:
        a = g[max(0, y0):y1, x0:x1]; k = int(a.shape[1] * .13); a = a[k:-k or None, k:-k or None]
        bg = np.median(np.concatenate([a[:, :2], a[:, -2:]], 1), 1)[:, None]
        m = (np.abs(a - bg).sum(2) > 80) & ~(a.min(2) > 200); n = a.shape[0]; m[:int(n * .3), :int(n * .3)] = False   # the slot number
        if m.sum() < 8: icons.append((np.zeros((18, 18, 3), np.float32), np.zeros((18, 18), bool))); continue
        ys, xs = np.nonzero(m); h = max(ys.max() - ys.min(), xs.max() - xs.min()) + 1; cy, cx = (ys.max() + ys.min()) / 2, (xs.max() + xs.min()) / 2
        yy = np.clip((cy - h / 2 + (np.arange(18) + .5) * h / 18).astype(int), 0, n - 1); xx = np.clip((cx - h / 2 + (np.arange(18) + .5) * h / 18).astype(int), 0, a.shape[1] - 1)
        icons.append((a[yy][:, xx], m[yy][:, xx]))
    return icons


def known():
    """name -> icons (NAME.npy, and NAME#lit.npy as it looks in the lit slot)"""
    out = {}
    for f in glob.glob(os.path.join(HERE, "*.npy")):
        out.setdefault(os.path.basename(f)[:-4].split("#")[0], []).append(np.load(f))
    return out


def same(icon, k):
    a, m = icon; b, n = k[..., :3], k[..., 3] > .5; u = m | n
    if m.sum() < 8: return 99                                          # an empty slot
    return (np.abs(a - b).sum(2)[u].mean() / 3 + 255 * (m ^ n).sum() / max(1, u.sum())) / 2


def read(crop, lit):
    """[(slot, name or None)] and {role: slot}. The first slot with a role wins (as the game picks from the left)."""
    lib = known(); out = []; roles = {}
    for n, icon in enumerate(cut(crop), 1):
        if icon[1].sum() < 8: out.append((n, "")); continue
        best = min(((same(icon, k), name) for name, ks in lib.items() for k in ks), default=(99, None)); name = best[1] if best[0] < 40 else None; out.append((n, name))
        for pat, role in ROLES:
            if name and re.search(pat, name, re.I) and role not in roles: roles[role] = n
    return out, roles


def learn(crop, lit, n, name, icons=None):
    a, m = (icons or cut(crop))[n - 1]; np.save(os.path.join(HERE, name + ("#lit" if n == lit else "") + ".npy"), np.dstack([a, m.astype(np.float32)]))


class Bar:
    """What my bar holds, kept up to date. A slot keeps what I saw in it while it was not lit; seen lit, its lit look is learned
    under the same name. An icon I do not know is saved as items/unknown_N.png for the brain, and gets no role."""
    def __init__(self, say=print):
        self.mem = {}; self.roles = {}; self.say = say; self.told = set()

    def look(self, crop, lit):
        icons = cut(crop)
        if len(icons) < 10:
            return self.roles                                            # the bar is hidden or covered: keep what I knew
        out, _ = read(crop, lit)
        for n, name in out:
            if name == "": self.mem[n] = ""
            elif name: self.mem[n] = name
            elif n == lit and self.mem.get(n):
                learn(crop, lit, n, self.mem[n], icons); self.say(f"bar: learned how {self.mem[n]} looks lit")
            else:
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
        self.roles = roles; return roles


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import autoplay as au, terra_io as t, little_hands as hands
    from PIL import Image
    crop = lambda h, box: np.asarray(t.grab(au.h, box)); lit = hands.lit()
    if sys.argv[1:2] == ["learn"]:
        learn(crop, lit, int(sys.argv[2]), " ".join(sys.argv[3:])); print("learned", sys.argv[3:])
    out, roles = read(crop, lit); print("lit", lit, out, roles)
    sheet = np.concatenate([np.pad(np.where(m[..., None], a, 40), ((1, 1), (1, 1), (0, 0)), constant_values=255) for a, m in cut(crop)], 1)
    Image.fromarray(sheet.astype("uint8")).resize((sheet.shape[1] * 6, sheet.shape[0] * 6), 0).save(os.path.join(HERE, "now.png"))
