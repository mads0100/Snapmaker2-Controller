"""Offline one-capture transaction validator. All times are local integer us."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Event:
    kind: str
    us: int
    session: str = 'bench-a'
    shot: int = 1


def replay(events, session='bench-a', shot=1, deadline=5000, indexed=False):
    """Validate one full trace. Never issue hardware commands or corrections."""
    expected = ['arm','open','close','frame']
    if indexed:
        expected[2:2] = ['phase','light_on','light_off']
    times = {}

    def report(reason):
        return dict(session=session, shot=shot, times_us=times, reason=reason,
                    capture='UNKNOWN' if reason else 'COMPLETE',
                    runout='UNKNOWN', compensation=False)

    for e in events:
        if e.session != session or e.shot != shot:
            return report('identity mismatch')
        if type(e.us) is not int or not 0 <= e.us <= deadline:
            return report('expired or invalid timestamp')
        if times and e.us <= max(times.values()):
            return report('nonmonotonic trace')
        if e.kind=='disconnect':
            return report('disconnected')
        if not expected or e.kind!=expected.pop(0):
            return report('unexpected '+e.kind)
        times[e.kind] = e.us
    if expected:
        return report('missing '+expected[0])
    if indexed:
        if times['phase']-times['open']<10 or times['close']-times['light_off']<10:
            return report('exposure guard')
        if times['light_off']-times['light_on']>2:
            return report('pulse too long')
        if times['light_on']-times['phase']>3:
            return report('late light')
    return report(None)


def examples():
    seq = [Event(k,t) for k,t in zip(
        'arm open phase light_on light_off close frame'.split(),
        (0,100,120,121,122,160,350))]
    yield 'complete', seq
    for i,e in enumerate(seq):
        yield 'missing '+e.kind, seq[:i]+seq[i+1:]
        yield 'duplicate '+e.kind, seq[:i]+[e]+seq[i:]
        yield 'disconnect before '+e.kind, seq[:i]+[replace(e,kind='disconnect')]
    for name,i,fields in [('stale',6,dict(session='old')),('wrong frame',6,dict(shot=2)),
                          ('early',2,dict(us=105)),('clipped',5,dict(us=125)),
                          ('late frame',6,dict(us=5001)),('wide',4,dict(us=126)),
                          ('stuck high',0,dict(kind='light_on'))]:
        yield name,seq[:i]+[replace(seq[i],**fields)]+seq[i+1:]


if __name__=='__main__':
    for name,seq in examples():
        result = replay(seq,indexed=True)
        print(name, result['capture'],result['reason'] or '')
