# YouTube Pilot — isolated MVP

Status: experimental, local quality gate only. No scheduling, account access or
public upload is implemented. No changes to the existing orchestrator lanes.

## Run

Node >=22 and FFmpeg/FFprobe on PATH. No npm dependencies, network or model calls.

```sh
node --test pilots/youtube-pilot/quality.test.mjs
node pilots/youtube-pilot/quality.mjs /path/to/bundle /path/to/review.json
```

Omit the review to obtain the fingerprint and technical report; this intentionally
returns a nonzero exit code. The bundle contains manifest.json, final MP4 and all
source assets. Review the rendered video in full, then bind the independent
review to the exact fingerprint. Any modified byte invalidates the approval.

### Contract

Manifest v1: format (short/long), title, description, language, producer, script,
originalContribution, media (relative MP4), syntheticDisclosure (boolean),
madeForKids (boolean), claims [{claim,evidence}], assets
[{path,role,rights,evidence,sha256}]. Roles: visual, narration, captions, music,
effect, thumbnail. Rights: owned, generated, public-domain, licensed. Evidence
must identify primary sources and actual authorization; labels alone do not
establish rights. Keep raw source files and documentation private. No imported
viral clips or protected music without authorized input. Long videos need a
thumbnail; every output needs narration, visuals and captions.

Review: fingerprint, kind="human", reviewer (not producer), verdict="approve",
scores (integer 4–5 for originality, factualAccuracy, narrative, visuals,
audio, captions, metadata, rights), notes, acknowledgedWarnings (exact strings).
The initial human review is intentionally mandatory. This is a structural gate,
not authentication or a substitute for actually watching a video, checking
captions against narration, and verifying claims and rights.

Output: technicalErrors, warnings, editorialErrors, fingerprint,
readyForPrivateUpload and readyForPublicUpload (always false in this MVP).
Deterministic checks cover file containment, asset hashes, complete decoding,
MP4/codec, resolution, durations, frame rate, audio levels, black frames and
silence. No automatic visual taste, factual verification or real consent proof.

## Sprint (target: 31 December 2026)

- Dec 24: isolated preflight, tests, and draft review.
- Dec 25: deterministic renderer with scene timing, original visual assets,
  narration and readable captions; avoid unnecessarily heavy inference.
- Dec 26: three diverse original prototypes: two shorts, one long video.
- Dec 27: watch full outputs; review all eight dimensions; repair failures,
  measure cost, render time and human minutes. Reject mediocre output.
- Dec 28: authorize narrowly scoped YouTube OAuth on execution host (not in
  Git); verify target channel; private test upload only.
- Dec 29: add durable idempotent queue, private-first processing/verification,
  bounded retries, duplicate prevention, schedule and emergency stop.
- Dec 30–31: end-to-end/soak test, release approval, and handoff; enable public
  schedules only through the existing governed production controls, after
  independent quality validation and explicit authorization of the release scope.

This is a target, not a guarantee. A host must be online and authenticated.
Do not declare publication working until a real private upload and scheduled
publication path have been verified. Do not remove historical videos blindly.

## Cost and editorial policy

Free-first; no paid services/API or additional subscription without approval.
Use deterministic code for render, validation, hashes, queues, uploads and
analytics. Cache verified source research and assets; do not make a model call
for each frame or check. Aim for two bounded editorial model passes per video
(script/storyboard, independent critique), one targeted repair if necessary.
Stop and queue for review instead of looping. Reuse the existing model-call
budget controls when integrating; reserve at least 20% quota for other lanes,
measure actual token usage and pause if the cap cannot be enforced. Reuse
approved narration/visual tools; do not assume the host has an audio generator
or an unlimited generation entitlement.

Start with differentiated, evidence-based original evergreen videos rather
than recycled compilations or mass-produced repetitive templates. Establish
creative quality first; automated publication must remain fail-closed and
private by default until the release policy is approved. Log every decision,
cost, processing result and remote video ID; keep credentials and private
channel data out of the repository. Weekly owner report: retention, watch
hours, valid Shorts views, production cost/time, failures and exceptions.
No revenue or monetization date is guaranteed.

## Clip-first assembler (theme-independent, experimental)
See [CLIP_FIRST.md](CLIP_FIRST.md) for the architecture, tool allocation,
constraints and plan contract. To inspect without render:
`python3 pilots/youtube-pilot/compose_short.py plan.json /path/to/assets`.
Supply a new output directory as the third argument only after passing source
preflight; then apply the existing `quality.mjs` to the completed bundle.
`python3 -m unittest discover -s pilots/youtube-pilot -p 'test_*.py'`.
No publication, provider calls or orchestrator changes.
