import React from 'react';
import {
  AbsoluteFill,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { HOST_POSES, HostPoseKey, MOUTH_SPRITES } from '../data/hostPoses';
import { getHeadEnergy, getMouthState } from '../data/mouthEnvelope';
import { COLORS, FONTS } from '../styles/theme';
import { squashBounce } from './MotionPrimitives';

export interface PoseBeat {
  /** Local fraction (0..1) of the host scene when this pose takes over */
  atFrac: number;
  pose: HostPoseKey;
}

interface AnimeHostActorProps {
  globalFrame: number;
  pose: HostPoseKey;
  sinceSwitch: number;
  size: number;
}

/**
 * 2D Anime Performance Rig (Native Sprite Lip-Sync + Hair-Safe Blink + Disney Secondary Action):
 * - State 0 renders untouched original hand-drawn smile sprite
 * - States 1..4 swap to pixel-clean nomouth base + native hand-drawn anime mouth sprites
 * - Hair-protected closed-eye overlay triggers periodic 4-frame blinks every ~3.4s
 * - Volume-preserving squashBounce on pose switch + continuous breathing & audio-reactive nod
 */
const AnimeHostActor: React.FC<AnimeHostActorProps> = ({
  globalFrame,
  pose,
  sinceSwitch,
  size,
}) => {
  const { fps } = useVideoConfig();
  const cfg = HOST_POSES[pose];
  const mouthState = getMouthState(globalFrame);
  const energy = getHeadEnergy(globalFrame);

  const { scaleX, scaleY, offsetY: bounceY } = squashBounce(sinceSwitch, fps, 0.035);
  const breathY = Math.sin(globalFrame * 0.075) * 4.5;
  const speakBobY = energy * Math.sin(globalFrame * 0.42) * 5.2;
  const speakTilt = Math.sin(globalFrame * 0.055) * 0.9 + energy * Math.sin(globalFrame * 0.24) * 1.1;

  const blinkCycle = (globalFrame + 22) % 103;
  const isBlinking = blinkCycle >= 99;

  const mouthWPct = ((280 * cfg.mouthScale) / 1024) * 100;
  const mouthHPct = ((200 * cfg.mouthScale) / 1024) * 100;
  const mouthLeftPct = (cfg.mouth[0] + (mouthState === 4 ? -0.004 : 0)) * 100;
  const mouthTopPct = (cfg.mouth[1] + (mouthState === 4 ? -0.002 : -0.005)) * 100;

  return (
    <div
      style={{
        position: 'relative',
        width: size,
        height: size,
        transformOrigin: '50% 92%',
        transform: `translate3d(0, ${breathY + speakBobY + bounceY}px, 0) scale(${scaleX}, ${scaleY}) rotate(${speakTilt}deg)`,
        filter: 'drop-shadow(0 18px 28px rgba(0, 0, 0, 0.55))',
      }}
    >
      <Img
        src={staticFile(mouthState === 0 ? cfg.src : cfg.nomouthSrc)}
        style={{ width: '100%', height: '100%', objectFit: 'contain', display: 'block' }}
      />

      {mouthState !== 0 && (
        <Img
          src={staticFile(MOUTH_SPRITES[mouthState])}
          style={{
            position: 'absolute',
            left: `${mouthLeftPct}%`,
            top: `${mouthTopPct}%`,
            width: `${mouthWPct}%`,
            height: `${mouthHPct}%`,
            transformOrigin: '50% 32%',
            transform: `translate(-50%, -32%) rotate(${cfg.mouthRotDeg}deg)`,
            pointerEvents: 'none',
            display: 'block',
          }}
        />
      )}

      {isBlinking && (
        <Img
          src={staticFile(cfg.blinkOverlaySrc)}
          style={{
            position: 'absolute',
            inset: 0,
            width: '100%',
            height: '100%',
            objectFit: 'contain',
            pointerEvents: 'none',
            display: 'block',
          }}
        />
      )}
    </div>
  );
};

interface FullHostViewProps {
  globalStartFrame: number;
  poses?: PoseBeat[];
  enName?: string;
  cnName?: string;
  studyBgSrc?: string;
  zoomFrom?: number;
  zoomTo?: number;
}

export const FullHostView: React.FC<FullHostViewProps> = ({
  globalStartFrame,
  poses = [{ atFrac: 0, pose: 'pose_explain' }],
  enName = 'HOST',
  cnName = '主讲人',
  studyBgSrc = 'assets/host/anime_study_bg.jpg',
  zoomFrom = 1.0,
  zoomTo = 1.045,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const globalFrame = globalStartFrame + frame;
  const frac = frame / Math.max(1, durationInFrames);

  let activePose: HostPoseKey = poses[0].pose;
  let switchLocalFrame = 0;
  for (const beat of poses) {
    if (frac >= beat.atFrac) {
      activePose = beat.pose;
      switchLocalFrame = Math.round(beat.atFrac * durationInFrames);
    }
  }
  const sinceSwitch = Math.max(0, frame - switchLocalFrame);

  const bgScale = interpolate(frame, [0, Math.max(1, durationInFrames)], [zoomFrom, zoomTo], {
    extrapolateRight: 'clamp',
  });
  const energy = getHeadEnergy(globalFrame);

  const barCount = 22;
  const bars = Array.from({ length: barCount }, (_, i) => {
    const centerBias = 1 - (Math.abs(i - barCount / 2) / (barCount / 2)) * 0.45;
    const wave =
      0.18 +
      (0.28 + energy * 0.55) *
        centerBias *
        (0.55 + 0.45 * Math.sin(globalFrame * 0.34 + i * 0.72) * Math.cos(globalFrame * 0.19 + i * 1.1));
    return Math.max(12, Math.min(100, wave * 100));
  });

  return (
    <AbsoluteFill style={{ backgroundColor: '#16100E', overflow: 'hidden' }}>
      <Img
        src={staticFile(studyBgSrc)}
        style={{
          position: 'absolute',
          inset: 0,
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `scale(${bgScale * 1.03})`,
          transformOrigin: '50% 42%',
          filter: 'brightness(0.82) contrast(1.06) blur(3.5px)',
        }}
      />

      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(620px circle at 24% 26%, rgba(255, 196, 118, 0.18) 0%, transparent 65%), radial-gradient(ellipse 85% 75% at 50% 40%, transparent 45%, rgba(0,0,0,0.52) 100%)',
        }}
      />

      <div
        style={{
          position: 'absolute',
          left: '50%',
          bottom: 345,
          transform: `translateX(-50%) scale(${interpolate(frame, [0, Math.max(1, durationInFrames)], [1.0, 1.03], { extrapolateRight: 'clamp' })})`,
          transformOrigin: '50% 100%',
          WebkitMaskImage: 'linear-gradient(to bottom, black 86%, transparent 99%)',
          maskImage: 'linear-gradient(to bottom, black 86%, transparent 99%)',
        }}
      >
        <AnimeHostActor
          globalFrame={globalFrame}
          pose={activePose}
          sinceSwitch={sinceSwitch}
          size={1160}
        />
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: 410,
          background:
            'linear-gradient(180deg, rgba(6, 18, 36, 0.88) 0%, rgba(4, 12, 26, 0.97) 100%)',
          borderTop: '3px solid rgba(110, 195, 255, 0.72)',
          boxShadow: '0 -12px 38px rgba(45, 145, 255, 0.28)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          overflow: 'hidden',
          zIndex: 40,
        }}
      >
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundImage:
              'repeating-linear-gradient(90deg, rgba(255,255,255,0.035) 0px, rgba(255,255,255,0.035) 2px, transparent 2px, transparent 10px)',
          }}
        />
        <div
          style={{
            position: 'absolute',
            left: 36,
            right: 36,
            bottom: 72,
            height: 150,
            display: 'flex',
            alignItems: 'flex-end',
            justifyContent: 'space-between',
            opacity: 0.26,
          }}
        >
          {bars.map((h, idx) => (
            <div
              key={idx}
              style={{
                width: 28,
                height: `${h}%`,
                background: 'linear-gradient(180deg, #8AD8FF 0%, #1F5B9E 100%)',
                borderRadius: '3px 3px 0 0',
              }}
            />
          ))}
        </div>
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: 138,
            height: 118,
            background: 'rgba(130, 185, 235, 0.14)',
          }}
        />
        <div
          style={{
            position: 'absolute',
            fontFamily: FONTS.serif,
            fontWeight: 900,
            fontSize: 168,
            letterSpacing: '0.14em',
            color: 'rgba(69, 184, 255, 0.24)',
            userSelect: 'none',
            transform: 'translateY(-14px)',
          }}
        >
          {enName}
        </div>
        <div
          style={{
            position: 'relative',
            fontFamily: FONTS.serif,
            fontWeight: 900,
            fontSize: 66,
            letterSpacing: '0.16em',
            color: COLORS.hostBlueAccent,
            textShadow: '0 4px 20px rgba(30, 140, 255, 0.65), 0 2px 6px rgba(0,0,0,0.9)',
            transform: 'translateY(-12px)',
          }}
        >
          {cnName}
        </div>
      </div>
    </AbsoluteFill>
  );
};

