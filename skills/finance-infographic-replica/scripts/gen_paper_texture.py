"""
Procedural generator for 1080x1920 aged warm-ivory newsprint paper texture (zero external image generation).

Usage:
  python gen_paper_texture.py --out "./remotion-app/public/assets/broll/paper_texture.jpg"
"""

import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter


def make_paper_texture(out_path: Path, width: int = 1080, height: int = 1920):
    rng = np.random.default_rng(2027)
    y = np.linspace(0, 1, height)[:, None]
    x = np.linspace(0, 1, width)[None, :]

    base = np.zeros((height, width, 3), dtype=np.float32)
    base[..., 0] = 232.0
    base[..., 1] = 224.0
    base[..., 2] = 207.0

    low = Image.fromarray(rng.normal(128, 38, (height // 24, width // 24)).clip(0, 255).astype(np.uint8)).resize(
        (width, height), Image.BICUBIC
    )
    mid = Image.fromarray(rng.normal(128, 30, (height // 6, width // 6)).clip(0, 255).astype(np.uint8)).resize(
        (width, height), Image.BICUBIC
    )
    fine = rng.normal(0, 5.5, (height, width)).astype(np.float32)

    mottle = (np.asarray(low, dtype=np.float32) - 128.0) * 0.22 + (np.asarray(mid, dtype=np.float32) - 128.0) * 0.14 + fine
    for c, w_c in enumerate([1.0, 0.96, 0.88]):
        base[..., c] += mottle * w_c

    crease1 = np.exp(-((y - 0.52 - 0.04 * x) / 0.004) ** 2)
    crease2 = np.exp(-((x - 0.48 + 0.05 * y) / 0.005) ** 2)
    base -= crease1[..., None] * 14.0 + crease2[..., None] * 10.0

    cols = np.zeros((height, width), dtype=np.float32)
    for cx in [120, 410, 700]:
        for row in range(180, height - 180, 26):
            if rng.random() > 0.18:
                rw = int(rng.integers(180, 250))
                cols[row : row + 8, cx : min(width, cx + rw)] = 1.0
    cols_img = Image.fromarray((cols * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=4.5))
    base -= (np.asarray(cols_img, dtype=np.float32) / 255.0)[..., None] * 12.0

    dist = np.sqrt(((x - 0.5) * 1.1) ** 2 + ((y - 0.5) * 0.95) ** 2)
    vig = np.clip((dist - 0.35) * 1.4, 0.0, 1.0) ** 1.6
    base[..., 0] -= vig * 34.0
    base[..., 1] -= vig * 40.0
    base[..., 2] -= vig * 48.0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), mode="RGB").save(out_path, "JPEG", quality=93)
    print(f"[OK] Generated {out_path} ({width}x{height})")


def main():
    p = argparse.ArgumentParser(description="Generate vintage newsprint background texture")
    p.add_argument("--out", required=True)
    args = p.parse_args()
    make_paper_texture(Path(args.out))


if __name__ == "__main__":
    main()
