"""Theme-independent clip-first Short assembler. Local authenticated source files only.

No downloads, model calls, music generation, upload, or account access. A passing
technical render is not an editorial approval. Use quality.mjs on the bundle.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

FPS, W, H = 30, 1080, 1920
RIGHTS = {"owned", "generated", "public-domain", "licensed"}
ROLES = {"visual", "narration", "music", "effect"}
MAX_BYTES = 450 * 1024 * 1024


def require(ok, message):
    if not ok:
        raise ValueError(message)


def string(v):
    return isinstance(v, str) and bool(v.strip())


def seconds(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def frames(v):
    require(seconds(v) and v >= 0, "invalid time")
    return round(v * FPS)


def run(args, cwd=None, binary=False, timeout=120):
    return subprocess.run(args, cwd=cwd, check=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=not binary, timeout=timeout).stdout


def ffprobe(path):
    return json.loads(run(["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
                           "-show_streams", "-show_format", "-of", "json", str(path)]))


def contained(root, name):
    require(string(name) and not any(ord(c) < 32 for c in name) and "\\" not in name
            and not Path(name).is_absolute() and ".." not in Path(name).parts,
            "unsafe asset path")
    path = (root / name).resolve(strict=True)
    require(path.is_relative_to(root) and path.is_file() and 0 < path.stat().st_size <= MAX_BYTES,
            "asset outside input root or invalid size")
    return path


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def validate(plan):
    require(isinstance(plan, dict) and plan.get("version") == 1, "unsupported plan")
    for key in ("title", "description", "language", "producer", "script", "originalContribution"):
        require(string(plan.get(key)), f"missing {key}")
    require(len(plan["title"]) <= 100 and len(plan["description"]) <= 5000
            and len(plan["script"].split()) >= 20, "invalid public metadata")
    require(type(plan.get("syntheticDisclosure")) is bool and type(plan.get("madeForKids")) is bool,
            "disclosure and audience decisions required")
    claims = plan.get("claims")
    require(isinstance(claims, list) and claims and all(isinstance(c, dict) and
            string(c.get("claim")) and string(c.get("evidence")) for c in claims),
            "claim/evidence ledger required")
    ledger = {}
    require(isinstance(plan.get("assets"), list) and 1 <= len(plan["assets"]) <= 64,
            "asset ledger required")
    for asset in plan["assets"]:
        require(isinstance(asset, dict) and string(asset.get("path")) and
                asset.get("role") in ROLES and asset.get("rights") in RIGHTS and
                string(asset.get("evidence")), "invalid asset ledger entry")
        name = asset["path"]
        require(name not in ledger, "duplicate asset")
        ledger[name] = asset
    require(ledger.get(plan.get("narration"), {}).get("role") == "narration",
            "narration must be a ledger asset")
    scenes = plan.get("scenes")
    require(isinstance(scenes, list) and 1 <= len(scenes) <= 48, "scene list required")
    length = 0
    used = {plan["narration"]}
    for scene in scenes:
        require(isinstance(scene, dict) and ledger.get(scene.get("path"), {}).get("role") == "visual",
                "scene needs a visual ledger asset")
        require(string(scene.get("purpose")), "scene purpose required")
        focus = scene.get("focus", [0.5, 0.5])
        require(isinstance(focus, list) and len(focus) == 2 and
                all(seconds(v) and 0 <= v <= 1 for v in focus), "invalid crop focus")
        start, duration = frames(scene.get("start")), frames(scene.get("duration"))
        require(duration >= 12, "scene below 0.4 seconds")
        length += duration
        used.add(scene["path"])
    require(20 * FPS <= length <= 60 * FPS, "Short duration must be 20–60 seconds")
    previous = 0
    captions = plan.get("captions")
    require(isinstance(captions, list) and captions, "captions required")
    for cue in captions:
        require(isinstance(cue, dict) and string(cue.get("text")), "invalid caption")
        start, end = frames(cue.get("start")), frames(cue.get("end"))
        require(previous <= start < end <= length and end-start >= 12, "caption timing invalid")
        previous = end
        lines = cue["text"].split("\n")
        require(len(lines) <= 2 and all(0 < len(line) <= 28 and
                not any(ord(c) < 32 or c in "{}\\" for c in line) for line in lines),
                "captions need one or two short plain-text lines")
    layers = plan.get("audioLayers", [])
    require(isinstance(layers, list) and len(layers) <= 8, "too many sound layers")
    for layer in layers:
        require(isinstance(layer, dict) and ledger.get(layer.get("path"), {}).get("role")
                in {"effect", "music"}, "audio layer lacks authorized local asset")
        require(frames(layer.get("start")) < length and seconds(layer.get("gainDb"))
                and -48 <= layer["gainDb"] <= -10, "unsafe layer timing or gain")
        used.add(layer["path"])
    require(used == set(ledger), "unused ledger asset")
    return ledger, length


def crop_filter(focus, width=W, height=H):
    x, y = focus
    return (f"scale={width}:{height}:force_original_aspect_ratio=increase:"
            f"force_divisible_by=2:out_range=tv:out_color_matrix=bt709,"
            f"crop={width}:{height}:(iw-ow)*{x:.4f}:(ih-oh)*{y:.4f},setsar=1")


def visual_motion(path, scene):
    # Coarse sampled differences in the chosen crop, before captions/graphics.
    # This is NOT a measure of taste, semantic action, or actual retention.
    data = run(["ffmpeg", "-v", "error", "-nostdin", "-threads", "1",
                "-filter_threads", "1", "-protocol_whitelist", "file,pipe",
                "-ss", str(scene["start"]), "-i", str(path), "-t", str(scene["duration"]),
                "-map", "0:v:0", "-an", "-vf", crop_filter(scene.get("focus", [.5, .5]), 64, 114)
                + ",fps=4,format=gray", "-c:v", "rawvideo", "-threads", "1", "-f", "rawvideo", "-"],
                binary=True, timeout=30)
    step = 64 * 114
    chunks = [data[i:i+step] for i in range(0, len(data), step) if len(data[i:i+step]) == step]
    if len(chunks) < 2:
        return 0.0
    return sum(sum(abs(a-b) for a,b in zip(x,y)) / step
               for x,y in zip(chunks,chunks[1:])) / (len(chunks)-1)


def inspect_inputs(plan, root):
    ledger, length = validate(plan)
    root = root.resolve(strict=True)
    paths = {name: contained(root, name) for name in ledger}
    require(sum(p.stat().st_size for p in paths.values()) <= MAX_BYTES, "input bundle exceeds byte limit")
    probes = {name: ffprobe(path) for name, path in paths.items()}
    for name, asset in ledger.items():
        probe = probes[name]
        kind = "video" if asset["role"] == "visual" else "audio"
        streams = [s for s in probe.get("streams", []) if s.get("codec_type") == kind
                   and not s.get("disposition", {}).get("attached_pic")]
        require(len(streams) == 1, f"exactly one {kind} stream required: {name}")
        duration = float(probe.get("format", {}).get("duration", 0))
        require(math.isfinite(duration) and 0 < duration <= 600, f"invalid source duration: {name}")
        if kind == "video":
            # Clip assembler accepts actual video sources, not still-image inputs.
            require(streams[0].get("width", 0) >= 480 and streams[0].get("height", 0) >= 480,
                    f"source dimensions too small: {name}")
        if asset["role"] == "narration":
            require(abs(duration - length/FPS) <= 1.5, "narration length must match timeline")
    shots, moving = [], 0
    for scene in plan["scenes"]:
        duration = float(probes[scene["path"]]["format"]["duration"])
        require(frames(scene["start"]) + frames(scene["duration"]) <= frames(duration)+1,
                f"scene runs outside source: {scene['path']}")
        score = visual_motion(paths[scene["path"]], scene)
        if score >= 1.0:
            moving += frames(scene["duration"])
        else:
            require(string(scene.get("staticReason")), "low-motion scene needs a deliberate justification")
        shots.append({"path": scene["path"], "purpose": scene["purpose"], "sampledMotion": round(score, 3)})
    require(moving / length >= .70, "clip-first Short needs at least 70% sampled moving footage")
    return paths, {"durationSeconds": length/FPS, "sampledMovingFraction": round(moving/length, 3),
                   "scenes": shots, "editorialApproval": False}


def stamp(t):
    ms = round(t*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def compose(plan, root, output):
    # Input/motion validation must succeed BEFORE allocating a full render.
    paths, report = inspect_inputs(plan, root)
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    (output/"inputs").mkdir()
    (output/"shots").mkdir()
    ledger = []
    mapped = {}
    for i, asset in enumerate(plan["assets"]):
        source = paths[asset["path"]]
        suffix = source.suffix.lower()
        require(suffix in {".mp4", ".mov", ".mkv", ".webm", ".wav", ".m4a", ".flac", ".mp3"},
                "unsupported source extension")
        dest = f"inputs/asset-{i:02}{suffix}"
        shutil.copyfile(source, output/dest)
        mapped[asset["path"]] = dest
        ledger.append({**asset, "path": dest, "sha256": sha(output/dest)})
    (output/"plan.json").write_text(json.dumps(plan, indent=2)+"\n")
    (output/"source-review.json").write_text(json.dumps(report, indent=2)+"\n")
    shutil.copyfile(__file__, output/"assembler.py")
    srt = "".join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}\n\n"
                  for i,c in enumerate(plan["captions"], 1))
    (output/"captions.srt").write_text(srt)
    prefix = ["ffmpeg", "-v", "error", "-nostdin", "-threads", "2", "-filter_threads", "1",
              "-protocol_whitelist", "file,pipe"]
    encoder = ["-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-crf", "20",
               "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
               "-color_primaries", "bt709", "-color_trc", "bt709"]
    for i, scene in enumerate(plan["scenes"]):
        vf = crop_filter(scene.get("focus", [.5,.5])) + ",fps=30,format=yuv420p"
        count = frames(scene["duration"])
        run(prefix+["-ss", str(frames(scene["start"])/FPS), "-i", mapped[scene["path"]],
                    "-map", "0:v:0", "-an", "-vf", vf, "-frames:v", str(count)]
            +encoder+[f"shots/shot-{i:02}.mp4"], cwd=output)
    (output/"shots.txt").write_text("".join(f"file 'shots/shot-{i:02}.mp4'\n"
                                            for i in range(len(plan["scenes"]))))
    duration = report["durationSeconds"]
    inputs = ["-f", "concat", "-safe", "1", "-i", "shots.txt", "-i", mapped[plan["narration"]]]
    filters = ["[1:a]aresample=48000,apad,loudnorm=I=-16:LRA=11:TP=-2[voice]"]
    tracks = ["[voice]"]
    for i, layer in enumerate(plan.get("audioLayers", []), 2):
        inputs += ["-i", mapped[layer["path"]]]
        filters.append(f"[{i}:a]aresample=48000,loudnorm=I=-20:LRA=11:TP=-3,"
                       f"volume={layer['gainDb']}dB,adelay={round(layer['start']*1000)}:all=1[a{i}]")
        tracks.append(f"[a{i}]")
    filters.append("".join(tracks)+f"amix=inputs={len(tracks)}:duration=first:normalize=0,"
                   "alimiter=limit=0.85:latency=1[a]")
    # Final captions are a neutral reading-friendly style; editorial styles can be
    # swapped independently of the shot plan. No fake word-level alignment.
    vf = ("subtitles=captions.srt:force_style='FontName=DejaVu Sans,FontSize=14,"
          "PrimaryColour=&H00FFFFFF&,OutlineColour=&H00101620&,BorderStyle=1,"
          "Outline=2,Shadow=0,Alignment=2,MarginL=18,MarginR=35,MarginV=72',"
          "format=yuv420p")
    run(prefix + ["-filter_complex_threads","1"]+inputs+["-filter_complex",";".join(filters),
        "-map","0:v:0","-map","[a]","-vf",vf]+encoder+["-c:a","aac","-b:a","160k",
        "-ar","48000","-t",str(duration),"-movflags","+faststart","short.mp4"],cwd=output)
    for name, role in (("captions.srt","captions"),("plan.json","visual"),
                       ("source-review.json","visual"),("assembler.py","visual")):
        ledger.append(dict(path=name, role=role, rights="owned",
                           evidence="Original production plan, captions, and assembly records.", sha256=sha(output/name)))
    public = ("title","description","language","producer","script","originalContribution",
              "syntheticDisclosure","madeForKids","claims")
    manifest = {k: plan[k] for k in public}
    manifest.update(version=1, format="short", media="short.mp4", assets=ledger)
    (output/"manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("source_root", type=Path)
    p.add_argument("output", nargs="?", type=Path)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    print(json.dumps(compose(plan,a.source_root,a.output) if a.output
                     else inspect_inputs(plan,a.source_root)[1],indent=2))
