"""Editorial photo-based prototype: 29-second original narrated ranking.
Uses exclusively local, authorized visual assets and supplied narration.
No generation providers, accounts or network. Two encoder threads, one shot
at a time; original annotations and explanatory diagrams.
"""
import argparse
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,DURATION=1080,1920,30,29
WHITE,YELLOW,DARK="#F8FAFC","#E8FC74","#101B28"
STYLES=("editorial","cinematic")
REVEAL_AT={"depth":7.40,"microbes":13.90,"no_crater":20.98}
CREAM,GOLD,INK="#FFF5E3","#FFD078","#101820"
CREDITS={
 "bluehole.jpg": ("NASA Earth Observatory / Jesse Allen", "https://science.nasa.gov/earth/earth-observatory/great-blue-hole-belize-37741/", "public-domain"),
 "bluehole_aerial.jpg": ("The TerraMar Project · CC BY 2.0", "https://commons.wikimedia.org/wiki/File:Belize_Blue_Hole.jpg | https://creativecommons.org/licenses/by/2.0/ | resized and framed", "licensed"),
 "natron.jpg": ("NASA Earth Observatory / Joshua Stevens · USGS", "https://science.nasa.gov/earth/earth-observatory/lake-natron-tanzania-90191/", "public-domain"),
 "richat.jpg": ("NASA Earth Observatory / Lauren Dauphin · USGS", "https://science.nasa.gov/earth/earth-observatory/eyeing-the-richat-structure/", "public-domain"),
}
POLICY="NASA general reuse policy: https://science.nasa.gov/earth/faq/"
# Boundaries in seconds. Crop (w,h,x,y) from verified original pixels.
# Full-bleed, inset illustration and original schematic use different framing.
SHOTS=[
 (0,1.05,"natron.jpg",(756,1344,1000,90),"full","","These look\nunreal.",""),
 (1.05,2.1,"richat.jpg",(675,1200,570,0),"full","","These look\nunreal.",""),
 (2.1,3.35,"bluehole.jpg",(1008,1792,102,4),"full","","But they're real.",""),
 (3.35,5.95,"bluehole.jpg",(1008,1792,102,4),"full","03  /  BELIZE","GREAT BLUE HOLE","marker"),
 (5.95,9.55,"bluehole_aerial.jpg",None,"inset","03  /  BELIZE","An underwater cave","depth"),
 (9.55,12.46,"natron.jpg",(855,1520,945,0),"full","02  /  TANZANIA","LAKE NATRON",""),
 (12.46,16.0,"natron.jpg",(630,1120,1130,140),"full","02  /  TANZANIA","Why is it red?","microbes"),
 (16.0,19.13,"richat.jpg",(675,1200,570,0),"full","01  /  MAURITANIA","EYE OF THE SAHARA",""),
 (19.13,23.12,"richat.jpg",(675,1200,570,0),"full","01  /  MAURITANIA","40 km across","no_crater"),
 (23.12,26.15,"richat.jpg",None,"inset","01  /  MAURITANIA","Not an impact crater","dome"),
 (26.15,29.0,"richat.jpg",(675,1200,570,0),"full","","Which looks\nmost unreal?",""),
]
CUES=[
 (0.10,1.54,"These three photos look unreal."),
 (1.88,2.88,"But every one is real."),
 (3.40,5.56,"Number three: Belize's\nGreat Blue Hole."),
 (5.95,7.40,"This underwater cave"),
 (7.40,9.12,"is about 125 metres deep."),
 (9.58,11.96,"Number two: Lake Natron\nin Tanzania."),
 (12.46,13.60,"Those pink and red colours?"),
 (13.90,15.46,"They're caused by\nsalt-loving microbes."),
 (16.04,18.55,"And number one,\nthe Eye of the Sahara."),
 (19.12,20.57,"It's 40 kilometres across."),
 (20.98,22.62,"It looks like a meteor crater,"),
 (23.12,25.51,"but it's actually a giant\neroded dome of rock."),
 (26.24,28.35,"Which one looks the most unreal?"),
]
FONT_DIRS=[Path("/usr/share/fonts/truetype/dejavu"),Path("/usr/share/fonts/TTF"),Path("/usr/share/fonts/noto")]
@lru_cache(maxsize=64)
def font(size,bold=True):
    for directory in FONT_DIRS:
        for name in (["DejaVuSans-Bold.ttf","NotoSans-Bold.ttf"] if bold else ["DejaVuSans.ttf","NotoSans-Regular.ttf"]):
            if (directory/name).exists():
                return ImageFont.truetype(str(directory/name),size)
    raise RuntimeError("DejaVu Sans or Noto Sans font required")

