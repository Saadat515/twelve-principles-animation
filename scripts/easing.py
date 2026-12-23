#!/usr/bin/env python3
"""Frame-by-frame easing values.

Usage: easing.py <curve> <frames> [overshoot]
Curves: linear, ease-in, ease-out, ease-in-out, ease-out-back,
ease-in-back, ease-out-elastic, ease-out-bounce, anticipation
Prints normalized progress per frame, ready to paste into any tool.
"""
import math
import sys


def bounce(t: float) -> float:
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


def curve(name: str, t: float, s: float) -> float:
    if name == "linear":
        return t
    if name == "ease-in":
        return t * t * t
    if name == "ease-out":
        return 1 - (1 - t) ** 3
    if name == "ease-in-out":
        return 4 * t**3 if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2
    if name == "ease-out-back":
        return 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2
    if name == "ease-in-back":
        return (s + 1) * t**3 - s * t**2
    if name == "ease-out-elastic":
        if t in (0.0, 1.0):
            return t
        return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1
    if name == "ease-out-bounce":
        return bounce(t)
    if name == "anticipation":
        # Counter-move to -6% in the first quarter, then ease-out to target.
        if t < 0.25:
            return -0.06 * math.sin(t / 0.25 * math.pi / 2)
        u = (t - 0.25) / 0.75
        return -0.06 + 1.06 * (1 - (1 - u) ** 3)
    raise SystemExit(f"unknown curve: {name}")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    name, frames = sys.argv[1], int(sys.argv[2])
    s = float(sys.argv[3]) if len(sys.argv) > 3 else 1.70158
    values = [curve(name, i / frames, s) for i in range(frames + 1)]
    print(f"{name}, {frames} frames, overshoot {s}")
    for i, v in enumerate(values):
        bar = "#" * max(0, int(v * 40))
        print(f"frame {i:3d}  {v:7.4f}  {bar}")
    peak = max(abs(values[i + 1] - values[i]) for i in range(frames))
    print(f"peak step per frame: {peak:.4f} of total distance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
