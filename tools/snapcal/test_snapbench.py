import unittest
import tempfile
from pathlib import Path
from snapbench import VirtualA350, HeightMap, grid, run


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(x=x,y=y,z=2*x-y,frame="fixture",epoch=1,valid=True)
                     for x,y in grid((0,0,2,2),1)]

    def mapping(self):
        return HeightMap(self.rows,"fixture",1)

    def test_plan(self):
        self.assertEqual(list(grid((0,0,2,1),1)),
                         [(0,0),(1,0),(2,0),(2,1),(1,1),(0,1)])

    def test_plan_bounds(self):
        for bounds,pitch in [((0,0,321,10),1),((0,0,10,10),0),((0,0,10,10),.001)]:
            with self.assertRaises(ValueError):
                list(grid(bounds,pitch))

    def test_cold_swap(self):
        m=VirtualA350()
        e=m.home()
        m.move((30,30),e)
        self.assertTrue(isinstance(m.thickness(e),float))
        m.power_cycle("40W")
        with self.assertRaises(ValueError): m.move((30,30),e)
        new=m.home()
        with self.assertRaises(ValueError): m.move((30,30),e)
        m.move((30,30),new)
        with self.assertRaises(ValueError): m.thickness(new)

    def test_plane_and_boundary(self):
        h=self.mapping()
        for x,y in [(0,0),(.4,.9),(2,2),(1.2,1.1)]:
            self.assertAlmostEqual(h.at(x,y,"fixture",1),2*x-y)

    def test_wrong_frame_and_extrapolation(self):
        h=self.mapping()
        for p in [(1,1,"fixture",2),(1,1,"moved",1),(-.1,1,"fixture",1)]:
            with self.assertRaises(ValueError): h.at(*p)

    def test_mask(self):
        self.rows[0]["valid"]=False
        h=self.mapping()
        with self.assertRaises(ValueError): h.at(.5,.5,"fixture",1)
        self.assertEqual(h.at(1.5,1.5,"fixture",1),1.5)

    def test_bad_grid(self):
        self.rows.append(self.rows[0])
        with self.assertRaises(ValueError): self.mapping()
        self.rows.pop()
        self.rows.pop()
        with self.assertRaises(ValueError): self.mapping()

    def test_nonfinite(self):
        self.rows[0]["z"]=float("nan")
        with self.assertRaises(ValueError): self.mapping().at(.1,.1,"fixture",1)

    def test_full_run(self):
        with tempfile.TemporaryDirectory() as root:
            dest=Path(root)/"normal"
            r=run(dest)
            self.assertEqual(r["frames"],150)
            self.assertEqual(r["z_checks"],400)
            self.assertLess(r["z_rms_mm"],.03)
            self.assertLess(max(r["xy_model_rms_mm"]),.03)
            self.assertAlmostEqual(r["last_scale_error_ppm"][0],800,delta=50)
            self.assertFalse(r["deployable"])
            with self.assertRaises(FileExistsError): run(dest)

    def test_missing_depth(self):
        with tempfile.TemporaryDirectory() as root:
            r=run(Path(root)/"fault",seed=8,missing=True)
            self.assertEqual((r["status"],r["blocked_cells"]),("BLOCKED",4))
