"""Original 18-second math mini-story: Pip doubles a square's AREA.
A simple failed attempt leads to a rigid dissection of two unit squares into
four congruent triangles, then an exact square of area 2 and side sqrt(2).
No reference character, footage, music or scene reproduction.
"""
import argparse
import math
import subprocess
import tempfile
import time
from pathlib import Path
import numpy as np
from math_story_motion import *

DURATION=18.;SIDE=168.
SRC=[(128.,390.),(296.,558.),(404.,390.),(572.,558.)]
START_ANGLE=[0.,math.pi,0.,math.pi]
TARGET_ANGLE=[0.,math.pi,-math.pi/2,math.pi/2]
START_TIMES=[8.90,9.85,10.80,11.75]
END_TIMES=[9.75,10.70,11.65,12.60]
DEST=(350.,765.)
COLORS=[(43,127,133),(43,127,133),(167,91,92),(167,91,92)]
EDGES=[MINT,MINT,CORAL,CORAL]

def square(center,side):
    x,y=center;r=side/2;return [(x-r,y-r),(x+r,y-r),(x+r,y+r),(x-r,y+r)]

def triangle(origin,angle):return [add(origin,rotate(p,angle)) for p in ((0,0),(SIDE,0),(0,SIDE))]

def piece_pose(i,t):
    progress=ease((t-START_TIMES[i])/(END_TIMES[i]-START_TIMES[i]));p=point(SRC[i],DEST,progress)
    # Wide arc outside the assembled area rather than morphing/swapping triangles.
    p=add(p,(((-1)**i)*48*math.sin(math.pi*progress),-34*math.sin(math.pi*progress)))
    theta=mix(START_ANGLE[i],TARGET_ANGLE[i],progress)
    if t>=12.85:
        q=ease((t-12.85)/1.6);center=point(DEST,(350.,604.),q);return center,theta-math.pi/4*q
    return p,theta

def area(ps):return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ps,ps[1:]+ps[:1])))/2

def trail(c,a,b,progress,edge):
    end=point(a,b,progress);c.line([a,end],(10,18,35),8);c.line([a,end],edge,3.2);c.ellipse(end,5,5,INK,edge,2)
    return end

def draw_unit(c,center,side=SIDE,face=TEAL,edge=MINT,label=True):
    p=square(center,side);c.tile(p,face,edge)
    if label:c.text('1',center,44,INK)
    return p

