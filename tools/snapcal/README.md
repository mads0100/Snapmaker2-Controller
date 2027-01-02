## Attended A350 walk-through

Extract the SnapCal-Windows artifact to a writable folder. With Python 3.12 and the Windows py launcher installed, double-click Start-SnapCal.cmd. First use creates a local .venv and downloads the requirements. Keep its terminal open. Alternatively install requirements.txt and run python dashboard.py --guide. The standalone animation HTML has no hardware interface.

1. Prepare the machine according to the manufacturer. Stock 10W, enclosure and safety systems functional, trusted LAN, no other controller. Enter the touchscreen IPv4 address. Create session is local only.
2. Confirm and read diagnostics. Approve on the touchscreen for each connection. Check reported status and note firmware versions. Resolve any blocks locally. No automatic network retries.
3. Use ordinary matte paper for the first stationary capture. Verify that the photo is current. Only then set up the H2C plate and capture a reference. No emission or burn pattern. Choose a distinctive feature near center and leave geometry unchanged.
4. Check the plate image and confirm a five-frame stationary pilot. Cancel stops subsequent requests. Keep the tab and terminal open until the session is released. After a failure inspect the touchscreen before reconnecting. An uncertain release locks that run.
5. Finish here or perform up to three optional manual rehome comparisons. Only proceed with safe fixture clearances. Use stock controls yourself to return to the reference XYZ and offsets before confirming each photo. The dashboard cannot home or verify that a home happened. Do not move the plate. Record changes in notes.

Each action saves the notes and evidence under SnapCal-results in your user home folder. Session.json (lowercase session.json) records attempts, timestamps, release status, image hashes, and reported positions. Original JPEGs are adjacent. Save & finish here preserves partial runs too. Reloading the browser restores the current session while the same server is running. Restarting the server retains old folders on disk but starts a new wizard. Share only after reviewing the files for LAN addresses and identifiers.

Translation estimates are integer pixels relative to the plate reference in returned image coordinates (right and down positive). The search radius is at most 32 pixels. Duplicate JPEGs, low contrast and ambiguous matches return UNKNOWN. Stationary RMS includes only usable repeat frames, including prior partial attempts in that session. These are exploratory measurements. No scale in microns, calibration updates, motion commands or laser control. Live camera compatibility remains unverified.

## Visual calibration dashboard

From tools/snapcal with Python 3.12 installed (Windows can use py -3 instead of python):

```sh
python -m pip install -r requirements.txt
python dashboard.py
```

The browser opens a temporary loopback address and runs a synthetic campaign. Use --no-browser to print the address without launching a tab. Ctrl+C stops the server. No machine connection or tool commands.

1. Keep the seed fixed. Compare raw XY error with residuals after fitting. Switch homing cycles and approach directions. Hover or tap for numerical values.
2. Compare the overhead height map with the rotating relief view. Visual exaggeration helps reveal small deviations. The surface uses simulated height measurements independent of XY camera captures.
3. Select the missing sample and rerun. Four adjacent cells should be blocked. Save JSON for offline analysis. Changing the seed exercises another noise realization.

These plots cannot establish real machine accuracy. GitHub Actions includes dashboard.png and relief.png in the snapcal-synthetic artifact on successful visual checks.

## Automated virtual A350 campaign

From this directory, after installing requirements, run the following commands. Each run creates a new evidence directory.

```sh
python -m unittest -v
python snapbench.py results
python snapbench.py missing-point --missing
```

The last command deliberately exits 2 with BLOCKED. A masked center sample invalidates four adjacent interpolation cells. Supply --seed 17 to vary simulated noise. The bench is an in-process geometric emulator with no network access. The separate Wi-Fi tests exercise HTTP on loopback. Neither requires the physical machine.

The workflow generates three independent homes, 25 positions and two opposing approaches per point per home. Each simulated 160×160 JPEG goes through the existing detector and affine fit. Five locations per home are withheld from fitting. Inspect home-1 through home-3 for images, replay manifests and reports. Re-run via `python snapcal.py analyze results/home-1/manifest.json --out replay.json`.

The simulated machine includes axis scale, skew, homing shifts, reversal offsets and noise. Power cycles invalidate coordinates. Simulated 40W heads cannot supply 10W measurements. Absolute geometry, pixel scale and point identities are known by construction. A real plate decoder, lens model, fixture re-registration and physical motion correction remain future work. Directional differences combine multiple effects and do not establish pure backlash.

The virtual surface is a tilted plane with a rounded bump. A serpentine plan covers a 200 mm square at 10 mm spacing. surface.json holds the 21×21 measurements with validity, fixture and home epoch. HeightMap.at uses bilinear interpolation within complete cells and rejects extrapolation and stale registration. Retain every planned node, including invalid samples. The map cannot infer an omitted whole boundary row without an external plan. Z predictions are tested at 400 cell centers against independent analytical truth. Thickness readings are simulated scalar values. No spot detection, hardware depth query or CNC/laser instructions are generated.

