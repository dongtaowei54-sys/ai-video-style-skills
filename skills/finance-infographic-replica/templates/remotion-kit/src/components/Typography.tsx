import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS } from '../styles/theme';
import { SPRING_PRESETS } from './MotionPrimitives';

interface GradientSerifTitleProps {
  text: string;
  fontSize?: number;
  startFrame?: number;
  variant?: 'red-white' | 'gold' | 'white';
  style?: React.CSSProperties;
}

export const GradientSerifTitle: React.FC<GradientSerifTitleProps> = ({
  text,
  fontSize = 86,
  startFrame = 0,
  variant = 'red-white',
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - startFrame);
  const spr = spring({ frame: local, fps, config: SPRING_PRESETS.heavyTitle });
  const opacity = interpolate(local, [0, 6], [0, 1], { extrapolateRight: 'clamp' });

  const gradients: Record<string, string> = {
    'red-white': 'linear-gradient(92deg, #E23232 0%, #F28B7E 45%, #FFF8F0 92%)',
    gold: 'linear-gradient(180deg, #FFE8A3 0%, #E6A93B 55%, #B87314 100%)',
    white: 'linear-gradient(180deg, #FFFFFF 0%, #E7DFD3 100%)',
  };

  return (
    <div
      style={{
        fontFamily: FONTS.serif,
        fontWeight: 900,
        fontSize,
        lineHeight: 1.15,
        letterSpacing: '0.03em',
        background: gradients[variant],
        WebkitBackgroundClip: 'text',
        WebkitTextFillColor: 'transparent',
        filter:
          variant === 'gold'
            ? 'drop-shadow(0 8px 26px rgba(232,184,88,0.42)) drop-shadow(0 4px 10px rgba(0,0,0,0.85))'
            : 'drop-shadow(0 6px 20px rgba(200,30,36,0.35)) drop-shadow(0 3px 8px rgba(0,0,0,0.8))',
        transform: `translateY(${(1 - spr) * 28}px) scale(${0.92 + spr * 0.08})`,
        opacity,
        textAlign: 'center',
        ...style,
      }}
    >
      {text}
    </div>
  );
};

interface PaperTagProps {
  text: string;
  variant?: 'paper' | 'red' | 'dark';
  fontSize?: number;
  startFrame?: number;
  padding?: string;
  style?: React.CSSProperties;
}

export const PaperTag: React.FC<PaperTagProps> = ({
  text,
  variant = 'paper',
  fontSize = 44,
  startFrame = 0,
  padding = '10px 28px',
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = Math.max(0, frame - startFrame);
  const spr = spring({ frame: local, fps, config: SPRING_PRESETS.snappyTag });
  const opacity = interpolate(local, [0, 5], [0, 1], { extrapolateRight: 'clamp' });

  const bg =
    variant === 'red'
      ? `linear-gradient(135deg, ${COLORS.crimsonBright} 0%, ${COLORS.crimson} 100%)`
      : variant === 'dark'
        ? '#1A181B'
        : COLORS.paperWarm;

  const color = variant === 'paper' ? COLORS.inkBlack : '#FFFFFF';

  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: bg,
        color,
        fontFamily: FONTS.serif,
        fontWeight: 900,
        fontSize,
        padding,
        letterSpacing: '0.04em',
        boxShadow:
          variant === 'red'
            ? '0 10px 26px rgba(180, 20, 28, 0.45), 0 4px 10px rgba(0,0,0,0.6)'
            : '0 10px 24px rgba(0, 0, 0, 0.55)',
        border: variant === 'dark' ? '1px solid rgba(255,255,255,0.16)' : 'none',
        transform: `scale(${0.82 + spr * 0.18}) translateY(${(1 - spr) * 16}px)`,
        opacity,
        whiteSpace: 'nowrap',
        ...style,
      }}
    >
      {text}
    </div>
  );
};

export interface SubtitleCue {
  startSec: number;
  endSec: number;
  text: string;
}

export const SubtitleBar: React.FC<{ cues: SubtitleCue[] }> = ({ cues }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const active = cues.find((c) => t >= c.startSec && t < c.endSec);
  if (!active) return null;

  return (
    <div
      style={{
        position: 'absolute',
        left: 48,
        right: 48,
        top: 1380,
        display: 'flex',
        justifyContent: 'center',
        pointerEvents: 'none',
        zIndex: 80,
      }}
    >
      <div
        style={{
          fontFamily: FONTS.sans,
          fontWeight: 900,
          fontSize: 64,
          color: '#FFFFFF',
          textAlign: 'center',
          lineHeight: 1.25,
          letterSpacing: '0.03em',
          WebkitTextStroke: '12px #000000',
          paintOrder: 'stroke fill',
          textShadow: '0 6px 14px rgba(0, 0, 0, 0.85)',
        }}
      >
        {active.text}
      </div>
    </div>
  );
};
