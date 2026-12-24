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
  Flow is now verified as a manually accessible experimental source (see
  benchmark below), not an unattended or guaranteed free supply.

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
- One new generated visual test is documented below. Nothing published;
  renderer not integrated with production runtime.

## Generator benchmark — 2026-12-24
Reference: Dan Kieft, *I Tried Every AI Video Generator - Full Tierlist*
https://www.youtube.com/watch?v=tnG3TIULBro
The published chapters compare prompt adherence, consistency, lip-sync,
text-to-video, video editing, cinematography, animation and motion graphics.
Do not infer the winner from chapter metadata. Adopt controlled same-brief
comparisons, judging usable seconds rather than the number of generations.

### Run 01 — observed, not a finished Short
- Google Flow account displayed PLUS, 250 available points before the run.
  User explicitly authorized a no-new-spend test. One 10-point generation
  selected, no upgrade, card, purchase, or upload to YouTube.
- Direct mode, Veo 3.1 Lite, 9:16, 720p, 8s, x1. Original fictional miniature
  robot pushes glass marble along a wooden groove into a brass cup, triggering
  a mechanical flower; prompt requested silent visual only.
- Generation completed and original 720p file downloaded. ffprobe:
  H.264, 720x1280, 24fps, 192 frames, 8.000s. Provider returned an AAC stream
  despite silent request; it was stripped without video re-encoding.
- Reviewed frames at each second: attractive warm macro lighting, material
  texture and distinct robot; genuine object/arm and mechanical flower movement.
  Failure: marble is already in cup at opening, no clear uninterrupted
  roll along the requested groove, payoff delayed to about 5s. Do not approve
  as a standalone Short. Good visual source experiment, not evidence of demand.
- Retain original test privately, not in Git. No additional generation yet.

### Next decision
Compare Omni 1.2 Flash with the identical scene/constraints only when budget
allows, one result (720p 8s shown at 24 points). Use the same rubric and judge
whether its extra cost buys usable footage. A simpler shot with a single
clear action may be better after the controlled comparison. No automatic
reruns, no auto-upscale, no paid API or browser bot evasion.

For each sample record provider/model/settings, requested/observed credits,
actual duration, resolution, prompt, evidence/keyframes, and accepted duration.
Rate visual craft, subject/geometry consistency, physical action and prompt
fidelity, opening/payoff, and visible artifacts independently on 0–5
(0 unusable, 3 needs editing, 5 clearly achieved). Reject when action is
ambiguous, continuity is broken, rights/disclosure are unresolved, or the
visual does not serve the editorial concept. Model ranking is provisional
until comparative evidence exists. Credits per approved second =
credits consumed / approved seconds; zero approved seconds means reject
rather than invent a favorable rate.

Flow documentation: https://support.google.com/flow/answer/16353334
The existing account's PLUS balance does not prove a renewable free-tier
budget. Verify plan/credit policy and commercial use prior to scheduling;
manual UI proof is not an API or autonomous production integration.
