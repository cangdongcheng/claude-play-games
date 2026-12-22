"""A sheet line that answers a task's named ending (goalrec.OUTCOME, loop._end_task; 23 Dec 2026).

The ocean quiz rehearsed (22 Dec night): 11-18 of the 20 minutes went to my own rounds between steps, each answering a stop the walk
had NAMED the same way every time. Those answers are decisions made before the body moves: rule 11, lines on the sheet. Checked here
on the simulator with the real loop and holds:
  1. the sheet parses "ended [UNIT]: WORDS" lines; a line with no words is refused
  2. one long walk under plans/quiz_ocean_sheet.json reaches the ocean in at most 3 steps, the loop firing the lines itself
     (the same world took 17 steps with the pilot answering: plans/quiz_ocean.json)
  3. an answer that keeps meeting the same ending is not an answer: after loop.REFIRE firings in loop.REFIRE_S seconds the loop says
     "answer did not work" and goes to the holding state
Run: python chain_test.py"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ["REHEARSE_DIR"] = os.path.join(HERE, "runs", "rehearse_chain"); os.makedirs(os.environ["REHEARSE_DIR"], exist_ok=True)
import goalrec, loop, rehearse

bad = 0
def check(ok, what):
    global bad
    print(("ok   " if ok else "BAD  ") + what); bad += not ok

# 1. the grammar
S = goalrec.parse_sheet({"hold": "freeze", "lines": [{"when": "ended go: WATER far bank", "do": 'task go way=east tiles=40 cross="its far bank is in view"', "why": "cross it"},
                                                       {"when": "ended: blocked", "do": "hold", "why": "any task blocked: hold"}]})
l0, l1 = S["lines"]
check(l0["kind"] == "outcome" and l0["unit"] == "go" and l0["words"] == ["water", "far", "bank"] and l0["p"]["cross"] == "its far bank is in view",
      "'ended go: WATER far bank' is a line for a go's ending with those words; a value in quotes keeps its words")
check(l1["kind"] == "outcome" and l1["unit"] is None, "'ended: blocked' fits any task's ending")
try: goalrec.parse_sheet({"hold": "freeze", "lines": [{"when": "ended go:", "do": "hold", "why": "x"}]}); check(False, "a line with no words is refused")
except ValueError: check(True, "a line with no words is refused")

# 2. the journey in one loop
P = json.load(open(os.path.join(HERE, "plans", "quiz_ocean_sheet.json"), encoding="utf-8"))
R = rehearse.ocean_run(200, P, "day", 20.0)
check(R["reached"] and R["steps"] <= 3 and R["deaths"] == 0, f"seed 200 by day: the ocean in {R['steps']} step(s), {R['clock']} s on the clock, deaths {R['deaths']} (the pilot-driven plan: 17 steps)")

# 3. an answer that does not work ends in the holding state
P2 = json.loads(json.dumps(P))
for l in P2["sheet"]["lines"]:
    if l["when"] in ("ended go: blocked", "ended go: wall"):          # a wrong answer on purpose: walk into the trunk again
        l["do"] = 'task go way=east tiles=3000 dark="a wrong answer on purpose"'
ev = []
old = loop.Loop._emit
def spy(self, event, **k):
    r = old(self, event, **k); ev.append(dict(r)); return r
loop.Loop._emit = spy
try: R2 = rehearse.ocean_run(202, P2, "day", 6.0)
finally: loop.Loop._emit = old
said = [e for e in ev if e["event"] == "answer did not work"]
fired = [e for e in ev if e["event"] == "sheet line" and str(e.get("unit", "")).startswith("ended go: ")]
check(bool(said) and any(e["event"] == "holding" for e in ev), f"a trunk answered by walking into it again: 'answer did not work' said ({len(said)}x after {len(fired)} firings), the holding state taken")
check(not R2["reached"], "and the run does not pretend to have arrived")
print("chain_test: " + ("ALL OK" if not bad else f"{bad} FAILED")); sys.exit(1 if bad else 0)
