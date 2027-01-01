# SnapCNC — optical scanner head and machine calibration

**Status:** Proposed engineering design / not built or qualified. 2026-12-31.
**Parent:** [SnapCNC roadmap](SNAPCNC-ROADMAP.md). First machine: owner's Snapmaker 2.0 A350, with rotary module, CNC spindle, laser and enclosure; Bambu Lab H2C and existing Vision Encoder plate available.
**Intent:** Make the A350 a calibrated manufacturing platform for both CNC and laser, with scanning as a useful independent capability. The operator experience should be Scan → Design → Make. Machine calibration precedes compensation, adaptive machining and dimensional claims.

## 1. Priorities and scope

1. Measure the stock machine in a non-cutting, camera-only configuration.
2. Develop a calibrated optical head that can generate a surface height map and, eventually, a rotary scan/mesh.
3. Establish camera, tool and workpiece coordinates in the same machine frame.
4. Validate measurement uncertainty against independent physical references.
5. Use verified maps for CNC Z compensation, tool registration, laser focus tracking and manufacturing inspection. No live motion compensation until separately qualified.

First deliverable remains the AstroFlat PCB. Vision calibration is an enabling capability, not a reason to postpone the contact probe/tool setter or attempt a full scanner distribution first. The H2C scan-to-print workflow is a secondary demonstrator.

## 2. Head architecture and provisional BOM

A rigid removable camera head attached to the stock toolhead mounting interface. Prefer an independent USB connection to a host PC at first: no custom CAN identity, firmware flash, touchscreen work or ESP32 image processing needed for the initial optical calibration.

| Item | Design preference | Rough US prototype cost |
| --- | --- | ---: |
| Camera | 5–12 MP USB camera with manual exposure/gain/focus control; low compression or raw frames | $40–90 |
| Lens | Fixed-focus low-distortion M12 or C-mount lens; choose after defining working distance and field of view | $15–40 |
| Optical projectors | Two certified low-power line projectors, independently switched; one suffices for first depth prototype | $20–40 |
| White lighting | Diffused LED illumination, repeatable brightness | $5–10 |
| Trigger/controller | Optional ESP32-S3 or USB GPIO for lights/projectors and capture coordination | $8–15 |
| CAN interface | Optional, future; protected transceiver/isolated as required, never connect directly to MCU | $5 |
| Mechanical mount | Rigid aluminum reference bracket plus PA/PA-CF printed outer shell, locating features and strain relief | $10–25 |
| Independent reference artifacts | Dimensionally verified XY spacing and Z step references; borrows existing Bambu plate for first experiments; actual cost may exceed estimate | $15–40 |
| **Estimated total** | Full two-projector prototype, before shipping, PC, certified reference instruments, cables and specialty metrology | **$118–265** |

Start with camera, lens, white lighting and rigid mount. No need to buy a full head at once. Costs and camera/projector choices are planning estimates, not supplier quotes. Global shutter and hardware triggering become valuable for continuous scanning, not required for stop-and-capture. A second projector reduces some shadowing but does not solve all occlusions. Use the enclosure and certified low-power optical sources; assess wavelengths, reflections and exposure, retain interlocks, and disable/disconnect the machining laser and spindle during metrology. No cutting laser as measurement illumination.

### Optical geometry

- Down-looking camera at nominal working distance roughly 80–150 mm (to be selected with the lens), initial field of view 40–80 mm.
- A line projector on each side of the camera, oblique to the optical axis; design adjustable mounts at roughly 25–45 degrees from vertical, then lock and calibrate. Exact angles/baseline determined using coverage, depth range, lens distortion and occlusion tests.
- Use camera frames with projector off/on for ambient subtraction, extract the line center with confidence and saturation checks, back-project each ray to the calibrated light plane. Register in the machine coordinate frame.
- Example: 60 mm field / 3840 horizontal pixels = 0.0156 mm nominal lateral sampling. This is NOT measurement uncertainty or Z accuracy. Focus, laser linewidth, surface reflectance, optical geometry, thermal/mechanical errors and calibration dominate.
- Prefer a metal structural datum; printed shell not relied upon alone for metrology stability. Repeat calibration after lens changes, mount adjustment, impact or failed reference check.

### Coordinate model

Maintain transforms for machine M, camera C, projected light planes L1/L2, reference plate P, workpiece W, tool T, and rotary axis R. Preserve raw commanded positions and captured images separately from fitted results. Define units in mm and explicitly record coordinate conventions, homing epoch, artifact identity, camera intrinsics/distortion, extrinsic transforms, tool IDs and calibration version. No silent reuse after a home failure, mount change, loss of position or stale configuration.

## 3. Reusing the H2C Vision Encoder plate

Bambu's H2C manual describes a camera reading unique coded squares on the Vision Encoder, comparing physical with commanded coordinates and computing a motion correction. The plate is a removable passive optical target. The actual code format, grid pitch, manufacturing tolerances and reference coordinate map have not been verified.

