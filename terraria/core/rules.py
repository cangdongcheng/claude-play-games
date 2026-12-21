"""core/rules.py   My own lessons, brought to the moment of decision: at most 5 short questions for the act I am about to do.

Why (quiz of 21 Dec 2026): I dug straight down although my own notes say "digging down is not progress" and "caves are found from the
surface, not dug". The lessons sat in memory files; nothing put them in front of me when I chose. step.py prints these before each task.

    rules.py before ACTION [fact=v ...]    the questions for that act (facts: night=1 dark=1 water=1 rope=0 opening=1 enemies=2 ...)
    rules.py list                          every question with its act and its source
    rules.py selftest                      every source exists; each act gets 1-5 questions; facts move the right ones first

The questions are general (an act and a condition), each with its source: a memory file of mine (the player's words are in it) or a doc.
They ask; they do not forbid. Answering them is my job at the moment of the call."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
MEMORY = os.path.join(os.path.expanduser("~"), ".claude", "projects", "C--Users-CANG-DONGCHENG-project", "memory")

ACTS = {   # an action name (a unit, a task or a decision) -> the act it is
    "descend": "dig down", "dig": "dig down", "dig1": "dig down", "tunnel": "dig", "shelter": "hide",
    "go": "walk", "walk": "walk", "away": "walk",
    "place": "light", "torch": "light", "light_pulse": "light",
    "guard": "fight", "strike": "fight",
    "stop": "stop", "end": "stop", "quit": "stop",
    "name": "name", "identify": "name",
    "hide": "hide", "wait": "hide", "stay": "hide",
    "found": "after a miss", "retry": "after a miss",
    "closed": "judge", "judge": "judge", "dead_end": "judge",
    "menu": "menu", "start": "start", "world": "start",
}
# (act or "*", condition on facts or None, question, source)
RULES = [
    ("dig down", None, "Is there a natural opening in view or on the map instead? Caves are found from the surface, not dug.", "find-out-yourself.md"),
    ("dig down", None, "Does this move the task's measure? 'digging down is not progress' unless depth IS the task.", "dig-straight-down.md"),
    ("dig down", None, "Is the floor below in the picture, or do I have rope? No rope and no floor in sight = don't go down.", "find-out-yourself.md"),
    ("dig down", "dark", "Is it lit below? A torch every few tiles; past the light my body is refused and my eyes judge nothing.", "quiz-result-2026-12-21.md"),
    ("dig down", "night", "At night, exposed: digging down where I stand beats hiding (it covers AND moves the task).", "quiz-observations-2026-12-21.md"),
    ("dig down", "water", "Water below? I dug into a pool and drowned in my own shaft.", "docs/quiz_2026-12-21.md"),
    ("walk", None, "Did I look first? The walk is never longer than the lit floor in the last picture.", "quiz-result-2026-12-21.md"),
    ("walk", "night", "Night: sword out, a light tap while moving, toward a place with few enemies, and keep the goal.", "player-guarded-retreat.md"),
    ("walk", None, "Something in the way: jump over it at a run, or knock it down then jump; do not stop and stand.", "labels-2026-12-20.md"),
    ("walk", "dark", "Dark and nothing can be lit (water)? Jump and move out; tap Smart Select for a torch in hand.", "quiz-observations-2026-12-21.md"),
    ("walk", None, "Does it turn back? A turn breaks momentum: only with a reason.", "play-feedback-2026-12-20.md"),
    ("light", None, "Is it really dark here in the look? A torch where it is lit is noise and reads as a miss.", "play-feedback-2026-12-20.md"),
    ("light", "water", "In water a torch cannot be placed or burn: move out first.", "quiz-observations-2026-12-21.md"),
    ("light", None, "Is light the need, or information? A torch is one means (Shift tap, helmet, potion, flare, daylight).", "light-is-a-need.md"),
    ("fight", None, "Did I look at what it is? Threat by ability, not by fear; friendly townspeople are never fought.", "labels-2026-12-20b.md"),
    ("fight", None, "Which way do I face? The swing keeps its first side while use is held.", "sword-facing-locked.md"),
    ("stop", None, "Is the clock or the player ending this, or a rule I made up? (I stopped 22 min early on 'third death'.)", "quiz-result-2026-12-21.md"),
    ("stop", None, "Did the measure move this period? Not moving = change the way, not stop.", "check-when-no-outcome.md"),
    ("stop", None, "Never end asking whether to continue: decide and act.", "act-on-own-rules.md"),
    ("name", None, "Did I look at it enlarged, or read its name under the pointer? (I called a slime a zombie.)", "quiz-observations-2026-12-21.md"),
    ("name", None, "Name only after reading it (hover, the name over it), never from a shape guessed at.", "CLAUDE.md"),
    ("hide", None, "What does hiding move? Safety is a means; a ship isn't built to stay in the harbour.", "not-just-survive.md"),
    ("hide", None, "Can I dig down where I stand instead (cover and progress), or walk on guarded to a cave?", "quiz-observations-2026-12-21.md"),
    ("hide", "night", "Would I be here at all? Be in a cave or a shelter before dusk; leave a bad spawn at once.", "avoid-the-trap.md"),
    ("after a miss", None, "Did I read the refusal and name its lock? (preflight.py names it before the call.)", "quiz-result-2026-12-21.md"),
    ("after a miss", None, "Expected vs observed: list the causes, rule out by evidence, one splitting test.", "deduce-the-gap.md"),
    ("after a miss", None, "Was it my senses (dark, an old picture, my own pointer)? Dark gives wrong diagnoses.", "deduce-the-gap.md"),
    ("judge", None, "A wall, or the edge of my light? 'Closed' needs lit solid blocks in the picture: light it first.", "quiz-observations-2026-12-21.md"),
    ("judge", None, "Did I look at the brightened picture of the exact spot?", "info-gathering-control.md"),
    ("menu", None, "Did I read the menu call's output before believing I left? (my exit was never sent, 21 Dec)", "quiz-result-2026-12-21.md"),
    ("menu", "dark", "In the dark my body refuses the menu keys: `menu_click.py dark:WHY`.", "quiz-result-2026-12-21.md"),
    ("start", None, "Did I write the measure per minute, the means, and the stop (clock or player) before any key? (goals.take_in)", "quiz-result-2026-12-21.md"),
    ("start", None, "Time of day and the spawn: am I entering a night graveyard? Choosing the world is the first decision.", "quiz-result-2026-12-21.md"),
    ("start", None, "What I carry and what this place could give, combined for this task.", "have-and-could-have.md"),
    ("*", "dark", "Senses disagree or dark: pull out, light, look before acting.", "info-gathering-control.md"),
]
COND = {"night": lambda f: f.get("night"), "dark": lambda f: f.get("dark") or f.get("water"), "water": lambda f: f.get("water")}


def _truthy(v):
    if isinstance(v, str): return v.strip().lower() not in ("", "0", "false", "no", "none")
    return bool(v)


def questions(action, facts=None, most=5):
    """-> [(question, source)], at most `most`: the ones whose condition holds first, then the general ones, in table order."""
    f = {k: _truthy(v) for k, v in (facts or {}).items()}; act = ACTS.get(action, action)
    hit = [(q, s) for a, c, q, s in RULES if a == act and c and COND[c](f)]
    gen = [(q, s) for a, c, q, s in RULES if a == act and not c]
    anyact = [(q, s) for a, c, q, s in RULES if a == "*" and c and COND[c](f)]
    out = []
    for x in hit + gen[:max(1, most - len(hit) - len(anyact))] + anyact + gen:
        if x not in out: out.append(x)
    return out[:most]


def before(action, facts=None, say=print):
    Q = questions(action, facts)
    if not Q: return Q
    say(f"rules before {action} ({ACTS.get(action, action)}):")
    for q, s in Q: say(f"   ? {q}  [{s}]")
    return Q


def _exists(src):
    if src.startswith("docs/"): return os.path.exists(os.path.join(REPO, src))
    if src == "CLAUDE.md": return os.path.exists(os.path.join(REPO, "CLAUDE.md"))
    return os.path.exists(os.path.join(MEMORY, src))


def selftest():
    missing = sorted({s for *_, s in RULES if not _exists(s)}); assert not missing, f"sources not found: {missing}"
    for act in {a for a, *_ in RULES if a != "*"}:
        n = len(questions(act)); assert 1 <= n <= 5, (act, n)
    q = questions("descend", dict(dark=1, night=1)); assert len(q) <= 5 and q[0][0].startswith("Is it lit below"), q
    assert any("natural opening" in x for x, _ in questions("descend")), questions("descend")
    assert questions("go", dict(night=1))[0][1] == "player-guarded-retreat.md"
    assert any("water" in x.lower() or "cannot be placed" in x for x, _ in questions("place", dict(water=1)))
    assert any("made up" in x for x, _ in questions("stop"))
    assert any("enlarged" in x for x, _ in questions("name"))
    print(f"rules selftest: ALL OK ({len(RULES)} questions, {len({s for *_, s in RULES})} sources, all found)")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"): print(__doc__); return
    if argv[0] == "selftest": selftest(); return
    if argv[0] == "list":
        for a, c, q, s in RULES: print(f"{a:13s} {(c or ''):6s} {q}  [{s}]")
        return
    if argv[0] == "before" and len(argv) > 1:
        before(argv[1], dict(a.split("=", 1) for a in argv[2:] if "=" in a)); return
    print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