def text(d,s,x,y,maxw=850,size=76,fill=WHITE,bold=True):
    for n in range(size,23,-2):
        f=font(n,bold)
        if all(d.textlength(line,font=f)<=maxw for line in s.split("\n")):
            d.multiline_text((x,y),s,font=f,fill=fill,spacing=5,stroke_width=1,stroke_fill="#162232")
            return
    raise ValueError(f"text does not fit: {s}")

def scrim(d):
    # Pure graphic overlay: no source image edits. FFmpeg crops and animates footage.
    for y in range(470):
        a=int(184*(1-y/470)**1.4)
        d.line((0,y,W,y),fill=(6,13,22,a))
    for y in range(1150,H):
        a=int(218*((y-1150)/(H-1150))**1.25)
        d.line((0,y,W,y),fill=(6,13,22,a))

@lru_cache(maxsize=32)
def display_font(size):
    for directory in FONT_DIRS:
        for name in ("DejaVuSansCondensed-Bold.ttf","NotoSans-Bold.ttf"):
            if (directory/name).exists():
                return ImageFont.truetype(str(directory/name),size)
    return font(size)

def display(d,s,x,y,maxw=820,size=108,fill=CREAM):
    for n in range(size,39,-2):
        f=display_font(n)
        if all(d.textlength(line,font=f)<=maxw for line in s.split("\n")):
            d.multiline_text((x,y),s,font=f,fill=fill,spacing=0,stroke_width=1,stroke_fill=INK)
            return
    raise ValueError(f"display text does not fit: {s}")

