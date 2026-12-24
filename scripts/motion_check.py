#!/usr/bin/env python3
"""Check keyframed motion for punchy, robotic timing. Easing-aware.

Usage: motion_check.py <keyframes.json>
       motion_check.py --help
Exit code 0 = pass, 1 = issues found, 2 = bad input.

The checker validates the declared keyframe plan (sampled through each
segment's easing curve), not rendered pixels. Feed it the final keyframe
values before delivery; a PASS means the plan is eased, not that the
render was inspected.

Input formats:
  Legacy:  [[frame, value], ...]  or  {"keyframes": [[f, v], ...]}
  Full:    {"fps": 30,
            "elements": [
              {"name": "title", "kind": "entrance",
               "properties": [
                 {"property": "position-y",
                  "easing": "soft-entrance-15-85",
                  "keyframes": [[0, 40], [15, 0]]},
                 {"property": "opacity", "easing": "ease-out",
                  "keyframes": [[0, 0], [8, 1]]}]},
              {"name": "card", "kind": "entrance", "property": "position-y",
               "easing": "ease-out", "keyframes": [[3, 32], [18, 0]]}
            ]}

One element may animate several properties: list them under "properties"
(each with its own keyframes/easing), or repeat the element with the same
"name" once per property. Tracks sharing a name are one element for the
stagger and competing-motion checks, so position+opacity on one title is
never flagged as two elements moving together. A golden example that
passes ships as assets/motion-check-example.json next to this skill.

kind: entrance | exit | progress | loop | move   (default: entrance)
  - entrance: must overshoot slightly OR land softly (decelerating curve,
    near-zero end velocity). A soft landing like cubic-bezier(0.15,0,0.15,1)
    passes without overshoot. Overshoot is capped (see below).
  - exit / progress / loop / move: missing overshoot is NOT an issue.
    Progress bars are also exempt from instant start/stop (steady is correct).
property: e.g. "opacity", "scale", "position-y". Opacity/scale collapsing
  to zero within one frame is flagged as sudden disappearance.
fps: optional, default 30. Frame-based limits (settle cap, stagger
  suggestion) scale with it; durations in this skill are quoted at 30 fps
  and scale as round(frames * fps / 30).
overshoot_cap: optional per element, as a fraction of travel distance
  (default 0.20). Raise it only for a deliberate cartoon/elastic pop.

Instant start, defined honestly: an ease-out entrance *starts* at peak
velocity by design (fast arrival, gentle landing) and passes. What fails
is starting at speed and staying at speed -- constant velocity from frame
zero (linear), i.e. no deceleration anywhere in the move.

Overshoot and settle are measured, not assumed: overshoot is reported as
a percentage of travel distance and fails above the cap; settle is the
frames from the overshoot peak until the value stays within 2% of travel
of the target, and fails if it drags past the fps-scaled cap.

easing (per track, or per keyframe for the segment starting at that key):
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
DEFAULT_OVERSHOOT_CAP = 0.20   # fraction of travel distance
OVERSHOOT_WARN = 0.12          # above this, warn even if under the cap
SETTLE_BAND = 0.02             # within 2% of travel of target = settled
SETTLE_CAP_30FPS = 18          # frames from overshoot peak to settled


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
    # key, Incoming Influence 85% / Speed 0 on the second. No overshoot.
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
    raise ValueError(
        f"unknown easing {spec!r}; use one of {sorted(NAMED)} "
        "or cubic-bezier(x1,y1,x2,y2)")


# ---------- input parsing ----------
def parse_input(data):
    """Return (fps, tracks). A track is one property of one element."""
    fps = 30.0
    if isinstance(data, dict) and "fps" in data:
        fps = float(data["fps"])
        if fps <= 0:
            raise ValueError(f"fps must be positive, got {data['fps']!r}")
    if isinstance(data, list):
        elements = [{"name": "element", "kind": "entrance", "keyframes": data}]
    elif isinstance(data, dict) and "elements" in data:
        elements = data["elements"]
    elif isinstance(data, dict) and "keyframes" in data:
        el = {k: data[k] for k in ("name", "kind", "property", "easing",
                                   "overshoot_cap") if k in data}
        el.setdefault("name", "element")
        el["keyframes"] = data["keyframes"]
        elements = [el]
    else:
        raise ValueError(
            "input must be a keyframe list, {keyframes:[...]}, or "
            "{elements:[...]}; see --help for the full format")
    if not isinstance(elements, list) or not elements:
        raise ValueError(
            "elements is empty: nothing to check is a FAIL, not a PASS. "
            "List every animated element with its keyframes.")
    tracks = []
    for el in elements:
        if not isinstance(el, dict):
            raise ValueError(f"each element must be an object, got {el!r}")
        name = el.get("name", "element")
        props = el.get("properties")
        if props is None:
            props = [{k: el[k] for k in ("property", "easing", "keyframes")
                      if k in el}]
        if not isinstance(props, list) or not props:
            raise ValueError(f"element {name!r}: properties is empty")
        for p in props:
            if not isinstance(p, dict) or "keyframes" not in p:
                raise ValueError(
                    f"element {name!r}: each property needs keyframes, "
                    f"got {p!r}")
            tracks.append({
                "name": name,
                "kind": p.get("kind", el.get("kind", "entrance")),
                "property": p.get("property", ""),
                "easing": p.get("easing", el.get("easing")),
                "overshoot_cap": p.get("overshoot_cap",
                                       el.get("overshoot_cap")),
                "keyframes": p["keyframes"],
            })
    return fps, tracks


def normalize_keys(track):
    keys = []
    for k in track["keyframes"]:
        try:
            if isinstance(k, dict):
                keys.append((float(k["frame"]), float(k["value"]),
                             k.get("easing")))
            else:
                keys.append((float(k[0]), float(k[1]), None))
        except (KeyError, IndexError, TypeError, ValueError):
            raise ValueError(
                f"element {track['name']!r}: bad keyframe {k!r}; "
                "use [frame, value] or {frame, value, easing}")
    keys.sort(key=lambda x: x[0])
    return keys


# ---------- sampling ----------
def sample(track, keys):
    """Per-frame (frame, value) samples following each segment's easing."""
    default_easing = track.get("easing")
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
    deduped = []
    for f, v in samples:
        if deduped and deduped[-1][0] == f:
            deduped[-1] = (f, v)
        else:
            deduped.append((f, v))
    return deduped, labels


