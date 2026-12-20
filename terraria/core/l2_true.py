"""core/l2_true.py   Level L2 (one slime against the sword) brought into TRUE game time (21 Dec 2026). Offline; reads films and json only.

Why: world_calib.json (my body) was refitted at 04:26 on 21 Dec from the player's true-speed film (game speed 0.94-0.96 by the game's
own counter), but the slime's timed numbers in foes_calib.json were read in FILM seconds on my own films of 20 Dec, whose game ran
slowed (my recorder and loop). A number read in film seconds at game speed s lasts s x as long in game seconds; tiles do not change.

The game's speed per sample comes from game_speed.json (my own sword's swing, 'guard' phase only, by run_table.measured_speed's rule:
readings inside the sample's seconds +-2 s, else the nearest within 60 s). game_speed.json rows are [clock, PERIOD, SPEED, strength,
phase]: the second column is the swing period (s), the third the speed.

    l2_true.py annotate     every timed number in foes_calib.json gets time_base (+ game_speed and the converted values beside the raw ones)
    l2_true.py write        scratch measurements (TRUE_JSON) -> foes_calib.json 'true_time_2026_12_21' (measured on player_10/12)
    l2_true.py sheet        contact sheet docs/l2_true_time_2026-12-21.png of the samples (film and second on each)
    l2_true.py show         the table raw -> true time with n and time base
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
CAL = os.path.join(HERE, "foes_calib.json"); GS = os.path.join(HERE, "game_speed.json")
TRUE_JSON = os.environ.get("L2_TRUE_JSON", "C:/Users/CANG_DONGCHENG/AppData/Local/Temp/claude/s/458659044268/scratchpad/l2/true_samples.json")
TB_TRUE = "game seconds (true-speed film)"
TB_UNK = "film seconds, game speed not measured"


def speed(film, a, b):
    """(speed, n, by) of my film `film` over film seconds a..b, or (None, 0, why)."""
    import run_table
    G = json.load(open(GS, encoding="utf8")); beg = G.get(film, {}).get("begin")
    if beg is None: return None, 0, f"{film} not in game_speed.json"
    return run_table.measured_speed(film, beg + a, beg + b)


# per-sample films and seconds of my own 20 Dec slime numbers (from each entry's 'how' text)
SAMPLES = {
    ("slime", "seconds_on_ground_between_hops"): [("claude_28", 1.8, 4.0), ("claude_38", 150.4, 152.5)],
    ("slime", "seconds_takeoff_to_takeoff"): [("claude_28", 0.7, 4.0), ("claude_38", 149.6, 152.5)],
    ("slime", "seconds_in_air_per_hop"): [("claude_28", 0.7, 1.8), ("claude_38", 149.6, 150.4)],
    ("my_sword_hurtful_wooden_sword", "seconds_per_swing"): [("claude_38", 147.0, 148.6)] * 3,
}


def annotate():
    C = json.load(open(CAL, encoding="utf8")); log = []
    for (a, b), smp in SAMPLES.items():
        d = C[a][b]; vals = d["values"]; sp = [speed(f, x, y) for f, x, y in smp]
        d["time_base"] = "film seconds at game speed " + ", ".join(f"{s:.2f} ({f} {x:g}-{y:g} s, n={n} {by})" for (s, n, by), (f, x, y) in zip(sp, smp))
        d["game_speed"] = [s for s, _, _ in sp]
        d["game_s_values"] = [round(v * s, 3) for v, (s, _, _) in zip(vals, sp)]
        g = sorted(d["game_s_values"]); d["game_s_median"] = round(g[len(g) // 2] if len(g) % 2 else (g[len(g) // 2 - 1] + g[len(g) // 2]) / 2, 3)
        d["game_s_min"], d["game_s_max"] = g[0], g[-1]
        log.append(f"{a}.{b}: raw {vals} film s -> {d['game_s_values']} game s")
    S = C["slime"]
    S["knockback_on_me_tiles"]["time_base"] = ("tiles (no time base); its window '0.6 s after the hit' and 'about 1.1 tiles at 0.4 s' are " + TB_UNK +
                                              " (films claude_14-45 pooled, the samples' films and seconds not listed)")
    S["invulnerability_after_hit_s"]["time_base"] = TB_UNK + " (all films except claude_20, day and night pooled; per-gap films not listed; claude_14-23 have no reading)"
    S["slime_knockback_by_my_sword"]["time_base"] = "tiles (no time base); player_10 is a true-speed film"
    S["slime_knockback_seconds"]["time_base"] = TB_TRUE + " (player_10, game speed 0.94-0.96 by the game's own counter: not divided out)"
    T = C["foes_track_2026_12_20"]
    for k in ("slime_hop_air_s", "slime_ground_s_before_hop"):
        T[k]["time_base"] = (TB_UNK + " per sample: tracker hops on claude_26-29 without their seconds; the films' sword readings span " +
                             ", ".join(f"{f} {lo}" for f, lo in _span(("claude_26", "claude_27", "claude_28", "claude_29"))))
    for k in ("slime_hop_length_tiles", "slime_hop_height_tiles"): T[k]["time_base"] = "tiles (no time base)"
    W = C["wiki_2026_12_20"]
    W["sword"]["time_base"] = "game seconds (documented: 20 ticks at 60 a second)"; W["invincibility_s"]["time_base"] = "game seconds (documented)"
    P = C["player_10_2026_12_21"]
    P["time_base"] = TB_TRUE + " for every second in this block (player_10: game speed 0.94-0.96, not divided out)"
    C["time_base_note"] = ("21 Dec: every timed number carries time_base. 'game seconds (true-speed film)': read on the player's films (game speed "
                           "0.94-0.96 by the game's own counter). 'film seconds at game speed s (film)': my films of 20 Dec, converted beside "
                           "the raw value as game_s = film_s x s, s from game_speed.json (my sword's swing, guard phase; rows [clock, period, "
                           "speed, strength, phase]). 'film seconds, game speed not measured': not used by foes.py.")
    json.dump(C, open(CAL, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    for l in log: print(l)


def _span(films):
    G = json.load(open(GS, encoding="utf8")); out = []
    for f in films:
        v = [r[2] for r in G.get(f, {}).get("kept", []) if r[4] == "guard"]
        out.append((f, f"{min(v):.2f}-{max(v):.2f}" if v else "none"))
    return out


def write():
    C = json.load(open(CAL, encoding="utf8")); S = json.load(open(TRUE_JSON, encoding="utf8"))
    C["true_time_2026_12_21"] = S
    json.dump(C, open(CAL, "w", encoding="utf8"), indent=1, ensure_ascii=False); print("foes_calib.json: true_time_2026_12_21 written")


if __name__ == "__main__":
    a = sys.argv[1:] or ["show"]
    {"annotate": annotate, "write": write}[a[0]]()
