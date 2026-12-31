"""Remember lit passages during a single expedition. No map or loot coordinates."""


class Survey:
    def __init__(self):
        self.seen = set()
        self.stale = 0

    def detour(self, x, y, floor, way, water):
        """Suggest another way out only after repeated looks at the same ground."""
        here = round(x / 8), round(y / 8)
        visible = {(round((x + sign*d) / 8), here[1])
                   for side, sign in (("E", 1), ("W", -1))
                   for d in range(1, floor[side] + 1)}
        visible.add(here)
        fresh = visible - self.seen
        self.seen.update(visible)
        self.stale = 0 if fresh else self.stale + 1
        if self.stale < 3:
            return None

        # Prefer the branch with more unvisited ground just beyond sight.
        # A visible pond blocks that direction until the character moves.
        def score(direction):
            side = direction[0].upper()
            if any(w["way"] == side and abs(w["dx"]) <= 8 for w in water):
                return -1
            sign = 1 if direction == "east" else -1
            return sum((here[0] + sign*i, here[1]) not in self.seen
                       for i in (1, 2, 3))
        other = "west" if way == "east" else "east"
        candidate = max((other, way), key=score)
        if score(candidate) <= 0:
            return None
        self.stale = 0
        return candidate