def check_track(track, fps):
    name = track["name"]
    prop = str(track.get("property", "")).lower()
    label = f"{name}.{prop}" if prop else name
    kind = str(track.get("kind", "entrance")).lower()
    if kind not in KINDS:
        return label, [f"unknown kind {kind!r}, use one of {sorted(KINDS)}"], [], []
    keys = normalize_keys(track)
    if len(keys) < 2:
        return label, ["need at least two keyframes"], [], []
    samples, labels = sample(track, keys)
    values = [v for _, v in samples]
    velocities = [values[i + 1] - values[i] for i in range(len(values) - 1)]
    peak = max((abs(v) for v in velocities), default=0.0)
    issues, warnings, notes = [], [], []

    print(f"[{label}] kind={kind} frames {keys[0][0]:.0f}-{keys[-1][0]:.0f} "
          f"easing={', '.join(labels)}")
    print(f"  peak velocity: {peak:.4f} per frame (sampled through the easing curve)")

    if peak == 0:
        notes.append("no movement between keyframes")
        return label, issues, warnings, notes

    # Instant start / stop (progress bars are supposed to be steady).
    # An ease-out entrance starts AT peak velocity by design and decelerates
    # to rest -- that is a healthy entrance, not an instant start. The punchy
    # tell is starting at speed and staying at speed (constant velocity,
    # e.g. linear): first frame near peak AND no meaningful deceleration.
    if kind != "progress" and velocities:
        half = max(1, len(velocities) // 2)
        first_half = sum(abs(v) for v in velocities[:half]) / half
        second_half = (sum(abs(v) for v in velocities[half:])
                       / max(1, len(velocities) - half))
        decelerates = second_half < 0.5 * first_half
        if abs(velocities[0]) > 0.5 * peak and not decelerates:
            issues.append("instant start: velocity is already near peak on "
                          "frame zero and never decelerates (constant speed); "
                          "ease the move or add anticipation")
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

    # Overshoot (capped) and settle (measured), as fractions of travel.
    start, target = values[0], values[-1]
    travel = abs(target - start)
    overshoot = (max(values) - target) if target >= start else (target - min(values))
    overshoot = max(0.0, overshoot)
    ratio = overshoot / travel if travel else 0.0
    print(f"  overshoot beyond target: {overshoot:.4f} "
          f"({ratio:.1%} of travel)")
    cap = track.get("overshoot_cap")
    cap = DEFAULT_OVERSHOOT_CAP if cap is None else float(cap)
    if ratio > cap:
        issues.append(f"excessive overshoot: {ratio:.1%} of travel exceeds "
                      f"the {cap:.0%} cap; dial the curve down, or raise "
                      "overshoot_cap only for a deliberate cartoon pop")
    elif ratio > OVERSHOOT_WARN:
        warnings.append(f"large overshoot: {ratio:.1%} of travel; fine for "
                        "playful pops, too much for calm/premium motion")

    if overshoot > 0 and travel:
        # Settle: frames from the overshoot peak until the value enters the
        # 2%-of-travel band around target and stays there.
        peak_i = (values.index(max(values)) if target >= start
                  else values.index(min(values)))
        band = SETTLE_BAND * travel
        settle_i = None
        for i in range(peak_i, len(values)):
            if all(abs(v - target) <= band for v in values[i:]):
                settle_i = i
                break
        if settle_i is None:
            issues.append("never settles: value is still outside 2% of "
                          "travel of the target at the last keyframe")
        else:
            settle_frames = samples[settle_i][0] - samples[peak_i][0]
            settle_cap = max(3, round(SETTLE_CAP_30FPS * fps / 30))
            print(f"  settle: {settle_frames:.0f} frames from overshoot peak "
                  f"to within 2% of target (cap {settle_cap} at {fps:g} fps)")
            if settle_frames > settle_cap:
                issues.append(f"settle drags: {settle_frames:.0f} frames from "
                              f"overshoot peak to rest exceeds the "
                              f"{settle_cap}-frame cap at {fps:g} fps; "
                              "increase decay or shorten the tail")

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
    if prop in ("opacity", "scale") or "opacity" in name.lower() or "scale" in name.lower():
        vmax = max(abs(v) for v in values) or 1.0
        for (f0, v0), (f1, v1) in zip(samples, samples[1:]):
            if abs(v0) > 0.5 * vmax and abs(v1) <= 0.02 * vmax and f1 - f0 <= 1:
                issues.append(f"sudden disappearance at frame {f1:.0f}: {prop or 'value'} "
                              f"drops {v0:.3f} -> {v1:.3f} in one frame with no exit "
                              "animation; give it an exit of at least 4-6 frames")
                break
    return label, issues, warnings, notes


def check_group(tracks, parsed, fps):
    """Stagger and competing motion, counted per element (not per track).

    Tracks sharing a name are properties of one element: they start and
    move together by design and must not read as no-stagger or competing
    motion.
    """
    issues, warnings = [], []
    elements = {}   # name -> {start, end, kinds}
    for track, keys in parsed:
        if len(keys) < 2:
            continue
        el = elements.setdefault(track["name"],
                                 {"start": keys[0][0], "end": keys[-1][0],
                                  "kinds": set()})
        el["start"] = min(el["start"], keys[0][0])
        el["end"] = max(el["end"], keys[-1][0])
        el["kinds"].add(str(track.get("kind", "entrance")).lower())

    stagger_lo = max(1, round(2 * fps / 30))
    stagger_hi = max(stagger_lo, round(6 * fps / 30))
    starts = {}
    for name, el in elements.items():
        if "entrance" in el["kinds"]:
            starts.setdefault(el["start"], []).append(name)
    for frame, names in sorted(starts.items()):
        if len(names) > 1:
            issues.append(f"no stagger: {', '.join(names)} all enter on frame "
                          f"{frame:.0f}; offset related elements by "
                          f"{stagger_lo}-{stagger_hi} frames at {fps:g} fps")
    # Competing motion: 3+ distinct elements actively moving together.
    intervals = [(n, el["start"], el["end"]) for n, el in elements.items()
                 if el["end"] > el["start"]]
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


def main(argv) -> int:
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) == 2 else 2
    try:
        with open(argv[1]) as fh:
            data = json.load(fh)
    except FileNotFoundError:
        print(f"error: no such file: {argv[1]}")
        return 2
    except json.JSONDecodeError as exc:
        print(f"error: {argv[1]} is not valid JSON: {exc}")
        return 2
    try:
        fps, tracks = parse_input(data)
    except (ValueError, TypeError) as exc:
        print(f"error: bad input: {exc}")
        return 2

    all_issues, all_warnings, parsed = [], [], []
    for track in tracks:
        try:
            label, issues, warnings, notes = check_track(track, fps)
            parsed.append((track, normalize_keys(track)))
        except ValueError as exc:
            print(f"error: bad input: {exc}")
            return 2
        for note in notes:
            print(f"  note: {note}")
        all_issues += [f"{label}: {i}" for i in issues]
        all_warnings += [f"{label}: {w}" for w in warnings]

    group_issues, group_warnings = check_group(tracks, parsed, fps)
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
    raise SystemExit(main(sys.argv))
