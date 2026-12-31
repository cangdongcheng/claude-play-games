"""Run offline checks serially on one logical CPU. Windows, Python 3.11."""
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def pin():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    proc = ctypes.c_void_p(-1)
    mask, system = ctypes.c_size_t(), ctypes.c_size_t()
    def allowed():
        if not kernel.GetProcessAffinityMask(proc, ctypes.byref(mask), ctypes.byref(system)):
            raise ctypes.WinError(ctypes.get_last_error())
        return mask.value
    cpu = allowed().bit_length() - 1
    if not kernel.SetProcessAffinityMask(proc, ctypes.c_size_t(1 << cpu)) or allowed() != 1 << cpu:
        raise RuntimeError("Could not bind verification to one CPU")
    kernel.SetPriorityClass(proc, 0x4000)  # below normal
    for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    return cpu


def boss():
    os.environ["EYE_HITS"] = "1"
    import eye
    rows = [eye.one("dodge", seed=i, life=200, defence=10, potions=5,
                    bow="gold", arrow="flaming") for i in range(100)]
    wins = sum(r["won"] for r in rows)
    accuracy = sum(r["landed"] for r in rows) / len(rows)
    print(f"Eye model: {wins}/100 wins, mean accuracy {accuracy:.2%}, lag {eye.LAG}s")
    print("Lost seeds:", [i for i, r in enumerate(rows) if not r["won"]])
    return wins >= 90 and accuracy >= .6


def crystal():
    import heart_test as h
    plan = json.loads((HERE / "plans/heart.json").read_text(encoding="utf8"))
    marks = h.marks()
    passed = True
    for case in ("take", "whole"):
        with h.Q.grid():
            for seed in range(6 if case == "whole" else 3):
                r = h.RUN[case](seed, plan, marks[case])
                status = (f"deepest={r['deepest']} tiles, spotted={bool(r['seen'] or r['sightings'])}, "
                          f"collected={r['taken']}, deaths={r['causes']}" if case == "whole"
                          else f"used={r['ok']}")
                print(f"{case} seed {seed}: {status}, calls={r['steps']}, end={r['ended']}", flush=True)
                passed &= bool(r["ok"])
    return passed


def suite():
    checks = {
        "controls": ["loop_test.py", "stand"],
        "ocean regression": ["quiz_ocean_test.py"],
        "cave routes": ["cave_route_test.py"],
        "dark caves": ["cave_search_test.py"],
        "routes": ["travel_route_test.py"],
        "Eye model": ["verify_sim.py", "boss"],
        "Life Crystal": ["verify_sim.py", "crystal"],
        "travel regression": ["travel_test.py"],
    }
    failed = []
    for label, args in checks.items():
        print("Running", label, flush=True)
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, REHEARSE_DIR=tmp, TMPDIR=tmp, TEMP=tmp, TMP=tmp)
            p = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore::ResourceWarning", *args],
                               cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               encoding="utf8", errors="replace")
        skipped = any(line.lower().startswith("skip") for line in p.stdout.splitlines())
        if p.returncode or skipped:
            failed.append(label)
        print(p.stdout.strip() if p.returncode or skipped or args[0] == "verify_sim.py"
              else p.stdout.strip().splitlines()[-1], flush=True)
    print("Failed or incomplete:", failed or "none")
    return not failed


if __name__ == "__main__":
    print("Logical CPU", pin(), flush=True)
    sys.exit(0 if {"boss": boss, "crystal": crystal, "all": suite}[sys.argv[1] if len(sys.argv) > 1 else "all"]() else 1)
