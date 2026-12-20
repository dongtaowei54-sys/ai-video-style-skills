#!/usr/bin/env python3
"""
Generic JSON-driven 2D Light Comic Video Renderer (1080x1920 25fps MP4).
Part of the `light-comic-replica` Skill.

Zero story-specific hardcoding: all backgrounds, character motions, audio-driven mouth
talking, wipe sequences, sweeping tools, banners, and subtitles are defined in timeline.json.
"""

import argparse
import json
import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


def probe_audio_duration(audio_path: str) -> float:
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1",
        audio_path,
    ]
    out = subprocess.check_output(cmd).decode("utf-8").strip()
    return float(out)


def find_default_font(custom_font: str = "") -> str:
    if custom_font and os.path.exists(custom_font):
        return custom_font
    candidates = [
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return ""


def ease_out_back(x: float) -> float:
    x = max(0.0, min(1.0, x))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def fit_cover(im: Image.Image, tw: int, th: int) -> Image.Image:
    s = max(tw / im.width, th / im.height)
    nw, nh = int(round(im.width * s)), int(round(im.height * s))
    r = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return r.crop((x0, y0, x0 + tw, y0 + th))


class LightComicRenderer:
    def __init__(self, timeline_path: str, font_path: str = ""):
        self.base_dir = os.path.dirname(os.path.abspath(timeline_path))
        with open(timeline_path, "r", encoding="utf-8") as f:
            self.cfg = json.load(f)

        self.W = int(self.cfg.get("width", 1080))
        self.H = int(self.cfg.get("height", 1920))
        self.FPS = int(self.cfg.get("fps", 25))
        self.audio_path = self._resolve(self.cfg["audio"])
        self.assets_dir = self._resolve(self.cfg["assets_dir"])
        self.bgs_dir = self._resolve(self.cfg.get("bgs_dir", self.cfg["assets_dir"]))

        self.duration = float(self.cfg.get("duration") or probe_audio_duration(self.audio_path))
        self.total_frames = int(round(self.duration * self.FPS))
        self.mouth_configs = self.cfg.get("mouth_configs", {})
        self.subtitles = self.cfg.get("subtitles", [])
        self.scenes = self.cfg.get("scenes", [])
        self.watermark = self.cfg.get("watermark", "")

        fp = find_default_font(font_path or self.cfg.get("font", ""))
        self.font_sub = ImageFont.truetype(fp, 66) if fp else ImageFont.load_default()
        self.font_title = ImageFont.truetype(fp, 128) if fp else ImageFont.load_default()
        self.font_price = ImageFont.truetype(fp, 210) if fp else ImageFont.load_default()
        self.font_wm = ImageFont.truetype(fp, 44) if fp else ImageFont.load_default()
        self.font_qmark = ImageFont.truetype(fp, 110) if fp else ImageFont.load_default()

        # Half-res coordinate grids for fast procedural backgrounds
        self.HW, self.HH = self.W // 2, self.H // 2
        self._yy, self._xx = np.mgrid[0 : self.HH, 0 : self.HW].astype(np.float32)
        cx, cy = self.HW / 2.0, self.HH * 0.45
        dx, dy = self._xx - cx, self._yy - cy
        self._dist = np.sqrt(dx * dx + dy * dy) / np.sqrt(cx * cx + cy * cy)
        self._angle = np.arctan2(dy, dx)

        self.sprites = {}
        self.talk_variants = {}
        self.bg_cache = {}
        self.vols = self._load_audio_envelope()

    def _resolve(self, p: str) -> str:
        if os.path.isabs(p):
            return p
        return os.path.normpath(os.path.join(self.base_dir, p))

    def _load_audio_envelope(self) -> np.ndarray:
        cmd = ["ffmpeg", "-v", "quiet", "-i", self.audio_path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        raw = subprocess.check_output(cmd)
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        spf = 16000 // self.FPS
        vols = np.zeros(self.total_frames + 5, dtype=np.float32)
        for f in range(self.total_frames):
            seg = samples[f * spf : (f + 1) * spf]
            if len(seg) > 0:
                vols[f] = float(np.sqrt(np.mean(seg * seg)))
        p95 = np.percentile(vols, 95) + 1e-6
        return np.clip(vols / p95, 0.0, 1.2)

    def _get_sprite(self, filename: str) -> Image.Image:
        if filename not in self.sprites:
            path = filename if os.path.isabs(filename) else os.path.join(self.assets_dir, filename)
            self.sprites[filename] = Image.open(path).convert("RGBA")
        return self.sprites[filename]

    def _get_talk_sprite(self, filename: str, vol: float, frame_idx: int) -> Image.Image:
        base = self._get_sprite(filename)
        if vol <= 0.14:
            return base
        stem = os.path.splitext(os.path.basename(filename))[0]
        if filename not in self.talk_variants:
            mx_r, my_r, mw_r = self.mouth_configs.get(stem, self.mouth_configs.get(filename, [0.50, 0.46, 0.115]))
            w, h = base.size
            mx, my, mw = int(w * mx_r), int(h * my_r), int(w * mw_r)
            # Sample local face skin tone slightly above mouth if opaque, else warm white fallback
            sy = max(0, my - int(mw * 0.45))
            px = base.getpixel((min(w - 1, mx), sy))
            skin = (px[0], px[1], px[2], 255) if px[3] > 200 and min(px[:3]) > 180 else (254, 250, 243, 255)

            variants = [base]
            for openness in (0.55, 1.0):
                im = base.copy()
                dr = ImageDraw.Draw(im)
                cov_rx, cov_ry = int(mw * 0.62), int(mw * 0.34)
                dr.ellipse([mx - cov_rx, my - cov_ry, mx + cov_rx, my + cov_ry], fill=skin)
                rx = int(mw * (0.44 + 0.14 * openness))
                ry = int(mw * (0.28 + 0.34 * openness))
                stroke = max(6, int(w * 0.011))
                dr.ellipse(
                    [mx - rx, my - int(ry * 0.65), mx + rx, my + int(ry * 1.15)],
                    fill=(125, 28, 35, 255),
                    outline=(18, 15, 15, 255),
                    width=stroke,
                )
                tx = int(rx * 0.68)
                ty0, ty1 = my + int(ry * 0.25), my + int(ry * 1.05)
                if ty1 > ty0 + 4:
                    dr.ellipse([mx - tx, ty0, mx + tx, ty1], fill=(242, 132, 145, 255))
                tw, th = max(8, int(rx * 0.36)), max(8, int(ry * 0.42))
                dr.rounded_rectangle(
                    [mx - tw // 2, my - int(ry * 0.62), mx + tw // 2, my - int(ry * 0.62) + th],
                    radius=3,
                    fill=(255, 255, 255, 255),
                    outline=(18, 15, 15, 255),
                    width=max(3, stroke // 2),
                )
                dr.ellipse(
                    [mx - rx, my - int(ry * 0.65), mx + rx, my + int(ry * 1.15)],
                    outline=(18, 15, 15, 255),
                    width=stroke,
                )
                variants.append(im)
            self.talk_variants[filename] = variants

        vlist = self.talk_variants[filename]
        return vlist[2] if (vol > 0.42 or (frame_idx // 2) % 3 == 0) else vlist[1]

    def _get_bg_image(self, src: str, mode: str, blur: float = 0.0, brightness: float = 1.0) -> Image.Image:
        key = (src, mode, blur, brightness)
        if key not in self.bg_cache:
            path = src if os.path.isabs(src) else os.path.join(self.bgs_dir, src)
            im = Image.open(path).convert("RGB")
            if mode == "scroll_h":
                nw = max(self.W + 10, int(round(im.width * (self.H / im.height))))
                scaled = im.resize((nw, self.H), Image.Resampling.LANCZOS)
                tile = Image.new("RGB", (nw * 2, self.H))
                tile.paste(scaled, (0, 0))
                tile.paste(scaled.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (nw, 0))
                im = tile
            else:
                im = fit_cover(im, self.W, self.H)
            if blur > 0.1:
                im = im.filter(ImageFilter.GaussianBlur(radius=blur))
            if abs(brightness - 1.0) > 0.01:
                im = ImageEnhance.Brightness(im).enhance(brightness)
            self.bg_cache[key] = im
        return self.bg_cache[key]

    # ---------- PROCEDURAL BACKGROUND PRIMITIVES ----------
    def _draw_star4(self, dr, cx, cy, r, color):
        if r < 3:
            return
        ri = r * 0.22
        dr.polygon([
            (cx, cy - r), (cx + ri, cy - ri),
            (cx + r, cy), (cx + ri, cy + ri),
            (cx, cy + r), (cx - ri, cy + ri),
            (cx - r, cy), (cx - ri, cy - ri),
        ], fill=color)

    def _draw_sparkles(self, canvas, t, count=18, seed=42, color=(255, 255, 255), max_r=34, area=None):
        area = area or (60, 120, self.W - 60, self.H - 300)
        rng = np.random.RandomState(seed)
        xs = rng.uniform(area[0], area[2], count)
        ys = rng.uniform(area[1], area[3], count)
        phases = rng.uniform(0, 6.28, count)
        freqs = rng.uniform(3.5, 7.5, count)
        sizes = rng.uniform(max_r * 0.45, max_r, count)
        ov = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ov)
        for x, y, ph, fr, sz in zip(xs, ys, phases, freqs, sizes):
            pulse = (math.sin(t * fr + ph) * 0.5 + 0.5) ** 1.6
            self._draw_star4(dr, x, y, sz * (0.25 + 0.75 * pulse), (*color, int(80 + 175 * pulse)))
        canvas.paste(ov, (0, 0), ov)

    def _bg_radial_grad(self, c_in, c_out):
        d = np.clip(self._dist * 1.1, 0.0, 1.0)[:, :, None]
        rgb = np.array(c_in, dtype=np.float32) * (1.0 - d) + np.array(c_out, dtype=np.float32) * d
        return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB").resize((self.W, self.H), Image.Resampling.BILINEAR)

    def _render_bg(self, bg: dict, t: float, dt: float) -> Image.Image:
        btype = bg.get("type", "radial_grad")
        if btype == "image":
            return self._get_bg_image(bg["src"], "image", float(bg.get("blur", 0)), float(bg.get("brightness", 1.0))).copy()
        if btype == "scroll_h":
            tile = self._get_bg_image(bg["src"], "scroll_h")
            speed = float(bg.get("speed", 240))
            sx = int((dt * speed) % (tile.width // 2))
            return tile.crop((sx, 0, sx + self.W, self.H)).copy()
        if btype == "radial_rays":
            c1 = np.array(bg.get("c1", [255, 226, 72]), dtype=np.float32)
            c2 = np.array(bg.get("c2", [255, 192, 32]), dtype=np.float32)
            n_rays = int(bg.get("n_rays", 20))
            speed = float(bg.get("speed", 0.6))
            stripe = (np.sin((self._angle + t * speed) * n_rays) > 0).astype(np.float32)
            rgb = c1 * stripe[:, :, None] + c2 * (1.0 - stripe[:, :, None])
            glow = np.clip(1.0 - self._dist * 1.15, 0.0, 1.0) ** 1.7
            rgb = rgb * (1.0 - glow[:, :, None] * 0.55) + 255.0 * (glow[:, :, None] * 0.55)
            im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB").resize((self.W, self.H), Image.Resampling.BILINEAR)
            if bg.get("sparkles", False):
                self._draw_sparkles(im, t, count=20, seed=41)
            return im
        if btype in ("radial_grad", "gold_sparkle"):
            c_in = bg.get("c_in", [255, 252, 215])
            c_out = bg.get("c_out", [255, 198, 72])
            im = self._bg_radial_grad(c_in, c_out)
            if btype == "gold_sparkle" or bg.get("sparkles", False):
                self._draw_sparkles(im, t, count=20, seed=81)
            return im
        if btype == "pink_love":
            im = self._bg_radial_grad((255, 244, 248), (255, 168, 202))
            ov = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
            dr = ImageDraw.Draw(ov)
            rng = np.random.RandomState(77)
            for _ in range(16):
                bx = rng.uniform(60, self.W - 60)
                by = (rng.uniform(0, self.H) - t * rng.uniform(90, 180)) % self.H
                r = rng.uniform(28, 78)
                dr.ellipse([bx - r, by - r, bx + r, by + r], fill=(255, 255, 255, 75))
            for i in range(12):
                hx = rng.uniform(80, self.W - 80) + math.sin(t * 3 + i) * 20
                hy = (rng.uniform(0, self.H) - t * rng.uniform(140, 260)) % self.H
                s = rng.uniform(16, 30)
                fill = (255, 85, 120, 170)
                dr.ellipse([hx - s, hy - s * 0.8, hx, hy + s * 0.2], fill=fill)
                dr.ellipse([hx, hy - s * 0.8, hx + s, hy + s * 0.2], fill=fill)
                dr.polygon([(hx - s * 0.96, hy - s * 0.15), (hx + s * 0.96, hy - s * 0.15), (hx, hy + s * 1.15)], fill=fill)
            im.paste(ov, (0, 0), ov)
            return im
        if btype == "checker":
            c1 = np.array(bg.get("c1", [236, 224, 255]), dtype=np.uint8)
            c2 = np.array(bg.get("c2", [252, 248, 255]), dtype=np.uint8)
            size = int(bg.get("size", 42))
            grid = (((self._xx.astype(np.int32) + int(t * 55)) // size) + ((self._yy.astype(np.int32) + int(t * 35)) // size)) & 1
            rgb = np.where(grid[:, :, None] == 0, c1, c2)
            return Image.fromarray(rgb, mode="RGB").resize((self.W, self.H), Image.Resampling.NEAREST)
        if btype == "shock_waves":
            im = self._bg_radial_grad((200, 238, 255), (105, 178, 240))
            dr = ImageDraw.Draw(im)
            for i, (qx, qy) in enumerate([(160, 320), (880, 280), (140, 860), (910, 790), (220, 1280), (860, 1220)]):
                dr.text((qx, qy + math.sin(t * 14 + i) * 16), "?", font=self.font_qmark, fill=(45, 95, 165), anchor="mm")
            return im
        if btype == "table_scene":
            mood = bg.get("mood", "normal")
            im = Image.new("RGB", (self.W, self.H), (220, 232, 245))
            dr = ImageDraw.Draw(im)
            if mood == "normal":
                dr.rectangle([0, 0, self.W, 1180], fill=(168, 202, 236))
                for y in range(-110, 1250, 110):
                    for x in range(-110, self.W + 110, 110):
                        dr.polygon([(x, y - 42), (x + 42, y), (x, y + 42), (x - 42, y)], fill=(148, 186, 226))
            elif mood == "gloomy":
                dr.rectangle([0, 0, self.W, 1180], fill=(72, 64, 112))
                for x in range(0, self.W, 72):
                    dr.rectangle([x, 0, x + 36, 1180], fill=(56, 48, 92))
            else:
                dr.rectangle([0, 0, self.W, 1180], fill=(252, 212, 222))
                for y in range(40, 1160, 95):
                    for x in range(40, self.W, 95):
                        dr.ellipse([x - 22, y - 22, x + 22, y + 22], fill=(255, 232, 238))
            dr.rectangle([0, 1160, self.W, self.H], fill=(198, 134, 86))
            dr.rectangle([0, 1160, self.W, 1182], fill=(138, 82, 42))
            for y in (1280, 1440, 1620, 1790):
                dr.line([(0, y), (self.W, y)], fill=(178, 116, 70), width=4)
            return im
        if btype == "memory_cloud":
            im = Image.new("RGB", (self.W, self.H), (218, 242, 255))
            dr = ImageDraw.Draw(im)
            for x in range(0, self.W, 54):
                dr.rectangle([x, 0, x + 24, self.H], fill=(172, 218, 242))
            cloud_col = (44, 62, 90)
            dr.rectangle([0, 0, self.W, 760], fill=cloud_col)
            bumps = [(90, 770, 140), (310, 810, 165), (560, 820, 175), (810, 800, 165), (1010, 765, 145)]
            for bx, by, br in bumps:
                dr.ellipse([bx - br, by - br, bx + br, by + br], fill=cloud_col, outline=(25, 35, 52), width=10)
            dr.rectangle([0, 0, self.W, 755], fill=cloud_col)
            for bx, by, br in bumps:
                dr.ellipse([bx - br + 7, by - br + 7, bx + br - 7, by + br - 7], fill=cloud_col)
            return im
        if btype == "window_cloud":
            im = Image.new("RGB", (self.W, self.H), (195, 232, 212))
            dr = ImageDraw.Draw(im)
            for y in range(25, self.H, 70):
                for x in range(25, self.W, 70):
                    dr.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(170, 218, 196))
            dr.rounded_rectangle([70, 220, self.W - 70, 1440], radius=140, fill=(92, 108, 152), outline=(42, 52, 84), width=10)
            return im
        if btype == "swirl":
            sw = np.sin(self._dist * 16.0 - self._angle * 3.0 - t * 4.0) * 0.5 + 0.5
            rgb = np.array([98, 212, 218], dtype=np.float32) * sw[:, :, None] + np.array([185, 245, 245], dtype=np.float32) * (1.0 - sw[:, :, None])
            top_dark = np.clip(1.0 - (self._yy / (self.HH * 0.55)), 0.0, 1.0)[:, :, None]
            rgb = rgb * (1.0 - top_dark * 0.72) + np.array([14, 38, 66], dtype=np.float32) * (top_dark * 0.72)
            return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB").resize((self.W, self.H), Image.Resampling.BILINEAR)
        if btype == "speed_lines_h":
            im = Image.new("RGB", (self.W, self.H), (112, 198, 245))
            dr = ImageDraw.Draw(im)
            rng = np.random.RandomState(123)
            for i in range(48):
                y = int(rng.uniform(0, self.H))
                hl = int(rng.uniform(6, 26))
                sp = rng.uniform(1400, 2800)
                ln = int(rng.uniform(220, 620))
                x = int((rng.uniform(0, self.W * 2) - t * sp) % (self.W + ln)) - ln
                dr.rectangle([x, y, x + ln, y + hl], fill=(245, 252, 255) if i % 2 == 0 else (58, 138, 210))
            return im
        if btype == "galaxy":
            wave = np.sin(self._xx * 0.015 + t * 0.9) * np.cos(self._yy * 0.012 - t * 0.7) * 0.5 + 0.5
            rgb = np.array([196, 182, 252], dtype=np.float32) * (1 - wave[:, :, None]) + np.array([250, 212, 245], dtype=np.float32) * wave[:, :, None]
            glow = np.clip(1.0 - self._dist * 1.15, 0.0, 1.0)[:, :, None]
            rgb = rgb * (1 - glow * 0.35) + np.array([180, 224, 255], dtype=np.float32) * (glow * 0.35)
            im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB").resize((self.W, self.H), Image.Resampling.BILINEAR)
            self._draw_sparkles(im, t, count=26, seed=99, max_r=38)
            return im
        return Image.new("RGB", (self.W, self.H), (245, 245, 250))

    # ---------- LAYER & TEXT RENDERING ----------
    def _paste_sprite(self, canvas, im, cx, cy, target_w, sx=1.0, sy=1.0, angle=0.0, flip_x=False, opacity=1.0):
        if opacity <= 0.01 or target_w <= 2:
            return
        src = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if flip_x else im
        sc = target_w / src.width
        nw, nh = max(2, int(round(src.width * sc * sx))), max(2, int(round(src.height * sc * sy)))
        r = src.resize((nw, nh), Image.Resampling.LANCZOS)
        if abs(angle) > 0.2:
            r = r.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        if opacity < 0.99:
            r.putalpha(r.getchannel("A").point(lambda p: int(p * opacity)))
        canvas.paste(r, (int(round(cx - r.width / 2.0)), int(round(cy - r.height / 2.0))), r)

    def _paste_masked(self, canvas, im, cx, cy, target_w, progress, direction="bottom_to_top", feather=55):
        progress = max(0.0, min(1.0, progress))
        if progress <= 0.005:
            return
        sc = target_w / im.width
        nw, nh = max(2, int(round(im.width * sc))), max(2, int(round(im.height * sc)))
        r = im.resize((nw, nh), Image.Resampling.LANCZOS)
        if progress < 0.995:
            a_arr = np.array(r.getchannel("A"), dtype=np.float32)
            ys = np.arange(nh, dtype=np.float32)[:, None]
            if direction == "bottom_to_top":
                cut = nh * (1.0 - progress)
                mask = np.clip((ys - cut + feather) / max(1, feather), 0.0, 1.0)
            else:
                cut = nh * progress
                mask = np.clip((cut - ys + feather) / max(1, feather), 0.0, 1.0)
            r.putalpha(Image.fromarray((a_arr * mask).astype(np.uint8), mode="L"))
        canvas.paste(r, (int(round(cx - nw / 2.0)), int(round(cy - nh / 2.0))), r)

    def _draw_outlined_text(self, canvas, text, cx, cy, font, fill=(255, 255, 255), stroke_fill=(15, 15, 15), stroke_w=11, scale=1.0, angle=0.0):
        pad = stroke_w * 3 + 30
        bbox = font.getbbox(text, stroke_width=stroke_w)
        tw, th = bbox[2] - bbox[0] + pad * 2, bbox[3] - bbox[1] + pad * 2
        tmp = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill)
        if abs(scale - 1.0) > 0.01:
            tmp = tmp.resize((max(2, int(tw * scale)), max(2, int(th * scale))), Image.Resampling.LANCZOS)
        if abs(angle) > 0.2:
            tmp = tmp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
        canvas.paste(tmp, (int(round(cx - tmp.width / 2)), int(round(cy - tmp.height / 2))), tmp)

    def _render_layer(self, canvas, layer: dict, t: float, dt: float, scene_dur: float, vol: float, f: int):
        # Optional layer sub-time window
        l_start = layer.get("start")
        l_end = layer.get("end")
        if l_start is not None and t < l_start:
            return
        if l_end is not None and t >= l_end:
            return

        anim = layer.get("anim", "static")
        cx = float(layer.get("x", 0.5)) * self.W
        cy = float(layer.get("y", 0.5)) * self.H
        tw = float(layer.get("width", 600))
        base_ang = float(layer.get("angle", 0.0))
        flip_x = bool(layer.get("flip_x", False))

        if anim == "wipe_sequence":
            steps = layer.get("steps", [])
            active_idx = -1
            for i, st in enumerate(steps):
                if t >= float(st["start"]):
                    active_idx = i
            if active_idx < 0:
                return
            st = steps[active_idx]
            st_dt = t - float(st["start"])
            dur = float(st.get("dur", 0.7))
            mode = st.get("mode", "fade_pop")
            cur_im = self._get_sprite(st["src"])
            if active_idx > 0:
                prev_im = self._get_sprite(steps[active_idx - 1]["src"])
            else:
                prev_im = None

            if mode == "bob":
                pop = ease_out_back(min(1.0, st_dt / 0.30))
                self._paste_sprite(canvas, cur_im, cx, cy + math.sin(st_dt * 6.0) * 16, tw * pop, angle=base_ang)
            elif mode == "fade_pop":
                p = min(1.0, st_dt / max(0.1, dur))
                if prev_im:
                    self._paste_sprite(canvas, prev_im, cx, cy, tw, angle=base_ang)
                self._paste_sprite(canvas, cur_im, cx, cy, tw * (0.94 + 0.06 * ease_out_back(p)), opacity=min(1.0, p * 1.4), angle=base_ang)
            elif mode in ("wipe_up", "wipe_down", "brush_wipe"):
                p = min(1.0, st_dt / max(0.1, dur))
                if prev_im:
                    self._paste_sprite(canvas, prev_im, cx, cy, tw, angle=base_ang)
                direction = "bottom_to_top" if mode == "wipe_up" else "top_to_bottom"
                self._paste_masked(canvas, cur_im, cx, cy, tw, p, direction=direction, feather=60)
                if mode == "brush_wipe":
                    tool_src = st.get("tool_src")
                    if tool_src and p < 0.98:
                        tool_im = self._get_sprite(tool_src)
                        sweep_y = (cy - tw * 0.40) + p * (tw * 0.84)
                        b1x = cx - tw * 0.18 + math.sin(t * 22.0) * (tw * 0.24)
                        b2x = cx + tw * 0.18 + math.cos(t * 20.0) * (tw * 0.23)
                        self._paste_sprite(canvas, tool_im, b1x, sweep_y, tw * 0.33, angle=math.sin(t * 22.0) * 24 - 15)
                        self._paste_sprite(canvas, tool_im, b2x, sweep_y + 65, tw * 0.31, flip_x=True, angle=-math.cos(t * 20.0) * 24 + 15)
                    elif p >= 0.98:
                        self._draw_sparkles(canvas, t * 1.8, count=24, seed=88, max_r=42)
            else:
                self._paste_sprite(canvas, cur_im, cx, cy, tw, angle=base_ang)
            return

        src = layer["src"]
        v_bounce = 1.0 + 0.045 * min(1.0, vol) if vol > 0.15 else 1.0
        v_squash = 1.0 - 0.028 * min(1.0, vol) if vol > 0.15 else 1.0

        if anim == "talk":
            im = self._get_talk_sprite(src, vol, f)
            pop = ease_out_back(min(1.0, dt / 0.25)) if layer.get("pop", False) else 1.0
            self._paste_sprite(canvas, im, cx, cy, tw * pop, sx=v_squash, sy=v_bounce, angle=base_ang + math.sin(dt * 6.5) * 2.5, flip_x=flip_x)
        elif anim == "walk":
            im = self._get_sprite(src)
            phase = float(layer.get("phase", 0.0))
            step = abs(math.sin((dt + phase) * math.pi / 0.38))
            tilt = math.sin((dt + phase) * math.pi / 0.38) * 3.8
            self._paste_sprite(canvas, im, cx, cy - step * 46, tw, angle=base_ang + tilt, flip_x=flip_x)
        elif anim == "pop_in":
            im = self._get_sprite(src)
            pop = ease_out_back(min(1.0, dt / 0.35))
            self._paste_sprite(canvas, im, cx, cy, tw * pop, angle=base_ang + math.sin(dt * 4) * 3.0, flip_x=flip_x)
        elif anim == "shake":
            im = self._get_sprite(src)
            amp = float(layer.get("intensity", 14))
            jx, jy = math.sin(dt * 55) * amp, math.cos(dt * 48) * (amp * 0.72)
            self._paste_sprite(canvas, im, cx + jx, cy + jy, tw, sx=1.0 + 0.035 * math.sin(dt * 28), sy=1.0 - 0.035 * math.sin(dt * 28), angle=base_ang, flip_x=flip_x)
        elif anim == "zoom_in":
            im = self._get_sprite(src)
            ze = float(layer.get("zoom_end", 1.15))
            sc = 1.0 + (ze - 1.0) * min(1.0, dt / max(0.1, scene_dur))
            self._paste_sprite(canvas, im, cx, cy, tw * sc, angle=base_ang + math.sin(dt * 4) * 2.5, flip_x=flip_x)
        elif anim == "jiggle":
            im = self._get_sprite(src)
            wx, wy = math.sin(dt * 42) * 16, abs(math.sin(dt * 24)) * -20
            self._paste_sprite(canvas, im, cx + wx, cy + wy, tw, angle=base_ang + math.sin(dt * 30) * 7, flip_x=flip_x)
        elif anim == "fly_out":
            im = self._get_sprite(src)
            fly = min(1.0, dt / max(0.2, scene_dur))
            self._paste_sprite(canvas, im, cx - fly * 340, cy - fly * 520, max(80, tw * (1.0 - fly * 0.75)), angle=base_ang + fly * 240, flip_x=flip_x)
        elif anim == "sparkle":
            im = self._get_sprite(src)
            self._paste_sprite(canvas, im, cx, cy, tw, sy=1.0 + 0.015 * math.sin(t * 4), angle=base_ang, flip_x=flip_x)
            self._draw_sparkles(canvas, t, count=14, seed=21, max_r=30, area=(max(40, int(cx - tw * 0.45)), max(40, int(cy - tw * 0.35)), min(self.W - 40, int(cx + tw * 0.45)), min(self.H - 40, int(cy + tw * 0.35))))
        else:
            im = self._get_sprite(src)
            self._paste_sprite(canvas, im, cx, cy, tw, angle=base_ang, flip_x=flip_x)

    def _render_banner(self, canvas, banner: dict, dt: float):
        text = banner.get("text", "")
        if not text:
            return
        style = banner.get("style", "tilt_title")
        cy = float(banner.get("y", 0.15)) * self.H
        pop = ease_out_back(min(1.0, dt / 0.30))
        if style == "tilt_title":
            self._draw_outlined_text(canvas, text, self.W * 0.50, cy, self.font_title, fill=(138, 62, 18), stroke_fill=(255, 255, 255), stroke_w=16, scale=pop, angle=-5)
        elif style == "price_gold":
            shk = math.sin(dt * 45) * 8 if dt < 0.25 else 0
            self._draw_outlined_text(canvas, text, self.W * 0.50 + shk, cy, self.font_price, fill=(255, 218, 48), stroke_fill=(255, 255, 255), stroke_w=28, scale=pop)
            self._draw_outlined_text(canvas, text, self.W * 0.50 + shk, cy, self.font_price, fill=(255, 218, 48), stroke_fill=(45, 22, 8), stroke_w=16, scale=pop)
        elif style == "price_blue":
            self._draw_outlined_text(canvas, text, self.W * 0.50, cy, self.font_price, fill=(135, 235, 255), stroke_fill=(18, 45, 95), stroke_w=20, scale=pop, angle=-4)

    def _draw_subtitle(self, canvas, t: float):
        for sub in self.subtitles:
            s0, s1 = float(sub["start"]), float(sub["end"])
            if s0 <= t < s1:
                dt = t - s0
                if dt < 0.07:
                    sc = 0.88 + 0.17 * (dt / 0.07)
                elif dt < 0.14:
                    sc = 1.05 - 0.05 * ((dt - 0.07) / 0.07)
                else:
                    sc = 1.0
                self._draw_outlined_text(canvas, sub["text"], self.W // 2, int(self.H * 0.773), self.font_sub, fill=(255, 255, 255), stroke_fill=(12, 12, 12), stroke_w=11, scale=sc)
                break

    def render_frame(self, f: int) -> Image.Image:
        t = f / self.FPS
        vol = float(self.vols[min(f, len(self.vols) - 1)])

        active = None
        for sc in self.scenes:
            if float(sc["start"]) <= t < float(sc["end"]):
                active = sc
                break
        if active is None and self.scenes:
            active = self.scenes[-1]

        if active is None:
            canvas = Image.new("RGB", (self.W, self.H), (240, 240, 245))
        else:
            s0, s1 = float(active["start"]), float(active["end"])
            dt, sdur = t - s0, max(0.05, s1 - s0)
            canvas = self._render_bg(active.get("bg", {}), t, dt)
            for layer in active.get("layers", []):
                self._render_layer(canvas, layer, t, dt, sdur, vol, f)
            if "banner" in active:
                self._render_banner(canvas, active["banner"], dt)
            if active.get("show_watermark", False) and self.watermark:
                pop = ease_out_back(min(1.0, dt / 0.30))
                self._draw_outlined_text(canvas, self.watermark, self.W * 0.77, self.H * 0.91, self.font_wm, fill=(255, 226, 92), stroke_fill=(135, 58, 22), stroke_w=8, scale=pop)

        self._draw_subtitle(canvas, t)
        return canvas

    def render_preview(self, out_path: str):
        stamps = []
        for sc in self.scenes:
            s0, s1 = float(sc["start"]), float(sc["end"])
            stamps.append((s0 + s1) / 2.0)
        if not stamps:
            stamps = [0.5]
        cols = min(5, len(stamps))
        rows = (len(stamps) + cols - 1) // cols
        cw, ch = 324, 576
        sheet = Image.new("RGB", (cols * cw, rows * ch), (18, 18, 18))
        dr = ImageDraw.Draw(sheet)
        for idx, ts in enumerate(stamps):
            f = min(self.total_frames - 1, max(0, int(round(ts * self.FPS))))
            im = self.render_frame(f).resize((cw, ch), Image.Resampling.LANCZOS)
            r, c = divmod(idx, cols)
            sheet.paste(im, (c * cw, r * ch))
            dr.rectangle([c * cw + 6, r * ch + 6, c * cw + 92, r * ch + 34], fill=(0, 0, 0))
            dr.text((c * cw + 10, r * ch + 10), f"{ts:05.2f}s", fill=(255, 235, 60))
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        sheet.save(out_path, quality=88)
        print(f"Saved scene preview QA grid ({len(stamps)} scenes): {out_path}")

    def render_mp4(self, out_path: str):
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        cmd = [
            "ffmpeg", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-s", f"{self.W}x{self.H}", "-pix_fmt", "rgb24", "-r", str(self.FPS),
            "-i", "-",
            "-i", self.audio_path,
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            out_path,
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for f in range(self.total_frames):
            proc.stdin.write(self.render_frame(f).tobytes())
            if (f + 1) % 150 == 0 or f == self.total_frames - 1:
                print(f"Rendered {f + 1}/{self.total_frames} frames ({(f + 1) / self.total_frames * 100:.1f}%)", flush=True)
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")
        print(f"SUCCESS! Rendered final MP4: {out_path}")


def main():
    parser = argparse.ArgumentParser(description="Generic JSON-driven Light Comic video renderer.")
    parser.add_argument("--timeline", required=True, help="Path to timeline.json")
    parser.add_argument("--mode", choices=["preview", "render"], default="preview", help="preview (fast QA grid) or render (full MP4)")
    parser.add_argument("--out", required=True, help="Output path (.jpg for preview, .mp4 for render)")
    parser.add_argument("--font", default="", help="Optional custom TTF/TTC Chinese bold font path")
    args = parser.parse_args()

    renderer = LightComicRenderer(args.timeline, font_path=args.font)
    if args.mode == "preview":
        renderer.render_preview(args.out)
    else:
        renderer.render_mp4(args.out)


if __name__ == "__main__":
    main()
