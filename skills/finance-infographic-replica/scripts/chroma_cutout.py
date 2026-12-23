"""
Zero-dependency studio cutout tool for realistic 3D props & 2x2 sprite sheets.
Uses Sobel gradient-walled flood-fill (or local cached rembg if available) to remove pure black,
pure white, green, or blue backdrops without eating into metallic/glass reflections.

Usage:
  # Single prop image
  python chroma_cutout.py input.jpg output.png --mode auto

  # Slice a 2x2 grid sheet directly into 4 transparent PNGs (TL, TR, BL, BR)
  python chroma_cutout.py sheet_2x2.jpg ./out_props --slice-2x2 "prop_car,prop_moto,prop_yacht,prop_briefcase" --mode black
"""

import argparse
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage


def _try_rembg(img: Image.Image):
    model_dir = Path.home() / ".rembg" / "models"
    candidates = [
        ("u2net", model_dir / "u2net" / "u2net.onnx", 150_000_000),
        ("u2netp", model_dir / "u2netp" / "u2netp.onnx", 4_000_000),
    ]
    for name, path, min_size in candidates:
        if path.exists() and path.stat().st_size >= min_size:
            try:
                from rembg import new_session, remove
                return remove(img, session=new_session(name), alpha_matting=False)
            except Exception:
                pass
    return None


def cutout_pil(img: Image.Image, mode: str = "auto", pad: int = 14) -> tuple[Image.Image, str]:
    img = img.convert("RGBA")
    rembg_out = _try_rembg(img)
    if rembg_out is not None and mode == "auto":
        arr = np.asarray(rembg_out, dtype=np.float32)
        alpha = arr[..., 3]
        alpha[alpha < 24] = 0.0
        semi = (alpha > 0) & (alpha < 220)
        arr[semi, :3] *= 0.85
        arr[..., 3] = alpha
        out_img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGBA")
        tag = "rembg"
    else:
        arr = np.asarray(img, dtype=np.float32) / 255.0
        rgb = arr[..., :3]
        H, W, _ = rgb.shape

        rim = np.concatenate([
            rgb[:6, :, :].reshape(-1, 3),
            rgb[-6:, :, :].reshape(-1, 3),
            rgb[:, :6, :].reshape(-1, 3),
            rgb[:, -6:, :].reshape(-1, 3),
        ], axis=0)
        bg_med = np.median(rim, axis=0)

        if mode == "auto":
            g_dom = bg_med[1] - max(bg_med[0], bg_med[2])
            b_dom = bg_med[2] - max(bg_med[0], bg_med[1])
            lum = 0.299 * bg_med[0] + 0.587 * bg_med[1] + 0.114 * bg_med[2]
            if g_dom > 0.18:
                mode = "green"
            elif b_dom > 0.18:
                mode = "blue"
            elif lum < 0.22:
                mode = "black"
            else:
                mode = "white"

        grad_sq = np.zeros((H, W), dtype=np.float32)
        for c in range(3):
            gx = ndimage.sobel(rgb[..., c], axis=1)
            gy = ndimage.sobel(rgb[..., c], axis=0)
            grad_sq += gx * gx + gy * gy
        grad = np.sqrt(grad_sq)
        dist = np.linalg.norm(rgb - bg_med[None, None, :], axis=-1)

        if mode == "green":
            key_dom = rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])
            passable = (key_dom > 0.16) & (dist < 0.42) & (grad < 0.35)
        elif mode == "blue":
            key_dom = rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1])
            passable = (key_dom > 0.16) & (dist < 0.42) & (grad < 0.35)
        elif mode == "black":
            lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
            passable = (lum < 0.14) & (dist < 0.18) & (grad < 0.18)
        else:
            mx = np.max(rgb, axis=-1)
            mn = np.min(rgb, axis=-1)
            sat = np.where(mx > 1e-5, (mx - mn) / np.maximum(mx, 1e-5), 0.0)
            lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
            passable = (dist < 0.34) & (sat < 0.08) & (lum > 0.66) & (grad < 0.18)

        seed = np.zeros((H, W), dtype=bool)
        seed[:2, :] = passable[:2, :]
        seed[-2:, :] = passable[-2:, :]
        seed[:, :2] = passable[:, :2]
        seed[:, -2:] = passable[:, -2:]

        outer_bg = ndimage.binary_propagation(seed, mask=passable)
        bg_dil1 = ndimage.binary_dilation(outer_bg, iterations=1)
        if mode in ("green", "blue"):
            key_dom = (rgb[..., 1] - np.maximum(rgb[..., 0], rgb[..., 2])) if mode == "green" else (rgb[..., 2] - np.maximum(rgb[..., 0], rgb[..., 1]))
            outer_bg = outer_bg | (bg_dil1 & (key_dom > 0.10))
        elif mode == "white":
            outer_bg = outer_bg | (bg_dil1 & (dist < 0.30) & (sat < 0.10))
            outer_bg = outer_bg | ((lum > 0.94) & (sat < 0.04))
        elif mode == "black":
            outer_bg = outer_bg | (bg_dil1 & (dist < 0.22))
            outer_bg = outer_bg | ((lum < 0.05) & (dist < 0.06))

        fg = ~outer_bg
        if mode not in ("white", "black"):
            fg = ndimage.binary_fill_holes(fg)

        alpha = ndimage.gaussian_filter(fg.astype(np.float32), sigma=0.65)
        alpha = np.where(alpha < 0.12, 0.0, np.where(alpha > 0.92, 1.0, alpha))

        out_rgb = rgb.copy()
        edge_ring = ndimage.binary_dilation(outer_bg, iterations=3) & fg
        if mode == "green":
            limit = np.maximum(out_rgb[..., 0], out_rgb[..., 2])
            out_rgb[..., 1] = np.where(edge_ring, np.minimum(out_rgb[..., 1], limit), out_rgb[..., 1])
        elif mode == "blue":
            limit = np.maximum(out_rgb[..., 0], out_rgb[..., 1])
            out_rgb[..., 2] = np.where(edge_ring, np.minimum(out_rgb[..., 2], limit), out_rgb[..., 2])
        elif mode == "white":
            out_rgb[edge_ring] *= 0.82

        rgba = np.concatenate([np.clip(out_rgb, 0.0, 1.0), alpha[..., None]], axis=-1)
        out_img = Image.fromarray((rgba * 255.0).astype(np.uint8), mode="RGBA")
        tag = f"studio-{mode}"

    bbox = out_img.getbbox()
    if bbox:
        w, h = out_img.size
        x0, y0, x1, y1 = bbox
        out_img = out_img.crop((max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)))
    return out_img, tag


