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

// Counter-move first, then the main action. The anticipation principle.
export const anticipation = (t) => {
  if (t < 0.25) return -0.06 * Math.sin((t / 0.25) * (Math.PI / 2));
  const u = (t - 0.25) / 0.75;
  return -0.06 + 1.06 * easeOutCubic(u);
};

// Frame helper: progress of a move starting at startFrame over duration frames.
export const progress = (frame, startFrame, duration, curve = easeOutCubic) => {
  const t = Math.min(1, Math.max(0, (frame - startFrame) / duration));
  return curve(t);
};

// Stagger helper: start frame for item i in a group.
export const staggerStart = (baseFrame, i, offsetFrames = 3) =>
  baseFrame + i * offsetFrames;
