import React from 'react';
import { AbsoluteFill, Easing, interpolate, spring } from 'remotion';

/**
 * Disney 12 Principles of Animation -> Remotion Motion Primitives
 * Eliminates stiff "PPT click-to-appear" motion across all infographic & anime host scenes.
 */

/** Principle 5: Slow In & Slow Out (never use raw linear interpolation for camera or props!) */
export const EASE = {
  /** Fast launch, buttery long deceleration (AE Easy-Ease Out / Expo Out) */
  outExpo: Easing.bezier(0.16, 1, 0.3, 1),
  /** Crisp whip-pan S-curve (AE Graph Editor speed spike in middle) */
  inOutExpo: Easing.bezier(0.76, 0, 0.24, 1),
  /** Smooth virtual camera pan/zoom follow curve */
  camera: Easing.bezier(0.38, 0, 0.22, 1),
  /** Subtle overshoot settle for cards, stamps, and tags */
  outBack: Easing.bezier(0.22, 1.18, 0.36, 1),
};

/** Principle 8: Timing & Solid Weight (physics presets by visual weight) */
export const SPRING_PRESETS = {
  /** Light red tags, callout badges */
  snappyTag: { damping: 13, stiffness: 230, mass: 0.55 },
  /** Standard paper cards & 3D cutout props */
  card: { damping: 14, stiffness: 185, mass: 0.72 },
  /** Heavy editorial headlines & official announcements */
  heavyTitle: { damping: 18, stiffness: 145, mass: 0.95 },
  /** Virtual anime host pose switch settle */
  hostSwitch: { damping: 12, stiffness: 260, mass: 0.55 },
} as const;

/** Principle 1: Squash & Stretch (volume-preserving scaleX * scaleY ≈ 1) */
export function squashBounce(localFrame: number, fps: number, amp = 0.045) {
  const spr = spring({
    frame: Math.max(0, Math.min(localFrame, 24)),
    fps,
    config: SPRING_PRESETS.hostSwitch,
  });
  const deform = (1 - spr) * amp;
  return {
    scaleX: 1 + deform,
    scaleY: 1 / (1 + deform),
    offsetY: (1 - spr) * 14,
  };
}

/** Principle 2: Anticipation (3-frame wind-up crouch before snappy overshoot pop) */
export function anticipatePop(localFrame: number, duration = 16): number {
  if (localFrame <= 0) return 0;
  if (localFrame < 3) {
    return interpolate(localFrame, [0, 3], [0.84, 0.78], { extrapolateRight: 'clamp' });
  }
  if (localFrame < Math.round(duration * 0.7)) {
    return interpolate(localFrame, [3, Math.round(duration * 0.7)], [0.78, 1.05], {
      extrapolateRight: 'clamp',
      easing: EASE.outExpo,
    });
  }
  return interpolate(localFrame, [Math.round(duration * 0.7), duration], [1.05, 1.0], {
    extrapolateRight: 'clamp',
    easing: EASE.camera,
  });
}

/** Principle 4: Follow Through & Overlapping Action (never pop siblings on the exact same frame) */
export function staggerFrame(baseFrame: number, index: number, stepFrames = 4): number {
  return baseFrame + index * stepFrames;
}

/** Principle 6: Arcs (quadratic Bezier motion path + automatic tangent tilt angle) */
export function arcPoint(
  tRaw: number,
  p0: { x: number; y: number },
  ctrl: { x: number; y: number },
  p1: { x: number; y: number }
) {
  const t = Math.max(0, Math.min(1, tRaw));
  const mt = 1 - t;
  const x = mt * mt * p0.x + 2 * mt * t * ctrl.x + t * t * p1.x;
  const y = mt * mt * p0.y + 2 * mt * t * ctrl.y + t * t * p1.y;
  const dx = 2 * mt * (ctrl.x - p0.x) + 2 * t * (p1.x - ctrl.x);
  const dy = 2 * mt * (ctrl.y - p0.y) + 2 * t * (p1.y - ctrl.y);
  const angleDeg = (Math.atan2(dy, dx) * 180) / Math.PI;
  return { x, y, angleDeg };
}

export interface CameraKeyframe {
  /** Virtual frame (0..baseFrames) */
  f: number;
  /** World point X that appears at screen center (default 540) */
  x: number;
  /** World point Y that appears at screen center (default 960) */
  y: number;
  /** Zoom scale (1.0 = full frame, 1.5 = close-up) */
  scale: number;
  /** Optional subtle camera roll in degrees */
  rotate?: number;
}

/** Evaluates piecewise-eased virtual camera state from keyframes */
export function evalCamera(frame: number, kfs: CameraKeyframe[]) {
  if (frame <= kfs[0].f) {
    return { x: kfs[0].x, y: kfs[0].y, scale: kfs[0].scale, rotate: kfs[0].rotate ?? 0, speed: 0 };
  }
  const last = kfs[kfs.length - 1];
  if (frame >= last.f) {
    return { x: last.x, y: last.y, scale: last.scale, rotate: last.rotate ?? 0, speed: 0 };
  }
  for (let i = 0; i < kfs.length - 1; i++) {
    const a = kfs[i];
    const b = kfs[i + 1];
    if (frame >= a.f && frame <= b.f) {
      const span = Math.max(1, b.f - a.f);
      const t = (frame - a.f) / span;
      const e = EASE.camera(t);
      const velBell = Math.sin(Math.PI * t);
      const dist = Math.hypot(b.x - a.x, b.y - a.y) + Math.abs(b.scale - a.scale) * 320;
      const speed = (dist / span) * velBell;
      return {
        x: a.x + (b.x - a.x) * e,
        y: a.y + (b.y - a.y) * e,
        scale: a.scale + (b.scale - a.scale) * e,
        rotate: (a.rotate ?? 0) + ((b.rotate ?? 0) - (a.rotate ?? 0)) * e,
        speed,
      };
    }
  }
  return { x: 540, y: 960, scale: 1, rotate: 0, speed: 0 };
}

/** Helper to ease a numeric value between two virtual frames with smooth AE curve */
export function easeVal(
  frame: number,
  f0: number,
  f1: number,
  v0: number,
  v1: number,
  easing = EASE.outExpo
): number {
  return interpolate(frame, [f0, f1], [v0, v1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing,
  });
}

/** Transient motion blur amount (px) peaking in the middle of a fast whip transition */
export function whipBlur(frame: number, f0: number, f1: number, maxPx = 10): number {
  if (frame <= f0 || frame >= f1) return 0;
  const t = (frame - f0) / Math.max(1, f1 - f0);
  return Math.sin(Math.PI * t) * maxPx;
}

interface CameraWorldProps {
  frame: number;
  keyframes: CameraKeyframe[];
  children: React.ReactNode;
}

/** Wraps an entire scene in a 1080x1920 virtual camera viewport (Principle 3 Staging + continuous flow) */
export const CameraWorld: React.FC<CameraWorldProps> = ({ frame, keyframes, children }) => {
  const cam = evalCamera(frame, keyframes);
  const tx = 540 - cam.x * cam.scale;
  const ty = 960 - cam.y * cam.scale;
  const blurPx = cam.speed > 18 ? Math.min(4.5, (cam.speed - 18) * 0.14) : 0;

  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          transformOrigin: '0 0',
          transform: `translate3d(${tx}px, ${ty}px, 0) scale(${cam.scale}) rotate(${cam.rotate}deg)`,
          filter: blurPx > 0.3 ? `blur(${blurPx.toFixed(2)}px)` : undefined,
          willChange: 'transform',
        }}
      >
        {children}
      </div>
    </AbsoluteFill>
  );
};
