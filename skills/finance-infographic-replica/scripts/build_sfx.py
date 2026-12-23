"""
Procedural DSP generator for 4 crisp editorial finance SFX WAV files (zero external downloads):
  - glitch_hit.wav    : RGB glitch cut from newspaper collage into dark infographic canvas
  - paper_tear.wav    : Crisp fibrous paper rip
  - marker_stroke.wav : Felt-tip highlighter stroke across paper
  - cash_rustle.wav   : Rapid crisp banknote count/fanning snaps

Usage:
  python build_sfx.py --out-dir "./remotion-app/public/audio/sfx"
"""

import argparse
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SR = 44100


def bandpass(sig, low, high, order=4):
    nyq = SR * 0.5
    b, a = butter(order, [max(low / nyq, 1e-4), min(high / nyq, 0.999)], btype="band")
    return lfilter(b, a, sig)


def save_wav(path: Path, sig: np.ndarray, peak_db: float = -3.0):
    sig = np.asarray(sig, dtype=np.float64)
    mx = np.max(np.abs(sig)) + 1e-12
    target = 10 ** (peak_db / 20.0)
    sig = sig / mx * target
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(str(path), SR, pcm)
    print(f"[SFX] wrote {path.name} ({len(pcm)/SR:.2f}s)")


def build_all(out_dir: Path):
    # 1. glitch_hit.wav
    rng = np.random.default_rng(42)
    dur = 0.36
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    carrier = np.sin(2 * np.pi * (90 + 180 * np.exp(-t * 14)) * t)
    noise = rng.uniform(-1, 1, n)
    stutter = np.zeros(n)
    idx = 0
    while idx < n:
        chunk = int(rng.integers(120, 650))
        stutter[idx : idx + chunk] = noise[idx] * rng.choice([0.0, 0.7, 1.0])
        idx += chunk
    high_buzz = bandpass(stutter, 1200, 7500, order=3)
    gate = (np.sin(2 * np.pi * 42 * t) > -0.2).astype(float)
    env = np.exp(-t * 8.5) * np.minimum(1.0, t / 0.004)
    save_wav(out_dir / "glitch_hit.wav", (0.55 * carrier * np.exp(-t * 10) + 0.65 * high_buzz * gate) * env)

    # 2. paper_tear.wav
    rng = np.random.default_rng(7)
    dur = 0.42
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = rng.normal(0, 1, n)
    impulses = (rng.uniform(0, 1, n) > 0.992).astype(float) * rng.uniform(0.6, 1.8, n)
    raw = noise * 0.45 + impulses * 2.2
    mid = bandpass(raw, 1400, 6200, order=3)
    crisp = bandpass(raw, 5500, 13000, order=2)
    rip_mod = 0.75 + 0.25 * np.sin(2 * np.pi * 24 * t)
    env = np.minimum(1.0, t / 0.012) * np.exp(-((t - 0.14) / 0.14) ** 2) * rip_mod
    env = np.where(t > 0.34, env * np.exp(-(t - 0.34) * 35), env)
    save_wav(out_dir / "paper_tear.wav", (0.75 * mid + 0.5 * crisp) * env)

    # 3. marker_stroke.wav
    rng = np.random.default_rng(19)
    dur = 0.32
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    fric = bandpass(rng.normal(0, 1, n), 1800, 5200, order=4)
    squeak = np.sin(2 * np.pi * (2600 + 350 * np.sin(2 * np.pi * 6 * t)) * t) * 0.08
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.7
    save_wav(out_dir / "marker_stroke.wav", (fric + squeak) * env)

    # 4. cash_rustle.wav
    rng = np.random.default_rng(108)
    dur = 0.55
    n = int(SR * dur)
    sig = np.zeros(n)
    for i, start in enumerate([0.0, 0.08, 0.16, 0.25, 0.34]):
        s_idx = int(start * SR)
        length = min(int(0.14 * SR), n - s_idx)
        tt = np.linspace(0, length / SR, length, endpoint=False)
        burst = bandpass(rng.normal(0, 1, length), 2400, 9500, order=3)
        snap_env = np.minimum(1.0, tt / 0.005) * np.exp(-tt * 28)
        sig[s_idx : s_idx + length] += burst * snap_env * (0.8 + 0.1 * (i % 2))
    save_wav(out_dir / "cash_rustle.wav", sig)


def main():
    p = argparse.ArgumentParser(description="Build 4 procedural editorial finance SFX WAVs")
    p.add_argument("--out-dir", required=True)
    args = p.parse_args()
    build_all(Path(args.out_dir))


if __name__ == "__main__":
    main()
