#!/usr/bin/env python3
"""Check keyframed motion for punchy, robotic timing. Easing-aware.

Usage: motion_check.py <keyframes.json>
Exit code 0 = pass, 1 = issues found, 2 = bad input.

Input formats:
  Legacy:  [[frame, value], ...]  or  {"keyframes": [[f, v], ...]}
  Full:    {"elements": [
              {"name": "title", "kind": "entrance", "property": "position-y",
               "easing": "soft-entrance-15-85",
               "keyframes": [[0, 40], [14, 0]]},
              {"name": "card", "kind": "exit",
               "keyframes": [{"frame": 60, "value": 1, "easing": "ease-in"},
                             {"frame": 68, "value": 0}]}
            ]}

kind: entrance | exit | progress | loop | move   (default: entrance)
  - entrance: must overshoot slightly OR land softly (decelerating curve,
    near-zero end velocity). A soft landing like cubic-bezier(0.15,0,0.15,1)
    passes without overshoot.
  - exit / progress / loop / move: missing overshoot is NOT an issue.
    Progress bars are also exempt from instant start/stop (steady is correct).
property: e.g. "opacity", "scale", "position-y". Opacity/scale collapsing
  to zero within one frame is flagged as sudden disappearance.

easing (per element, or per keyframe for the segment starting at that key):
  a named curve (linear, ease-in, ease-out, ease-in-out, ease-out-back,
  ease-in-back, ease-out-elastic, ease-out-bounce, anticipation,
  soft-entrance-15-85), a cubic-bezier list [x1, y1, x2, y2], or the string
  "cubic-bezier(x1, y1, x2, y2)". Velocity is computed by sampling the
  eased curve, never by linear interpolation between keyframes.
  No easing given = linear (and the checker will say so).
"""
import json
import math
import sys

KINDS = {"entrance", "exit", "progress", "loop", "move"}


# ---------- easing curves ----------
def _bounce(t):
    n1, d1 = 7.5625, 2.75
    if t < 1 / d1:
        return n1 * t * t
    if t < 2 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def bezier_ease(x1, y1, x2, y2):
    """Return f(t) for CSS cubic-bezier(x1,y1,x2,y2), solving x(u)=t."""
    def x_of(u):
        return 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3

    def y_of(u):
        return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3

    def f(t):
        if t <= 0:
            return 0.0
        if t >= 1:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if x_of(mid) < t:
                lo = mid
            else:
                hi = mid
        return y_of((lo + hi) / 2)

    return f


NAMED = {
    "linear": lambda t: t,
    "ease-in": lambda t: t ** 3,
    "ease-out": lambda t: 1 - (1 - t) ** 3,
    "ease-in-out": lambda t: 4 * t ** 3 if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2,
    "ease-out-back": lambda t: 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2,
    "ease-in-back": lambda t: 2.70158 * t ** 3 - 1.70158 * t ** 2,
    "ease-out-elastic": lambda t: t if t in (0.0, 1.0) else
        2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1,
    "ease-out-bounce": _bounce,
    "anticipation": lambda t: (-0.06 * math.sin(t / 0.25 * math.pi / 2) if t < 0.25
                               else -0.06 + 1.06 * (1 - (1 - (t - 0.25) / 0.75) ** 3)),
    # Editor's own entrance: AE Outgoing Influence 15% / Speed 0 on the first
    # key, Incoming Influence 85% / Speed 0 on the second.
    "soft-entrance-15-85": bezier_ease(0.15, 0.0, 0.15, 1.0),
}


def resolve_easing(spec):
    """Return (function, label) for an easing spec; default linear."""
    if spec is None:
        return NAMED["linear"], "linear (none given)"
    if isinstance(spec, (list, tuple)) and len(spec) == 4:
        x1, y1, x2, y2 = (float(v) for v in spec)
        return bezier_ease(x1, y1, x2, y2), f"cubic-bezier({x1},{y1},{x2},{y2})"
    if isinstance(spec, str):
        s = spec.strip().lower()
        if s.startswith("cubic-bezier(") and s.endswith(")"):
            parts = [float(v) for v in s[len("cubic-bezier("):-1].split(",")]
            if len(parts) == 4:
                return bezier_ease(*parts), s
        if s in NAMED:
            return NAMED[s], s
    raise ValueError(f"unknown easing: {spec!r}")


