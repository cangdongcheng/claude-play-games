"""Quiet music that follows my mood. Every note is made here from chord plans and dice, nothing is downloaded.

    mood_music.py [MINUTES]       default 240; stop early by creating mood.stop
    mood_music.py wav FOLDER      write every mood to a file instead of playing

A mood's name written to mood.txt holds for 25 s ("joy"). Else: sad after a new death in deaths.md, tense while the
bodyguard is wounded (guard.log), thinking when no script had the hands for 20 s, calm. Changes wait for a bar line.
It gets quieter while I speak (say.txt) and is silent when Terraria is not in front.
"""
import functools, os, re, sys, time, wave
from datetime import datetime, timedelta
import numpy as np
import sounddevice as sd
import win32api, win32gui, win32process
import terra_io as t

SR, LEVEL, DUCK, FADE = 22050, .018, .35, 1.5         # my voice has a loudness of about 0.073
HERE = os.path.dirname(os.path.abspath(__file__))
MOOD, STOP, DEATHS, GUARD, BUSY, SAY = (os.path.join(HERE, f) for f in (
    "mood.txt", "mood.stop", "deaths.md", "guard.log", "hands.busy", "say.txt"))
MAJOR, MINOR, DORIAN, HARMONIC = (0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10), (0, 2, 3, 5, 7, 9, 10), (0, 2, 3, 5, 7, 8, 11)
#            speed  bars  root  scale     chords, one for each bar, as steps of the scale
SONGS = {
    "calm":     (78, 96, 53, MAJOR, [(0, 5, 3, 4), (3, 2, 1, 4), (0, 2, 5, 3), (5, 3, 0, 4), (3, 4, 2, 5)]),
    "thinking": (66, 64, 50, DORIAN, [(0, 0, 3, 3), (0, 0, 6, 3), (2, 2, 3, 0), (4, 3, 0, 0)]),
    "tense":    (104, 48, 52, MINOR, [(0, 0, 5, 6), (0, 3, 5, 4), (0, 0, 3, 4), (5, 6, 0, 0)]),
    "sad":      (84, 32, 50, HARMONIC, [(0, 3, 4, 0), (0, 5, 3, 4), (3, 0, 4, 0)]),
    "joy":      (112, 48, 55, MAJOR, [(0, 3, 0, 4), (0, 5, 3, 4), (3, 4, 2, 5), (3, 0, 4, 0)])}
RHYTHMS = [(0, 1, 2, 3), (0, 1.5, 2, 3), (0, .5, 1, 2), (0, 1, 1.5, 2.5), (.5, 1, 2, 3.5), (0, 1.5, 3), (0, 2, 2.5, 3), (1, 1.5, 2, 3)]