def studio_cutout(src_path: Path, dst_path: Path, mode: str = "auto", pad: int = 14):
    out_img, tag = cutout_pil(Image.open(src_path), mode=mode, pad=pad)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    out_img.save(dst_path, "PNG")
    print(f"[OK] {src_path.name} -> {dst_path.name} ({out_img.size[0]}x{out_img.size[1]}, {tag})", flush=True)


def main():
    p = argparse.ArgumentParser(description="Studio prop cutout & 2x2 grid slicer")
    p.add_argument("src", help="Input image path")
    p.add_argument("dst", help="Output PNG path (or directory when --slice-2x2 is set)")
    p.add_argument("--mode", choices=["auto", "green", "blue", "white", "black"], default="auto")
    p.add_argument("--pad", type=int, default=14)
    p.add_argument("--slice-2x2", default="", help="Comma-separated 4 names (TL,TR,BL,BR) to slice and cutout a 2x2 grid")
    args = p.parse_args()

    src = Path(args.src)
    if args.slice_2x2:
        names = [n.strip() for n in args.slice_2x2.split(",") if n.strip()]
        if len(names) != 4:
            raise ValueError("--slice-2x2 requires exactly 4 comma-separated names (TL,TR,BL,BR)")
        sheet = Image.open(src).convert("RGBA")
        W, H = sheet.size
        qw, qh = W // 2, H // 2
        boxes = [(0, 0, qw, qh), (qw, 0, W, qh), (0, qh, qw, H), (qw, qh, W, H)]
        out_dir = Path(args.dst)
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, box in zip(names, boxes):
            fname = name if name.endswith(".png") else f"{name}.png"
            out_img, tag = cutout_pil(sheet.crop(box), mode=args.mode, pad=args.pad)
            out_img.save(out_dir / fname, "PNG")
            print(f"[OK] {src.name} -> {fname} ({out_img.size[0]}x{out_img.size[1]}, {tag})", flush=True)
    else:
        studio_cutout(src, Path(args.dst), mode=args.mode, pad=args.pad)


if __name__ == "__main__":
    main()
