# SnapCNC — optical scanner head and machine calibration

**Status:** Proposed engineering design / not built or qualified. 2026-12-31.
**Parent:** [SnapCNC roadmap](SNAPCNC-ROADMAP.md). First machine: owner's Snapmaker 2.0 A350, with rotary module, CNC spindle, confirmed 1.6W, 10W and 40W laser modules, and enclosure; Bambu Lab H2C and existing Vision Encoder plate available.
**Intent:** Make the A350 a calibrated manufacturing platform for both CNC and laser, with scanning as a useful independent capability. The operator experience should be Scan → Design → Make. Machine calibration precedes compensation, adaptive machining and dimensional claims.

## 1. Priorities and scope

1. Measure the stock machine with the existing 10W module's camera and H2C Vision Encoder plate, without firing the laser. Use the existing 1.6W camera as a comparison. Buy/build nothing until the stock-camera feasibility and measurement limits are known.
2. Develop a calibrated optical head that can generate a surface height map and, eventually, a rotary scan/mesh.
3. Establish camera, tool and workpiece coordinates in the same machine frame.
4. Validate measurement uncertainty against independent physical references.
5. Use verified maps for CNC Z compensation, tool registration, laser focus tracking and manufacturing inspection. No live motion compensation until separately qualified.

First deliverable remains the AstroFlat PCB. Vision calibration is an enabling capability, not a reason to postpone the contact probe/tool setter or attempt a full scanner distribution first. The H2C scan-to-print workflow is a secondary demonstrator.

## 2. Head architecture and provisional BOM

The first instrument is the owner's existing 10W laser camera and built-in autofocus point triangulation system, not a custom head. See [pinned source findings, stock Z measurement and cold toolhead transfer](SNAPCNC-STOCK-OPTICS-TOOL-TRANSFER.md). After baseline software testing and owner approval, explore a **transferable toolhead-mounted camera sidecar** first (owner noted narrow carriage plate); a permanent independent X-moving carriage camera remains an alternate if clearance permits. See [software-first gate and offset calibration design](SNAPCNC-TOOL-OFFSET-CALIBRATION.md). It moves in X and Z with the carriage; the A350's Y axis moves the bed. No need for the camera to be on the toolhead itself. The removable optical scanning head remains a later option. For new cameras, prefer independent USB to the host PC: no custom CAN identity, firmware flash, touchscreen work or ESP32 image processing needed.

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

Do not purchase any items in this table during stock-camera evaluation. The incremental prototype hardware budget is nominally $0 using existing cameras, plate and PC; independent verified reference artifacts may still be needed. If the camera is inadequate, start with camera, lens, white lighting and rigid mount. No need to buy a full head at once. Costs and camera/projector choices are planning estimates, not supplier quotes. Global shutter and hardware triggering become valuable for continuous scanning, not required for stop-and-capture. A second projector reduces some shadowing but does not solve all occlusions. Use the enclosure and certified low-power optical sources; assess wavelengths, reflections and exposure, retain interlocks, and disable/disconnect the machining laser and spindle during metrology. No cutting laser as measurement illumination.

### Camera placement trade study

| Placement | Advantages | Limitations / role |
| --- | --- | --- |
| Existing 10W laser camera (first) | Already owned; stock capture workflow; moves with machine; no custom mount | Removed with toolhead; undocumented image API behavior/intrinsics; resolution and mounting repeatability unverified |
| Permanent X/Z carriage camera (alternate) | Remains attached through CNC/40W swaps; close, high-resolution localized views; stable camera-to-carriage transform | Requires rigid mount, cable routing, visibility, collision/travel checks; tool-specific offsets still need measurement |
| Transferable camera sidecar (preferred candidate after software gate) | One camera, tool-specific rigid brackets; avoids narrow carriage packaging | Calibrate camera/tool offsets after each transfer; clearance and mount stability unverified |
| Fixed enclosure camera (optional) | Global stock/fixture overview, placement preview, coarse registration; no moving cable | Y bed movement must be accounted for, variable object height creates parallax, full-bed field limits local sampling and toolhead may occlude target |
| Removable scanning head (later) | Optimized camera/projectors, dedicated optical geometry and close-range 3D scanning | Extra swap and calibration; additional materials/complexity |

A camera on a fixed gantry upright or overhead enclosure is not the same as one on the X-moving carriage. An enclosure camera can support XY calibration if it observes a suitably rigid marker on the moving carriage and a known reference frame, but direct close-up plate imaging is simpler with a carriage camera. Never assume an overhead planar transform is valid over 3D stock or different bed positions.

Design any sidecar or permanent carriage bracket (deferred until stock software gate) after surveying the actual A350, quick-swap plate (if installed), tool envelopes, dual Y axes, end-of-travel limits, cable bend/strain relief, dust extraction and optical protection. Preserve stock interlocks and working clearance; no obstruction of beam, spindle or cooling. Determine available field of view with each head installed. Check mount stiffness, remount repeatability, thermal changes and vibration. Acquire stationary frames; protect optics from chips, dust and laser reflections. An absolute carriage camera offset is not a spindle/laser offset.

### Tool swap coordinate registration

Maintain a shared machine geometric calibration (qualified per region/load/temperature) and independent camera-to-carriage, camera-to-tool and tool-center transforms. Save workpiece registration in machine coordinates, not image pixels or active tool coordinates. After each mandated power-off/unplug head swap, invalidate the old live motion epoch, home on reconnect, re-register the fixture/workpiece from physical XY fiducials and an independent Z reference, then confirm machine position/homing, use fixed reference features or appropriate probe/aiming procedure to verify each tool offset and Z length/focus, check clearance, and confirm workpiece has not moved. Do not assume the stock 10W mount and 40W/CNC mount share the same center. CNC forces and tool mass can introduce additional errors not captured by no-load optical mapping. Verify results per tool mode before applying correction. A permanent carriage camera can verify registration without reinstalling the 10W, but cannot alone measure a new bit length or actual focused beam centroid.

