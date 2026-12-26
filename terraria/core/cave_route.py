"""Route choices based on visible banks, passages and movement."""
REVERSE = {"east": "west", "west": "east"}


class CaveRoute:
    def __init__(self):
        self.scouted = False
        self.tried = set()
        self.flooded = False
        self.swim = None

    def update(self, events, dead):
        self.flooded = not dead and any(e["event"] == "water below" for e in events)
        if dead:
            self.swim = None

    def choose(self, x, y, way, floor, water, surface, wet, passage, slope):
        if wet:
            # Bouncing at a wall changes height without gaining ground.
            if self.swim:
                heading, start, climbing = self.swim
                gain = (x - start) * (1 if heading == "east" else -1)
                if climbing and gain < 1:
                    heading = REVERSE[heading]
                elif not climbing and gain < 1:
                    self.swim = heading, x, True
                    return "climb", heading
            else:
                heading = REVERSE[way]
            self.swim = heading, x, False
            return "escape", heading

        self.swim = None
        site = round(x / 8), round(y / 8)
        near = {p["way"] for p in water if abs(p["dx"]) <= 8}
        if surface and not self.flooded and way[0].upper() in near and site not in self.tried:
            self.tried.add(site)
            return "cross", way

        # Scout a visible downhill approach before sinking a shaft at spawn.
        if surface and not self.scouted and not near and not passage:
            self.scouted = True
            candidates = [s for s in (way, REVERSE[way]) if floor[s[0].upper()] >= 3
                          and slope.get(s[0].upper(), 0) < 0]
            if candidates:
                return "scout", min(candidates, key=lambda s: slope[s[0].upper()])

        if self.flooded and not passage:
            for side in (way, REVERSE[way]):
                key = site, side
                if side[0].upper() not in near and floor[side[0].upper()] >= 3 and key not in self.tried:
                    self.tried.add(key)
                    return "branch", side
        return None, way
