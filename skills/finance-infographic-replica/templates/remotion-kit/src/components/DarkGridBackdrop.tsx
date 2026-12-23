import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { COLORS } from '../styles/theme';

interface DarkGridBackdropProps {
  glowX?: number;
  glowY?: number;
  glowSize?: number;
  glowOpacity?: number;
  drift?: boolean;
}

export const DarkGridBackdrop: React.FC<DarkGridBackdropProps> = ({
  glowX = 50,
  glowY = 44,
  glowSize = 780,
  glowOpacity = 0.56,
  drift = true,
}) => {
  const frame = useCurrentFrame();
  const dx = drift ? Math.sin(frame * 0.025) * 4 : 0;
  const dy = drift ? Math.cos(frame * 0.02) * 3 : 0;
  const pulse = drift ? 1 + Math.sin(frame * 0.04) * 0.06 : 1;

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bgDark, overflow: 'hidden' }}>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: `radial-gradient(${glowSize * pulse}px circle at ${glowX + dx}% ${glowY + dy}%, rgba(168, 16, 24, ${glowOpacity}) 0%, rgba(92, 8, 14, ${glowOpacity * 0.5}) 42%, rgba(10, 9, 11, 0) 78%)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background: `radial-gradient(520px circle at ${100 - glowX * 0.7}% ${Math.min(82, glowY + 26)}%, rgba(120, 12, 18, ${glowOpacity * 0.28}) 0%, transparent 72%)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `
            linear-gradient(to right, ${COLORS.gridLine} 1px, transparent 1px),
            linear-gradient(to bottom, ${COLORS.gridLine} 1px, transparent 1px)
          `,
          backgroundSize: '90px 90px',
          maskImage:
            'radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,0.95) 20%, rgba(0,0,0,0.18) 100%)',
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          backgroundImage: `
            linear-gradient(to right, ${COLORS.gridLineRed} 1px, transparent 1px),
            linear-gradient(to bottom, ${COLORS.gridLineRed} 1px, transparent 1px)
          `,
          backgroundSize: '270px 270px',
        }}
      />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(ellipse 75% 75% at 50% 45%, transparent 45%, rgba(0, 0, 0, 0.72) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
