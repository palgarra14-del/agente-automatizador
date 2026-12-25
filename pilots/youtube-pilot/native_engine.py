"""Bounded native render dispatch and draft-only technical quality report.
No external APIs, automatic uploads, schedules or publishing. Each command
uses exactly one named scene; preflight is required before a full render.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).parent
PROFILES={
    'asmr_sand':dict(script='render_granular_bed.py',duration=8,preflight=[.0,4.,7.8],sound=['--foley'],limit='Shallow conservative heightfield; no individual grains or human dynamics.'),
    'math_tusi':dict(script='render_tusi_machine.py',duration=8,preflight=[.0,3.2,6.6],sound=[],limit='Ideal rolling geometry; silent visual draft.'),
    'math_story':dict(script='render_math_story.py',duration=18,preflight=[1.,4.05,10.6,16.],sound=['--foley'],widths=[540,720,1080],sound_missing='story Foley missing',limit='Original 2D character story; listening and editorial review pending.'),
}

def sha256(path):
    with open(path,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def technical_errors(meta,profile):
    streams=meta.get('streams',[])
    video=[s for s in streams if s.get('codec_type')=='video']
    audio=[s for s in streams if s.get('codec_type')=='audio']
    errors=[]
    if len(video)!=1:return ['exactly one video stream required']
    v=video[0];w,h=v.get('width',0),v.get('height',0)
    if w<540 or h*9!=w*16:errors.append('expected vertical 9:16 >=540px')
    try:
        m,n=map(int,v['avg_frame_rate'].split('/'));fps=m/n
        if fps not in (24,30):errors.append('expected 24 or 30 fps')
        if abs(int(v['nb_frames'])-fps*profile['duration'])>1:errors.append('unexpected video frame count')
        if abs(float(meta['format']['duration'])-profile['duration'])>.15:errors.append('unexpected duration')
    except (ValueError,TypeError,KeyError,ZeroDivisionError):errors.append('invalid frame metadata')
    if v.get('codec_name')!='h264' or v.get('pix_fmt')!='yuv420p':errors.append('unsupported output encoding')
    if profile['sound'] and not audio:errors.append(profile.get('sound_missing','ASMR sound missing'))
    return errors

def inspect(media,scene):
    profile=PROFILES[scene]
    result=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(media)],check=True,capture_output=True,text=True,timeout=30)
    metadata=json.loads(result.stdout);errors=technical_errors(metadata,profile)
    decode=subprocess.run(['ffmpeg','-hide_banner','-v','error','-xerror','-threads','2','-i',str(media),'-f','null','-'],capture_output=True,text=True,timeout=120)
    if decode.returncode:errors.append('full decode failed')
    return dict(scene=scene,sha256=sha256(media),resolution=[[s.get('width'),s.get('height')] for s in metadata['streams'] if s.get('codec_type')=='video'],technical_errors=errors,technical_pass=not errors,publication_ready=False,review_required=['visual continuity and texture/material fidelity','independent mathematical/physical claim check','full audio listening and sync','originality, rights and channel fit'],known_limit=profile['limit'])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['preflight','render','inspect']);p.add_argument('scene',choices=PROFILES);p.add_argument('output',type=Path);p.add_argument('--width',type=int,choices=[540,720,1080],default=540);p.add_argument('--fps',type=int,choices=[24,30],default=24);p.add_argument('--approved-preflight',type=Path)
    a=p.parse_args();profile=PROFILES[a.scene]
    if a.mode!='inspect' and a.width not in profile.get('widths',[540,720]):raise SystemExit('width unsupported for selected scene')
    if a.mode=='inspect':
        print(json.dumps(inspect(a.output,a.scene),indent=2));return
    base=[sys.executable,str(ROOT/profile['script'])]
    if a.mode=='preflight':
        a.output.mkdir(parents=True,exist_ok=False)
        for t in profile['preflight']:
            subprocess.run(base+[str(a.output/f'{t:.1f}.png'),'--width',str(a.width),'--fps',str(a.fps),'--still',str(t)],check=True,timeout=90)
        plan=dict(scene=a.scene,width=a.width,fps=a.fps,frames={f'{t:.1f}.png':sha256(a.output/f'{t:.1f}.png') for t in profile['preflight']},approved=False)
        (a.output/'preflight.json').write_text(json.dumps(plan,indent=2));return
    # The approval is a local human review of three stills. This is not permission to publish.
    if not a.approved_preflight:raise SystemExit('render requires reviewed preflight.json')
    approval=json.loads(a.approved_preflight.read_text())
    if approval.get('approved') is not True or approval.get('scene')!=a.scene or approval.get('width')!=a.width or approval.get('fps')!=a.fps:
        raise SystemExit('preflight not approved for this render')
    expected={f'{t:.1f}.png' for t in profile['preflight']}
    if set(approval.get('frames',{}))!=expected or any(not (a.approved_preflight.parent/k).is_file() or sha256(a.approved_preflight.parent/k)!=v for k,v in approval['frames'].items()):
        raise SystemExit('preflight images missing or modified')
    if a.output.exists() or a.output.with_suffix('.review.json').exists():raise FileExistsError(a.output)
    subprocess.run(base+[str(a.output),'--width',str(a.width),'--fps',str(a.fps)]+profile['sound'],check=True,timeout=240)
    report=inspect(a.output,a.scene);a.output.with_suffix('.review.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
    if not report['technical_pass']:raise SystemExit(2)
if __name__=='__main__':main()
