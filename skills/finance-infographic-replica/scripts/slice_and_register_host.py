"""
All-in-one 2D Anime Virtual Host Rig Builder:
1. Slices a 2x2 white-bg 4-pose host sheet (TL=explain, TR=chin, BL=point, BR=cross)
   with white-shirt-safe border flood-fill (never leaks from bottom edge into white shirt!).
2. Physically erases the closed mouth line on each pose to produce clean `*_nomouth.png` base sprites.
3. Extracts 4 native hand-drawn mouth RGBA sprites (slight / medium / wide / round-O) from a 2x2 mouth sheet,
   normalized by exact inter-pupillary scale with upper-lip anchor at (50%, 32%).
4. Generates scalp-hair-protected closed-eye blink overlays (`*_blink_overlay.png`) that never paint over bangs.
5. Writes `hostPoses.ts` and renders visual QA verification sheets (`debug_mouth_matrix.jpg`, `debug_blink_check.jpg`).

Usage:
  python slice_and_register_host.py \
    --poses-sheet "./raw/host_4poses_2x2.jpg" \
    --mouths-sheet "./raw/host_4mouths_2x2.jpg" \
    --out-dir "./remotion-app/public/assets/host" \
    --poses-ts "./remotion-app/src/data/hostPoses.ts" \
    --qa-dir "./qa_previews"
"""

import argparse
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

POSE_NAMES = ["explain", "chin", "point", "cross"]
MOUTH_NAMES = ["mouth_1_slight.png", "mouth_2_medium.png", "mouth_3_wide.png", "mouth_4_o.png"]


def cutout_white_shirt_safe(q_img: Image.Image) -> Image.Image:
    """Remove solid white background around waist-up anime bust without leaking into white shirt at bottom edge."""
    rgb = np.asarray(q_img.convert("RGB"), dtype=np.float32) / 255.0
    H, W, _ = rgb.shape
    mx = rgb.max(axis=-1)
    mn = rgb.min(axis=-1)
    sat = np.where(mx > 1e-5, (mx - mn) / np.maximum(mx, 1e-5), 0.0)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    passable = (lum > 0.90) & (sat < 0.07)

    # Seed strictly from TOP, LEFT, RIGHT + outer 12% bottom corners (NEVER bottom center where white shirt sits!)
    seed = np.zeros((H, W), dtype=bool)
    seed[:3, :] = passable[:3, :]
    seed[:, :3] = passable[:, :3]
    seed[:, -3:] = passable[:, -3:]
    c12 = int(W * 0.12)
    seed[-3:, :c12] = passable[-3:, :c12]
    seed[-3:, -c12:] = passable[-3:, -c12:]

    outer_bg = ndimage.binary_propagation(seed, mask=passable)
    outer_bg = outer_bg | (ndimage.binary_dilation(outer_bg, iterations=1) & (lum > 0.82) & (sat < 0.09))
    fg = ~outer_bg
    alpha = ndimage.gaussian_filter(fg.astype(np.float32), sigma=0.6)
    alpha = np.where(alpha < 0.15, 0.0, np.where(alpha > 0.92, 1.0, alpha))

    rgba = np.concatenate([rgb, alpha[..., None]], axis=-1)
    return Image.fromarray((rgba * 255.0).clip(0, 255).astype(np.uint8), mode="RGBA")


