"""Tests for tools/make_painting_masks.py: the person-by-person painting reveal."""

import os
import sys
import unittest

import cv2
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import make_painting_masks as pm  # noqa: E402


class RevealTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.masks = [pm.render_mask(pm.MASK_POLYGONS[i]) for i in range(1, 5)]

    def test_masks_go_left_to_right_like_the_guide(self):
        xs = [np.average(np.arange(pm.WIDTH), weights=m.sum(axis=0)) for m in self.masks]
        self.assertEqual(xs, sorted(xs))

    def test_nobody_is_all_pale(self):
        w = pm.reveal_weight(self.masks, [0, 0, 0, 0], 0)
        self.assertEqual(float(w.max()), 0.0)

    def test_one_person_reveals_only_their_dancer(self):
        w = pm.reveal_weight(self.masks, [1, 0, 0, 0], 0)
        self.assertGreater(w[400, 200], 0.99)       # person 1's body
        self.assertLess(w[150, 900], 0.01)          # person 3
        self.assertLess(w[600, 700], 0.01)          # the fifth dancer, at the front

    def test_level_scales_the_reveal(self):
        w = pm.reveal_weight(self.masks, [0, 0, 0.5, 0], 0)
        self.assertAlmostEqual(float(w[150, 900]), 0.5, places=3)

    def test_victory_is_all_vivid(self):
        w = pm.reveal_weight(self.masks, [1, 1, 1, 1], 1)
        self.assertEqual(float(w.min()), 1.0)

    def test_all_inner_without_victory_keeps_the_front_dancer_pale(self):
        w = pm.reveal_weight(self.masks, [1, 1, 1, 1], 0)
        self.assertLess(w[600, 700], 0.01)

    def test_blend_endpoints(self):
        pale = np.full((2, 2, 3), 10, np.uint8)
        vivid = np.full((2, 2, 3), 200, np.uint8)
        self.assertEqual(pm.blend(pale, vivid, np.zeros((2, 2), np.float32)).max(), 10)
        self.assertEqual(pm.blend(pale, vivid, np.ones((2, 2), np.float32)).min(), 200)

    def test_committed_masks_match_the_polygons(self):
        for i, mask in enumerate(self.masks, start=1):
            path = os.path.join(ROOT, 'td', 'images', 'masks', 'mask_person%d.png' % i)
            png = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
            self.assertEqual(png.shape, (pm.HEIGHT, pm.WIDTH))
            self.assertLessEqual(int(np.abs(png.astype(int) - (mask * 255 + 0.5).astype(int)).max()), 1)

    def test_atlas_round_trip_keeps_the_masks(self):
        back = pm.unpack_atlas(pm.pack_atlas(self.masks))
        for mask, again in zip(self.masks, back):
            self.assertLess(float(np.abs(mask - again).max()), 0.05)

    def test_committed_atlas_is_1280x720_and_matches(self):
        png = cv2.imread(os.path.join(ROOT, 'td', 'images', 'masks', 'masks.png'), cv2.IMREAD_GRAYSCALE)
        self.assertEqual(png.shape, (pm.HEIGHT, pm.WIDTH))
        expected = (pm.pack_atlas(self.masks) * 255 + 0.5).astype(np.uint8)
        self.assertLessEqual(int(np.abs(png.astype(int) - expected.astype(int)).max()), 1)


if __name__ == '__main__':
    unittest.main()
