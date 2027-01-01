"""Paired Monte Carlo registration trials in the original 10W frame (mm)."""
import numpy as np

REF = np.array([[-100,-100],[100,-100],[100,100],[-100,100],
                [-100,0],[100,0],[0,100],[0,-100]], float)
CHECK = np.array([(x,y) for x in range(-90,91,30) for y in range(-90,91,30)])
CENTER = [150,160]


def fit(x, y):
    """Least squares planar rigid fit, complex numbers encode XY."""
    a = x - x.mean()
    if len(x) < 3 or np.linalg.matrix_rank(np.column_stack((a.real,a.imag))) < 2:
        raise ValueError("Need distributed references")
    cross = (a.conj() * y).sum(axis=1, keepdims=True)
    if not np.isfinite(cross).all() or (abs(cross) < 1e-10).any():
        raise ValueError("Invalid observations")
    r = cross / abs(cross)
    return r, y.mean(axis=1, keepdims=True) - r*x.mean()


def trials(seed, n=1000):
    rng = np.random.default_rng(seed)

    def noise(sd, width=1):
        return sd*(rng.normal(size=(n,width))+1j*rng.normal(size=(n,width)))

    def report(delta):
        err = abs(delta)
        rms = np.sqrt(np.mean(err**2, axis=1))
        return dict(rms=float(np.sqrt(np.mean(err**2))),
                    p95=float(np.percentile(rms,95)), worst=float(err.max()),
                    first=np.stack((delta[0].real,delta[0].imag),axis=1).tolist())

    x = REF @ [1,1j]
    q = CHECK @ [1,1j]
    home = noise(.025)-noise(.025)
    rotation = np.exp(1j*np.deg2rad(rng.normal(0,.025,(n,1))))
    marks = rotation*x + home + noise(.010,8)
    seating = noise(1)
    read = noise(1,8)
    repeat = noise(.005,len(q))
    check_noise = noise(.005,81)
    station_read = noise(1)
    out = dict(count=n, checks=(CHECK+CENTER).tolist(), refs=(REF+CENTER).tolist(),
               units="mm", heads={})
    for head, mount, measurement in [('40W',.10,.030),('CNC',.15,.015)]:
        shift = home + mount*seating
        observed = rotation*x + shift + measurement*read

        def evaluate(r, t):
            command = (q-t)/r
            return report(rotation*command + shift + repeat - q)

        results = dict(raw=evaluate(1,0), mount=mount, measurement=measurement)
        for k in (3,4,8):
            results[str(k)] = dict(
                bed=evaluate(*fit(x[:k], marks[:,:k])),
                tool=evaluate(*fit(x[:k], observed[:,:k])))
        results['station'] = {}
        for label, angle in [('drift',rotation),('stable',np.ones_like(rotation))]:
            ref = angle*x[:4] + shift + measurement*read[:,:4]
            results['station'][label] = station_map(
                angle, shift, measurement*station_read, check_noise, fit(x[:4],ref))
        out['heads'][head] = results
    return out


def station_map(rotation, shift, reading_error, placement, fit4):
    """One local translation vs four-point rigid fit on identical check moves."""
    xs = np.linspace(20,300,9)
    ys = np.linspace(20,330,9)
    q = (xs[None,:]+1j*ys[:,None]).ravel() - complex(*CENTER)
    anchor = q[8]

    def score(r,t):
        error = abs(rotation*((q-t)/r) + shift + placement - q)
        return dict(rms=np.sqrt(np.mean(error**2,axis=0)).tolist(),
                    p95=np.percentile(error,95,axis=0).tolist())

    offset = rotation*anchor + shift + reading_error - anchor
    return dict(x=xs.tolist(), y=ys.tolist(), single=score(1,offset),
                four=score(*fit4))