### Stock camera feasibility (C0a, zero-new-hardware first)

- The owner confirms 1.6W, 10W and 40W laser modules. Snapmaker documentation confirms Camera Capture on 1.6W/10W only, via Wi-Fi, not stock USB serial; 20W/40W have no integrated camera. [Official Camera Capture](https://wiki2.snapmaker.com/en/Snapmaker_Luban/manual/camera_capture), [20W/40W FAQ](https://support.snapmaker.com/hc/en-us/articles/16130194711959-FAQ-for-Snapmaker-20W-40W-Laser-Module).
- Inspect the preserved Luban source for capture, image retrieval, motion coordination, resolution/quality and authentication. A [community post](https://forum.snapmaker.com/t/10w-laser-camera-serial-port-connection-with-pc-problem/32408) reports Wi-Fi HTTP endpoints /api/request_capture_photo and /api/get_camera_image on A350/10W. These are leads, not verified stock contracts; capture request may command motion. Do not issue live requests during research. Verify endpoint semantics, bounds, response freshness, auth and completion on the actual firmware before attended testing. USB diagnostics and Wi-Fi capture may coexist only after safe controller ownership confirmed.
- Obtain individual unstitched images where possible (decoded or compressed as actually supplied), record native resolution, distortion, field width, exposure/lighting, focus and aspect ratio. Do not infer raw metric coordinates from a stitched panorama that may have used commanded motion. If only processed images exist, explicitly characterize their transforms and limit claims.
- Use a verified camera-only acquisition path with emission disabled and enclosure/interlocks intact. **Do not run Snapmaker's standard laser camera-calibration procedure with the Vision Encoder installed**; some stock calibration routines burn/cut a reference square. Never illuminate the reference plate with machining laser power. If safe capture-only operation cannot be established, stop and use an independent camera instead.
- Standstill noise, same-direction point return, opposing approach, repeated home, mounting/remounting 10W, then repeat representative tests with 1.6W under comparable conditions. Use independent references for scale; comparing two cameras is useful cross-check, not independent proof of absolute metric accuracy.
- Gate: reliable image/position pairing and adequate repeatability/coverage for C1. Report actual camera limits; choose custom optics only if the stock camera fails a requirement or permanent access during CNC/40W operation is needed.

### Optical geometry (future projector head)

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

- Use the stock 10W module camera with verified non-emitting capture-only procedure, or a separately qualified camera mount if necessary; disable all machinery energy sources except those needed for controlled motion and capture; use verified safe stock configuration and enclosure/interlocks. If stock firmware cannot safely support passive head/attended commands, stop and resolve compatibility before movement.
- Home, establish safe height, check fixture clearance manually at low speed; one bounded move at a time, wait for actual completion/settling using verified protocol, then capture. Never infer completed motion solely from an ACK.
- Place plate at rest; establish plate-to-machine registration using multiple reference features.
- Sample initial 20–40 mm grid covering reachable XY area; increase density only where residuals warrant it. Record raw image, commanded and reported position, approach direction, timestamp, temperature, confidence and artifact ID.
- Repeat from +X/-X and +Y/-Y, including diagonals, randomized points and repeated homing. At least three independent home cycles, five measurements per representative point/direction; record time/temperature and restart effects.
- Estimate separate translation/rotation, scale, XY squareness, spatial residuals and reversal hysteresis. Distinguish repeatability, systematic error, drift and unknown absolute pitch. If feasible, repeat at different Z levels with appropriate references to investigate geometry changes.
- Fit simplest supported correction model (rigid/affine before bounded residual mesh). Reserve independent points, approach directions and ideally reference artifact for validation. No extrapolation outside qualified region; do not pretend a static map fixes non-repeatable backlash or lost steps.
- Report baseline and predicted corrected errors, not a claim of applied correction. Initially keep the correction map offline and report-only.

### C2-stock — Z measurement before custom depth optics

The screen source includes a point-thickness endpoint using the 10W autofocus assist emitter and a two-height optical calibration. Validate on independent matte reference steps before converting readings into workpiece-relative height maps. See [source and transfer specification](SNAPCNC-STOCK-OPTICS-TOOL-TRANSFER.md) for API limitations, hardcoded movement, failure risks and cold swap re-registration. Do not use the Vision Encoder plate for assist-emitter tests. Do not assume a saved map survives power loss without re-establishing physical XY/Z registration.

### C2 — Z / light plane and rotary calibration (custom optical hardware deferred)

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

- Actual stock 10W and 1.6W camera metrology limits, capture API and mounting repeatability; permanent carriage camera bracket clearance and cable routing; later exact camera, lens and projector selection.
- Whether Vision Encoder pattern spacing can be independently verified at target uncertainty; physical fit and unobstructed field.
- Available reference artifacts, measured A350 backlash/thermal variation, scan speed and data throughput.
- Whether a static coordinate map is justified by repeatability and whether host-side versus firmware correction is appropriate. Calibration is useful even if compensation is not.
- Whether a second projector, global shutter or rotary scanning is needed after initial results.

**Next action when the existing project pause is lifted:** inventory stock A350, measure the H2C plate footprint, inspect Luban capture source and request protocol offline, establish the non-emitting 10W capture path, identify a verified reference length, and write an offline C0/C1 calibration report prototype. Use the 1.6W as a comparison and defer all camera purchases until baseline data. No firmware flash or hardware purchases are authorized by this design record alone.
