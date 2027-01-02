# SnapCal visual bench • A350

## Preview away from the machine

[Verified run 7](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53103060327) passed the Python suite and Chrome walkthrough. Download [snapcal-synthetic](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53103060327/artifacts/18387540501) while retained. Open dashboard.png and relief.png. The screenshots are static. For later builds use the corresponding Actions run.

## First Windows session

Install Git and Python 3.12. In PowerShell from a parent folder:

```powershell
git clone --depth 1 --branch snapcal-offline-prototype https://github.com/mads0100/Snapmaker2-Controller.git SnapCal
cd SnapCal/tools/snapcal
py -3 -m pip install -r requirements.txt
py -3 dashboard.py
```

For an existing checkout on that branch, start in tools/snapcal and run the last two commands. Keep PowerShell open. If the browser does not appear, open the printed loopback URL on that computer. Ctrl+C stops the server. No Wi-Fi pairing or machine power is needed.

## Reproduce the baseline

1. Use seed 42 and Complete grid. Run emulator. Expect 150 virtual images, 441 height samples and 400 checked cells. Save the JSON before switching scenarios.
2. Compare Before fit and After fit for each home. Rings identify checks excluded from fitting. Hover or tap for signed errors. Lines magnify displacement 100× and colors rescale per view. Compare values in µm. The fit predicts observations and does not correct the machine.

| Home | Raw RMS (µm) | Prediction RMS (µm) |
| --- | ---: | ---: |
| 1 | 181.5 | 22.2 |
| 2 | 172.7 | 19.9 |
| 3 | 223.4 | 22.2 |

3. Compare positive and negative approaches at the same coordinate. The largest paired separation across this run was 50.7 µm. Fitted translations varied by 71.7 µm in X and 53.6 µm in Y across homes. Each home has its own fit. These numbers cannot demonstrate that a prior fit survives a restart.
4. Switch Top view to 3D relief and rotate. The model combines a slope and a rounded bump centered at (150, 160) mm. Z is exaggerated 10×. The synthetic interpolation checks gave 0.0188 mm RMS and 0.0827 mm maximum absolute error. Heights are generated independently of camera images.
5. Keep seed 42, select Missing center sample and rerun. Expect four blocked cells. A gap means unknown height. Save separately. Restore Complete grid and verify zero blocked cells.

Reference values are rounded simulation outputs from the prototype at 35972d6, never hardware acceptance limits.

## First hardware evidence, separate from the dashboard

- Record firmware, head identity, plate orientation and a stationary reference photo. Follow the capture prerequisites in the [README](README.md). Keep the laser disabled. Never run a burn pattern on the H2C plate.
- Collect repeated stationary frames before testing any rehome. Preserve originals and metadata. Verify actual plate features and spacing independently before assigning millimeters.
- Later compare the same fixed references across homes and power cycles. Evaluate the old transform on new observations before refitting. A tool swap needs independent tool registration and a Z reference.
- Keep real captures separate from synthetic JSON. This dashboard has no live control, real depth recovery or toolpath output.

## Next offline experiments

1. A/B comparison with fixed color scales and per-point deltas across sessions.
2. Replay saved frames with blur, glare and missing-feature checks.
3. Validate real head offsets, stale registration detection and independent Z referencing.

## Tool change experiment

Run seed 42. Scroll to Tool change. Select 40W or CNC and compare No correction, Bed only and Tool measured. Try 3 corners, 4 corners or 4 corners plus 4 edge midpoints. The 200 mm square is centered at (150,160) mm. The plot shows trial one. Download JSON for both heads and all layouts under swaps. Each result includes first-trial XY vectors in mm and aggregate statistics.

| Head | Uncorrected RMS | Bed only (4) | Tool (4) | Tool (8) | Tool (8) P95 | Tool (8) worst |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 40W | 151.7 | 139.0 | 24.5 | 18.1 | 28.2 | 64.5 |
| CNC | 216.8 | 208.2 | 13.7 | 10.9 | 15.4 | 37.3 |

All table values in µm. RMS pools radial XY errors across 1,000 swaps × 49 checks per head. P95 is the 95th percentile of per-swap RMS. Worst is a single check. Results depend on the seed.

The separate statistical model treats the original 10W frame as given. It draws two independent home offsets (25 µm per axis each), relative frame rotation (0.025°), residual tool seating after nominal offset (100/150 µm), bed reading (10 µm), tool reading (30/15 µm) and final placement (5 µm). Pairs list 40W then CNC. All are Gaussian standard deviations chosen for exploration. Methods share random draws. A rigid rotation and translation fit uses only references. Its inverse maps desired points to commands, then the virtual tool lands at 49 withheld locations.

A bed observation sees frame shift only. A tool observation also sees the actual beam or bit offset. Both assume external measurements available after removing the camera. Neither is implemented on hardware. The CNC advantage follows from assumed measurement precision. Systematic sensor bias, changing backlash, original camera uncertainty, tool runout, material movement, Z and machining forces are excluded. This experiment does not authorize reuse of an old surface or command any motion.


