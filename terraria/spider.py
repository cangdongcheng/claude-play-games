"""Down a deep shaft without a scratch:  spider.py TIMES [A|D] [seconds of each fall, 1.5]

Let go of the hook with a jump, fall, and throw the hook sideways into the near wall as a brake (A left, D right):
about 15 tiles each time. Falling hurts only from 25 tiles on, and the hook makes it start from zero again.
Straight down the hook does not help: my hip gets stuck on the ledge. A jump shorter than 0.2 s does not let go.
"""
import subprocess, sys
side = -68 if "D" not in sys.argv else 68; number = [w for w in sys.argv[1:] if w not in "AD"]
words = ["_0.2", number[1] if len(number) > 1 else "1.5", f"E{728 + side},440:.45"] * int(number[0])
words = [w if w[0] in "_E" else "." + w[2:] if w.startswith("0.") else w for w in words]
print(subprocess.run([sys.executable, "little.py", "brave", "8", *words], capture_output=True, text=True).stdout.strip()[-200:])
