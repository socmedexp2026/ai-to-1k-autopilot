"""Cross-platform branded renderer for @ai.to.1k (4:5 Carousels + 9:16 Reels with audio).
Works identically on GitHub Actions Ubuntu runners and Windows.
"""

import math
import os
import struct
import subprocess
import textwrap
import wave
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

# Brand Palette
BG_DARK = (10, 13, 18)
GRID_LINE = (22, 30, 42)
WHITE = (244, 247, 250)
SLATE = (148, 160, 178)
MINT = (0, 245, 160)
CYAN = (0, 217, 245)
CORAL = (255, 86, 112)
CARD_BG = (16, 22, 32, 225)
CARD_BORDER = (45, 58, 78, 200)


def find_font(bold=False, mono=False, size=48):
    if mono:
        names = [
            "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf",
            "LiberationMono-Bold.ttf" if bold else "LiberationMono-Regular.ttf",
            "consolab.ttf" if bold else "consola.ttf",
        ]
    else:
        names = [
            "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
            "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf",
            "segoeuib.ttf" if bold else "segoeui.ttf",
            "arialbd.ttf" if bold else "arial.ttf",
        ]
    dirs = [
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/liberation",
        "/usr/share/fonts/truetype/freefont",
        "/usr/share/fonts",
        r"C:\Windows\Fonts",
    ]
    for name in names:
        for d in dirs:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease_out(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def rgba(color, alpha_mult=1.0):
    base_a = color[3] if len(color) == 4 else 255
    return (color[0], color[1], color[2], int(clamp(alpha_mult) * base_a))


def make_dark_tech_canvas(w, h, glow_top=True):
    """Procedural obsidian dark-tech grid with mint-cyan ambient glow."""
    img = Image.new("RGB", (w, h), BG_DARK)
    px = img.load()

    # Radial ambient glow (fast downscaled render then smooth upscale)
    gw, gh = w // 8, h // 8
    glow = Image.new("RGB", (gw, gh), BG_DARK)
    gpx = glow.load()
    for y in range(gh):
        ny = y / gh
        for x in range(gw):
            nx = x / gw
            # Top-right mint glow
            d1 = math.hypot((nx - 0.92) * 1.1, (ny - (0.08 if glow_top else 0.85)) * 1.3)
            m1 = max(0.0, 1.0 - d1 * 1.45) ** 2.2
            # Bottom-left cyan glow
            d2 = math.hypot((nx - 0.12) * 1.1, (ny - 0.92) * 1.3)
            m2 = max(0.0, 1.0 - d2 * 1.45) ** 2.2
            r = int(BG_DARK[0] + m1 * 0 + m2 * 0)
            g = int(BG_DARK[1] + m1 * 88 + m2 * 56)
            b = int(BG_DARK[2] + m1 * 62 + m2 * 82)
            gpx[x, y] = (min(255, r), min(255, g), min(255, b))

    img = glow.resize((w, h), Image.Resampling.BICUBIC)
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle tech grid
    step = 72
    for gx in range(0, w, step):
        draw.line([(gx, 0), (gx, h)], fill=(255, 255, 255, 11), width=1)
    for gy in range(0, h, step):
        draw.line([(0, gy), (w, gy)], fill=(255, 255, 255, 11), width=1)
    return img


def wrap_lines(text, max_chars):
    lines = []
    for para in str(text).split("\n"):
        wrapped = textwrap.wrap(para.strip(), width=max_chars) or [""]
        lines.extend(wrapped)
    return lines


def draw_progress_bar(draw, x0, x1, y, followers, goal, f_mono):
    pct = clamp(followers / max(1, goal))
    draw.text((x0, y - 38), "FOLLOWERS", font=f_mono, fill=SLATE)
    lbl = f"{followers:,} / {goal:,}"
    bbox = draw.textbbox((0, 0), lbl, font=f_mono)
    draw.text((x1 - (bbox[2] - bbox[0]), y - 38), lbl, font=f_mono, fill=MINT)
    draw.rounded_rectangle([x0, y, x1, y + 14], radius=7, fill=(24, 32, 46, 230))
    fill_w = max(16, int((x1 - x0) * pct))
    draw.rounded_rectangle([x0, y, x0 + fill_w, y + 14], radius=7, fill=MINT)


def render_carousel(day_num, followers, goal, slides, out_dir):
    """Render 4 portrait 1080x1350 (4:5) JPEG slides."""
    os.makedirs(out_dir, exist_ok=True)
    w, h = 1080, 1350
    f_mono_sm = find_font(bold=True, mono=True, size=28)
    f_mono_xs = find_font(bold=True, mono=True, size=24)
    f_h1 = find_font(bold=True, size=74)
    f_h2 = find_font(bold=True, size=44)
    f_body = find_font(bold=False, size=34)

    paths = []
    total = len(slides)
    for idx, slide in enumerate(slides, start=1):
        base = make_dark_tech_canvas(w, h, glow_top=(idx % 2 == 1)).convert("RGBA")
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)

        # Header HUD
        draw.text((90, 82), "AI -> 1K CHALLENGE", font=f_mono_sm, fill=SLATE)
        badge_txt = f"DAY {day_num:02d}" if idx == 1 else f"{idx:02d} / {total:02d}"
        bb = draw.textbbox((0, 0), badge_txt, font=f_mono_sm)
        bw = bb[2] - bb[0]
        draw.rounded_rectangle(
            [w - 90 - bw - 44, 72, w - 90, 122],
            radius=25,
            fill=(0, 245, 160, 22),
            outline=MINT,
            width=2,
        )
        draw.text((w - 90 - bw - 22, 82), badge_txt, font=f_mono_sm, fill=MINT)

        # Kicker
        kicker = slide.get("kicker", f"LOG {day_num:02d}").upper()
        draw.text((90, 210), kicker, font=f_mono_sm, fill=MINT)

        # Headline
        y = 270
        for line in wrap_lines(slide.get("headline", ""), 18)[:4]:
            draw.text((90, y), line, font=f_h1, fill=WHITE)
            y += 88

        # Bullet cards or callout box
        bullets = slide.get("bullets", [])
        body = slide.get("body", "")
        y += 30
        if bullets:
            for b_idx, item in enumerate(bullets[:4], start=1):
                card_h = 132
                draw.rounded_rectangle(
                    [90, y, w - 90, y + card_h],
                    radius=22,
                    fill=CARD_BG,
                    outline=MINT if b_idx == len(bullets) and idx == total else CARD_BORDER,
                    width=2,
                )
                # Number pill
                draw.rounded_rectangle(
                    [118, y + 32, 186, y + 100],
                    radius=14,
                    fill=(0, 245, 160, 28),
                    outline=MINT,
                    width=2,
                )
                draw.text((134, y + 49), f"{b_idx:02d}", font=f_mono_sm, fill=MINT)
                b_lines = wrap_lines(item, 32)[:2]
                ty = y + (44 if len(b_lines) == 1 else 26)
                for bl in b_lines:
                    draw.text((216, ty), bl, font=f_body, fill=WHITE)
                    ty += 44
                y += card_h + 22
        elif body:
            b_lines = wrap_lines(body, 34)[:6]
            box_h = max(210, len(b_lines) * 48 + 70)
            draw.rounded_rectangle(
                [90, y, w - 90, y + box_h],
                radius=26,
                fill=CARD_BG,
                outline=MINT if idx == total else CARD_BORDER,
                width=3 if idx == total else 2,
            )
            ty = y + 38
            for bl in b_lines:
                draw.text((130, ty), bl, font=f_h2 if len(b_lines) <= 3 else f_body, fill=WHITE)
                ty += 52 if len(b_lines) <= 3 else 46

        # Footer progress bar & swipe cue
        draw_progress_bar(draw, 90, w - 90, h - 145, followers, goal, f_mono_xs)
        footer_cue = "FOLLOW FOR NEXT DAY ->" if idx == total else "SWIPE ->"
        fb = draw.textbbox((0, 0), footer_cue, font=f_mono_sm)
        draw.text((w - 90 - (fb[2] - fb[0]), h - 85), footer_cue, font=f_mono_sm, fill=MINT)

        out_path = os.path.join(out_dir, f"slide-{idx:02d}.jpg")
        Image.alpha_composite(base, layer).convert("RGB").save(out_path, "JPEG", quality=92)
        paths.append(out_path)

    return paths


