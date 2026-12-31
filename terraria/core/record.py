"""core/record.py   Everything a run leaves behind, practice or live, in one place and on one clock.

The player, 20 Dec: calibration must use my own live tests, with key presses and film, "so you can see what you are doing and
what you have been doing, and what is a domain gap between real and simulator."

A run's record, all with the same base name:
  NAME.mkv, NAME.jsonl, NAME.json   the film, the keys really pressed (60 a second), the clock's zero     (live only: film_me.py)
  NAME.looks.jsonl                  each look: what I sensed and what I meant (the Intent)                 (Tape, below)
  NAME.ledger.jsonl                 each verb: meant, got, hit, seconds, keys, life lost                   (agent.Ledger)
`gap.py` lays these beside the practice world: the same verb, the same measures, real against practice.

    tape = Tape(io, base)             # io: the practice world or the live senses; use `tape` wherever io went
    Run(tape, Ledger(base + ".ledger.jsonl", where="live"))
"""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); STOP = os.path.join(HERE, "film_me.stop")


class Tape:
    """Sits between the agent and its io. Writes one line a look. `clock`: seconds on the film's clock (live: time.time)."""
    def __init__(self, io, base, clock=None):
        self.io, self.clock = io, clock; self.f = open(base + ".looks.jsonl", "w", encoding="utf-8"); self.s = None; self.n = 0

    def sense(self):
        self.s = self.io.sense(); return self.s

    def act(self, i):
        s = self.s; self.n += 1
        if s is not None:
            q = {"t": round(self.clock() if self.clock else s.t, 3), "st": round(float(s.t), 3), "x": round(float(s.x), 2), "y": round(float(s.y), 2), "vx": round(float(s.vx), 2), "vy": round(float(s.vy), 2),
                 "life": round(float(s.life), 1), "slot": int(s.slot), "foes": [[round(float(f[0] - s.x), 1), round(float(f[1] - s.y), 1)] for f in s.foes][:8], "grid": s.grid is not None,
                 "side": int(i.side), "up": bool(i.up), "use": bool(i.use), "want": int(i.slot or 0), "aim": [round(float(a), 1) for a in i.aim] if i.aim else None}
            self.f.write(json.dumps(q) + "\n")
        return self.io.act(i)

    def close(self):
        self.f.close()

    def __getattr__(self, name):                 # everything else (step, life, where ...) is the io's own
        return getattr(self.io, name)


def film(minutes=30):
    """Start filming my play in its own process (the game must not get slow). -> the process. Stop it with `cut()`."""
    if os.path.exists(STOP): os.remove(STOP)
    return subprocess.Popen([sys.executable, "-X", "utf8", "-u", os.path.join(HERE, "film_me.py"), str(minutes)], stdout=open(os.path.join(HERE, "film_me.log"), "w", encoding="utf-8"), stderr=subprocess.STDOUT)


def cut(proc, wait=8):
    """End the film cleanly (the file is closed by the filmer itself)."""
    open(STOP, "w").close()
    try: proc.wait(wait)
    except Exception: pass
    if os.path.exists(STOP): os.remove(STOP)


def looks(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def keys_of(looks_):
    """From my looks: how often each key changed a minute, and the share of time held: the same numbers as from a key film."""
    if len(looks_) < 2: return {}
    T = (looks_[-1]["t"] - looks_[0]["t"]) / 60 or 1e-9; out = {}
    for name, f in (("walk", lambda q: q["side"]), ("jump", lambda q: q["up"]), ("use", lambda q: q["use"])):
        v = [f(q) for q in looks_]; out[name] = dict(presses=sum(1 for a, b in zip(v, v[1:]) if b and b != a) / T, held=sum(1 for a in v if a) / len(v))
    return out


def recording_ok(base):
    """The filmer updates its pulse only after muxing video and flushing new key samples."""
    try:
        with open(base + ".pulse") as f:
            stamp = float(f.read())
        return (0 <= time.time()-stamp < 1 and os.path.isfile(base + ".mkv")
                and os.path.getsize(base + ".jsonl") > 0 and os.path.isfile(base + ".json"))
    except (OSError, ValueError):
        return False


def require_recording():
    import live
    print("film:", live.recorder())
    deadline = time.monotonic()+10
    while time.monotonic() < deadline:
        path = live.film_path()
        if path and recording_ok(path[:-4]):
            return path[:-4]
        time.sleep(.1)
    raise RuntimeError("No current Terraria video and game-key samples. Input cancelled.")
