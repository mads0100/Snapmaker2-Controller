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
