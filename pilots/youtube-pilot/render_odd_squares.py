"""One original educational Short. No network, AI calls, music, or upload.
Supply an authorized 32-second narration WAV. Render into a *new* bundle.
Pillow + ffmpeg; 2 encoder threads; deterministic geometry and captions.
"""
import argparse
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DURATION = 1080, 1920, 30, 32
BG, INK, SOFT = "#101A28", "#F5F5EA", "#A9BDCD"
COLORS = ["#F9D879", "#65DCC8", "#F7A27E", "#A3B4FF", "#E0AAEC"]
FONT_DIRS = [Path("/usr/share/fonts/truetype/dejavu"), Path("/usr/share/fonts/TTF"),
             Path("/usr/share/fonts/noto"), Path("/usr/share/fonts/truetype/noto")]
CUES = [
    (0.2, 2.6, "What happens when you add\nonly odd numbers?"),
    (3.17, 4.2, "Watch the squares."),
    (4.7, 5.86, "Start with one tile."),
    (6.38, 9.10, "Three more make a\ntwo by two square."),
    (9.55, 10.78, "Add five more."),
    (11.29, 13.60, "Now it's three by three."),
    (14.13, 16.79, "Add seven more,"),
    (17.19, 19.10, "and the next square\nis four by four."),
    (19.56, 22.09, "Every new layer uses\nthe next odd number."),
    (22.65, 27.00, "That's why the sum of the\nfirst n odd numbers is n²."),
    (27.61, 29.67, "So what comes after sixteen?"),
    (30.35, 31.32, "Twenty-five.")
]
# Stage boundaries aligned to the recorded narration.
STAGES = [(0.0, 1, "1 = 1²", "One tile"),
          (6.38, 2, "1 + 3 = 2²", "Add three"),
          (9.55, 3, "1 + 3 + 5 = 3²", "Add five"),
          (14.13, 4, "1 + 3 + 5 + 7 = 4²", "Add seven"),
          (30.05, 5, "1 + 3 + 5 + 7 + 9 = 5²", "Add nine")]


@lru_cache(maxsize=64)
def font(sz, bold=False):
    for directory in FONT_DIRS:
        for name in (["DejaVuSans-Bold.ttf", "NotoSans-Bold.ttf"] if bold else
                     ["DejaVuSans.ttf", "NotoSans-Regular.ttf"]):
            p = directory / name
            if p.exists():
                return ImageFont.truetype(str(p), sz)
    raise RuntimeError("DejaVu Sans or Noto Sans font required")


F38, F43, F48, F54, F66, F72, F88 = [font(n, n not in (38, 43)) for n in (38, 43, 48, 54, 66, 72, 88)]


def centered(draw, text, y, f, color=INK):
    draw.text((500, y), text, font=f, fill=color, anchor="mt")


def fitted(draw, text, y, max_width=820, initial=62, color=INK):
    for size in range(initial, 31, -2):
        f = font(size, True)
        if draw.textlength(text, font=f) <= max_width:
            centered(draw, text, y, f, color)
            return
    raise ValueError("Text does not fit")


def base():
    image = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(image)
    # Subtle editorial grid; content avoids the right-side and bottom Shorts UI.
    for y in range(90, 1630, 80):
        d.line((72, y, 928, y), fill="#1B2B3D", width=1)
    for x in range(72, 929, 80):
        d.line((x, 90, x, 1610), fill="#1B2B3D", width=1)
    d.rounded_rectangle((76, 80, 320, 136), radius=20, fill="#293A49")
    d.text((198,108),"ELITE CLIPS",font=F38,fill=SOFT,anchor="mm")
    d.text((918,108),"VISUAL PROOF",font=F38,fill=SOFT,anchor="rm")
    return image


BASE = base()


