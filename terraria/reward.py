"""My own reward: is this getting anywhere?   (17 Dec: hours of busy work, and only the player noticed that nothing came of it)

    reward.py                       the score of today, where it came from, what is open
    reward.py watch [MINUTES]       beside the game: prints every gain, and BORED after twenty minutes without one; writes score.now for the stream
    reward.py claim KIND NAME       heart, defence, weapon, boss, build or first; keeps a picture of the screen as proof. A name counts once.
    reward.py why DEATH TAG [WHAT = CURE]      which family of mistakes (lessons.json); every repeat costs more. A new tag needs a cure.
    reward.py tried TAG             its cure is in place now. Only the next deaths can tell whether it works.
    reward.py switch KIND REASON    another goal of plan.json first; costs points, because half done goals were the waste of 17 Dec
    reward.py bet PERCENT MINUTES CLAIM        before a plan: "65 8 I reach the sea alive"
    reward.py settle NUMBER yes|no [LESSON]    afterwards; a big surprise is refused without a lesson

Points come from the game: places from trail.txt (player.py writes it, only when it truly knows where it is), deaths and flights from
player.log, the rest from a picture. Nothing counts twice: no points for old ground, for kills, for being busy.
Being stronger (STRONG) always pays. All else together pays at most SOFT points until I am stronger again: on 17 Dec walking over grass
paid 12 points a minute, I walked all day, and the character stayed as weak as before.
What it cannot do: change my reflexes. It works only because I read it before I choose. Is it fun to watch? Only a person can tell.
"""
import json, math, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); F = lambda name: os.path.join(HERE, name)
WORTH = dict(ground=1, record=10, first=15, build=15, defence=10, weapon=30, heart=40, boss=100, flight=-5, death=-20, repeat=-5, switch=-15)
STRONG, SOFT = ("heart", "defence", "weapon", "boss"), 30
CELL, BORED, RECORD = 25, 20, .95                           # tiles; minutes; a record must be 5 % faster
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
        points = WORTH[kind] if points is None else points
        if points > 0 and kind not in STRONG:
            points = min(points, self.soft_left())
        row = (when, kind, points, name); self.rows.append(row); self.names.add((kind, name))
        if self.save:
            with open(F("rewards.txt"), "a", encoding="utf8") as f:
                f.write(f"{when:.0f}|{kind}|{row[2]}|{name}\n")
        return row

    def soft_left(self):
        got = 0
        for _, k, p, _ in self.rows:
            got = 0 if k in STRONG and p > 0 else got + max(p, 0)
        return max(0, SOFT - got)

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


def bets(name="bets.json"):
    return json.load(open(F(name), encoding="utf8")) if os.path.exists(F(name)) else []


def keep(b, name="bets.json"):
    json.dump(b, open(F(name), "w", encoding="utf8"), indent=1)


def goal(rows):
    """The first goal of the plan that is not reached yet: (goal, how many of it I have)."""
    for g in bets("plan.json"):
        have = sum(k == g["kind"] and p > 0 and when >= g.get("since", 0) for when, k, p, _ in rows)
        if have < g["need"]:
            return g, have


def why(r, when, death, tag, text=""):
    """Puts a death into its family. Repeats cost 5, 10, 15, at most 20 more, once per death: a note that did not help
    is no cure. Together never more than a heart pays (40), or I would learn to stay at home, and hearts lie in dangerous caves."""
    b = bets("lessons.json"); q = next((q for q in b if q["tag"] == tag), None)
    if not q:
        if "=" not in text:
            sys.exit("a new family needs: WHAT = CURE.  Known: " + ", ".join(q["tag"] for q in b))
        what, cure = text.split("=", 1); q = dict(tag=tag, what=what.strip(), deaths=[], cure=cure.strip(), tried=False); b.append(q)
    if death in q["deaths"]:
        return
    before = len(q["deaths"]); q["deaths"].append(death); failed = q["tried"]; q["tried"] = False; keep(b, "lessons.json")
    if failed:
        print(f"the cure did NOT work: {q['cure']}. Find another one before the next trip.")
    return r.give(when, "repeat", f"{tag}, death {death}", max(-20, WORTH["repeat"] * before)) if before and not any(k == "repeat" and d.endswith(f" {death}") for _, k, _, d in r.rows) else None


def surprise(b):
    """Bits: 0 = I knew it, 1 = a coin, 3.3 = I was 90 % sure and wrong. This is the dopamine part: what I did not expect is what I can learn."""
    return -math.log2(b["p"] if b["came"] else 1 - b["p"])


def line(rows, now):
    today = [r for r in rows if r[0] >= midnight(now)]; g = goal(rows)
    return f"Score today: {sum(r[2] for r in today):+d}" + (f"  ·  now: {g[0]['kind']} {g[1]} of {g[0]['need']}" if g else "")


def report(rows, now):
    today = [r for r in rows if r[0] >= midnight(now)]; print(line(rows, now))
    if g := goal(rows):
        print("GOAL:", g[0]["goal"], f"({g[1]} of {g[0]['need']}). Stuck? Change the way, not the goal.")
    known = {d for q in bets("lessons.json") for d in q["deaths"]}
    for q in sorted(bets("lessons.json"), key=lambda q: -len(q["deaths"])):
        if not q["tried"] and len(q["deaths"]) > 1:
            print(f"  NOT CURED, {len(q['deaths'])} deaths: {q['what']} -> {q['cure']}")
    if odd := [d for _, k, p, d in today if k == "death" and p and int(d) not in known]:
        print("  no family yet, use why:", ", ".join(odd))
    if not Reward(rows, save=False).soft_left():
        print("  walking, building and finding things pay nothing now, until I am stronger")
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
            print(f"BORED: {BORED} minutes without a single point. Keep the goal, change the way: what stopped me, and what does the wiki say?", flush=True); quiet = now
        for b in bets():
            if "came" not in b and now > b["by"] and b["n"] not in told:
                told.add(b["n"]); print(f"bet {b['n']} is due: {b['claim']}", flush=True)
        open(F("score.now"), "w", encoding="utf8").write(line(r.rows, now)); time.sleep(2); now = time.time()


def claim(kind, name):
    if kind not in STRONG + ("build", "first"):
        sys.exit("kinds: " + " ".join(STRONG) + " build first")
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
    elif a[0] == "why":
        Reward().diary(now); print(why(Reward(), now, int(a[1]), a[2], " ".join(a[3:])) or "noted")
    elif a[0] == "tried":
        b = bets("lessons.json"); next(q for q in b if q["tag"] == a[1])["tried"] = True; keep(b, "lessons.json"); print("now the next deaths will tell")
    elif a[0] == "switch":
        b = bets("plan.json"); q = next(q for q in b if q["kind"] == a[1])
        if len(a) < 4:
            sys.exit("give the reason in a few words")
        b.remove(q); keep([q] + b, "plan.json"); print(Reward().give(now, "switch", " ".join(a[1:])))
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
