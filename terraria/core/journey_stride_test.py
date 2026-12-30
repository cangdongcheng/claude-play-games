"""Offline checks. No game input."""
import unittest
import numpy as np
from journey_stride import shift, wide_water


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
