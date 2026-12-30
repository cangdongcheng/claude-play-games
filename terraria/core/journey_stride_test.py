"""Offline checks. No game input."""
import unittest
import numpy as np
from pathlib import Path
from PIL import Image
from journey_stride import shift, wide_water, dirt_ahead, walk_action


class JourneyTest(unittest.TestCase):
    def test_direction(self):
        ground = np.random.default_rng(42).integers(0, 256, (220, 280), dtype=np.uint8)
        for dx in (-8, 0, 16):
            self.assertEqual(shift(ground, np.roll(ground, -dx, axis=1)), dx / 8)

    def test_dark_is_unknown(self):
        blank = np.zeros((220, 280))
        self.assertIsNone(shift(blank, blank))

    def test_minimap(self):
        strip = np.full((45, 105, 3), [132, 166, 255], dtype=np.uint8)
        self.assertFalse(wide_water(strip))
        strip[10:15, 30:] = [6, 43, 135]
        self.assertFalse(wide_water(strip))
        strip[10:15, 10:30] = [6, 43, 135]
        self.assertTrue(wide_water(strip))

    def test_west_band(self):
        strip = np.zeros((45, 105, 3), dtype=np.uint8)
        strip[8:15, :80] = [6, 43, 135]
        self.assertFalse(wide_water(strip, "west"))
        strip[8:15, :95] = [6, 43, 135]
        self.assertTrue(wide_water(strip, "west"))

    def test_west_run_floor_replay(self):
        # Five 5px floor strips from 19:14:37 through 19:15:44, Dec 30.
        strips = np.asarray(Image.open(Path(__file__).with_name("journey_floor_test.png")))
        for row, can_step in zip(np.split(strips, 5), [True, True, False, True, False]):
            view = np.zeros((86, 136, 3), dtype=np.uint8)
            view[81:] = row
            span = dirt_ahead(view, "west")
            self.assertEqual(span >= 8, can_step)
            self.assertEqual(span, dirt_ahead(view[:, ::-1], "east"))
            if span:
                self.assertEqual(walk_action(0, span), "edge")

    def test_walk_then_one_jump_then_stop(self):
        actions = [walk_action(t, 0) for t in (0, .5, 1, 2)]
        self.assertEqual(actions, ["walk", "jump", "walk", "blocked"])
        self.assertEqual(walk_action(.5, 0, 16), "edge")
        self.assertEqual(walk_action(0, 16), "walk")

    def test_missing_block_breaks_span(self):
        view = np.zeros((86, 136, 3), dtype=np.uint8)
        view[81:] = [110, 83, 63]
        view[81:, 48:56] = 0
        self.assertLess(dirt_ahead(view, "west"), 8)

    def test_walk_only_recovers_after_short_knockback(self):
        self.assertEqual(walk_action(.6, 0, walk_only=True), "walk")
        self.assertEqual(walk_action(2, 0, walk_only=True), "blocked")
        self.assertEqual(walk_action(.6, 4, walk_only=True), "edge")


from journey_stride import Footwork


class BodyTest(unittest.TestCase):
    def test_demo_stall(self):
        # 5.03s clip, terrain x displacement was zero at all 51 samples.
        body = Footwork()
        actions = []
        for i in range(51):
            actions.append(body.tick(i/10, 0, 0, 0, 0, hop=True))
            if actions[-1] == "blocked":
                break
        self.assertLess(len(actions), 35)
        self.assertLessEqual(actions.count("back"), 4)
        self.assertIn("lift", actions)
        self.assertEqual(actions[-1], "blocked")

    def test_shift_and_retry(self):
        body = Footwork()
        self.assertEqual(body.tick(1.2,0,0,0,0), "back")
        self.assertEqual(body.tick(1.4,-1,-5,0,0), "release")
        self.assertEqual(body.tick(1.6,-1,0,0,0), "lift")
        self.assertEqual(body.tick(1.8,-1,0,0,0), "jump")
        self.assertEqual(body.tick(2,0,5,0,0), "jump")
        self.assertEqual(body.tick(2.2,1,5,0,0), "walk")
        self.assertIsNone(body.retry)

    def test_edge_during_hop(self):
        self.assertEqual(Footwork().tick(.2,1,10,5,16,hop=True), "edge")
        self.assertEqual(Footwork().tick(1.2,0,0,0,3), "blocked")

    def test_braking(self):
        for target in (1,3,7,20,80):
            body = Footwork(target)
            x = v = 0.
            for i in range(150):
                action = body.tick(i/10,x,v,0,0,walk_only=True)
                v = min(10.6,v+2.5) if action=="walk" else max(0,v-4)
                x += v*.1
                if action=="target":
                    while v>0:
                        v=max(0,v-4)
                        x+=v*.1
                    break
            self.assertEqual(action,"target")
            self.assertLessEqual(abs(target-x),.65)
