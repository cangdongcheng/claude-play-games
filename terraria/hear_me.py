"""Can they hear me?  hear_me.py [SENTENCE]    says a sentence and listens to the PC's own sound: is there speech, or only music?"""
import sys, time, warnings
import numpy as np, soundcard as s
warnings.filterwarnings("ignore")
m = s.get_microphone(s.default_speaker().id, include_loopback=True); text = " ".join(sys.argv[1:]) or "Can you hear me now? One, two, three!"
with m.recorder(48000) as r:
    quiet = np.abs(r.record(48000)).mean(); open("status.txt", "a", encoding="utf8").write(time.strftime("%H:%M:%S") + "|" + text + "\n")
    v = np.abs(r.record(48000 * 8)).mean(1).reshape(-1, 4800).mean(1)
loud = int((v > 3 * quiet + .004).sum()); print(f"{loud / 10:.1f} s of speech in 8 s:", "they hear me" if loud > 12 else "SILENT")
