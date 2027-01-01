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
