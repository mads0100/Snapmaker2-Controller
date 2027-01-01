# SnapCal station • signal paths and repeatability

Proposed bench plan for the A350. No machine control, electrical changes or unattended motion. Start with the simplest question: after a remount, does the same physical point still land where the software predicts?

## First architecture to test

Use a PC with two independent links. Keep the stock machine interface for status and session identity. Give the station a USB link for commands and data. A stationary camera can run directly on USB. For short exposure synchronization, local hardware owns timing. Wi-Fi, host scheduling and ordinary CAN status do not carry precise exposure timing.

| Path | Proposed role | Constraint |
| --- | --- | --- |
| PC ↔ station | USB serial, session ID, capture ID, timeout, result and faults | Bench simulator first. No host-scheduled microsecond pulses |
| Camera → station | Flash window or exposure-active input | Verify that the whole sensor is exposing and that levels and polarity match |
| Station → light driver | One bounded LED pulse inside one valid window | Default off. No laser control. Test with a dummy load first |
| Station → host | Actual timestamps, frame ID, pulse count, reference quality and raw image | Reject duplicates, late frames or a missing acknowledgment |
| Head ↔ machine | Stock CAN reporting, head identity and state where available | No confirmed stock shaft phase output |
| Optional external phase reference | Station-side optical observation of an existing repeatable feature | Establish one event per turn independently. Avoid altering rotating parts |
| Optional module observer | Count qualified Hall events locally in a disposable build | No verified external output or spare pad. Do not load commutation inputs |

Try stationary images first. They need neither a phase reference nor a strobe. A single snapshot cannot establish spindle axis or runout. Keep any future rotating inspection separate from the static station. If synchronization is required, the camera can be armed first. Accept at most one qualified phase event per valid exposure window and discard frames without one. If the camera has no suitable output, use an externally triggerable camera with characterized timing. No inferred position from arrival time at the PC.

## Shared measurement protocol

1. Use a rigid fixture with uniquely identified references and an independent check artifact. Keep at least three non-collinear check points out of the fit, including a far corner and center. Record geometry, temperature, head ID, tool ID, home epoch, approach, camera settings, raw frames, time and calibration version. Establish scale independently.
2. Take 30 stationary repeats without disturbing anything. Estimate camera and reference noise. Then compare 10 independent rehomes without removing the head, 10 power cycles with the same head, and 10 full power-off remounts. These are pilot sample sizes. Do not count multiple photos of one seating as independent swaps.
3. On each cycle save predictions before refitting. Compare uncorrected, single-station translation, and distributed registration on the same held-out points. Repeated near errors suggest a datum problem. Growth with distance suggests rotation, scale or distortion. Do not substitute fitting residuals for prediction errors.
4. Report signed bias by axis, standard deviation, radial RMS, largest miss, rejection count and per-cycle results. Report Z separately. Preselect tolerances from the intended job, account for measurement uncertainty and do not certify a tail percentile from ten remounts. No automatic compensation.
5. Reject stale sessions, moved references, missing frames, ambiguous IDs, saturation, contamination, failed closure verification and power interruptions. A reconnection creates a fresh session. Never replay an old armed request.

### Laser branch

Use passive head fiducials for routine 10W and 40W registration with emission disabled. Compare predicted XY against independent references in the same fixture frame. The marker-to-beam relationship must be established separately for each head and checked periodically using a compatible rated measurement system or approved enclosed calibration process, never the H2C plate. Until verified, label results housing repeatability only. Log work-plane height since a tilted beam changes XY with Z. No consumable is required for passive checks.

### CNC branch

Start with a stationary reference pin of independently known diameter and stick-out, side silhouette and a stable Z datum. Separate unchanged-tool repeats, reseating in the collet, and remounting the entire head. Compare diameter and stick-out with independent measurements. Add bottom view for XY. Use a separate reference method for spindle runout. A static cutter image does not supply that reference. Retain failures and raw images. Cover optics outside inspection.

## Timing check before hardware

