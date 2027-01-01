"""Paired clean inspection, with no spindle positioning commands."""
import numpy as np
from inspection import inspect, TOOLS

if __name__ == '__main__':
    for tool in TOOLS:
        runs = [inspect(i,tool,'clean',i%5*20,False) for i in range(20)]
        for method in ['camera1','camera12','1','12','48']:
            rows = []
            for r in runs:
                e = (r['stopped_camera'] if method=='camera1' else r['estimated']
                     if method=='camera12' else r['gates']['nominal'][method]['estimated'])
                d = {k:1000*abs(v-r['truth'][k]) for k,v in e.items()}
                rows.append([d['diameter'],d['length']]+
                            ([np.hypot(d['x'],d['y']),d['tir']] if 'x' in d else []))
            print(tool,method,'mean absolute um D L [XY TIR]',np.mean(rows,axis=0).round(2),flush=True)
