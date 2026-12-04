"""Tests for td/scripts/floor_tracker.py. Run:  python -m unittest discover tests"""

import json
import math
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'td', 'scripts'))
import floor_tracker as ft  # noqa: E402

W, H = 320, 180
MARKERS = [(-2.0, 1.0), (2.0, 1.0), (2.0, 3.0), (-2.0, 3.0)]


def project(x, y, z=0.0):
    """A fake camera on top of the screen, in floor tiles: 4 tiles high, 1.5 tiles behind the apex,
    tilted 40 deg down. Floor (x, y, z) -> normalised image (u, v), top-left origin."""
    cam = np.array([0.0, -1.5, 4.0])
    tilt = math.radians(40)
    f = 0.5 * W
    p = np.array([x, y, z]) - cam
    forward = np.array([0.0, math.cos(tilt), -math.sin(tilt)])
    down = np.array([0.0, -math.sin(tilt), -math.cos(tilt)])
    zc = p @ forward
    u = (f * p[0] / zc + W / 2) / W
    v = (f * (p @ down) / zc + H / 2) / H
    return u, v


def floor_image(seed=1):
    rng = np.random.default_rng(seed)
    base = np.array([0.55, 0.50, 0.45], np.float32)
    tex = rng.normal(0, 0.03, (H, W, 1)).astype(np.float32)
    rows = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    return np.clip(base + tex + 0.1 * rows, 0, 1)


def with_noise(img, seed):
    rng = np.random.default_rng(seed)
    return np.clip(img + rng.normal(0, 0.01, img.shape).astype(np.float32), 0, 1)


def draw_person(img, x, y, color=(0.15, 0.2, 0.6), height=2.8, half_width=0.25):
    """A standing person as a box: feet on floor point (x, y), head at `height` tiles."""
    u0, v_feet = project(x - half_width, y)
    u1, _ = project(x + half_width, y)
    _, v_head = project(x, y, height)
    c0, c1 = int(u0 * W), int(math.ceil(u1 * W))
    r0, r1 = int(v_head * H), int(v_feet * H)
    img[max(r0, 0):max(r1, 0), max(c0, 0):c1] = color
    return img


def config(rule='inner_ring'):
    cfg = ft.merge_config(ft.DEFAULT_CONFIG, {})
    cfg['calibration']['floor_points_m'] = [list(p) for p in MARKERS]
    cfg['calibration']['image_points'] = [list(project(*p)) for p in MARKERS]
    cfg['victory']['rule'] = rule
    return cfg


def geometry(cfg):
    image, floor = ft.calibration_points(cfg['calibration'])
    return ft.FloorGeometry(cfg['zones'], image, floor, W, H)


def detect(cfg, geom, background, frame):
    bg = cfg['background']
    mask = ft.change_mask(frame, background, bg, geom.lane_map > 0)
    return ft.detect_lanes(ft.foot_edges(mask, bg['edge_rows']), geom, bg), mask


