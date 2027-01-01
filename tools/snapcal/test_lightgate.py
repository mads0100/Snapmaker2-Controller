import unittest
import numpy as np
from lightgate import compare, estimate


class Gates(unittest.TestCase):
    def test_stop(self):
        e = estimate(np.array([[[-1,1],[-2,2]]]),[15])
        self.assertEqual(e,dict(length=15,diameter=4))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            estimate(np.zeros((1,2,2)),[1])

    def test_orientation(self):
        t = dict(x=0,y=0,diameter=6,length=18,tir=.04)
        a = compare(42,t,np.pi/4,4)['ideal']
        self.assertLess(a['1']['estimated']['diameter'],5.9)
        self.assertLessEqual(a['12']['estimated']['diameter'],a['48']['estimated']['diameter'])
        self.assertLessEqual(a['48']['estimated']['tir'],.040001)
        self.assertEqual(a['1']['estimated']['length'],18)
