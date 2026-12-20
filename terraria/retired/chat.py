"""Chat with Claude while it plays: just talk, or press V in the game and type.

What the player says or types is added to heard.txt as "time|spoken or typed|text".
Claude reads that file between moves. Lines Claude adds to say.txt are spoken aloud.

Speech is recognised on this computer by Whisper. Audio stays in memory and is never saved.
"""
import argparse, ctypes, os, queue, threading, time
import tkinter as tk
from ctypes import wintypes

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HEARD, SAY = os.path.join(HERE, "heard.txt"), os.path.join(HERE, "say.txt")
MODELS = os.path.join(os.path.dirname(HERE), "models")
RATE, BLOCK = 16000, 1600            # 0.1 s blocks
WORDS = "Terraria, Claude, Martian Probe, Zenith, Harpy, Wyvern, Eyezor, solar eclipse, pylon."
user32 = ctypes.windll.user32


def load_model():
    from faster_whisper import WhisperModel
    return WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("WHISPER_THREADS", 2)), download_root=MODELS)      # 6 threads took 37 % of the processor and made the game stutter (18 Dec)


def transcribe(model, audio):
    """Text of a 16 kHz mono float array, or '' when it holds no clear speech."""
    segs, _ = model.transcribe(audio, language="en", beam_size=2, vad_filter=True, hotwords=WORDS,
                                  condition_on_previous_text=False)
    good = [s.text.strip() for s in segs if s.no_speech_prob < 0.6 and s.avg_logprob > -1.0]
    return " ".join(good).strip()


def note(how, text):
    with open(HEARD, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')}|{how}|{text}\n")
    print(f"{how}: {text}", flush=True)


def rms(b):
    return float(np.sqrt((b ** 2).mean()))


EDGES = (120, 300, 500, 800, 1200, 1800, 2700, 4000)


def bands(b, rate):
    """Loudness in each pitch range, so two voices can be told apart."""
    p = np.abs(np.fft.rfft(b * np.hanning(len(b)))) ** 2
    f = np.fft.rfftfreq(len(b), 1 / rate)
    return np.array([np.sqrt(p[(f >= lo) & (f < hi)].sum()) for lo, hi in zip(EDGES, EDGES[1:])]) / len(b)


class CutIn:
    """Tells the player's voice apart from Claude's own voice leaking into the microphone.

    It knows how loud Claude's speech is at each moment and pitch, learns how much of that
    reaches the microphone, and reports anything clearly louder than that.
    """
    LEARN, MARGIN, NEED = 15, 1.5, 2    # chosen with cutin_check.py --sweep

    def __init__(self):
        self.gain, self.seen, self.hits = None, [], []

    def feed(self, heard, played, floor):
        """heard: microphone bands. played: Claude's recent bands. True = player talking."""
        out = np.max(played, axis=0) if len(played) else np.zeros(len(EDGES) - 1)
        if self.gain is None:                      # still learning the echo
            if out.max() > 0.002:
                self.seen.append(heard / np.maximum(out, 0.0005))
            if len(self.seen) >= self.LEARN:
                self.gain = np.percentile(self.seen, 95, axis=0)
            return False
        expected = self.gain * np.maximum(out, 0.0005)
        loud = heard > np.maximum(self.MARGIN * expected, 4 * floor)
        hit = loud.sum() >= self.NEED
        if not hit:                                # keep following the echo, slowly
            now = heard / np.maximum(out, 0.0005)
            self.gain = np.where(now > self.gain, np.minimum(now, self.gain * 1.05), self.gain * 0.998)
        self.hits = (self.hits + [hit])[-4:]
        return sum(self.hits) >= 2


class Voice(threading.Thread):
    """Speaks say.txt. Stops at once, and drops what was queued, when the player cuts in."""
    OUT_RATE, VOLUME = 22050, 0.7             # softer than full, so the player is easy to hear

    def __init__(self):
        super().__init__(daemon=True)
        self.talking, self.last_end, self.hush = False, 0.0, threading.Event()
        self.env, self.started = [], 0.0

    def render(self, sapi, text):
        import win32com.client
        mem = win32com.client.Dispatch("SAPI.SpMemoryStream")
        mem.Format.Type = 22                       # 22 kHz, 16-bit, mono
        sapi.AudioOutputStream = mem
        sapi.Speak(text, 16)                       # 16: plain text, never markup
        return np.frombuffer(bytes(mem.GetData()), np.int16).astype(np.float32) / 32768 * self.VOLUME

    def recent(self):
        """How loud Claude was over the last 0.7 seconds, to allow for sound delay."""
        k = int((time.time() - self.started) / 0.1)
        return self.env[max(0, k - 7):k + 2]

    def run(self):
        import pythoncom, win32com.client, sounddevice as sd
        pythoncom.CoInitialize()
        sapi, pos = win32com.client.Dispatch("SAPI.SpVoice"), 0
        while True:
            with open(SAY, encoding="utf-8") as f:
                f.seek(pos)
                lines, pos = f.readlines(), f.tell()
            self.hush.clear()
            for line in filter(None, map(str.strip, lines)):
                a = self.render(sapi, line)
                n = self.OUT_RATE // 10
                self.env = [bands(a[i:i + n], self.OUT_RATE) for i in range(0, len(a) - n, n)]
                self.started, self.talking = time.time(), True
                sd.play(a, self.OUT_RATE)
                while time.time() - self.started < len(a) / self.OUT_RATE + 0.2 and not self.hush.is_set():
                    time.sleep(0.02)
                sd.stop()
                self.talking, self.last_end = False, time.time()
                if self.hush.is_set():
                    print(f"interrupted by the player after {self.last_end - self.started:.1f}s", flush=True)
                    break
            time.sleep(0.1)


class Mic(threading.Thread):
    """Cuts the microphone into utterances and transcribes them."""
    def __init__(self, voice, model):
        super().__init__(daemon=True)
        self.voice, self.model, self.blocks = voice, model, queue.Queue()

    def run(self):
        import sounddevice as sd
        with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK,
                            callback=lambda d, *_: self.blocks.put(d[:, 0].copy())):
            print("listening", flush=True)
            floor, before, talk, quiet = 0.005, [], [], 0
            cut_in, cut, hum = CutIn(), False, np.full(len(EDGES) - 1, 0.0002)
            while True:
                b = self.blocks.get()
                level = rms(b)
                if self.voice.talking:
                    before, talk, quiet = (before + [b])[-4:], [], 0
                    if cut_in.feed(bands(b, RATE), self.voice.recent(), hum):
                        self.voice.hush.set()
                        talk, cut, cut_in.hits = before[:], True, []
                        while self.voice.talking:
                            talk.append(self.blocks.get())
                    continue
                if time.time() - self.voice.last_end < 0.4 and not cut:
                    before, talk, quiet = [], [], 0
                    continue
                loud = level > max(0.006, floor * 2.5)
                if not talk:
                    floor = 0.95 * floor + 0.05 * level      # follow the background noise
                    hum = 0.95 * hum + 0.05 * bands(b, RATE)
                    before = (before + [b])[-4:]
                    if loud:
                        talk, quiet = before[:], 0
                    continue
                talk.append(b)
                quiet = 0 if loud else quiet + 1
                if quiet >= 8 or len(talk) > 200:            # 0.8 s of quiet, or 20 s of talk
                    if len(talk) - quiet >= 6:
                        text = transcribe(self.model, np.concatenate(talk))
                        if text:
                            note("spoken", text)
                    talk, quiet, cut = [], 0, False


