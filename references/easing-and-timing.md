# Easing and timing

## Curve choice
- Entrance: ease-out. Fast arrival, gentle landing. Cubic-bezier roughly 0.16, 1, 0.3, 1 for a premium settle.
- Exit: ease-in. Slow departure, fast disappearance. Roughly 0.7, 0, 0.84, 0.
- Move between resting states: ease-in-out. Roughly 0.65, 0, 0.35, 1.
- Playful pop: ease-out-back with overshoot near 1.7. Overshoot amount is a taste dial: 1.2 restrained, 1.7 standard, 2.5 cartoon. Measured as a share of travel distance, the motion checker caps overshoot at 20% (1.7 ≈ 10% of travel; elastic ≈ 37% fails unless `overshoot_cap` is raised for a deliberate cartoon pop) and measures settle frames from the overshoot peak to within 2% of target.
- Elastic and bounce: only when the brand or joke earns it. Default AI bounce reads cheap.
- Linear: only for constant mechanical motion such as a conveyor, a progress bar or a slow camera drift that must not pulse.

## Durations at 30 fps
All frame counts here and in the presets are at 30 fps. At another
delivery rate scale explicitly: `frames = round(frames_30 * fps / 30)`,
never below 3 frames for a settle or entrance (15f @30fps = 12f @24fps =
30f @60fps). Always state the fps next to a frame count.
- Micro feedback, button or icon: 4 to 8 frames.
- UI element entrance: 9 to 15 frames, plus 4 to 8 frames of settle.
- Title or logo reveal: 18 to 30 frames with anticipation and follow-through.
- Camera move on a map or product: 45 to 90 frames, ease-in-out, never stopping dead between beats.
- Hold after a reveal: at least 12 frames of near-stillness so the eye can land. A dead hold still breathes with secondary motion.

## Timing by weight
- Heavy: slow acceleration, small overshoot, long settle, deep squash on landing.
- Light: fast acceleration, larger overshoot, short settle, springy recovery.
- The same distance in fewer frames reads lighter and more urgent. More frames reads heavier and calmer.

## Stagger
- Offset related elements by 2 to 6 frames at 30 fps. Reading order first, decorative elements last.
- Stagger direction should follow the eye path or the cause: the thing that pushes moves first.

## The punch diagnosis
- Instant start: velocity near peak from frame zero and never decelerating (constant speed, e.g. linear) — add anticipation or an eased curve. Note an ease-out entrance *starts* at peak velocity by design and decelerates to rest; that is a healthy fast arrival, not an instant start, and the checker passes it.
- Instant stop: add overshoot, settle and follow-through.
- Constant speed: replace linear with a named curve.
- Everything at once: stagger.
- Straight path: add an arc and a settling rotation.
- Dead hold: add breathing secondary motion at low amplitude.
