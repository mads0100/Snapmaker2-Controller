# SnapCNC — software-first calibration and transferable camera/tool offsets

**Status:** Proposed design, 2026-12-31. Owner decision: get calibration software working with the existing 10W camera before building additional hardware. No live tests, firmware changes or purchases.
**Related:** [Roadmap](SNAPCNC-ROADMAP.md) · [Scanner/calibration specification](SNAPCNC-SCANNER-CALIBRATION.md) · [Stock optics and cold transfer](SNAPCNC-STOCK-OPTICS-TOOL-TRANSFER.md).

## 1. Development gate: stock 10W first

Use the owner's A350, 10W (and comparison 1.6W) laser cameras, H2C Vision Encoder plate and PC. Preserve stock controller/module/screen firmware. No camera sidecar, custom optical head, station machining, electronics or CAN integration required to start. Independently verified reference artifacts may be necessary for absolute accuracy claims; use already available references first and record missing ones instead of inventing metric scale. New hardware design/procurement follows demonstrated software readiness and measured need.

### S0 — Offline software and protocol contract
- Inspect pinned stock capture and thickness API source detailed in stock-optics specification; distinguish stationary capture from motion-causing requests, coordinate-system side effects, caching and image rotation. Treat installed firmware compatibility as unknown.
- Build a small host calibration application (initially Python/OpenCV; provisional architecture), independent of Luban UI and controller firmware. Define an adapter for capture, position observation and optional thickness measurement, with offline/mock and stock-10W backends. Separate motion requests from camera access; no automatic retry or job replay after ambiguous outcome.
- Data model: camera intrinsics/distortion and image orientation, machine homing epoch, artifact ID and scale/uncertainty, feature pixel IDs, raw images, commanded and independently observed position, approach direction, exposure/time, confidence, fixture frame and calibrated per-tool transform; immutable JSON manifest + CSV observations and JPEG files as actually returned. Store versions and raw evidence.
- Synthetic fixtures and test images: known shifts, rotations, scale/skew, lens distortion, repeated pattern ambiguity, noise/compression, missing markers, false/stale image, command timeout, partial data, moved fixture, power cycle, wrong head. Test transform direction, mm/pixel, sign and invalidation; no motion from offline backend.
- Output a human-readable calibration report and plots: XY residual, direction reversal, home repeatability, coverage, uncertainty, held-out validation and proposed correction map. Report-only; no writes to firmware or compensation application.

### S1 — Existing 10W, camera-only XY
- Follow stock-optics C0/C1 gates: non-emitting stationary capture, individual frames rather than stitched Luban backdrop; verify actual image dimensions/quality, camera calibration, position/frame freshness, safe bounded motion and settle behavior.
- Use intact H2C plate; never run burn-pattern camera calibration on it. Independently verify reference feature spacing before claiming absolute scale. Start with repeatability and relative error if verified grid coordinates are unavailable.
- Sample the bed, approach from both directions, repeat home cycles, compare 1.6W and 10W with consistent references. Assess remount repeatability under official cold-swap procedure; no machining power.
- Fit rigid/affine transformation first; only add bounded residual mesh when held-out evidence supports it. Report measured/predicted error and uncertainty separately; do not apply correction to live motion.

### S2 — Existing 10W, optical Z
- Verify point-thickness endpoint safely with stock configuration and independent matte stepped references (not Vision Encoder plate); characterize returned thickness datum, units, accuracy, range and failure cases. Assist-light exposure safety, actual motion/clearance and coordinate changes must be understood before any live call. No high-power beam for measurement.
- Record initial surface map in workpiece frame with validity mask, uncertainty, calibration version and reference plane. Generate compensated path for offline simulation only; assess missing points, local slope and Z velocity/acceleration.
- Prototype software tool-offset calculations against synthetic transforms and saved observations, without purchasing or building a calibration station.
- Before leaving S2: report on stock camera and optical Z performance, repeatability, limitations and evidence; preserve test fixtures and a recommended next hardware choice. If stock capabilities fail, identify which requirement is unmet and request review before purchasing/building alternatives. Stock XY software remains useful even if Z is inadequate. Independent reference uncertainty and tool-specific accuracy goals govern acceptance.

