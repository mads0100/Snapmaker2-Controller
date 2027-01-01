"""Reproducible absolute-error summary over paired scenes."""
import json
import numpy as np
from inspection import inspect, TOOLS


def bench(count=20):
    results = {}
    for tool in TOOLS:
        for scene in ('clean','haze','corrected'):
            runs = [inspect(i,tool,scene,(i%5)*20,False) for i in range(count)]
            valid = [r['error_um'] for r in runs if 'estimated' in r]
            if not valid:
                raise ValueError('No measurements')
            xy = [np.hypot(e['x'],e['y']) for e in valid]
            metrics = {k:[abs(e[k]) for e in valid] for k in ('diameter','length','tir')}
            metrics['center'] = xy
            results[tool+'_'+scene] = dict(blocked=count-len(valid), trials=count,
                mean_abs_um={k:round(float(np.mean(v)),2) for k,v in metrics.items()},
                max_abs_um={k:round(float(max(v)),2) for k,v in metrics.items()})
    return results


if __name__ == '__main__':
    print(json.dumps(bench(),indent=2))
