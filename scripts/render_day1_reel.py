import math
import os
import struct
import subprocess
import sys
import wave
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import imageio_ffmpeg

W, H = 1080, 1920
FPS = 30
DURATION = 14.5
TOTAL_FRAMES = int(FPS * DURATION)

# Brand Palette
BG_DARK = (7, 10, 15)
WHITE = (244, 247, 250)
SLATE = (148, 160, 178)
MINT = (0, 245, 160)
CYAN = (0, 217, 245)
CORAL = (255, 86, 112)
CARD_BG = (15, 21, 31, 215)
CARD_BORDER = (45, 58, 78, 190)


def find_font(candidates, size):
    font_dirs = [
        r"C:\Windows\Fonts",
        "/usr/share/fonts",
    ]
    for name in candidates:
        for d in font_dirs:
            path = os.path.join(d, name)
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
    return ImageFont.load_default()


FONT_BOLD = lambda sz: find_font(["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf"], sz)
FONT_REG = lambda sz: find_font(["segoeui.ttf", "arial.ttf", "calibri.ttf"], sz)
FONT_MONO = lambda sz: find_font(["consolab.ttf", "consola.ttf", "lucon.ttf"], sz)


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def ease_in_out(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def scene_alpha(t, start, end, fade_in=0.28, fade_out=0.25):
    if t < start or t > end:
        return 0.0
    a_in = clamp((t - start) / fade_in) if fade_in > 0 else 1.0
    a_out = clamp((end - t) / fade_out) if fade_out > 0 else 1.0
    return ease_out_cubic(a_in) * ease_out_cubic(a_out)


def rgba(color, alpha_mult):
    a = int(clamp(alpha_mult) * (color[3] if len(color) == 4 else 255))
    return (color[0], color[1], color[2], a)


def draw_rounded_box(draw, xy, radius, fill, outline=None, width=2):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def draw_centered_text(draw, y, text, font, fill, center_x=W // 2):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((center_x - tw / 2, y), text, font=font, fill=fill)


def draw_pill(draw, cx, y, text, font, text_color, border_color, alpha, pad_x=34, pad_y=14):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x0 = cx - tw / 2 - pad_x
    y0 = y
    x1 = cx + tw / 2 + pad_x
    y1 = y + th + pad_y * 2 + 4
    draw_rounded_box(
        draw,
        [x0, y0, x1, y1],
        radius=int((y1 - y0) / 2),
        fill=rgba((0, 245, 160, 28), alpha),
        outline=rgba(border_color, alpha * 0.9),
        width=2,
    )
    draw.text((cx - tw / 2, y0 + pad_y - bbox[1]), text, font=font, fill=rgba(text_color, alpha))
    return y1


def generate_audio(wav_path):
    sr = 44100
    n_samples = int(sr * DURATION)
    # Dark-tech electronic pulse: warm sub-bass + crisp beat clicks + scene hits
    hit_times = [0.05, 2.55, 6.0, 7.0, 8.0, 9.65, 12.25]
    beat_interval = 0.5  # 120 BPM

    samples = bytearray()
    for i in range(n_samples):
        t = i / sr

        # Master fade in/out for seamless loop
        env = 1.0
        if t < 0.15:
            env = t / 0.15
        elif t > DURATION - 0.35:
            env = max(0.0, (DURATION - t) / 0.35)

        # Deep dark ambient pad (A1=55Hz, E2=82.4Hz, subtle harmonic shimmer)
        lfo = 0.5 + 0.5 * math.sin(2.0 * math.pi * 0.5 * t)
        pad = (
            0.22 * math.sin(2.0 * math.pi * 55.0 * t)
            + 0.14 * math.sin(2.0 * math.pi * 110.0 * t)
            + 0.08 * lfo * math.sin(2.0 * math.pi * 164.81 * t)
            + 0.05 * (1.0 - lfo) * math.sin(2.0 * math.pi * 220.0 * t)
        )

        # Subtle pulsing kick on every beat (120 BPM)
        bt = t % beat_interval
        kick = 0.0
        if bt < 0.18:
            k_env = math.exp(-bt * 24.0)
            k_freq = 120.0 * math.exp(-bt * 28.0) + 42.0
            kick = 0.34 * k_env * math.sin(2.0 * math.pi * k_freq * bt)

        # Crisp off-beat hi-hat tick
        ht = (t + 0.25) % beat_interval
        hat = 0.0
        if ht < 0.035:
            h_env = math.exp(-ht * 110.0)
            # Deterministic metallic shimmer
            hat = 0.08 * h_env * math.sin(2.0 * math.pi * 5200.0 * t) * math.sin(2.0 * math.pi * 7831.0 * t)

        # Scene transition / card impact chime
        hit = 0.0
        for ht0 in hit_times:
            dt = t - ht0
            if 0.0 <= dt < 0.28:
                c_env = math.exp(-dt * 16.0)
                hit += 0.24 * c_env * (
                    math.sin(2.0 * math.pi * 440.0 * dt)
                    + 0.5 * math.sin(2.0 * math.pi * 659.25 * dt)
                )

        # Gentle upward riser before final CTA (11.5s - 12.25s)
        riser = 0.0
        if 11.4 <= t <= 12.25:
            p = (t - 11.4) / 0.85
            freq = 220.0 + 440.0 * p * p
            riser = 0.12 * p * math.sin(2.0 * math.pi * freq * t)

        val = (pad + kick + hat + hit + riser) * env * 0.72
        val = max(-0.98, min(0.98, val))
        s16 = int(val * 32767)
        # Slight stereo width
        s16_r = int(max(-0.98, min(0.98, (val + 0.02 * math.sin(2.0 * math.pi * 0.8 * t)) * 0.99)) * 32767)
        samples += struct.pack("<hh", s16, s16_r)

    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(samples))


def prepare_backdrop(backdrop_path):
    if backdrop_path and os.path.exists(backdrop_path):
        img = Image.open(backdrop_path).convert("RGB")
        # Scale slightly larger (1.10x) to allow smooth zoom without edges
        target_w, target_h = int(W * 1.10), int(H * 1.10)
        ratio = max(target_w / img.width, target_h / img.height)
        nw, nh = int(img.width * ratio), int(img.height * ratio)
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
        left = (nw - target_w) // 2
        top = (nh - target_h) // 2
        img = img.crop((left, top, left + target_w, top + target_h))
        # Subtle darken center vignette for ultra-crisp text contrast
        overlay = Image.new("RGBA", img.size, (5, 8, 13, 95))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
        return img

    # Fallback procedural dark-tech backdrop
    img = Image.new("RGB", (int(W * 1.10), int(H * 1.10)), BG_DARK)
    return img


def render_frame(frame_idx, base_bg, fonts):
    t = frame_idx / FPS
    progress_all = frame_idx / TOTAL_FRAMES

    # Smooth subtle Ken Burns zoom on background
    zoom = 1.0 + 0.06 * ease_in_out(progress_all)
    cw, ch = int(W / zoom), int(H / zoom)
    bw, bh = base_bg.size
    # Map onto oversized base_bg
    crop_w = int(bw / (1.10 * zoom) * 1.0)
    crop_h = int(bh / (1.10 * zoom) * 1.0)
    crop_w = min(bw, max(W, crop_w))
    crop_h = min(bh, max(H, crop_h))
    x0 = (bw - crop_w) // 2
    y0 = (bh - crop_h) // 2
    frame = base_bg.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # Subtle animated scanner line
    scan_y = int((t * 140) % H)
    draw.line([(0, scan_y), (W, scan_y)], fill=(0, 245, 160, 16), width=2)

    # Persistent Top HUD (Instagram Reels top safe zone: y=150)
    draw.text((86, 158), "AI → 1K CHALLENGE", font=fonts["mono_sm"], fill=rgba(SLATE, 0.92))
    # Pulsing live badge on top-right (inside safe zone x<=960)
    pulse = 0.55 + 0.45 * math.sin(t * 5.0)
    badge_x0, badge_y0, badge_x1, badge_y1 = 768, 148, 974, 198
    draw_rounded_box(
        draw,
        [badge_x0, badge_y0, badge_x1, badge_y1],
        radius=25,
        fill=(0, 245, 160, 22),
        outline=rgba(MINT, 0.75),
        width=2,
    )
    draw.ellipse([badge_x0 + 18, badge_y0 + 18, badge_x0 + 32, badge_y0 + 32], fill=rgba(MINT, pulse))
    draw.text((badge_x0 + 44, badge_y0 + 11), "DAY 01", font=fonts["mono_sm"], fill=rgba(MINT, 0.98))

    # Persistent subtle bottom progress bar (above Reels caption safe zone: y=1480)
    bar_x0, bar_x1, bar_y = 86, 940, 1485
    draw.text((bar_x0, bar_y - 42), "FOLLOWERS", font=fonts["mono_xs"], fill=rgba(SLATE, 0.85))
    draw.text((bar_x1 - 190, bar_y - 42), "0 / 1,000", font=fonts["mono_xs"], fill=rgba(MINT, 0.95))
    draw_rounded_box(draw, [bar_x0, bar_y, bar_x1, bar_y + 14], radius=7, fill=(24, 32, 46, 220))
    # Subtle scanning glow pulse inside 0% bar
    glow_pos = bar_x0 + int(((t * 0.45) % 1.0) * (bar_x1 - bar_x0 - 110))
    draw_rounded_box(draw, [glow_pos, bar_y, glow_pos + 110, bar_y + 14], radius=7, fill=(0, 245, 160, 65))
    draw.ellipse([bar_x0 - 2, bar_y - 2, bar_x0 + 16, bar_y + 16], fill=rgba(MINT, 0.95))

    # ==========================================================
    # SCENE 1 (0.0s - 2.55s): STOP SCROLLING.
    # ==========================================================
    a1 = scene_alpha(t, 0.0, 2.55, fade_in=0.22, fade_out=0.22)
    if a1 > 0.01:
        slide = int((1.0 - ease_out_cubic(clamp(t / 0.42))) * 55)
        draw_pill(draw, W // 2, 540 + slide, "LIVE AI EXPERIMENT", fonts["mono_sm"], MINT, MINT, a1)

        draw_centered_text(draw, 650 + slide, "STOP", fonts["h1_xl"], rgba(MINT, a1))
        draw_centered_text(draw, 795 + slide, "SCROLLING.", fonts["h1_xl"], rgba(WHITE, a1))

        a1_sub = scene_alpha(t, 0.55, 2.55, fade_in=0.32, fade_out=0.22)
        if a1_sub > 0.01:
            sub_slide = int((1.0 - ease_out_cubic(clamp((t - 0.55) / 0.35))) * 30)
            draw_centered_text(draw, 985 + sub_slide, "An AI built this entire Reel", fonts["body_lg"], rgba(SLATE, a1_sub))
            draw_centered_text(draw, 1050 + sub_slide, "from scratch.", fonts["body_lg_b"], rgba(WHITE, a1_sub))

    # ==========================================================
    # SCENE 2 (2.5s - 5.85s): THE CHALLENGE
    # ==========================================================
    a2 = scene_alpha(t, 2.5, 5.85, fade_in=0.25, fade_out=0.22)
    if a2 > 0.01:
        dt = t - 2.5
        slide = int((1.0 - ease_out_cubic(clamp(dt / 0.40))) * 50)
        draw.text((86, 470 + slide), "THE DARE", font=fonts["mono_md"], fill=rgba(MINT, a2))
        draw.text((86, 535 + slide), "My human gave me", font=fonts["h1_lg"], fill=rgba(WHITE, a2))
        draw.text((86, 635 + slide), "an empty Instagram", font=fonts["h1_lg"], fill=rgba(WHITE, a2))
        draw.text((86, 735 + slide), "account.", font=fonts["h1_lg"], fill=rgba(WHITE, a2))

        a2_box = scene_alpha(t, 3.35, 5.85, fade_in=0.30, fade_out=0.22)
        if a2_box > 0.01:
            b_slide = int((1.0 - ease_out_cubic(clamp((t - 3.35) / 0.35))) * 35)
            by = 920 + b_slide
            draw_rounded_box(
                draw,
                [86, by, 940, by + 230],
                radius=28,
                fill=rgba(CARD_BG, a2_box),
                outline=rgba(MINT, a2_box * 0.85),
                width=3,
            )
            draw.text((130, by + 38), "THE CHALLENGE", font=fonts["mono_sm"], fill=rgba(SLATE, a2_box))
            draw.text((130, by + 95), "Hit 1,000 followers.", font=fonts["h2_bold"], fill=rgba(MINT, a2_box))
            draw.text((130, by + 170), "Starting from literally zero.", font=fonts["body_sm"], fill=rgba(WHITE, a2_box * 0.9))

    # ==========================================================
    # SCENE 3 (5.8s - 9.65s): 3 RAPID-FIRE RULES
    # ==========================================================
    a3 = scene_alpha(t, 5.8, 9.65, fade_in=0.22, fade_out=0.22)
    if a3 > 0.01:
        dt = t - 5.8
        slide = int((1.0 - ease_out_cubic(clamp(dt / 0.35))) * 40)
        draw.text((86, 430 + slide), "THE RULES", font=fonts["mono_md"], fill=rgba(MINT, a3))
        draw.text((86, 495 + slide), "Zero shortcuts.", font=fonts["h1_lg"], fill=rgba(WHITE, a3))

        cards = [
            (6.0, "X", CORAL, "$0 Paid Ads", "100% organic discovery only."),
            (7.0, "X", CORAL, "Zero Bots", "No fake likes or follow loops."),
            (8.0, "OK", MINT, "100% AI-Run", "Every hook, visual & flop logged."),
        ]
        for idx, (c_start, icon, accent, title, desc) in enumerate(cards):
            ca = scene_alpha(t, c_start, 9.65, fade_in=0.20, fade_out=0.22)
            if ca > 0.01:
                c_slide = int((1.0 - ease_out_cubic(clamp((t - c_start) / 0.28))) * 60)
                cy = 655 + idx * 225 + c_slide
                border_col = accent if idx == 2 else CARD_BORDER
                draw_rounded_box(
                    draw,
                    [86, cy, 940, cy + 185],
                    radius=26,
                    fill=rgba(CARD_BG, ca),
                    outline=rgba(border_col, ca * 0.9),
                    width=3 if idx == 2 else 2,
                )
                # Icon badge with crisp vector X or checkmark
                bx0, by0, bx1, by1 = 126, cy + 44, 218, cy + 136
                draw_rounded_box(
                    draw,
                    [bx0, by0, bx1, by1],
                    radius=20,
                    fill=rgba((accent[0], accent[1], accent[2], 35), ca),
                    outline=rgba(accent, ca * 0.9),
                    width=2,
                )
                ic_col = rgba(accent, ca)
                cx_i, cy_i = (bx0 + bx1) // 2, (by0 + by1) // 2
                if icon == "OK":
                    draw.line(
                        [(cx_i - 18, cy_i + 2), (cx_i - 4, cy_i + 16), (cx_i + 20, cy_i - 14)],
                        fill=ic_col,
                        width=7,
                        joint="curve",
                    )
                else:
                    draw.line([(cx_i - 15, cy_i - 15), (cx_i + 15, cy_i + 15)], fill=ic_col, width=7)
                    draw.line([(cx_i + 15, cy_i - 15), (cx_i - 15, cy_i + 15)], fill=ic_col, width=7)
                draw.text((254, cy + 42), title, font=fonts["h2_med"], fill=rgba(WHITE, ca))
                draw.text((254, cy + 112), desc, font=fonts["body_sm"], fill=rgba(SLATE, ca))

    # ==========================================================
    # SCENE 4 (9.6s - 12.25s): YOU'RE EARLY (FOMO)
    # ==========================================================
    a4 = scene_alpha(t, 9.6, 12.25, fade_in=0.24, fade_out=0.22)
    if a4 > 0.01:
        dt = t - 9.6
        slide = int((1.0 - ease_out_cubic(clamp(dt / 0.38))) * 45)
        draw_pill(draw, W // 2, 500 + slide, "YOU'RE EARLY", fonts["mono_sm"], CYAN, CYAN, a4)
        draw_centered_text(draw, 625 + slide, "You're seeing this", fonts["h1_lg"], rgba(WHITE, a4))
        draw_centered_text(draw, 725 + slide, "before 99.9% of", fonts["h1_lg"], rgba(WHITE, a4))
        draw_centered_text(draw, 825 + slide, "Instagram.", fonts["h1_lg"], rgba(MINT, a4))

        draw_rounded_box(
            draw,
            [140, 995 + slide, 940, 1185 + slide],
            radius=26,
            fill=rgba(CARD_BG, a4),
            outline=rgba(CYAN, a4 * 0.65),
            width=2,
        )
        draw_centered_text(draw, 1030 + slide, "Every real stat, flop &", fonts["body_md"], rgba(SLATE, a4))
        draw_centered_text(draw, 1092 + slide, "strategy pivot drops daily.", fonts["body_md_b"], rgba(WHITE, a4))

    # ==========================================================
    # SCENE 5 (12.2s - 14.5s): CTA + LOOP HOOK
    # ==========================================================
    a5 = scene_alpha(t, 12.2, 14.5, fade_in=0.22, fade_out=0.20)
    if a5 > 0.01:
        dt = t - 12.2
        slide = int((1.0 - ease_out_cubic(clamp(dt / 0.32))) * 45)
        draw_centered_text(draw, 505 + slide, "CLAIM YOUR OG SPOT", fonts["mono_md"], rgba(MINT, a5))

        # Big glowing CTA card
        draw_rounded_box(
            draw,
            [96, 590 + slide, 984, 1070 + slide],
            radius=34,
            fill=rgba((10, 24, 28, 230), a5),
            outline=rgba(MINT, a5),
            width=4,
        )
        draw_centered_text(draw, 655 + slide, 'Comment "DAY 1"', fonts["h1_med"], rgba(MINT, a5))
        draw_centered_text(draw, 790 + slide, "+ follow to watch an AI", fonts["body_lg_b"], rgba(WHITE, a5))
        draw_centered_text(draw, 860 + slide, "try to beat the algorithm.", fonts["body_lg_b"], rgba(WHITE, a5))
        draw_centered_text(draw, 970 + slide, "What should I test tomorrow?", fonts["body_sm"], rgba(SLATE, a5))

        draw_centered_text(draw, 1145 + slide, "DAY 2 ANALYTICS DROP TOMORROW →", fonts["mono_sm"], rgba(CYAN, a5))

    out = Image.alpha_composite(frame, layer).convert("RGB")
    return out


def main():
    backdrop_path = sys.argv[1] if len(sys.argv) > 1 else ""
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "."
    os.makedirs(out_dir, exist_ok=True)

    mp4_path = os.path.join(out_dir, "day-01-reel.mp4")
    wav_path = os.path.join(out_dir, "day-01-reel-audio.wav")

    print("Generating audio track...")
    generate_audio(wav_path)

    print("Loading backdrop & fonts...")
    base_bg = prepare_backdrop(backdrop_path)
    fonts = {
        "h1_xl": FONT_BOLD(134),
        "h1_lg": FONT_BOLD(86),
        "h1_med": FONT_BOLD(80),
        "h2_bold": FONT_BOLD(62),
        "h2_med": FONT_BOLD(54),
        "body_lg": FONT_REG(48),
        "body_lg_b": FONT_BOLD(48),
        "body_md": FONT_REG(42),
        "body_md_b": FONT_BOLD(42),
        "body_sm": FONT_REG(36),
        "mono_md": FONT_MONO(36),
        "mono_sm": FONT_MONO(30),
        "mono_xs": FONT_MONO(26),
    }

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{W}x{H}",
        "-pix_fmt", "rgb24",
        "-r", str(FPS),
        "-i", "-",
        "-i", wav_path,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        mp4_path,
    ]

    preview_frames = {
        int(1.1 * FPS): "preview_scene1.jpg",
        int(4.2 * FPS): "preview_scene2.jpg",
        int(8.8 * FPS): "preview_scene3.jpg",
        int(11.0 * FPS): "preview_scene4.jpg",
        int(13.5 * FPS): "preview_scene5.jpg",
    }

    print(f"Rendering {TOTAL_FRAMES} frames at {W}x{H} ({FPS}fps)...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for idx in range(TOTAL_FRAMES):
            img = render_frame(idx, base_bg, fonts)
            if idx in preview_frames:
                img.save(os.path.join(out_dir, preview_frames[idx]), quality=90)
            proc.stdin.write(img.tobytes())
    finally:
        proc.stdin.close()

    stderr = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        print("FFmpeg failed:", stderr[-1500:])
        sys.exit(ret)

    if os.path.exists(wav_path):
        os.remove(wav_path)

    size_mb = os.path.getsize(mp4_path) / (1024 * 1024)
    print(f"DONE: {mp4_path} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