def _generate_audio(wav_path, duration, hit_times):
    sr = 44100
    n_samples = int(sr * duration)
    beat_interval = 0.5
    samples = bytearray()
    for i in range(n_samples):
        t = i / sr
        env = 1.0
        if t < 0.15:
            env = t / 0.15
        elif t > duration - 0.35:
            env = max(0.0, (duration - t) / 0.35)

        lfo = 0.5 + 0.5 * math.sin(2.0 * math.pi * 0.5 * t)
        pad = (
            0.22 * math.sin(2.0 * math.pi * 55.0 * t)
            + 0.14 * math.sin(2.0 * math.pi * 110.0 * t)
            + 0.08 * lfo * math.sin(2.0 * math.pi * 164.81 * t)
        )
        bt = t % beat_interval
        kick = 0.0
        if bt < 0.18:
            k_env = math.exp(-bt * 24.0)
            k_freq = 120.0 * math.exp(-bt * 28.0) + 42.0
            kick = 0.32 * k_env * math.sin(2.0 * math.pi * k_freq * bt)

        hit = 0.0
        for ht0 in hit_times:
            dt = t - ht0
            if 0.0 <= dt < 0.25:
                c_env = math.exp(-dt * 16.0)
                hit += 0.22 * c_env * math.sin(2.0 * math.pi * 440.0 * dt)

        val = max(-0.98, min(0.98, (pad + kick + hit) * env * 0.72))
        s16 = int(val * 32767)
        samples += struct.pack("<hh", s16, s16)

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(samples))


