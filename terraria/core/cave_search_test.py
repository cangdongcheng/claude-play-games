"""Surface start with a dark, level cave. Only the test fixture knows the crystal position."""
import json
import unittest
from pathlib import Path
import heart_test as h


def cave(depth, side, distance):
    w = h.R.surface_world(42, flat=True)
    x, y = -h.world.X0, -h.world.Y0 - depth
    left, right = (-3, 65) if side == 1 else (-65, 3)
    w.solid[x + left:x + right, y:y + 6] = False
    w.edge = w._top = None
    w.crystals = [dict(c=side * distance - 1, r=-depth, taken=False, near_water=False, seen=None, named=None)]
    w.sync_things()
    return w


class CaveSearch(unittest.TestCase):
    def test_dark_passage(self):
        plan = json.loads(Path("plans/heart.json").read_text(encoding="utf8"))
        for depth, side, distance in [(44, 1, 19), (78, -1, 27)]:
            with self.subTest(depth=depth):
                w = cave(depth, side, distance)
                self.assertFalse(h.R.things_seen(w))
                r = h.play(plan, 42, w, lambda b: "collected" if b.items["crystal"] else None,
                           calls=12, minutes=30, one_life=True)
                self.assertGreater(r["sightings"], 0)
                self.assertEqual(r["deaths"], 0)
                self.assertEqual(r["ended"], "collected")
                self.assertTrue(r["taken"])


if __name__ == "__main__":
    unittest.main()
