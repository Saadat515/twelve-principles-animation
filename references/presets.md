# Ready presets

Frame counts are at 30 fps. Scale proportionally for 24/25 fps (multiply by
fps/30, round, never below 3 frames for a settle). Print any preset with
`python3 scripts/easing.py --preset <name>` (add `--fps N` to scale;
paths are relative to the skill folder).

## soft-entrance-15-85 — the editor's own entrance
- After Effects: first keyframe **Outgoing Influence 15%, Speed 0**;
  second keyframe **Incoming Influence 85%, Speed 0**.
- Equivalent curve: `cubic-bezier(0.15, 0, 0.15, 1)`.
- Use: element entrances that should feel calm and premium. No overshoot;
  the long deceleration is the settle (soft landing).
- Duration: **default 15 frames at 30 fps** (0.50 s), adjustable
  12–18 frames to taste. Scale for other rates:
  `round(frames * fps / 30)` (12f @24fps, 30f @60fps).
- Anticipation: none by default; add a 3-frame counter-move only when the
  element is a hero. Exit: pair with ease-in over 6–8 frames, never a cut.

## title
- Anticipation: 4 frames, counter-move −8 px (or scale 98%), ease-in.
- Entrance: 14 frames, ease-out-back overshoot 1.2 (≈3% past target),
  rising 24–40 px on a slight arc, rotation settles to 0.
- Settle: 6 frames follow-through on shadow/underline, 2 frames behind.
- Hold: at least 12 frames near-still.
- Exit: 8 frames ease-in, up 16 px + fade. Never vanish in one frame.

## card
- Anticipation: 3 frames, scale 99% or −4 px counter-move.
- Entrance: 12 frames soft-entrance-15-85, rise 32 px, opacity 0→100 over
  the first 8 frames. Soft landing, no overshoot needed.
- Settle: 5 frames, inner elements stagger in 2 frames apart.
- Exit: 7 frames ease-in, down 12 px + fade.

## button
- Entrance: 10 frames ease-out-back overshoot 1.4, scale 90%→100%.
- Press: 3 frames anticipation squash to 96% scale, ease-in.
- Release: 6 frames ease-out-back overshoot 1.7, scale 96%→102%→100%.
- Exit: 6 frames ease-in scale to 94% + fade.

## cursor
- Move: 12–18 frames ease-in-out on an arc (control point offset 10–20%
  of the distance perpendicular to travel), never a straight line.
- Hover anticipation: 2-frame pause or 2 px settle before the click.
- Click: 3 frames squash to 92% scale, then 5 frames ease-out-back to 100%.
- Exit: 5 frames fade while drifting 8 px in the travel direction.
