"""Headless receipt checks. All times are nanoseconds unless marked ms."""
from math import ceil, isfinite


def percentile(samples, fraction=.95):
    if not samples or not all(isfinite(x) and x >= 0 for x in samples) or not 0 < fraction <= 1:
        raise ValueError("invalid sample")
    return sorted(samples)[ceil(len(samples)*fraction)-1]


def under(samples, target, count=20):
    return len(samples)>=count and percentile(samples)<target


def readable(events, status, start, path):
    if status:
        raise ValueError("nonzero exit")
    arrival=None
    for stamp, kind, name in events:
        if name!=path or stamp<start:
            continue
        if kind=="arrival":
            arrival=stamp
        if kind=="readable" and arrival is not None and stamp>=arrival:
            return (stamp-start)/1e6
    raise ValueError("missing arrival or readable frame")


def footprint(samples):
    # Keep the latest observation in the gate, including a last-sample spike.
    for end in (len(samples),len(samples)-1):
        if end<5:
            break
        if len({pid for pid,_ in samples[end-5:]})!=1:
            return None
        values=[size for _,size in samples[end-5:end]]
        if min(values)>0 and max(values)-min(values)<=2_000_000:
            return max(samples[-1][1],max(values))
    return None


def idle(first,last):
    pid,t,cpu,wakes=first
    other,end,finish,total=last
    if pid!=other or end<=t or finish<cpu or total<wakes:
        raise ValueError("invalid idle interval")
    return (finish-cpu)/1e9,(total-wakes)*1e9/(end-t)


def interval(observed,total,fraction=.95):
    if total<1 or len(observed)>total or any(x<16 or not isfinite(x) for x in observed):
        raise ValueError("invalid event counts")
    rank=ceil(total*fraction)-(total-len(observed))
    if rank<=0:
        return 0,16,True
    value=sorted(observed)[rank-1]
    return value,value,False


def typing(measured,control,frame_ms,count):
    if not measured or not control or not frame_ms or count<40:
        return None,False
    low=max(0,measured[0]-control[1])
    high=max(0,measured[1]-control[0])
    return (low,high),high<frame_ms+8


def controls():
    events=[(10,"arrival","a"),(30,"readable","a")]
    assert readable(events,0,5,"a")==25/1e6
    for trial in [([(6,"loaded","a")],0,5,"a"),(events,1,5,"a"),(events,0,5,"b"),
                  (events,0,11,"a"),(events[::-1],0,5,"a"),(events[1:],0,0,"a")]:
        try:
            readable(*trial)
        except ValueError:
            continue
        raise AssertionError(trial)
    plateau=[(1,150_000_000)]*24
    assert footprint(plateau[:4]) is None
    assert footprint([(1,400_000_000)]*5)==400_000_000
    assert footprint(plateau+[(1,400_000_000)])==400_000_000
    assert footprint(plateau+[(1,n*1_000_000) for n in range(220,340,20)]) is None
    assert footprint(plateau+[(2,150_000_000)]) is None
    assert footprint(plateau+[(1,400_000_000)]+[(1,170_000_000)]*5)==170_000_000
    data=[9,1,5,3,7]
    assert percentile(data,.5)==5 and percentile(data)==9 and data==[9,1,5,3,7]
    assert under([149]*20,150) and not under([150]*20,150) and not under([149]*19,150)
    try:
        percentile([float("nan")])
    except ValueError:
        pass
    else:
        raise AssertionError("accepted NaN")
    assert idle((1,4,10,30),(1,2_000_000_004,100_000_010,35))==(.1,2.5)
    censored=interval([24],40)
    assert censored==(0,16,True) and interval([24],40,.99)==(24,24,False)
    assert interval([],40)==censored
    exact=lambda x:(x,x,False)
    assert typing(exact(32),exact(24),1000/120,40)[1]
    assert not typing(exact(48),exact(24),1000/120,40)[1]
    assert typing(censored,censored,1000/120,40)[0]==(0,16)
    assert not typing(exact(24),censored,1000/120,40)[1]
    assert not typing(exact(24),None,8,40)[1] and not typing(exact(24),exact(24),None,40)[1]
    assert not typing(exact(24),exact(24),8,39)[1]
    print("Timing, idle, memory, sample and censoring controls passed.")


if __name__=="__main__":
    controls()