def erase_closed_mouth(rgba_img: Image.Image) -> tuple[Image.Image, dict]:
    """Locate and cleanly erase the thin closed smile curve in the lower-mid face, returning nomouth sprite + geometry."""
    arr = np.array(rgba_img.convert("RGBA"))
    H, W = arr.shape[:2]

    # Sample cheek skin tone in mid-face
    cheek = arr[int(H * 0.48) : int(H * 0.53), int(W * 0.37) : int(W * 0.42), :3].reshape(-1, 3)
    skin = np.median(cheek, axis=0).astype(np.float32)

    # Search lower-center face for closed smile stroke
    y0, y1 = int(H * 0.515), int(H * 0.605)
    x0, x1 = int(W * 0.41), int(W * 0.58)
    roi = arr[y0:y1, x0:x1, :3].astype(np.float32)
    dist = np.linalg.norm(roi - skin[None, None, :], axis=2)

    # Mouth stroke is noticeably darker than skin
    dark = (dist > 32.0) & (roi[..., 0] < skin[0] - 25)
    lbl, ncomp = ndimage.label(dark)
    mouth_mask = np.zeros_like(dark)
    cands = []
    for cid in range(1, ncomp + 1):
        ys, xs = np.where(lbl == cid)
        if len(ys) < 10:
            continue
        # Reject components touching the ROI bottom (chin/jawline/fingers)
        if ys.max() >= (y1 - y0 - 3) or ys.min() <= 2:
            continue
        cands.append((len(ys), cid, ys, xs))
    cands.sort(reverse=True)
    if not cands:
        raise RuntimeError("Could not detect closed mouth line in pose sprite.")

    # Keep main smile curve + small secondary broken-line segment near the same y band
    _, main_cid, mys, mxs = cands[0]
    mouth_mask[lbl == main_cid] = True
    my_lo, my_hi = mys.min() - 12, mys.max() + 12
    mx_lo, mx_hi = mxs.min() - 45, mxs.max() + 45
    for _, cid, ys, xs in cands[1:]:
        if ys.min() >= my_lo and ys.max() <= my_hi and xs.min() >= mx_lo and xs.max() <= mx_hi:
            mouth_mask[lbl == cid] = True

    erase_zone = ndimage.binary_dilation(mouth_mask, iterations=4)
    out = arr.copy()
    # Fill erased pixels with smooth local skin median
    out_roi = out[y0:y1, x0:x1]
    out_roi[erase_zone, 0] = int(round(skin[0]))
    out_roi[erase_zone, 1] = int(round(skin[1]))
    out_roi[erase_zone, 2] = int(round(skin[2]))
    out[y0:y1, x0:x1] = out_roi

    ys, xs = np.where(mouth_mask)
    l_idx, r_idx = int(np.argmin(xs)), int(np.argmax(xs))
    lx, ly = float(x0 + xs[l_idx]), float(y0 + ys[l_idx])
    rx, ry = float(x0 + xs[r_idx]), float(y0 + ys[r_idx])
    info = {
        "cx": 0.5 * (lx + rx),
        "cy": 0.5 * (ly + ry),
        "width": float(xs.max() - xs.min()),
        "angle": float(np.degrees(np.arctan2(ry - ly, rx - lx))),
        "skin": skin.astype(int).tolist(),
    }
    return Image.fromarray(out, "RGBA"), info


def estimate_eye_centers(arr: np.ndarray) -> tuple[tuple[float, float], tuple[float, float], float]:
    """Estimate left & right eye centers from white sclera clusters inside mid-upper face."""
    H, W = arr.shape[:2]
    rgb = arr[..., :3].astype(np.float32)
    alpha = arr[..., 3] if arr.shape[2] == 4 else np.full((H, W), 255)
    # Eye white sclera: very bright & low saturation inside face box
    sat = rgb.max(axis=-1) - rgb.min(axis=-1)
    is_white = (rgb.min(axis=-1) > 225) & (sat < 28) & (alpha > 200)

    def box_center(x_lo, x_hi, y_lo, y_hi):
        sub = is_white[int(H * y_lo) : int(H * y_hi), int(W * x_lo) : int(W * x_hi)]
        ys, xs = np.where(sub)
        if len(xs) < 20:
            return (W * 0.5 * (x_lo + x_hi), H * 0.5 * (y_lo + y_hi))
        return (float(xs.mean() + int(W * x_lo)), float(ys.mean() + int(H * y_lo)))

    el = box_center(0.32, 0.47, 0.36, 0.54)
    er = box_center(0.50, 0.67, 0.36, 0.54)
    return el, er, float(np.hypot(er[0] - el[0], er[1] - el[1]))