**Plan: use the owner's existing plate first, intact.** Check actual plate dimensions, mounting/flatness, A350 reachable area (nominal 320 × 350 mm, toolhead/fixture may reduce coverage) and collision clearance with a cold, clean machine. Support it flat, clamp or locate without scratching or distortion, no adhesives on the pattern, and keep out of heat, swarf and machining illumination. No need to decode proprietary content if repeatable feature matching works.

Important limitation: a visually consistent grid is not necessarily a traceable metric reference. Without verified feature coordinates/spacing, the plate can test feature return, repeatability, relative motion consistency and model residuals, but cannot establish absolute XY scale or prove the machine's absolute accuracy. Even nominal overall plate dimensions are not proof of feature pitch. Independently determine suitable reference lengths/coordinates (e.g. calibrated artifact/optical comparator or characterized target), or use a second verified grid/length reference. Never use the uncalibrated A350 or an H2C print as sole evidence of its own absolute accuracy. Record uncertainty of the reference. Do not copy or distribute Bambu's proprietary pattern; use the physical plate owned by the user as a target.

### C0 — Read-only preparation / bench camera

- Confirm actual hardware, firmware, mechanical travel, stock USB protocol and safe ordinary attended movement procedures. Record state and preserve stock configuration before doing anything.
- Capture plate images on a bench, identify trackable corners/features, distinguish absolute identifiers from local repetitive patterns; test illumination, exposure, distortion and orientation.
- Obtain a camera intrinsic calibration with a suitable measured checkerboard/ChArUco reference in multiple poses and depths. Lock focus/exposure for a session; report per-view reprojection errors and independent check images. Do not use reprojection error alone as a dimensional claim.
- Prototype acquisition and correction math offline with synthetic data and recorded images; no control system changes.

### C1 — Machine baseline XY (camera only)

- Fit the camera head with all machinery energy sources disabled except those needed for controlled axis motion; use verified safe stock configuration and enclosure/interlocks. If stock firmware cannot safely support passive head/attended commands, stop and resolve compatibility before movement.
- Home, establish safe height, check fixture clearance manually at low speed; one bounded move at a time, wait for actual completion/settling using verified protocol, then capture. Never infer completed motion solely from an ACK.
- Place plate at rest; establish plate-to-machine registration using multiple reference features.
- Sample initial 20–40 mm grid covering reachable XY area; increase density only where residuals warrant it. Record raw image, commanded and reported position, approach direction, timestamp, temperature, confidence and artifact ID.
- Repeat from +X/-X and +Y/-Y, including diagonals, randomized points and repeated homing. At least three independent home cycles, five measurements per representative point/direction; record time/temperature and restart effects.
- Estimate separate translation/rotation, scale, XY squareness, spatial residuals and reversal hysteresis. Distinguish repeatability, systematic error, drift and unknown absolute pitch. If feasible, repeat at different Z levels with appropriate references to investigate geometry changes.
- Fit simplest supported correction model (rigid/affine before bounded residual mesh). Reserve independent points, approach directions and ideally reference artifact for validation. No extrapolation outside qualified region; do not pretend a static map fixes non-repeatable backlash or lost steps.
- Report baseline and predicted corrected errors, not a claim of applied correction. Initially keep the correction map offline and report-only.

### C2 — Z / light plane and rotary calibration

- Replace Bambu plate with suitable independently characterized matte reference plane and step-height/gauge-block reference fixtures. Do not illuminate reflective gauge blocks directly if unsafe/unreliable; use a characterized matte transfer fixture where appropriate.
- Calibrate each projector plane against camera with multiple known poses/heights; record working volume and line confidence; use withheld steps to validate Z error.
- Run stationary captures along known stepped and curved test surfaces. Compare optical height against independent contact metrology.
- Calibrate rotary axis orientation, centerline and runout using a reference cylinder or artifact of known dimensions, at multiple angle positions and along axis. Record chuck/fixture eccentricity separately from axis error. Merge scans using known transforms plus constrained registration; verify against independent dimensions.
- Transparent, specular, dark or occluded surfaces may produce missing/biased readings. Flag invalid areas; never invent missing geometry for toolpaths. Glass curvature focus tracking may require contact measurement, a removable validated optical treatment compatible with the part, or independently measured geometry; glass engraving process suitability is a separate test.

## 4. Acceptance and uncertainty

All numbers below are proposed engineering gates, subject to reference uncertainty and qualification; no measured baseline yet. Use independent artifact uncertainty materially smaller than the target (aim for 3:1 or better); otherwise state the limit of the evidence. Report median, RMS, 95th-percentile and max absolute errors, repeatability spread, direction reversal, temperature range, coverage, invalid points, sampling and reference uncertainties separately.