def frame(t):
    im = BASE.copy()
    d = ImageDraw.Draw(im)
    stage_start, n, eq, label = max((s for s in STAGES if s[0] <= t), key=lambda s:s[0])
    if t < 4.7:
        centered(d, "ODD NUMBERS", 215, F88)
        centered(d, "BUILD SQUARES", 320, F72, COLORS[1])
    elif 19.5 <= t < 27.6:
        centered(d, "THE PATTERN", 225, F88)
        centered(d, "One new L-shaped layer", 340, F48, SOFT)
    elif 27.6 <= t < 30.05:
        centered(d, "WHAT'S NEXT?", 225, F88)
        centered(d, "16 + 9 = ?", 340, F72, COLORS[4])
    else:
        centered(d, label.upper(), 215, F88, COLORS[n-1])
        eq_size = 54 if n < 5 else 43
        fitted(d, eq, 350, initial=eq_size)
    # One permanent coordinate system reveals the L-shaped growth.
    tile, gap = 128, 12
    ox, oy = 158, 492
    for row in range(5):
        for col in range(5):
            x, y = ox + col * (tile+gap), oy + row * (tile+gap)
            d.rounded_rectangle((x,y,x+tile,y+tile),radius=18,fill="#192A3A",outline="#2C4355",width=3)
    for row in range(n):
        for col in range(n):
            layer = max(row,col)
            x, y = ox+col*(tile+gap),oy+row*(tile+gap)
            # Animate each fresh layer in a staggered sequence, leaving earlier tiles fixed.
            sequence = col if row == n-1 else n + row
            elapsed = (t-stage_start) - sequence * 0.045 if layer == n-1 else 1
            q = max(0,min(1,elapsed/0.30))
            q = 1-(1-q)**3
            if q <= 0:
                continue
            pad = int((1-q)*tile/2)
            d.rounded_rectangle((x+pad,y+pad,x+tile-pad,y+tile-pad),
                                radius=max(1,int(18*q)),fill=COLORS[layer])
            if q > 0.85:
                d.rounded_rectangle((x+8,y+7,x+tile-8,y+17),radius=5,fill="#FFFFFF")
    # The number is always the square on-screen, with an explicit reveal.
    if 19.5 <= t < 27.6:
        fitted(d, "1 + 3 + ··· + (2n − 1) = n²", 1232, initial=51, color=COLORS[1])
    elif 27.6 <= t < 30.05:
        centered(d, "Next layer: +9", 1232, F54, COLORS[4])
    else:
        centered(d, f"{n*n} {'tile' if n == 1 else 'tiles'}  •  {n} × {n}", 1232, F54)
    # Readable short subtitle cards in the safe area.
    caption = next((s for a,b,s in CUES if a <= t < b), "")
    if caption:
        d.rounded_rectangle((80,1355,920,1531),radius=25,fill="#07111D",
                            outline="#3B5060",width=2)
        lines=caption.split("\n")
        for i,line in enumerate(lines):
            fitted(d,line,1380+i*62 if len(lines)>1 else 1410,initial=51,max_width=780)
    d.rounded_rectangle((80,1595,920,1609),radius=7,fill="#293A49")
    d.rounded_rectangle((80,1595,80+max(8,int(840*t/DURATION)),1609),radius=7,fill=COLORS[1])
    return im


def timecode(t):
    ms=round(t*1000)
    return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d},{ms%1000:03d}"


def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def render(narration, output):
    output.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(narration,output/"narration.wav")
    shutil.copyfile(__file__,output/"visual-source.py")
    with (output/"captions.srt").open("w") as f:
        for i,(a,b,caption) in enumerate(CUES,1):
            f.write(f"{i}\n{timecode(a)} --> {timecode(b)}\n{caption}\n\n")
    # Silence is preserved; normalize speech only, no music.
    command=["ffmpeg","-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgb24",
             "-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(output/"narration.wav"),
             "-map","0:v:0","-map","1:a:0","-c:v","libx264","-threads","2","-preset","veryfast",
             "-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
             "-af","loudnorm=I=-16:LRA=11:TP=-1.5","-ar","48000","-t",str(DURATION),
             "-movflags","+faststart",str(output/"short.mp4")]
    p=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for i in range(DURATION*FPS):
            p.stdin.write(frame(i/FPS).tobytes())
        p.stdin.close()
        if p.wait()!=0:
            raise RuntimeError("ffmpeg failed")
    except BaseException:
        p.kill()
        p.wait()
        raise
    entries=[("visual-source.py","visual","owned","Original code and geometric artwork authored for this pilot."),
             ("narration.wav","narration","generated","Original synthetic spoken narration supplied for this pilot; no music."),
             ("captions.srt","captions","owned","Original script captions timed to the supplied narration.")]
    assets=[dict(path=name,role=role,rights=rights,evidence=evidence,sha256=sha(output/name))
            for name,role,rights,evidence in entries]
    script=" ".join(c.replace("\n"," ") for _,_,c in CUES)
    manifest=dict(version=1,format="short",title="Why Odd Numbers Build Perfect Squares",
                  description="A visual proof of why the first n odd numbers add up to n squared.",
                  language="en",producer="youtube-pilot-prototype",script=script,
                  originalContribution="Animated layered square proof with original diagram, explanation and captions.",
                  media="short.mp4",syntheticDisclosure=True,madeForKids=False,
                  claims=[dict(claim="The first n positive odd integers sum to n squared.",
                               evidence="Direct proof: layer k has k top/bottom row cells plus k-1 remaining column cells, totaling 2k-1. Thus the accumulated k-by-k square has k² cells.")],
                  assets=assets)
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(output/"short.mp4")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("narration",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    render(args.narration,args.output)
