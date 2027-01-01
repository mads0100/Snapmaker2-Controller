# SnapCNC — Snapmaker 2.0 community modernization roadmap

**Status:** Planning / source-level feasibility only. Paused until the observatory StarHop work is in a suitable state. No firmware has been built, flashed, or qualified under this project.

## Mission and first deliverable

Keep existing Snapmaker 2.0 machines useful with maintainable, documented firmware and tooling. Start with the A350 and its 200W CNC module. The first end-to-end deliverable is a working, electrically tested PCB for an astronomy flat-panel controller, manufactured on the A350 using repeatable tool changes and a qualified surface-height map.

One calibrated machine, one probe, one circuit board. CNC and laser are the primary modernization targets; preserve stock 3D printing and rotary behavior. Shared machine calibration is an early priority, performed before adaptive compensation or accuracy claims. See [Scanner head and machine calibration](SNAPCNC-SCANNER-CALIBRATION.md) for the design and qualification gates. A wider community distribution is a possible outcome, not a prerequisite or a claim of official stewardship.

## Preserved upstream foundations

| Repository fork | Upstream role |
| --- | --- |
| [Snapmaker2-Controller](https://github.com/mads0100/Snapmaker2-Controller) | Marlin/FreeRTOS motion, G-code, system state, CAN, HMI; GPL-3.0 |
| [Snapmaker2-Modules](https://github.com/mads0100/Snapmaker2-Modules) | Toolheads, linear axes and accessory firmware; confirm component-level licensing |
| [Snapmaker-SM2-Screen-App](https://github.com/mads0100/Snapmaker-SM2-Screen-App) | Android FabScreen app and updater; README license is TBD |
| [Luban](https://github.com/mads0100/Luban) | Desktop software reference and firmware packaging; AGPL-3.0 |

All four were created as public GitHub forks with all available upstream branches selected. Keep their default branches pristine; retain history, copyright notices, and attribution. Preserve a separate verified release manifest and recovery packages before firmware development. Public visibility of screen source is not permission to distribute modified APKs; obtain an explicit license or use an independently authored companion UI. Do not make the CNC work dependent on the screen license.

### Community landscape (initial review)

Snapmaker announced end-of-life for the 2.0 series and says maintenance will target stability/security/compatibility, with no new features or accessories. See its [announcement](https://www.snapmaker.com/blog/so-long-and-thanks-for-all-the-wonderful/) and [EOL FAQ](https://wiki.snapmaker.com/en/Service_Policy/EOL). No comprehensive, maintained replacement distribution was identified in this initial review; this is not an exhaustive audit.

- [farshidmirza/Snapmaker2-Controller-klipper](https://github.com/farshidmirza/Snapmaker2-Controller-klipper): experimental GD32/Klipper scaffold, QEMU emulation work; not a complete compatible distribution. Evaluate emulation approach and collaborate where appropriate.
- [brvdboss/Snapmaker2-Controller](https://github.com/brvdboss/Snapmaker2-Controller): individual improvements worth comparing with upstream, including a [laser stop-path fix](https://github.com/brvdboss/Snapmaker2-Controller/commit/12c89a8ee99a712360e08004cfa645c3bc27a841). Determine whether already integrated before carrying any patch forward.
- [theDude's custom firmware notes](https://forum.snapmaker.com/t/snapmaker-2-0-custom-firmware/41549): printhead customization and build experience.
- [DIY CAN enclosure controller](https://forum.snapmaker.com/t/diy-enclosure-controller-prototype-on-arduino/22094): community precedent for an accessory module.
- [PCB milling/tool-change discussion](https://forum.snapmaker.com/t/making-pcb-using-sm-cnc-work-origin-and-changing-tool-bits/32084): original workflow pain point.

Review other forks, branches and historical issues before developing duplicate fixes. Do not represent the project as affiliated with Snapmaker.

## System architecture

- **Controller:** authoritative motion, limits, interlocks, probing, tool offsets, pause/stop and safe job execution.
- **SnapModule:** universal ESP32-S3 accessory with protected sensor inputs, external CAN transceiver, USB-C diagnostics, local Wi-Fi setup, and a factory-compatible cable. Wi-Fi is not a motion-stop channel.
- **SnapPrecision:** software personality for fixed tool setter, removable surface probe, later XYZ probe / reference artifact; physical switches and contact sensing first.
- **Optical scanner / machine calibration:** stock 10W laser camera + existing H2C Vision Encoder plate first; stock 10W autofocus point triangulation for experimental Z surface mapping, with the stock 1.6W camera for comparison; verified XY/Z references and report-only maps. After the stock software gate, evaluate the owner's preferred transferable camera sidecar on toolhead-specific brackets (narrow carriage clearance) against a permanent independent X/Z-carriage camera for precision registration across head swaps; a fixed enclosure camera is optional for global view and a dedicated projector head is deferred. No new camera purchases, CAN changes or firmware dependency for first trials unless safe stock capture proves unavailable.
- **CNC Workbench:** initially a small PC companion over existing USB serial G-code, with read-only diagnostics, job orchestration, CAM import and visualization. Use KiCad and pcb2gcode or other existing free CAM engines; do not rewrite CAD/CAM.
- **Touchscreen:** preserve existing SSTP protocol and stock app behavior. Later integrate a native calibration workflow only after source licensing, build/install and recovery questions are resolved.

### Source findings and risks

Controller reference: upstream commit [314c167](https://github.com/Snapmaker/Snapmaker2-Controller/tree/314c167b0a1ce331d867b10abd32e00908e4aa9c). Module and screen references: verify exact revision identities and installed compatibility at kickoff.

- [Hardware link](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/docs/Hardware-Link.md): separate USB/UART G-code, HMI/SSTP, CAN and dedicated motion/power signals. CAN is not the entire real-time motion interface.
- [CAN host](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/snapmaker/src/module/can_host.cpp) and [module base](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/snapmaker/src/module/module_base.h): startup discovery on two CAN channels, module identity/function enumeration, priority-based dynamically assigned message IDs. Unknown modules are detected but not initialized in the normal discovery path. Do not assume plug-and-play on stock firmware or enable arbitrary modules.
- [Module calibrator](https://github.com/Snapmaker/Snapmaker2-Modules/blob/main/Marlin/src/module/calibrator.cpp): switch-reporting module implementation; controller also reserves a CNC tool-setting ID. These are leads, not proof of stock support; module-side calibrator ID and controller reserved ID differ.
- [G38 implementation](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/Marlin/src/gcode/probe/G38.cpp), [endstops](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/Marlin/src/module/endstops.cpp): G38 enabled in public configuration; relevant Snapmaker-specific probe path uses printer toolhead state. CNC-specific sensor selection and error handling need work. Investigate apparent second-pass trigger latch behavior; test first-hit/second-miss, already-triggered, no-hit and stale data before motion qualification.
- [G-code dispatcher](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/Marlin/src/gcode/gcode.cpp): G53–G59 and G92 available in source; M6 CNC workflow absent in reviewed dispatcher. Confirm installed implementation before relying on it.
- [200W head](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/snapmaker/src/module/toolhead_cnc_200w.cpp): RPM/status and sensor telemetry (current, voltage, temperatures) available at controller. Freshness and actual response timing need measurement.
- [System service](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/snapmaker/src/service/system.cpp) and [HMI handler](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/snapmaker/src/hmi/event_handler.cpp): existing ordinary CNC resume can restore spindle power; do not reuse that behavior blindly during tool change.
- [FabScreen](https://github.com/Snapmaker/Snapmaker-SM2-Screen-App): source and Gradle build/signing instructions available; no build, installation, license clearance or recovery demonstrated.
- [Factory CAN hub](https://shop.snapmaker.com/products/snapmaker-2-0-can-hub): intended for four-pin Add-on 3 / supported enclosure converter ports, not heated-bed port. Verify cable pinout, voltage, current budget, bus rates, grounding and termination physically; never assume wire colors or connect an ESP32 directly to CAN or machine supply.

## Milestones and acceptance gates

### M0 — Stock baseline (first priority)
- [ ] Inventory A350 revision, controller/module/screen versions, 200W spindle, owner-confirmed 1.6W, 10W and 40W laser modules, rotary and enclosure/accessories actually present.
- [ ] Archive factory packages, hashes, source revisions, tools and exact build/package steps; determine proven recovery/downgrade route.
- [ ] Reproduce stock controller and module builds. Record differences from deployed binaries; no claim of bit-for-bit identity without evidence.
- [ ] Build screen only if permitted; investigate installer signing and recovery without installing.
- [ ] Establish automated build checks and baseline test records. No firmware flash.

**Gate:** baseline documented; recovery plan reviewed; unknowns explicit.

### M0A — Machine calibration software first (early priority; parallel with M1 after baseline inventory)

**Owner decision:** get the stock 10W calibration software working before building any additional hardware. Start with offline acquisition/transform/report tests, then 10W camera and H2C plate, then stock optical Z characterization. See [software gate and future tool-offset station](SNAPCNC-TOOL-OFFSET-CALIBRATION.md). No sidecar, permanent bracket, station or scanner purchases/build until evidence and owner review; verified references may be necessary for absolute metric accuracy.

- [ ] Measure H2C Vision Encoder plate footprint and obtain bench images; establish whether optical features and reference spacing are independently verifiable. Reuse plate intact, not as sole proof of absolute accuracy.
- [ ] **Use existing 10W laser camera first**, with 1.6W camera as comparison. Inspect Luban's Wi-Fi photo request/retrieval path; obtain individual frames with verified position/capture pairing. Establish safe attended, non-emitting operation, no stock burn-pattern calibration on the H2C plate; verify compatibility and clearances before movement. Nominal $0 incremental camera budget; independent metric references may be needed.
- [ ] Record XY repeatability, reversal hysteresis, homing variation, scale/squareness and spatial residuals. Use independently verified artifacts for absolute accuracy, held-out points, and uncertainty reporting.
- [ ] Produce baseline and report-only candidate correction map; no firmware change or applied motion compensation. Calibration can reveal limits without promising correction.
- [ ] Characterize 10W and 1.6W remount repeatability. After the software gate, survey clearances; prefer exploring transferable USB camera sidecar on repeatable toolhead-specific mounts due to narrow X plate, with a permanent X/Z carriage camera as alternate. Design a future station with optical fiducial, replaceable laser witness coupon, precision bore and Z tool setter; independently survey references and qualify per-tool offsets. Optional stationary enclosure camera for full-bed overview. Later add one/two low-power line projectors, independent Z references, rotary alignment and camera-to-tool offset measurement as qualified extensions. Keep the contact PCB probe and tool setter on the critical path.

- [ ] **Stock optical Z and cold head-transfer extension:** verify the existing 10W material thickness API on independently characterized matte surfaces; store a workpiece-relative height map and qualify re-registration after the required unplugged 10W → 40W swap before attempting focus compensation. See [pinned source findings, API inventory and cold-transfer protocol](SNAPCNC-STOCK-OPTICS-TOOL-TRANSFER.md). Never reuse prior live machine coordinates after power loss. Defer new depth optics until the stock system's limits are measured.

**Gate:** C0/C1 baseline evidence and declared uncertainty; no absolute accuracy claim without independent reference. See [scanner and calibration specification](SNAPCNC-SCANNER-CALIBRATION.md). Do not delay the PCB deliverable for full rotary scan/mesh development.

### M1 — USB and CAN observation
- [ ] Read-only PC diagnostics: identify machine, versions, position, statuses and available spindle telemetry.
- [ ] Passive, isolated listen-only CAN capture on verified accessory interface; no active frames, no hot-plug assumptions, no added termination without measured need.
- [ ] Capture startup enumeration and normal attended operations. Decode messages against both source trees; document payload units, arbitration priority, freshness and fault states.
- [ ] Create protocol fixtures, offline parser tests and a small emulator; distinguish mock behavior from physical evidence.

**Gate:** validated decoder and read-only diagnostics; no effect on stock operation.

### M2 — SnapModule and native CNC Z probe
- [ ] Bench prototype external supply first; ESP32-S3, protected CAN PHY, verified power conversion, protected contact inputs, USB diagnostics; safe boot/listen-only default, watchdog and fault reporting.
- [ ] Native accessory discovery with explicit supported identity and capabilities; retain stock device behavior and priority handling. Detect lost module and stale/duplicate states.
- [ ] CNC G38 source integration; initially Z-only, bounded approach, explicit feedrate, confirmed spindle stopped, configurable retract/safe travel, no automatic retry.
- [ ] Qualify simulated trigger timing, disconnect, missing/reversed/stuck sensors, CAN congestion, stale messages, repeated contact and abort. Test overshoot with compliant sacrificial reference under attended supervision.
- [ ] Measure repeatability/accuracy with independent reference; 0.01 mm repeatability is a proposed target, not a claim.

**Gate:** independent qualification; no motion if probe health or controller state is unknown. Preserve hardware emergency stop and all existing interlocks. CAN probing is not a substitute for an emergency stop.

### M3 — Tool changes and surface mapping
- [ ] Fixed compliant tool setter at calibrated machine position, safe change location and tool-length offset calculation that preserves X/Y work origin.
- [ ] Explicit M6 state machine: drain planner; stop spindle and require fresh zero-RPM/status; park safely; operator changes tool; confirm; probe; validate new length; explicit resume authorization. No stale queued motion, automatic spindle restart or silent recovery after abort/disconnect/reset.
- [ ] CNC mesh mapping on an electrically continuous blank before isolation milling; bounded interpolation, validated coordinates, clearance and map invalidation on stock/setup changes.
- [ ] CAM import with unit, coordinate, travel, tool and spindle validation; dry-run with no cutting, then sacrificial part.
- [ ] Standalone USB/screen flow deferred until PC-controlled workflow and UI compatibility proven.

**Gate:** repeated attended tool changes, preserved X/Y origin, validated Z offsets and mesh; pause/stop/door/estop/fault regression pass in all applicable modes.

### M4 — PCB manufacturing acceptance
- [ ] Test coupon: trace widths, isolation gaps, drilling, alignment and outline. Characterize spindle runout, fixturing, height variation and achieved accuracy.
- [ ] Prefer single-sided FR-1, suitable dust extraction and eye protection; avoid fiberglass milling dust; use PCB engraving bit, drills and end mill.
- [ ] KiCad -> Gerber/Excellon -> validated pcb2gcode -> A350. Start with breakout modules and generous trace clearances, no unnecessary fine pitch.
- [ ] AstroFlat prototype: 24 x 24 inch wall panel, continuous-current LED regulation, ESP32/DAC, optional multiple current ranges and optical feedback. Inspect actual LED strings and voltage before driver design; use external rated supply, low-voltage electronics and verify thermal limits.
- [ ] Check board continuity/isolation before power; measure current/brightness range, flicker, flat uniformity, stability and camera calibration against existing Flip-Flat. Target no ND sheets, not guaranteed.
- [ ] Document manufacturing settings, drawings, BOM, failures and measured evidence. A professional PCB fabrication service remains a fallback for final boards.

**Gate:** repeatable coupon and at least one working, validated circuit board; no production claims from an unqualified prototype.

### M5 — Productization and broader distribution (deferred)
- Extend qualified shared calibration into laser focus compensation on measured opaque surfaces, camera-assisted registration, rotary scanning and scan-to-H2C reproduction. First show a non-emitting, re-registered 40W path following a stock 10W surface map across a cold swap. Transparent/glossy material measurement and engraving compatibility require separate qualification.
- Document plug-and-play accessory SDK, versioned protocol and PCB/enclosure design.
- Extend probe routines to XYZ, reference-block calibration, rotary centering; measure benefits before implementing compensation. Review adaptive machining telemetry only after basic CNC reliability.
- Native touchscreen controls if licensing and install/recovery allow; otherwise independently authored companion.
- Review upstream Marlin fixes selectively, with regression tests; no wholesale rebase initially.
- Preserve 3D printing, laser and rotary compatibility and mode-specific safety; support other models only with volunteer hardware qualification.
- Consider stable releases, support policy, contribution guidelines, issue triage and independent QA. Do not claim official support or manufacture a replacement emergency stop.

## Release and safety discipline

Work in separate branches and reviewable patches. No live machine flashing during research. A candidate needs reproducible package, configuration identity, source/licensing manifest, known-good backup/recovery evidence, automated tests and a physical test plan. Qualify offline first, then attended on the A350 with a clear work area and existing safety systems intact. Loss of communication, invalid sensor data, interrupted tool change or power return must fail safely; do not auto-replay motion. No unattended CNC or laser qualification.

## Kickoff checklist (when ready)

1. Confirm exact A350 hardware and firmware versions, preserve factory packages.
2. Audit upstream/fork history, licensing and current bug reports.
3. Reproduce stock builds and document the recovery path.
4. Begin C0/C1 machine calibration using the existing 10W camera and H2C plate; inspect Luban Wi-Fi capture path, compare 1.6W camera and defer camera purchases. Read-only USB diagnostics and passive CAN observation can proceed in parallel. Confirm safe non-emitting stock motion/capture before attended tests.
5. Scope native probe/tool setter and PCB mapping based on measured machine behavior. Expand scanner capability as time permits.

The initial project remains paused pending the owner's go-ahead. This roadmap is a planning record, not an instruction to run or install anything.