summary.json records synthetic results and never authorizes deployment. Reference seed 42 locally gave 0.020–0.022 mm XY model RMS across homes and 0.0188 mm Z interpolation RMS (0.0827 mm maximum). These are software checks only. Inspect maximum error and missing coverage as well as RMS. The original nine calibration tests and 17 HTTP tests remain in the suite, joined by ten emulator and surface tests.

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


## Wi-Fi first contact (implemented; mock-qualified only)

`snapwifi.py` is a separate, narrow legacy-HTTP client for the stock screen on port 8080. It has no motion, G-code, laser enable, autofocus/thickness or firmware-write interface. The original offline calibration engine remains network-free. The Wi-Fi source is based on the pinned [AuthRequestHandler](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/server/http/handlers/AuthRequestHandler.java), [BaseRequestHandler](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/server/http/handlers/BaseRequestHandler.java), [MainRequestHandler](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/server/http/handlers/MainRequestHandler.java) and [CameraRequestHandler](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/server/http/handlers/CameraRequestHandler.java). No screen code copied, installed or modified.

1. Install the 10W according to the manufacturer's powered-off/unplugged procedure; ensure enclosure and existing safety systems are functional. Connect the machine and PC to the same trusted private LAN. Find the IPv4 address on the touchscreen. Close Luban and any other remote client. Do not expose port 8080 to the internet; legacy HTTP is unencrypted.
2. First use the **diagnose** command. A session is requested once, the operator approves on the touchscreen, then client polls the documented ping pending (204)/approved (200) response. It reads reported status, module info and existing 10W camera calibration if available, saves an evidence JSON, and explicitly releases the session on normal completion. No calibration writes.
3. Inspect the reported head, homed and stationary state, camera connectivity, zero power, normal status, enclosure closed and no job. Firmware versions should also be recorded manually from the touchscreen if not present in diagnostics. For first photo use an ordinary matte target, **not** the Vision Encoder plate. Manually establish safe stationary machine state using manufacturer-approved controls and ensure engraving emission disabled. No other client or manual movement during capture.
4. Run the **capture** command with a NEW output directory. Approve the touchscreen session again, then type CAPTURE only after physically confirming conditions. There is one stationary POST /api/v1/camera_take_photo; the client checks two before and one after status samples, rejects reported position/offset changes, wrong head, unknown data, errors, open/missing enclosure and bad JPEG. The raw HTTP-returned JPEG bytes (not sensor RAW) and capture metadata are saved. This route does not request movement in the reviewed source, but must be qualified on the installed machine before relying on it. Status is screen-reported/could be cached; it cannot prove actual laser emission, stillness or image freshness. Operator checks and stock safety systems remain necessary. The output is not marked metrology-qualified or freshness-verified.
5. Only after successful matte-target stationary capture and source/installed behavior verification, consider intact Vision Encoder plate feature images with emission disabled. Do not activate stock burn-pattern calibration or autofocus/material-thickness routines with the plate installed.

Example from repository root (replace example address with the actual touchscreen IPv4):

```sh
cd tools/snapcal
python snapwifi.py 192.168.1.50 diagnose --out first-diagnostics
python snapwifi.py 192.168.1.50 capture --out first-camera
```

On Windows use `py -3` or the installed virtual-environment Python in place of `python`. Both directories are created only if new, so prior evidence is not overwritten. Expected files: `evidence.json` and, for successful capture, `capture.jpg`. The session token is held in memory, not intentionally logged/saved. Do not share the evidence publicly without reviewing local network/position/job metadata.

If a POST fails, returns invalid image, times out, is interrupted or status becomes inconsistent after capture, the client latches the operation as uncertain, makes no automatic retry or cleanup request and instructs local inspection. Clear any pending/active session through the touchscreen after confirming no operation remains; do not just rerun. The HTTP timeout is a socket inactivity timeout, not a hard server-side cancellation deadline. No redirects followed, no scanning or auto-discovery, no public IPs. A status read does not establish a safe motion state.

### Wi-Fi evidence and limitations

26 tests passed locally (9 offline calibration tests + 17 HTTP mock tests; loopback actual HTTP). Mock coverage: approval/denial, pending timeout, busy session, approved capture, CLI artifacts, invalid head/telemetry, changed position before/after, wrong image, timeout/no retry, redirect refusal, explicit LAN target, no motion endpoint and operator consent. Synthetic JPEG dimensions in mock do not describe the real 10W. The tests are protocol-behavior simulations derived from source, not a machine emulator with validated firmware. No request has been sent to the actual A350; no firmware or physical machine configuration changed. Installed endpoint availability, session behavior, image resolution, acquisition latency and calibration accuracy remain open. A separate later task will obtain bounded move-and-capture and depth measurements only after safe first contact and explicit approval.