## Corner station

Run seed 42 and scroll below the vector map. Pick the head above it. Switch Frame angle between Drift and Stable. Compare Single station with Four references. Tap cells for radial RMS and pointwise P95 in 1,000 trials. JSON path: swaps.heads[head].station[angle]. Maps are row-major in increasing Y. The display puts high Y at the top.

The station at (300,20) and far check at (20,330) are 417.73 mm apart. The grid covers the virtual bed with a 20 mm inset. The station check is a new placement at the same coordinate. The single reading estimates translation only. Four references use the same 200 mm square as the earlier experiment and extrapolate outside it. Check noise and frame draws are paired. Neither method models a specific physical detector.

| Seed 42, RMS µm | Near | Center | Far | Far with stable angle | Far with four references and drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 40W | 43.7 | 100.5 | 186.5 | 43.8 | 32.1 |
| CNC | 22.7 | 93.7 | 183.1 | 22.9 | 17.1 |

The assumed 0.025° RMS relative rotation alone contributes about 182 µm across this diagonal. This is a sensitivity experiment. Actual angle variation is unknown.

### Reusable hardware concept, unvalidated

Keep the processing laser off for routine registration. Use a fixed camera to read durable, asymmetric head-mounted fiducials beside a fixed datum at the station. Establish the fiducial-to-beam transform separately and verify it periodically and after mechanical changes. Head markers cannot detect internal optical shifts. A single location cannot distinguish global axis rotation from local head pose. Check separated fixed bed references with an independent camera arrangement before relying on a stored map. Compare inferred and actual tool position over repeated swaps before accepting the proxy. No passive-marker detector, hardware control or Z compensation is implemented.


## Optical tool inspection

Start dashboard.py, scroll to Optical tool inspection, choose a flat end mill, scene and total indicated runout (0–200 µm), then click Inspect tool. Scrub the rotation slider. Download JSON before rerunning the emulator. The inspection object contains the 12 PNG pairs, truth and accepted measurements or a rejection reason.

Bottom view measures the mean axis and twice the amplitude of the first circular harmonic of 12 equally spaced centroids. Side view estimates cutting diameter from near-peak silhouette widths and stick-out from collet face to tip. Input scales are 30 and 60 µm/pixel respectively. The simulator assumes perfect calibration, symmetric helical lobes, pure eccentricity, exact indexing and a fixed collet face. It omits perspective, tilt, vibration, lens distortion and calibration drift.

Run python inspection_bench.py for 20 seeds per condition per tool. Nominal diameters vary ±25 µm, lengths ±0.4 mm and TIR from 0 to 80 µm. Mean absolute errors in µm, using radial distance for center:

| Tool and scene | Diameter | Center | Length | TIR |
| --- | ---: | ---: | ---: | ---: |
| 3.175 clean | 2.95 | 0.29 | 2.60 | 0.35 |
| 3.175 blur + debris | 7.06 | 7.14 | 2.07 | 0.58 |
| 3.175 corrected | 6.82 | 0.34 | 2.12 | 0.52 |
| 6 clean | 2.90 | 0.23 | 2.65 | 0.22 |
| 6 blur + debris | 3.25 | 14.32 | 6.46 | 0.27 |
| 6 corrected | 2.45 | 0.30 | 2.98 | 0.37 |

The corrected scene reuses the dirty images and estimates a linear light gradient from clear borders. Images show raw pixels. Disconnected debris is ignored. The narrow attached chip example and no-contrast case should block output. This heuristic cannot identify every contaminant. These values characterize synthetic image processing only. A first physical trial can use a backlit side view alone for length and diameter. No machine connection is needed.


## Stopped spindle and crossed gates

Select Clean and Inspect tool. Scroll to Stopped spindle vs simulated rotations. The slider is an idealized camera sequence, not a machine command. Perfect switching removes gate noise and bias but retains geometric sampling error.

Run python gate_bench.py for 20 seeds per tool. One stationary pose is shared. The gates observe projected widths at one axial section, the side camera observes multiple sections along a modeled helix. Z assumes a flat opaque tip crossing a calibrated plane. Real beam footprint, partial occlusion, vibration and motion latency require measurement. The camera model assumes exact scale. This is a feasibility comparison, not a sensor accuracy specification.

| Mean absolute error (µm) | 3.175 diameter | 6 diameter | Length (small / large) |
| --- | ---: | ---: | ---: |
| One stationary camera profile | 4.22 | 3.41 | 2.63 / 2.67 |
| Stationary crossed gates | 116.46 | 388.14 | 10.20 / 10.20 |
| 12 independent poses, gates | 12.54 | 26.26 | 8.13 / 8.13 |
| 48 independent poses, gates | 9.39 | 11.49 | 7.58 / 7.58 |

