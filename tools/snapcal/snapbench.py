"""Offline A350 experiment. No transport or controller interface."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from snapcal import report


def grid(bounds, pitch, limit=10000):
    x0, y0, x1, y1 = bounds
    if not all(map(math.isfinite, (*bounds, pitch))) or pitch <= 0 or not (
            0 <= x0 < x1 <= 320 and 0 <= y0 < y1 <= 350):
        raise ValueError("invalid virtual bounds or spacing")
    nx, ny = [math.ceil(v / pitch) + 1 for v in (x1-x0, y1-y0)]
    if nx * ny > limit:
        raise ValueError("too many samples")
    xs = np.linspace(x0, x1, nx)
    for i, y in enumerate(np.linspace(y0, y1, ny)):
        for x in (xs[::-1] if i % 2 else xs):
            yield float(x), float(y)


def surface(x, y):
    return 8 + .025*x - .01*y + 3*math.exp(-((x-150)**2+(y-160)**2)/1800)


class VirtualA350:
    def __init__(self, seed=42):
        self.rng = np.random.default_rng(seed)
        self.epoch = 0
        self.power_cycle("10W")

    def power_cycle(self, head):
        self.head = head
        self.homed = False
        self.position = None
        self.epoch += 1

    def home(self):
        self.epoch += 1
        self.origin = self.rng.normal(0, .025, 2)
        self.homed = True
        self.position = None
        return self.epoch

    def move(self, xy, epoch):
        if not self.homed or epoch != self.epoch:
            raise ValueError("invalid home epoch")
        x, y = xy
        if not (0 <= x <= 320 and 0 <= y <= 350):
            raise ValueError("outside virtual bed")
        direction = np.zeros(2) if self.position is None else np.sign(np.subtract(xy, self.position))
        self.position = np.array(xy)
        self.actual = (np.array([[1.0008,.0002],[-.0003,1.0006]]) @ self.position
                       + self.origin + direction * [.018,.012] + self.rng.normal(0,.002,2))

    def check(self, epoch):
        if self.head != "10W" or epoch != self.epoch or self.position is None:
            raise ValueError("no valid simulated observation")

    def photo(self, target, epoch):
        self.check(epoch)
        cx, cy = 80 + (np.array(target)-self.actual)/.04
        y, x = np.indices((160,160))
        data = 225 - 200*np.clip(7.5-np.hypot(x-cx,y-cy),0,1)
        data += self.rng.normal(0,1.5,data.shape)
        return Image.fromarray(np.clip(data,0,255).astype('uint8'))

    def thickness(self, epoch):
        self.check(epoch)
        return float(surface(*self.actual) + self.rng.normal(0,.015))


class HeightMap:
    """Rectangular sample grid in a single declared fixture frame and home epoch."""
    def __init__(self, records, frame, epoch):
        if not frame or not epoch:
            raise ValueError("missing registration")
        self.frame, self.epoch = frame, epoch
        self.values = {}
        for r in records:
            if r["frame"] != frame or r["epoch"] != epoch:
                raise ValueError("mixed registration")
            x,y,z = r["x"],r["y"],r["z"]
            if not all(type(v) in (int,float) and math.isfinite(v) for v in (x,y)):
                raise ValueError("bad coordinate")
            if (x,y) in self.values:
                raise ValueError("duplicate location")
            if r["valid"] is not True or type(z) not in (int,float) or not math.isfinite(z):
                z = None
            self.values[x,y] = z
        self.xs, self.ys = [sorted(set(axis)) for axis in zip(*self.values)]
        if min(len(self.xs),len(self.ys)) < 2 or len(self.xs)*len(self.ys) != len(self.values):
            raise ValueError("incomplete grid, retain invalid samples explicitly")
        for axis in (self.xs,self.ys):
            if not np.allclose(np.diff(axis),axis[1]-axis[0],rtol=1e-7,atol=1e-9):
                raise ValueError("irregular spacing")

    def at(self, x, y, frame, epoch):
        if (frame,epoch) != (self.frame,self.epoch):
            raise ValueError("registration expired")
        def bracket(axis, v):
            if not axis[0] <= v <= axis[-1]:
                raise ValueError("extrapolation forbidden")
            i = max(1,int(np.searchsorted(axis,v)))
            a,b = axis[i-1:i+1]
            return a,b,(v-a)/(b-a)
        a,b,u = bracket(self.xs,x)
        c,d,v = bracket(self.ys,y)
        z = [self.values[p] for p in ((a,c),(b,c),(a,d),(b,d))]
        if None in z:
            raise ValueError("invalid cell")
        return (1-v)*((1-u)*z[0]+u*z[1])+v*((1-u)*z[2]+u*z[3])


def save(path, obj):
    path.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding="utf8")


def calibrate(machine, folder):
    epoch = machine.home()
    folder.mkdir()
    obs = []
    for i,(x,y) in enumerate(grid((40,50,280,290),60)):
        for sign,name in ((1,"positive"),(-1,"negative")):
            machine.move((x-2*sign,y-2*sign),epoch)
            machine.move((x,y),epoch)
            stem = f"{i}-{name}"
            machine.photo((x,y),epoch).save(folder/(stem+".jpg"), quality=92)
            withheld = x in (100,220) and y in (110,230) or (x,y)==(160,170)
            obs.append(dict(id=stem,image=stem+".jpg",roi=[32,32,96,96],
                            command_xy=[x,y],reference_xy=[x,y],epoch=epoch,
                            artifact_id="virtual-dots",direction=name,
                            split="check" if withheld else "fit"))
    manifest = dict(schema=1,artifact_id="virtual-dots",homing_epoch=epoch,
                    metric_reference_verified=True,synthetic=True,optical_center_px=[80,80],
                    pixel_to_mm=[[.04,0],[0,.04]],observations=obs)
    save(folder/"manifest.json",manifest)
    result = report(folder/"manifest.json")
    save(folder/"report.json",result)
    if result["status"] != "REPORT_ONLY" or not result["candidate"]["heldout_improved"]:
        raise ValueError("XY validation failed")
    return result


def run(out, seed=42, missing=False):
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    m = VirtualA350(seed)
    fits = [calibrate(m,out/f"home-{i}") for i in range(1,4)]
    origins = np.array([r["candidate"]["forward_translation_mm"] for r in fits])
    epoch, frame = m.epoch, "simulation-fixture"
    records = []
    for i,(x,y) in enumerate(grid((50,60,250,260),10)):
        m.move((x,y),epoch)
        ok = not (missing and i==220)
        records.append(dict(frame=frame,epoch=epoch,x=x,y=y,valid=ok,
                            z=m.thickness(epoch) if ok else None))
    save(out/"surface.json",dict(synthetic=True,units="mm",frame=frame,epoch=epoch,
                                 samples=records))
    height = HeightMap(records,frame,epoch)
    errors = []
    invalid = 0
    for x,y in grid((55,65,245,255),10):
        try:
            errors.append(height.at(x,y,frame,epoch)-surface(x,y))
        except ValueError:
            invalid += 1
    matrix = np.array(fits[-1]["candidate"]["forward_linear"])
    axes = np.linalg.norm(matrix,axis=0)
    angle = np.degrees(np.arccos(np.clip(np.prod(matrix,axis=1).sum()/axes.prod(),-1,1)))
    summary = dict(synthetic=True,deployable=False,status="BLOCKED" if invalid else "REPORT_ONLY",
                   seed=seed,frames=sum(len(r["accepted"]) for r in fits),
                   home_translation_span_mm=np.ptp(origins,axis=0).tolist(),
                   last_scale_error_ppm=((axes-1)*1e6).tolist(),last_squareness_error_deg=float(angle-90),
                   xy_raw_rms_mm=[r["raw_heldout"]["rms_mm"] for r in fits],
                   xy_model_rms_mm=[r["model_heldout"]["rms_mm"] for r in fits],
                   max_paired_reversal_mm=max(r["reversal_max_mm"] for r in fits),
                   z_samples=len(records),z_checks=len(errors),blocked_cells=invalid,
                   z_rms_mm=float(np.sqrt(np.mean(np.square(errors)))) if errors else None,z_max_mm=max(map(abs,errors),default=None))
    save(out/"summary.json",summary)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out")
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--missing",action="store_true")
    args=parser.parse_args()
    result=run(args.out,args.seed,args.missing)
    print(json.dumps(result,indent=2))
    raise SystemExit(2 if result["status"]=="BLOCKED" else 0)
