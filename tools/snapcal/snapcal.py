"""Offline calibration proof of concept. No network, serial or motion interface."""
import argparse
import json

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import label, find_objects


def point(image, roi):
    """Locate a single isolated dark fiducial inside a preselected ROI."""
    gray = np.asarray(image.convert("L"), dtype=float)
    x, y, w, h = roi
    if min(x, y) < 0 or min(w, h) < 8 or x+w > gray.shape[1] or y+h > gray.shape[0]:
        raise ValueError("invalid ROI")
    crop = gray[y:y+h, x:x+w]
    lo, hi = np.percentile(crop, [1, 90])
    if hi-lo < 30:
        raise ValueError("insufficient contrast")
    labs, n = label(crop < (lo+hi)/2)
    candidates = []
    for i, sl in enumerate(find_objects(labs), 1):
        if sl is None:
            continue
        yy, xx = np.nonzero(labs[sl] == i)
        if len(xx) < 8:
            continue
        yy += sl[0].start
        xx += sl[1].start
        if (min(xx) == 0 or min(yy) == 0 or max(xx) == w-1 or max(yy) == h-1
                or len(xx) > .25*w*h):
            raise ValueError("clipped or oversized feature")
        weights = hi - crop[yy, xx]
        candidates.append([x+np.average(xx, weights=weights), y+np.average(yy, weights=weights)])
    if len(candidates) != 1:
        raise ValueError("ambiguous or missing fiducial")
    return np.asarray(candidates[0])


def vec(value, shape):
    a = np.asarray(value, dtype=float)
    if a.shape != shape or not np.isfinite(a).all():
        raise ValueError("invalid numeric data")
    return a


def report(manifest_path):
    path = Path(manifest_path)
    m = json.loads(path.read_text())
    if m.get("schema") != 1 or not m.get("artifact_id") or not m.get("homing_epoch"):
        raise ValueError("missing schema, artifact or homing epoch")
    scale = vec(m["pixel_to_mm"], (2, 2))
    center = vec(m["optical_center_px"], (2,))
    if abs(np.linalg.det(scale)) < 1e-12:
        raise ValueError("singular optical scale")
    records = []
    seen = set()
    paths = set()
    failed = []
    for obs in m["observations"]:
        try:
            ident = obs["id"]
            img = (path.parent / obs["image"]).resolve()
            if ident in seen or img in paths:
                raise ValueError("duplicate observation or reused frame path")
            seen.add(ident)
            paths.add(img)
            if obs.get("epoch") != m["homing_epoch"] or obs.get("artifact_id") != m["artifact_id"]:
                raise ValueError("epoch/artifact mismatch")
            cmd = vec(obs["command_xy"], (2,))
            ref = vec(obs["reference_xy"], (2,))
            if obs["split"] not in ("fit", "check"):
                raise ValueError("invalid split")
            if obs["direction"] not in ("positive", "negative", "other"):
                raise ValueError("invalid approach direction")
            with Image.open(img) as frame:
                hit = point(frame, obs["roi"])
            # For calibrated/rectified local view, ref = optical center position + pixel offset.
            measured = ref - scale @ (hit-center)
            records.append(dict(id=ident, command_xy=cmd.tolist(), observed_xy=measured.tolist(),
                                pixel=hit.tolist(), error_xy=(measured-cmd).tolist(),
                                split=obs["split"], direction=obs["direction"]))
        except (KeyError, ValueError, OSError, TypeError) as exc:
            failed.append(dict(id=obs.get("id"), reason=str(exc)))
    result = dict(schema=1, artifact_id=m["artifact_id"], homing_epoch=m["homing_epoch"],
                  synthetic=bool(m.get("synthetic")), metric_reference_verified=m.get("metric_reference_verified") is True,
                  report_only=True, accepted=records, rejected=failed, candidate=None)
    # Do not calculate a correction from uncertain scale or partial/ambiguous observations.
    if failed or not result["metric_reference_verified"]:
        result["status"] = "BLOCKED"
        return result
    fit = [r for r in records if r["split"] == "fit"]
    check = [r for r in records if r["split"] == "check"]
    if len(fit) < 6 or len(check) < 3:
        result["status"] = "INSUFFICIENT_DATA"
        return result
    # Heldout points must be spatially distinct, not just independently captured.
    fit_xy = np.array([r["command_xy"] for r in fit])
    check_xy = np.array([r["command_xy"] for r in check])
    if len(np.unique(check_xy, axis=0)) < 3 or any(np.any(np.all(np.isclose(fit_xy, p), axis=1)) for p in check_xy):
        result["status"] = "INVALID_HOLDOUT"
        return result
    a = np.column_stack([fit_xy, np.ones(len(fit))])
    target = np.array([r["observed_xy"] for r in fit])
    coeff, _, rank, _ = np.linalg.lstsq(a, target, rcond=None)
    linear = coeff[:2, :].T
    if rank != 3 or abs(np.linalg.det(linear)) < .1 or np.linalg.cond(linear) > 10:
        result["status"] = "INVALID_MODEL"
        return result
    withheld = np.column_stack([check_xy, np.ones(len(check))])
    observed = np.array([r["observed_xy"] for r in check])
    raw = np.linalg.norm(observed-check_xy, axis=1)
    residual = np.linalg.norm(observed-withheld@coeff, axis=1)
    def metrics(v):
        return {"rms_mm": float(np.sqrt(np.mean(v*v))), "max_mm": float(v.max())}
    # This evaluates prediction residual, not motion compensation.
    before, after = metrics(raw), metrics(residual)
    # Reversal differences on paired fit observations, if any.
    pairs = {}
    for rec in fit:
        pairs.setdefault(tuple(rec["command_xy"]), {}).setdefault(rec["direction"], []).append(rec["observed_xy"])
    reversal = []
    for by_dir in pairs.values():
        if "positive" in by_dir and "negative" in by_dir:
            reversal.append(float(np.linalg.norm(np.mean(by_dir["positive"], axis=0)-np.mean(by_dir["negative"], axis=0))))
    result.update(status="REPORT_ONLY", fit_count=len(fit), check_count=len(check),
                  raw_heldout=before, model_heldout=after,
                  reversal_pair_count=len(reversal), reversal_max_mm=max(reversal, default=None),
                  candidate={"forward_linear": linear.tolist(), "forward_translation_mm": coeff[2].tolist(),
                             "heldout_improved": after["rms_mm"] < before["rms_mm"],
                             "deployable": False})
    return result