interface CircleHostPiPProps {
  globalStartFrame?: number;
  pose?: HostPoseKey;
  studyBgSrc?: string;
  startFrame?: number;
  size?: number;
}

export const CircleHostPiP: React.FC<CircleHostPiPProps> = ({
  globalStartFrame = 0,
  pose = 'pose_chin',
  studyBgSrc = 'assets/host/anime_study_bg.jpg',
  startFrame = 0,
  size = 290,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const globalFrame = globalStartFrame + frame;
  const local = Math.max(0, frame - startFrame);
  const spr = spring({ frame: local, fps, config: { damping: 14, stiffness: 170 } });

  return (
    <div
      style={{
        position: 'absolute',
        top: 94,
        right: 66,
        width: size,
        height: size,
        borderRadius: '50%',
        overflow: 'hidden',
        border: '4px solid rgba(255, 225, 210, 0.34)',
        boxShadow: '0 14px 36px rgba(0, 0, 0, 0.78), 0 0 28px rgba(190, 24, 30, 0.30)',
        transform: `scale(${spr})`,
        opacity: interpolate(local, [0, 6], [0, 1], { extrapolateRight: 'clamp' }),
        zIndex: 60,
        backgroundColor: '#1d1411',
      }}
    >
      <Img
        src={staticFile(studyBgSrc)}
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', filter: 'brightness(0.82)' }}
      />
      <div style={{ position: 'absolute', left: '50%', top: -28, transform: 'translateX(-50%)' }}>
        <AnimeHostActor globalFrame={globalFrame} pose={pose} sinceSwitch={20} size={430} />
      </div>
    </div>
  );
};
