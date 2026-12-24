// Easing library for web, Remotion and canvas motion.
// t is normalized time 0..1. Entrances ease out, exits ease in,
// moves between resting states ease in-out. Never linear for organic motion.
export const easeOutCubic = (t) => 1 - Math.pow(1 - t, 3);
export const easeInCubic = (t) => t * t * t;
export const easeInOutCubic = (t) =>
  t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

// Overshoot dial: 1.2 restrained, 1.7 standard, 2.5 cartoon.
export const easeOutBack = (t, s = 1.70158) =>
  1 + (s + 1) * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2);

// CSS cubic-bezier(x1, y1, x2, y2) as a function of t (solves x(u) = t).
export const cubicBezier = (x1, y1, x2, y2) => (t) => {
  if (t <= 0) return 0;
  if (t >= 1) return 1;
  const xOf = (u) =>
    3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3;
  const yOf = (u) =>
    3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    if (xOf(mid) < t) lo = mid;
    else hi = mid;
  }
  return yOf((lo + hi) / 2);
};

// The editor's own entrance, soft-entrance-15-85: After Effects keyframe 1
// Outgoing Influence 15% / Speed 0, keyframe 2 Incoming Influence 85% /
// Speed 0. No overshoot; the long deceleration is the settle (soft landing).
// Default duration 15 frames at 30 fps, adjustable 12-18 frames to taste.
export const softEntrance1585 = cubicBezier(0.15, 0, 0.15, 1);
export const SOFT_ENTRANCE_15_85 = {
  curve: softEntrance1585,
  bezier: [0.15, 0, 0.15, 1],
  durationFrames30Fps: 15,
  durationRange30Fps: [12, 18],
};

// Counter-move first, then the main action. The anticipation principle.
export const anticipation = (t) => {
  if (t < 0.25) return -0.06 * Math.sin((t / 0.25) * (Math.PI / 2));
  const u = (t - 0.25) / 0.75;
  return -0.06 + 1.06 * easeOutCubic(u);
};

// Durations in this skill are quoted at 30 fps. Scale explicitly for the
// delivery rate: frames = round(frames30 * fps / 30), never below 3 for a
// settle or entrance.
export const framesAtFps = (frames30Fps, fps) =>
  Math.max(3, Math.round((frames30Fps * fps) / 30));

// Frame helper: progress of a move starting at startFrame over duration frames.
export const progress = (frame, startFrame, duration, curve = easeOutCubic) => {
  const t = Math.min(1, Math.max(0, (frame - startFrame) / duration));
  return curve(t);
};

// Stagger helper: start frame for item i in a group. Offset is 2-6 frames
// at 30 fps; pass framesAtFps(offset, fps) at other rates.
export const staggerStart = (baseFrame, i, offsetFrames = 3) =>
  baseFrame + i * offsetFrames;
