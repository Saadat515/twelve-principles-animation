# Twelve Principles Animation

A Claude skill for smooth, professional motion. Most AI-generated animation is punchy: linear interpolation, instant starts and stops, everything moving at once, straight-line paths. This skill fixes that with the twelve principles of animation, measured easing curves, timing charts and velocity checks.

## What is inside
- `SKILL.md` — the method: diagnose punchy motion, apply the principles, build with ready values, review like an animator.
- `references/principles.md` — all twelve principles translated for motion design, each with its failure mode.
- `references/easing-and-timing.md` — curve choice, durations in frames, timing by weight, stagger, and the punch diagnosis.
- `references/motion-design-translation.md` — typography, logo, UI film, map animation, edit transitions and AI video prompts.
- `scripts/easing.py` — frame-by-frame easing values for any tool.
- `scripts/motion_check.py` — checks keyframed motion for instant starts, instant stops, velocity punches and missing overshoot.
- `assets/ae-expressions.md` — After Effects expressions for overshoot and settle, squash with constant volume, follow-through lag and breathing holds.
- `assets/easing.js` — easing library for web, Remotion and canvas.

## Install
With the skills CLI:

```bash
npx skills add Saadat515/twelve-principles-animation -g -a claude-code
```

Or copy this folder into your Claude skills directory.

## Scripts
```bash
python3 scripts/easing.py anticipation 12
python3 scripts/motion_check.py keyframes.json
```

## License
MIT
