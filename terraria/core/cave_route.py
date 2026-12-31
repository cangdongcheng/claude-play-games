"""Route choices based on visible banks, passages and movement."""
REVERSE = {"east": "west", "west": "east"}


class CaveRoute:
    def __init__(self):
        self.scouted = False
        self.tried = set()
        self.flooded = False
        self.drop = None
        self.ledge = None
        self.shallow = None
        self.swim = None
        self.blocked = False
        self.progress = None

    def interrupt(self, task, x, now, bubbles):
        """Stop ordinary digging on immersion. Give a blocked swimmer time to dig out."""
        if bubbles is None:
            self.progress = None
            return False
        if task.startswith("tunnel ") and "aim=up_" not in task:
            return bubbles <= 9
        if "swim=out" not in task:
            return False
        if "way=west" in task:
            x = -x
        if self.progress is None or x - self.progress[0] >= 1:
            self.progress = x, now
        self.blocked = now - self.progress[1] >= 2
        return self.blocked

    def update(self, events, dead):
        self.drop = next((e["way"] for e in events
                          if not dead and e["event"] == "unlit drop" and e["distance"] <= 1), None)
        self.flooded = not dead and any(e["event"] == "water below" for e in events)
        if dead:
            self.swim = self.ledge = self.shallow = None

    def choose(self, x, y, way, floor, water, surface, wet, passage, slope):
        self.progress = None
        blocked, self.blocked = self.blocked, False
        if wet:
            # Bouncing at a wall changes height without gaining ground.
            if self.swim:
                heading, start, climbing = self.swim
                gain = (x - start) * (1 if heading == "east" else -1)
                if climbing and gain < 1:
                    heading = REVERSE[heading]
                elif not climbing and (blocked or gain < 1):
                    self.swim = heading, x, True
                    return "climb", heading
            else:
                heading = REVERSE[way]
            self.swim = heading, x, False
            return "escape", heading

        self.swim = None
        # Do not mine the ledge that Explore just stopped on.
        if self.drop:
            self.ledge = x, y, self.drop
            return "branch", REVERSE[self.drop]
        if self.ledge and self.flooded:
            lx, ly, side = self.ledge
            if abs(x - lx) < 32 and abs(y - ly) < 24:
                return "bypass", REVERSE[side]
        # Skip a second shallow corridor that leads back over the first.
        if passage and y < 60:
            if self.shallow and passage != self.shallow:
                self.shallow = None
                return "deeper", way
            self.shallow = passage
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
