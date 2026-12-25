"""Native sequential physical-surface preview. No generated/imported assets.
Uses a conservative heightfield, not a granular particle solver. The renderer
receives each freshly computed surface; no image panning or hard-coded dents.
"""
import argparse
import os
import subprocess
import time
import tempfile
from pathlib import Path
import numpy as np
from granular_heightfield import GranularBed,tool_pose
from render_asmr_shader import gl_renderer

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    p.add_argument('--width',type=int,choices=[270,360,540,720],default=540)
    p.add_argument('--fps',type=int,choices=[24,30],default=24)
    p.add_argument('--still',type=float);p.add_argument('--foley',action='store_true',help='add original simulation-driven synthetic sound')
    a=p.parse_args();w=a.width;h=w*16//9
    if a.output.exists():raise FileExistsError(a.output)
    if a.still is not None and not 0<=a.still<=8:raise ValueError('timestamp outside shot')
    bed=GranularBed();render=gl_renderer(w,h,Path(__file__).with_name('granular_bed.frag').read_text(),(bed.c.nx,bed.c.nz))
    then=time.monotonic();n=round(bed.c.duration*a.fps)
    if a.still is not None:
        for i in range(round(2*a.fps*a.still)+1):bed.step(i/(a.fps*2))
        render(a.still,bed.height,tool_pose(a.still)).save(a.output)
    else:
        events=[]
        scratch=tempfile.TemporaryDirectory() if a.foley else None
        raw=Path(scratch.name)/'silent.mp4' if scratch else a.output
        cmd=['ffmpeg','-hide_banner','-v','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(a.fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(raw)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            try:
                for i in range(n):
                    effort=[0.,0.]
                    for j in range(2):
                        bed.step((2*i+j)/(a.fps*2));effort[0]+=bed.removed;effort[1]+=bed.relaxed
                    events.append(effort)
                    t=(2*i+1)/(a.fps*2)
                    proc.stdin.write(render(t,bed.height,tool_pose(t)).tobytes())
                    if (i+1)%a.fps==0:print(f'Frames {i+1}/{n}, volume drift {bed.volume-bed.initial_volume:.2g}, elapsed {time.monotonic()-then:.1f}s',flush=True)
            finally:proc.stdin.close()
            if proc.wait():raise RuntimeError('encoder failed')
        if scratch:
            from granular_audio import synthesize,write_wav
            wav=Path(scratch.name)/'foley.wav';write_wav(wav,synthesize(events,a.fps))
            subprocess.run(['ffmpeg','-hide_banner','-v','error','-nostdin','-n','-i',str(raw),'-i',str(wav),'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(a.output)],check=True)
            scratch.cleanup()
    print(f'Completed {time.monotonic()-then:.2f}s',flush=True)
if __name__=='__main__':main()