class TypeBox:
    """V in the game opens a one-line box, which also freezes the game. Enter sends."""
    def __init__(self):
        import terra_io as t, windows
        self.t, self.raise_window = t, windows.bring_to_front
        self.root = tk.Tk()
        self.root.withdraw()
        self.box, self.registered = None, False
        self.root.after(50, self.poll)

    def game(self):
        return self.t.find_terraria()

    def poll(self):
        """V is captured only while the game is in front and the box is closed."""
        hwnd = self.game()
        want = bool(hwnd) and self.t.is_foreground(hwnd) and self.box is None
        if want != self.registered:
            if want:
                self.registered = bool(user32.RegisterHotKey(None, 40, 0x4000, 0x56))
            else:
                user32.UnregisterHotKey(None, 40)
                self.registered = False
        msg = wintypes.MSG()
        if user32.PeekMessageW(ctypes.byref(msg), None, 0x0312, 0x0312, 1) and hwnd and self.box is None:
            self.open(hwnd)
        self.root.after(50, self.poll)

    def open(self, hwnd):
        x, y, w, h = self.t.client_rect(hwnd)
        b = self.box = tk.Toplevel(self.root)
        b.overrideredirect(True)
        b.attributes("-topmost", True)
        b.geometry(f"{w // 2}x64+{x + w // 4}+{y + int(h * .8)}")
        e = tk.Entry(b, font=("Segoe UI", 20), bg="#1b1f3b", fg="white", insertbackground="white")
        e.pack(fill="both", expand=True, padx=3, pady=3)
        e.bind("<Return>", lambda _: self.close(hwnd, e.get()))
        b.update()
        self.raise_window(user32.GetAncestor(b.winfo_id(), 2))
        e.focus_force()

    def close(self, hwnd, text):
        self.box.destroy()
        self.box = None
        if text.strip():
            note("typed", text.strip())
        self.raise_window(hwnd)
        with open(os.path.join(HERE, "commands.txt"), "a", encoding="utf-8") as f:
            f.write("resume\n")        # let the co-pilot take over again at once


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=30)
    ap.add_argument("--no-mic", action="store_true")
    a = ap.parse_args()
    for p in (HEARD, SAY):
        open(p, "w").close()
    import pythoncom, win32com.client, sounddevice, terra_io, windows      # one after the other: two threads loading them at once hung for ever (17 Dec)
    voice = Voice()
    voice.start()
    if not a.no_mic:
        Mic(voice, load_model()).start()
    box = TypeBox()
    print("ready", flush=True)
    box.root.after(int(a.minutes * 60000), box.root.destroy)
    box.root.mainloop()
    print("microphone off; finished", flush=True)


if __name__ == "__main__":
    main()
