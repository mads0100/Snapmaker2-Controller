import unittest
import numpy as np
from station_replay import Event, replay, examples


class Capture(unittest.TestCase):
    def test_faults(self):
        for name,events in examples():
            with self.subTest(name=name):
                r = replay(events,indexed=True)
                self.assertEqual(r['capture'],'COMPLETE' if name=='complete' else 'UNKNOWN')
                self.assertEqual(r['runout'],'UNKNOWN')
                self.assertFalse(r['compensation'])

    def test_static(self):
        trace = [Event(k,t) for t,k in enumerate(['arm','open','close','frame'])]
        self.assertEqual(replay(trace)['capture'],'COMPLETE')
        self.assertEqual(replay(trace,indexed=True)['capture'],'UNKNOWN')
        self.assertEqual(replay(trace,session='new')['capture'],'UNKNOWN')

    def test_aliasing(self):
        # Same 40 um TIR, different angular coverage. Even noiseless observations
        # can dramatically understate motion when sampling repeats one sector.
        for span,limit in [(.1,2.1),(2*np.pi,40.01)]:
            a=np.linspace(0,span,120,endpoint=False)
            xy=20*np.exp(1j*a)
            apparent=abs(xy[:,None]-xy).max()
            self.assertLess(apparent,limit)
            if span>6:
                self.assertAlmostEqual(apparent,40)