def demo(directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20)
    size, factor = 160, 4
    optical_center = np.array([80., 80.])
    scale = .04
    positions = [(x,y) for x in (20, 80, 140, 200, 260) for y in (20, 80, 140, 200, 260)]
    holdout = {(80,80),(80,200),(200,80),(200,200),(140,140)}
    obs = []
    for i, (x,y) in enumerate(positions):
        for direction in ("positive","negative"):
            p = np.array([x,y], float)
            error = np.array([.0008*x+.0002*y+.04, -.0003*x+.0006*y-.025])
            error += np.array([.012, -.008]) * (1 if direction=="positive" else -1)
            pixel = optical_center-error/scale
            yy,xx = np.indices((size*factor,size*factor), dtype=float)
            dist = (xx/factor-pixel[0])**2+(yy/factor-pixel[1])**2
            image = np.where(dist <= 7**2, 25, 225).astype("uint8")
            image = Image.fromarray(image).resize((size,size), Image.Resampling.LANCZOS)
            noisy = np.clip(np.asarray(image,dtype=float)+rng.normal(0,1.4,(size,size)),0,255).astype("uint8")
            name = f"frame_{i}_{direction}.png"
            Image.fromarray(noisy).save(directory/name)
            obs.append(dict(id=f"{i}-{direction}", image=name, roi=[32,32,96,96],
                            command_xy=p.tolist(), reference_xy=p.tolist(), epoch="synthetic-home-1",
                            artifact_id="synthetic-grid", direction=direction,
                            split="check" if (x,y) in holdout else "fit"))
    m = dict(schema=1, artifact_id="synthetic-grid", homing_epoch="synthetic-home-1", synthetic=True,
             metric_reference_verified=True, pixel_to_mm=[[scale,0],[0,scale]],
             optical_center_px=optical_center.tolist(), observations=obs)
    path = directory/"manifest.json"
    path.write_text(json.dumps(m,indent=2))
    return path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="cmd",required=True)
    d = s.add_parser("demo"); d.add_argument("directory")
    a = s.add_parser("analyze"); a.add_argument("manifest"); a.add_argument("--out",required=True)
    args=p.parse_args()
    if args.cmd=="demo":
        print(demo(args.directory))
        return 0
    try:
        result=report(args.manifest)
    except (ValueError,KeyError,OSError,TypeError) as exc:
        result={"status":"BLOCKED","report_only":True,"reason":str(exc),"candidate":None}
    Path(args.out).write_text(json.dumps(result,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in result.items() if k not in ("accepted","rejected")},indent=2))
    return 0 if result["status"]=="REPORT_ONLY" else 2

if __name__=="__main__":
    raise SystemExit(main())
