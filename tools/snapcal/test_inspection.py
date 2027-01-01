import unittest
import numpy as np
from inspection import inspect, measure


class Optical(unittest.TestCase):
    def test_geometry(self):
        for tool,tir in [('small',0),('large',80)]:
            r = inspect(42,tool,'clean',tir,False)
            self.assertLess(max(map(abs,r['error_um'].values())),12)
            self.assertEqual(len(r['centers']),12)

    def test_lighting(self):
        def miss(mode):
            e = inspect(42,'large',mode,40,False)['error_um']
            return np.hypot(e['x'],e['y'])
        self.assertLess(miss('corrected'),miss('haze'))

    def test_reject(self):
        for scene in ['blocked','chip']:
            r = inspect(42,'large',scene,40,False)
            self.assertIn('blocked',r)
            self.assertNotIn('estimated',r)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            inspect(1,'small','clean',-1)
        with self.assertRaises(ValueError):
            measure([])