def build_blink_overlay(rgba_img: Image.Image, eyeL, eyeR, skin_rgb) -> Image.Image:
    """Create hair-protected closed-eye overlay so bangs stay cleanly in front of closed eyelids."""
    arr = np.array(rgba_img.convert("RGBA"))
    H, W = arr.shape[:2]
    r, g, b, a = arr[..., 0].astype(int), arr[..., 1].astype(int), arr[..., 2].astype(int), arr[..., 3].astype(int)

    # Protect scalp hair connected to upper 32% of frame (automatically avoids iris pixels!)
    skin_arr = np.array(skin_rgb, dtype=np.float32)
    dist_skin = np.linalg.norm(arr[..., :3].astype(np.float32) - skin_arr[None, None, :], axis=-1)
    not_skin_not_white = (dist_skin > 35) & (arr[..., :3].min(axis=-1) < 225) & (a > 200)
    lbl, _ = ndimage.label(not_skin_not_white)
    scalp_ids = set(np.unique(lbl[: int(H * 0.32), :])) - {0}
    hair_protect = ndimage.binary_dilation(np.isin(lbl, list(scalp_ids)), iterations=3)

    cover = np.zeros((H, W), dtype=bool)
    yy, xx = np.mgrid[0:H, 0:W]
    for (cx, cy, rx, ry) in [(eyeL[0], eyeL[1] + 4, 60, 56), (eyeR[0], eyeR[1] + 4, 68, 58)]:
        ell = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        cover |= ell & (~hair_protect) & (yy >= cy - 54)

    dist_out = ndimage.distance_transform_edt(~cover)
    ov = np.zeros((H, W, 4), dtype=np.uint8)
    alpha = np.clip(1.0 - dist_out / 2.5, 0.0, 1.0)
    alpha[hair_protect] = 0.0
    ov[..., 0], ov[..., 1], ov[..., 2] = skin_rgb[0], skin_rgb[1], skin_rgb[2]
    ov[..., 3] = (alpha * 255).round().astype(np.uint8)
    overlay = Image.fromarray(ov, "RGBA")

    line_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(line_layer)
    for (cx, cy, span) in [(eyeL[0], eyeL[1] + 10, 42), (eyeR[0], eyeR[1] + 10, 45)]:
        pts_top, pts_bot = [], []
        for t in np.linspace(-1.0, 1.0, 41):
            px = cx + t * span
            py = cy + (1.0 - t * t) * 9.0 - t * 2.0
            thick = 4.5 * (1.0 - 0.82 * (t * t)) + 0.8
            pts_top.append((px, py - thick * 0.5))
            pts_bot.append((px, py + thick * 0.5))
        ld.polygon(pts_top + list(reversed(pts_bot)), fill=(67, 37, 25, 255))

    l_arr = np.array(line_layer)
    l_arr[hair_protect, 3] = 0
    overlay.alpha_composite(Image.fromarray(l_arr, "RGBA"))
    return overlay


def extract_mouth_quad(q_img: Image.Image, out_path: Path, canon_deye: float = 240.0):
    arr = np.array(q_img.convert("RGB"))
    H, W = arr.shape[:2]
    rgba_dummy = np.dstack([arr, np.full((H, W), 255, dtype=np.uint8)])
    _, _, deye = estimate_eye_centers(rgba_dummy)

    cheek_l = arr[int(H * 0.65) : int(H * 0.72), int(W * 0.34) : int(W * 0.40)].reshape(-1, 3)
    cheek_r = arr[int(H * 0.65) : int(H * 0.72), int(W * 0.60) : int(W * 0.66)].reshape(-1, 3)
    skin = np.median(np.vstack([cheek_l, cheek_r]), axis=0).astype(np.float32)

    ry0, ry1 = int(H * 0.655), int(H * 0.790)
    rx0, rx1 = int(W * 0.38), int(W * 0.64)
    roi = arr[ry0:ry1, rx0:rx1].astype(np.float32)
    dist = np.linalg.norm(roi - skin[None, None, :], axis=2)

    strong = dist > 22.0
    lbl, ncomp = ndimage.label(strong)
    comps = []
    for cid in range(1, ncomp + 1):
        ys, xs = np.where(lbl == cid)
        if len(ys) < 12 or ys.max() >= (ry1 - ry0 - 3) or ys.min() <= 2 or xs.min() <= 2 or xs.max() >= (rx1 - rx0 - 3):
            continue
        comps.append((len(ys), cid, ys, xs))
    comps.sort(reverse=True)
    _, main_cid, mys, mxs = comps[0]

    keep = np.zeros_like(strong)
    keep[lbl == main_cid] = True
    for _, cid, ys, xs in comps[1:]:
        if ys.min() >= mys.min() - 6 and ys.max() <= mys.max() + 26 and xs.min() >= mxs.min() - 12 and xs.max() <= mxs.max() + 12:
            keep[lbl == cid] = True

    core = ndimage.binary_fill_holes(ndimage.binary_closing(keep, iterations=3)) | keep
    dist_out = ndimage.distance_transform_edt(~core)
    alpha_geo = np.clip(1.0 - dist_out / 5.5, 0.0, 1.0)
    alpha_geo = alpha_geo * alpha_geo * (3.0 - 2.0 * alpha_geo)
    alpha_col = np.clip((dist - 7.0) / 14.0, 0.0, 1.0) * (dist_out < 10.0)
    alpha = np.maximum(alpha_geo, alpha_col)
    alpha[core] = 1.0

    mid_lo = mxs.min() + (mxs.max() - mxs.min()) * 0.25
    mid_hi = mxs.min() + (mxs.max() - mxs.min()) * 0.75
    top_ys = [mys[mxs == xv].min() for xv in range(int(mid_lo), int(mid_hi) + 1) if np.any(mxs == xv)]
    upper_lip_y = float(ry0 + np.median(top_ys))
    mouth_cx = float(rx0 + 0.5 * (mxs.min() + mxs.max()))

    norm_scale = canon_deye / max(deye, 40.0)
    rgba_roi = np.dstack([roi.astype(np.uint8), (alpha * 255.0).round().astype(np.uint8)])
    pil_roi = Image.fromarray(rgba_roi, "RGBA")
    pil_scaled = pil_roi.resize(
        (max(1, int(round(pil_roi.width * norm_scale))), max(1, int(round(pil_roi.height * norm_scale)))),
        Image.Resampling.LANCZOS,
    )
    canvas = Image.new("RGBA", (280, 200), (0, 0, 0, 0))
    px = int(round(140 - (mouth_cx - rx0) * norm_scale))
    py = int(round(64 - (upper_lip_y - ry0) * norm_scale))
    canvas.alpha_composite(pil_scaled, (px, py))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    print(f"[MOUTH] {out_path.name} extracted (D_eye={deye:.1f})")


