"""
Extract 30fps 5-state phoneme-aware anime lip-sync & head-bob energy table from voiceover audio.
  - mouthState (0..4):
      0 = closed smile (silence / pause)
      1 = slight parted mouth (soft syllables / consonants)
      2 = medium open mouth (conversational vowels a/e/i)
      3 = wide open mouth (emphatic peak syllables)
      4 = round 'o/u' mouth (low spectral-centroid rounded vowels)
  - headEnergy (0..1): smoothed speech energy driving subtle head-bob & equalizer bars

Usage:
  python extract_lipsync.py --voice "./public/audio/voice/voice.mp3" --out "./src/data/mouthEnvelope.ts" --fps 30
"""

import argparse
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile


def extract_envelope(voice_path: Path, out_ts: Path, fps: int = 30):
    with tempfile.TemporaryDirectory() as td:
        tmp_wav = Path(td) / "voice_mono.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(voice_path), "-ac", "1", "-ar", "16000", str(tmp_wav)],
            check=True,
        )
        sr, samples = wavfile.read(str(tmp_wav))

    x = samples.astype(np.float32) / 32768.0
    hop = int(sr / fps)
    n_frames = int(np.ceil(len(x) / hop))

    rms_list, cent_list = [], []
    freqs = np.fft.rfftfreq(hop, d=1.0 / sr)

    for i in range(n_frames):
        seg = x[i * hop : (i + 1) * hop]
        if len(seg) < 16:
            rms_list.append(0.0)
            cent_list.append(2000.0)
            continue
        rms = float(np.sqrt(np.mean(seg * seg) + 1e-12))
        rms_list.append(rms)
        win = seg * np.hanning(len(seg))
        spec = np.abs(np.fft.rfft(win, n=hop)) + 1e-9
        cent_list.append(float(np.sum(freqs * spec) / np.sum(spec)))

    rms_arr = np.array(rms_list, dtype=np.float32)
    cent_arr = np.array(cent_list, dtype=np.float32)

    p95 = float(np.percentile(rms_arr[rms_arr > 0.005], 95)) if np.any(rms_arr > 0.005) else 0.1
    norm_rms = np.clip(rms_arr / max(p95, 1e-4), 0.0, 1.35)

    smooth_rms = np.convolve(norm_rms, [0.22, 0.56, 0.22], mode="same")
    smooth_cent = np.convolve(cent_arr, [0.25, 0.50, 0.25], mode="same")

    voiced_cents = smooth_cent[smooth_rms >= 0.35]
    o_thresh = float(np.percentile(voiced_cents, 22)) if len(voiced_cents) > 10 else 900.0

    mouth_states = []
    for i in range(n_frames):
        v = float(smooth_rms[i])
        c = float(smooth_cent[i])
        if v < 0.12:
            st = 0
        elif v < 0.42:
            st = 1
        elif v < 0.84:
            st = 4 if c < o_thresh else 2
        else:
            st = 3
        mouth_states.append(st)

    for _ in range(2):
        cleaned = mouth_states[:]
        for i in range(1, n_frames - 1):
            if mouth_states[i - 1] == mouth_states[i + 1] and mouth_states[i] != mouth_states[i - 1]:
                cleaned[i] = mouth_states[i - 1]
            elif mouth_states[i] == 0 and mouth_states[i - 1] > 0 and mouth_states[i + 1] > 0:
                cleaned[i] = 1
        mouth_states = cleaned

    mouth_str = "".join(str(s) for s in mouth_states)
    head_smooth = np.convolve(np.clip(norm_rms, 0, 1), np.ones(9) / 9.0, mode="same")
    head_str = "".join(str(min(9, int(round(v * 9)))) for v in head_smooth)

    out_ts.parent.mkdir(parents=True, exist_ok=True)
    out_ts.write_text(
        f"// Auto-extracted {fps}fps 5-state anime lip-sync & head-bob envelope ({n_frames} frames)\n"
        f"// 0=closed, 1=slight, 2=medium, 3=wide, 4=round_o\n"
        f"export const MOUTH_ENVELOPE = '{mouth_str}';\n"
        f"export const HEAD_ENERGY = '{head_str}';\n\n"
        f"export type MouthState = 0 | 1 | 2 | 3 | 4;\n\n"
        f"export function getMouthState(globalFrame: number): MouthState {{\n"
        f"  const idx = Math.max(0, Math.min(MOUTH_ENVELOPE.length - 1, Math.floor(globalFrame)));\n"
        f"  return Number(MOUTH_ENVELOPE[idx]) as MouthState;\n"
        f"}}\n\n"
        f"export function getHeadEnergy(globalFrame: number): number {{\n"
        f"  const idx = Math.max(0, Math.min(HEAD_ENERGY.length - 1, Math.floor(globalFrame)));\n"
        f"  return Number(HEAD_ENERGY[idx]) / 9;\n"
        f"}}\n",
        encoding="utf-8",
    )
    counts = {k: mouth_states.count(k) for k in range(5)}
    print(f"[OK] Extracted {n_frames} frames (o_thresh={o_thresh:.0f}Hz) -> {out_ts} | distribution={counts}")


def main():
    p = argparse.ArgumentParser(description="Extract 30fps 5-state anime lip-sync envelope")
    p.add_argument("--voice", required=True, help="Voiceover MP3/WAV path")
    p.add_argument("--out", required=True, help="Output TypeScript file (mouthEnvelope.ts)")
    p.add_argument("--fps", type=int, default=30)
    args = p.parse_args()
    extract_envelope(Path(args.voice), Path(args.out), fps=args.fps)


if __name__ == "__main__":
    main()