# ---------- input parsing ----------
def parse_elements(data):
    if isinstance(data, list):
        return [{"name": "element", "kind": "entrance", "keyframes": data}]
    if isinstance(data, dict) and "elements" in data:
        return data["elements"]
    if isinstance(data, dict) and "keyframes" in data:
        el = {k: data[k] for k in ("name", "kind", "property", "easing") if k in data}
        el.setdefault("name", "element")
        el["keyframes"] = data["keyframes"]
        return [el]
    raise ValueError("input must be a keyframe list, {keyframes:[...]}, or {elements:[...]}")


def normalize_keys(element):
    keys = []
    for k in element["keyframes"]:
        if isinstance(k, dict):
            keys.append((float(k["frame"]), float(k["value"]), k.get("easing")))
        else:
            keys.append((float(k[0]), float(k[1]), None))
    keys.sort(key=lambda x: x[0])
    return keys


# ---------- sampling ----------
def sample(element, keys):
    """Per-frame (frame, value) samples following each segment's easing."""
    default_easing = element.get("easing")
    samples = []
    labels = []
    for (f0, v0, e0), (f1, v1, _e1) in zip(keys, keys[1:]):
        fn, label = resolve_easing(e0 if e0 is not None else default_easing)
        labels.append(label)
        span = f1 - f0
        if span <= 0:
            samples.append((f1, v1))
            continue
        steps = max(1, int(round(span)))
        for i in range(steps):
            t = i / span
            samples.append((f0 + i, v0 + (v1 - v0) * fn(t)))
    samples.append((keys[-1][0], keys[-1][1]))
    # Dedupe consecutive frames, keep last.
    deduped = []
    for f, v in samples:
        if deduped and deduped[-1][0] == f:
            deduped[-1] = (f, v)
        else:
            deduped.append((f, v))
    return deduped, labels


