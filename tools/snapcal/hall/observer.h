#pragma once
#include <stdint.h>

// Bench only. Call on raw physical edges, never on initial state reads.
// Retrigger the same relative sector after 2*turns electrical cycles.
struct HallObserver {
    uint32_t last_us = 0;
    uint16_t count = 0;
    uint8_t previous = 0;

    void reset() { previous = 0; count = 0; }

    bool edge(uint8_t raw, uint32_t us, bool running, bool physical,
              bool reverse = false) {
        static const uint8_t next[] = {0,5,3,1,6,4,2,0};
        if (!running || !physical || raw < 1 || raw > 6) {
            reset();
            return false;
        }
        if (!previous) {
            previous = raw;
            last_us = us;
            return false;
        }
        if (raw == previous) return false;
        uint32_t dt = us - last_us;
        bool adjacent = reverse ? next[raw] == previous : next[previous] == raw;
        previous = raw;
        last_us = us;
        if (!adjacent || dt < 200 || dt > 850) {
            count = 0;
            return false;
        }
        // 12 turns between requests, 11.1 to 25 Hz at 8 to 18 krpm.
        if (++count < 144) return false;
        count = 0;
        return true;
    }
};
