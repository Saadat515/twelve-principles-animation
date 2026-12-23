# After Effects expressions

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
Apply to Scale. Drive `s` from speed or a slider; area stays constant.

```javascript
s = 0.12; // squash amount at impact
[x, y] = value;
[x * (1 + s), y * (1 - s)];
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
