import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from snapcal import demo, report, point

class Calibration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=demo(cls.tmp.name)
        cls.original=json.loads(cls.path.read_text())
    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
    def mutated(self, fn):
        m=json.loads(json.dumps(self.original)); fn(m)
        path=Path(self.tmp.name)/"mutated.json"
        path.write_text(json.dumps(m))
        return report(path)
    def test_known_synthetic_model(self):
        r=report(self.path)
        self.assertEqual(r["status"],"REPORT_ONLY")
        self.assertEqual(len(r["accepted"]),50)
        self.assertLess(r["model_heldout"]["rms_mm"],.025)
        self.assertGreater(r["raw_heldout"]["rms_mm"],.12)
        self.assertFalse(r["candidate"]["deployable"])
        self.assertAlmostEqual(r["candidate"]["forward_linear"][0][0],1.0008,places=4)
        self.assertAlmostEqual(r["candidate"]["forward_linear"][1][0],-.0003,places=4)
        self.assertLess(abs(r["reversal_max_mm"]-.0288),.008)
    def test_unverified_reference(self):
        r=self.mutated(lambda m:m.update(metric_reference_verified=False))
        self.assertIsNone(r["candidate"])
        self.assertEqual(r["status"],"BLOCKED")
    def test_epoch_mismatch(self):
        r=self.mutated(lambda m:m["observations"][0].update(epoch="another-home"))
        self.assertEqual(r["status"],"BLOCKED")
    def test_reused_file(self):
        r=self.mutated(lambda m:m["observations"][1].update(image=m["observations"][0]["image"]))
        self.assertEqual(r["status"],"BLOCKED")
    def test_missing_frame(self):
        r=self.mutated(lambda m:m["observations"][0].update(image="missing.png"))
        self.assertEqual(r["status"],"BLOCKED")
    def test_overlapping_holdout(self):
        r=self.mutated(lambda m:m["observations"][0].update(split="check"))
        self.assertEqual(r["status"],"INVALID_HOLDOUT")
    def test_blank(self):
        with self.assertRaises(ValueError):
            point(Image.new("L",(100,100),200),[5,5,90,90])
    def test_multiple_markers(self):
        im=Image.new("L",(100,100),230)
        draw=ImageDraw.Draw(im);draw.ellipse((20,20,35,35),fill=20);draw.ellipse((60,60,75,75),fill=20)
        with self.assertRaises(ValueError):
            point(im,[5,5,90,90])
    def test_clipped(self):
        im=Image.new("L",(100,100),230)
        ImageDraw.Draw(im).ellipse((0,20,14,34),fill=20)
        with self.assertRaises(ValueError):
            point(im,[5,5,90,90])
if __name__=="__main__":
    unittest.main()