def frame(t,width=720):
    # Camera follows changes in the stage subtly; it never replaces the action.
    z=1.34-.31*ease((t-1.0)/2.4)+.20*ease((t-4.62)/.93)-.22*ease((t-5.55)/.79)+.27*ease((t-12.85)/1.65)
    c=Canvas(width,aa=1.5,zoom=z)
    # One explicit task. The scene itself answers it, without paragraph overlays.
    if t<2.1:c.text('Double the area.',(350,198),45,INK,world=False)
    elif t<2.5:c.text('Double the area.',(350,198),45,color(INK,(19,27,48),ease((t-2.1)/.4)),world=False)
    # Initial action: the character sees area 1 and makes the wrong change.
    if t<5.55:
        grow=ease((t-1.35)/2.05);reset=ease((t-4.62)/.93);q=grow*(1-reset);s=SIDE*(1+q);center=(350.,575.)
        sq=square(center,s);face=color(TEAL,WARM,.75*ease((t-3.42)/.26)*(1-reset));edge=color(MINT,CORAL,ease((t-3.42)/.26)*(1-reset));c.tile(sq,face,edge)
        if q>.01:
            # Unit spacing only becomes a 2×2 partition when the side reaches 2.
            alpha=ease((q-.77)/.22)
            if alpha>0:
                gc=color(face,edge,.24+.53*alpha);c.line([(350,575-s/2),(350,575+s/2)],gc,2.5);c.line([(350-s/2,575),(350+s/2,575)],gc,2.5)
        if t<1.38 or t>5.42:c.text('1',center,52,INK)
        elif t<3.36 or t>4.65:c.text(f'{(1+q)**2:.1f}',center,49,INK)
        else:
            for dx in (-s/4,s/4):
                for dy in (-s/4,s/4):c.text('1',(350+dx,575+dy),39,INK)
            c.text('4 ≠ 2',(350,575-s/2-36),40,CORAL)
        c.measure(sq[3],sq[2],f'{1+q:.1f}'.rstrip('0').rstrip('.'),offset=34,fill=edge)
        # Continuous pose track: approach, grasp, physical pull, recoil and reset.
        contact=add(sq[2],(-8,78));start=(135,805)
        if t<1.35:pos=point(start,contact,ease(t/1.35));grasp=ease((t-.97)/.38)
        elif t<3.42:pos=contact;grasp=1.
        elif t<4.62:
            recoil=math.sin(math.pi*clamp((t-3.42)/1.2));pos=add(contact,(17*recoil,19*recoil));grasp=1.-ease((t-3.42)/.24)+ease((t-4.40)/.22)
        else:pos=contact;grasp=1.-ease((t-5.27)/.28)
        pos=add(pos,(0,2.4*math.sin(t*5)))
        robot(c,pos,t,target=center,hand=sq[2],grasp=grasp,mood='surprised' if 3.42<t<4.62 else 'curious',scale=1.15)
    elif t<8.90:
        # Return to two equal unit squares, then draw both diagonals in place.
        q=ease((t-5.55)/.79)
        c1=point((350,575),(212,474),q);c2=point((350,575),(488,474),q)
        p1=draw_unit(c,c1,face=COLORS[0],edge=EDGES[0],label=t<6.30);p2=draw_unit(c,c2,face=COLORS[2],edge=EDGES[2],label=t<7.78)
        cuts=[clamp((t-6.30)/.75),clamp((t-7.78)/.72)];ps=[p1,p2];hands=[]
        for i,k in enumerate(cuts):
            if k>0:hands.append(trail(c,ps[i][1],ps[i][3],ease(k),EDGES[i*2]))
        hand=None;grasp=0.
        end1=(128.,558.);start2=(572.,390.);end2=(404.,558.)
        if t<6.30:
            hand=p1[1];pos=point((426,737),add(hand,(0,77)),ease((t-5.55)/.75));grasp=ease((t-6.05)/.25)
        elif t<7.05:hand=hands[0] if hands else p1[1];pos=add(hand,(0,77));grasp=1.
        elif t<7.78:
            k=ease((t-7.05)/.73);pos=point(add(end1,(0,77)),add(start2,(0,77)),k);hand=point(end1,start2,k);grasp=1.-.85*math.sin(math.pi*k)
        elif t<8.50:hand=hands[-1] if len(hands)==2 else start2;pos=add(hand,(0,77));grasp=1.
        else:
            pos=point(add(end2,(0,77)),(555,836),ease((t-8.50)/.4));hand=end2;grasp=1.-ease((t-8.50)/.25)
        robot(c,pos,t,target=hand or c1,hand=hand,grasp=grasp,mood='curious',scale=1.02)
        # No explanation text until the actual cuts have been made.
        if cuts[0]>=1:c.text('½',(c1[0]-29,c1[1]-32),26,INK);c.text('½',(c1[0]+29,c1[1]+32),26,INK)
        if cuts[1]>=1:c.text('½',(c2[0]-29,c2[1]-32),26,INK);c.text('½',(c2[0]+29,c2[1]+32),26,INK)
    else:
        # Four rigid pieces move into a square, with independently solved poses.
        poses=[piece_pose(i,t) for i in range(4)];active=None
        for i in range(4):
            if START_TIMES[i]<=t<END_TIMES[i]:active=i
        # Show a faint target silhouette only as the first piece arrives.
        if t<12.85:
            outline=[(DEST[0],DEST[1]-SIDE),(DEST[0]+SIDE,DEST[1]),(DEST[0],DEST[1]+SIDE),(DEST[0]-SIDE,DEST[1])]
            c.line(outline+[outline[0]],(65,91,110),1.7)
        # The moving piece has top stacking priority; assembled pieces do not deform.
        order=[i for i in range(4) if i!=active]+([active] if active is not None else [])
        for i in order:
            p,theta=poses[i];ps=triangle(p,theta);c.tile(ps,COLORS[i],EDGES[i],shadow=t<12.6 or i==0)
            if t<12.85:
                middle=tuple(sum(v[j] for v in ps)/3 for j in (0,1));c.text('½',middle,28,INK)
        if t<12.85:
            # Smooth aim between successive pieces. The character is a small
            # hovering manipulator, not a cursor that teleports between shapes.
            if active is not None:
                p,theta=poses[active];aim=add(p,rotate((SIDE/3,SIDE/3),theta))
            elif t<START_TIMES[0]:aim=add(SRC[0],(SIDE/3,SIDE/3))
            else:
                previous=max(i for i,end in enumerate(END_TIMES) if t>=end)
                p,theta=poses[previous];old=add(p,rotate((SIDE/3,SIDE/3),theta))
                if previous<3:
                    p,theta=poses[previous+1];new=add(p,rotate((SIDE/3,SIDE/3),theta));aim=point(old,new,ease((t-END_TIMES[previous])/(START_TIMES[previous+1]-END_TIMES[previous])))
                else:aim=old
            pos=(555-24*math.sin((t-8.90)*1.2),836-18*math.sin((t-8.90)*1.55))
            pos=point(pos,(502,891),ease((t-12.60)/.25))
            dx,dy=aim[0]-pos[0],aim[1]-pos[1];length=max(1,math.hypot(dx,dy));end=(pos[0]+dx/length*75,pos[1]+dy/length*75)
            if t<12.62:
                c.line([end,aim],(91,156,163),2);c.ellipse(aim,4.2,4.2,MINT)
            robot(c,pos,t,target=aim,hand=end,grasp=1.-ease((t-12.60)/.25),scale=1.05)
        else:
            q=ease((t-12.85)/1.6);center=point(DEST,(350,604),q);theta=-math.pi/4*q
            corners=[add(center,rotate(v,theta)) for v in ((0,-SIDE),(SIDE,0),(0,SIDE),(-SIDE,0))]
            c.line(corners+[corners[0]],INK,3.5)
            if t>14.45:
                # Length label is a side of the final upright square, not a diagonal.
                r=SIDE/math.sqrt(2);A=(center[0]-r,center[1]-r);B=(center[0]+r,center[1]-r);C=(center[0]+r,center[1]+r)
                c.measure(B,A,'√2',offset=30,fill=MINT);c.measure(C,B,'√2',offset=30,fill=MINT)
                c.ellipse(center,34,34,(30,60,74),INK,2);c.text('2',center,39,INK)
                if t>=14.68:c.text('√2 × √2 = 2',(350,823),39,MINT)
            jump=math.sin(math.pi*clamp((t-14.52)/.55))*36+math.sin(math.pi*clamp((t-15.39)/.55))*23
            pos=(502,891-jump+3*math.sin(t*6));robot(c,pos,t,target=center,scale=1.10,mood='happy' if t>14.45 else 'curious')
            # Brief original geometric celebration, no stock effects.
            for j in range(12):
                age=t-14.57-j*.025
                if 0<age<.8:
                    ang=j*2.399963;rad=15+92*age;px=502+rad*math.cos(ang);py=855+rad*math.sin(ang)+55*age*age
                    cp=[(px,py-4),(px+3,py+3),(px-3,py+3)];c.polygon(cp,color(MINT if j%2 else CORAL,(27,39,64),age/.8))
    return c.finish()


