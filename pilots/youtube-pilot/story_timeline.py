"""Small validated story contract shared by motion and event-synced Foley.
No generative services, rendering, publishing or dependencies beyond Python.
"""
from dataclasses import dataclass
import json
import math
from pathlib import Path


def finite(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError('expected finite number')
    return float(value)


def pair(value):
    if not isinstance(value,list) or len(value)!=2:raise ValueError('expected 2D coordinate')
    return tuple(map(finite,value))


def ease(q):
    q=max(0.,min(1.,q));return q*q*(3-2*q)


@dataclass(frozen=True)
class Beat:
    id: str
    start: float
    end: float
    action: str


@dataclass(frozen=True)
class RigidTrack:
    id: str
    start: float
    end: float
    source: tuple
    target: tuple
    angle0: float
    angle1: float
    arc: tuple

    def pose(self,t):
        q=ease((t-self.start)/(self.end-self.start))
        p=tuple(a+(b-a)*q+c*math.sin(math.pi*q) for a,b,c in zip(self.source,self.target,self.arc))
        return p,self.angle0+(self.angle1-self.angle0)*q


@dataclass(frozen=True)
class SoundEvent:
    start: float
    length: float
    amp: float
    kind: str
    pan: float


class StoryTimeline:
    """Strict contiguous beats, named non-overlapping rigid tracks, sound anchors."""
    def __init__(self,data):
        self.duration=finite(data['duration']);self.title=data['title']
        if not isinstance(self.title,str) or not self.title.strip() or not 0<self.duration<=60:raise ValueError('invalid story')
        self.beats={};cursor=0.
        for raw in data['beats']:
            b=Beat(raw['id'],finite(raw['start']),finite(raw['end']),raw['action'])
            if not isinstance(b.id,str) or not b.id or b.id in self.beats or not isinstance(b.action,str) or not b.action.strip() or abs(b.start-cursor)>1e-8 or not b.start<b.end<=self.duration:raise ValueError('invalid, duplicate or non-contiguous beat')
            self.beats[b.id]=b;cursor=b.end
        if abs(cursor-self.duration)>1e-8:raise ValueError('beats must cover story duration')
        self.tracks={};last=0.
        for raw in data.get('rigid_tracks',[]):
            b=self.beats[raw['beat']];start=b.start+finite(raw['offset']);end=start+finite(raw['length'])
            r=RigidTrack(raw['id'],start,end,pair(raw['source']),pair(raw['target']),math.radians(finite(raw['angle0_deg'])),math.radians(finite(raw['angle1_deg'])),pair(raw['arc']))
            if not isinstance(r.id,str) or not r.id or r.id in self.tracks or not b.start<=start<end<=b.end+1e-8 or start<last-1e-8:raise ValueError('invalid or overlapping rigid track')
            self.tracks[r.id]=r;last=end
        self.sounds=[]
        for raw in data.get('sound_events',[]):
            anchor=raw['anchor'];edge=raw.get('edge','start')
            if edge not in ('start','end'):raise ValueError('invalid audio anchor edge')
            item=self.beats.get(anchor) or self.tracks.get(anchor)
            if item is None:raise ValueError('unknown sound anchor')
            s=SoundEvent(getattr(item,edge)+finite(raw.get('offset',0)),finite(raw['length']),finite(raw['amp']),raw['kind'],finite(raw.get('pan',0)))
            if s.start<0 or s.length<=0 or s.start+s.length>self.duration+1e-8 or not 0<=s.amp<=1 or not -1<=s.pan<=1 or s.kind not in ('swish','slide','tap'):raise ValueError('invalid sound event')
            self.sounds.append(s)
        self.sounds=tuple(self.sounds)

    @classmethod
    def load(cls,path):return cls(json.loads(Path(path).read_text(encoding='utf-8')))

    def beat_at(self,t):
        t=finite(t)
        if not 0<=t<self.duration:raise ValueError('time outside story')
        return next(b for b in self.beats.values() if b.start<=t<b.end)
