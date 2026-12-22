"""core/groundline_test.py   The far ground line on the labelled pictures (knowledge/groundline_truth.json) and the chasm walk of 23 Dec.
No game, no film: saved pictures only. The floors are the marks measured on 23 Dec, less a little: a change that loses ground fails."""
import ctypes, sys
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
import groundline as G
OK = [True]


def check(good, what): OK[0] &= bool(good); print(("ok   " if good else "BAD  ") + what)


quiet = lambda *a: None
for split, floor in (("tune", .90), ("held", .85)):
    t, ev = G.score(split, quiet); L = t["look1080"]; p = L["ok"] / (L["ok"] + L["wrong"])
    check(p >= floor, f"{split}: live-size looks, height within 1 tile {p:.1%} of {L['ok'] + L['wrong']} columns said ({L.get('unknown', 0)} unknown)")
R = G.chasm(quiet); first = next((r for r in R if r[2]), None)
check(first and first[0].startswith("014200") and first[2][0] >= 35, f"the 31-tile chasm: the stop is known at {first and first[0]}, {first and round(first[2][0])} tiles before it")
check(all(r[1] >= 11.5 for r in R[3:27]), "24 s of forest before it: full run allowed on every frame, no stop")
W = G.Walk(); flat = lambda n: dict(E=[0] * n + ["dark"] * (9 - n), W=[], x=0.0, t=1.0)
check(W.read(flat(9), "east", 0.0, 0.0)["limit"] > 8 and G.Walk().read(flat(2), "east", 0.0, 0.0)["limit"] == G.CRAWL, "no far line: the near eyes set the speed; dark ahead: a crawl")
r = G.from_world(lambda c, y: y < 0 and not 20 <= c <= 24, lambda c, y: False, -1, 0, 0)
E = G.events(r, "east"); check(len(E) == 1 and E[0]["kind"] == "pit" and E[0]["d"] == 20, f"a simulated pit 5 wide at 20: {E and E[0]['say']}")
print("groundline_test:", "ALL OK" if OK[0] else "SOMETHING IS WRONG"); sys.exit(0 if OK[0] else 1)
