# Native-first visual production — owner direction, Dec 24
The owner rejected the Flow test and its credit consumption. External video
generation is PAUSED; do not generate another clip, launch a paid model or
spend credits without a new explicit authorization. Preserve the existing
narrated cinematic/clip-first work. This experimental native-motion layer
adds a different source of original movement, not a mandatory content niche.

## Implemented
- motion_design.py: CPU-only raster motion primitives with reusable lighting,
  glows, text fitting, easing, shaded spheres, cached backgrounds, bounded
  FFmpeg encode (2 encoder threads). Requires Python, NumPy, Pillow and
  Inter or DejaVu Sans. No network, source downloads, paid API, audio,
  credentials, uploads or unattended service.
- render_track_race.py: one standalone English visual puzzle, contrasting
  two paths with equal endpoints. A frictionless point mass on each
  idealized track is timed analytically using v=sqrt(2*g*h), segment
  transit time 2*length/(initial+final velocity). The second track
  idealizes a lossless change in direction; it is not a real rolling-ball
  experiment or a claim that every longer path is faster. Diagrams are
  schematic, and playback is slowed. Same starting/ending heights are
  shown. Real action/timing, not image pans. Use it as a preview, not as the
  chosen channel niche.
- Review workflow: generate 3–4 stills at opening, turn and payoff using
  --frame before allocating a full render, correct obvious visual faults,
  render once, then inspect sampled encoded frames and complete decoding.
  --preview offers 720p24 for cheaper iterations; final visual draft is 1080p30.
- This is not a full general purpose 3D engine or automatic quality judge.
  No speech/audio generated in this round; existing narrated quality gate
  remains unchanged and MUST reject this silent 13s draft for publication.

## Verified
- 22 Python tests + 9 Node tests pass in isolated workspace.
- One 13.000s 1080x1920 H.264, 30 fps (390 frames), 426,907 bytes. Render
  wall time 36.151s on this workspace; decode succeeded and sampled contact
  sheet inspected at 2s intervals. No claim of actual viewer retention or
  commercial quality. No external generation/credits in this iteration.
- Image direction intentionally graphic rather than photoreal. The identical
  layout across shots and missing sound remain possible retention weaknesses.
  Owner review and a sound/design pass are pending; no public upload.
- Next: use the same local-first approach for cinematic sources, improve
  dynamic camera/framing and spatial depth with one small, measured native
  3D scene if appropriate. Only after a genuine brief and visual preflight;
  do not generate repetitive low-value variants. Add audio via the approved
  Sound workflow only when useful, then full watch/listen + existing gate.

Run:
```sh
python3 -m unittest discover -s pilots/youtube-pilot -p 'test_*.py'
python3 pilots/youtube-pilot/render_track_race.py /tmp/hook.png --frame 0
python3 pilots/youtube-pilot/render_track_race.py /tmp/new-draft.mp4 --preview
```