def foley(path,duration=DURATION,rate=48000):
    """Original non-musical mechanical/air Foley. Event times derive from actions.
    Uses filtered noise and damped transients, no melody or imported score.
    """
    import wave
    from scipy.signal import butter,sosfilt
    rng=np.random.default_rng(42);n=round(duration*rate);out=np.zeros((n,2))
    def event(start,length,amp,kind,pan=0.):
        k=round(length*rate);t=np.arange(k)/rate;a=rng.normal(size=k)
        if kind=='slide':
            a=sosfilt(butter(2,[280,2700],fs=rate,btype='bandpass',output='sos'),a);env=np.sin(np.pi*t/length)**1.5
        elif kind=='swish':
            a=sosfilt(butter(2,[1000,7200],fs=rate,btype='bandpass',output='sos'),a);env=np.sin(np.pi*t/length)**2
        else:
            a=sosfilt(butter(2,[100,2100],fs=rate,btype='bandpass',output='sos'),a);env=np.minimum(t/.006,1)*np.exp(-t/(length*.21));a+=.3*np.sin(2*np.pi*90*t)*np.exp(-t*48)
        v=amp*env*a;i=round(start*rate);k=min(k,n-i)
        if k>0:out[i:i+k,0]+=v[:k]*(1-.25*pan);out[i:i+k,1]+=v[:k]*(1+.25*pan)
    event(.32,.44,.038,'swish',-.5);event(1.34,2.03,.024,'slide');event(3.43,.22,.11,'tap');event(4.62,.92,.032,'slide');event(5.58,.72,.036,'swish');event(6.30,.75,.054,'swish',-.6);event(7.78,.72,.054,'swish',.6)
    for i,(start,end) in enumerate(zip(START_TIMES,END_TIMES)):
        event(start,end-start,.032,'swish',-.4 if i%2==0 else .4);event(end,.17,.13,'tap')
    event(12.85,1.60,.035,'slide');event(14.45,.22,.11,'tap');event(14.57,.34,.037,'swish');event(15.39,.22,.038,'swish')
    peak=np.max(np.abs(out));out*=min(1.,.65/max(1e-8,peak));pcm=(out*32767).astype('<i2')
    with wave.open(str(path),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate);f.writeframes(pcm.tobytes())


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--width',type=int,choices=[540,720,1080],default=720);p.add_argument('--fps',type=int,choices=[24,30],default=30);p.add_argument('--still',type=float);p.add_argument('--foley',action='store_true');a=p.parse_args()
    if a.output.exists():raise FileExistsError(a.output)
    if a.still is not None:
        if not 0<=a.still<DURATION:raise ValueError('timestamp invalid')
        frame(a.still,a.width).save(a.output);return
    w=a.width;h=w*16//9;count=round(DURATION*a.fps);now=time.monotonic()
    with tempfile.TemporaryDirectory() as temp:
        raw=Path(temp)/'silent.mp4' if a.foley else a.output
        cmd=['ffmpeg','-hide_banner','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(a.fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(raw)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            try:
                for i in range(count):
                    proc.stdin.write(frame(i/a.fps,w).tobytes())
                    if (i+1)%(a.fps*3)==0:print(f'Frames {i+1}/{count}; {time.monotonic()-now:.1f}s',flush=True)
            finally:proc.stdin.close()
            if proc.wait():raise RuntimeError('encoder failed')
        if a.foley:
            wav=Path(temp)/'events.wav';foley(wav);subprocess.run(['ffmpeg','-hide_banner','-v','error','-nostdin','-n','-i',str(raw),'-i',str(wav),'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(a.output)],check=True)
    print(f'Completed {time.monotonic()-now:.2f}s',flush=True)
if __name__=='__main__':main()
