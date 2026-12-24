# Clip-first production — independent of niche
The Earth and mathematical proofs were experiments, not mandates for content.
Do not choose a niche because its assets are convenient. The next commercial
test must begin with a distinct promising concept, evidence of audience demand
across multiple channels, a visual story and a realistic source/tool budget.
Look at multiple actual hits and ordinary-performing videos; record views/date,
visual source, motion, first-frame hook, pacing, sound evidence, original
value, and production cost. Public counts do not prove revenue or retention.
Do not copy the creator's material, script, style identity, or protected audio.

## Tool allocation
- Local FFmpeg/FFprobe: verified on both connected Arch nodes; lightweight
  trimming, vertical crops, captions, audio layers, encoding and technical QA.
- Blender: open-source optional original 3D/motion source; prove a small scene
  before any long render. Not installed on either inspected remote node.
  https://www.blender.org/features/
- Pexels and other licensed/owned visual clips: confirm rights on each asset,
  restrictions, and original editorial contribution. No scraped compilations.
  https://www.pexels.com/license/
- Sound: available for original speech and effects where needed; reuse and
  mix supplied sound layers. Do not fetch protected songs or generate audio by
  other methods. No account purchases or external paid generation.
- Local generative video: both connected nodes report integrated Intel graphics
  only; the official Wan2.2 5B 720p example specifies a >=24 GB VRAM GPU.
  https://github.com/Wan-Video/Wan2.2
  Do not download large checkpoints or load models blindly.
- Remote video providers exist, but their credit policies and permissions must
  be verified. Runway's official free plan gives one-time 125 credits, not
  perpetual free generation. https://help.runwayml.com/hc/en-us/articles/50404627334547-Free-plan-details
  Directory shows fal, Runway, Higgsfield, invideo and others disconnected.
  No provider is selected, connected or treated as a sustainable free source.

## General assembler
`compose_short.py PLAN.json SOURCE_ROOT [OUTPUT]`. With no OUTPUT, probes
local assets and samples movement in the intended vertical crop; it never
allocates a full render. With OUTPUT (new directory), produces the standard
quality.mjs bundle. No new dependencies beyond Python, FFmpeg and font support.

Plan v1 contains the existing public manifest fields (title, description,
language, producer, script, originalContribution, disclosure, madeForKids,
claims), plus assets (path/role/rights/evidence), scenes (path/start/duration/
purpose/focus [x,y]), narration (path), captions (start/end/text) and optional
audioLayers (path/start/gainDb, effect or music already authorized locally).
Times in seconds, 30 fps. Focus is fraction of available crop displacement
rather than a tracked subject; manually review framing. Source audio on video
clips is discarded, with the supplied narration and authorized layers mixed
separately. No automatic voice generation or music generation here. Source
assets and plan remain private; manifest binds copied bytes. Review frame
placement, voice intelligibility, audiovisual rhythm, factual claims and
rights independently before any upload.

This initial engine targets narrated 20–60s moving Shorts, not every format.
The 70% sampled moving-duration hurdle and 1.0 mean absolute grayscale
difference are initial local engineering heuristics, not YouTube rules or
quality/retention benchmarks. Camera motion can pass; semantic action cannot
be established automatically. Intentional still scenes need a reason. Do
not force this threshold on motion-light formats such as some ASMR. A future
non-narrated format needs its own editorial/technical contract, not invented
speech. There is no automatic tracked reframing, semantic video generation,
transcription or advanced transitions yet.

## Evidence
- Six new contract tests: asset/rights, timeline, crop focus, caption and
  layer rules, path containment, and fail-closed motion gate before rendering.
- Isolated integration fixture: two moving test-pattern shots, existing
  authorized narration reused solely as test input, and captions; 29.0s,
  870 frames, H.264/AAC yuv420p 1080x1920 30fps. Technical gate: no errors
  or warnings; editorial approval remains blocked. Never publish fixture.
- Run time in the isolated work environment ~48 seconds for the complete
  assembly, not a guarantee of other hardware or real content costs.
- No new creative video generated or published; renderer not integrated
  with production runtime. Next: select a genuinely publishable brief and
  use the smallest original-motion/source trial necessary to validate it,
  then one full candidate with an independent listening/visual review.
