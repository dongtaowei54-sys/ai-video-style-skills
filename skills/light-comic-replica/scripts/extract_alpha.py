#!/usr/bin/env python3
"""
Generic outline-sealed exterior flood-fill white background remover for Light Comic Replica Skill.
- Prevents white background from leaking into bright character heads through tiny outline hair gaps.
- Supports aligned image groups (computing union bounding box so multi-step sequences stay pixel-aligned).

Directory layout expected under --raw-dir:
  chars/                    -> Cartoon characters (close_gaps=True, cropped individually)
  props/                    -> Detailed props/food (close_gaps=False, cropped individually)
  aligned_groups/<group>/   -> Sequences/pairs kept at identical canvas alignment
                               (prefix group name with "char_" to enable close_gaps=True)
"""

import argparse
import os
import sys
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def flood_remove_white(
    img: Image.Image,
    thresh: int = 238,
    sat_thresh: int = 24,
    close_gaps: bool = False,
    keep_canvas: bool = False,
    pad: int = 6,
) -> Image.Image:
    rgba = img.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)

    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    is_bg_cand = (cmin >= thresh) & ((cmax - cmin) <= sat_thresh)

    if close_gaps:
        lum = (r + g + b) // 3
        dark_lines = lum < 140
        struct = ndimage.generate_binary_structure(2, 2)
        sealed_lines = ndimage.binary_dilation(dark_lines, structure=struct, iterations=9)
        sealed_lines = ndimage.binary_erosion(sealed_lines, structure=struct, iterations=7)
        traversable = is_bg_cand & (~sealed_lines)
        labeled, _ = ndimage.label(traversable)
        border_labels = set()
        border_labels.update(np.unique(labeled[0, :]).tolist())
        border_labels.update(np.unique(labeled[-1, :]).tolist())
        border_labels.update(np.unique(labeled[:, 0]).tolist())
        border_labels.update(np.unique(labeled[:, -1]).tolist())
        border_labels.discard(0)
        bg_core = np.isin(labeled, list(border_labels))
        bg_mask = bg_core.copy()
        for _ in range(5):
            dil = ndimage.binary_dilation(bg_mask, structure=struct, iterations=1)
            bg_mask = bg_mask | (dil & is_bg_cand & (~dark_lines))
    else:
        labeled, _ = ndimage.label(is_bg_cand)
        border_labels = set()
        border_labels.update(np.unique(labeled[0, :]).tolist())
        border_labels.update(np.unique(labeled[-1, :]).tolist())
        border_labels.update(np.unique(labeled[:, 0]).tolist())
        border_labels.update(np.unique(labeled[:, -1]).tolist())
        border_labels.discard(0)
        bg_mask = np.isin(labeled, list(border_labels))

    # Clean 1px soft JPEG white compression fringe
    soft_cand = (cmin >= 205) & ((cmax - cmin) <= 35)
    dil1 = bg_mask.copy()
    dil1[1:, :] |= bg_mask[:-1, :]
    dil1[:-1, :] |= bg_mask[1:, :]
    dil1[:, 1:] |= bg_mask[:, :-1]
    dil1[:, :-1] |= bg_mask[:, 1:]
    bg_mask = bg_mask | (dil1 & (~bg_mask) & soft_cand)

    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    dil2 = bg_mask.copy()
    dil2[1:, :] |= bg_mask[:-1, :]
    dil2[:-1, :] |= bg_mask[1:, :]
    dil2[:, 1:] |= bg_mask[:, :-1]
    dil2[:, :-1] |= bg_mask[:, 1:]
    edge_ring = dil2 & (~bg_mask)
    bright_edge = edge_ring & (cmin >= 175) & ((cmax - cmin) <= 45)
    alpha[bright_edge] = np.clip((245 - cmin[bright_edge]) * 3, 0, 200).astype(np.uint8)

    arr[:, :, 3] = alpha
    semi = (alpha > 0) & (alpha < 220)
    if np.any(semi):
        a_f = alpha[semi].astype(np.float32) / 255.0
        for ch in range(3):
            c_val = arr[:, :, ch][semi].astype(np.float32)
            de_white = np.clip((c_val - 255.0 * (1.0 - a_f)) / np.maximum(a_f, 0.15), 0, 255)
            arr[:, :, ch][semi] = de_white.astype(np.uint8)

    res = Image.fromarray(arr, mode="RGBA")
    if keep_canvas:
        return res

    bbox = res.getbbox()
    if bbox:
        x0 = max(0, bbox[0] - pad)
        y0 = max(0, bbox[1] - pad)
        x1 = min(w, bbox[2] + pad)
        y1 = min(h, bbox[3] + pad)
        res = res.crop((x0, y0, x1, y1))
    return res


def list_images(folder: str):
    if not os.path.isdir(folder):
        return []
    return sorted(
        f for f in os.listdir(folder)
        if os.path.isfile(os.path.join(folder, f)) and os.path.splitext(f)[1].lower() in IMAGE_EXTS
    )


