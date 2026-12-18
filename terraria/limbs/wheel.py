"""The mouse wheel picks the slot of my bar, one notch per decision; the game and the practice world both use this.

Until 18 Dec I turned one notch every 0.11 s and looked again: but a notch shows in the picture only after 0.15 s and more, so I
turned again, went past, and turned back. Live that was the "seizure" the player saw: 1 2 3 4 3, 8 7 8 7.
Now I count: the notches I need are sent one by one, and until the picture can show them (0.4 s) I trust my count, not my eyes.
A notch sent while an item swings is lost in the game; then the picture shows it after 0.4 s and I count again.
+1 = one notch up, the slot before (as the game does it)."""


class Wheel:
    WAIT = .4

    def __init__(self):
        self.guess = 0; self.todo = 0; self.until = -9

    def turn(self, seen, want, now):
        """seen: the slot in the picture (0 = do not know); want: the slot I want (0 = any). Returns +1, -1 or 0 for this decision."""
        if not want:
            self.todo = 0; return 0
        flying = now < self.until
        base = (self.guess - 1 + self.todo) % 10 + 1 if flying and self.guess else seen
        if base and base != want:
            steps = (base - want) % 10; self.todo = steps if steps <= 5 else steps - 10; self.guess = want
        elif base == want:
            self.todo = 0 if not flying else self.todo
            if not flying: self.guess = want
        elif not base and not flying:
            self.todo = 1; self.guess = 0
        if self.todo:
            d = 1 if self.todo > 0 else -1; self.todo -= d; self.until = now + self.WAIT; return d
        return 0
