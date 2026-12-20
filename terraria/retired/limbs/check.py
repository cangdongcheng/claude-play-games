"""check.py [quick|full]   one check of everything that runs without the game, before each commit (system review, 19 Dec).

    1. every module of terraria/ and limbs/ that does nothing on import imports (the rest is syntax-checked)
    2. the brains on the reasoning bench (scenarios.py): Old, New, Revised, and the troubleshooting loop; the held-out situations
    3. the fighter on the fight bench (fightsim.py), the naive baseline beside it; its held-out creatures
    4. the whole chain on films, if the films drive is there (play_test.py's first half): order -> body -> Game(film) -> keys on paper
    5. full only: the brains driving the body in the tile practice world through game_obs.Seer (brain_body.py)
Every bench uses fixed seeds, so the same code gives the same numbers: a change that should not change behaviour must not move them.
quick: fewer runs (about 1 minute). full: the numbers quoted in the docs (several minutes).
"""
import ast, contextlib, glob, importlib, io, os, py_compile, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); UP = os.path.dirname(HERE); sys.path[:0] = [HERE, UP]
FULL = len(sys.argv) > 1 and sys.argv[1] == "full"


def imports():
    ok, bad, skipped = 0, [], 0
    for f in sorted(glob.glob(os.path.join(UP, "*.py")) + glob.glob(os.path.join(HERE, "*.py"))):
        name = os.path.relpath(f, UP)
        try: py_compile.compile(f, doraise=True)
        except Exception as e: bad.append(f"{name}: syntax {e}"); continue
        tree = ast.parse(open(f, encoding="utf-8").read())
        acts = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Try, ast.Expr, ast.If))
                or isinstance(n, ast.Expr) and not isinstance(n.value, ast.Constant) or isinstance(n, ast.If) and "__main__" not in ast.unparse(n.test)]
        top = "\n".join(ast.unparse(n) for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.If)))
        if acts or any(w in top for w in ("sys.argv", "client_rect(", "find_terraria(")) or os.path.basename(f) == "check.py": skipped += 1; continue
        try:
            with contextlib.redirect_stdout(io.StringIO()): importlib.import_module(os.path.splitext(os.path.basename(f))[0])
            ok += 1
        except SystemExit: ok += 1                                     # "the game is not open" and the like: it loaded
        except Exception as e: bad.append(f"{name}: {e!r}"[:140])
    print(f"imports: {ok} ok, {skipped} act on import (syntax only), {len(bad)} broken")
    for b in bad: print("   ", b)
    return not bad


def reasoning(N):
    import scenarios as S, reason, troubleshoot as T
    WHO = (("old", reason.Old), ("new", reason.New), ("rev", reason.Revised), ("loop", T.Loop))
    for label, make in (("situations", S.scenarios), ("held out", S.held_out)):
        names = [x["name"] for x in make(random.Random(0))]; line = []
        for who, R in WHO:
            rs = [S.run(make(random.Random(k))[i], R, k) for i in range(len(names)) for k in range(N)]
            n = len(rs); line.append(f"{who} {sum(r['died'] for r in rs) / n:4.1%} {sum(r['life_lost'] for r in rs) / n:5.1f} {sum(r['settled_right'] for r in rs) / n:4.0%}")
        print(f"reasoning, {label} (died, lost, true picture; {N} runs): " + " | ".join(line))


def fights(N):
    import fightsim as F, fighter
    for held in (False, True):
        _, res = F.bench({"naive": fighter.Naive, "fighter": fighter.Fighter}, N, held)
        line = []
        for who in ("naive", "fighter"):
            rs = [r for k, v in res.items() if k[3] == who for r in v]; n = len(rs)
            line.append(f"{who} died {sum(r['died'] for r in rs) / n:5.1%} lost {sum(r['lost'] for r in rs) / n:5.1f} done {sum(r['ok'] for r in rs) / n:4.0%} lava {sum(r['burned'] > 0 for r in rs) / n:4.1%}")
        print(f"fights, {'held-out creatures' if held else 'known creatures'} ({N} seeds): " + " | ".join(line))


def films():
    import game, play
    from play import order
    ok = True
    for film, at in (("08", 300), ("10", 1800)):
        path = f"E:/Claude Play Games/videos/little_claude_{film}.mkv"
        if not os.path.exists(path): print("films: not there, skipped"); return True
        with contextlib.redirect_stdout(io.StringIO()):
            g = game.Game(source=game.Film(path, at)); play.run(dict(n=order()["n"], goal="hearts", seconds=40, want=1, below=None), g, "film", lambda *a: None); g.close()
        last = {}
        for _, what, on in g.keys.log: last[what] = on
        up = not any(v for k, v in last.items() if k != "wheel"); ok &= up
        print(f"films: little_claude_{film} {'all keys up' if up else 'KEYS LEFT DOWN'}, {len(g.keys.log)} key changes on paper")
    return ok


if __name__ == "__main__":
    t0 = time.time(); good = imports()
    reasoning(40 if FULL else 8); fights(6 if FULL else 2); good &= films()
    if FULL:
        import subprocess
        print(subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "brain_body.py"), "4", "90"], capture_output=True, text=True).stdout.strip())
    print(f"{'OK' if good else 'BROKEN'} in {time.time() - t0:.0f} s")
