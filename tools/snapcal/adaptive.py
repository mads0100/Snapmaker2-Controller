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



def route(x, y, masks):
    """Serpentine rows per pass, including travel back for refinement."""
    def sweep(xs,ys,mask,flip):
        out=[]
        for j,row in enumerate(mask):
            cols=xs[row]
            if len(cols):
                if len(out) and abs(out[-1][-1]-cols[-1])<abs(out[-1][-1]-cols[0]):
                    cols = cols[::-1]
                out.extend((int(ys[j]),int(i)) for i in cols)
        return np.array(out)[:,::1 if flip else -1]

    def distance(path):
        return float(np.linalg.norm(np.diff(path,axis=0),axis=1).sum())
    visits = []
    for mask in masks:
        if not mask.any():
            continue
        candidates = []
        for xs,ys,m,flip in [(x,y,mask,False),(y,x,mask.T,True)]:
            v=sweep(xs,ys,m,flip)
            for option in (v,v[::-1]):
                candidates.append(visits+option.tolist())
        visits = min(candidates,key=distance)
    return visits, distance(visits)


def choose(x,y,pilot,xy):
    """Use only the 10 mm pilot and projected design, never unseen heights."""
    from scipy.spatial import cKDTree
    X,Y = np.meshgrid(x,y)
    nearest = cKDTree(xy).query(np.c_[X.ravel(),Y.ravel()])[0].reshape(X.shape)
    # Estimate axial second differences and twist on the coarse lattice.
    if not np.isfinite(pilot).all():
        raise ValueError('incomplete pilot')
    cy,cx = np.gradient(pilot,10.)
    twist = abs(np.gradient(cx,10.,axis=0))
    def dense(curvature):
        scores = abs(curvature)+twist
        return interpolate(scores,x[::5],y[::5],np.c_[X.ravel(),Y.ravel()]).reshape(X.shape)
    sx = dense(np.gradient(cx,10.,axis=1))
    sy = dense(np.gradient(cy,10.,axis=0))
    def axis(a,s):
        return (a % np.where(s>.015,2,np.where(s>.00065,4,6)))==0
    return (nearest<=11) & axis(X,sx) & axis(Y,sy)


def reconstruct(nodes, readings, xy, stencil=None):
    """Weighted local polynomial on actual measurements only."""
    from scipy.spatial import cKDTree
    r,i = cKDTree(nodes).query(xy,k=32) if stencil is None else stencil
    u,v = ((nodes[i]-xy[:,None,:])/10).transpose(2,0,1)
    basis = np.stack([np.ones_like(u),u,v,u*u,u*v,v*v,u**3,u*u*v,u*v*v,v**3],axis=2)
    w = 1/(1+(r/7)**2)
    weights = np.linalg.pinv(basis*w[:,:,None])[:,0,:]*w
    return (weights*readings[i]).sum(axis=1)

def simulate(kind, pitch, seed, missing=False):
    mode = pitch
    smart = mode in ("auto","exact")
    pitch = 2 if smart else pitch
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
    pilot = np.zeros_like(grid,dtype=bool)
    pilot[::5,::5] = True
    if smart and missing:
        return dict(pitch=mode,samples=int(pilot.sum()-1) if mode=="auto" else 0,blocked=len(xy),reason="missing center")
    if mode=="exact":
        # Query XY geometry only. Preserve the dense neighbor order even for ties.
        from scipy.spatial import cKDTree
        nodes = np.stack(np.meshgrid(x,y),axis=-1).reshape(-1,2)
        r,index = cKDTree(nodes).query(xy,k=32)
        keep,remap = np.unique(index.ravel(),return_inverse=True)
        mask = np.zeros_like(pilot)
        mask.ravel()[keep] = True
        mask[len(y)//2,len(x)//2] = True
        visits,travel = route(x,y,[mask])
        measured = reconstruct(nodes[keep], grid.ravel()[keep],xy,(r,remap.reshape(index.shape)))
    elif smart:
        added = choose(x,y,grid[::5,::5],xy) & ~pilot
        visits, travel = route(x,y,[pilot,added])
        readings = np.array([grid[(j-y[0])//2,(i-x[0])//2] for i,j in visits])
        measured = reconstruct(np.array(visits),readings,xy)
    else:
        visits, travel = route(x,y,[np.ones_like(pilot)])
        measured = interpolate(grid,x,y,xy)
    depth = .10 if kind=='pcb' else 0.
    target = z-depth
    distance = np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.c_[xy,z],axis=0),axis=1))]
    result = dict(pitch=mode, depth=depth, samples=len(visits)-int(missing),
                  travel_mm=travel, visits=visits, pilot=int(pilot.sum()) if mode=="auto" else 0,
                  blocked=int((~np.isfinite(measured)).sum()))
    if result['blocked']:
        return result
    if not smart and pitch==2:
        nodes = np.stack(np.meshgrid(x,y),axis=-1).reshape(-1,2)
        residual = reconstruct(nodes,grid.ravel(),xy)-z
        result['same_fit'] = dict(rms=float(np.sqrt(np.mean(residual**2))),
                                  peak=float(abs(residual).max()))
    # Both plans use the same noisy center datum. True surface is evaluation only.
    fixed = np.full_like(z,grid[len(y)//2,len(x)//2]-depth)
    adaptive = measured-depth
    for label,plan in [('fixed',fixed),('adaptive',adaptive)]:
        error = plan-target
        result[label] = dict(rms=float(np.sqrt(np.mean(error**2))),peak=float(abs(error).max()))
    result['points'] = np.c_[xy,z,fixed,adaptive,distance].round(7).tolist()
    return result


def previews(seed, missing):
    return {k:{str(p):simulate(k,p,seed,missing) for p in (2,5,10,"auto","exact")}
            for k in ('glass','pcb')}