For an illustrative 6 mm cutter at 18,000 RPM, one revolution takes 3.333 ms. Twelve nominal transitions give 278 µs spacing. Tangential speed is 5.65 µm/µs, so a 10 µm motion-blur budget allows about 1.77 µs of effective illumination. A 1 µs timing variation also shifts the apparent edge by up to 5.65 µm between frames. Pulse width and trigger jitter are different errors. Verify pulse shape, delay and jitter on a bench with a synthetic input, logic analyzer and photodiode. Confirm image brightness and reject ambient double images before considering mechanical testing.

## Firmware evidence

[Published module source](https://github.com/Snapmaker/Snapmaker2-Modules/tree/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07) built as genericSTM32F103TB on Ubuntu 22.04 with Python 3.11, PlatformIO 6.1.18, ststm32 20.1.0, Maple 3.10000.201129 and ARM GCC 7.2.1. The workflow pins the upstream commit and PlatformIO, not all resolved packages.

[Stock Linux build](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53109210518) failed on laser_head_20w_40W.h. [Baseline retry](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53109308706) fixed only the filename case to laser_head_20W_40W.h. ELF symbol checks found CncHead200W::HandModule and BldcMotor::BldcHallIrqCallBack. Baseline 84,672 bytes flash, 10,440 bytes RAM. Binary SHA-256 cff637b49e81ed42f316102790091cfbcb8765ca3a1e49ab5bcf9f620c06398b for that run. This is a multi-module application, not proof of installed board compatibility.

[PB3, PB4 and PB5](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/device/bldc_motor.cpp#L61-L75) are internal inputs, not an external connector assignment. The [driver](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/device/bldc_motor.cpp#L653-L721) reads a three-bit state. Initialization also calls the handler twice with line zero. The [observer](hall/observer.h) ignores duplicates, resets on bad timing or sequence and counts one candidate per 144 accepted transitions (12 nominal motor revolutions). It tests a repeated phase, not 12 distinct views. Its 200–850 µs range is an illustrative filter. A missing whole cycle, phase aliasing, a change of rotor-to-tool relationship or Hall spacing errors can invalidate inferred phase. No verified once-per-turn index. The [host replay](hall/replay.cpp) covers both directions, startup, timer rollover, invalid states and timing faults.

[Instrumented build and replay passed](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53112437852). The [CI-only patch](hall/instrument.py) isolates the Maple clock API in a separate translation unit to avoid STM32 macro collisions. ELF contains snapcalCandidateCount in RAM. Instrumented use is 84,976 bytes flash and 10,464 bytes RAM (+304 and +24). No output pin, CAN command or camera is driven by the observer. No firmware flashed. Execution time, interrupt priority effects, installed revision and electrical access are unverified. Do not deploy this experimental build.


## 2027-01-01 offline review: architecture decision and qualification gates

Read this together with [DASHBOARD.md](DASHBOARD.md), particularly its corner-station and optical-tool experiments. Verified the successful [instrumented CI run](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53112437852) again: all steps passed, including host replay and STM32 linking. No new firmware was built or deployed in this review.

### Signal architecture: separate machine state from metrology timing

Prefer a USB-connected independent station. The PC coordinates sessions and images; the station owns the local timing. The A350's documented USB/UART link is for G-code and the CNC module's CAN link is for discovery/control ([manufacturer hardware architecture](https://github.com/Snapmaker/Snapmaker2-Controller/blob/main/docs/Hardware-Link.md)). Do not send machine commands in this offline phase. Do not assume a spare toolhead conductor: the manufacturer requires a boosted cable for the 200W module ([compatibility FAQ](https://wiki2.snapmaker.com/en/FAQ/Modules_Accessories_Materials/200W_CNC_Module)); for the 40W the cable uses the Toolhead and Addon1 ports ([connection guide](https://wiki2.snapmaker.com/en/Snapmaker_2/troubleshooting/40w_not_recognized)). No verified spare pin or connector electrical drawing was found.

- Station v0: rigid fixture, stationary USB camera, diffuse backlight, independent reference artifacts. No electrical connection to the head, and no timing MCU is required for stationary imaging.
- Station v1: USB microcontroller (RP2040/Pico PIO is preferred for deterministic edge-to-pulse logic; ESP32-S3 RMT is a viable pulse/capture alternative). [RP2040 hardware API](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html); [ESP32-S3 RMT API](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-reference/peripherals/rmt.html). RMT pulse resolution alone does not establish trigger-to-light jitter; measure the entire path. USB handles requests and timestamped results, not edge scheduling.
- Phase input: prefer an independent optical pickup observing an existing once-per-revolution feature, if such a feature is accessible and demonstrably unique. Do not attach improvised targets to the rotating assembly. Confirm one pulse per mechanical turn independently; absence of a usable feature is a blocker, not permission to modify the spindle. Optional isolated, buffered digital input from the module later, only after board/pad verification, signal integrity and motor-control timing qualification. Do not tap the commutation Hall inputs for v1.
- Camera interface: use a global-shutter camera with actual documented exposure-active output (or an external trigger with characterized latency), not just a nominal USB frame rate. [Basler line-source documentation](https://docs.baslerweb.com/line-source) describes exposure/flash-window outputs and propagation delay. A suitable exact camera and electrical levels remain unselected. Camera output -> level-compatible isolated receiver -> local phase/one-shot logic -> rated LED driver; camera data -> PC. Photodiode feedback is independent of the commanded pulse. The driver is normally off and bounded independently of host software. A hardware window gate should suppress or clip light on window loss; account for the camera's output propagation delay relative to the true exposure, and reject clipped pulses. This is LED illumination only, never a processing-laser signal.
- Session contract: fresh session nonce, monotonic capture ID, expiration, exactly one fresh exposure window, at most one pulse, photodiode confirmation, frame identity, actual timestamps and quality flags. Reject expired/stale/duplicate frames. After reset/disconnect, sample actual input levels and require a new low-to-high exposure transition; do not assume a signal is low just because software reset. Host must discard out-of-session results. Faults never cause automatic rearm. A camera stuck high or a missing edge must not produce light.

### CAN is verified for status, not phase

Re-read pinned upstream module source at a2fefd5c127ecf9e4158c594ab6ff1e874c32a07. [ReportMotorState](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/module/cnc_head_200w.cpp#L40-L70) packs RPM, exception/state, direction, PID state, self-test state and power into eight bytes. [Loop](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/module/cnc_head_200w.cpp#L432-L450) reports at nominal 500 ms or an explicit report flag. [Registry](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/registry/route.cpp#L124-L136) has no shaft-angle or phase-trigger function. The self-test handler initiates an active motor diagnostic, not passive phase telemetry; exclude it. [HAL CAN init](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/HAL/hal_can.cpp) selects 500 kbit/s.

At 18 krpm, two configured pole pairs and six transitions per electrical cycle imply 3,600 edges/s (278 us between nominal edges). A standard 11-bit CAN frame with eight data bytes needs at least 111 bit times including intermission, or 222 us at that bitrate, before stuffing/arbitration/retries. Streaming one such message per edge would consume about 80% of the bus in the optimistic case, before existing traffic. The stock 500 ms report spans 150 mechanical turns at that speed. Neither stock RPM nor CAN arrival timestamps can drive a microsecond strobe. If future native integration is useful, report low-rate timestamped diagnostics and keep the phase-to-light path local. No CAN transmission, live capture or bus loading was attempted. A physically isolated listen-only receiver might be useful later for logging if connector, topology, levels and termination are verified; it is not needed for v0.

The RAM-only Hall observer is a compile proof, not a timing proof. [EXTI configuration](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/Marlin/src/HAL/hal_exti.cpp) sets highest interrupt priority, and [Maple micros](https://github.com/Snapmaker/Snapmaker2-Modules/blob/a2fefd5c127ecf9e4158c594ab6ff1e874c32a07/snapmaker/lib/STM32F1/cores/maple/wirish_time.h) combines SysTick uptime and counter. At a tick boundary, a pending lower-priority SysTick may make this clock unreliable inside a Hall ISR. Verify with a free-running hardware timer or cycle counter, account for rollover, and measure worst-case ISR duration/commutation timing versus stock before any deployment. Do not infer that +304 flash bytes means negligible execution latency. Reset observer on stop, fault, direction change and session loss, not merely on the next received edge.

### Strobe phase and observability

One pulse every 144 Hall transitions intentionally repeats a relative phase; it does not yield 12 independent angular views. Two electrical cycles per mechanical revolution mean even perfect Hall decoding has a 180-degree alias without an independent mechanical index. Missing a whole electrical cycle can evade a state-adjacency check. A direct image-based or independent once-per-turn reference is preferred. If it is found, 12 distinct phase bins are spaced 30 degrees (278 us at 18 krpm), 48 bins 7.5 degrees (69.4 us). These are delay targets, not proof of actual angle. For time-based interpolation, a 0.1% fractional period prediction error can cause up to 0.36 degrees error near the next index, or 18.85 um at radius 3 mm. At 18 krpm a 1 us flash smears an edge up to 5.65 um; 1 us of jitter independently shifts apparent phase by 0.108 degrees. A nominal 1 us LED pulse and <=0.5 us timing repeatability are illustrative bench goals, not specifications. Measure optical pulse width/shape, brightness, jitter and camera window margin with synthetic edges, dummy load and photodiode before any physical rotating test. Do not operate the spindle in this task.

### Offline error budget and fault tests (executed, not hardware)

NumPy simulation, seed 20270101, 10,000 trials: true eccentricity uniform 0–40 um, unknown initial phase uniform 0–2pi, unknown center Gaussian sigma 50 um, independent image-center noise sigma 5 um. Fit a one-axis silhouette center to intercept + cos(theta) + sin(theta), estimate TIR as twice harmonic amplitude. This is a simple reference-pin model (no flute geometry, phase errors, optics or vibration).

| Sampling | Matrix rank (3 required) | TIR MAE (um) | P95 absolute error (um) |
| --- | ---: | ---: | ---: |
| Same phase x12 | 1 | not identifiable | not identifiable |
| Two antipodal phases x6 | 2 | not identifiable | not identifiable |
| 12 uniform phases | 3 | 3.28 | 7.96 |
| 48 uniform phases | 3 | 1.64 | 3.99 |

Reproduction: construct A = column_stack([ones, cos(theta), sin(theta)]); for each trial x = center + eccentricity*cos(phi+theta) + normal(0,5); coefficients = pinv(A) @ x; TIR = 2*hypot(coefficients[1],coefficients[2]); compare to 2*eccentricity. This suggests 12 genuinely distinct phases are a sensible starting point; repeating one phase cannot estimate full TIR regardless of sharpness. Compare a precision ground reference pin first, not a flute silhouette.

A separate abstract Python event-list test passed 13/13 expected outcomes: normal, duplicate phase (one pulse only), no phase, missing photodiode confirmation, missing frame, duplicate frame, early closing window (clipped pulse rejected), phase before guard, stale session, stuck high before arm, expired request, disconnect before phase and wrong frame ID. Model used a 10 us opening guard, 1 us ideal pulse, 10 ms expiry and exact event order; one frame and one confirmation were required before acceptance. This verifies the illustrative state-machine policy only. It assumes instantaneous gating and reset knowledge, excludes asynchronous races/physical latency and is not actual station firmware. Hardware implementation needs independent expiry/watchdog, fresh input sampling at reset and photodiode pulse-width checks, plus more adversarial tests.

### Repeatability qualification refinement

Use paired A/B/A or A/B/B/A cycles (10W reference, 40W or CNC candidate, return to 10W) to isolate drift from head offset. Randomize approach direction and test order; log fixture, plate orientation, head serial, seating, temperature, home and power epochs. Do not refit until original predictions have been scored. On each cycle check station center plus distributed held-out near/mid/far locations; test Z at separately measured planes. A single corner cannot identify global rotation. Across the dashboard's 417.73 mm diagonal a 0.025-degree angle error gives about 182 um; an illustrative 20 um far-point budget would allow only 0.00274 degrees if rotation were the sole error. Use four separated references as the first distributed baseline, then compare additional check points. Do not declare a fixture's printed nominal dimensions its ground truth.

Laser 10W/40W: manufacturer confirms the [40W has no built-in camera](https://wiki2.snapmaker.com/en/FAQ/Modules_Accessories_Materials/40W_Laser_Module). Use the same external passive registration camera for both. Separate housing/fiducial pose, independently established marker-to-beam transform, and focus/work-plane height. Passive images cannot prove optical alignment or beam focus. A future approved enclosed beam-reference procedure with rated equipment is a separate qualification gate, not part of this task. No laser emission or H2C plate exposure.

CNC: distinguish collet reseat from head remount, tool length relative to a fixed independently measured Z datum from tool stick-out, and static projected width from true cutting diameter. Start with certified or independently measured straight reference pin; compare static silhouette and an independent gauge/indicator reference (future manual, powered-off test only). Evaluate actual cutting-tool geometry separately. A stationary frame is valuable for length and gross diameter, but never certify runout from a single pose. Retain raw frames and reject glare, attached debris, lost fiducial, unstable scale and clipped outlines.

For pilot runs use 30 unchanged-frame repeats and 10 independent cycles per condition. Report uncertainty, per-cycle maxima, signed bias, radial RMS and rejection count. Do not equate no failures in ten swaps with proven reliability: with independent identical Bernoulli trials, the one-sided exact 95% upper failure probability for 0/10 is 25.89%; for 0/30 it is 9.50%, 0/59 is 4.95%. Correlated swaps invalidate that inference. These figures were calculated as 1 - 0.05^(1/n). Select tolerances from actual jobs and account for independent reference uncertainty before declaring pass. No automatic offsets or motion.

**Recommendation:** build the passive, independent USB station first; qualify scale, Z datum and cross-bed predictions before adding the optical index and local LED timing. Defer modified module firmware and CAN integration unless a demonstrated requirement cannot be met externally. This protects the A350 and gives both laser and CNC the same measurement infrastructure. Remaining gates: actual station geometry and field of view, camera electrical interface, unique accessible phase feature, real optical timing and actual swap/beam repeatability. This review was source inspection and synthetic computation only; no machine connection, commands, purchases, flashing, releases or hardware operation.


## 2027-01-01 second review: simplify the phase requirement and quantify drift

Re-read STATION-TEST and DASHBOARD, verified [instrumented build job](https://github.com/mads0100/Snapmaker2-Controller/actions/runs/53112437852) all steps successful, and re-read the pinned upstream CAN registry, 8-byte motor status report, 500 ms loop and two-pole-pair constant. No new firmware build. No new evidence of an exposed Hall pin or stock angular command. The recommendation remains independent USB camera/station with no head modification.

### Three metrology modes, not one complicated trigger system

1. Static: camera and continuous diffuse LED, no timing controller required. Reference pin and stationary head markers establish length, gross diameter, fiducial pose and uncertainty. Use a rigid fixture and separately calibrated scale in the actual object plane.
2. Index-free exploratory dynamic measurement: if a future guarded rotating inspection is separately approved, local station could schedule one brief LED pulse in each fresh camera exposure with deliberately varied timing; PC sees images and timestamps. No communication to the spindle is needed for this mode. An estimate of a circular reference-pin orbit is possible from random angular samples, but only under verified sampling assumptions. Do not accept it as certified runout or absolute phase, and never infer angle from the stock RPM report. A fixed frame rate may alias the spindle (at 18 krpm and 30 fps, exactly ten turns per frame); deliberately varied delays reduce but do not prove removal of aliasing. Never attach an improvised rotating target. A future powered-off, independently indexed manual reference measurement can validate the optical method without active spindle control.
3. Indexed: for flute-specific geometry, true angular bins, phase-resolved runout or comparison across restarts, a verified mechanical once-per-turn index remains mandatory. The two-electrical-cycle Hall alias and lack of an output pin remain blockers. Prefer a station-side non-contact reference; if unavailable, do not silently substitute Hall counts as mechanical angle.

[Basler Line Source](https://docs.baslerweb.com/line-source) confirms that on global-shutter models Flash Window may be absent or equivalent to Exposure Active. Select by documented actual I/O, exposure timing and electrical levels, not merely sensor type. RP2040 [PIO API](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html) provides deterministic local I/O; it does not guarantee camera or LED latency. For the index-free mode the local timing source replaces the optical phase input, but the same fresh exposure, hardware pulse bound, optical confirmation, expiration and no-rearm policy applies. Keep power and signal paths independent of the toolhead cable; no CAN traffic needed.

### New synthetic tests (executed locally)

NumPy default_rng seed 20270102, 10,000 trials per condition. For a circular reference-pin orbit with eccentricity r, draw n independent uniform angles over 0..2pi and two independent 5 um Gaussian centroid errors per frame. Compute estimated TIR = 2 sqrt(max(0, sample_var(x) + sample_var(y) - 50 um^2)), using ddof=1. The noise variance is assumed perfectly known from stationary frames; no actual camera noise, phase coverage, lens model or vibration is measured. This estimator estimates a second moment, not a general maximum/minimum flute profile.

| True TIR um | Random samples | MAE um | P95 absolute error um |
| ---: | ---: | ---: | ---: |
| 10 | 12 | 3.77 | 10.00 |
| 10 | 48 | 1.72 | 4.32 |
| 10 | 120 | 1.05 | 2.57 |
| 40 | 12 | 2.83 | 7.02 |
| 40 | 48 | 1.25 | 3.08 |
| 40 | 120 | 0.77 | 1.90 |
| 80 | 12 | 3.59 | 9.08 |
| 80 | 48 | 1.34 | 3.32 |
| 80 | 120 | 0.77 | 1.88 |

Fault stress: true 40 um TIR, 120 samples but angular span restricted to 0, 0.1, 1, or 2pi radians (uniform within span). Mean indicated TIR respectively 1.74, 1.88, 11.27, 39.99 um. This is a dangerous false-low measurement, not an accuracy improvement. A narrow measured orbit could be genuine low runout or aliasing; the images alone cannot prove coverage when phase is unobserved. Do not publish an unindexed result as a pass. For a future reference-pin validation compare independent angular reference and multiple capture timing schedules; insufficient coverage or disagreement yields UNKNOWN, not zero runout.

Drift test, continuing the same RNG: one-axis true B-minus-A offset 30 um, independent reading noise sigma 5 um, drift 10 um per equally spaced step, optionally quadratic term 2 um per step squared. Estimate mean(B)-mean(A). Results:

| Sequence | Bias linear um | RMS linear um | Bias with curvature um | RMS with curvature um |
| --- | ---: | ---: | ---: | ---: |
| AB | 10.01 | 12.29 | 12.01 | 13.92 |
| ABA | 0.04 | 6.22 | -2.00 | 6.46 |
| ABBA | -0.06 | 5.03 | -4.02 | 6.41 |

ABA and ABBA cancel linear drift under equal timing, not arbitrary thermal drift. Use time-weighted interpolation of reference observations for unequal times; record timestamps, alternate ABBA/BAAB, inspect reference closure and include independent fixed-datum readings. Repeated B images are not independent remounts unless B was actually reseated. Preserve the separate rehome/power/remount groups and report per-cycle errors. These simulations do not predict real A350 repeatability.

### Optics and mechanical loading: new qualification gates

The [manufacturer laser specifications](https://wiki2.snapmaker.com/en/general/manual/technical_specifications_of_laser_module) give masses of 0.63 kg (10W) and 1.26 kg (40W), different housings, and different focus workflows. Therefore head-specific structural sag, cable load, tilt, approach direction, and work-plane Z may change after swaps; a passive corner fiducial cannot separate these effects across the bed. Keep head-specific geometry and weight conditions in the record; validate at distributed held-out points and two independently measured heights. Do not assume a camera-to-beam transform transfers across heads or heights.

An illustrative pinhole lens at 100 mm object distance measures a 6 mm pin calibrated at that distance as about 5.970 mm if the pin moves 0.5 mm farther away: a ~30 um scale error before pixel noise. [Edmund Optics telecentricity](https://www.edmundoptics.com/knowledge-center/video/eo-imaging-lab/eo-imaging-lab-telecentricity) explains why object-space telecentric optics reduce perspective-related magnification variation over their rated range. Do not buy anything yet: first assess a fixed ordinary lens with a reference pin and known depth offsets. For example, a 20 mm horizontal field over 1920 pixels is 10.42 um/pixel; 5 um edge precision would require verified subpixel performance, not merely nominal resolution. Require an independent gauge, in-plane scale and multi-depth check before choosing a lens.

**Next design decision:** use a removable fixed side-view backlit station and passive fiducials as the first prototype. Bottom view and timing I/O are optional expansion points. Implement report-only uncertainty, explicit UNKNOWN and raw-image/session provenance before considering compensation. The simulation above is independent of the existing dashboard models; no hardware data were acquired. No machine connection, commands, laser emission, spindle operation, flashing, purchases, releases or external messages.
