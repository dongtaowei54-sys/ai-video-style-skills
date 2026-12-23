import React from 'react';
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS } from '../styles/theme';
import { SPRING_PRESETS } from './MotionPrimitives';

interface PropCutoutProps {
  src: string;
  width: number;
  startFrame?: number;
  dimmed?: boolean;
  redGlow?: boolean;
  floatAmp?: number;
  style?: React.CSSProperties;
}

export const PropCutout: React.FC<PropCutoutProps> = ({
  src,
  width,
  startFrame = 0,
  dimmed = false,
  redGlow = true,
  floatAmp = 4.5,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - startFrame);
  const spr = spring({ frame: local, fps, config: SPRING_PRESETS.card });
  const baseOpacity = interpolate(local, [0, 6], [0, 1], { extrapolateRight: 'clamp' });
  const floatY = Math.sin(frame * 0.08 + width * 0.01) * floatAmp;

  return (
    <div
      style={{
        width,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        opacity: baseOpacity * (dimmed ? 0.28 : 1),
        transform: `scale(${0.78 + spr * 0.22}) translateY(${(1 - spr) * 28 + floatY}px)`,
        filter: dimmed
          ? 'grayscale(0.45) brightness(0.65)'
          : redGlow
            ? 'drop-shadow(0 14px 24px rgba(0,0,0,0.78)) drop-shadow(0 0 22px rgba(210, 28, 36, 0.36))'
            : 'drop-shadow(0 14px 22px rgba(0,0,0,0.72))',
        ...style,
      }}
    >
      <Img src={staticFile(src)} style={{ width: '100%', height: 'auto', objectFit: 'contain' }} />
    </div>
  );
};

interface DashedPathProps {
  d: string;
  startFrame?: number;
  durationFrames?: number;
  color?: string;
  strokeWidth?: number;
  dashed?: boolean;
  arrowTip?: { x: number; y: number; angleDeg: number };
}

export const AnimatedSvgArrow: React.FC<DashedPathProps> = ({
  d,
  startFrame = 0,
  durationFrames = 14,
  color = '#E56B6F',
  strokeWidth = 3.5,
  dashed = true,
  arrowTip,
}) => {
  const frame = useCurrentFrame();
  const progress = interpolate(frame, [startFrame, startFrame + durationFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  if (progress <= 0.01) return null;

  return (
    <g>
      <path
        d={d}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeDasharray={dashed ? '0.025 0.02' : undefined}
        pathLength={1}
        strokeDashoffset={1 - progress}
        strokeLinecap="round"
        strokeLinejoin="round"
        style={{ filter: 'drop-shadow(0 0 8px rgba(220, 40, 45, 0.55))' }}
      />
      {arrowTip && progress > 0.82 && (
        <polygon
          points="-9,-7 10,0 -9,7"
          fill={color}
          transform={`translate(${arrowTip.x}, ${arrowTip.y}) rotate(${arrowTip.angleDeg})`}
          opacity={interpolate(progress, [0.82, 1], [0, 1], { extrapolateRight: 'clamp' })}
        />
      )}
    </g>
  );
};

interface RedCornerBoxProps {
  width: number;
  height: number;
  startFrame?: number;
  children?: React.ReactNode;
  style?: React.CSSProperties;
}

/** Signature dashed box with 4 solid red square corner anchors */
export const RedCornerBox: React.FC<RedCornerBoxProps> = ({
  width,
  height,
  startFrame = 0,
  children,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - startFrame);
  const spr = spring({ frame: local, fps, config: SPRING_PRESETS.card });
  const dot = 14;

  return (
    <div
      style={{
        position: 'relative',
        width,
        height,
        border: '2px dashed rgba(235, 190, 180, 0.42)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transform: `scale(${0.88 + spr * 0.12})`,
        opacity: interpolate(local, [0, 6], [0, 1], { extrapolateRight: 'clamp' }),
        ...style,
      }}
    >
      {[
        { top: -dot / 2, left: -dot / 2 },
        { top: -dot / 2, right: -dot / 2 },
        { bottom: -dot / 2, left: -dot / 2 },
        { bottom: -dot / 2, right: -dot / 2 },
      ].map((pos, i) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            width: dot,
            height: dot,
            backgroundColor: COLORS.crimsonBright,
            boxShadow: '0 0 10px rgba(230, 50, 50, 0.7)',
            ...pos,
          }}
        />
      ))}
      {children}
    </div>
  );
};

interface PaperCardProps {
  title: string;
  subtitle?: string;
  startFrame?: number;
  width?: number;
  height?: number;
  style?: React.CSSProperties;
  children?: React.ReactNode;
}

export const WovenPaperCard: React.FC<PaperCardProps> = ({
  title,
  subtitle,
  startFrame = 0,
  width = 580,
  height = 195,
  style,
  children,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - startFrame);
  const spr = spring({ frame: local, fps, config: SPRING_PRESETS.card });
  const opacity = interpolate(local, [0, 6], [0, 1], { extrapolateRight: 'clamp' });

  return (
    <div
      style={{
        position: 'relative',
        width,
        height,
        borderRadius: 10,
        backgroundColor: '#F3EFE6',
        backgroundImage: `
          repeating-linear-gradient(0deg, rgba(0,0,0,0.03) 0px, rgba(0,0,0,0.03) 1px, transparent 1px, transparent 6px),
          repeating-linear-gradient(90deg, rgba(0,0,0,0.03) 0px, rgba(0,0,0,0.03) 1px, transparent 1px, transparent 6px)
        `,
        boxShadow: '0 18px 42px rgba(0,0,0,0.68), inset 0 1px 0 rgba(255,255,255,0.9)',
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        transform: `scale(${0.86 + spr * 0.14}) translateY(${(1 - spr) * 32}px)`,
        opacity,
        ...style,
      }}
    >
      <div
        style={{
          fontFamily: FONTS.serif,
          fontWeight: 900,
          fontSize: width > 500 ? 78 : 56,
          color: COLORS.inkBlack,
          letterSpacing: '0.04em',
          lineHeight: 1.08,
        }}
      >
        {title}
      </div>
      {subtitle && (
        <div
          style={{
            fontFamily: FONTS.serif,
            fontWeight: 600,
            fontSize: width > 500 ? 28 : 22,
            color: 'rgba(60, 48, 44, 0.48)',
            letterSpacing: '0.12em',
            marginTop: 4,
          }}
        >
          {subtitle}
        </div>
      )}
      {children}
    </div>
  );
};