| Gate | Proposed criterion |
| --- | --- |
| C0 | Reliable feature extraction and intrinsic calibration; reference scale known or explicitly unverified |
| C1 baseline | Repeatable raw data, documented bidirectional errors and independent held-out results; no motion changes |
| C1 compensation research | Demonstrable held-out improvement and no unsafe/out-of-range transforms; initial calibrated XY goal 0.1 mm absolute in verified region, not a hardware guarantee |
| C2 initial optical depth | Target ±0.3 mm on independent matte reference steps; report worst case within stated working volume |
| C2 improved depth | Stretch ±0.1 mm on favorable references; ±0.05 mm only after independent metrology supports it |
| Rotary | Initially ±0.3–0.5 mm independently checked accessible dimensions; record runout, missing surfaces and alignment |
| Tool registration | Measure camera-to-CNC and camera-to-laser offsets on safe references; recheck after remount; target chosen by process (PCB stricter than wood/laser) |

Do not apply a mesh to motion until motion envelope, segment generation, feed/acceleration limits, planner behavior, abort path, and setup/version invalidation have been tested offline and then in attended no-cutting runs. Hard limits and interlocks are authoritative. A poor reference check, capture failure, unexpected position/motion, low confidence, disconnected tool or changed configuration inhibits adaptive execution rather than silently falling back. Never auto-resume interrupted machining.

## 5. Software reuse and data pipeline

- [OpenCV](https://github.com/opencv/opencv): camera intrinsic calibration, feature extraction, subpixel localization, image processing. Implement only the required optical geometry, not a new CV stack.
- [Horus](https://github.com/LibreScanner/horus) / [calibration docs](https://horus.readthedocs.io/en/release-0.2/source/workbenches/calibration.html): GPL-2.0 reference for camera, laser-plane and rotary calibration.
- [FabScanPi](https://github.com/mariolukas/FabScanPi-Server): GPL-2.0 scanner and browser interface reference.
- [OpenPnP](https://github.com/openpnp/openpnp/wiki/Computer-Vision): machine vision, fiducials, calibration and repeatable camera settling.
- [Open3D](https://github.com/isl-org/Open3D): point clouds, registration, filtering, meshes and inspection. Keep point data and confidence; no unverified auto-fill in machining regions.
- [bCNC](https://github.com/vlachoudis/bCNC) and [grblHAL height mapping](https://www.grbl.org/single-post/height-mapping-with-grblhal): probe grid and compensated toolpath reference; [OpenCAMLib](https://github.com/aewallin/opencamlib) for 3D cutter geometry.
- [H2C user manual, motion accuracy calibration](https://csm.bblcdn.com/hub/eff78da43720461787dc8bbe5fa0372d.pdf#page=99): commercial reference, not a dependency; retain existing plate intact.

Review exact licenses/revisions before incorporating third-party code; separate reference-only projects from libraries and copied code. Prefer a small independently authored PC companion, Python for experiments, JSON/CSV calibration evidence, PLY/STL/OBJ export and offline regression fixtures. Existing USB protocol first; CAN accessory/light triggering and a native touchscreen are future integrations. Hardware E-stop/door safety independent of PC, Wi-Fi and vision.

## 6. Follow-on manufacturing demonstrations

1. Scan the calibration plate and produce baseline XY error/uncertainty report.
2. Scan a matte stepped artifact, produce a height map and verify with contact references.
3. Automatically register an opaque wood blank and simulate a compensated laser path; validate actual Z dynamics, focal tolerance, slope, clearance and process interlocks before any attended engraving.
4. Establish XYZ probing/tool setter with calibrated machine frame; mill a PCB coupon using a contact height map, not optical depth alone.
5. Use rotary scan to reconstruct a simple noncritical bracket. Export mesh or fit editable CAD primitives; retain evidence and allow user confirmation of nominal sizes, hole diameters, fit allowances.
6. Print on the H2C, independently measure critical features, optionally re-scan the print against the original and estimate material/print-process errors. Do not assume printed correction is valid for different materials or geometry.

## 7. Decisions still open

- Exact camera, lens, projector class, mounting geometry, stock toolhead detection/movement compatibility.
- Whether Vision Encoder pattern spacing can be independently verified at target uncertainty; physical fit and unobstructed field.
- Available reference artifacts, measured A350 backlash/thermal variation, scan speed and data throughput.
- Whether a static coordinate map is justified by repeatability and whether host-side versus firmware correction is appropriate. Calibration is useful even if compensation is not.
- Whether a second projector, global shutter or rotary scanning is needed after initial results.

**Next action when the existing project pause is lifted:** inventory stock A350, measure the H2C plate footprint, capture sample plate images with a spare camera, identify a verified reference length, and write an offline C0/C1 calibration report prototype. No firmware flash or hardware purchases are authorized by this design record alone.
