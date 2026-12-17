"""My own reward: is this getting anywhere?   (17 Dec: hours of busy work, and only the player noticed that nothing came of it)

    reward.py                       the score of today, where it came from, what is open
    reward.py watch [MINUTES]       beside the game: prints every gain, and BORED after ten minutes without one; writes score.now for the stream
    reward.py claim KIND NAME       heart, defence, weapon, build or first; keeps a picture of the screen as proof. A name counts once.
    reward.py bet PERCENT MINUTES CLAIM        before a plan: "65 8 I reach the sea alive"
    reward.py settle NUMBER yes|no [LESSON]    afterwards; a big surprise is refused without a lesson

Points come from the game: places from trail.txt (player.py writes it, only when it truly knows where it is), deaths and flights from
player.log, the rest from a picture. Nothing counts twice: no points for old ground, for kills, for being busy.
What it cannot do: change my reflexes. It works only because I read it before I choose. Is it fun to watch? Only a person can tell.
"""
import json, math, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); F = lambda name: os.path.join(HERE, name)
WORTH = dict(ground=1, record=10, first=15, build=15, defence=10, weapon=30, heart=40, flight=-5, death=-20)
CELL, BORED, RECORD = 25, 10, .95                           # tiles; minutes; a record must be 5 % faster
SIGHTS = ("mountain lake", "flower grotto with")           # milestones of the way west; a trip starts at my bed
EVENT = re.compile(r"^\W*(\d\d):(\d\d):(\d\d) (.*)")


def ledger():
    """Every gain and loss ever, one line each: time|kind|points|name. The only truth; everything else is counted from it."""
    if not os.path.exists(F("rewards.txt")):
        return []
    rows = [q.rstrip("\n").split("|", 3) for q in open(F("rewards.txt"), encoding="utf8") if q.count("|") >= 3]
    return [(float(a), b, int(c), d) for a, b, c, d in rows]


class Reward:
    def __init__(self, rows=None, save=True, old=()):
        self.rows = ledger() if rows is None else rows; self.save = save; self.seen = set(old)
        self.seen |= {d for _, k, _, d in self.rows if k == "ground"}; self.names = {(k, d) for _, k, _, d in self.rows}
        self.best = {}; self.start = None; self.passed = set(); self.meant = 0
        for _, k, _, d in self.rows:
            if k in ("record", "time"):
                name, s = d.rsplit(" ", 1); self.best[name] = min(self.best.get(name, 1e9), float(s))

    def give(self, when, kind, name, points=None):
        row = (when, kind, WORTH[kind] if points is None else points, name); self.rows.append(row); self.names.add((kind, name))
        if self.save:
            with open(F("rewards.txt"), "a", encoding="utf8") as f:
                f.write(f"{when:.0f}|{kind}|{row[2]}|{name}\n")
        return row

    def deaths(self):
        return max((int(d) for _, k, _, d in self.rows if k == "death"), default=0)

    def diary(self, when):
        """Deaths that only deaths.md knows: I died while no fighter was running (number 28). They carry their number from there,
        so one that player.py saw and I wrote down later counts once."""
        text = open(F("deaths.md"), encoding="utf8").read() if os.path.exists(F("deaths.md")) else ""
        last = max((int(n) for q in text.splitlines() if re.match(r"\| *\d", q) for n in re.findall(r"\d+", q.split("|")[1])), default=0)
        return [self.give(when, "death", str(n)) for n in range(self.deaths() + 1, last + 1)]

    def at(self, when, x, y):
        """I stand on tile x, y, and I am sure of it."""
        if abs(x) < 5 and abs(y) < 5:
            self.start, self.passed = when, set()           # the clock of a trip starts when I leave the bed
        cell = f"{math.floor(x / CELL)},{math.floor(y / CELL)}"
        if cell not in self.seen:
            self.seen.add(cell); return self.give(when, "ground", cell)

    def event(self, when, text):
        if text.startswith("I died"):
            self.start = None; return self.give(when, "death", str(self.deaths() + 1))
        if text.startswith("done: home"):
            self.meant = when
        if text.startswith(("home by mirror", "going home at")):          # player.py; guard.py. Going home because I chose to is no flight
            self.start = None
            if when - self.meant < 10:
                return
            return self.give(when, "flight", text[:40])
        sight = next((s for s in SIGHTS if text.startswith("I know this place: " + s)), None)
        if sight and self.start and sight not in self.passed and when - self.start < 1800:
            self.passed.add(sight); took, old = when - self.start, self.best.get(sight)
            if old is None or took < old * RECORD:
                self.best[sight] = took
                return self.give(when, "record" if old else "time", f"{sight} {took:.0f}", None if old else 0)          # the first time is only the mark to beat


def read_log(text, day):
    """player.log has the hour but no date: after midnight the clock jumps back."""
    last = 0
    for line in text.replace("\0", "").splitlines():
        if m := EVENT.match(line):
            s = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]); day += 86400 * (s < last - 43200); last = s; yield day + s, m[4]


def midnight(when=None):
    q = time.localtime(when); return time.mktime((q.tm_year, q.tm_mon, q.tm_mday, 0, 0, 0, 0, 0, -1))


def bets():
    return json.load(open(F("bets.json"), encoding="utf8")) if os.path.exists(F("bets.json")) else []


def keep(b):
    json.dump(b, open(F("bets.json"), "w", encoding="utf8"), indent=1)