**Hardware gate:** S0–S2 software pipeline demonstrated using stock hardware to the extent it is capable, with explicit evidence/limitations and owner's next-phase decision. Future sidecar and station remain design concepts, not prerequisites; do not continue automatically into hardware construction. AstroFlat PCB remains first end-to-end manufacturing deliverable.

## 2. Future camera mounting options (deferred)

Tradeoff updated after owner noted narrow A350 X-carriage plate. Prefer exploring a **transferable toolhead camera sidecar** over forcing a permanent independent carriage camera into limited clearance. Both remain candidates pending measurements. Fixed enclosure camera optional for overview, not assumed sufficient for close-range metrology.

- One rigid USB camera housing, fixed-focus optics, standardized locating interface; head-specific adapter brackets (40W, CNC, optionally others).
- Two locating features (round and relieved slot/pin or kinematic alternative) and captive fastener; avoid overconstraint. Prototype PA/PA-CF printed adapters on H2C; consider aluminum datum interface if stiffness/creep tests require. Routing with strain relief, no loads on camera housing. Keep lenses clear of chips, dust, laser reflections and cooling flow.
- Camera need not mount in exactly same place on each tool; calibrate per setup. What matters is stable geometry during job, verified after every swap. Intrinsics and camera-to-carriage relationship must be independently validated; changing lens/focus or geometry invalidates affected calibration.
- Measure actual housing width/depth, mounting holes, approved mounting locations, tool center and mount datum, x/z envelopes, cable path, service access, enclosure and quick-swap mechanism. Verify complete travel/collision checks for each toolhead; no interference with laser optical path, spindle, cooling, safety hardware or approved cable use. Do not drill/alter original heads for first experiment.
- If a carriage bracket can be rigidly installed without reduction of safe travel, reconsider permanent camera; otherwise toolhead sidecar is preferred. Camera-only calibration after cold swap remains mandatory either way.

## 3. Future calibration station (deferred)

Concept: approximately 100 × 50 mm rigid base near perimeter, dimensions and placement TBD after reach and clearance survey. Must not obstruct homing, workholding, toolpaths or Y-bed travel. Components may require separate stations if physical reach or safety warrants.

| Item | Purpose | Rough incremental estimate |
| --- | --- | ---: |
| Aluminum base / mount | Shared stable datum | $10 |
| Precision bore/ring | Independent CNC XY center reference, inspected geometry | $10–20 |
| Precision calibration pin | Known shank diameter/runout reference | $5–10 |
| Compliant fixed Z tool setter | Separate bit-length measurement | $15–30 |
| Optical fiducial | High-contrast camera registration | $5 |
| Replaceable safe laser witness coupons | Actual beam XY and focus tests | $5 |
| Locating pins, inserts, wiring and fasteners | Mechanical/electrical interfaces | $10 |
| USB camera and lens | Transferable sidecar after feasibility gate | $50–100 |
| Printed brackets | Prototype mounts | $5 |
| **Total** | Estimate only; excludes metrology services, certified references, shipping and required safety equipment | **$115–195** |

The station's components must be physically surveyed into one fixture coordinate system with verified XY relationship and Z reference. A printed fiducial and an arbitrary bore on the same plate are not necessarily metrologically related; measure the actual spacing/offset independently. Keep witness coupons off precision fiducial/H2C plate and ensure safe material, extraction and enclosure compliance. Keep optical and contact references clean, inspect wear and replace degraded coupons.

## 4. Tool-to-camera calibration math (software first)

Define C,T as **commanded carriage coordinates at which the camera center and the actual tool center respectively align with the same surveyed physical XY point** in a common homed machine frame. Let D = T - C be the required carriage shift from camera alignment to tool alignment. Example: C=(100.00,100.00) mm; T=(142.35,96.82) mm; D=(+42.35,-3.18) mm. This is a command displacement, not the signed physical tool offset vector on the carriage (opposite sign for pure translation). Explicitly define coordinate frame, unit and sign in code. For offsets between different physical references, include independently measured reference-to-reference displacement transformed into the machine frame.

