import unittest
import numpy as np
from adaptive import previews, choose
from density_bench import seconds


class Density(unittest.TestCase):
    def test_plans(self):
        for plans in previews(42,False).values():
            base=plans['2']
            for name in ('auto','exact'):
                p=plans[name]
                self.assertEqual(len(set(map(tuple,p['visits']))),p['samples'])
                self.assertAlmostEqual(p['travel_mm'],np.linalg.norm(np.diff(p['visits'],axis=0),axis=1).sum())
                self.assertLess(seconds(p),seconds(base))
            for metric in ('rms','peak'):
                self.assertAlmostEqual(plans['exact']['adaptive'][metric],base['same_fit'][metric],places=12)
            with self.assertRaises(ValueError):
                seconds(base,speed=0)

    def test_curvature_response(self):
        x=np.arange(-50,51,2)
        y=np.arange(-30,31,2)
        xy=np.c_[x,x*0]
        grid=np.zeros((7,11))
        bent=grid+np.arange(7)[:,None]**2*3
        self.assertGreater(choose(x,y,bent,xy).sum(),choose(x,y,grid,xy).sum())
        grid[0,0]=np.nan
        with self.assertRaises(ValueError):
            choose(x,y,grid,xy)
