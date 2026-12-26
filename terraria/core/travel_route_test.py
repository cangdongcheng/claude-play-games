"""Offline acceptance tests. Check simulator coordinates independently of task reports."""
import unittest
from travel_test import land_run


def pond(r, w):
    r.add_lake(w, 20, 30, 10)


class TravelTest(unittest.TestCase):
    def check_route(self, build, way="east", distance=80):
        result, text, world = land_run(build, 0, f"travel way={way} tiles={distance} item=dirt")
        self.assertEqual(result, "done", text)
        self.assertGreaterEqual(world.mx * (1 if way == "east" else -1), distance - 1)
        self.assertEqual(world.life, 100)
        return world

    def test_flat(self):
        self.check_route(lambda r, w: None, distance=300)

    def test_long_route(self):
        from unittest.mock import patch
        import rehearse
        # The standard rehearsal map ends at +340.
        with patch.object(rehearse.world, "X1", 1100):
            self.check_route(lambda r, w: None, distance=1000)

    def test_water(self):
        self.assertLess(self.check_route(pond).carry["dirt"], 300)

    def test_west(self):
        self.check_route(lambda r, w: r.add_lake(w, -60, 45, 10), "west")

    def test_wall(self):
        self.check_route(lambda r, w: r.add_wall(w, 30, 9, 60))

    def test_pit(self):
        self.check_route(lambda r, w: r.add_pit(w, 20, 31, 25))

    def test_two_obstacles(self):
        def build(r, w):
            pond(r, w)
            r.add_lake(w, 90, 18, 10)
        self.check_route(build, distance=140)

    def test_no_permission_to_build(self):
        result, text, world = land_run(pond, 0, "travel way=east tiles=80")
        self.assertEqual(result, "no outcome", text)
        self.assertLess(world.mx, 20)
        self.assertEqual(world.carry["dirt"], 300)

    def test_invalid_direction(self):
        result, text, world = land_run(pond, 0, "travel way=up tiles=10")
        self.assertNotEqual(result, "done", text)
        self.assertEqual(world.mx, 0)


if __name__ == "__main__":
    unittest.main()
