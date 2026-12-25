"""Reusable vector storytelling primitives and an original shape-character rig.
Pillow + NumPy only. Antialiased world-space drawing, continuous articulated
poses, and camera mapping. No third-party character, footage or music assets.
"""
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFont

W,H=720,1280
INK=(235,248,247);MUTED=(157,174,190);MINT=(108,229,203);CORAL=(255,151,121)
TEAL=(42,124,134);WARM=(185,102,83);DARK=(15,22,44)

def clamp(x): return max(0.,min(1.,x))
def ease(x):
    x=clamp(x);return x*x*(3-2*x)
def mix(a,b,t):return a+(b-a)*t
def point(a,b,t):return (mix(a[0],b[0],t),mix(a[1],b[1],t))
def add(a,b):return (a[0]+b[0],a[1]+b[1])
def rotate(p,theta):return (math.cos(theta)*p[0]-math.sin(theta)*p[1],math.sin(theta)*p[0]+math.cos(theta)*p[1])
def color(a,b,t):return tuple(round(mix(x,y,t)) for x,y in zip(a,b))

@lru_cache(maxsize=24)
def font(size,bold=True):
    names=['/usr/share/fonts/truetype/artifacts/inter/Inter_700Bold.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf','/usr/share/fonts/TTF/DejaVuSans-Bold.ttf'] if bold else ['/usr/share/fonts/truetype/artifacts/inter/Inter_400Regular.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf','/usr/share/fonts/TTF/DejaVuSans.ttf']
    for name in names:
        if Path(name).exists():return ImageFont.truetype(name,size)
    raise RuntimeError('Inter or DejaVu Sans required')

@lru_cache(maxsize=5)
def background(scale):
    w,h=round(W*scale),round(H*scale);y,x=np.ogrid[0:h,0:w];x=x/scale;y=y/scale
    a=np.exp(-(((x-345)/370)**2+((y-580)/490)**2));b=np.exp(-(((x-620)/350)**2+((y-1000)/370)**2))
    vign=np.clip(((x-360)/490)**2+((y-600)/870)**2,0,1.3)
    rgb=np.empty((h,w,3),np.uint8)
    for k,(base,ac,bc) in enumerate([(12,20,7),(18,28,8),(36,31,21)]):rgb[:,:,k]=np.clip(base+a*ac+b*bc-4*vign,0,255)
    im=Image.fromarray(rgb);d=ImageDraw.Draw(im)
    # Subdued precision grid under the action, with a vignetted footprint.
    for gy in range(260,1041,40):
        for gx in range(60,681,40):
            shade=tuple(round(v) for v in (48+9*math.exp(-((gy-640)/420)**2),60,81))
            px,py=gx*scale,gy*scale;d.ellipse((px-.7*scale,py-.7*scale,px+.7*scale,py+.7*scale),fill=shade)
    return im

