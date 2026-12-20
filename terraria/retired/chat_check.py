"""Check chat.py's speech recognition on Windows' own voices. No microphone, no game."""
import os, tempfile, time, wave
import numpy as np
import win32com.client as w
import chat

LINES = ["Whoa, what's that thing on the left?", "You are stuck in a hole, you goof. Fly up first.",
                     "I think the solar eclipse is happening, so don't die.", "Haha, that was so close, we almost died.",
                     "Maybe try the Zenith on that Eyezor."]


def speak(voice, text):
    path = os.path.join(tempfile.gettempdir(), "chat_check.wav")
    out = w.Dispatch("SAPI.SpFileStream")
    out.Format.Type = 18                      # 16 kHz, 16-bit, mono
    out.Open(path, 3)
    v = w.Dispatch("SAPI.SpVoice")
    v.Voice, v.AudioOutputStream = voice, out
    v.Speak(text, 16)
    out.Close()
    with wave.open(path) as f:
        a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(path)
    return a


t0 = time.time()
model = chat.load_model()
print(f"model ready in {time.time() - t0:.0f}s")
for voice in w.Dispatch("SAPI.SpVoice").GetVoices():
    for text in (LINES if "English" in voice.GetDescription() else []):
        a = speak(voice, text)
        noisy = a + np.random.default_rng(0).normal(0, .02, len(a)).astype(np.float32)
        t1 = time.time()
        got = chat.transcribe(model, a)
        print(f"{len(a) / 16000:.1f}s speech, {time.time() - t1:.1f}s to read | {text}\n    -> {got}\n    with noise -> {chat.transcribe(model, noisy)}")
rng = np.random.default_rng(1)
print("silence ->", repr(chat.transcribe(model, np.zeros(48000, np.float32))))
print("noise   ->", repr(chat.transcribe(model, rng.normal(0, .05, 48000).astype(np.float32))))
