# After Effects expressions

## Soft entrance 15/85 (the editor's own entrance)

Preferred: two keyframes, no expression. First keyframe **Outgoing
Influence 15%, Speed 0**; second keyframe **Incoming Influence 85%,
Speed 0** (Keyframe Velocity dialog). Equivalent curve:
`cubic-bezier(0.15, 0, 0.15, 1)`. No overshoot; the long deceleration is
the settle. Default duration 15 frames at 30 fps, adjustable 12–18 frames
to taste; scale for other rates as `round(frames * fps / 30)`.

When the value must be driven by an expression instead (slider, null, or
procedural start/end), this reproduces the same curve. Set `startVal`,
`endVal`, `startTime` and `durFrames` for the property; works for a
scalar property — for Position, apply per dimension or lerp the arrays
with `p`.

```javascript
// soft-entrance-15-85 = cubic-bezier(0.15, 0, 0.15, 1), no overshoot
startVal = 40; endVal = 0;              // e.g. Position Y offset -> rest
startTime = inPoint; durFrames = 15;    // 15f @30fps default, 12-18 to taste
function bezierY(t) {
  x1 = 0.15; y1 = 0; x2 = 0.15; y2 = 1;
  lo = 0; hi = 1;
  for (i = 0; i < 40; i++) {
    u = (lo + hi) / 2;
    x = 3 * Math.pow(1 - u, 2) * u * x1 + 3 * (1 - u) * u * u * x2 + u * u * u;
    if (x < t) lo = u; else hi = u;
  }
  u = (lo + hi) / 2;
  return 3 * Math.pow(1 - u, 2) * u * y1 + 3 * (1 - u) * u * u * y2 + u * u * u;
}
t = clamp((time - startTime) / (durFrames * thisComp.frameDuration), 0, 1);
p = bezierY(t);
startVal + (endVal - startVal) * p;
```

## Overshoot and settle on a keyframed property
Apply to Position, Scale or Rotation after two keyframes. Adjust freq and decay to taste.

```javascript
freq = 2.2; decay = 5;
n = 0;
if (numKeys > 0) { n = nearestKey(time).index; if (key(n).time > time) n--; }
if (n == 0) value;
else {
  t = time - key(n).time;
  amp = velocityAtTime(key(n).time - thisComp.frameDuration / 10);
  w = freq * Math.PI * 2;
  value + amp * (Math.sin(t * w) / Math.exp(decay * t) / w);
}
```

## Squash and stretch with constant volume
Apply to Scale. Drive `s` from speed or a slider. The reciprocal keeps
area exactly constant: `(1 + s) * 1/(1 + s) = 1`. (Using `1 - s` on the
other axis shrinks the area by `s²` — the shape visibly loses mass.)

```javascript
s = 0.12; // squash amount at impact
[x, y] = value;
[x * (1 + s), y / (1 + s)];
```

## Follow-through lag for a child layer
Apply to a label, shadow or trailing element following a parent property.

```javascript
delay = 3; // frames
parentPos = thisComp.layer("Hero").transform.position;
parentPos.valueAtTime(time - delay * thisComp.frameDuration);
```

## Breathing hold
Low-amplitude secondary motion so a hold never dies.

```javascript
amp = 2; freq = 0.5;
value + [0, Math.sin(time * freq * Math.PI * 2) * amp];
```
