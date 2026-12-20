"""Simulate the player talking over Claude, at several loudness ratios. No microphone, no sound."""
import numpy as np
import win32com.client as w
import chat

sapi, v = w.Dispatch("SAPI.SpVoice"), chat.Voice()
names = {x.GetDescription().split()[1]: x for x in sapi.GetVoices()}
R, N = v.OUT_RATE, v.OUT_RATE // 10
def say(who, text):
    sapi.Voice = names[who]
    return v.render(sapi, text)
COUNT = say("David", "OK, I am back. Now interrupt me while I count. One. Two. Three. Four. Five. Six. Seven. Eight. Nine. Ten. Eleven. Twelve.")
CHATTY = say("David", "I can see a huge worm down there, and honestly it looks angry. I am going to fly a bit closer and try the Zenith on it, but if it turns around I am out of here.")
WORDS = {t: say("Zira", t) for t in ("Hello?", "Stop stop stop", "Wait, look at the left side")}

HUM = np.mean([chat.bands(np.random.default_rng(i).normal(0, .003, N).astype(np.float32), R) for i in range(20)], axis=0)

def run(mine, yours=None, at=0.0, echo=0.3, delay=0.2, seed=0):
    """Seconds from the player starting to being noticed, or None."""
    rng, cut = np.random.default_rng(seed), chat.CutIn()
    env = [chat.bands(mine[i:i + N], R) for i in range(0, len(mine) - N, N)]
    mic = np.zeros(len(mine), np.float32)
    d = int(delay * R)
    mic[d:] += echo * mine[:-d]
    mic += 0.5 * echo * np.roll(mic, int(.06 * R)) + rng.normal(0, .003, len(mic)).astype(np.float32)
    if yours is not None:
        i = int(at * R); y = yours[:len(mic) - i]; mic[i:i + len(y)] += y
    for k in range(len(mine) // N):
        if cut.feed(chat.bands(mic[k * N:(k + 1) * N], R), env[max(0, k - 7):k + 2], HUM):
            return (k + 1) / 10 - at
    return None

import sys
for margin, need in ([(m, n) for m in (1.3, 1.5, 1.7, 2.0) for n in (1, 2, 3)] if "--sweep" in sys.argv else [(chat.CutIn.MARGIN, chat.CutIn.NEED)]):
    chat.CutIn.MARGIN, chat.CutIn.NEED = margin, need
    false = sum(run(m, echo=e, delay=d, seed=s) is not None for m in (COUNT, CHATTY) for e in (.05, .3, 1.0) for d in (.1, .2, .4) for s in range(5))
    print(f"margin {margin} bands {need}: false alarms {false}/90", end="")
    for ratio in (4, 2, 1, .5):
        got = [run(m, y * ratio * .3, at, echo=.3, seed=i) for m in (COUNT, CHATTY) for y in WORDS.values() for i, at in enumerate((2.5, 4.1, 6.3))]
        ok = [g for g in got if g is not None and g >= 0]
        print(f" | {ratio}x: {len(ok)}/{len(got)} in {np.median(ok) if ok else 0:.1f}s", end="")
    print()