def main():
    p = argparse.ArgumentParser(description="Build 2D anime host rig from 2x2 pose & mouth sheets")
    p.add_argument("--poses-sheet", required=True)
    p.add_argument("--mouths-sheet", required=True)
    p.add_argument("--out-dir", required=True, help="Output host assets directory (e.g. public/assets/host)")
    p.add_argument("--poses-ts", required=True, help="Output hostPoses.ts path")
    p.add_argument("--qa-dir", default="./qa_previews")
    p.add_argument("--prefix", default="host")
    args = p.parse_args()

    out_dir = Path(args.out_dir)
    mouth_dir = out_dir / "mouths"
    qa_dir = Path(args.qa_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    mouth_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    # 1. Extract 4 canonical mouth PNGs
    msheet = Image.open(args.mouths_sheet).convert("RGB")
    mw, mh = msheet.size
    mboxes = [(0, 0, mw // 2, mh // 2), (mw // 2, 0, mw, mh // 2), (0, mh // 2, mw // 2, mh), (mw // 2, mh // 2, mw, mh)]
    for mname, box in zip(MOUTH_NAMES, mboxes):
        extract_mouth_quad(msheet.crop(box), mouth_dir / mname)

    # 2. Slice 4 poses, cutout, erase closed mouth, build blink overlay
    psheet = Image.open(args.poses_sheet).convert("RGB")
    pw, ph = psheet.size
    pboxes = [(0, 0, pw // 2, ph // 2), (pw // 2, 0, pw, ph // 2), (0, ph // 2, pw // 2, ph), (pw // 2, ph // 2, pw, ph)]

    pose_meta = {}
    ref_angle = None
    for pname, box in zip(POSE_NAMES, pboxes):
        cut = cutout_white_shirt_safe(psheet.crop(box)).resize((1024, 1024), Image.Resampling.LANCZOS)
        nom, minfo = erase_closed_mouth(cut)
        eyeL, eyeR, deye = estimate_eye_centers(np.array(cut))
        blink = build_blink_overlay(cut, eyeL, eyeR, minfo["skin"])

        cut.save(out_dir / f"{args.prefix}_pose_{pname}.png")
        nom.save(out_dir / f"{args.prefix}_pose_{pname}_nomouth.png")
        blink.save(out_dir / f"{args.prefix}_pose_{pname}_blink_overlay.png")

        if ref_angle is None:
            ref_angle = minfo["angle"]
        pose_meta[pname] = {
            "mouth": [round(minfo["cx"] / 1024, 4), round(minfo["cy"] / 1024, 4)],
            "mouthScale": round(deye / 240.0, 4),
            "mouthRotDeg": round(minfo["angle"] - ref_angle, 1),
        }
        print(f"[POSE] {pname}: D_eye={deye:.1f}, mouth={pose_meta[pname]['mouth']}, rot={pose_meta[pname]['mouthRotDeg']}")

    # 3. Write hostPoses.ts
    ts_lines = [
        "// Auto-generated by slice_and_register_host.py",
        "export const MOUTH_SPRITES: Record<1 | 2 | 3 | 4, string> = {",
        "  1: 'assets/host/mouths/mouth_1_slight.png',",
        "  2: 'assets/host/mouths/mouth_2_medium.png',",
        "  3: 'assets/host/mouths/mouth_3_wide.png',",
        "  4: 'assets/host/mouths/mouth_4_o.png',",
        "};",
        "",
        "export const HOST_POSES = {",
    ]
    for pname in POSE_NAMES:
        m = pose_meta[pname]
        ts_lines.extend([
            f"  pose_{pname}: {{",
            f"    src: 'assets/host/{args.prefix}_pose_{pname}.png',",
            f"    nomouthSrc: 'assets/host/{args.prefix}_pose_{pname}_nomouth.png',",
            f"    blinkOverlaySrc: 'assets/host/{args.prefix}_pose_{pname}_blink_overlay.png',",
            f"    mouth: [{m['mouth'][0]}, {m['mouth'][1]}] as const,",
            f"    mouthScale: {m['mouthScale']},",
            f"    mouthRotDeg: {m['mouthRotDeg']},",
            "  },",
        ])
    ts_lines.extend(["} as const;", "", "export type HostPoseKey = keyof typeof HOST_POSES;"])
    Path(args.poses_ts).parent.mkdir(parents=True, exist_ok=True)
    Path(args.poses_ts).write_text("\n".join(ts_lines) + "\n", encoding="utf-8")
    print(f"[OK] Wrote {args.poses_ts}")

    # 4. Generate QA matrices (4x5 mouth fit + 1x4 blink check)
    CELL = 240
    mgrid = Image.new("RGB", (CELL * 5, CELL * 4), (255, 255, 255))
    bstrip = Image.new("RGB", (CELL * 4, CELL), (255, 255, 255))
    m_imgs = [Image.open(mouth_dir / mn).convert("RGBA") for mn in MOUTH_NAMES]

    for r, pname in enumerate(POSE_NAMES):
        m = pose_meta[pname]
        orig = Image.open(out_dir / f"{args.prefix}_pose_{pname}.png").convert("RGBA")
        nom = Image.open(out_dir / f"{args.prefix}_pose_{pname}_nomouth.png").convert("RGBA")
        blink = Image.open(out_dir / f"{args.prefix}_pose_{pname}_blink_overlay.png").convert("RGBA")
        cx, cy = int(m["mouth"][0] * 1024), int(m["mouth"][1] * 1024)
        cbox = (cx - 190, cy - 190, cx + 190, cy + 120)

        bg0 = Image.new("RGBA", (1024, 1024), (255, 255, 255, 255))
        bg0.alpha_composite(orig)
        mgrid.paste(bg0.convert("RGB").crop(cbox).resize((CELL, CELL), Image.Resampling.LANCZOS), (0, r * CELL))

        bg_b = Image.new("RGBA", (1024, 1024), (255, 255, 255, 255))
        bg_b.alpha_composite(orig)
        bg_b.alpha_composite(blink)
        bstrip.paste(bg_b.convert("RGB").crop(cbox).resize((CELL, CELL), Image.Resampling.LANCZOS), (r * CELL, 0))

        sc = m["mouthScale"]
        for c_idx, m_im in enumerate(m_imgs, start=1):
            comp = Image.new("RGBA", (1024, 1024), (255, 255, 255, 255))
            comp.alpha_composite(nom)
            m_res = m_im.resize((int(round(280 * sc)), int(round(200 * sc))), Image.Resampling.LANCZOS)
            m_rot = m_res.rotate(-m["mouthRotDeg"], resample=Image.Resampling.BICUBIC, expand=False, center=(int(round(140 * sc)), int(round(64 * sc))))
            px = int(round(m["mouth"][0] * 1024 - 140 * sc))
            py = int(round(m["mouth"][1] * 1024 + (-2 if c_idx == 4 else -5) - 64 * sc))
            comp.alpha_composite(m_rot, (px, py))
            mgrid.paste(comp.convert("RGB").crop(cbox).resize((CELL, CELL), Image.Resampling.LANCZOS), (c_idx * CELL, r * CELL))

    mgrid.save(qa_dir / "debug_mouth_matrix.jpg", quality=94)
    bstrip.save(qa_dir / "debug_blink_check.jpg", quality=94)
    print(f"[QA] Saved debug_mouth_matrix.jpg & debug_blink_check.jpg -> {qa_dir}")


if __name__ == "__main__":
    main()
