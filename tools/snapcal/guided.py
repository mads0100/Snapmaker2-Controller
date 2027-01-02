"""Attended 10W first contact. No arbitrary network operations or motion."""
import base64
import io
import ipaddress
import json
import threading
import uuid
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.signal import fftconvolve
from snapwifi import SnapWifi, ProtocolError, check_status, same_position, utc

STEPS = ('diagnose','paper','plate','repeat','home1','home2','home3')


def translation(ref, current):
    """Integer-pixel normalized template match near image center."""
    with Image.open(ref) as a, Image.open(current) as b:
        if a.size != b.size or min(a.size)<64:
            return dict(unknown='Size mismatch or small frame')
        w,h = a.size
        n = min(192,min(w,h)//3)
        r = min(32,min(w,h)//2-n)
        def crop(im,k):
            return np.asarray(im.crop((w//2-k,h//2-k,w//2+k,h//2+k)).convert('L'),float)
        t = crop(a,n)
        s = crop(b,n+r)
    if t.std()<8:
        return dict(unknown='Low contrast at center')
    t -= t.mean()
    def corr(im,template):
        return fftconvolve(im,template[::-1,::-1],mode='valid')
    ones = np.ones_like(t)
    var = corr(s*s,ones)-corr(s,ones)**2/t.size
    score = corr(s,t)/np.sqrt(np.maximum(var,1)*(t*t).sum())
    y,x = np.unravel_index(np.argmax(score),score.shape)
    peak = float(score[y,x])
    score[max(0,y-3):y+4,max(0,x-3):x+4] = -1
    if peak<.8 or score.max()>peak-.04 or max(abs(x-r),abs(y-r))>=r:
        return dict(unknown='Ambiguous or out of range')
    return dict(dx=int(x-r),dy=int(y-r),correlation=round(peak,4))


class Guide:
    def __init__(self, root, factory=SnapWifi):
        self.root = Path(root).resolve()
        self.factory = factory
        self.folder = None
        self.record = {}
        self.cancel = threading.Event()
        self.progress = 'Ready'

    def save(self):
        tmp = self.folder/'session.tmp'
        tmp.write_text(json.dumps(self.record,indent=2,allow_nan=False),encoding='utf8')
        tmp.replace(self.folder/'session.json')

    def view(self):
        if not self.folder:
            return {}
        r = self.record
        frames = [f for a in r['attempts'] for f in a.get('frames',[])]
        result = dict(folder=str(self.folder),ip=r['ip'],version=r['version'],step=r['step'],
                      token=r['id'],finished=r['finished'],locked=r['locked'],
                      logs=[a['result'] for a in r['attempts']],frames=frames,
                      status=r.get('status'),note=r.get('note',''))
        if frames:
            with Image.open(self.folder/frames[-1]['file']) as im:
                im.thumbnail((960,720))
                buf=io.BytesIO()
                im.convert('RGB').save(buf,format='JPEG',quality=90)
                result['preview']=base64.b64encode(buf.getvalue()).decode()
        return result

    def run(self,p):
        action = p['action']
        if action=='state':
            return self.view()
        if action=='start':
            ip = str(ipaddress.IPv4Address(p['ip']))
            if ipaddress.ip_address(ip).is_loopback:
                raise ValueError()
            SnapWifi(ip)  # validates private IP without connecting
            ident = uuid.uuid4().hex
            folder = self.root/(utc()[:19].replace(':','-')+'-'+ident[:8])
            folder.mkdir(parents=True)
            self.folder=folder
            self.record=dict(id=ident,ip=ip,started=utc(),step=0,version=0,
                             locked=False,finished=False,attempts=[],motion=False)
            self.save()
            return self.view()
        r=self.record
        if not r or p.get('token')!=r['id'] or p.get('version')!=r['version'] or r['finished']:
            raise ValueError()
        note=p.get('note','')
        if not isinstance(note,str) or len(note)>2000:
            raise ValueError()
        if action=='finish':
            r.update(note=note,finished=True,ended=utc(),version=r['version']+1)
            self.save()
            return self.view()
        if r['locked'] or r['step']>=len(STEPS) or action!=STEPS[r['step']] or p.get('confirm') is not True:
            raise ValueError()
        self.cancel.clear()
        r.update(version=r['version']+1,note=note,locked=True)
        a=dict(action=action,started=utc(),frames=[],result=action+' · interrupted',note=note)
        r['attempts'].append(a)
        self.save()
        client=self.factory(r['ip'])
        ok=False
        try:
            self.progress='Approve the connection on the touchscreen'
            a['session']=client.connect()
            client.wait_approval()
            if self.cancel.is_set():
                raise ProtocolError('Stopped by operator')
            if action=='diagnose':
                a['diagnostics']=client.diagnostics()
                r['status']=a['diagnostics']['status']
                check_status(r['status'])
            else:
                count=5 if action=='repeat' else 1
                for i in range(count):
                    if self.cancel.is_set():
                        raise ProtocolError('Stopped by operator')
                    self.progress=f'Capturing {i+1} of {count}'
                    if r['step']>=3:
                        check=client.status()
                        check_status(check)
                        if not same_position(r['reference'],check):
                            raise ProtocolError('Return to the recorded plate position and offsets first')
                    if self.cancel.is_set():
                        raise ProtocolError('Stopped by operator')
                    data,meta=client.capture(operator_confirmed=True)
                    name=f"{r['version']:03}-{action}-{i+1}.jpg"
                    (self.folder/name).write_bytes(data)
                    info=dict(file=name,meta=meta)
                    a['frames'].append(info)
                    self.save()
                    r['status']=meta['after_capture']
                    if action=='plate':
                        r.update(reference=r['status'],plate=name)
                    elif r['step']>=3:
                        if not same_position(r['reference'],r['status']):
                            raise ProtocolError('Position differs from plate reference')
                        seen=[f['meta']['image']['sha256'] for row in r['attempts'] for f in row['frames'] if f is not info]
                        if meta['image']['sha256'] in seen:
                            info['shift']=dict(unknown='Duplicate JPEG · freshness unknown')
                        else:
                            info['shift']=translation(self.folder/r['plate'],self.folder/name)
                    self.save()
            ok=True
        except ProtocolError as exc:
            a['error']=str(exc)
        except (OSError,ValueError,TypeError,KeyError,OverflowError) as exc:
            a['error']=type(exc).__name__
        finally:
            released=False
            if client.approved and not client.ambiguous:
                try:
                    client.disconnect()
                    released=True
                except ProtocolError:
                    pass
            r['locked']=not released
            if not released:
                a['result']=action+' · '+a.get('error','Release uncertain')+' · inspect touchscreen before starting a new session'
            elif ok:
                r['step']+=1
                a['result']=action+' · saved and disconnected'
            else:
                a['result']=action+' · '+a.get('error','Interrupted')
            a['ended']=utc()
            a['release_confirmed']=released
            self.progress='Ready'
            self.save()
        return self.view()