def cinematic_overlay(shot,path,reveal_path=None):
    a,b,source,crop,layout,kicker,title,detail=shot
    im=Image.new("RGBA",(W,H),(0,0,0,0))
    d=ImageDraw.Draw(im)
    if layout=="full":
        # Localized scrims; preserve the subject's mid-frame color and texture.
        for y in range(510):
            d.line((0,y,W,y),fill=(9,14,20,int(202*(1-y/510)**1.5)))
        for y in range(1140,H):
            d.line((0,y,W,y),fill=(9,14,20,int(231*((y-1140)/(H-1140))**1.25)))
    if kicker:
        number,location=kicker.split("  /  ",1)
        d.rounded_rectangle((64,155,183,238),radius=10,fill=GOLD)
        display(d,number,79,157,maxw=92,size=64,fill=INK)
        text(d,location,205,170,maxw=600,size=41,fill=CREAM)
        if detail in ("marker","depth","","dome"):
            titles={"GREAT BLUE HOLE":"GREAT BLUE\nHOLE","LAKE NATRON":"LAKE\nNATRON",
                    "EYE OF THE SAHARA":"EYE OF THE\nSAHARA","An underwater cave":"UNDERWATER\nCAVE",
                    "Not an impact crater":"NOT AN IMPACT\nCRATER."}
            display(d,titles.get(title,title),64,267,size=101 if layout=="full" else 86)
        elif detail=="microbes":
            display(d,"WHY RED?",64,267,size=115)
        elif detail=="no_crater":
            display(d,"40 KM ACROSS",64,267,size=100)
    else:
        if a<2.1:
            display(d,"THIS IS\nEARTH?",64,212,size=142)
        elif a<3.35:
            display(d,"REAL\nPHOTOS.",64,212,size=142,fill=CREAM)
        else:
            display(d,"WHICH IS\nMOST UNREAL?",64,212,size=109)
    if layout=="inset":
        # Aerial and full satellite images retain aspect ratio and original credit marks.
        d.rounded_rectangle((39,490,1041,1092),radius=4,outline=(255,245,227,150),width=3)
    if detail=="marker":
        # Static camera for this shot: marker must remain attached to the identified feature.
        d.ellipse((477,832,587,942),outline=GOLD,width=10)
        d.line((587,885,805,810),fill=GOLD,width=6)
        text(d,"THE BLUE HOLE",616,734,maxw=245,size=30,fill=GOLD)
    if reveal_path is not None:
        if detail not in REVEAL_AT: raise ValueError("unexpected timed reveal")
        reveal=Image.new("RGBA",(W,H),(0,0,0,0))
        d=ImageDraw.Draw(reveal)
    if detail=="depth":
        d.line((82,1108,82,1310),fill=GOLD,width=6)
        for y in (1108,1310): d.line((65,y,99,y),fill=GOLD,width=5)
        display(d,"125 m",122,1088,size=144,fill=GOLD)
        text(d,"APPROX. DEPTH",125,1243,maxw=700,size=34,fill=CREAM)
    if detail=="microbes":
        display(d,"SALT-LOVING\nMICROBES",64,1050,size=86,fill=GOLD)
    if detail=="no_crater":
        display(d,"A METEOR\nCRATER?",64,1050,size=90,fill=GOLD)
    if detail=="dome":
        # Schematic follows the real image; no implied measurements or crater impact.
        text(d,"UPLIFT + EROSION",64,1105,maxw=850,size=48,fill=GOLD)
        for k,col in enumerate(("#A57B60","#D5AC85","#E7D2AF")):
            points=[(70+x,1262+k*24-int(75*(1-((x-420)/420)**2)**2)) for x in range(0,841,8)]
            d.line(points,fill=col,width=13,joint="curve")
        text(d,"SCHEMATIC · NOT TO SCALE",68,1316,maxw=800,size=26,bold=False,fill=CREAM)
    if reveal_path is not None:
        reveal.save(reveal_path)
        d=ImageDraw.Draw(im)
    # Keep credit out of the platform's right rail and close to its source.
    text(d,CREDITS[source][0],64,1600,maxw=800,size=29,fill=CREAM,bold=False)
    im.save(path)

def overlay(shot,path,style="editorial",reveal_path=None):
    if style=="cinematic":
        return cinematic_overlay(shot,path,reveal_path)
    if style!="editorial":
        raise ValueError(f"unknown style: {style}")
    a,b,source,crop,layout,kicker,title,detail=shot
    im=Image.new("RGBA",(W,H),(0,0,0,0))
    d=ImageDraw.Draw(im)
    if layout=="full": scrim(d)
    if kicker:
        text(d,kicker,72,125,size=42,fill=YELLOW)
        text(d,title,72,194,size=79,maxw=845)
    else:
        text(d,title,72,155,size=106,maxw=850)
    if layout=="inset":
        d.rounded_rectangle((38,368,1042,1085),radius=4,outline=(255,255,255,100),width=3)
    if detail=="marker":
        # Identified hole in the NASA photo, approx center of atoll.
        d.ellipse((477,832,587,942),outline=YELLOW,width=8)
        d.line((587,885,805,810),fill=YELLOW,width=5)
        text(d,"THE HOLE",639,748,maxw=280,size=32,fill=YELLOW)
    if detail=="depth":
        d.line((104,1110,104,1370),fill=YELLOW,width=6)
        d.line((74,1110,134,1110),fill=YELLOW,width=5)
        d.line((74,1370,134,1370),fill=YELLOW,width=5)
        text(d,"125 m",150,1112,maxw=720,size=128,fill=YELLOW)
        text(d,"approximate depth",157,1276,maxw=700,size=45,bold=False)
    if detail=="microbes":
        text(d,"COLOUR FROM\nSALT-LOVING MICROBES",72,1080,size=62,maxw=830,fill=YELLOW)
    if detail=="no_crater":
        text(d,"Looks like a crater.",72,1060,size=64,maxw=820,fill=YELLOW)
    if detail=="dome":
        # Original explanatory cross-section, explicitly not a scale model.
        text(d,"ROCK UPLIFT + EROSION",68,1090,maxw=850,size=51,fill=YELLOW)
        for k,col in enumerate(["#B58B64","#D7B691","#AC7250"]):
            points=[(85+x,1300+k*33-int(92*(1-((x-420)/420)**2)**2)) for x in range(0,841,8)]
            d.line(points,fill=col,width=13,joint="curve")
        d.line((85,1195,925,1195),fill=YELLOW,width=4)
        text(d,"ERODED SURFACE · SCHEMATIC",82,1350,maxw=840,size=28,bold=False,fill="#D9E5EB")
    # Credits are also in the description and manifest. No NASA endorsement.
    text(d,CREDITS[source][0],72,1630,maxw=860,size=28,fill="#DCE5ED",bold=False)
    im.save(path)

