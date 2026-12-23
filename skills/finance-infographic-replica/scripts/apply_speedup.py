"""
Idempotently speed up voiceover audio (preserving natural pitch via ffmpeg atempo),
proportionally scale timeline.ts & subtitles.ts (leaving BGM and SFX at original natural tempo/pitch),
and re-extract 30fps 5-state anime lip-sync envelope locked to the faster speech.

Usage:
  python apply_speedup.py \
    --voice "./remotion-app/public/audio/voice/voice.mp3" \
    --timeline "./remotion-app/src/data/timeline.ts" \
    --subtitles "./remotion-app/src/data/subtitles.ts" \
    --mouth-out "./remotion-app/src/data/mouthEnvelope.ts" \
    --speed 1.20
"""

import argparse
import re
import shutil
import subprocess
from pathlib import Path

from extract_lipsync import extract_envelope


def ensure_backup(src: Path, backup_dir: Path) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    dst = backup_dir / src.name
    if not dst.exists():
        shutil.copy2(src, dst)
    return dst


def scale_numbers_in_ts(text: str, keys: list[str], factor: float) -> str:
    pattern = r"\b(" + "|".join(keys) + r")(\s*[:=]\s*)(\d+(?:\.\d+)?)\b"
    return re.sub(pattern, lambda m: f"{m.group(1)}{m.group(2)}{round(float(m.group(3)) / factor, 3)}", text)


def main():
    p = argparse.ArgumentParser(description="Pitch-preserved voiceover speedup + timeline/lipsync re-sync")
    p.add_argument("--voice", required=True)
    p.add_argument("--timeline", required=True)
    p.add_argument("--subtitles", required=True)
    p.add_argument("--mouth-out", required=True)
    p.add_argument("--speed", type=float, default=1.20)
    p.add_argument("--backup-dir", default="./_backup_1x")
    p.add_argument("--fps", type=int, default=30)
    args = p.parse_args()

    voice = Path(args.voice).resolve()
    timeline = Path(args.timeline).resolve()
    subtitles = Path(args.subtitles).resolve()
    mouth_out = Path(args.mouth_out).resolve()
    backup_dir = Path(args.backup_dir).resolve()

    v_orig = ensure_backup(voice, backup_dir)
    t_orig = ensure_backup(timeline, backup_dir)
    s_orig = ensure_backup(subtitles, backup_dir)

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(v_orig),
            "-filter:a", f"atempo={args.speed}",
            "-ar", "44100", "-ac", "2", "-b:a", "192k",
            str(voice),
        ],
        check=True,
    )
    dur_new = float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(voice)]
        ).decode().strip()
    )
    print(f"[OK] Voiceover sped up {args.speed}x -> {dur_new:.3f}s")

    t_new = scale_numbers_in_ts(
        t_orig.read_text(encoding="utf-8"),
        ["TOTAL_DURATION_SEC", "INTRO_BGM_END_SEC", "startSec", "endSec", "durationSec", "atSec"],
        args.speed,
    )
    timeline.write_text(t_new, encoding="utf-8")

    s_new = scale_numbers_in_ts(s_orig.read_text(encoding="utf-8"), ["startSec", "endSec"], args.speed)
    subtitles.write_text(s_new, encoding="utf-8")
    print(f"[OK] Scaled {timeline.name} & {subtitles.name} by 1/{args.speed}")

    extract_envelope(voice, mouth_out, fps=args.fps)


if __name__ == "__main__":
    main()
