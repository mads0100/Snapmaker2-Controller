"""CI only. Instrument a disposable upstream checkout. No pin writes."""
from pathlib import Path
import shutil

p = Path("Marlin/src/device/bldc_motor.cpp")
s = p.read_text()
start = 'void BldcMotor::BldcHallIrqCallBack(uint8_t line) {'
end = '    p_blcd_motor_dev_->bldc_.stalling_count = 0;'
a,b = s.index(start), s.index(end,s.index(start))+len(end)
body = s[a:b]
assert body.count('unsigned int uwStep = GET_HALL_STATE;')==1
body = body.replace('unsigned int uwStep = GET_HALL_STATE;',
                    'unsigned int uwStep = GET_HALL_STATE;\n    const uint8_t rawHall = uwStep;')
body += """
    // Observe after commutation. Memory only. No external signal.
    const uint32_t now = snapcalMicros();
    const bool active = p_blcd_motor_dev_->BldcGetMotorState() == RUN && bldc_self_test_step == SELF_TEST_IDLE;
    const bool external = line >= 3 && line <= 5;
    for (unsigned d = 0; d < 2; ++d)
        if (snapcalObserver[d].edge(rawHall, now, active, external, d != 0))
            ++snapcalCandidateCount;
"""
shutil.copy(Path(__file__).with_name('observer.h'),p.with_name('observer.h'))
p.write_text(s[:a]+'extern uint32_t snapcalMicros();\n#include "observer.h"\n'+
             'static HallObserver snapcalObserver[2];\nvolatile uint32_t snapcalCandidateCount;\n'+body+s[b:])

p.with_name("snapcal_clock.cpp").write_text('#include <wirish_time.h>\n#include <stdint.h>\nuint32_t snapcalMicros() { return micros(); }\n')
