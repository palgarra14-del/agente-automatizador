"""Original mechanically exact Tusi couple visual demonstration, silent review.
R=2r, inner disk counter-rotates once per orbit; a perimeter marker traces a
straight diameter. Geometry represented by a 3D SDF, each frame ray marched.
"""
import argparse
import subprocess
import time
from pathlib import Path
from PIL import ImageDraw,ImageFont
from render_asmr_shader import gl_renderer

DURATION=8
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
REG='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'

def annotate(im,t):
    # Minimal titles outside the mechanism. One question, one mathematical payoff.
    w,h=im.size;d=ImageDraw.Draw(im)
    big=ImageFont.truetype(FONT,round(w*.059));small=ImageFont.truetype(REG,round(w*.038))
    if t<4.2:
        d.text((w/2,h*.155),'Can two circles',font=big,fill=(229,240,240),anchor='mm')
        d.text((w/2,h*.195),'draw a straight line?',font=big,fill=(229,240,240),anchor='mm')
    else:
        d.text((w/2,h*.164),'A perfect straight line.',font=big,fill=(120,244,227),anchor='mm')
        d.text((w/2,h*.216),'Outer radius = 2 × inner radius',font=small,fill=(196,221,225),anchor='mm')
    return im

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path);p.add_argument('--width',type=int,choices=[360,540,720],default=540);p.add_argument('--fps',type=int,choices=[24,30],default=24);p.add_argument('--still',type=float)
    a=p.parse_args();w=a.width;h=w*16//9
    if a.output.exists():raise FileExistsError(a.output)
    if a.still is not None and not 0<=a.still<=DURATION:raise ValueError('timestamp outside shot')
    render=gl_renderer(w,h,Path(__file__).with_name('tusi_machine.frag').read_text());start=time.monotonic()
    if a.still is not None:annotate(render(a.still),a.still).save(a.output)
    else:
        cmd=['ffmpeg','-hide_banner','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(a.fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(a.output)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            try:
                for i in range(DURATION*a.fps):
                    t=i/a.fps;proc.stdin.write(annotate(render(t),t).tobytes())
                    if (i+1)%a.fps==0:print(f'Frames {i+1}/{DURATION*a.fps}; {time.monotonic()-start:.1f}s',flush=True)
            finally:proc.stdin.close()
            if proc.wait():raise RuntimeError('encoder failed')
    print(f'Completed {time.monotonic()-start:.2f}s',flush=True)
if __name__=='__main__':main()