The 12 and 48 unknown poses are hypothetical independent stops, not continuous samples during a scan. Multi-pose gates use max width, mean center and largest center separation for TIR. Extremes amplify noise. At one stop only width and length are reported. Gate assumptions in µm: 5 switch and 8 motion standard deviations per crossing, 8 shared datum standard deviation per axis, 5 quantization and 4 inward bias. No commercial sensor is modeled directly.

### 200W spindle CAN source review

- [Controller function discovery](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/snapmaker/src/module/toolhead_cnc_200w.cpp#L70-L101) binds speed and RPM plus run and sensor reports.
- [Advertised module functions](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/registry/route.cpp#L124-L136) and [handler](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/module/cnc_head_200w.cpp#L269-L316) expose no angle target. The Hall diagnostic invokes active self-test. Do not use it for passive telemetry.
- [Hall interrupt](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/device/bldc_motor.cpp#L653-L672) sees commutation transitions. [Two configured pole pairs](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/device/bldc_motor.h#L28) imply 12 nominal transitions per motor revolution with six-step commutation. States repeat twice per turn. No unique shaft index established.
- [Normal status](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/module/cnc_head_200w.cpp#L42-L70) and [500 ms periodic loop](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/module/cnc_head_200w.cpp#L432-L450) do not stream transition times. Verify installed hardware and firmware before assuming equivalence. A local timestamp or trigger would be a new capability. It would not hold an angle.


## Surface following

Start dashboard.py and use the first panel. Play or scrub Travel. Switch from Adaptive Z to Fixed Z at the same location. Compare grid spacings of 2, 5 and 10 mm. Restart returns to zero and pauses. The lower plot overlays desired height and planned height against 3D path distance. Playback speed is illustrative.

- Glass: 80 mm diameter cylindrical tumbler lying on its side. A continuous ribbon is drawn in unwrapped coordinates and mapped to the crown by arc length. Positive focus error means above the surface.
- PCB: 120 × 60 mm sinusoidal warp plus tilt and bow. The virtual bit aims for 0.100 mm below the local surface. Negative achieved depth indicates clearance. Positive depth error is too deep. Vertical geometry is exaggerated 24×.

Each preview uses its own synthetic XY grid with Gaussian height noise (5 µm standard deviation). The fixed plan uses the central sample and adaptive Z uses bilinear interpolation. Exact geometry is used for rendering and scoring. RMS and peak absolute errors are sampled at path vertices, not time weighted. At seed 42 with 2 mm spacing:

| Workpiece | Fixed RMS | Adaptive RMS | Adaptive peak |
| --- | ---: | ---: | ---: |
| Glass | 6199.0 µm | 14.3 µm | 29.7 µm |
| PCB | 310.0 µm | 4.1 µm | 14.0 µm |

Run Missing center sample to verify refusal to bridge an unknown region. JSON paths are keyed by glass/pcb and pitch. Rows contain X, Y, true surface Z, fixed Z, adaptive Z and cumulative distance, in mm. The separate calibration-station experiment is not applied. The colored trail shows traversal only. No material removal, laser absorption, incidence corrections, axis dynamics, collision checks or machine commands. These are simulated paths only.

[Browser verification and screenshot artifact](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53253711870).

## Scan planner

Use Path only (default) to preserve the 2 mm local cubic reconstruction along a known design. For each path vertex, select its 32 nearest grid coordinates, then measure the union plus the center datum. Preserve neighbor order for distance ties. A changed design requires new coverage. This equality assumes identical readings at shared coordinates. It does not extend to the rest of the bed or independent physical measurements.

Curvature takes a 10 mm pilot, estimates axial curvature and twist from the noisy heights, and requests additional samples within 11 mm of the projected design. It selects 2, 4 or 6 mm axial lattices using curvature thresholds of 0.015 and 0.00065 per mm. Small features invisible to the pilot can escape refinement. Both modes use a weighted local cubic fit. The original grids still use bilinear interpolation. Compare the 2 mm cubic row to isolate the sampling tradeoff.

Time in seconds = samples × dwell_ms / 1000 + intersample XY travel in mm / speed in mm/s. The planner compares serpentine sweeps in both axes and directions, including travel between passes. Defaults of 150 ms and 40 mm/s are illustrative. Initial positioning, acceleration, processing and Z travel are excluded.

Run python density_bench.py for seeds 0–99. Shared 2 mm locations use identical synthetic readings. Path only matched dense cubic RMS and peak within 1e-12 mm across all 200 trials. Curvature matched or beat the original bilinear RMS and peak in 100 glass and 99 PCB trials, but matched or beat the dense cubic pair in 0 glass and 20 PCB trials. At seed 42 the glass took an estimated 316 / 154 / 111 seconds and the PCB 378 / 94 / 78 seconds (full / path only / curvature). Missing center blocks playback. Inspect the visits array in saved JSON for the ordered measurement coordinates.
