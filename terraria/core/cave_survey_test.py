"""Offline checks of route choice from observed floor lengths."""
import unittest
from cave_survey import Survey


class SurveyTests(unittest.TestCase):
    def setUp(self):
        self.s = Survey()

    def look(self, east=0, water=()):
        return self.s.detour(0, 0, {"E": east, "W": 0}, "east", water)

    def test_stale_ground(self):
        self.assertEqual([self.look() for _ in range(5)], [None, None, None, "west", None])

    def test_new_light_resets_count(self):
        for _ in range(3):
            self.look()
        self.assertIsNone(self.look(12))
        self.assertIsNone(self.look(12))
        self.assertIsNone(self.look(12))
        self.assertEqual(self.look(12), "west")

    def test_water(self):
        for _ in range(3):
            self.look()
        self.assertEqual(self.look(water=[{"way": "W", "dx": -4}]), "east")

    def test_no_unseen_exit(self):
        for _ in range(5):
            self.assertIsNone(self.s.detour(0, 0, {"E": 30, "W": 30}, "east", []))
