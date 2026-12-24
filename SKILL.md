---
name: twelve-principles-animation
description: Design, code and review any animation, motion graphic, UI motion or edit transition using the twelve principles of animation, with measured easing curves, timing charts and velocity checks so movement feels smooth and professional instead of punchy and robotic. Use whenever creating, prompting, coding or critiquing animation or motion design.
---

# Twelve Principles Animation

**Script paths:** every `scripts/...` and `assets/...` path in this skill
is relative to the folder containing this SKILL.md, not to the project
folder or the shell's working directory. Resolve them against the skill
folder (run from there, or prefix the skill folder's path) before
executing.

## Diagnose punchy motion first

- Name the failure before fixing it. Punchy AI motion usually means linear interpolation, instant starts and stops, no anticipation, no overshoot or settle, everything moving at once, and straight-line paths with no arcs.

- Check velocity, not positions. Smooth motion has continuous velocity. A visible punch is a velocity spike or a sudden stop the eye reads as a hit.

- The checker is easing-aware: give every element a `kind` (entrance, exit, progress, loop, move), its `property`, and its easing (named curve, cubic-bezier list, or per-keyframe easing). An element animating several properties lists them under `properties` (or repeats the element under the same `name`); its tracks count as one element, so position+opacity on one title is never flagged as competing motion or missing stagger. It samples the eased curve for real velocity instead of interpolating linearly between keyframes. Overshoot is required only for entrances, is capped at 20% of travel distance (raise `overshoot_cap` only for a deliberate cartoon pop), and its settle is measured in frames; a soft landing (decelerating curve ending near rest, like the editor's soft-entrance-15-85) passes without overshoot, and exits and progress bars are never flagged for missing overshoot. It also flags identical-frame entrances (no stagger), simultaneous competing motion, and opacity/scale collapsing to zero in one frame (sudden disappearance). An empty element list is an error, never a PASS. Start from the golden example in [assets/motion-check-example.json](assets/motion-check-example.json), which passes; both scripts take `--help`.

- Know what the gate proves: the checker validates the declared keyframe plan sampled through its easing curves, not rendered pixels. Feed it the final keyframe values; a PASS means the plan is eased, not that the render was inspected.

- Generate easing values from the easing script instead of inventing numbers. Use `python3 scripts/easing.py <curve> <frames>` for frame-by-frame values in any tool, including `soft-entrance-15-85` and raw `cubic-bezier(x1,y1,x2,y2)`.

- Start from the ready presets in [presets](references/presets.md) for title, card, button and cursor (anticipation, entrance, settle, exit with frame counts), printed by `python3 scripts/easing.py --preset <name>`. The editor's own entrance is the named preset **soft-entrance-15-85**: first keyframe Outgoing Influence 15% / Speed 0, second Incoming Influence 85% / Speed 0, cubic-bezier(0.15, 0, 0.15, 1). Default duration 15 frames at 30 fps, adjustable 12-18 frames to taste.

## Apply the twelve principles

- Read [the twelve principles](references/principles.md) before designing or reviewing a movement, and name which principles the shot uses and which it deliberately skips.

- Read [easing and timing](references/easing-and-timing.md) before choosing curves, durations or frame counts. Default to ease-out for entrances, ease-in for exits, ease-in-out for moves between resting states, and never linear for anything organic.

- Read [motion design translation](references/motion-design-translation.md) when the work is UI, typography, logo, map or edit motion rather than character animation.

- Give every entrance anticipation or a reason it has none. A small counter-move or crouch before the main action is what separates professional timing from a slide-in.

- Let entrances overshoot and settle, or land softly. Professional entrances pass the target slightly and ease back, or decelerate to rest like soft-entrance-15-85, with follow-through on secondary parts such as ribbons, shadows, labels and trailing elements. Exits and progress bars do not overshoot; forcing overshoot there is a bug, not polish.

- Move on arcs. Straight lines read mechanical. Even a UI card benefits from a slight curved path and rotation that settles to zero.

- Stagger, never synchronize everything. Offset related elements by two to six frames so the eye reads cause and effect instead of a block moving.

## Build it in the user's tool

- Hand over ready values, not adjectives. Give frame counts, easing curve names or cubic-bezier numbers, overshoot amounts, stagger offsets and settle durations.

- Use [After Effects expressions](assets/ae-expressions.md) for AE work and [the easing library](assets/easing.js) for web, Remotion or canvas work.

- Keep timing honest to weight. Heavy objects accelerate slowly, overshoot less and settle longer. Light elements move fast, overshoot more and settle quickly.

- Respect the frame rate. Every duration in this skill is quoted at 30 fps; at the delivery rate scale explicitly: `frames = round(frames_30 * fps / 30)`, never below 3 frames for a settle or entrance (15f @30fps = 12f @24fps = 30f @60fps). State the fps with every frame count, and pass it to the tools (`easing.py --preset <name> --fps 24`, `"fps": 24` in the motion-check JSON) instead of hand-converting. Design at the delivery rate, usually 24, 25 or 30 frames per second, and state durations in frames as well as seconds.

## Mandatory check before delivery

- No delivery without the motion check. Before handing over any edit, animation or motion piece, run `python3 scripts/motion_check.py <keyframes.json>` on **every** animated element, with kind, property and easing declared. This is a hard gate, not a suggestion.

- Report the checker output in the handover: PASS/FAIL per element, peak velocity, and every issue or warning. If it FAILs, fix the motion and re-run until it passes; never deliver with a known FAIL, and never skip the check because the motion "looks fine".

- If keyframe data does not exist yet, create the JSON from the planned keyframes first, check it, then build. The check runs on the plan before production and on the final values before delivery.

## Review like an animator

- Judge the silhouette and the extremes first, then the in-betweens. If the key poses do not read, no easing will save the shot.

- Watch for the five punchy tells: instant start, instant stop, constant speed, simultaneous movement, and a dead hold with no breathing or secondary motion.

- Give a direct verdict with the fix attached. Name the principle violated, the frame range, and the exact curve or timing change that repairs it.

