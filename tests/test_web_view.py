"""Tests for td/scripts/web_view.py. Run:  python -m unittest discover tests"""

import os
import sys
import unittest
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'td', 'scripts'))
import floor_tracker as ft  # noqa: E402
import web_view as wv  # noqa: E402


def shape(mirror=False):
    cfg = ft.merge_config(ft.DEFAULT_CONFIG, {'web_view': {'mirror': mirror}})
    return wv.shape_from_config(cfg)


def nobody():
    return {i: dict(present=False, fx=0.0, fy=0.0, lane=0, ring=0) for i in range(1, 5)}


def pixel(img, x, y, s):
    """Colour at floor point (x, y) in the rendered image."""
    g = wv._build(s)
    px = g['ox'] + (-x if s['mirror'] else x) * g['scale']
    py = g['oy'] + y * g['scale']
    return img[int(py), int(px), :3]


class WebViewTests(unittest.TestCase):
    def test_shape_from_tracker_config(self):
        s = shape()
        self.assertEqual(s['radii'], (1.3, 2.7, 4.0))
        self.assertEqual((s['amin'], s['amax'], s['lanes'], s['mirror']), (-60.0, 60.0, 4, False))

    def test_people_from_channels(self):
        ch = {'p2lane': 2, 'p2ring': 1, 'p2fx': -0.5, 'p2fy': 1.0}
        people = wv.people_from_channels(lambda n: ch.get(n, 0.0))
        self.assertTrue(people[2]['present'])
        self.assertEqual((people[2]['lane'], people[2]['ring']), (2, 1))
        self.assertFalse(people[1]['present'])

    def test_render_lights_the_occupied_cell(self):
        s = shape()
        empty = wv.render(s, nobody(), False, 0.0)
        self.assertEqual(empty.shape, (wv.H, wv.W, 4))
        people = nobody()
        people[3] = dict(present=True, fx=0.3, fy=2.0, lane=3, ring=2)
        img = wv.render(s, people, False, 0.0)
        self.assertGreater(pixel(img, 0.6, 2.2, s).sum(), pixel(empty, 0.6, 2.2, s).sum() + 0.2)   # lane 3, ring 2
        self.assertAlmostEqual(float(np.abs(pixel(img, -0.6, 2.2, s) - pixel(empty, -0.6, 2.2, s)).sum()), 0.0)

    def test_lane_1_is_on_the_left_unless_mirrored(self):
        people = nobody()
        people[1] = dict(present=True, fx=-1.0, fy=1.5, lane=1, ring=2)
        for mirror, left in ((False, True), (True, False)):
            s = shape(mirror)
            img = wv.render(s, people, False, 0.0)
            g = wv._build(s)
            col = g['ox'] + (1.0 if mirror else -1.0) * g['scale']
            self.assertEqual(col < wv.W / 2, left)
            self.assertGreater(img[int(g['oy'] + 1.5 * g['scale']), int(col), 0], 0.9)   # the red dot

    def test_victory_turns_the_inner_ring_gold(self):
        s = shape()
        img = wv.render(s, nobody(), True, 0.0)
        r, g, b = pixel(img, 0.2, 0.8, s)
        self.assertGreater(r, b + 0.2)

    def test_on_cook_reads_the_tracker(self):
        ch = {'p4lane': 4, 'p4ring': 1, 'p4fx': 0.9, 'p4fy': 0.8, 'victory': 0.0}
        chop = {n: SimpleNamespace(eval=lambda v=v: v) for n, v in ch.items()}
        wv.op = lambda name: _Chop(chop)
        wv.mod = lambda name: SimpleNamespace(current_config=lambda: ft.merge_config(ft.DEFAULT_CONFIG, {}))
        wv.absTime = SimpleNamespace(seconds=1.0)
        out = {}
        wv.onCook(SimpleNamespace(copyNumpyArray=lambda a: out.__setitem__('img', a)))
        self.assertEqual(out['img'].shape, (wv.H, wv.W, 4))


class _Chop:
    def __init__(self, chans):
        self.chans = chans

    def __getitem__(self, name):
        return self.chans.get(name)


if __name__ == '__main__':
    unittest.main()
