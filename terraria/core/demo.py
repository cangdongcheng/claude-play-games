"""core/demo.py   A film of the practice world: what the walker does there. NOT the game.
    demo.py OUT.gif  SEED CLOCK POLICY [SEED CLOCK POLICY ...]     (each triple is one strip, stacked; CLOCK in seconds after dawn)"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from overworld import Overworld, DAY, KINDS
from agent import Run, walk, in_cave
from world import EMPTY, SOLID, WATER, PLATFORM

PX, WT, HT = 6, 110, 44
COL = {"green": (60, 200, 70), "blue": (70, 110, 240), "zombie": (120, 160, 110), "eye": (240, 240, 240), "guide": (240, 200, 120)}
NAME = {"pass": "NEW: keep walking, strike in passing", "stand": "OLD: stop and fight every enemy"}


class Strip:
    def __init__(self, seed, clock, policy):
        self.w = Overworld(seed=seed, clock=clock); self.policy = policy; self.frames = []; self.done = None; self.n = 0
        self.run = Run(self.w, tick=self.tick); self.gen = walk(1, policy, until=in_cave(), budget=120)

    def tick(self):
        for _ in range(3): self.w.step()
        self.n += 1
        if self.n % 2 == 0: self.frames.append(self.draw())

    def draw(self, verdict=None):
        w = self.w; cx, cy = int(w.x // 16), int(w.y // 16); x0 = int(np.clip(cx - WT // 3, 0, w.w - WT)); y0 = int(np.clip(cy - HT * 2 // 3, 0, w.h - HT))
        k = w.k[x0:x0 + WT, y0:y0 + HT].T; night = bool(w.dark); img = np.zeros((HT, WT, 3), np.uint8)
        img[:] = (18, 22, 50) if night else (135, 190, 240)
        depth = np.cumsum(k == SOLID, axis=0)
        img[k == SOLID] = (96, 66, 40); img[(k == SOLID) & (depth == 1)] = (70, 150, 60); img[k == WATER] = (40, 90, 200); img[(k == EMPTY) & (depth > 0)] = (58, 52, 50); img[k == PLATFORM] = (170, 130, 80)
        lit = np.clip(w.light[x0:x0 + WT, y0:y0 + HT].T * 1.6 + (.25 if not night else .12), 0, 1)[..., None]
        img = (img * np.where((k == SOLID)[..., None], np.maximum(lit, .35), np.maximum(lit, .2 if night else .5) * np.where(((k == EMPTY) & (depth > 0))[..., None], 0, 1) + np.where(((k == EMPTY) & (depth > 0))[..., None], np.maximum(lit, .45), 0))).astype(np.uint8)
        im = Image.fromarray(img).resize((WT * PX, HT * PX), Image.NEAREST); d = ImageDraw.Draw(im)
        box = lambda x, y, wd, ht, c: d.rectangle([(x / 16 - x0 - wd / 2) * PX, (y / 16 - y0 - ht) * PX, (x / 16 - x0 + wd / 2) * PX, (y / 16 - y0) * PX], fill=c)
        for f in w.foes:
            fly = KINDS[f["kind"]]["move"] == "fly"; box(f["x"], f["y"] + (8 if fly else 0), 2 if f["kind"] in ("zombie", "guide") else 1.6, 3 if f["kind"] in ("zombie", "guide") else 1.3, COL[f["kind"]])
        box(w.x, w.y, 1.6, 3, (230, 40, 40) if w.tick < w.safe else (250, 120, 30))
        if w.swing > 0 and getattr(w, "blade", None): d.line([(w.x / 16 - x0) * PX, (w.y / 16 - y0 - 2) * PX, (w.x / 16 - x0 + 3 * w.blade[0]) * PX, (w.y / 16 - y0 - 1.5) * PX], fill=(255, 255, 255), width=2)
        d.rectangle([0, 0, WT * PX, 15], fill=(0, 0, 0)); life = max(0, w.life) / w.full
        d.text((4, 2), getattr(self, "hud", None) or f"PRACTICE, not the game | {NAME[self.policy]} | {'night' if night else 'day'} {w.tick / 60:3.0f} s | life {max(0, w.life):3.0f} | hits {w.hits} | keys {self.run.keys}", fill=(255, 255, 255))
        d.rectangle([WT * PX - 106, 3, WT * PX - 6, 12], outline=(255, 255, 255)); d.rectangle([WT * PX - 105, 4, WT * PX - 105 + int(98 * life), 11], fill=(220, 40, 40))
        if verdict: d.rectangle([0, HT * PX - 18, WT * PX, HT * PX], fill=(0, 0, 0)); d.text((4, HT * PX - 15), verdict, fill=(255, 230, 120))
        return im


def main(out, triples):
    strips = [Strip(int(s), float(c), p) for s, c, p in triples]
    for st in strips:
        row = st.run.do("walk east", "inside a cave", st.gen); where = st.w.where()
        said = {"there": "I am inside a cave", "sheer drop": "a pit I will not jump: I stop and say so", "sea": "the sea: the walk ends", "life low": "life under 40%: I stop", "dead": "DEAD", "blocked": "a wall three jumps do not pass: I stop", "over budget": "out of time"}[row.got]
        st.verdict = f"RESULT: {said} (truth: {where}) | {row.seconds:.0f} s, {row.keys} key changes, life lost {row.life_lost:.0f}, hits taken {st.w.hits}"; print(st.policy, st.verdict)
    n = max(len(s.frames) for s in strips) + 25; frames = []
    for i in range(n):
        im = Image.new("RGB", (WT * PX, HT * PX * len(strips) + 2 * (len(strips) - 1)))
        for j, st in enumerate(strips):
            f = st.frames[i] if i < len(st.frames) else st.draw(st.verdict); im.paste(f, (0, j * (HT * PX + 2)))
        frames.append(im.quantize(64, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=100, loop=0, optimize=False); print(out, len(frames), "frames", os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    a = sys.argv[2:]; main(sys.argv[1], [a[i:i + 3] for i in range(0, len(a), 3)])
