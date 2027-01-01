# SnapCal offline feasibility prototype (S0)

This is an independent, executable, **report-only** Python prototype for the SnapCNC software-first plan. It contains no USB, HTTP, Bluetooth, laser, serial or motion control. It does not call Snapmaker APIs, alter calibration settings or generate executable G-code.

## Run

Python 3.10+ recommended.

```sh
python -m venv .venv
# Activate virtual environment (Windows: .venv\\Scripts\\activate, Unix: source .venv/bin/activate)
python -m pip install -r requirements.txt
python -m unittest -v
python snapcal.py demo demo-data
python snapcal.py analyze demo-data/manifest.json --out demo-data/report.json
```

The demo generates 50 synthetic images, 25 distinct points, positive and negative approach observations, and known affine plus direction-dependent error. 40 frames at 20 distinct points are used for fitting; 10 frames at five distinct withheld points check prediction residual. The reported residual is not a measured machining result or a prediction of hardware accuracy.

## What it does / does not do

- Finds one isolated dark fiducial in a preselected crop by thresholding, connected components and weighted centroid. This is not a general Vision Encoder decoder or automatically calibrated lens model; the example uses a synthetic dot.
- Converts image displacement into an observed camera position using an externally established local pixel-to-mm matrix, optical center and surveyed physical fiducial coordinates. The input frames must be compatible with that model and already rectified as needed.
- Estimates an affine forward model from commanded to observed positions; reports withheld raw and model residuals, plus paired-direction differences. No inverse correction is written to the machine; candidate is explicitly nondeployable.
- Rejects ambiguous/clipped features, duplicate frame paths, missing images, inconsistent epochs/artifacts and overlapping spatial holdout. An unverified metric reference blocks model fitting; attempted coordinate values in accepted records are provisional in this case.
- No genuine frame freshness, cryptographic image identity, machine position confirmation, full uncertainty modeling, out-of-plane compensation, depth sensing, hardware interface or safety controls. Unique frame path/epoch are manifest checks, not physical validation.

## Recorded image input

A manifest follows schema 1; inspect the generated manifest for example. Required metadata: artifact_id, homing_epoch, optical_center_px, pixel_to_mm matrix, metric_reference_verified boolean. Each observation needs id, image (file relative to manifest), roi [x,y,width,height], command_xy [mm], reference_xy [surveyed physical mm], epoch, artifact_id, direction (positive, negative, other), and split (fit/check). The sign convention is reference = observed_camera_position + calibrated_pixel_displacement. The fixture coordinate definition, camera transform and actual machine-coordinate convention must be independently verified before using measurements.

Manually assembled recorded inputs can test the processing pipeline. They do not substitute for a real H2C plate feature model or independent calibration. Next step: inspect installed firmware/stock capture behavior and obtain non-emitting individual 10W frames and corresponding stationary positions in a controlled attended experiment. **Do not run any stock burn-pattern calibration with the H2C plate installed.** Do not turn a timeout into a motion retry.

See ../../docs/SNAPCNC-TOOL-OFFSET-CALIBRATION.md and ../../docs/SNAPCNC-STOCK-OPTICS-TOOL-TRANSFER.md on the planning branch for qualification requirements.

## Initial offline evidence

Nine unit tests passed locally. Deterministic synthetic demo: raw held-out RMS 0.20606 mm; fitted forward-model prediction residual RMS 0.01488 mm; maximum residual 0.01620 mm. The injected direction-dependent differences are deliberately not fully corrected by a shared affine model. No physical tests, camera compatibility, or improvement in actual motion have been demonstrated.