class GeometryTests(unittest.TestCase):
    def test_homography_roundtrip(self):
        img = [project(*p) for p in MARKERS]
        Hm = ft.homography(img, MARKERS)
        self.assertIsNotNone(Hm)
        for x, y in [(0, 2), (-1.2, 0.8), (3.0, 2.0), (0.3, 3.7)]:
            (fx, fy), = ft.apply_homography(Hm, [project(x, y)])[0]
            self.assertAlmostEqual(fx, x, places=6)
            self.assertAlmostEqual(fy, y, places=6)

    def test_degenerate_calibration(self):
        self.assertIsNone(ft.homography([[0, 0], [0.5, 0.5], [1, 1], [0.2, 0.2]], MARKERS))
        self.assertIsNone(ft.homography([], []))
        self.assertFalse(ft.FloorGeometry(config()['zones'], [], MARKERS, W, H).ok)

    def test_lane_and_ring_maps(self):
        g = geometry(config())
        self.assertTrue(g.ok)

        def at(x, y):
            u, v = project(x, y)
            return int(g.lane_map[int(v * H), int(u * W)]), int(g.ring_map[int(v * H), int(u * W)])

        self.assertEqual(at(-0.9, 0.8), (1, 1))      # lane 1 is on the left as seen from the screen
        self.assertEqual(at(-0.5, 2.0), (2, 2))
        self.assertEqual(at(0.5, 3.0), (3, 3))
        self.assertEqual(at(0.9, 0.8), (4, 1))
        self.assertEqual(at(0.0, 4.5), (0, 0))       # beyond the outer ring
        self.assertEqual(at(-3.0, 0.5), (0, 0))      # outside the fan
        self.assertEqual(int(g.lane_map[0, W // 2]), 0)   # above the horizon / far wall

    def test_calibration_points_from_record_point_results(self):
        cal = {'image_points': [], 'floor_points_m': [list(p) for p in MARKERS],
               'recorded': {'1': [0.1, 0.9], '2': [0.9, 0.9], '3': [0.8, 0.5]}}
        self.assertEqual(ft.calibration_points(cal)[0], [])
        cal['recorded']['4'] = [0.2, 0.5]
        self.assertEqual(ft.calibration_points(cal)[0], [[0.1, 0.9], [0.9, 0.9], [0.8, 0.5], [0.2, 0.5]])


class DetectionTests(unittest.TestCase):
    def setUp(self):
        self.cfg = config()
        self.geom = geometry(self.cfg)
        self.bg = floor_image()

    def test_empty_floor_detects_nothing(self):
        found, mask = detect(self.cfg, self.geom, self.bg, with_noise(self.bg, 5))
        self.assertEqual(found, {})
        self.assertLess(mask[self.geom.lane_map > 0].mean(), 0.01)

    def test_global_light_change_detects_nothing(self):
        # the painting turning vivid red makes the whole floor redder and brighter
        frame = np.clip(self.bg * np.array([1.35, 1.1, 1.0], np.float32), 0, 1)
        found, _ = detect(self.cfg, self.geom, self.bg, with_noise(frame, 6))
        self.assertEqual(found, {})

    def test_one_person_per_lane(self):
        spots = {1: (-2.2, 1.4), 2: (-0.6, 2.0), 3: (0.4, 1.0), 4: (2.6, 2.3)}
        frame = self.bg.copy()
        for x, y in spots.values():
            draw_person(frame, x, y)
        found, _ = detect(self.cfg, self.geom, self.bg, with_noise(frame, 7))
        self.assertEqual(sorted(found), [1, 2, 3, 4])
        for lane, (x, y) in spots.items():
            ring, fx, fy = found[lane][:3]
            self.assertLess(math.hypot(fx - x, fy - y), 0.35, 'lane %d' % lane)
            expected_ring = 1 if math.hypot(x, y) < 1.3 else 2 if math.hypot(x, y) < 2.7 else 3
            self.assertEqual(ring, expected_ring, 'lane %d' % lane)

    def test_body_over_a_neighbouring_lane_is_not_a_person(self):
        # a tall person near the edge of lane 3: their body covers lane 4 pixels higher up the image
        frame = draw_person(self.bg.copy(), 0.75, 1.5, height=3.5, half_width=0.35)
        found, _ = detect(self.cfg, self.geom, self.bg, with_noise(frame, 8))
        self.assertEqual(list(found), [3])

    def test_person_on_a_lane_line_counts_once(self):
        x = 1.5 * math.tan(math.radians(30))           # exactly on the line between lanes 3 and 4
        frame = draw_person(self.bg.copy(), x + 0.05, 1.5)
        found, _ = detect(self.cfg, self.geom, self.bg, with_noise(frame, 10))
        self.assertEqual(len(found), 1)

    def test_nearest_person_in_a_lane_wins(self):
        frame = draw_person(self.bg.copy(), 0.4, 3.3)
        draw_person(frame, 0.4, 0.9)
        found, _ = detect(self.cfg, self.geom, self.bg, with_noise(frame, 9))
        self.assertEqual(found[3][0], 1)


class StateTests(unittest.TestCase):
    timing = {'enter_s': 0.3, 'leave_s': 1.0}

    def run_for(self, s, det, seconds, dt=1 / 30):
        for _ in range(int(round(seconds / dt))):
            s.update(det, dt, self.timing)

    def test_enter_and_leave_debounce(self):
        s = ft.LaneState(4)
        d = {2: (1, 0.5, 1.0, 100, 160)}
        self.run_for(s, d, 0.2)
        self.assertFalse(s.on[1])
        self.run_for(s, d, 0.2)
        self.assertTrue(s.on[1])
        self.run_for(s, {}, 0.5)                    # short drop-out: stays on
        self.assertTrue(s.on[1])
        self.run_for(s, {}, 0.6)
        self.assertFalse(s.on[1])

    def channels(self, rule, rings):
        cfg = config(rule)
        s = ft.LaneState(4)
        self.run_for(s, {i + 1: (r, 0.1, 1.0, 0, 0) for i, r in enumerate(rings)}, 0.5)
        return dict(ft.output_channels(s, cfg, 0.1, True, True))

    def test_volumes_and_victory_rules(self):
        out = self.channels('inner_ring', [1, 2, 3, 1])
        self.assertEqual([out['vol%d' % i] for i in range(1, 5)], [1.0, 0.6, 0.3, 1.0])
        self.assertEqual(out['count'], 4)
        self.assertEqual(out['victory'], 0.0)              # not everyone is in the inner ring
        self.assertEqual(self.channels('any_ring', [1, 2, 3, 1])['victory'], 1.0)
        self.assertEqual(self.channels('inner_ring', [1, 1, 1, 1])['victory'], 1.0)
        out = self.channels('any_ring', [1, 2, 3])          # only 3 lanes: LaneState(4) sees lanes 1-3
        self.assertEqual(out['victory'], 0.0)
        self.assertEqual((out['p4lane'], out['p4ring'], out['vol4']), (0.0, 0.0, 0.0))
        self.assertEqual((out['p2lane'], out['p2ring']), (2.0, 2.0))

    def test_channel_names_match_gaz_v4(self):
        names = [n for n, _ in self.channels('inner_ring', [1, 1, 1, 1]).items()]
        for n in ['vol1', 'vol2', 'vol3', 'vol4', 'victory', 'count', 'changed']:
            self.assertIn(n, names)
        for i in range(1, 5):
            for k in ('lane', 'ring', 'fx', 'fy'):
                self.assertIn('p%d%s' % (i, k), names)


class FakeChan(list):
    pass


class TouchDesignerRunTests(unittest.TestCase):
    """Runs the TouchDesigner side with fake TD globals: capture, record the 4 markers, then track."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        with open(os.path.join(self.tmp, ft.CONFIG_FILE), 'w') as f:
            json.dump({'calibration': {'image_points': [], 'floor_points_m': [list(p) for p in MARKERS]}}, f)
        self.scene = floor_image()
        self.clock = SimpleNamespace(seconds=0.0)
        self.seed = 100
        cam = SimpleNamespace(numpyArray=self.camera)
        ft.project = SimpleNamespace(folder=self.tmp)
        ft.absTime = self.clock
        ft.op = lambda name: cam if name == ft.CAMERA_TOP else None
        for name in ('_cfg', '_cfg_mtime', '_geom', '_geom_key', '_state', '_background',
                     '_last_frame', '_last_mask', '_last_time'):
            setattr(ft, name, None)
        ft._bg_checked = False

    def camera(self, delayed=True):
        self.seed += 1
        return np.dstack([with_noise(self.scene, self.seed)[::-1], np.ones((H, W), np.float32)])

    def cook(self, seconds):
        chans = {}
        script_op = SimpleNamespace(clear=chans.clear, numSamples=1,
                                    appendChan=lambda n: chans.setdefault(n, FakeChan([0.0])))
        for _ in range(int(seconds * 30)):
            self.clock.seconds += 1 / 30
            ft.onCook(script_op)
        return {k: v[0] for k, v in chans.items()}

    def test_full_session(self):
        out = self.cook(0.2)
        self.assertEqual((out['background'], out['calibrated'], out['count']), (0.0, 0.0, 0.0))

        ft.capture_background()
        self.assertTrue(os.path.exists(os.path.join(self.tmp, ft.BACKGROUND_FILE)))
        for n, (x, y) in enumerate(MARKERS, start=1):
            self.scene = draw_person(floor_image(), x, y)
            ft.record_point(n, x, y)
        with open(os.path.join(self.tmp, ft.CONFIG_FILE)) as f:
            cal = json.load(f)['calibration']
        self.assertEqual(len(cal['image_points']), 4)
        for (u, v), p in zip(cal['image_points'], MARKERS):
            pu, pv = project(*p)
            self.assertLess(abs(u - pu) * W + abs(v - pv) * H, 4.0)    # within a few pixels

        self.scene = floor_image()
        out = self.cook(0.5)
        self.assertEqual((out['background'], out['calibrated'], out['count']), (1.0, 1.0, 0.0))
        self.assertLess(out['changed'], 0.01)

        self.scene = floor_image()
        for x, y in [(-0.95, 0.8), (-0.35, 0.8), (0.35, 0.8), (0.95, 0.8)]:
            draw_person(self.scene, x, y)
        out = self.cook(1.0)
        self.assertEqual(out['count'], 4.0)
        self.assertEqual([out['p%dring' % i] for i in range(1, 5)], [1.0, 1.0, 1.0, 1.0])
        self.assertEqual(out['victory'], 1.0)
        self.assertEqual(out['vol1'], 1.0)

        self.scene = floor_image()
        out = self.cook(1.5)
        self.assertEqual((out['count'], out['victory'], out['vol1']), (0.0, 0.0, 0.0))

        dbg = ft.debug_image()
        self.assertEqual(dbg.shape, (H, W, 4))

    def test_background_survives_a_restart(self):
        self.cook(0.1)
        ft.capture_background()
        ft._background = None
        ft._bg_checked = False
        out = self.cook(0.1)
        self.assertEqual(out['background'], 1.0)


if __name__ == '__main__':
    unittest.main()
