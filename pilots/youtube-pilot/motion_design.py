"""Small reusable local art-direction layer for original moving visuals.
Pillow + NumPy; deterministic, no generative services or audio.
All positions are 1080x1920 design coordinates. Safe zone is conservative,
not a promise about every YouTube client. A preview is never publish-ready.
"""
from functools import lru_cache
import math
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W,H,FPS=1080,1920,30
SAFE=(74,110,934,1600)
INK=(246,248,255)
MUTED=(158,179,198)
CYAN=(48,221,238)
GOLD=(255,162,69)

def clamp(x): return max(0.,min(1.,x))
def ease(x):
    x=clamp(x)
    return x*x*(3-2*x)
def lerp(a,b,t): return a+(b-a)*t

@lru_cache(maxsize=100)
def font(size,bold=True):
    names=["/usr/share/fonts/truetype/artifacts/inter/Inter_700Bold.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
           "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"] if bold else [
           "/usr/share/fonts/truetype/artifacts/inter/Inter_400Regular.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
           "/usr/share/fonts/TTF/DejaVuSans.ttf"]
    for path in names:
        if Path(path).exists(): return ImageFont.truetype(path,size)
    raise RuntimeError("Inter or DejaVu Sans required")

def text(d, value, xy, size, color=INK, bold=True, anchor="lt", max_width=860):
    """Fit actual rendered width; reject rather than silently clip."""
    for s in range(size,23,-2):
        f=font(s,bold)
        if d.textlength(value,font=f) <= max_width:
            d.text(xy,value,font=f,fill=color,anchor=anchor)
            return s
    raise ValueError(f"unreadably long text: {value}")

@lru_cache(maxsize=3)
def backdrop():
    y,x=np.ogrid[0:H,0:W]
    a=np.exp(-(((x-150)/820)**2+((y-450)/1000)**2))
    b=np.exp(-(((x-1000)/780)**2+((y-1350)/1100)**2))
    rgb=np.empty((H,W,3),np.uint8)
    for k,(base,ac,bc) in enumerate([(7,10,19),(11,24,7),(25,32,28)]):
        rgb[:,:,k]=np.clip(base+a*ac+b*bc,0,255)
    return Image.fromarray(rgb)

@lru_cache(maxsize=16)
def orb(radius,color):
    """A shaded, antialiased sphere sprite; no stochastic generation."""
    r=radius; n=2*r+4
    y,x=np.mgrid[0:n,0:n].astype(np.float32)
    x=(x-(r+1.5))/r; y=(y-(r+1.5))/r
    rr=x*x+y*y
    z=np.sqrt(np.clip(1-rr,0,1))
    diffuse=np.clip(-.40*x-.54*y+.73*z,0,1)
    spec=np.clip(-.27*x-.35*y+.90*z,0,1)**25
    fill=np.zeros((n,n,4),np.uint8)
    for c in range(3):
        fill[:,:,c]=np.clip(color[c]*(.24+.80*diffuse)+155*spec,0,255)
    fill[:,:,3]=np.clip((1-np.sqrt(rr))*r+.5,0,1)*255
    return Image.fromarray(fill,"RGBA")

def ball(im,xy,r,color):
    x,y=map(int,xy)
    # Local shadow, sphere and highlight, avoiding heavyweight per-frame blur.
    d=ImageDraw.Draw(im)
    d.ellipse((x-r+5,y+r-8,x+r+5,y+r+11),fill=(6,10,20))
    sprite=orb(r,color)
    im.paste(sprite,(x-r-2,y-r-2),sprite)

def glowing_line(im,points,color,width=14):
    layer=Image.new("RGBA",im.size)
    d=ImageDraw.Draw(layer)
    d.line(points,fill=(*color,125),width=width+20,joint="curve")
    layer=layer.filter(ImageFilter.GaussianBlur(12))
    im.paste(layer,(0,0),layer)
    d=ImageDraw.Draw(im)
    d.line(points,fill=(9,14,24),width=width+9,joint="curve")
    d.line(points,fill=color,width=width,joint="curve")
    d.line([(x,y-3) for x,y in points],fill=tuple(min(255,c+38) for c in color),width=3,joint="curve")

def render(frame, duration, path, *, size=(W,H),fps=FPS):
    """One bounded encode, no network, no overwritten outputs or fake audio."""
    path=Path(path)
    if path.exists(): raise FileExistsError(path)
    if not (0<duration<=60 and fps in (24,30) and size in ((W,H),(720,1280))):
        raise ValueError("unapproved render bounds")
    cmd=["ffmpeg","-v","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{size[0]}x{size[1]}","-r",str(fps),"-i","-","-an",
         "-c:v","libx264","-threads","2","-preset","veryfast","-crf","20",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        try:
            for i in range(round(duration*fps)):
                im=frame(i/fps)
                if im.size!=size: im=im.resize(size,Image.Resampling.LANCZOS)
                p.stdin.write(im.tobytes())
        finally:
            p.stdin.close()
        if p.wait()!=0: raise RuntimeError("render failed")
