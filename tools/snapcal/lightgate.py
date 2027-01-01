"""Virtual crossed light gates. No hardware interface. Units mm."""
import numpy as np


def estimate(edges, tips):
    # edges[pose, axis, side]. No angular information reaches the estimator.
    centers = edges.mean(axis=2)
    widths = edges[:,:,1] - edges[:,:,0]
    if not np.isfinite(edges).all() or (widths<=0).any() or not np.isfinite(tips).all():
        raise ValueError('Invalid crossing')
    result = dict(length=float(np.mean(tips)),diameter=float(widths.max()))
    if len(edges)>1:
        span = np.linalg.norm(centers[:,None]-centers[None,:],axis=2)
        result.update(x=float(centers[:,0].mean()),y=float(centers[:,1].mean()),
                      tir=float(span.max()))
    return result


def compare(seed, truth, phase, flutes):
    rng = np.random.default_rng([seed, 721])
    # Same first pose as camera. The rest are independent unknown orientations.
    angles = np.r_[phase,rng.uniform(0,2*np.pi,47)]
    phi = np.arange(720)*np.pi/360
    projection = np.stack([np.cos(phi), np.sin(phi)])
    r = truth['diameter']/2*(.86+.14*np.cos(flutes*(phi-angles[:,None])))
    widths = (r[:,None,:]*projection).max(axis=2)
    center = [truth['x'],truth['y']] + truth['tir']/2*np.column_stack(
        [np.cos(angles),np.sin(angles)])
    bounds = center[:,:,None]+widths[:,:,None]*np.array([-1,1])
    datum = rng.normal(0,.008,3)
    jitter = rng.normal(0,np.hypot(.005,.008),bounds.shape)
    znoise = rng.normal(0,np.hypot(.005,.008),len(angles))
    results = {}
    for label,scale in [('ideal',0),('nominal',1)]:
        # 5 um position quantization and 4 um inward trigger bias per edge.
        edges = bounds+scale*(datum[None,:2,None]+jitter+[.004,-.004])
        tips = truth['length']+scale*(datum[2]+znoise-.004)
        if scale:
            edges = np.round(edges/.005)*.005
            tips = np.round(tips/.005)*.005
        results[label] = {}
        for n in (1,12,48):
            est = estimate(edges[:n],tips[:n])
            results[label][str(n)] = dict(estimated=est,
                error_um={k:1000*(v-truth[k]) for k,v in est.items()})
    return results