class Canvas:
    def __init__(self,width=720,aa=1.5,zoom=1.,focus=(360.,620.)):
        self.width=width;self.scale=width/W*aa;self.zoom=zoom;self.focus=focus
        self.im=background(self.scale).copy();self.d=ImageDraw.Draw(self.im)
    def xy(self,p,world=True):
        x,y=p
        if world:x,y=self.focus[0]+(x-self.focus[0])*self.zoom,self.focus[1]+(y-self.focus[1])*self.zoom
        return round(x*self.scale),round(y*self.scale)
    def points(self,ps,world=True):return [self.xy(p,world) for p in ps]
    def thick(self,n,world=True):return max(1,round(n*self.scale*(self.zoom if world else 1.)))
    def polygon(self,ps,fill,outline=None,width=1):
        self.d.polygon(self.points(ps),fill=fill)
        if outline:self.line(ps+[ps[0]],outline,width)
    def line(self,ps,fill,width=1,world=True):
        q=self.points(ps,world);w=self.thick(width,world);self.d.line(q,fill=fill,width=w,joint='curve')
        if w>=3:
            r=w/2
            for x,y in (q[0],q[-1]):self.d.ellipse((x-r,y-r,x+r,y+r),fill=fill)
    def ellipse(self,center,rx,ry,fill,outline=None,width=1):
        x,y=center;box=(*self.xy((x-rx,y-ry)),*self.xy((x+rx,y+ry)))
        self.d.ellipse(box,fill=fill,outline=outline,width=self.thick(width) if outline else 1)
    def rounded(self,center,w,h,r,fill,outline=None,width=1):
        x,y=center;box=(*self.xy((x-w/2,y-h/2)),*self.xy((x+w/2,y+h/2)))
        self.d.rounded_rectangle(box,radius=self.thick(r),fill=fill,outline=outline,width=self.thick(width) if outline else 1)
    def text(self,s,p,size,fill=INK,bold=True,world=True,anchor='mm'):
        f=font(self.thick(size,world),bold);self.d.text(self.xy(p,world),s,font=f,fill=fill,anchor=anchor,stroke_width=0)
    def measure(self,a,b,label,offset=24,fill=MUTED):
        dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);n=(-dy/l,dx/l)
        A=add(a,(n[0]*offset,n[1]*offset));B=add(b,(n[0]*offset,n[1]*offset))
        self.line([a,A],fill,1);self.line([b,B],fill,1);self.line([A,B],fill,1.7)
        for P in (A,B):self.line([add(P,(-n[0]*5,-n[1]*5)),add(P,(n[0]*5,n[1]*5))],fill,2)
        mid=point(A,B,.5);self.rounded(mid,54,30,8,(22,30,52));self.text(label,mid,22,fill)
    def tile(self,ps,face,edge,shadow=True):
        if shadow:self.polygon([add(p,(4,9)) for p in ps],(8,13,28))
        self.polygon([add(p,(0,5)) for p in ps],color(face,(5,16,30),.38))
        self.polygon(ps,face,edge,2.4)
        # Short inner glint on the first edge, so pieces feel tactile.
        self.line([point(ps[0],ps[1],.12),point(ps[0],ps[1],.88)],color(edge,(255,255,255),.20),1.2)
    def finish(self):
        dest=(self.width,self.width*16//9)
        return self.im if self.im.size==dest else self.im.resize(dest,Image.Resampling.LANCZOS)


def robot(c, pos, t, *,target=None, hand=None, mood='curious', scale=1., grasp=1.):
    """Original hovering capsule called Pip. Eyes track the target, arms make contact.
    No humanoid silhouette. The rig's squash, blink, hand endpoints and joints
    are generated from the pose/time, so it is reusable across lessons.
    """
    x,y=pos;s=scale
    def P(dx,dy):return (x+s*dx,y+s*dy)
    c.ellipse(P(0,51),40*s,8*s,(11,16,32))
    # Hover thruster and base; bob comes from the shot's continuous pose.
    c.ellipse(P(0,34),15*s,7*s,(52,127,148))
    c.ellipse(P(0,38),7*s,4*s,MINT)
    eye=(target or P(0,-10));vx,vy=eye[0]-x,eye[1]-y;mag=max(1,math.hypot(vx,vy));g=(vx/mag*3,vy/mag*2)
    for side in (-1,1):
        shoulder=P(34*side,5)
        free=P(side*(58+4*math.sin(5*t+side)),18+4*math.cos(3*t))
        holding=hand is not None and (1 if hand[0]>=x else -1)==side
        end=point(free,hand,grasp) if holding else free
        # Midpoint plus a perpendicular bend produces expressive articulated arms.
        elbow=point(shoulder,end,.52);elbow=(elbow[0]+side*4*s,elbow[1]+8*s)
        c.line([shoulder,elbow,end],(7,14,30),9*s);c.line([shoulder,elbow,end],(130,183,187),5*s)
        c.ellipse(elbow,5*s,5*s,(74,125,147));c.ellipse(end,7*s,7*s,INK,(74,125,147),1.5*s)
        if holding and grasp>.6:c.ellipse(end,3*s,3*s,MINT)
    bodyw=74*s;bodyh=64*s if mood!='surprised' else 70*s
    c.rounded(P(0,1),bodyw+5*s,bodyh+5*s,24*s,(8,14,28))
    c.rounded(P(0,0),bodyw,bodyh,24*s,(212,232,224),(101,170,170),2*s)
    c.rounded(P(0,-8),60*s,35*s,14*s,(25,46,62))
    c.line([P(-23,-24),P(-9,-27)],(249,255,249),2*s)
    blink=abs((t+1.2)%3.9-1.95)<.075
    if mood=='happy':
        for side in (-1,1):c.line([P(side*13-5,-8),P(side*13,-13),P(side*13+5,-8)],MINT,3*s)
    else:
        for side in (-1,1):c.ellipse(P(side*13+g[0],-8+g[1]),4.5*s,(1.1 if blink else 5.2 if mood=='surprised' else 4.)*s,MINT)
    c.ellipse(P(0,22),5*s,5*s,TEAL);c.ellipse(P(0,22),2.6*s,2.6*s,MINT)
    # Distinct offset aerial, small but legible silhouette.
    c.line([P(-21,-28),P(-29,-40)],(142,189,183),2.6*s);c.ellipse(P(-29,-40),3.7*s,3.7*s,CORAL)
