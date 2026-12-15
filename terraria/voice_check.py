"""Offline check of listener.ps1 using Windows' own voices. No microphone, no game."""
import os, subprocess, sys, tempfile
import win32com.client as w

HERE = os.path.dirname(os.path.abspath(__file__))
COMMANDS = ["go up", "fly up", "go down", "go left", "go right", "heal", "heal now", "stop",
            "stop playing", "pause game", "resume", "keep going"]
CHATTER = ["I think that was really fun to watch", "what do you want for dinner tonight",
           "look at all those enemies down there", "maybe we should wait a bit"]


def hear(voice, text):
    """Speak text into a WAV file and return the command the listener reports, or ''."""
    path = os.path.join(tempfile.gettempdir(), "voice_check.wav")
    out = w.Dispatch("SAPI.SpFileStream")
    out.Format.Type = 22
    out.Open(path, 3)
    v = w.Dispatch("SAPI.SpVoice")
    v.Voice, v.AudioOutputStream = voice, out
    v.Speak(f'<silence msec="700"/>{text}<silence msec="900"/>', 8)
    out.Close()
    r = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        os.path.join(HERE, "listener.ps1"), "-Wav", path], capture_output=True, text=True)
    conf, _, heard = r.stdout.strip().partition("|")
    return heard if heard and float(conf) >= 0.60 else ""


wrong = 0
for voice in w.Dispatch("SAPI.SpVoice").GetVoices():
    if "English" not in voice.GetDescription():
        continue
    for text in COMMANDS + CHATTER:
        want, got = (text if text in COMMANDS else ""), hear(voice, text)
        wrong += got != want
        print("ok  " if got == want else "BAD ", f"{text!r} -> {got!r}")
print("all correct" if not wrong else f"{wrong} wrong")
sys.exit(bool(wrong))