def build_check_sheet(png_paths, check_out: str, max_items: int = 16):
    if not png_paths:
        return
    chosen = png_paths[:max_items]
    cols = min(4, len(chosen))
    rows = (len(chosen) + cols - 1) // cols
    cell = 300
    sheet = Image.new("RGB", (cols * cell, rows * cell), (35, 95, 115))
    draw = ImageDraw.Draw(sheet)
    for y in range(0, rows * cell, 20):
        for x in range(0, cols * cell, 20):
            if ((x // 20) + (y // 20)) % 2 == 0:
                draw.rectangle([x, y, x + 19, y + 19], fill=(45, 112, 134))

    for idx, p in enumerate(chosen):
        im = Image.open(p).convert("RGBA")
        im.thumbnail((cell - 20, cell - 30), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        x0 = c * cell + (cell - im.width) // 2
        y0 = r * cell + (cell - 20 - im.height) // 2
        sheet.paste(im, (x0, y0), im)
        draw.rectangle([c * cell + 4, r * cell + cell - 24, c * cell + cell - 4, r * cell + cell - 2], fill=(0, 0, 0))
        draw.text((c * cell + 8, r * cell + cell - 20), os.path.basename(p)[:28], fill=(255, 230, 80))

    os.makedirs(os.path.dirname(os.path.abspath(check_out)), exist_ok=True)
    sheet.save(check_out, quality=90)
    print(f"Saved cutout QA sheet: {check_out}")


def main():
    parser = argparse.ArgumentParser(description="Batch exterior flood-fill alpha extractor for Light Comic Replica Skill.")
    parser.add_argument("--raw-dir", required=True, help="Root raw asset folder containing chars/, props/, aligned_groups/")
    parser.add_argument("--out-dir", required=True, help="Output folder for transparent PNG files")
    parser.add_argument("--check-out", default="", help="Optional path to save checkerboard QA sheet (.jpg)")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    exported = []

    # 1. Cartoon characters (outline gap sealing ON)
    chars_dir = os.path.join(args.raw_dir, "chars")
    for fn in list_images(chars_dir):
        stem = os.path.splitext(fn)[0]
        out_path = os.path.join(args.out_dir, f"{stem}.png")
        im = Image.open(os.path.join(chars_dir, fn))
        res = flood_remove_white(im, thresh=236, sat_thresh=24, close_gaps=True, keep_canvas=False)
        res.save(out_path)
        exported.append(out_path)
        print(f"[char] {stem}.png -> {res.size}")

    # 2. Detailed props / food (outline gap sealing OFF to preserve glossy highlights)
    props_dir = os.path.join(args.raw_dir, "props")
    for fn in list_images(props_dir):
        stem = os.path.splitext(fn)[0]
        out_path = os.path.join(args.out_dir, f"{stem}.png")
        im = Image.open(os.path.join(props_dir, fn))
        res = flood_remove_white(im, thresh=240, sat_thresh=24, close_gaps=False, keep_canvas=False)
        res.save(out_path)
        exported.append(out_path)
        print(f"[prop] {stem}.png -> {res.size}")

    # 3. Aligned multi-step groups (union bbox across every image in the group)
    groups_root = os.path.join(args.raw_dir, "aligned_groups")
    if os.path.isdir(groups_root):
        for gname in sorted(os.listdir(groups_root)):
            gpath = os.path.join(groups_root, gname)
            if not os.path.isdir(gpath):
                continue
            files = list_images(gpath)
            if not files:
                continue
            is_char_group = gname.lower().startswith("char")
            rgba_list = []
            bboxes = []
            for fn in files:
                im = Image.open(os.path.join(gpath, fn))
                rgba = flood_remove_white(
                    im,
                    thresh=236 if is_char_group else 242,
                    sat_thresh=22,
                    close_gaps=is_char_group,
                    keep_canvas=True,
                )
                rgba_list.append((os.path.splitext(fn)[0], rgba))
                bb = rgba.getbbox()
                if bb:
                    bboxes.append(bb)
            if not bboxes:
                continue
            w0, h0 = rgba_list[0][1].size
            ux0 = max(0, min(b[0] for b in bboxes) - 8)
            uy0 = max(0, min(b[1] for b in bboxes) - 8)
            ux1 = min(w0, max(b[2] for b in bboxes) + 8)
            uy1 = min(h0, max(b[3] for b in bboxes) + 8)
            for stem, rgba in rgba_list:
                out_path = os.path.join(args.out_dir, f"{stem}.png")
                cropped = rgba.crop((ux0, uy0, ux1, uy1))
                cropped.save(out_path)
                exported.append(out_path)
                print(f"[group:{gname}] {stem}.png -> {cropped.size}")

    if args.check_out and exported:
        build_check_sheet(exported, args.check_out)

    print(f"Done! Exported {len(exported)} transparent PNGs to {args.out_dir}")


if __name__ == "__main__":
    main()
