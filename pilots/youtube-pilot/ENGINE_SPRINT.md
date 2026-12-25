# EliteClips Native Engine — Dec 25 – Jan 1, 2027

## Evidence and direction
Owner metrics provided: ~1.2M views in the prior 365 days, 1,272 subscribers, 367 views in 48h. Historical reach is not a forecast of monetization. Existing ranking channel audience is not validated for math or ASMR. Do not migrate all output until a small format experiment establishes audience fit.

Two owner-provided references inspected as video sequences, not thumbnails: 60s geometry compilation (0–7s shows circle and constant-width curved triangle supporting the same board; later samples show laser angles, metallic sphere stacks, chain, planar geometry), and 842s Animation vs. Math (samples from across the full duration, and 416–429s where circles generate sine/cosine traces through a continuously animated interaction). No copying of footage, characters, soundtrack, or shot sequence. The second is explicitly a credited multi-animator production, not verified AI. Visual lesson: crisp silhouette, physically meaningful action, anticipation, payoff, contrast, controlled camera. Animation must communicate the concept, not accompany a voiceover with stills. Audio was not audibly reviewed in this environment.

Market examples (observations Dec 25; views are snapshots, not targets):
- Alan Becker, Animation vs. Math, https://www.youtube.com/watch?v=B1J6Ou4q8vE — 186.2M views; production credits animation, sound, editor, music, producer. Distinguish long-form from Shorts.
- MathCa, ellipse reflection puzzle, https://www.youtube.com/watch?v=pK5TgMQsWRQ — 22.7M views; visual payoff and escalating complexity, AI use not established.
- Parallel Lab, AI unreal beds, https://www.reyoutube.com/%40iaparalelo/videos/K5yFfGWwZvs — third-party reported ~51.8K views vs ~22.9K channel median; multiple textures; no talking. This limited sample cannot establish typical revenue or AI causality.

## Experiment lanes
1. Math: exact geometric/analytic models, 3D procedural assets, animated motion from the first second, simple visual question, reveal. Examples must be original. A full character-animated narrative needs a different production budget and rigging pipeline.
2. Sensory/ASMR: material-specific solvers and rendering; genuine persistent deformation, contact, response, sound coupled to motion. Sand depth field is lower fidelity than DEM: cannot claim particle or human simulations. Paper needs bending constraints/creases, self-collision, layers; gel needs volume-preserving elastic/viscoelastic mesh, contact, transmission/refraction; do not substitute the same blob shader with material color changes.
3. Existing clip-first narrative lane stays intact; no production changes and no external generated video credits.

## Implemented and bounded
- `native_engine.py`: one named scene per job; three stills for review, hashes attached to preflight, exact parameter match, 240-second render timeout, full decode and metadata gate, no uploads. Draft technical pass is not approval. No unattended scheduler wired in.
- Sand: deterministic `granular_heightfield`, displaced volume reallocated in annulus and slope-limited conservative avalanche. Kinematic tool (not force/contact dynamics), no buried particles/tearing/interpenetration at sampled surface cells. `granular_bed.frag` renders successive real solver states in 3D, synthetic event-driven non-musical foley. Texture microfacets are shading, not individual physical grains.
- Math: independent exact Tusi couple math check, 3D procedural disk and marker, live diameter trace, no imported footage/music. No character imitation. Silent prototype.
- `render_asmr_shader.py` gains optional heightfield and tool-pose upload, existing gel path remains intact.

Technical sample results: sand 8s 540x960, 24fps/192 frames, H.264/AAC, render+foley 24.53s on local Mesa llvmpipe, final mass drift -8.9e-16 at double precision, full decode passed. Sound max -19.2 dBFS; actual listening and loudness calibration outstanding. Math 8s 720x1280, 24fps/192 frames, H.264 silent, 18.09s, full decode passed. Four sampled encoded frames for each reviewed. 33 Python + 9 Node tests pass. Both BLOCKED for publication: art quality visibly synthetic, sand not a full bed/body simulation, texture and lighting need major refinement, no user/audio approval. Drafts generated before the new wrapper was finalized. No public upload or monetization claim.

## Critical path (targets, not guaranteed deadlines)
| Date | Deliverable | Exit gate |
|---|---|---|
| Dec 25 | Reviewed references; two independent motion engines, shared preflight and draft gate | Numerical and decode tests pass; no releases |
| Dec 26 | Benchmark actual target device (GPU/CPU) and choose higher-quality 3D render backend for one scene; visual material library | One convincing closeup, no paid credit, measured per-frame cost |
| Dec 27 | Math sample with clear action/payoff and polished material/light/camera, genuine path | 1080x1920, 30 fps target, visually reviewed and fact checked |
| Dec 28 | Material experiment: grain contacts/shallow-layer upgrade OR PBD soft body depending on hardware; paper bend/crease design | No clipping, plausible deformation and recovery, representative contact proof; fail closed if not achieved |
| Dec 29 | Native quality profile: frame fidelity, physical checks, sound/event sync, originality, editorial review | Single scene must satisfy 1080p target and full watch/listen; bounded retries |
| Dec 30 | Integrate approved format into existing job queue in dry-run mode, resource budgets, duplicate avoidance, audit logs, review/retry routing | One complete reproducible dry run on target node, no publishing |
| Dec 31 | Owner review of strongest original video(s), measure cost, authorization for private upload test only if needed | Approve exact hash and channel fit; no automatic public upload |
| Jan 1 | Operational MVP of verified format(s); manual periodic review | Reproducible controlled pipeline; other formats remain experimental if they miss QA; publishing disabled pending explicit governed authorization |

Not a promise of photoreal body-on-bed physics, guaranteed virality, or revenue by January 1. Keep budget free-first. One quality scene at a time, preflight before final, fail closed. No uploading user reference files to repository. No merge or unattended deployment.

Run example (review the 3 stills and set approved=true only after visual review):
```
python pilots/youtube-pilot/native_engine.py preflight math_tusi /tmp/math_preflight --width 720
python pilots/youtube-pilot/native_engine.py render math_tusi /tmp/math_review.mp4 --width 720 --approved-preflight /tmp/math_preflight/preflight.json
python pilots/youtube-pilot/native_engine.py inspect asmr_sand /tmp/sand_review.mp4
```
Deps already installed in isolated environment: Python, NumPy, Pillow, SciPy (foley), EGL/GLES Mesa, FFmpeg and DejaVu Sans. No dependency installations or device changes done in this round.
