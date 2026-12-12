"""Tests for the control panel expressions in td/scripts/setup_show.py.

They evaluate the exact expression strings that TouchDesigner runs, with fake
parent() parameters and fake CHOPs.
"""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'td', 'scripts'))

import setup_show as ss  # noqa: E402


class Par:
    def __init__(self, value, menu=None):
        self.value, self.menu = value, menu

    def eval(self):
        return self.value

    @property
    def menuIndex(self):
        return self.menu.index(self.value)


class Chop(dict):
    def __getitem__(self, name):
        return Par(dict.__getitem__(self, name))


class Panel:
    """Fake `control` with the defaults of setup_show, every person on the camera."""

    def __init__(self, camera):
        names = [k for k, _ in ss.POSITIONS]
        self.par = type('P', (), {})()
        self.par.Camera = Par(Chop(camera))
        for n in range(1, 5):
            setattr(self.par, 'Source%d' % n, Par('camera', [k for k, _ in ss.SOURCES]))
            setattr(self.par, 'Position%d' % n, Par('away', names))
        self.par.Victory = Par('auto', [k for k, _ in ss.VICTORY_MODES])
        self.par.Levelouter = Par(ss.LEVEL_OUTER)
        self.par.Levelmiddle = Par(ss.LEVEL_MIDDLE)
        self.par.Levelinner = Par(ss.LEVEL_INNER)
        self.par.Innerthreshold = Par(ss.INNER_THRESHOLD)

    def manual(self, n, position):
        getattr(self.par, 'Source%d' % n).value = 'manual'
        getattr(self.par, 'Position%d' % n).value = position

    def levels(self):
        env = {'parent': lambda: self}
        return [eval(ss.level_expr(i), env) for i in range(4)]

    def victory(self):
        levels = Chop({'s%d' % i: v for i, v in enumerate(self.levels())})
        return eval(ss.VICTORY_EXPR, {'parent': lambda: self, 'op': lambda name: levels})


CAMERA = {'s0': 0.3, 's1': 0.0, 's2': 0.9, 's3': 1.0}


class ControlPanelTest(unittest.TestCase):

    def test_camera_mode_passes_the_camera_through(self):
        self.assertEqual(Panel(CAMERA).levels(), [0.3, 0.0, 0.9, 1.0])

    def test_manual_positions_use_the_ring_levels(self):
        panel = Panel(CAMERA)
        for n, pos in zip(range(1, 5), ['away', 'outer', 'middle', 'inner']):
            panel.manual(n, pos)
        self.assertEqual(panel.levels(), [0.0, ss.LEVEL_OUTER, ss.LEVEL_MIDDLE, ss.LEVEL_INNER])

    def test_manual_ignores_the_camera(self):
        panel = Panel(CAMERA)
        panel.manual(4, 'away')
        self.assertEqual(panel.levels()[3], 0.0)
        self.assertEqual(panel.levels()[:3], [0.3, 0.0, 0.9])

    def test_victory_auto_needs_all_four_inner(self):
        panel = Panel(CAMERA)
        self.assertEqual(panel.victory(), 0)
        panel.manual(1, 'inner')
        panel.manual(2, 'inner')
        self.assertEqual(panel.victory(), 1)          # lanes 3, 4 from the camera: 0.9, 1.0
        panel.manual(3, 'middle')
        self.assertEqual(panel.victory(), 0)

    def test_victory_force_on_and_off(self):
        panel = Panel(CAMERA)
        panel.par.Victory.value = 'on'
        self.assertEqual(panel.victory(), 1)
        for n in range(1, 5):
            panel.manual(n, 'inner')
        panel.par.Victory.value = 'off'
        self.assertEqual(panel.victory(), 0)

    def test_pulse_callbacks_compile(self):
        compile(ss.PULSE_CALLBACKS, 'buttons', 'exec')


if __name__ == '__main__':
    unittest.main()