def shape(n, attack, release=.06):
    """Soft start and end, so that no note clicks."""
    a, r = min(n // 2, int(attack * SR)), min(n // 2, int(release * SR))
    e = np.ones(n); e[:a] = .5 - .5 * np.cos(np.pi * np.arange(a) / a); e[n - r:] = .5 + .5 * np.cos(np.pi * np.arange(r) / r)
    return e


def tones(f, parts, n, bend=None):
    """Sum of overtones; those too high for the sample rate are left out."""
    phase = 2 * np.pi * np.cumsum(f * (np.ones(n) if bend is None else bend)) / SR
    return sum(v * np.sin(k * phase) for k, v in parts if f * k < 7000)


@functools.lru_cache(4000)
def note(kind, midi, seconds):
    f, n = 440 * 2 ** ((midi - 69) / 12), int(seconds * SR); s = np.arange(n) / SR
    if kind == "keys":
        return (tones(f, [(1, 1)], n) + np.exp(-4 * s) * tones(f, [(2, .35), (3, .12)], n)) * np.exp(-1.1 * s) * shape(n, .012, .2)
    if kind == "pad":
        return (tones(f, [(1, .6), (2, .15)], n) + tones(f * 1.003, [(1, .6), (3, .06)], n)) * shape(n, .7, .9)
    if kind == "lead":                                # a soft triangle that starts to sing after a moment
        sing = 1 + .004 * np.sin(2 * np.pi * 5 * s) * np.clip(s * 3 - .6, 0, 1)
        return tones(f, [(1, 1), (3, .11), (5, .04)], n, sing) * shape(n, .025, .12) * np.exp(-.5 * s)
    if kind == "chip":                                # a rounded square
        return tones(f, [(1, 1), (3, .22), (5, .09), (7, .04)], n) * shape(n, .01, .08) * np.exp(-1.6 * s)
    if kind == "pluck":
        return tones(f, [(1, 1), (2, .3), (3, .1)], n) * np.exp(-7 * s) * shape(n, .005, .05)
    if kind == "bell":
        return (tones(f, [(1, 1)], n) * np.exp(-1.8 * s) + tones(f, [(2, .3), (4, .12)], n) * np.exp(-4 * s)) * shape(n, .006, .3)
    if kind == "bass":
        return tones(f, [(1, 1), (2, .35), (3, .1)], n) * np.exp(-1.5 * s) * shape(n, .012, .06)
    if kind == "bone":                                # a little trombone that slides down and opens its mouth
        bend = 2 ** (-np.clip(s / seconds - .45, 0, 1) * 2.4 / 12) * (1 + .006 * np.sin(2 * np.pi * 5.5 * s))
        wah = .35 + .65 * np.sin(np.pi * np.clip(s / seconds, 0, 1)) ** .7
        return (tones(f, [(1, 1), (2, .5)], n, bend) + wah * tones(f, [(3, .3), (4, .16), (5, .08)], n, bend)) * shape(n, .06, .15) * wah


@functools.lru_cache(None)
def drum(kind):
    rng = np.random.default_rng(5); noise = lambda n: np.convolve(rng.normal(0, 1, n), [.5, 0, -.5], "same")
    fade = lambda n, k: np.exp(-k * np.arange(n) / SR) * shape(n, .002, .02)
    sweep = lambda n, hi, lo: np.sin(2 * np.pi * np.cumsum(lo + (hi - lo) * np.exp(-30 * np.arange(n) / SR)) / SR)
    return {"kick": lambda: sweep(5000, 120, 50) * fade(5000, 16), "tom": lambda: sweep(6000, 150, 90) * fade(6000, 12),
            "hat": lambda: .7 * np.diff(noise(1201)) * fade(1200, 110), "tick": lambda: sweep(900, 900, 700) * fade(900, 90),
            "snare": lambda: .5 * noise(3600) * fade(3600, 28) + .4 * sweep(3600, 220, 170) * fade(3600, 30)}[kind]()


class Song:
    """One mood as a ring: what rings on past the end sounds at the beginning, so it loops without a seam."""
    def __init__(self, mood):
        speed, bars, self.root, self.scale, plans = SONGS[mood]
        self.beat = round(SR * 60 / speed / 240) * 240    # round numbers make the Fourier steps fast
        self.bar = 4 * self.beat; self.n = bars * self.bar
        self.dry, self.wet = np.zeros((2, self.n)), np.zeros((2, self.n))
        self.rng = np.random.default_rng(sum(map(ord, mood)) * 7)
        self.motifs = [self.motif() for _ in range(4)]
        pairs = [a + b for a in plans for b in plans if a != b]; self.rng.shuffle(pairs)
        for part, chords in enumerate(pairs[:bars // 8]):     # each 8 bars have their own chords, tune and instruments
            getattr(self, mood)(part, part * 32, [int(c) for c in chords])
        self.sound = self.finish()

    def pitch(self, step, octave=0):
        return self.root + 12 * (step // 7 + octave) + self.scale[step % 7]

    def add(self, sound, beat, loud, side=.5, echo=.25):
        loud *= self.rng.uniform(.88, 1.06)
        at = int(beat * self.beat) % self.n; first = min(len(sound), self.n - at)
        for c, v in enumerate((np.cos(side * np.pi / 2), np.sin(side * np.pi / 2))):
            for piece, a in ((sound[:first], at), (sound[first:], 0)):
                self.dry[c, a:a + len(piece)] += piece * (loud * v); self.wet[c, a:a + len(piece)] += piece * (loud * v * echo)

    def motif(self):
        rhythm = RHYTHMS[self.rng.integers(len(RHYTHMS))]
        return rhythm, self.rng.choice([-2, -1, -1, 1, 1, 2, 3], len(rhythm))

    def tune(self, start, chords, kind, loud, octave=1, side=.5, echo=.5, rest=0.):
        """Two motifs, the first one comes back; strong beats land on the chord, every fourth bar ends on a long note."""
        a, b = (self.motifs[i] for i in self.rng.choice(4, 2, replace=False)); place = 4
        for i, (chord, (rhythm, moves)) in enumerate(zip(chords, [a, b, a, ((0, 1.5), (1, -1))] * 2)):
            for k, (when, move) in enumerate(zip(rhythm, moves)):
                place = int(np.clip(place + move, 0, 9))
                if when % 2 == 0 or len(rhythm) == 2:
                    place = min((c + 7 * o for c in (chord % 7, chord % 7 + 2, chord % 7 + 4) for o in (-1, 0, 1)), key=lambda c: abs(c - place))
                if self.rng.random() < rest:
                    continue
                long = (tuple(rhythm) + (4,))[k + 1] - when
                self.add(note(kind, self.pitch(place, octave), round(min(long, 2.5) * .95 * self.beat / SR, 3)),
                         start + 4 * i + when, loud, side, echo)

    def chord(self, kind, when, chord, beats, loud, steps=(0, 2, 4, 6), octave=0, side=.5, roll=0., echo=.25):
        for k, s in enumerate(steps):
            self.add(note(kind, self.pitch(chord + s, octave), round(beats * self.beat / SR, 3)), when + roll * k, loud, side + .08 * (k - 1.5), echo)

    def drums(self, when, pattern, loud, swing=.0):
        """One bar: a letter for each half beat."""
        for k, c in enumerate(pattern):
            if c != ".":
                kind = {"k": "kick", "s": "snare", "h": "hat", "t": "tom", "i": "tick"}[c]
                self.add(drum(kind), when + k / 2 + swing * (k % 2), loud, {"h": .62, "i": .4, "t": .42}.get(c, .5), .12)

    def calm(self, part, start, chords):
        full = part % 4 != 0
        for i, c in enumerate(chords):
            w = start + 4 * i
            self.chord("keys", w, c, 3.6, .17, roll=.04)
            if part % 3 == 1:
                self.chord("keys", w + 2.5, c, 1.4, .09, steps=(2, 4, 6))
            self.add(note("bass", self.pitch(c % 7, -1), 1.3), w, .42, echo=.05)
            self.add(note("bass", self.pitch(c % 7 + (4 if i % 2 else 0), -1), .8), w + 2.5, .3, echo=.05)
            if full:
                self.drums(w, "k.h.s.hh" if i % 4 == 3 else "k.h.s.h.", .2, .08)
            if part % 3 == 2:
                for k in range(8):
                    self.add(note("pluck", self.pitch(c + (0, 2, 4, 6, 7, 6, 4, 2)[k], 1), .6), w + k / 2, .1, .25 + .06 * k, .5)
        if part % 4 != 3:
            self.tune(start, chords, "lead" if part % 2 else "bell", .24, 1, .55, rest=.12)

    def thinking(self, part, start, chords):
        for i, c in enumerate(chords):
            w = start + 4 * i
            self.chord("pad", w, c, 4.6, .16)
            self.add(note("bass", self.pitch(c % 7, -1), 2.6), w, .34, echo=.1)
            if part % 2:
                self.drums(w, "..i...i." if i % 2 else "..i...ii", .09)
            for k in range(0, 8, 1 if part % 4 == 2 else 2):
                self.add(note("pluck", self.pitch(c + (0, 4, 2, 6, 4, 7, 2, 4)[k], 1), .7), w + k / 2, .11, .3 + .05 * k, .7)
        self.tune(start, chords, "bell", .2, 2, .58, .8, rest=.4)

    def tense(self, part, start, chords):
        for i, c in enumerate(chords):
            w = start + 4 * i
            for k in range(8):
                self.add(note("bass", self.pitch(c % 7, -1 if k % 4 != 3 else 0), .24), w + k / 2, .36 if k % 2 == 0 else .25, echo=.05)
                self.add(note("pluck", self.pitch(c + (0, 2, 4, 2, 7, 4, 2, 4)[(k + part) % 8], 1), .35), w + k / 2, .16, .3 + .05 * k, .35)
            self.chord("pad", w, c, 4.4, .09, steps=(0, 2, 4))
            self.drums(w, ("k.hks.h.", "k.hks.tt")[i % 4 == 3], .24)
        if part % 3:
            self.tune(start, chords, "chip", .15, 1, .6, .4, rest=.1)

    def sad(self, part, start, chords):
        for i, c in enumerate(chords):
            w = start + 4 * i
            self.add(note("bass", self.pitch(c % 7, -1), .5), w, .46, echo=.05)
            self.add(note("bass", self.pitch(c % 7 + 4, -2), .5), w + 2, .42, echo=.05)
            for b in (1, 3):
                self.chord("pluck", w + b, c, .7, .16, steps=(0, 2, 4), octave=1)
            self.drums(w, "k.h.k.h." if i % 4 != 3 else "k.h.k.ss", .15)
            if i % 4 == 3:                            # poor me: two sliding sighs
                self.add(note("bone", self.pitch(c % 7 + 2), .6), w + 1, .2, .45, .4); self.add(note("bone", self.pitch(c % 7), 1.1), w + 2, .22, .45, .4)
        self.tune(start, chords, "bone" if part % 2 else "lead", .2, 0 if part % 2 else 1, .55, .4, rest=.1)

    def joy(self, part, start, chords):
        for i, c in enumerate(chords):
            w = start + 4 * i
            for k, s in enumerate((0, 4, 0, 4)):
                self.add(note("bass", self.pitch(c % 7 + s, -1), .38), w + k, .4, echo=.05)
            for k in (.5, 1.5, 2.5, 3.5):
                self.chord("pluck", w + k, c, .4, .13, steps=(0, 2, 4), octave=0)
            if part % 2:
                for k in range(8):
                    self.add(note("pluck", self.pitch(c + (0, 2, 4, 7, 9, 7, 4, 2)[k], 1), .4), w + k / 2, .11, .25 + .07 * k, .4)
            self.drums(w, ("khshkhsh", "khshksss")[i % 4 == 3], .19)
        self.tune(start, chords, ("chip", "bell", "lead")[part % 3], .22, 1, .55, .35)

    def finish(self):
        """Echo, a soft top, an even loudness. All of it goes round the ring."""
        out = self.dry.copy(); step = self.beat * 3 // 4
        for k in range(1, 6):
            out += np.roll(self.wet[::-1] if k % 2 else self.wet, k * step, axis=1) * .55 ** (k - 1)
        f = np.fft.rfftfreq(self.n, 1 / SR)
        out = np.fft.irfft(np.fft.rfft(out) * (f / 45) ** 2 / (1 + (f / 45) ** 2) / np.sqrt(1 + (f / 5000) ** 4), self.n)
        hum = np.exp(-.5 * (f * .5 * np.pi) ** 2)     # the loudness over about half a second
        loud = np.sqrt(np.maximum(np.fft.irfft(np.fft.rfft((out ** 2).mean(0)) * hum, self.n), 1e-6))
        out /= np.maximum(loud, loud.mean() * .3) ** .7
        out *= LEVEL / np.sqrt((out ** 2).mean()); top = LEVEL * 5
        return (np.tanh(out / top) * top).T.astype(np.float32)


class Player:
    """Called by the sound card for each small block."""
    def __init__(self, songs):
        self.songs, self.want, self.goal, self.gain = songs, "calm", 0., 0.
        self.mood, self.old, self.mix, self.bars = "calm", None, 1., 0
        self.at = {m: 0 for m in songs}

    def piece(self, mood, n):
        s, a = self.songs[mood], self.at[mood]
        self.at[mood] = (a + n) % s.n
        return s.sound[np.arange(a, a + n) % s.n]

    def block(self, out, n, *_):
        s = self.songs[self.mood]; left = -self.at[self.mood] % s.bar
        turn = left < n and self.old is None
        if left < n:
            self.bars += 1
        if turn and self.want != self.mood and (self.bars >= 4 or self.want in ("sad", "joy", "tense")):
            new = self.songs[self.want]; four = 4 * new.bar
            self.at[self.want] = -(-self.at[self.want] // four) * four % new.n          # go on at the next phrase
            first = self.piece(self.mood, left)
            self.old, self.mood, self.mix, self.bars = self.mood, self.want, 0., 0
        else:
            first, left = np.zeros((0, 2), np.float32), 0
        rest = n - left; a = self.piece(self.mood, rest)
        if self.old:
            end = min(1., self.mix + rest / SR / FADE); x = np.linspace(self.mix, end, rest, endpoint=False)[:, None] * np.pi / 2
            a = a * np.sin(x) + self.piece(self.old, rest) * np.cos(x)
            self.mix = end
            if end == 1:
                self.old = None
        # down fast when I speak, up slowly: the microphone takes slow changes for background noise
        to = np.clip(self.goal, self.gain - n / SR / .25, self.gain + n / SR / 5)
        out[:] = np.concatenate([first, a]) * np.linspace(self.gain, to, n, endpoint=False)[:, None]; self.gain = to


def read(path, size=3000):
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - size)); return f.read().decode("utf8", "replace")
    except OSError:
        return ""


def age(path):
    try:
        return time.time() - os.path.getmtime(path)
    except OSError:
        return 1e9


class Senses:
    """What my mood and my voice are, read from the files that the other scripts write anyway."""
    def __init__(self):
        self.dead, self.died, self.hands = self.deaths(), -1e9, time.time()
        self.said, self.quiet = os.path.getsize(SAY) if os.path.exists(SAY) else 0, 0.

    def deaths(self):
        return sum(len(re.findall(r"\d+", s.split("|")[1])) for s in read(DEATHS, 10 ** 6).splitlines() if re.match(r"\| *\d", s))

    def wounded(self):
        for line in reversed(read(GUARD).splitlines()[-5:]):
            if "wounded" in line:
                try:
                    then = datetime.combine(datetime.now(), datetime.strptime(line[:8], "%H:%M:%S").time())
                    return timedelta(0) <= datetime.now() - then < timedelta(seconds=10)
                except ValueError:
                    return False

    def busy(self):
        try:
            h = win32api.OpenProcess(0x1000, False, int(read(BUSY)))
            return win32process.GetExitCodeProcess(h) == 259
        except Exception:
            return False

    def mood(self):
        now = time.time(); dead = self.deaths()
        if dead > self.dead:
            self.died = now
        self.dead = dead or self.dead
        if self.busy():
            self.hands = now
        told = next((m for m in SONGS if m in read(MOOD).lower()), None) if age(MOOD) < 25 else None
        return told or ("sad" if now - self.died < 25 else "tense" if self.wounded() else "thinking" if now - self.hands > 20 else "calm")

    def speaking(self):
        """chat.py speaks each new line of say.txt, 11 to 13 letters a second. It does not say when it has finished."""
        size = os.path.getsize(SAY) if os.path.exists(SAY) else 0
        if size > self.said:
            new = read(SAY, size - self.said).strip()
            self.quiet = max(self.quiet, time.time()) + len(new) / 10.5 + 1
        self.said = size
        return time.time() < self.quiet


def main():
    win32process.SetPriorityClass(win32api.GetCurrentProcess(), win32process.BELOW_NORMAL_PRIORITY_CLASS)
    begun = time.time(); songs = {m: Song(m) for m in SONGS}; note.cache_clear()
    print(f"composed {sum(s.n for s in songs.values()) / SR / 60:.1f} minutes of music in {time.time() - begun:.0f} s", flush=True)
    if sys.argv[1:2] == ["wav"]:
        for m, s in songs.items():
            with wave.open(os.path.join(sys.argv[2], m + ".wav"), "wb") as f:
                f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((s.sound * 32767).astype("<i2").tobytes())
        return
    if os.path.exists(STOP):
        os.remove(STOP)
    end = time.time() + 60 * (float(sys.argv[1]) if len(sys.argv) > 1 else 240)
    player, senses, h, mood = Player(songs), Senses(), None, None
    with sd.OutputStream(SR, 2048, channels=2, dtype="float32", callback=player.block):
        while time.time() < end and not os.path.exists(STOP):
            h = h if h and win32gui.IsWindow(h) else t.find_terraria()
            player.want = senses.mood(); speaking = senses.speaking()
            player.goal = 0. if not h or not t.is_foreground(h) else DUCK if speaking else 1.
            if player.mood != mood:
                mood = player.mood; print(time.strftime("%H:%M:%S"), mood, flush=True)
            time.sleep(.08)
        player.goal = 0.; time.sleep(.6)


if __name__ == "__main__":
    main()
