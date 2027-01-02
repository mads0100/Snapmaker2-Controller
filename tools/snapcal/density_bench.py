"""Paired density benchmark. Times are estimates, never machine telemetry."""
import numpy as np
from adaptive import simulate


def seconds(plan, dwell_ms=150, speed=40):
    if plan['blocked'] or not np.isfinite([dwell_ms,speed]).all() or dwell_ms<0 or speed<=0:
        raise ValueError('Invalid scan')
    return plan['samples']*dwell_ms/1000 + plan['travel_mm']/speed


def benchmark(kind, count=100):
    results = []
    matched = []
    for seed in range(count):
        b = simulate(kind,2,seed)
        a = simulate(kind,'auto',seed)
        e = simulate(kind,"exact",seed)
        for m in ("rms","peak"):
            np.testing.assert_allclose(e["adaptive"][m],b["same_fit"][m],rtol=0,atol=1e-12)
        matched.append([b["same_fit"][m]*1000 for m in ("rms","peak")])
        results.append([seconds(b),seconds(a),a['samples'],
                        *[1000*r['adaptive'][m] for r in (b,a) for m in ('rms','peak')]])
    rows = np.array(results)
    ok = (rows[:,5:]<=rows[:,3:5]).all(axis=1)
    print('Dense cubic means and paired passes',np.mean(matched,axis=0), (rows[:,5:]<=matched).all(axis=1).sum())
    print(kind,'mean seconds (grid/auto), auto samples, mean RMS/peak um (grid then auto)')
    print(rows.mean(axis=0).round(3), 'both no worse',ok.sum(),'/',count,
          'misses',np.where(~ok)[0].tolist())


if __name__ == '__main__':
    for part in ('glass','pcb'):
        benchmark(part)
        for pitch in (2,'exact','auto'):
            p = simulate(part,pitch,42)
            print('seed 42',pitch,seconds(p),p['samples'],p['adaptive'])