def surprise(b):
    """Bits: 0 = I knew it, 1 = a coin, 3.3 = I was 90 % sure and wrong. This is the dopamine part: what I did not expect is what I can learn."""
    return -math.log2(b["p"] if b["came"] else 1 - b["p"])


def line(rows, now):
    today = [r for r in rows if r[0] >= midnight(now)]; n = sum(r[1] == "ground" and r[2] > 0 for r in today)
    return f"Score today: {sum(r[2] for r in today):+d}  ·  new ground: {n}"


def report(rows, now):
    today = [r for r in rows if r[0] >= midnight(now)]; print(line(rows, now))
    for k in WORTH:
        if q := [r for r in today if r[1] == k and r[2]]:
            print(f"  {k:8} {len(q):3} x  {sum(r[2] for r in q):+4}" + ("" if k == "ground" else "   " + "; ".join(r[3] for r in q)[:150]))
    gain = [r[0] for r in rows if r[2] > 0]; print("last gain:", time.strftime("%d.%m. %H:%M", time.localtime(gain[-1])) if gain else "never")
    done = [b for b in bets() if "came" in b]
    for b in bets():
        if "came" not in b:
            print(f"  open bet {b['n']}: {b['p']:.0%} {b['claim']}" + ("   OVERDUE, settle it" if now > b["by"] else ""))
    if done:
        print(f"bets: {len(done)}, came true {sum(b['came'] for b in done) / len(done):.0%}, I had said {sum(b['p'] for b in done) / len(done):.0%}; mean surprise {sum(map(surprise, done)) / len(done):.1f} bits")


def watch(minutes):
    """Follows trail.txt and player.log from now on. Every line it prints is meant to wake my slow brain."""
    r = Reward(); now = began = quiet = time.time(); pos = {n: os.path.getsize(F(n)) if os.path.exists(F(n)) else 0 for n in ("trail.txt", "player.log", "guard.log")}; told = set()
    while now < began + 60 * minutes:
        claimed = ledger()[len(r.rows):]; r.rows += claimed; r.names |= {(q[1], q[3]) for q in claimed}; new = {}          # what "claim" wrote meanwhile
        for n in pos:
            size = os.path.getsize(F(n)) if os.path.exists(F(n)) else 0; pos[n] = 0 if size < pos[n] else pos[n]
            if size > pos[n]:
                with open(F(n), "rb") as f:
                    f.seek(pos[n]); data = f.read(); cut = data.rfind(b"\n") + 1; pos[n] += cut; new[n] = data[:cut].decode("utf8", "replace")
        got = claimed + r.diary(now) + [r.at(*map(float, q.split()[:3])) for q in new.get("trail.txt", "").splitlines()] + [r.event(w, q) for n in ("player.log", "guard.log") for w, q in read_log(new.get(n, ""), midnight(now))]
        got = [q for q in got if q]; plus = [q for q in got if q[2] > 0]
        if plus:
            quiet = now
        ground = sum(q[1] == "ground" for q in got)
        if ground:
            print(f"+{ground} new ground, at cell {[q[3] for q in got if q[1] == 'ground'][-1]}", flush=True)
        for q in got:
            if q[1] != "ground":
                print(f"{q[2]:+d} {q[1]}: {q[3]}", flush=True)
        if now - quiet > 60 * BORED:
            print(f"BORED: {BORED} minutes without a single point. Drop this plan, choose another kind of goal.", flush=True); quiet = now
        for b in bets():
            if "came" not in b and now > b["by"] and b["n"] not in told:
                told.add(b["n"]); print(f"bet {b['n']} is due: {b['claim']}", flush=True)
        open(F("score.now"), "w", encoding="utf8").write(line(r.rows, now)); time.sleep(2); now = time.time()


def claim(kind, name):
    if kind not in ("heart", "defence", "weapon", "build", "first"):
        sys.exit("kinds: heart defence weapon build first")
    r = Reward()
    if (kind, name) in r.names:
        sys.exit("that one is counted already")
    import films, terra_io as t
    from PIL import Image
    h = t.find_terraria()
    if not h or not t.is_foreground(h):
        sys.exit("no proof, no points: the game is not in front")
    path = os.path.join(films.folder("proof"), time.strftime("%Y%m%d_%H%M%S_") + re.sub(r"\W+", "_", f"{kind} {name}") + ".jpg")
    Image.fromarray(t.grab(h, (0, 0, 1456, 819))[:, :, :3]).save(path, quality=85); print(r.give(time.time(), kind, name), path)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    a = sys.argv[1:] or ["show"]; now = time.time()
    if a[0] == "watch":
        watch(float(a[1]) if len(a) > 1 else 240)
    elif a[0] == "claim":
        claim(a[1], " ".join(a[2:]))
    elif a[0] == "bet":
        p = float(a[1]) / 100; b = bets()
        if not .01 <= p <= .99:
            sys.exit("between 1 and 99: nothing is certain")
        b.append(dict(n=len(b) + 1, p=p, by=now + 60 * float(a[2]), claim=" ".join(a[3:]))); keep(b); print("bet", len(b), b[-1]["claim"])
    elif a[0] == "settle":
        b = bets(); q = b[int(a[1]) - 1]; q["came"] = {"yes": True, "no": False}[a[2]]; q["lesson"] = " ".join(a[3:]); s = surprise(q)
        if s > 1.5 and not q["lesson"]:
            sys.exit(f"{s:.1f} bits of surprise: write down what I had believed wrongly")
        keep(b); print(f"{s:.1f} bits of surprise")
    else:
        Reward().diary(now); report(ledger(), now)