def ass_time(t):
    cs=round(t*100)
    return f"{cs//360000}:{(cs//6000)%60:02}:{(cs//100)%60:02}.{cs%100:02}"

def srt_time(t):
    ms=round(t*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"

def cinematic_caption(caption):
    # Phrase-based emphasis; no fabricated word-level timestamps.
    lines={
        "These three photos look unreal.":"These three photos\nlook unreal.",
        "But every one is real.":"But every one\nis real.",
        "Number three: Belize's\nGreat Blue Hole.":"Number three: Belize's\nGreat Blue Hole.",
        "is about 125 metres deep.":"is about\n125 metres deep.",
        "Number two: Lake Natron\nin Tanzania.":"Number two: Lake\nNatron in Tanzania.",
        "Those pink and red colours?":"Those pink\nand red colours?",
        "It's 40 kilometres across.":"It's 40 kilometres\nacross.",
        "It looks like a meteor crater,":"It looks like\na meteor crater,",
        "Which one looks the most unreal?":"Which one looks\nthe most unreal?",
        "but it's actually a giant\neroded dome of rock.":"but it's actually a giant\neroded dome of rock.",
    }
    caption=lines.get(caption,caption)
    # Preserve the spoken words, highlighting only a meaningful phrase.
    for keyword in ("125 metres","pink","salt-loving microbes","40 kilometres","meteor crater","eroded dome","unreal","is real"):
        if keyword in caption:
            caption=caption.replace(keyword,r"{\c&H78D0FF&}"+keyword+r"{\c&HE3F5FF&}",1)
            break
    return r"{\fad(65,40)}"+caption.replace("\n",r"\N")

def write_subtitles(output,style="editorial"):
    ass="[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Main,DejaVu Sans,55,&H00FFFFFF,&H00FFFFFF,&H00111A25,&HAA000000,-1,0,0,0,100,100,0,0,1,6,2,2,72,150,390,1\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    if style=="cinematic":
        # Condensed, consistent two-line treatment. Higher than native Shorts metadata.
        ass=ass.replace("Main,DejaVu Sans,55,&H00FFFFFF,&H00FFFFFF,&H00111A25,&HAA000000,-1,0,0,0,100,100,0,0,1,6,2,2,72,150,390,1",
                        "Main,DejaVu Sans Condensed,68,&H00E3F5FF,&H00E3F5FF,&H00182010,&HAA000000,-1,0,0,0,100,100,0,0,1,7,1,2,64,200,390,1")
    elif style!="editorial":
        raise ValueError(f"unknown style: {style}")
    srt=""
    for i,(start,end,caption) in enumerate(CUES,1):
        styled=cinematic_caption(caption) if style=="cinematic" else caption.replace("\n",r"\N")
        ass+=f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Main,,0,0,0,,{styled}\n"
        srt+=f"{i}\n{srt_time(start)} --> {srt_time(end)}\n{caption}\n\n"
    (output/"captions.ass").write_text(ass)
    (output/"captions.srt").write_text(srt)

def run(args,cwd=None):
    subprocess.run(args,cwd=cwd,check=True)
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def validate():
    assert len(SHOTS)>5
    assert SHOTS[0][0]==0 and SHOTS[-1][1]==DURATION
    for i,s in enumerate(SHOTS):
        assert s[0]<s[1] and s[2] in CREDITS
        if i: assert s[0]==SHOTS[i-1][1]
    for i,(a,b,c) in enumerate(CUES):
        assert 0<=a<b<=DURATION and c.strip()
        if i: assert a>=CUES[i-1][1]

def render(assets,narration,output,style="editorial"):
    validate()
    if style not in STYLES: raise ValueError(f"unknown style: {style}")
    assets,narration,output=assets.resolve(),narration.resolve(),output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    (output/"shots").mkdir()
    shutil.copyfile(__file__,output/"visual-source.py")
    shutil.copyfile(narration,output/"narration.wav")
    for f in CREDITS: shutil.copyfile(assets/f,output/f)
    write_subtitles(output,style)
    for i,shot in enumerate(SHOTS):
        render_shot(output,i,shot,style)
    finish(output,style)

def render_shot(output,i,shot,style):
    a,b,source,crop,layout,*_=shot
    n=round(b*FPS)-round(a*FPS)
    op=output/"shots"/f"overlay-{i:02}.png"
    detail=shot[-1]
    reveal=output/"shots"/f"reveal-{i:02}.png" if style=="cinematic" and detail in REVEAL_AT else None
    overlay(shot,op,style,reveal)
    if layout=="full":
        w,h,x,y=crop
        with Image.open(output/source) as im:
            if x+w>im.width or y+h>im.height:
                raise ValueError(f"crop outside {source}")
        # One decoded still per shot, smooth incremental zoom.
        bg=f"crop={w}:{h}:{x}:{y},scale=2160:3840:flags=bicubic,zoompan=z='1+0.065*on/{max(n-1,1)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s=1080x1920:fps=30"
        if style=="cinematic":
            p=f"on/{max(n-1,1)}"
            ease=f"({p})*({p})*(3-2*({p}))"
            # Alternate discovery (widen) and detail (push); stable marker.
            zoom="1" if shot[-1]=="marker" else (f"1.095-0.085*({ease})" if i in (0,2,5,7,10) else f"1.012+0.085*({ease})")
            bg=f"crop={w}:{h}:{x}:{y},scale=2160:3840:flags=bicubic,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={n}:s=1080x1920:fps=30"
    else:
        # Fit whole image inside the editorial inset, maintaining attribution marks.
        top=490 if style=="cinematic" else 370
        inset_h=600 if style=="cinematic" else 704
        bg=f"scale=1000:{inset_h}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1080:1920:(ow-iw)/2:{top}+({inset_h}-ih)/2:color=0x101B28"
        bg+=f",zoompan=z=1:x=0:y=0:d={n}:s=1080x1920:fps=30"
    if style=="cinematic":
        # Gentle grade (not an invented recoloring of scientific imagery).
        bg+=",eq=contrast=1.025:saturation=1.035:brightness=-0.006"
    # Captions use the global video clock, then reset timestamps per shot.
    filt=f"[0:v]{bg}[bg];[bg][1:v]overlay=0:0:shortest=1[base]"
    args=["ffmpeg","-v","error","-nostdin","-filter_complex_threads","1","-i",source,"-loop","1","-framerate","30","-i",f"shots/overlay-{i:02}.png"]
    label="base"
    if reveal is not None:
        delay=round(REVEAL_AT[detail]*FPS)/FPS-round(a*FPS)/FPS
        args+=["-loop","1","-framerate","30","-i",f"shots/reveal-{i:02}.png"]
        filt+=f";[2:v]format=rgba,fade=t=in:st={delay}:d=0.16:alpha=1[callout];[base][callout]overlay=0:0:shortest=1:enable='gte(t,{delay})'[withcallout]"
        label="withcallout"
    filt+=f";[{label}]setpts=PTS+{round(a*FPS)/FPS}/TB,ass=captions.ass,setpts=PTS-STARTPTS,format=yuv420p[v]"
    # Write a separate temporary file and replace only after a successful encode.
    tmp=f"shots/shot-{i:02}.new.mp4"
    run(args+["-filter_complex",filt,"-map","[v]","-frames:v",str(n),"-c:v","libx264","-threads","2","-preset","veryfast","-crf","20",tmp],cwd=output)
    (output/tmp).replace(output/f"shots/shot-{i:02}.mp4")


def finish(output,style):
    (output/"shots.txt").write_text("".join(f"file 'shots/shot-{i:02}.mp4'\n" for i in range(len(SHOTS))))
    run(["ffmpeg","-v","error","-nostdin","-filter_threads","1","-f","concat","-safe","1","-i","shots.txt","-i","narration.wav","-map","0:v","-map","1:a","-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p,fps=30,tpad=stop_mode=clone:stop_duration=0.4","-c:v","libx264","-threads","2","-preset","veryfast","-crf","20","-color_range","tv","-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-c:a","aac","-b:a","160k","-af","loudnorm=I=-16:LRA=11:TP=-1.5","-ar","48000","-t",str(DURATION),"-movflags","+faststart","short.new.mp4"],cwd=output)
    (output/"short.new.mp4").replace(output/"short.mp4")
    files=[dict(path=f,role="visual",rights=rights,evidence=f"{credit}: {url}; {POLICY}" if rights=="public-domain" else f"{credit}: {url}",sha256=digest(output/f)) for f,(credit,url,rights) in CREDITS.items()]
    for f,role,rights,evidence in [
        ("visual-source.py","visual","owned","Original edited shots, fact annotations and schematic."),
        ("narration.wav","narration","generated","Original synthetic spoken narration supplied for this pilot."),
        ("captions.srt","captions","owned","Original captions aligned with narration."),
        ("captions.ass","captions","owned","Burned-in original captions."),
    ]: files.append(dict(path=f,role=role,rights=rights,evidence=evidence,sha256=digest(output/f)))
    for i in range(len(SHOTS)):
        f=f"shots/overlay-{i:02}.png"
        files.append(dict(path=f,role="visual",rights="owned",evidence="Original annotation graphic and source credit.",sha256=digest(output/f)))
        if style=="cinematic" and SHOTS[i][-1] in REVEAL_AT:
            f=f"shots/reveal-{i:02}.png"
            files.append(dict(path=f,role="visual",rights="owned",evidence="Original, timed reveal of verified factual callout.",sha256=digest(output/f)))
    manifest=dict(version=1,format="short",title="3 Places on Earth That Look Unreal",
        description="Three real places seen from above, ranked by visual surprise (editorial choice).\n"
        +"\n".join(f"{credit}: {url}" for credit,url,_ in CREDITS.values())
        +"\nOriginal narration and annotations. Photos reframed and animated. No NASA endorsement.",
        language="en",producer="youtube-pilot-prototype-02"+("-cinematic" if style=="cinematic" else ""),script=" ".join(c.replace("\n"," ") for _,_,c in CUES),
        originalContribution="Original ranking and explanation, verified facts, multi-shot animated real photographs, contextual callouts and schematic.",
        media="short.mp4",syntheticDisclosure=True,madeForKids=False,
        claims=[dict(claim="Great Blue Hole: approximately 125 metres deep; underwater cave.",evidence=CREDITS["bluehole.jpg"][1]),
                dict(claim="Lake Natron's pink/red colour derives from salt-loving microorganisms.",evidence=CREDITS["natron.jpg"][1]),
                dict(claim="Richat: about 40 km across; eroded uplifted dome, not impact crater.",evidence=CREDITS["richat.jpg"][1])],
        assets=files)
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(output/"short.mp4")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path);p.add_argument("narration",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--style",choices=STYLES,default="editorial")
    a=p.parse_args();render(a.assets,a.narration,a.output,a.style)
