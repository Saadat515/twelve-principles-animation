#!/usr/bin/env python3
"""Frame-by-frame easing values.

Usage: easing.py <curve> <frames> [overshoot]
       easing.py --preset <title|card|button|cursor|soft-entrance-15-85> [--fps N]
       easing.py --help
Curves: linear, ease-in, ease-out, ease-in-out, ease-out-back,
ease-in-back, ease-out-elastic, ease-out-bounce, anticipation,
soft-entrance-15-85, or cubic-bezier(x1,y1,x2,y2)
The overshoot number applies only to the *-back curves; other curves
(including soft-entrance-15-85, which has no overshoot) ignore it.
Preset durations are quoted at 30 fps; --fps scales them explicitly as
round(frames * fps / 30), never below 3 frames.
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
    if name == "soft-entrance-15-85":
        return bezier(0.15, 0.0, 0.15, 1.0, t)
    if name.startswith("cubic-bezier(") and name.endswith(")"):
        parts = [float(v) for v in name[len("cubic-bezier("):-1].split(",")]
        return bezier(parts[0], parts[1], parts[2], parts[3], t)
    if name == "anticipation":
        # Counter-move to -6% in the first quarter, then ease-out to target.
        if t < 0.25:
            return -0.06 * math.sin(t / 0.25 * math.pi / 2)
        u = (t - 0.25) / 0.75
        return -0.06 + 1.06 * (1 - (1 - u) ** 3)
    raise ValueError(f"unknown curve: {name}")


def bezier(x1, y1, x2, y2, t):
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        u = (lo + hi) / 2
        x = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3
        if x < t:
            lo = u
        else:
            hi = u
    u = (lo + hi) / 2
    return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3


PRESETS = {
    "soft-entrance-15-85": ("soft-entrance-15-85", 15, None,
        "Editor's own entrance. AE: key1 Outgoing Influence 15% Speed 0, "
        "key2 Incoming Influence 85% Speed 0 = cubic-bezier(0.15,0,0.15,1). "
        "No overshoot; long deceleration is the settle. "
        "Default duration 15f @30fps, adjustable 12-18f to taste. "
        "Exit: ease-in 6-8f."),
    "title": ("ease-out-back", 14, 1.2,
        "Anticipation 4f counter-move -8px; entrance 14f ease-out-back "
        "overshoot 1.2; settle 6f follow-through; hold >=12f; exit 8f ease-in up+fade."),
    "card": ("soft-entrance-15-85", 12, None,
        "Anticipation 3f; entrance 12f soft-entrance-15-85 rise 32px, "
        "opacity over first 8f; settle 5f, inner stagger 2f; exit 7f ease-in down+fade."),
    "button": ("ease-out-back", 10, 1.4,
        "Entrance 10f ease-out-back 1.4 scale 90->100%; press 3f squash 96%; "
        "release 6f ease-out-back 1.7 to 102% then 100%; exit 6f ease-in."),
    "cursor": ("ease-in-out", 15, None,
        "Move 12-18f ease-in-out on an arc; hover anticipation 2f; click 3f "
        "squash 92% then 5f ease-out-back; exit 5f fade with 8px drift."),
}


BACK_CURVES = {"ease-out-back", "ease-in-back"}


def scale_frames(frames_30fps: int, fps: float) -> int:
    """Durations are quoted at 30 fps; scale explicitly, floor of 3."""
    return max(3, round(frames_30fps * fps / 30))


def main(argv) -> int:
    args = argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if args else 2
    fps = 30.0
    if "--fps" in args:
        i = args.index("--fps")
        try:
            fps = float(args[i + 1])
        except (IndexError, ValueError):
            print("error: --fps needs a number, e.g. --fps 24")
            return 2
        if fps <= 0:
            print(f"error: fps must be positive, got {fps:g}")
            return 2
        args = args[:i] + args[i + 2:]
    preset_s = None
    if args and args[0] == "--preset":
        if len(args) < 2:
            print(f"error: --preset needs a name; choose from {sorted(PRESETS)}")
            return 2
        preset = args[1]
        if preset not in PRESETS:
            print(f"error: unknown preset {preset!r}; choose from {sorted(PRESETS)}")
            return 2
        name, frames_30, preset_s, spec = PRESETS[preset]
        frames = scale_frames(frames_30, fps)
        print(f"preset {preset}: {spec}")
        print(f"entrance curve {name}, {frames} frames @{fps:g}fps"
              + (f" (scaled from {frames_30}f @30fps)" if fps != 30 else ""))
    elif len(args) < 2:
        print(__doc__)
        return 2
    else:
        name = args[0]
        try:
            frames = int(args[1])
        except ValueError:
            print(f"error: frames must be a whole number, got {args[1]!r}")
            return 2
        if frames < 1:
            print(f"error: frames must be at least 1, got {frames}")
            return 2
    s = preset_s if preset_s is not None else 1.70158
    if len(args) > 2 and args[0] != "--preset":
        try:
            s = float(args[2])
        except ValueError:
            print(f"error: overshoot must be a number, got {args[2]!r}")
            return 2
    try:
        values = [curve(name, i / frames, s) for i in range(frames + 1)]
    except ValueError as exc:
        print(f"error: {exc}; run with --help for the curve list")
        return 2
    if name in BACK_CURVES:
        print(f"{name}, {frames} frames, overshoot {s}")
    else:
        print(f"{name}, {frames} frames (no overshoot parameter)")
    for i, v in enumerate(values):
        bar = "#" * max(0, int(v * 40))
        print(f"frame {i:3d}  {v:7.4f}  {bar}")
    peak = max(abs(values[i + 1] - values[i]) for i in range(frames))
    print(f"peak step per frame: {peak:.4f} of total distance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
