#!/usr/bin/env python3
"""Check keyframed motion for punchy, robotic timing.

Usage: motion_check.py <keyframes.json>
Input: a JSON list of [frame, value] pairs, or {"keyframes": [[f, v], ...]}.
Reports per-segment velocity, velocity jumps at keys, instant starts
and stops, and whether the move overshoots and settles.
"""
import json
import sys


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    data = json.load(open(sys.argv[1]))
    keys = data["keyframes"] if isinstance(data, dict) else data
    keys = sorted((float(f), float(v)) for f, v in keys)
    if len(keys) < 2:
        print("need at least two keyframes")
        return 2

    segments = []
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f1 == f0:
            continue
        segments.append((f0, f1, (v1 - v0) / (f1 - f0)))

    print("segments (frame range, velocity per frame):")
    for f0, f1, vel in segments:
        print(f"  {f0:6.0f} to {f1:6.0f}   {vel:+.4f}")

    peak = max(abs(v) for _, _, v in segments)
    print(f"peak velocity: {peak:.4f} per frame")

    issues = []
    if segments and abs(segments[0][2]) > 0.5 * peak:
        issues.append("instant start: first segment already near peak velocity, add anticipation or ease-out")
    if segments and abs(segments[-1][2]) > 0.5 * peak:
        issues.append("instant stop: last segment still near peak velocity, add overshoot and settle")
    for (a, b) in zip(segments, segments[1:]):
        jump = abs(b[2] - a[2])
        if peak and jump > 0.6 * peak:
            issues.append(f"velocity punch near frame {b[0]:.0f}: jump {jump:.4f}, smooth the curve through this key")

    values = [v for _, v in keys]
    target = values[-1]
    overshoot = max(values) - target if target >= values[0] else target - min(values)
    print(f"overshoot beyond target: {overshoot:.4f}")
    if overshoot <= 0:
        issues.append("no overshoot: professional entrances pass the target slightly and settle back")

    if issues:
        print("issues:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("no punchy tells found: starts and stops are eased, velocity is continuous")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
