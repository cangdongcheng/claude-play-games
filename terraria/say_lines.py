"""Speak several short lines, so a cut-in loses little, then listen. Usage: say_lines.py SECONDS LINE [LINE ...]"""
import subprocess, sys, os
import chat
with open(chat.SAY, "a", encoding="utf-8") as f:
    f.write("\n".join(" ".join(x.split()) for x in sys.argv[2:]) + "\n")
subprocess.run([sys.executable, os.path.join(chat.HERE, "talk.py"), "", sys.argv[1]])
