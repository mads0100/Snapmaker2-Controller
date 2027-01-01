import unittest
import numpy as np
from swaps import station_map, trials


class Station(unittest.TestCase):
    def test_angle_lever_arm(self):
        r = np.array([[np.exp(1j*.001)]])
        shift = (1-r)*(150-140j)  # Rotate about the station itself
        m = station_map(r,shift,0,0,(r,shift))
        self.assertAlmostEqual(m['single']['rms'][72],abs(r.item()-1)*np.hypot(280,310))
        self.assertAlmostEqual(max(m['four']['rms']),0)
        self.assertLess(m['single']['rms'][8],.001)

    def test_translation(self):
        m = station_map(np.ones((1,1)),1+2j,0,0,(1,1+2j))
        self.assertEqual(max(m['single']['rms']),0)

    def test_paired(self):
        for h in trials(42)['heads'].values():
            s = h['station']
            self.assertLess(np.ptp(s['stable']['single']['rms']),.003)
            self.assertGreater(s['drift']['single']['rms'][72],.15)
