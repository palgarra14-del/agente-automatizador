# Original ASMR motion experiment — 2026-12-25

## Purpose
A six-second sensory test, separate from the narrated editorial pilot. Reference: https://www.youtube.com/shorts/3bYx9XKbmQk (paused initial frame only; surreal material interaction, not copied). Original scene: a ceramic sphere presses and releases a glossy gel cushion. No external images, footage, music, or text overlays.

## Reproduction
With Python 3, Pillow, EGL/GLES (Mesa surfaceless/llvmpipe tested), and FFmpeg already installed:

```sh
LP_NUM_THREADS=5 python pilots/youtube-pilot/render_asmr_shader.py /tmp/gel_preview.png --width 432 --still 1.7
LP_NUM_THREADS=5 python pilots/youtube-pilot/render_asmr_shader.py /tmp/gel_visual.mp4 --width 540 --fps 24
```

The renderer writes a video without audio. Use a separately rights-cleared tactile sound layer (no music required); review its timing and loudness. Example with an original 6s sound effect:

```sh
ffmpeg -n -i /tmp/gel_visual.mp4 -i original_tactile_sound.wav -map 0:v -map 1:a -c:v copy -af 'afade=t=in:st=0:d=0.05,afade=t=out:st=5.8:d=0.2,volume=10dB,alimiter=limit=0.794:level=false:latency=true' -c:a aac -b:a 192k -ar 48000 -t 6 -movflags +faststart /tmp/gel_review.mp4
```

Gain above applies only to the test sound effect, not arbitrary future audio. Derive levels from the actual asset. Output paths must be fresh. No provider API required by the visual renderer; no paid video generation. CPU limit defaults to five Mesa rendering threads, encoder two threads. Benchmark the actual target device before scaling.

## Measured result
- Mesa llvmpipe CPU renderer: 15.52 s for 144 frames, 540x960, 24 fps, six seconds. Not a guarantee on other hardware. Blender Cycles initial still was considerably slower; EEVEE headless failed with EGL_BAD_MATCH here, so neither is required.
- Final private test: H.264/AAC, six seconds exact, 646131 bytes, decoded to completion with FFmpeg; six representative frames inspected. Sound peak -1.4 dBTP, integrated loudness -24.6 LUFS after processing. Original generated tactile sound; waveform/levels checked, not listened to. Full pacing audiovisual review remains pending.
- Limits: stylized CGI rather than photorealistic; analytic deformation, not fluid physics; no human character, no proven commercial traction. No upload. 540x960 is a test resolution, not final quality. The existing narrated Short gate is unchanged and intentionally does not approve this six-second sensory experiment. A separate validated ASMR format and review gate would be necessary before any channel upload.

One candidate only; improve material detail, physical response, framing and tactile synchronization before spending resources on batches. Do not equate render speed with publication readiness.
