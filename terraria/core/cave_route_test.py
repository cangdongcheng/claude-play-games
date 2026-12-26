"""Offline tests for surface choices, water recovery and real loop crossings."""
import json
from pathlib import Path
import unittest

from cave_route import CaveRoute


class WaterTests(unittest.TestCase):
    def setUp(self):
        self.route = CaveRoute()

    def decide(self, x=0, y=0, wet=False, water=(), surface=True, passage=None):
        return self.route.choose(x, y, "east", {"E": 10, "W": 6},
                                 water, surface, wet, passage, {"E": 2, "W": -1})

    def test_scout_once(self):
        self.assertEqual(self.decide(), ("scout", "west"))
        self.assertIsNone(self.decide()[0])

    def test_short_wall_is_not_a_cave(self):
        action, way = self.route.choose(0, 0, "east", {"E": 4, "W": 15}, [], True,
                                        False, None, {"E": 3, "W": -2})
        self.assertEqual((action, way), ("scout", "west"))

    def test_passage_priority(self):
        self.assertIsNone(self.decide(passage="east")[0])

    def test_unlit_drop_and_flooded_retreat(self):
        self.route.update([{"event": "unlit drop", "distance": 1, "way": "east"}], False)
        self.assertEqual(self.decide(6, 151, surface=False), ("branch", "west"))
        self.route.update([{"event": "water below"}], False)
        self.assertEqual(self.decide(-19, 135, surface=False), ("bypass", "west"))
        self.assertEqual(self.decide(-60, 135, surface=False), ("branch", "east"))

    def test_drop_beyond_footing(self):
        self.route.update([{"event": "unlit drop", "distance": 2, "way": "west"}], False)
        self.assertIsNone(self.decide(surface=False)[0])

    def test_water_escape_has_priority_over_ledge(self):
        self.route.update([{"event": "unlit drop", "distance": 1, "way": "west"}], False)
        self.assertEqual(self.decide(wet=True), ("escape", "west"))

    def test_shallow_return_passage(self):
        self.assertIsNone(self.decide(y=16, passage="east")[0])
        self.assertIsNone(self.decide(y=28, passage="east")[0])
        self.assertEqual(self.decide(y=40, passage="west")[0], "deeper")
        self.assertIsNone(self.decide(y=52, passage="west")[0])
        self.assertIsNone(self.decide(y=64, passage="east")[0])

    def test_death_resets_route_history(self):
        self.decide(y=16, passage="east")
        self.route.update([{"event": "unlit drop", "distance": 1, "way": "west"}], True)
        self.assertIsNone(self.decide(y=28, passage="west")[0])

    def test_swim_then_climb(self):
        self.assertEqual(self.decide(wet=True), ("escape", "west"))
        self.assertEqual(self.decide(-4, 2, True), ("escape", "west"))
        self.assertEqual(self.decide(-4, -3, True), ("climb", "west"))

        self.assertEqual(self.decide(-4, -3, True), ("escape", "east"))

    def test_climb_after_swimming_into_wall(self):
        swim = "go way=west tiles=8 swim=out"
        self.decide(wet=True)
        self.assertFalse(self.route.interrupt(swim, 0, 0, 10))
        self.assertFalse(self.route.interrupt(swim, -3, 2, 9))
        self.assertFalse(self.route.interrupt(swim, -3, 3, 8))
        self.assertTrue(self.route.interrupt(swim, -1, 4, 8))
        self.assertEqual(self.decide(-1, wet=True), ("climb", "west"))

    def test_air_resets_stall(self):
        swim = "go way=west tiles=8 swim=out"
        self.route.interrupt(swim, 0, 0, 8)
        self.route.interrupt(swim, 0, 1, None)
        self.assertFalse(self.route.interrupt(swim, 0, 2, 10))

    def test_underwater_digging(self):
        dig = "tunnel way=east tiles=25"
        self.assertFalse(self.route.interrupt(dig, 0, 0, 10))
        self.assertTrue(self.route.interrupt(dig, 0, 3, 9))
        self.assertFalse(self.route.interrupt(dig + " aim=up_east", 0, 5, 7))

    def test_dry_branch(self):
        self.route.update([{"event": "water below"}], False)
        self.assertEqual(self.decide(water=[{"dx": 3, "way": "E"}], surface=False),
                         ("branch", "west"))

    def test_lakes(self):
        import heart_test as h
        plan = json.loads(Path("plans/heart.json").read_text(encoding="utf8"))
        for width in (15, 34, 50):
            with self.subTest(width=width):
                w = h.R.surface_world(42, flat=True)
                w.edge = None
                h.R.add_lake(w, 7, width, 4)
                r = h.play(plan, 42, w, lambda _: None, calls=1, one_life=True)
                self.assertEqual(r["deaths"], 0)
                self.assertFalse(w.in_water())
                self.assertGreater(w.breath_min, h.R.N["breath_s"] / 2)
                if width <= 34:
                    self.assertGreater(w.mx, 7 + width)
                else:
                    self.assertLess(w.mx, 7)


if __name__ == "__main__":
    unittest.main()
