# Native math story engine — original character animation

## Direction
Owner requested the storytelling approach of the long reference, rather than another video of a static explanatory graphic. Reference idea: the equation or shape becomes an object of interaction in a coherent cause-and-effect story. Do not copy the referenced character, designs, scene sequence, score or assets. This implementation uses an original rounded hovering capsule robot (Pip), a muted indigo/mint/coral stage, and no existing footage or music.

## Short: Double the area (18s)
- 0–1.35: Pip approaches a square with area and side 1. The visual task is to double the area.
- 1.35–3.42: Pip pulls the corner until the side equals 2; the result has four unit cells, not 2. Size and area labels change with the actual scale.
- 3.42–5.55: Pip reacts, then resets the square. 4 differs from the target of 2.
- 5.55–6.30: two unit squares separate.
- 6.30–8.50: Pip cuts both squares along their diagonals; four congruent right triangles, each of area 1/2, result.
- 8.90–12.60: the four triangles are moved with rigid transforms, one at a time, into a diamond-shaped square. No triangle morphing, resizing, or unexplained disappearing matter.
- 12.85–14.45: the complete square rotates and moves into the final upright position.
- 14.45–18: side √2, area 2; the robot celebrates. No narration needed to understand the basic story; minimal English labels suit international Shorts.

## Reusable building blocks
`math_story_motion.py`: cached art-directed backdrop, antialiased vector primitives, world-space camera and measured labels, original procedural capsule character with articulated arms, hand endpoints, gaze, blink, facial expression and hover; no rigging assets or external models.

`render_math_story.py`: independent script and timeline, mathematical geometry, continuous piece transforms, bounded H.264 encode, optional original event-driven non-musical Foley (filtered noise and short transient effects; no music, no external recordings). The story uses an actual mathematical proof: four right triangles with unit legs form a square of side √2 and area 2. Tests check congruency over 75 time samples, source coverage, final square dimension and area, continuous piece transforms at cues, boundary frame rendering.

`native_engine.py` adds the `math_story` profile, supports 1080p only for that profile, requires hashed still preflights and Foley for rendering via the wrapper, keeps technical validation separate from editorial authorization. It is not a general natural-language-to-animation compiler; each new concept currently requires a scene script. The character rig, drawing, camera, validation and render workflow are reusable. Foley is synthetic and needs listening review. The visual preview is not a publication approval.

## Reproduction
```
python pilots/youtube-pilot/native_engine.py preflight math_story /tmp/story_preflight --width 1080 --fps 30
# Review the four stills. Mark approved=true in preflight.json for those exact hashes/params.
python pilots/youtube-pilot/native_engine.py render math_story /tmp/story_review.mp4 --width 1080 --fps 30 --approved-preflight /tmp/story_preflight/preflight.json
python pilots/youtube-pilot/native_engine.py inspect math_story /tmp/story_review.mp4
```
38 Python and 9 Node tests passed in the isolated environment. No paid video generator, GPU, publishing, changes to deployment or production. Next: review the actual encoded motion, establish animation continuity and pacing, add a formal shot/pose timeline format, and test a different original story using the same rig, only when editorially justified. Avoid mass-producing variations of one proof.
