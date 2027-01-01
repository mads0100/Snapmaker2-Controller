import unittest
import numpy as np
from swaps import fit, trials


class Registration(unittest.TestCase):
    def test_exact_inverse(self):
        x = np.array([1j, 2, -1j])
        r,t = fit(x,(1j*x+4-3j)[None,:])
        np.testing.assert_allclose((7+2j-t)/r,5-3j)

    def test_invalid(self):
        for x in ([1,2,3],[1,1j]):
            with self.assertRaises(ValueError):
                fit(np.array(x),np.array([x]))

    def test_repeatable(self):
        self.assertEqual(trials(3,10),trials(3,10))
        self.assertNotEqual(trials(3,10),trials(4,10))

    def test_independent_checks(self):
        d = trials(42)
        self.assertEqual(len(d['checks']),49)
        self.assertFalse(set(map(tuple,d['refs'])) & set(map(tuple,d['checks'])))
        for h in d['heads'].values():
            for k in ('3','4','8'):
                self.assertLess(h[k]['tool']['rms'],h[k]['bed']['rms'])
                self.assertLess(h[k]['tool']['p95'],h['raw']['p95'])
            self.assertLess(h['8']['tool']['rms'],h['4']['tool']['rms'])
