"""Original 14s visual challenge using the native renderer; silent review draft.
Ideal frictionless point masses on straight segments; playback slowed 6x.
No imported media, paid tools, narration or publisher.
"""
import argparse
import math
from functools import lru_cache
from pathlib import Path
from PIL import ImageDraw
import motion_design as m

G=9.81
A=((0.,0.),(1.5,1.0))
B=((0.,0.),(.37,.75),(1.5,1.0))
START=1.25
SLOW=6.
DURATION=13.

def segments(path):
    out=[]
    elapsed=0.
    for (x0,y0),(x1,y1) in zip(path,path[1:]):
        length=math.hypot(x1-x0,y1-y0)
        v0,v1=math.sqrt(2*G*y0),math.sqrt(2*G*y1)
        time=2*length/(v0+v1)
        out.append((elapsed,time,(x0,y0),(x1,y1),v0,v1,length))
        elapsed+=time
    return out

def finish(path):
    return sum(s[1] for s in segments(path))

def position(path,t):
    t=max(0.,t)
    for start,length,xy0,xy1,v0,v1,distance in segments(path):
        if t<=start+length:
            dt=t-start
            q=m.clamp((v0*dt+.5*(v1-v0)/length*dt*dt)/distance)
            return tuple(m.lerp(a,b,q) for a,b in zip(xy0,xy1))
    return path[-1]

def coords(xy,top):
    return (140+xy[0]/1.5*726,top+140+xy[1]*270)

def track_points(path,top): return [coords(p,top) for p in path]

@lru_cache(maxsize=1)
def static():
    im=m.backdrop().copy()
    d=ImageDraw.Draw(im)
    for path,top,color,name in [(A,425,m.CYAN,"A  /  STRAIGHT"),(B,972,m.GOLD,"B  /  STEEP START")]:
        d.line((100,top+79,907,top+79),fill=(43,60,79),width=2)
        m.text(d,name,(115,top+30),35,color,max_width=570)
        for k in range(1,4):
            y=top+140+k*90
            d.line((140,y,866,y),fill=(28,40,59),width=2)
        points=track_points(path,top)
        m.glowing_line(im,points,color,13)
        d=ImageDraw.Draw(im)
        # Start and finish are at the same relative height in both tracks.
        d.line((140,top+83,140,top+125),fill=(123,145,163),width=3)
        x,y=points[-1]
        for j in range(4):
            for i in range(2):
                d.rectangle((x+8+i*12,y-82+j*12,x+20+i*12,y-70+j*12),
                            fill=(241,245,251) if (i+j)%2==0 else (48,56,70))
        d.line((x+8,y-85,x+8,y+5), fill=(154,169,188), width=3)
    return im

def header(d,t):
    if t>=8.7:
        m.text(d,"WHY B WINS",(505,150),82,m.GOLD,anchor="mt")
        m.text(d,"It drops faster at the start.",(505,274),42,anchor="mt")
        m.text(d,"Speed builds earlier.",(505,334),40,m.MUTED,False,anchor="mt")
    elif t<START:
        m.text(d,"WHICH BALL",(505,126),84,anchor="mt")
        m.text(d,"WINS?",(505,220),108,m.GOLD,anchor="mt")
        m.text(d,"Same start. Same finish.",(505,346),41,m.MUTED,False,anchor="mt")
    elif t<START+SLOW*finish(A)+.25:
        m.text(d,"THE RACE IS ON",(505,156),74,anchor="mt")
        m.text(d,"Identical balls • no friction",(505,258),42,m.MUTED,False,anchor="mt")
        elapsed=min((t-START)/SLOW,finish(A))
        m.text(d,f"{elapsed:.2f} s",(505,326),55,m.INK,anchor="mt")
    else:
        m.text(d,"B WINS!",(505,130),114,m.GOLD,anchor="mt")
        m.text(d,"A longer path can be faster.",(505,270),40,anchor="mt")
        m.text(d,"More speed, sooner.",(505,331),44,m.MUTED,False,anchor="mt")

def frame(t):
    im=static().copy(); d=ImageDraw.Draw(im)
    header(d,t)
    elapsed=max(0,(t-START)/SLOW)
    reveal=START+SLOW*finish(A)+.25
    # Second pass makes the mechanism explicit rather than replaying identical footage.
    explain=t>=8.7
    if explain:
        elapsed=m.clamp((t-8.7)/3.0)*.45

    for path,top,color in [(A,425,m.CYAN),(B,972,m.GOLD)]:
        xy=position(path,elapsed)
        x,y=coords(xy,top)
        # Short, time-based trail conveys acceleration; it never leads the ball.
        if t>=START and 0<elapsed<finish(path):
            for j in range(7,0,-1):
                old=coords(position(path,max(0,elapsed-j*.012)),top)
                r=4+(7-j)*1.5
                tint=tuple(round(c*(.14+.055*(7-j))) for c in color)
                d.ellipse((old[0]-r,old[1]-30-r,old[0]+r,old[1]-30+r),fill=tint)
        m.ball(im,(x,y-30),34,color)
        d=ImageDraw.Draw(im)
        if elapsed>=finish(path) or (t>=reveal and not explain):
            m.text(d,f"{finish(path):.2f} s",(890,top+25),48,color,anchor="rt",max_width=300)
            if path==B:
                # Winner pulse at the finish, then a persistent bright marker.
                since=(t-(START+SLOW*finish(B)))
                if 0<=since<.8:
                    r=42+65*m.ease(since/.8)
                    d.ellipse((x-r,y-30-r,x+r,y-30+r),outline=tuple(int(c*(1-.65*since/.8)) for c in color),width=4)
                m.text(d,"WINNER",(115,top+435),34,color,max_width=390)
        elif t>=START:
            m.text(d,f"{min(elapsed,finish(path)):.2f} s",(890,top+30),38,m.MUTED,anchor="rt",max_width=245)
        if explain:
            speed=math.sqrt(2*G*xy[1])
            m.text(d,"SPEED",(115,top+438),24,m.MUTED)
            d.rounded_rectangle((250,top+440,870,top+460),radius=10,fill=(40,53,70))
            d.rounded_rectangle((250,top+440,250+620*speed/math.sqrt(2*G)+1,top+460),radius=10,fill=color)
    if explain:
        m.text(d,"B gains speed while A is still descending.",(505,1517),36,m.INK,anchor="mt")
    elif t<START:
        m.text(d,"Pick A or B before they slide.",(505,1517),38,m.INK,anchor="mt")
    elif t<reveal:
        m.text(d,"WATCH THE FINISH",(505,1514),38,m.INK,anchor="mt")
    else:
        m.text(d,f"{(1-finish(B)/finish(A))*100:.0f}% less time",(505,1512),46,m.GOLD,anchor="mt")
    m.text(d,"Idealized model • playback slowed",(505,1582),27,m.MUTED,False,anchor="mt")

    return im

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    p.add_argument("--preview",action="store_true",help="720x1280, 24fps")
    p.add_argument("--frame",type=float,help="Render a single review frame instead of video")
    args=p.parse_args()
    if args.frame is not None:
        if args.output.exists(): raise FileExistsError(args.output)
        frame(args.frame).save(args.output)
    else:
        m.render(frame,DURATION,args.output,size=(720,1280) if args.preview else (1080,1920),
                 fps=24 if args.preview else 30)