Use multiple points, approach directions, known reference coordinates and camera pixel-to-metric mapping at known Z; solve translation first, additional rotation/tilt dependence only when data supports it. Reject outliers/ambiguous marks, check held-out positions, quantify uncertainty. XY beam/spindle center, camera geometry and Z focal distance/bit length are distinct calibration parameters; establish new Z reference for each setup. A rigid bracket does not guarantee an invariant optical offset, especially when lens-to-target distance changes.

### Laser offset (future attended qualification)
- Use camera to locate surveyed sacrificial coupon in a qualified fixture; verify known Z reference and focus per manufacturer. Confirm emission-disabled motion and clearance.
- On suitable material in enclosure, using stock safety and attended procedures, create a small witness mark at a known commanded coordinate. Stop laser before camera image; inspect actual mark center (and repeatable geometry), compute difference from commanded geometry. Repeat across coupon and independently verify at withheld target; distinguish actual focused beam from 40W red alignment indicator.
- Never direct processing beam at camera/sensor, polished artifacts, or H2C plate. Optical inspection alone does not authorize laser emission. Qualify focus separately with manufacturer-approved approach and safe coupon, check relevant beam/spot width and depth tolerance across material/slope. Block operation on missing/nonrepeatable mark.

### CNC offset (future attended qualification)
- With spindle confirmed stopped, fit a calibrated precision pin/probe and establish pin/tool geometry, concentricity and radius. Probe a surveyed ring/bore from opposite directions using a qualified low-force XYZ contact method, not a spinning cutter. Determine center with probe-radius correction as applicable; validate against independently located optical reference or a surveyed station relationship. Electrical continuity/contact sensing must be validated before approaches; reject stuck, missing or implausible contact.
- Optionally evaluate protected upward-looking camera to image a stationary pin/tool tip and characterize center/runout at safely indexed spindle orientations while de-energized. Never operate spindle over unprotected camera; manual/controlled indexing only with verified safe procedure. Separate spindle-axis error from individual tool runout.
- Measure actual bit length using compliant fixed Z setter; maintain manual bit-change workflow without automatic spindle restart. Qualified XY spindle offset does not establish tool diameter, runout or Z length.

Reference: [OpenPnP precision camera/nozzle calibration](https://github.com/openpnp/openpnp/wiki/Calibration-Solutions), [nozzle-tip calibration/runout](https://github.com/openpnp/openpnp/wiki/Nozzle-Tip-Calibration-Setup), [vision solutions](https://github.com/openpnp/openpnp/wiki/Vision-Solutions). Study approaches and independently implement or review licenses before reuse.

## 5. Cold swaps and acceptance

Preserve official off/unplug swap, fixture/workpiece frame and scan map; no hot swap. On each new homing epoch, invalidate live machine offsets, re-establish physical XY fiducials and independent Z reference, verify installed head identity and per-tool offset, compare check feature and stock position, and block if outside process error budget. See [cold-transfer state machine](SNAPCNC-STOCK-OPTICS-TOOL-TRANSFER.md).

Software test gate: known synthetic offsets recover correct sign/units, corrected held-out residuals improve, invalid/stale/ambiguous inputs inhibit execution. Physical hardware acceptance later: independently measure repeated cold swaps, offset repeatability, camera mount settling, tool runout, Z uncertainty, clearance; dry-run no-emission paths; demonstrate failed verification prevents operation. Set tolerances from measured capability and process needs, not arbitrary universal accuracy. No activated compensation, unattended motion or automatic job restart.

**Next practical action when project pause lifted:** create offline stock-10W capture/measurement adapter, fixture data and calibration report prototype before ordering or printing additional hardware. User-confirmed inventory is 1.6W, 10W, 40W and CNC; obtain physical machine and plate dimensions later only as needed for bracket/station design.
