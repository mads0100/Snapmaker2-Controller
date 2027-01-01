#include <initializer_list>
#include "observer.h"
#include <assert.h>
#include <stdio.h>
int main() {
    const uint8_t seq[] = {2,3,1,5,4,6};
    for (bool reverse : {false,true}) {
        for (unsigned period : {278u,625u}) {
            HallObserver h;
            uint32_t t = 0xfffff000u;
            assert(!h.edge(2,t,true,false));
            assert(!h.edge(2,t,true,false));
            for (unsigned i=0; i<=288; ++i,t+=period) {
                uint8_t s = seq[reverse ? (6-i%6)%6 : i%6];
                assert(h.edge(s,t,true,true,reverse)==(i==144 || i==288));
                assert(!h.edge(s,t,true,true,reverse));
            }
        }
    }
    HallObserver h;
    for (unsigned i=0;i<144;i++) assert(!h.edge(seq[i%6],500*i,true,true));
    assert(h.count==143);
    assert(!h.edge(3,72000,true,true) && h.count==0); // missed state 2
    assert(!h.edge(1,74000,true,true) && h.count==0);
    assert(!h.edge(5,74001,true,true) && h.count==0);
    assert(!h.edge(0,74500,true,true) && !h.previous);
    assert(!h.edge(7,75000,true,true) && !h.previous);
    assert(!h.edge(2,75500,false,true) && !h.previous);
    puts("Hall replay passed");
}
