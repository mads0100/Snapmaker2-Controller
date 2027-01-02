import unittest
import numpy as np
from adaptive import simulate, interpolate, previews, design


class Adaptive(unittest.TestCase):
    def test_complete_paths(self):
        for kind,plans in previews(42,False).items():
            for plan in plans.values():
                x,y,z,fixed,adapt,d = np.array(plan['points']).T
                self.assertTrue(np.all(np.diff(d)>0))
                self.assertEqual(np.ptp(fixed),0)
                self.assertLess(plan['adaptive']['rms'],plan['fixed']['rms'])
                depth = 0 if kind=='glass' else .1
                self.assertAlmostEqual(np.max(abs(adapt-z+depth)),plan['adaptive']['peak'],places=6)
                if kind=='glass':
                    np.testing.assert_allclose(y*y+(z+40)**2,1600,atol=.00001)
            self.assertLess(plans['2']['adaptive']['rms'],plans['10']['adaptive']['rms'])

    def test_hole_never_bridged(self):
        for plans in previews(42,True).values():
            for plan in plans.values():
                self.assertGreater(plan['blocked'],0)
                self.assertNotIn('points',plan)

    def test_bounds_and_plane(self):
        axis=np.array([0.,1.])
        grid=np.array([[0.,1.],[2.,3.]])
        np.testing.assert_allclose(interpolate(grid,axis,axis,np.array([[.5,.25],[1,1]])),[1,3])
        for bad in (1.01,-.01,np.nan):
            with self.assertRaises(ValueError):
                interpolate(grid,axis,axis,np.array([[bad,.5]]))

    def test_reproducible(self):
        self.assertEqual(simulate('pcb',5,1),simulate('pcb',5,1))
        with self.assertRaises(ValueError):
            simulate('glass',0,1)
