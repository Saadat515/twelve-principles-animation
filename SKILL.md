---
name: twelve-principles-animation
description: Design, code and review any animation, motion graphic, UI motion or edit transition using the twelve principles of animation, with measured easing curves, timing charts and velocity checks so movement feels smooth and professional instead of punchy and robotic. Use whenever creating, prompting, coding or critiquing animation or motion design.
---

# Twelve Principles Animation

## Diagnose punchy motion first

- Name the failure before fixing it. Punchy AI motion usually means linear interpolation, instant starts and stops, no anticipation, no overshoot or settle, everything moving at once, and straight-line paths with no arcs.

- Check velocity, not positions. Smooth motion has continuous velocity. A visible punch is a velocity spike or a sudden stop the eye reads as a hit.

- Run the motion checker on keyframe data when it exists. Use `python3 scripts/motion_check.py <keyframes.json>` and report peak velocity, velocity jumps and settle behaviour.

- Generate easing values from the easing script instead of inventing numbers. Use `python3 scripts/easing.py <curve> <frames>` for frame-by-frame values in any tool.

## Apply the twelve principles

- Read [the twelve principles](references/principles.md) before designing or reviewing a movement, and name which principles the shot uses and which it deliberately skips.

- Read [easing and timing](references/easing-and-timing.md) before choosing curves, durations or frame counts. Default to ease-out for entrances, ease-in for exits, ease-in-out for moves between resting states, and never linear for anything organic.

- Read [motion design translation](references/motion-design-translation.md) when the work is UI, typography, logo, map or edit motion rather than character animation.

- Give every entrance anticipation or a reason it has none. A small counter-move or crouch before the main action is what separates professional timing from a slide-in.

- Let movement overshoot and settle. Professional entrances pass the target slightly and ease back, with follow-through on secondary parts such as ribbons, shadows, labels and trailing elements.

- Move on arcs. Straight lines read mechanical. Even a UI card benefits from a slight curved path and rotation that settles to zero.

- Stagger, never synchronize everything. Offset related elements by two to six frames so the eye reads cause and effect instead of a block moving.

## Build it in the user's tool

- Hand over ready values, not adjectives. Give frame counts, easing curve names or cubic-bezier numbers, overshoot amounts, stagger offsets and settle durations.

- Use [After Effects expressions](assets/ae-expressions.md) for AE work and [the easing library](assets/easing.js) for web, Remotion or canvas work.

- Keep timing honest to weight. Heavy objects accelerate slowly, overshoot less and settle longer. Light elements move fast, overshoot more and settle quickly.

- Respect the frame rate. Design at the delivery rate, usually 24, 25 or 30 frames per second, and state durations in frames as well as seconds.

## Review like an animator

- Judge the silhouette and the extremes first, then the in-betweens. If the key poses do not read, no easing will save the shot.

- Watch for the five punchy tells: instant start, instant stop, constant speed, simultaneous movement, and a dead hold with no breathing or secondary motion.

- Give a direct verdict with the fix attached. Name the principle violated, the frame range, and the exact curve or timing change that repairs it.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.