def check_element(element):
    name = element.get("name", "element")
    kind = str(element.get("kind", "entrance")).lower()
    if kind not in KINDS:
        return name, kind, [f"unknown kind {kind!r}, use one of {sorted(KINDS)}"], []
    keys = normalize_keys(element)
    if len(keys) < 2:
        return name, kind, ["need at least two keyframes"], []
    samples, labels = sample(element, keys)
    values = [v for _, v in samples]
    velocities = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    peak = max((abs(v) for v in velocities), default=0.0)
    issues, notes = [], []

    print(f"[{name}] kind={kind} frames {keys[0][0]:.0f}-{keys[-1][0]:.0f} "
          f"easing={', '.join(labels)}")
    print(f"  peak velocity: {peak:.4f} per frame (sampled through the easing curve)")

    if peak == 0:
        notes.append("no movement between keyframes")
        return name, kind, issues, notes

    # Instant start / stop (progress bars are supposed to be steady).
    if kind != "progress":
        if abs(velocities[0]) > 0.5 * peak:
            issues.append("instant start: first frame already near peak velocity, "
                          "add anticipation or an ease that starts from rest")
        # Exits end at speed by design (ease-in departure); only entrances
        # and moves must arrive at rest.
        if kind in ("entrance", "move") and abs(velocities[-1]) > 0.5 * peak:
            issues.append("instant stop: last frame still near peak velocity, "
                          "add settle or an ease that ends at rest")

    # Velocity punches between consecutive frames.
    for i in range(len(velocities) - 1):
        jump = abs(velocities[i + 1] - velocities[i])
        if jump > 0.6 * peak:
            issues.append(f"velocity punch near frame {samples[i + 1][0]:.0f}: "
                          f"jump {jump:.4f}, smooth the curve through this key")

    # Overshoot / soft landing, only where it belongs.
    start, target = values[0], values[-1]
    overshoot = (max(values) - target) if target >= start else (target - min(values))
    print(f"  overshoot beyond target: {overshoot:.4f}")
    if kind == "entrance" and overshoot <= 0:
        tail = velocities[-max(1, len(velocities) // 4):]
        soft = (abs(velocities[-1]) < 0.1 * peak
                and sum(abs(v) for v in tail) / len(tail) < 0.35 * peak)
        if soft:
            notes.append("no overshoot, but soft landing: decelerating curve ends "
                         "near rest, acceptable for an entrance")
        else:
            issues.append("no overshoot and no soft landing: entrance should pass "
                          "the target slightly and settle, or decelerate to rest")

    # Sudden disappearance: opacity/scale collapsing to zero in one frame.
    prop = str(element.get("property", "")).lower()
    if prop in ("opacity", "scale") or "opacity" in name.lower() or "scale" in name.lower():
        vmax = max(abs(v) for v in values) or 1.0
        for (f0, v0), (f1, v1) in zip(samples, samples[1:]):
            if abs(v0) > 0.5 * vmax and abs(v1) <= 0.02 * vmax and f1 - f0 <= 1:
                issues.append(f"sudden disappearance at frame {f1:.0f}: {prop or 'value'} "
                              f"drops {v0:.3f} -> {v1:.3f} in one frame with no exit "
                              "animation; give it an exit of at least 4-6 frames")
                break
    return name, kind, issues, notes


def check_group(elements, parsed):
    """Stagger and simultaneous competing motion across elements."""
    issues, warnings = [], []
    starts = {}
    for el, keys in parsed:
        if str(el.get("kind", "entrance")).lower() == "entrance" and keys:
            starts.setdefault(keys[0][0], []).append(el.get("name", "element"))
    for frame, names in sorted(starts.items()):
        if len(names) > 1:
            issues.append(f"no stagger: {', '.join(names)} all enter on frame "
                          f"{frame:.0f}; offset related elements by 2-6 frames")
    # Competing motion: 3+ elements actively moving over the same frames.
    intervals = [(el.get("name", "element"), keys[0][0], keys[-1][0])
                 for el, keys in parsed if len(keys) >= 2 and keys[-1][0] > keys[0][0]]
    if len(intervals) >= 3:
        frames = sorted({f for _, a, b in intervals for f in (a, b)})
        worst = (0, None, [])
        for f in frames:
            active = [n for n, a, b in intervals if a <= f < b]
            if len(active) > worst[0]:
                worst = (len(active), f, active)
        if worst[0] >= 3:
            warnings.append(f"simultaneous competing motion: {worst[0]} elements moving "
                            f"together around frame {worst[1]:.0f} "
                            f"({', '.join(worst[2])}); check the eye has one hero "
                            "movement at a time")
    return issues, warnings


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    try:
        data = json.load(open(sys.argv[1]))
        elements = parse_elements(data)
    except (ValueError, KeyError, TypeError) as exc:
        print(f"bad input: {exc}")
        return 2

    all_issues, all_warnings, parsed = [], [], []
    for element in elements:
        try:
            name, _kind, issues, notes = check_element(element)
            parsed.append((element, normalize_keys(element)))
        except ValueError as exc:
            print(f"bad input: {exc}")
            return 2
        for note in notes:
            print(f"  note: {note}")
        all_issues += [f"{name}: {i}" for i in issues]

    group_issues, group_warnings = check_group(elements, parsed)
    all_issues += group_issues
    all_warnings += group_warnings

    if all_warnings:
        print("warnings:")
        for w in all_warnings:
            print(f"  - {w}")
    if all_issues:
        print("issues:")
        for issue in all_issues:
            print(f"  - {issue}")
        print("FAIL: fix the issues above before delivery")
        return 1
    print("PASS: no punchy tells found; starts, stops and settles are eased")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
