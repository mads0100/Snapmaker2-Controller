"""Synthetic orthographic cutter inspection. Dimensions in mm."""
import base64
import io
import numpy as np
from PIL import Image, ImageFilter

BOTTOM = .030
SIDE = .060
N = 12
TOOLS = {'small': (3.175, 16.42, 2), 'large': (6., 18.28, 4)}


def render(rng, diameter, length, flutes, angle, cx, cy, scene):
    # A helical sweep of the same lobed section in both views.
    radius = diameter/2
    yy, xx = np.ogrid[:256, :256]
    x, y = (xx-127.5)*BOTTOM-cx, (127.5-yy)*BOTTOM-cy
    edge = radius*(.86+.14*np.cos(flutes*(np.arctan2(y,x)-angle)))
    bottom = np.clip(.5+(edge-np.hypot(x,y))/BOTTOM,0,1)
    z = (np.arange(384)-39.5)*SIDE
    phi = np.linspace(0,2*np.pi,360,endpoint=False)
    theta = angle + (z[:,None]-length)*.65
    width = radius*np.max((.86+.14*np.cos(flutes*(phi-theta)))*np.cos(phi),axis=1)
    width[z < length*.45] = radius*.88
    width[z < 0] = 5
    side = np.clip(.5+(width[:,None]-abs((np.arange(192)-95.5)*SIDE-cx))/SIDE,0,1)
    side *= np.clip(.5+(length-z[:,None])/SIDE,0,1)

    def image(mask):
        dirty = scene == 'haze'
        light = np.linspace(-24,24,mask.shape[1]) if dirty else 0
        raw = (215-180*mask+light).astype('uint8')
        blurred = Image.fromarray(raw).filter(ImageFilter.GaussianBlur(1.8 if dirty else .55))
        a = np.asarray(blurred)+rng.normal(0,9 if dirty else 2,mask.shape)
        if dirty:
            a[90:98,12:21] = 35
        if scene == 'blocked':
            a[:] = 110
        return np.clip(a,0,255).astype('uint8')
    if scene == 'chip':
        j = np.searchsorted(z,length)
        side[j-3:j+10,90:102] = 1
    return image(bottom), image(side)


def flatten(a):
    # Estimate a horizontal lighting ramp from unoccupied border strips.
    w = a.shape[1]
    slope = (np.median(a[:,-6:])-np.median(a[:,:6]))/(w-6)
    return a.astype(float)-slope*(np.arange(w)-(w-1)/2)


def measure(frames, stopped=False):
    centers, lengths, diameters = [], [], []
    for bottom, side in frames:
        if any(np.ptp(a)<70 for a in (bottom,side)):
            raise ValueError('Insufficient contrast')
        # Threshold silhouettes. Reject isolated particles outside the central component.
        from scipy.ndimage import label
        labels,_ = label(bottom < 125)
        tag = labels[128,128]
        if not tag:
            raise ValueError('Missing end face')
        y,x = np.nonzero(labels==tag)
        if min(x.min(),y.min())==0 or max(x.max(),y.max())==255:
            raise ValueError('Clipped end face')
        centers.append([(x.mean()-127.5)*BOTTOM,(127.5-y.mean())*BOTTOM])
        labels,_ = label(side < 125)
        tag = labels[0,96]
        if not tag:
            raise ValueError('Missing collet')
        widths = (labels==tag).sum(axis=1)
        shoulder = np.flatnonzero(widths>135)
        tip = np.flatnonzero(widths>8)
        if not len(shoulder) or not len(tip) or tip[-1]>=383 or tip[-1]-shoulder[-1]<100:
            raise ValueError('Invalid side silhouette')
        # Interpolate threshold crossings along the central tip and both edges.
        j = tip[-1]
        if widths[j-2] < .5*np.median(widths[j-70:j-15]):
            raise ValueError('Narrow tip protrusion · inspect for debris or unexpected geometry')
        line = side[:,88:104].mean(axis=1)
        if line[j+1] <= line[j]:
            raise ValueError('Indistinct tip')
        end = j + np.clip((125-line[j])/(line[j+1]-line[j]),0,1)
        lengths.append((end-shoulder[-1]-.5)*SIDE)
        rows = np.arange(j-120,j-5)
        mask = labels[rows]==tag
        left = mask.argmax(axis=1)
        right = 191-mask[:,::-1].argmax(axis=1)
        if left.min()==0 or right.max()==191:
            raise ValueError('Clipped profile')
        def fraction(col, step):
            inner = side[rows,col].astype(float)
            return (125-inner)/np.maximum(1,side[rows,col+step]-inner)
        spans = right-left+fraction(left,-1)+fraction(right,1)
        diameters.append(np.percentile(spans,97)*SIDE)
    if stopped and len(centers)==1:
        return dict(diameter=float(diameters[0]),length=float(lengths[0])), centers
    if len(centers)!=N:
        raise ValueError('Incomplete rotation')
    xy = np.asarray(centers)
    phase = np.arange(N)*2*np.pi/N
    orbit = (xy @ [1,1j])*np.exp(-1j*phase)
    return dict(diameter=float(np.median(diameters)), length=float(np.median(lengths)),
                x=float(xy[:,0].mean()), y=float(xy[:,1].mean()),
                tir=float(2*abs(orbit.mean()))), centers


def encode(a):
    buf = io.BytesIO()
    Image.fromarray(a).save(buf,format='PNG',compress_level=1)
    return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()


def inspect(seed, tool, scene, tir_um, pictures=True):
    if (type(seed)!=int or not 0<=seed<=999999 or tool not in TOOLS
            or scene not in ('clean','haze','corrected','blocked','chip') or type(tir_um)!=int or not 0<=tir_um<=200):
        raise ValueError('Invalid inspection request')
    rng = np.random.default_rng(seed)
    diameter,length,flutes = TOOLS[tool]
    x,y = rng.uniform(-.25,.25,2)
    phase = rng.uniform(0,2*np.pi)
    truth = dict(diameter=diameter,length=length,x=x,y=y,tir=tir_um/1000)
    diameter += rng.uniform(-.025,.025)
    length += rng.uniform(-.4,.4)
    truth.update(diameter=diameter,length=length)
    frames = []
    for a in phase+np.arange(N)*2*np.pi/N:
        offset = truth['tir']/2*np.exp(1j*a)
        frames.append(render(rng,diameter,length,flutes,a,x+offset.real,y+offset.imag,"haze" if scene=="corrected" else scene))
    result = dict(seed=seed,tool=tool,scene=scene,truth=truth,units='mm',synthetic=True)
    if pictures:
        result['views'] = [[encode(b),encode(s)] for b,s in frames]
    try:
        inputs = [(flatten(b),flatten(s)) for b,s in frames] if scene=="corrected" else frames
        estimated, centers = measure(inputs)
    except ValueError as exc:
        return dict(result,blocked=str(exc))
    if scene == "clean":
        from lightgate import compare
        result["gates"] = compare(seed,truth,phase,flutes)
        result["stopped_camera"] = measure(frames[:1], stopped=True)[0]
    return dict(result,estimated=estimated,centers=centers,
                error_um={k:1000*(estimated[k]-v) for k,v in truth.items()})
