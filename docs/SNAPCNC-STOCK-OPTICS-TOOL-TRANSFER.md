# SnapCNC — stock 10W optical metrology and cold toolhead transfer

**Status:** Source-level findings and proposed attended qualification only, 2026-12-31. No live commands, calibration writes, firmware flash or hardware qualification performed.
**Related:** [Roadmap](SNAPCNC-ROADMAP.md) · [Scanner and machine calibration](SNAPCNC-SCANNER-CALIBRATION.md).

## 1. What already exists

The owner's A350 has the 1.6W, 10W and 40W modules, CNC spindle, rotary module and H2C Vision Encoder plate. Start with the stock 10W camera **and its built-in point triangulation sensor**, not a custom scanner. The 40W has no camera. The 10W already measures material thickness optically with a camera and separate autofocus assist emitter; this is not a full-field depth sensor or verified scanner. Repeat at multiple XY points to investigate a height map. Keep camera-only H2C plate tests separate from emitter-assisted Z measurement on qualified matte references.

### Pinned source review

| Layer | Source (pinned revision) | Findings |
| --- | --- | --- |
| Controller | [Hardware-Link.md](https://github.com/Snapmaker/Snapmaker2-Controller/blob/314c167b0a1ce331d867b10abd32e00908e4aa9c/docs/Hardware-Link.md), [toolhead_laser.h](https://github.com/Snapmaker/Snapmaker2-Controller/blob/314c167b0a1ce331d867b10abd32e00908e4aa9c/snapmaker/src/module/toolhead_laser.h) | Controller manages motion and laser functions; HMI-to-camera Bluetooth for capture and transfer; UART camera module configuration/upgrade. Not a CAN video interface. |
| Screen | [LaserCameraController.java](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/data/LaserCameraController.java) | Bluetooth serial interface; commands for auto white balance, exposure, resolution enum, image quality (0 best per comment), capture, illumination and bitmap reception. Exact sensor, resolution enum mapping, image pipeline and effective dimensions unverified. |
| Screen | [CameraRequestHandler.java](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/server/http/handlers/CameraRequestHandler.java) | Stationary capture endpoint plus move/capture and indexed cache retrieval. Rotates 10W image +90 degrees (other camera 270), saves re-encoded JPEG at 100 quality; not raw sensor data. Index 0 clears subscriptions and old files 0–8. Separate read/store 10W camera calibration matrix and saved photo. |
| Screen | [MainRequestHandler.java, material thickness](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/server/http/handlers/MainRequestHandler.java#L1476) | Sets coordinate system, moves to requested XY with a hardcoded Z (170 on non-A150, 150 on A150), changes coordinate system again, enables AF assist light, sets exposure, captures, detects spot, converts to thickness with stored two-height coefficients, and attempts restore light/exposure. Requires bounds/clearance and side effects qualification. |
| Screen | [LaserDistanceMeasureProcess.java](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/libraries/fabscreen-legacy/src/main/java/fabscreen/libraries/legacy/data/imgprocess/LaserDistanceMeasureProcess.java), [thickness calibration](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App/blob/b9c47648d165ab343b2c4d9d1b52960093e7b7fa/fabscreen/src/main/java/com/snapmaker/fabscreen/modules/settings/advancedlaser/laser10wthicknesscalibration/Laser10wThicknessCalibrationViewModel.java) | Grayscale, central-band crop, normalized threshold, connected components with size restriction, requires one accepted spot; weighted centroid estimates subpixel X. Invalid sentinel -255; caller rejects values below -200. Thickness model uses two calibration heights and a reference object. No calibrated uncertainty provided. |
| Luban | [image-getPhoto.js](https://github.com/Snapmaker/Luban/blob/db573f5dff3c6db2361e198d120fb3481088196b/src/server/lib/image-getPhoto.js), [ExtractSquareTrace](https://github.com/Snapmaker/Luban/blob/db573f5dff3c6db2361e198d120fb3481088196b/src/app/ui/widgets/LaserCameraAidBackground/ExtractSquareTrace/index.jsx), [image-stitch.js](https://github.com/Snapmaker/Luban/blob/db573f5dff3c6db2361e198d120fb3481088196b/src/server/lib/image-stitch.js) | Legacy Wi-Fi HTTP port 8080 path; also SACP branches for applicable devices. 1.6W A350 takes nine images; 10W takes one wide-angle image. Default quality 31/10 respectively. Fixed nominal offsets, stored corners/points, optional anti-distortion and thickness correction, perspective transform and background at 3 px/mm. Preview density is not native camera resolution; no machine geometry error map or full surface scan identified in reviewed paths. |

Official references: [10W module triangulation description](https://www.snapmaker.com/en-US/snapmaker-10w-laser-module), [20W/40W FAQ](https://support.snapmaker.com/hc/en-us/articles/16130194711959-FAQ-for-Snapmaker-20W-40W-Laser-Module), [Camera Capture](https://wiki2.snapmaker.com/en/Snapmaker_Luban/manual/camera_capture).

### Legacy API inventory (not commands to execute)

| Route | Method | Semantics in reviewed screen source |
| --- | --- | --- |
| /api/v1/camera_take_photo | POST | Capture at current position, return image |
| /api/request_capture_photo | GET | index, x, y, z, feedRate, optional photoQuality; absolute move then capture |
| /api/get_camera_image | GET | index; retrieve cached JPEG or not-found |
| /api/request_10w_laser_camera_calibration | GET | Read stored optical calibration |
| /api/v1/10w_laser_camera_calibration_photo | GET | Retrieve saved calibration image if present |
| /api/set_10w_laser_camera_calibration_matrix | POST | Writes stored calibration; do not use for baseline |
| /api/request_Laser_Material_Thickness | GET | x, y, feedRate; performs movement, assist illumination, capture and thickness calculation |

Do not confuse GET with read-only: two routes initiate physical motion, and thickness measurement changes illumination/exposure and coordinate mode. Inspect authentication/session and actual installed implementation; pin revisions. Source shows unbounded CountDownLatch waits in capture paths; examples of error paths without countdown and chains that may continue on false Boolean results. Do not treat HTTP success as physical success. Host must enforce one outstanding operation, deadlines, freshness, explicit state checks, no retries after ambiguous motion outcome, and no automatic resume. Timeout is not motion cancellation; stock stop/interlocks remain authoritative. Keep the high-power engraving emitter inhibited and use assist optics only after independently confirming their safety and behavior; never fire any engraving laser on the Vision Encoder plate or run stock burn-pattern camera calibration with that plate installed.

## 2. Stock 10W surface feasibility (before purchasing a scanner)

- C0a: stationary image noise, image dimensions and compression, exposure stability, raw upstream versus screen-reencoded data, feature detectability at safe working distances. Test camera-only H2C reference plate and independent verified feature spacing.
- C1: bidirectional XY grid, homing and remount repeatability as in scanner design; use individual frames rather than Luban background.
- C2-stock: calibrate/verify thickness measurements at independent matte step/plane references within verified working volume. Determine what returned thickness is referenced to (platform, camera and calibration object), offsets, units, range, repeatability, systematic error, failed readings, latency and assist-light behavior. Do not treat thickness as machine Z until referenced to known plane and verified. Record raw readings and reference observations. Use a conservative sparse scan first, then grid density dictated by slopes, toolpath and measured uncertainty.
- Start with opaque matte objects. Transparent, glossy, dark or sloped surfaces may return multiple or incorrect spots. Reject invalid/ambiguous data, unknown reference plane or low confidence; do not fill gaps for manufacture. Glass engraving compatibility is distinct from geometry.
- Hardware changes, dedicated line projectors, rotary reconstruction and native firmware compensation deferred until stock capability is measured.

## 3. Cold toolhead swap: preserve physical registration, not motor position

[Official Quick Swap guide](https://wiki.snapmaker.com/en/Snapmaker_2/manual/qsg_for_2_0_quick_swap_kit) requires park, turn off and unplug before changing toolhead/work platform; [40W installation guide](https://wiki2.snapmaker.com/en/Snapmaker_2/manual/install_20w_40w_laser_on_350_models) also requires power off. Retain this procedure. Never hot-swap, bypass interlocks or keep motors energized through tool exchange. The 40W power-boosted toolhead cable is documented as compatible with other heads; verify installed wiring and follow manufacturer guidance.

### Persistent job frame

Use a rigid workholding fixture that remains bolted/clamped in place throughout 10W → 40W laser swap. Do not change the platform or remove the stock between these two operations in the first demo. Place fiducial targets and a physical Z reference on a stable fixture outside the machining area, not on features the job removes. At least three well-separated noncollinear XY fiducials plus independent check feature(s); locate the reference near the actual workpiece, record stock/fixture images or verification observations to detect stock movement relative to fixture. Establish known reference geometry and Z datum; verify never collides or lies in toolpath.

Persist to PC an immutable scan/job manifest:
- fixture/workpiece frame W and coordinates of fiducials/checks, reference plane and stock placement;
- surface map or point cloud containing x_W, y_W, z_W, mask/confidence and uncertainty; capture times, actual verified coordinate context, source head and calibration identity, map coverage and validity;
- geometric motion map version, hardware/fixture identity, intended new head and independently calibrated per-tool transform/focus or bit length;
- job/program hash, material, planned clearances, state and operator approval records.

Keep maps in workpiece coordinates, not G92 or transient work offset, motor step counts or coordinates from the old homing epoch. For initial implementation use a rigid XY translation/rotation (plus separately measured Z reference); more complex transformations only if independently justified. Global machine calibration is distinct from each head's offset and nozzle/beam/tool length. Thermal, load and mounting differences remain uncertainties.

### Swap state machine (host orchestration, no automatic replay)

1. SCANNED: finish and validate scan, raw data, known reference plane, fixture and map; park safely using supported procedure, ensure all machining energy off and no motion queued.
2. POWER_OFF: operator powers off/unplugs and physically swaps to 40W per manufacturer. Keep fixture/platform/stock untouched; record any relocation; if touched or unknown, rescan/requalify rather than silently proceeding.
3. RECONNECT: power on, verify expected head and stock firmware configuration, ensure all machining energy off, home under normal interlocks. Treat prior live position/offsets as invalid; establish new homing epoch.
4. REGISTER: re-measure physical XY fiducials and independent check points in the new machine frame. Preferred permanent carriage camera; first proof may use a temporary independent camera or a calibrated 40W aiming indicator and attended operator alignment, **without firing the processing laser**. Verify indicator-to-beam offset independently on a separate suitable test coupon under normal laser safety; indicator is not the beam center. Manual optical alignment has limited accuracy, so if tolerances cannot be met with it, pause until a better sensor is available. Establish Z from independent physical reference using manufacturer-approved focus method, noncutting height check or qualified probe; measure actual tool-to-reference offset and verify stock placement. Do not infer focus from camera mount alone.
5. VALIDATE: solve workpiece-to-new-machine transform from fiducials, verify held-out check(s), Z reference, stock location, new tool focus/offset, map/version/identity and current clearances. If any check fails, block job. Persist new epoch and observations, not old motor positions.
6. SIMULATE / DRY_RUN: transform path coordinates, compute target focus Z from workpiece surface plus measured focus/tool offset (sign and coordinate conventions verified), split/limit segments to map resolution, slope, machine travel, Z velocity/acceleration, feed and planner behavior. Reject unmapped areas, uncertain geometry, steep slopes, collision risk, changed fixture, invalid map or unknown position. Verify laser disabled no-emission dry run with clearance appropriate to head. Confirm access to stock stop/interlocks.
7. READY: require explicit operator authorization before attended test engraving on an opaque sacrificial workpiece; no unattended run, job replay or automatic resume after fault, timeout, power loss or disconnect.

For CNC transition where actual platform must be changed, do not assume same fixture frame: use a positively located transferable pallet/fixture and independently register plus verify stock and Z in new setup, or re-scan. Optical height maps do not replace the contact probe for shallow PCB isolation milling.

### Why an independent or transferable camera is valuable

The 10W camera leaves with the head. A camera rigidly mounted to the X/Z-moving carriage can observe the same fiducials independently of installed CNC/40W tool. It can re-establish XY registration every reboot; it does not replace direct beam-offset, focus-height or bit-length checks. A fixed enclosure camera may serve for overview and coarse registration, but account for Y moving bed, height-dependent parallax, resolution and occlusion. Given the owner's narrow carriage plate, a transferable USB sidecar with toolhead-specific rigid mounts is now the preferred candidate after stock 10W software validation; the permanent carriage camera remains an alternate. Re-establish the camera and tool transform after each transfer. A simple fixture or calibrated temporary camera may prove the workflow before buying new hardware. See [software-first tool-offset and future calibration station design](SNAPCNC-TOOL-OFFSET-CALIBRATION.md).

## 4. Error budget / first acceptance demonstration

Independent, measured residuals matter more than nominal axis or camera resolution. Report camera scale/pose uncertainty, optical depth error, XY registration held-out errors, Z datum and focus uncertainty, remount repeatability, motion backlash/homing and stock fixture movement. On a sloped surface lateral XY error also creates Z error (local slope times lateral position error). Establish allowed focus-height error on suitable sacrificial material with manufacturer-approved method; bound uncertainty and motion tracking error against it. Do not pick a universal tolerance before measurement.

- Ten or more attended full cold 10W/40W swap cycles across separate home epochs, reference checks, repeatability and drift; include power-cycle-only control cycles and deliberate detectable fixture misalignment on a safe dummy fixture. Quantify failures and independent holdout residuals; no cutting if any checks fail.
- Measure a simple opaque sloping/curved reference with stock 10W, compare to independent contact reference. Simulate and execute an attended non-emitting 40W compensated path; independently verify actual clearance/focal standoff and travel limits. Demonstrate correct reject on unknown/changed map, missing target, wrong tool, position loss, stale sensor, disconnect and failed Z check.
- Only then try a small attended sample engraving within validated slope and focus limits, compare uncompensated and compensated coupons; evaluate material/surface interaction and line quality. Laser-surface angle, effective spot size and energy density change on slope; focus-height correction does not solve those automatically.

**Open questions:** actual camera resolution/latency, thickness coordinate/reference and resolution, focus accuracy/DOF, safe non-emitting registration workflow on exact installed firmware, homing/tool/pallet repeatability, Z dynamics, legal reuse of screen source (license unresolved). Source analysis is a reference and not permission to redistribute code. The initial project remains paused pending owner's kickoff; this specification authorizes no live operation.