def render_reel(day_num, followers, goal, scenes, out_dir, scene_len=2.4):
    """Render a snappy vertical 1080x1920 (9:16) H.264/AAC Reel MP4 + cover JPEG."""
    os.makedirs(out_dir, exist_ok=True)
    w, h = 1080, 1920
    fps = 30
    scene_len = max(1.5, min(5.0, float(scene_len)))
    scenes = scenes[:5]
    duration = len(scenes) * scene_len
    total_frames = int(fps * duration)

    mp4_path = os.path.join(out_dir, f"day-{day_num:02d}-reel.mp4")
    cover_path = os.path.join(out_dir, f"day-{day_num:02d}-cover.jpg")
    wav_path = os.path.join(out_dir, "tmp_audio.wav")

    hit_times = [i * scene_len + 0.05 for i in range(len(scenes))]
    _generate_audio(wav_path, duration, hit_times)

    base_bg = make_dark_tech_canvas(w, h, glow_top=True).convert("RGBA")
    f_mono_sm = find_font(bold=True, mono=True, size=30)
    f_mono_xs = find_font(bold=True, mono=True, size=26)
    f_h1 = find_font(bold=True, size=82)
    f_body = find_font(bold=False, size=44)

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{w}x{h}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-i", wav_path,
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "21",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        mp4_path,
    ]

    cover_frame_idx = int(1.0 * fps)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for idx in range(total_frames):
            t = idx / fps
            s_idx = min(len(scenes) - 1, int(t // scene_len))
            st = t - s_idx * scene_len
            sc = scenes[s_idx]

            a_in = ease_out(clamp(st / 0.28))
            a_out = ease_out(clamp((scene_len - st) / 0.22))
            alpha = a_in * a_out
            slide_y = int((1.0 - a_in) * 48)

            frame = base_bg.copy()
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(layer)

            # Animated scanner line
            scan_y = int((t * 140) % h)
            draw.line([(0, scan_y), (w, scan_y)], fill=(0, 245, 160, 16), width=2)

            # Top HUD (Reels safe zone)
            draw.text((86, 158), "AI -> 1K CHALLENGE", font=f_mono_sm, fill=rgba(SLATE, 0.92))
            draw.rounded_rectangle(
                [778, 148, 974, 198],
                radius=25,
                fill=(0, 245, 160, 24),
                outline=MINT,
                width=2,
            )
            draw.text((820, 158), f"DAY {day_num:02d}", font=f_mono_sm, fill=MINT)

            # Scene content (centered in Instagram Reels safe area)
            kicker = sc.get("kicker", f"DAY {day_num:02d}").upper()
            kb = draw.textbbox((0, 0), kicker, font=f_mono_sm)
            kw = kb[2] - kb[0]
            draw.rounded_rectangle(
                [w // 2 - kw // 2 - 30, 500 + slide_y, w // 2 + kw // 2 + 30, 554 + slide_y],
                radius=27,
                fill=rgba((0, 245, 160, 26), alpha),
                outline=rgba(MINT, alpha),
                width=2,
            )
            draw.text((w // 2 - kw // 2, 510 + slide_y), kicker, font=f_mono_sm, fill=rgba(MINT, alpha))

            y = 620 + slide_y
            for l_i, line in enumerate(wrap_lines(sc.get("headline", ""), 16)[:4]):
                lb = draw.textbbox((0, 0), line, font=f_h1)
                lw = lb[2] - lb[0]
                col = MINT if (s_idx == 0 and l_i == 0) or (s_idx == len(scenes) - 1 and l_i == 0) else WHITE
                draw.text((w // 2 - lw // 2, y), line, font=f_h1, fill=rgba(col, alpha))
                y += 96

            sub = sc.get("subtext", "")
            if sub:
                y += 30
                sub_lines = wrap_lines(sub, 30)[:3]
                box_h = len(sub_lines) * 58 + 64
                draw.rounded_rectangle(
                    [96, y, w - 96, y + box_h],
                    radius=26,
                    fill=rgba(CARD_BG, alpha),
                    outline=rgba(CYAN if s_idx % 2 else MINT, alpha * 0.8),
                    width=2,
                )
                sy = y + 32
                for sl in sub_lines:
                    sb = draw.textbbox((0, 0), sl, font=f_body)
                    sw = sb[2] - sb[0]
                    draw.text((w // 2 - sw // 2, sy), sl, font=f_body, fill=rgba(WHITE, alpha))
                    sy += 58

            # Bottom safe-zone progress bar
            draw_progress_bar(draw, 86, 940, 1485, followers, goal, f_mono_xs)

            out_img = Image.alpha_composite(frame, layer).convert("RGB")
            if idx == cover_frame_idx:
                out_img.save(cover_path, "JPEG", quality=92)
            proc.stdin.write(out_img.tobytes())
    finally:
        proc.stdin.close()

    stderr = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if os.path.exists(wav_path):
        os.remove(wav_path)
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed ({ret}): {stderr[-1000:]}")

    return mp4_path, cover_path
