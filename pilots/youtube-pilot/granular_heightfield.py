"""Deterministic, conservative shallow granular bed approximation.

A heightfield is NOT a full DEM solver: no buried grains, undercuts, fracture,
individual grain collisions or humans. The surface has persistent compression
and avalanching limited by an angle of repose; vertical volume is conserved.
All coordinates are metres in a small stylized sandbox. No external assets.
"""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class BedConfig:
    nx: int = 96
    nz: int = 144
    width: float = 2.4
    length: float = 3.6
    depth: float = .46
    radius: float = .39
    repose_deg: float = 33.
    duration: float = 8.
    def __post_init__(self):
        if self.nx < 12 or self.nz < 12 or self.width <= 0 or self.length <= 0 or self.depth <= 0 or self.radius <= 0 or not 0 < self.repose_deg < 70:
            raise ValueError('invalid bed parameters')


def smooth(x):
    x=np.clip(x,0.,1.); return float(x*x*(3-2*x))


def tool_pose(t, c=BedConfig()):
    # Sphere moves along the bed, staying in contact until lift. No teleportation.
    travel=smooth((t-1.0)/5.5)
    x=-.48+.92*travel
    z=-1.05+2.10*travel
    depression=.19*smooth(t/.95)*(1.-smooth((t-6.55)/1.1))
    y=c.depth+c.radius-depression
    return x,y,z


class GranularBed:
    def __init__(self,c=BedConfig(),seed=13):
        self.c=c; self.dx=c.width/c.nx; self.dz=c.length/c.nz
        self.x,self.z=np.meshgrid((np.arange(c.nx)+.5)*self.dx-c.width/2,(np.arange(c.nz)+.5)*self.dz-c.length/2)
        rng=np.random.default_rng(seed)
        self.height=(c.depth + .0013*rng.normal(size=self.x.shape)).astype('float64')
        self.initial_volume=self.volume
        self.removed=0.; self.relaxed=0.
    @property
    def volume(self): return float(self.height.sum()*self.dx*self.dz)
    def indent(self,pose):
        x,y,z=pose; c=self.c
        rr=np.hypot(self.x-x,self.z-z)
        cap=y-np.sqrt(np.maximum(c.radius*c.radius-rr*rr,0.))
        loss=np.where(rr<c.radius,np.maximum(self.height-cap,0.),0.)
        mass=float(loss.sum())
        if mass<=1e-14: return 0.
        # Push material to the neighbourhood exterior to the tool; do not erase it.
        weights=np.exp(-((rr-c.radius-.075)/.075)**2)*((rr>c.radius+.018)&(rr<c.radius+.30))
        if weights.sum()<=1e-12: raise RuntimeError('no free region for displaced sand')
        self.height-=loss
        self.height+=mass*weights/weights.sum()
        return mass*self.dx*self.dz
    def avalanche(self,iterations=3):
        moved=0.
        # Red/black disjoint edge passes preserve mass and avoid overshooting.
        tangent=math.tan(math.radians(self.c.repose_deg))
        for _ in range(iterations):
            for axis,spacing in ((0,self.dz),(1,self.dx)):
                h=self.height if axis==0 else self.height.T
                for parity in (0,1):
                    a=h[parity:-1:2];b=h[parity+1::2]
                    dif=a-b
                    delta=.34*np.sign(dif)*np.maximum(abs(dif)-tangent*spacing,0.)
                    a-=delta;b+=delta
                    moved+=float(abs(delta).sum())
        return moved*self.dx*self.dz
    def step(self,t):
        pose=tool_pose(t,self.c)
        self.removed=0.;self.relaxed=0.
        for _ in range(3):
            self.removed+=self.indent(pose)
            self.relaxed+=self.avalanche(2)
        # Contact holds after the constraint relaxation.
        self.removed+=self.indent(pose)
        if not np.isfinite(self.height).all() or self.height.min()<0:
            raise RuntimeError('nonphysical surface')
        if abs(self.volume-self.initial_volume)>1e-9:
            raise RuntimeError('volume conservation violated')
        return self.height

