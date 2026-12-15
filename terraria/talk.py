"""Say something, then show what is new from the player and from the game, waiting if nothing is yet.

Usage: talk.py "TEXT" SECONDS     (TEXT may be empty to only listen)
PLAYER lines come from heard.txt. GAME lines come from status.txt, written by the Claude that plays.
What was already shown is kept in seen.txt, so nothing said while Claude was busy gets skipped.
"""
import json, os, sys, time
import chat

SEEN = os.path.join(chat.HERE, "seen.txt")
FEEDS = {"PLAYER": chat.HEARD, "GAME": os.path.join(chat.HERE, "status.txt")}


def lines(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def main():
    text, seconds = " ".join(sys.argv[1].split()), float(sys.argv[2])
    if text:
        with open(chat.SAY, "a", encoding="utf-8") as f:
            f.write(text + "\n")
    try:
        with open(SEEN) as f:
            seen = json.load(f)
        assert isinstance(seen, dict)
    except (OSError, ValueError, AssertionError):
        seen = {}
    seen = {k: n if n <= len(lines(FEEDS[k])) else 0 for k in FEEDS for n in [seen.get(k, 0)]}
    end = time.time() + seconds
    while not any(len(lines(p)) > seen[k] for k, p in FEEDS.items()) and time.time() < end:
        time.sleep(0.2)
    now = {k: lines(p) for k, p in FEEDS.items()}
    fresh = [f"{k} {line}" for k in FEEDS for line in now[k][seen[k]:]]
    print("\n".join(fresh) or "(nothing new)")
    with open(SEEN, "w") as f:
        json.dump({k: len(v) for k, v in now.items()}, f)


if __name__ == "__main__":
    main()
