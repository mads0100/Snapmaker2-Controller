"""Report-only height following. World coordinates and vertical errors in mm."""
import numpy as np


def height(kind, x, y):
    if kind == 'glass':
        return np.sqrt(40**2-y*y)-40+0*x
    if kind == 'pcb':
        return .42*np.sin(x/19)*np.cos(y/23)+.00011*y*y+.001*x
    raise ValueError('unknown workpiece')


def design(kind):
    if kind == 'glass':
        x = np.linspace(-42,42,601)
        # Draw in unwrapped arc coordinates, then project onto the cylinder.
        arc = 29*np.sin(x*np.pi/21)
        return np.column_stack((x,40*np.sin(arc/40)))
    if kind != 'pcb':
        raise ValueError('unknown workpiece')
    vertices = np.array([[-51,-21],[-32,-21],[-23,-12],[-23,0],
                         [23,0],[32,9],[32,21],[51,21]],float)
    return np.vstack([np.linspace(a,b,int(np.ceil(np.linalg.norm(b-a)/.2)),endpoint=False)
                      for a,b in zip(vertices,vertices[1:])] + [vertices[-1:]])


def interpolate(grid, x, y, points):
    if not np.isfinite(points).all() or np.any(points<[x[0],y[0]]) or np.any(points>[x[-1],y[-1]]):
        raise ValueError('outside sampled area')
    a,b = points.T
    i = np.clip(np.searchsorted(x,a,side='right')-1,0,len(x)-2)
    j = np.clip(np.searchsorted(y,b,side='right')-1,0,len(y)-2)
    u,v = (a-x[i])/(x[i+1]-x[i]), (b-y[j])/(y[j+1]-y[j])
    return ((1-v)*((1-u)*grid[j,i]+u*grid[j,i+1])+
            v*((1-u)*grid[j+1,i]+u*grid[j+1,i+1]))


def simulate(kind, pitch, seed, missing=False):
    if pitch not in (2,5,10):
        raise ValueError('unsupported grid')
    limit = 50 if kind=='glass' else 60
    x = np.arange(-limit,limit+1,pitch)
    y = np.arange(-30,31,pitch)
    grid = height(kind,*np.meshgrid(x,y))
    grid += np.random.default_rng([seed,pitch]).normal(0,.005,grid.shape)
    if missing:
        grid[len(y)//2,len(x)//2] = np.nan
    xy = design(kind)
    z = height(kind,*xy.T)
    measured = interpolate(grid,x,y,xy)
    depth = .10 if kind=='pcb' else 0.
    target = z-depth
    distance = np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.c_[xy,z],axis=0),axis=1))]
    result = dict(pitch=pitch, depth=depth, samples=int(np.isfinite(grid).sum()),
                  blocked=int((~np.isfinite(measured)).sum()))
    if result['blocked']:
        return result
    # Both plans use the same noisy center datum. True surface is evaluation only.
    fixed = np.full_like(z,grid[len(y)//2,len(x)//2]-depth)
    adaptive = measured-depth
    for label,plan in [('fixed',fixed),('adaptive',adaptive)]:
        error = plan-target
        result[label] = dict(rms=float(np.sqrt(np.mean(error**2))),peak=float(abs(error).max()))
    result['points'] = np.c_[xy,z,fixed,adaptive,distance].round(7).tolist()
    return result


def previews(seed, missing):
    return {k:{str(p):simulate(k,p,seed,missing) for p in (2,5,10)}
            for k in ('glass','pcb')}
