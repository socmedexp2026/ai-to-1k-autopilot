"""Cross-platform high-retention branded renderer for @ai.to.1k.

Generates:
  - 9:16 vertical Reels (1080x1920, 30fps, H.264 + AAC) with:
      * Zero blank Frame 0 (instant Scene-1 hook at alpha=1.0)
      * Neural English voiceover via edge-tts + WordBoundary kinetic captions
      * Vectorized numpy dark-tech backing track + SFX + ffmpeg loudnorm mix
      * 6 animated non-photorealistic motion-graphics layouts
      * 4 rotating dark-tech palettes & strict Instagram Reels safe zones
  - 4:5 portrait Carousels (1080x1350 JPEG slides)

Works 100% free in GitHub Actions (Ubuntu 24.04 + Python 3.12) and locally.
"""

import asyncio
from functools import lru_cache
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import wave
from PIL import Image, ImageDraw, ImageFont

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

try:
    import edge_tts
except ImportError:  # pragma: no cover
    edge_tts = None

try:
    import piper_tts as _piper_mod
except ImportError:  # pragma: no cover
    try:
        import piper as _piper_mod
    except ImportError:
        _piper_mod = None

try:
    import imageio_ffmpeg
except ImportError:  # pragma: no cover
    imageio_ffmpeg = None


# ---------------------------------------------------------------------------
# Brand Themes (Strictly non-photorealistic dark-tech editorial palettes)
# ---------------------------------------------------------------------------
WHITE = (246, 248, 252)
SLATE = (148, 162, 182)
MUTED = (96, 110, 130)

THEMES = {
    "obsidian_mint": {
        "bg": (8, 11, 16),
        "glow_a": (0, 245, 160),
        "glow_b": (0, 185, 245),
        "accent": (0, 245, 160),
        "accent2": (0, 217, 245),
        "danger": (255, 86, 112),
        "card": (15, 22, 33, 236),
        "card_border": (44, 64, 86, 210),
        "pill_bg": (0, 245, 160, 28),
        "bpm": 120.0,
    },
    "carbon_amber": {
        "bg": (11, 11, 15),
        "glow_a": (255, 178, 36),
        "glow_b": (255, 96, 58),
        "accent": (255, 186, 48),
        "accent2": (255, 118, 68),
        "danger": (255, 76, 106),
        "card": (22, 21, 27, 236),
        "card_border": (74, 64, 50, 210),
        "pill_bg": (255, 186, 48, 28),
        "bpm": 118.0,
    },
    "midnight_violet": {
        "bg": (9, 9, 19),
        "glow_a": (172, 88, 250),
        "glow_b": (56, 189, 248),
        "accent": (196, 136, 255),
        "accent2": (56, 189, 248),
        "danger": (251, 113, 133),
        "card": (18, 17, 34, 236),
        "card_border": (66, 58, 102, 210),
        "pill_bg": (196, 136, 255, 28),
        "bpm": 122.0,
    },
    "slate_coral": {
        "bg": (10, 14, 20),
        "glow_a": (255, 92, 124),
        "glow_b": (45, 224, 198),
        "accent": (255, 104, 130),
        "accent2": (45, 224, 198),
        "danger": (255, 76, 104),
        "card": (17, 23, 33, 236),
        "card_border": (72, 54, 70, 210),
        "pill_bg": (255, 104, 130, 28),
        "bpm": 124.0,
    },
    "editorial_crimson": {
        "bg": (11, 12, 16),
        "glow_a": (0, 245, 122),
        "glow_b": (225, 29, 72),
        "accent": (0, 245, 122),
        "accent2": (56, 189, 248),
        "danger": (225, 29, 72),
        "card": (18, 21, 30, 240),
        "card_border": (46, 53, 72, 220),
        "pill_bg": (0, 245, 122, 28),
        "bpm": 122.0,
    },
}

THEME_ORDER = ["obsidian_mint", "carbon_amber", "midnight_violet", "slate_coral", "editorial_crimson"]

# Legacy color aliases (for compatibility)
BG_DARK = THEMES["obsidian_mint"]["bg"]
MINT = THEMES["obsidian_mint"]["accent"]
CYAN = THEMES["obsidian_mint"]["accent2"]
CORAL = THEMES["obsidian_mint"]["danger"]
CARD_BG = THEMES["obsidian_mint"]["card"]
CARD_BORDER = THEMES["obsidian_mint"]["card_border"]

# Instagram Reels Strict Safe Zone (1080x1920)
W, H = 1080, 1920
SAFE_L = 72
SAFE_R = 888
SAFE_W = SAFE_R - SAFE_L  # 816 px clear of right-side IG icons
SAFE_CX = (SAFE_L + SAFE_R) // 2  # 480 px
SAFE_T = 220
SAFE_B = 1360

_FONT_PATH_CACHE = {}
_FONT_OBJ_CACHE = {}


def resolve_theme(day_num, theme_name="auto"):
    name = str(theme_name or "auto").strip().lower()
    if name in THEMES:
        return THEMES[name]
    return THEMES[THEME_ORDER[(max(1, int(day_num)) - 1) % len(THEME_ORDER)]]


def _get_ffmpeg_exe():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    if imageio_ffmpeg is not None:
        return imageio_ffmpeg.get_ffmpeg_exe()
    raise RuntimeError("Neither system ffmpeg nor imageio-ffmpeg is available.")


# ---------------------------------------------------------------------------
# Font Discovery & Smart Typography
# ---------------------------------------------------------------------------
_FONT_CANDIDATES = {
    "display": [
        "SpaceGrotesk-Bold.ttf",
        "InterDisplay-ExtraBold.otf",
        "InterDisplay-Bold.otf",
        "Inter-ExtraBold.otf",
        "Inter-Bold.otf",
        "DejaVuSans-Bold.ttf",
        "LiberationSans-Bold.ttf",
        "segoeuib.ttf",
        "arialbd.ttf",
    ],
    "condensed": [
        "BebasNeue-Bold.otf",
        "BebasNeue-Regular.otf",
        "SpaceGrotesk-Bold.ttf",
        "InterDisplay-ExtraBold.otf",
        "DejaVuSans-Bold.ttf",
        "arialbd.ttf",
    ],
    "body_bold": [
        "Inter-Bold.otf",
        "Inter-SemiBold.otf",
        "SpaceGrotesk-Bold.ttf",
        "DejaVuSans-Bold.ttf",
        "LiberationSans-Bold.ttf",
        "segoeuib.ttf",
        "arialbd.ttf",
    ],
    "body": [
        "Inter-Medium.otf",
        "Inter-Regular.otf",
        "SpaceGrotesk-Medium.ttf",
        "SpaceGrotesk-Regular.ttf",
        "DejaVuSans.ttf",
        "LiberationSans-Regular.ttf",
        "segoeui.ttf",
        "arial.ttf",
    ],
    "mono_bold": [
        "JetBrainsMono-Bold.ttf",
        "JetBrainsMono-ExtraBold.ttf",
        "JetBrainsMono-Medium.ttf",
        "DejaVuSansMono-Bold.ttf",
        "LiberationMono-Bold.ttf",
        "consolab.ttf",
    ],
    "mono": [
        "JetBrainsMono-Medium.ttf",
        "JetBrainsMono-Regular.ttf",
        "DejaVuSansMono.ttf",
        "LiberationMono-Regular.ttf",
        "consola.ttf",
    ],
}

_FONT_DIRS = [
    "/usr/share/fonts/truetype/space-grotesk",
    "/usr/share/fonts/opentype/inter",
    "/usr/share/fonts/truetype/inter",
    "/usr/share/fonts/opentype/bebas-neue",
    "/usr/share/fonts/truetype/jetbrains-mono",
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/usr/share/fonts/truetype/freefont",
    "/usr/share/fonts",
    r"C:\Windows\Fonts",
]


def _locate_font_path(role):
    if role in _FONT_PATH_CACHE:
        return _FONT_PATH_CACHE[role]
    candidates = _FONT_CANDIDATES.get(role, _FONT_CANDIDATES["body"])
    for name in candidates:
        for d in _FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                _FONT_PATH_CACHE[role] = p
                return p
    # Deep scan fallback inside /usr/share/fonts
    if os.path.isdir("/usr/share/fonts"):
        wanted = {c.lower(): idx for idx, c in enumerate(candidates)}
        found = {}
        for root, _, files in os.walk("/usr/share/fonts"):
            for fn in files:
                low = fn.lower()
                if low in wanted and low not in found:
                    found[low] = os.path.join(root, fn)
        if found:
            best = min(found.keys(), key=lambda k: wanted[k])
            _FONT_PATH_CACHE[role] = found[best]
            return found[best]
    _FONT_PATH_CACHE[role] = None
    return None


def get_font(role="body", size=42):
    key = (role, int(size))
    if key in _FONT_OBJ_CACHE:
        return _FONT_OBJ_CACHE[key]
    path = _locate_font_path(role)
    if path:
        try:
            f = ImageFont.truetype(path, int(size))
            _FONT_OBJ_CACHE[key] = f
            return f
        except Exception:
            pass
    f = ImageFont.load_default()
    _FONT_OBJ_CACHE[key] = f
    return f


def find_font(bold=False, mono=False, size=48):
    """Backward-compatible font helper."""
    if mono:
        return get_font("mono_bold" if bold else "mono", size)
    return get_font("display" if bold and size >= 60 else ("body_bold" if bold else "body"), size)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def ease_out(x):
    x = clamp(x)
    return 1.0 - (1.0 - x) ** 3


def ease_out_back(x):
    x = clamp(x)
    c1 = 1.45
    c3 = c1 + 1.0
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def rgba(color, alpha_mult=1.0):
    base_a = color[3] if len(color) == 4 else 255
    return (color[0], color[1], color[2], int(clamp(alpha_mult) * base_a))


def text_size(font, text):
    if not text:
        return 0, 0
    bb = font.getbbox(text)
    return bb[2] - bb[0], bb[3] - bb[1]


def clean_display_text(text):
    """Upgrade ASCII arrows/dashes cleanly while keeping safe glyphs."""
    s = str(text or "").strip()
    if _locate_font_path("display") or _locate_font_path("body"):
        s = s.replace(" -> ", " → ").replace("->", "→")
    return s


def wrap_balanced(text, font, max_width, max_lines=4):
    """Pixel-accurate balanced word wrapper avoiding ugly 1-word orphan lines."""
    text = str(text or "").strip()
    if not text:
        return []
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    all_lines = []
    for para in paragraphs:
        words = para.split()
        if not words:
            continue
        # Greedy baseline
        lines = []
        cur = words[0]
        for w in words[1:]:
            test = f"{cur} {w}"
            if text_size(font, test)[0] <= max_width:
                cur = test
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)

        # Balance if 2..4 lines and last line is a short orphan
        if 2 <= len(lines) <= max_lines and len(words) >= 3:
            # DP balanced break minimizing sum of squared slack
            n = len(words)
            best_dp = None
            target_k = len(lines)
            # Precompute widths
            w_cache = {}
            for i in range(n):
                s = words[i]
                w_cache[(i, i + 1)] = text_size(font, s)[0]
                for j in range(i + 2, n + 1):
                    s = f"{s} {words[j - 1]}"
                    w_cache[(i, j)] = text_size(font, s)[0]

            # DP: dp[k][i] = (cost, prev_idx) for splitting words[0:i] into k lines
            INF = 10**18
            dp = [[(INF, -1)] * (n + 1) for _ in range(target_k + 1)]
            dp[0][0] = (0, -1)
            for k in range(1, target_k + 1):
                for i in range(k, n + 1):
                    for p in range(k - 1, i):
                        lw = w_cache[(p, i)]
                        if lw > max_width:
                            continue
                        prev_cost = dp[k - 1][p][0]
                        if prev_cost >= INF:
                            continue
                        slack = max_width - lw
                        orphan_pen = 600000 if (i - p == 1 and k == target_k and lw < max_width * 0.38) else 0
                        cost = prev_cost + slack * slack + orphan_pen
                        if cost < dp[k][i][0]:
                            dp[k][i] = (cost, p)
            if dp[target_k][n][0] < INF:
                rebuilt = []
                idx = n
                for k in range(target_k, 0, -1):
                    p = dp[k][idx][1]
                    rebuilt.append(" ".join(words[p:idx]))
                    idx = p
                rebuilt.reverse()
                best_dp = rebuilt
            if best_dp:
                lines = best_dp
        all_lines.extend(lines)
    return all_lines[:max_lines]


@lru_cache(maxsize=512)
def _fit_text_cached(text, role, start_size, min_size, max_width, max_lines):
    sz = start_size
    while sz >= min_size:
        font = get_font(role, sz)
        words = str(text or "").strip().split()
        if not words:
            return (), sz
        lines = wrap_balanced(text, font, max_width, max_lines=max_lines + 4)
        if len(lines) <= max_lines and all(text_size(font, ln)[0] <= max_width for ln in lines):
            return tuple(lines), sz
        sz -= 4
    font = get_font(role, min_size)
    return tuple(wrap_balanced(text, font, max_width, max_lines=max_lines)), min_size


def fit_text_block(text, role, start_size, min_size, max_width, max_lines):
    """Auto-fit font size + balanced lines so text never clips or overflows (cached)."""
    lines_t, sz = _fit_text_cached(str(text or ""), role, int(start_size), int(min_size), int(max_width), int(max_lines))
    return get_font(role, sz), list(lines_t), sz


def wrap_lines(text, max_chars):
    """Backward-compatible character wrapper."""
    lines = []
    for para in str(text).split("\n"):
        wrapped = textwrap.wrap(para.strip(), width=max_chars) or [""]
        lines.extend(wrapped)
    return lines


def _norm_token(word):
    return re.sub(r"[^a-z0-9%$]", "", str(word).lower())


def _extract_highlight_set(headline, highlight_words=None):
    hl = set()
    if highlight_words:
        for item in highlight_words:
            for tok in str(item).split():
                nt = _norm_token(tok)
                if nt:
                    hl.add(nt)
        if hl:
            return hl
    # Smart auto-highlight: numbers, percentages, durations, or key emphasized word
    tokens = str(headline or "").split()
    for tok in tokens:
        if re.search(r"\d", tok) or "%" in tok or "$" in tok:
            nt = _norm_token(tok)
            if nt:
                hl.add(nt)
    if not hl and len(tokens) >= 2:
        # Highlight the punchy final word if short, or longest meaningful word
        candidates = [t for t in tokens if len(_norm_token(t)) >= 4]
        if candidates:
            hl.add(_norm_token(candidates[-1]))
    return hl


def draw_highlighted_lines(draw, x, y, lines, font, base_color, accent_color, highlight_set, alpha=1.0, line_gap=18, align="left", max_w=SAFE_W):
    """Draw multi-line display text with selected words highlighted in accent color."""
    space_w = text_size(font, " ")[0]
    sample_bb = font.getbbox("Agyp")
    sample_h = sample_bb[3] - sample_bb[1]
    underline_dy = sample_bb[3] + 4
    step_y = sample_h + line_gap
    cur_y = y
    for ln in lines:
        words = ln.split(" ")
        if align == "center":
            lw = text_size(font, ln)[0]
            cur_x = x + (max_w - lw) // 2
        else:
            cur_x = x
        for wi, w in enumerate(words):
            nt = _norm_token(w)
            is_hl = bool(nt and nt in highlight_set)
            col = accent_color if is_hl else base_color
            # Subtle drop shadow for crisp depth
            draw.text((cur_x + 2, cur_y + 3), w, font=font, fill=rgba((0, 0, 0, 150), alpha))
            draw.text((cur_x, cur_y), w, font=font, fill=rgba(col, alpha))
            ww = text_size(font, w)[0]
            if is_hl:
                # Crisp underline cleanly below descenders (y, g, p)
                uy = cur_y + underline_dy
                draw.rounded_rectangle(
                    [cur_x, uy, cur_x + ww, uy + 5],
                    radius=3,
                    fill=rgba(accent_color, alpha * 0.85),
                )
            cur_x += ww + (space_w if wi < len(words) - 1 else 0)
        cur_y += step_y
    return cur_y


# ---------------------------------------------------------------------------
# Procedural Dark-Tech Canvas (Fast Vectorized numpy + Subtle Perspective Floor)
# ---------------------------------------------------------------------------
def make_dark_tech_canvas(w, h, glow_top=True, theme=None):
    """Procedural obsidian dark-tech backdrop with dual radial glow, dot matrix, and perspective floor."""
    th = theme or THEMES["obsidian_mint"]
    bg = th["bg"]
    ga = th["glow_a"]
    gb = th["glow_b"]

    gw, gh = max(64, w // 6), max(64, h // 6)
    if np is not None:
        ny = np.linspace(0.0, 1.0, gh, dtype=np.float32)[:, None]
        nx = np.linspace(0.0, 1.0, gw, dtype=np.float32)[None, :]
        # Top-right primary glow
        d1 = np.hypot((nx - 0.88) * 1.05, (ny - (0.10 if glow_top else 0.86)) * 1.25)
        m1 = np.clip(1.0 - d1 * 1.35, 0.0, 1.0) ** 2.3
        # Bottom-left secondary glow
        d2 = np.hypot((nx - 0.10) * 1.05, (ny - 0.84) * 1.25)
        m2 = np.clip(1.0 - d2 * 1.40, 0.0, 1.0) ** 2.3
        # Subtle center radial lift so dark feels premium, not flat black
        dc = np.hypot((nx - 0.48) * 1.1, (ny - 0.42) * 1.1)
        mc = np.clip(1.0 - dc * 1.5, 0.0, 1.0) ** 2.0

        arr = np.empty((gh, gw, 3), dtype=np.uint8)
        for c in range(3):
            val = bg[c] + m1 * (ga[c] * 0.34) + m2 * (gb[c] * 0.24) + mc * 8.0
            arr[:, :, c] = np.clip(val, 0, 255).astype(np.uint8)
        glow = Image.fromarray(arr, mode="RGB")
    else:
        glow = Image.new("RGB", (gw, gh), bg)
        gpx = glow.load()
        for y in range(gh):
            ny = y / gh
            for x in range(gw):
                nx = x / gw
                d1 = math.hypot((nx - 0.88) * 1.05, (ny - (0.10 if glow_top else 0.86)) * 1.25)
                m1 = max(0.0, 1.0 - d1 * 1.35) ** 2.3
                d2 = math.hypot((nx - 0.10) * 1.05, (ny - 0.84) * 1.25)
                m2 = max(0.0, 1.0 - d2 * 1.40) ** 2.3
                gpx[x, y] = (
                    min(255, int(bg[0] + m1 * ga[0] * 0.34 + m2 * gb[0] * 0.24)),
                    min(255, int(bg[1] + m1 * ga[1] * 0.34 + m2 * gb[1] * 0.24)),
                    min(255, int(bg[2] + m1 * ga[2] * 0.34 + m2 * gb[2] * 0.24)),
                )

    img = glow.resize((w, h), Image.Resampling.BICUBIC)
    draw = ImageDraw.Draw(img, "RGBA")

    # Subtle architectural dot matrix in upper 74%
    dot_step = 64
    horizon_y = int(h * 0.74)
    for gx in range(32, w, dot_step):
        for gy in range(32, horizon_y, dot_step):
            draw.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(255, 255, 255, 18))

    # Subtle 3D perspective horizon grid at bottom 26% (adds depth without cluttering safe zone)
    vp_x = int(w * 0.48)
    vp_y = int(h * 0.68)
    draw.line([(0, horizon_y), (w, horizon_y)], fill=rgba(ga, 0.10), width=1)
    for k in range(1, 10):
        frac = (k / 10.0) ** 1.65
        gy = int(horizon_y + frac * (h - horizon_y))
        a = int(12 + 26 * frac)
        draw.line([(0, gy), (w, gy)], fill=(ga[0], ga[1], ga[2], a), width=1)
    for gx_bot in range(-w, w * 2, 130):
        # Project line from horizon down to bottom
        dx = gx_bot - vp_x
        dy = h - vp_y
        if dy != 0:
            t_hor = (horizon_y - vp_y) / dy
            hx = int(vp_x + dx * t_hor)
            draw.line([(hx, horizon_y), (gx_bot, h)], fill=(ga[0], ga[1], ga[2], 18), width=1)

    return img


def draw_progress_bar(draw, x0, x1, y, followers, goal, f_mono, accent=MINT):
    pct = clamp(followers / max(1, goal))
    draw.text((x0, y - 34), "FOLLOWERS", font=f_mono, fill=SLATE)
    lbl = f"{followers:,} / {goal:,}"
    lw, _ = text_size(f_mono, lbl)
    draw.text((x1 - lw, y - 34), lbl, font=f_mono, fill=accent)
    draw.rounded_rectangle([x0, y, x1, y + 12], radius=6, fill=(24, 32, 46, 230))
    fill_w = max(14, int((x1 - x0) * pct))
    draw.rounded_rectangle([x0, y, x0 + fill_w, y + 12], radius=6, fill=accent)


# ---------------------------------------------------------------------------
# 4:5 Portrait Carousel Renderer (Preserved signature, upgraded typography)
# ---------------------------------------------------------------------------
def render_carousel(day_num, followers, goal, slides, out_dir):
    """Render portrait 1080x1350 (4:5) JPEG slides."""
    os.makedirs(out_dir, exist_ok=True)
    w, h = 1080, 1350
    th = resolve_theme(day_num, "auto")
    accent = th["accent"]
    card_bg = th["card"]
    card_border = th["card_border"]

    f_mono_sm = get_font("mono_bold", 26)
    f_mono_xs = get_font("mono_bold", 22)
    f_h2 = get_font("body_bold", 40)
    f_body = get_font("body", 34)

    paths = []
    total = len(slides)
    for idx, slide in enumerate(slides, start=1):
        base = make_dark_tech_canvas(w, h, glow_top=(idx % 2 == 1), theme=th).convert("RGBA")
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)

        # Header HUD
        draw.text((84, 78), clean_display_text("AI → 1K // LAB"), font=f_mono_sm, fill=SLATE)
        badge_txt = f"DAY {day_num:02d}" if idx == 1 else f"{idx:02d} / {total:02d}"
        bw, _ = text_size(f_mono_sm, badge_txt)
        draw.rounded_rectangle(
            [w - 84 - bw - 42, 68, w - 84, 118],
            radius=25,
            fill=th["pill_bg"],
            outline=accent,
            width=2,
        )
        draw.text((w - 84 - bw - 21, 78), badge_txt, font=f_mono_sm, fill=accent)

        # Kicker
        kicker = clean_display_text(slide.get("kicker", f"LOG {day_num:02d}")).upper()
        draw.text((84, 198), kicker, font=f_mono_sm, fill=accent)

        # Headline (balanced pixel wrap)
        headline = clean_display_text(slide.get("headline", ""))
        f_h1, h_lines, h_sz = fit_text_block(headline, "display", 78, 52, w - 168, 4)
        hl_set = _extract_highlight_set(headline, slide.get("highlight_words"))
        y = draw_highlighted_lines(
            draw, 84, 256, h_lines, f_h1, WHITE, accent, hl_set, alpha=1.0, line_gap=16, max_w=w - 168
        )

        # Bullet cards or callout box
        bullets = slide.get("bullets", [])
        body = clean_display_text(slide.get("body", ""))
        y += 28
        if bullets:
            for b_idx, item in enumerate(bullets[:4], start=1):
                item_clean = clean_display_text(item)
                b_lines = wrap_balanced(item_clean, f_body, w - 320, max_lines=2)
                card_h = max(124, len(b_lines) * 44 + 52)
                draw.rounded_rectangle(
                    [84, y, w - 84, y + card_h],
                    radius=22,
                    fill=card_bg,
                    outline=accent if b_idx == len(bullets) and idx == total else card_border,
                    width=2,
                )
                draw.rounded_rectangle(
                    [112, y + (card_h - 64) // 2, 178, y + (card_h + 64) // 2],
                    radius=14,
                    fill=th["pill_bg"],
                    outline=accent,
                    width=2,
                )
                nw, nh = text_size(f_mono_sm, f"{b_idx:02d}")
                draw.text((145 - nw // 2, y + (card_h - nh) // 2 - 2), f"{b_idx:02d}", font=f_mono_sm, fill=accent)
                ty = y + (card_h - len(b_lines) * 44) // 2
                for bl in b_lines:
                    draw.text((208, ty), bl, font=f_body, fill=WHITE)
                    ty += 44
                y += card_h + 20
        elif body:
            b_font = f_h2 if len(body) <= 95 else f_body
            b_lines = wrap_balanced(body, b_font, w - 248, max_lines=6)
            step = 52 if b_font is f_h2 else 46
            box_h = max(190, len(b_lines) * step + 72)
            draw.rounded_rectangle(
                [84, y, w - 84, y + box_h],
                radius=24,
                fill=card_bg,
                outline=accent if idx == total else card_border,
                width=3 if idx == total else 2,
            )
            draw.rounded_rectangle([84, y + 22, 92, y + box_h - 22], radius=4, fill=accent)
            ty = y + 38
            for bl in b_lines:
                draw.text((126, ty), bl, font=b_font, fill=WHITE)
                ty += step

        # Footer (only display follower bar if followers > 0 to avoid 0-follower credibility hit)
        if followers > 0:
            draw_progress_bar(draw, 84, w - 84, h - 140, followers, goal, f_mono_xs, accent=accent)
        else:
            draw.text((84, h - 92), "@ai.to.1k", font=f_mono_sm, fill=SLATE)
        footer_cue = clean_display_text("FOLLOW FOR NEXT TEST →" if idx == total else "SWIPE →")
        fw, _ = text_size(f_mono_sm, footer_cue)
        draw.text((w - 84 - fw, h - 92), footer_cue, font=f_mono_sm, fill=accent)

        out_path = os.path.join(out_dir, f"slide-{idx:02d}.jpg")
        Image.alpha_composite(base, layer).convert("RGB").save(out_path, "JPEG", quality=92)
        paths.append(out_path)

    return paths


# ---------------------------------------------------------------------------
# Neural Voiceover (edge-tts) + PCM Decode + WordBoundary Sync
# ---------------------------------------------------------------------------
def _scene_voice_text(scene):
    vo = str(scene.get("voiceover", "") or "").strip()
    if vo:
        return vo
    # Graceful fallback for legacy {kicker, headline, subtext} scenes
    parts = []
    h = str(scene.get("headline", "") or "").strip()
    s = str(scene.get("subtext", "") or "").strip()
    if h:
        parts.append(h.rstrip(".") + ".")
    if s:
        parts.append(s)
    return " ".join(parts).strip()


async def _synthesize_edge_tts_scene(text, voice, rate, mp3_path):
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                words.append(
                    {
                        "start": float(chunk["offset"]) / 1e7,
                        "dur": float(chunk["duration"]) / 1e7,
                        "text": str(chunk["text"]),
                    }
                )
    return words


def _decode_audio_to_mono_f32(ffmpeg_exe, audio_path, sr=44100):
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        audio_path,
        "-ac",
        "1",
        "-ar",
        str(sr),
        "-f",
        "f32le",
        "-",
    ]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError(f"FFmpeg decode failed: {proc.stderr.decode('utf-8', errors='ignore')[-300:]}")
    if np is None:
        raise RuntimeError("numpy is required to decode float32 audio")
    return np.frombuffer(proc.stdout, dtype=np.float32).copy()


def _trim_silence(pcm, words, sr=44100, thresh=0.012, keep_lead=0.03, keep_tail=0.06):
    """Trim dead leading/trailing silence from TTS clip and shift word timestamps cleanly."""
    if pcm is None or len(pcm) == 0:
        return pcm, words
    nz = np.where(np.abs(pcm) > thresh)[0]
    if len(nz) == 0:
        return pcm, words
    lead_i = max(0, int(nz[0]) - int(keep_lead * sr))
    tail_i = min(len(pcm), int(nz[-1]) + int(keep_tail * sr))
    trimmed = pcm[lead_i:tail_i]
    shift_s = lead_i / float(sr)
    shifted = []
    for w in words:
        shifted.append(
            {
                "start": max(0.0, w["start"] - shift_s),
                "dur": max(0.05, w["dur"]),
                "text": w["text"],
            }
        )
    return trimmed, shifted


def _synthetic_words(text, duration):
    tokens = [t for t in str(text or "").split() if t]
    if not tokens:
        return []
    span = max(0.5, duration - 0.16)
    step = span / len(tokens)
    return [{"start": 0.06 + i * step, "dur": step * 0.92, "text": t} for i, t in enumerate(tokens)]


def _synthesize_piper_tts_scenes(scenes, cfg, tmp_dir):
    """Offline local neural TTS fallback via piper-tts (immune to cloud IP blocks)."""
    if _piper_mod is None:
        return None
    piper_voice_name = str(cfg.get("piper_voice", "en_US-ryan-medium") or "en_US-ryan-medium")
    cache_dir = os.path.join(os.path.expanduser("~"), ".cache", "piper-voices")
    os.makedirs(cache_dir, exist_ok=True)
    model_path = os.path.join(cache_dir, f"{piper_voice_name}.onnx")
    if not os.path.exists(model_path):
        subprocess.run(
            [sys.executable, "-m", "piper_tts.download_voices", piper_voice_name, "--download-dir", cache_dir],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Piper voice model not found after download: {model_path}")

    voice_obj = _piper_mod.PiperVoice.load(model_path)
    syn_cfg = _piper_mod.SynthesisConfig(length_scale=float(cfg.get("piper_length_scale", 0.92)))
    results = []
    for idx, sc in enumerate(scenes):
        vo_text = _scene_voice_text(sc)
        if not vo_text:
            results.append((None, []))
            continue
        wav_path = os.path.join(tmp_dir, f"tts_piper_{idx:02d}.wav")
        with wave.open(wav_path, "wb") as wf:
            voice_obj.synthesize_wav(vo_text, wf, syn_config=syn_cfg)
        results.append((wav_path, []))
    return results


def _prepare_scene_timings(scenes, cfg, default_scene_len, ffmpeg_exe, tmp_dir, sr=44100):
    """Synthesize per-scene neural voiceovers (edge-tts -> offline piper-tts -> synth fallback) and compute exact durations."""
    want_tts = bool(cfg.get("enable_tts", True)) and (np is not None)
    enable_edge = want_tts and (edge_tts is not None)
    voice = str(cfg.get("voice", "en-US-AndrewNeural") or "en-US-AndrewNeural")
    voice_rate = str(cfg.get("voice_rate", "+10%") or "+10%")

    tracks = []
    tts_succeeded = False

    async def _synth_one(idx, sc):
        vo_text = _scene_voice_text(sc)
        if not vo_text:
            return (None, [])
        mp3_path = os.path.join(tmp_dir, f"tts_{idx:02d}.mp3")
        words = await asyncio.wait_for(
            _synthesize_edge_tts_scene(vo_text, voice, voice_rate, mp3_path),
            timeout=25.0,
        )
        return (mp3_path, words)

    async def _run_all_tts():
        return await asyncio.gather(*[_synth_one(i, s) for i, s in enumerate(scenes)])

    raw_tts = None
    if enable_edge:
        try:
            raw_tts = asyncio.run(_run_all_tts())
        except Exception as exc:
            print(f"[warn] edge-tts synthesis failed ({exc}); trying offline piper-tts fallback.")
            raw_tts = None

    if raw_tts is None and want_tts and (_piper_mod is not None):
        try:
            raw_tts = _synthesize_piper_tts_scenes(scenes, cfg, tmp_dir)
            print("[tts] Synthesized local neural voiceover via piper-tts.")
        except Exception as exc:
            print(f"[warn] piper-tts fallback failed ({exc}); falling back to synth-only mode.")
            raw_tts = None

    t_cursor = 0.0
    for idx, sc in enumerate(scenes):
        layout = str(sc.get("layout", "hook_punch") or "hook_punch").strip().lower()
        vdata = sc.get("visual_data") or {}
        vo_text = _scene_voice_text(sc)

        pcm = None
        words = []
        tts_dur = 0.0

        if raw_tts is not None and raw_tts[idx][0] and os.path.exists(raw_tts[idx][0]):
            try:
                pcm_raw = _decode_audio_to_mono_f32(ffmpeg_exe, raw_tts[idx][0], sr=sr)
                pcm, words = _trim_silence(pcm_raw, raw_tts[idx][1], sr=sr)
                tts_dur = len(pcm) / float(sr)
                if tts_dur > 0.15:
                    tts_succeeded = True
            except Exception as exc:
                print(f"[warn] Could not decode TTS for scene {idx}: {exc}")
                pcm = None
                words = []

        if pcm is not None and tts_dur > 0.15:
            dur = max(1.8, tts_dur + 0.16)
            if layout == "quiz_timer":
                cd = float(vdata.get("countdown_seconds", 3) or 3)
                dur = max(dur, cd + 1.65)
            # Ensure we never cut off voiceover; cap runaway silence only
            dur = min(max(dur, tts_dur + 0.14), max(6.8, tts_dur + 0.25))
            if not words:
                words = _synthetic_words(vo_text, tts_dur)
        else:
            dur = max(1.8, min(5.0, float(default_scene_len)))
            if layout == "quiz_timer":
                cd = float(vdata.get("countdown_seconds", 3) or 3)
                dur = max(dur, cd + 1.6)
            words = _synthetic_words(vo_text, dur)

        tracks.append(
            {
                "index": idx,
                "start": t_cursor,
                "dur": dur,
                "end": t_cursor + dur,
                "pcm": pcm,
                "words": words,
                "vo_text": vo_text,
            }
        )
        t_cursor += dur

    return tracks, t_cursor, tts_succeeded


# ---------------------------------------------------------------------------
# Vectorized Dark-Tech Electronic Audio Engine + Voice Ducking + Loudnorm
# ---------------------------------------------------------------------------
def _synthesize_backing_and_mix(tracks, total_duration, theme, cfg, ffmpeg_exe, out_wav_path, sr=44100):
    """Build a crisp 4-bar electronic backing track + SFX + ducked voiceover, then loudnorm via ffmpeg."""
    n_samples = max(1, int(round(sr * total_duration)))
    bpm = float(theme.get("bpm", 120.0))
    beat_sec = 60.0 / bpm

    if np is None:
        # Ultra-safe pure-Python fallback if numpy is missing
        raw_wav = out_wav_path
        samples = bytearray()
        for i in range(n_samples):
            t = i / sr
            val = 0.22 * math.sin(2.0 * math.pi * 55.0 * t)
            s16 = int(max(-0.95, min(0.95, val)) * 32767)
            samples += int(s16).to_bytes(2, "little", signed=True) * 2
        with wave.open(raw_wav, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(samples))
        return [0.25] * max(1, int(total_duration * 30))

    rng = np.random.default_rng(seed=int(bpm * 100) + len(tracks) * 17)
    t = np.arange(n_samples, dtype=np.float32) / float(sr)

    # 4-bar dark-tech chord progression (Am9 -> Fmaj7 -> Dm9 -> Em7)
    # 1 bar = 4 beats
    bar_sec = beat_sec * 4.0
    bar_idx = (np.floor(t / bar_sec).astype(np.int32)) % 4
    chords = [
        (55.00, 110.00, 130.81, 164.81, 246.94),  # Am9
        (43.65, 87.31, 130.81, 164.81, 220.00),   # Fmaj7
        (36.71, 73.42, 110.00, 164.81, 220.00),   # Dm9
        (41.20, 82.41, 123.47, 164.81, 246.94),   # Em7
    ]

    # Smooth chord crossfade via phase accumulation
    pad_l = np.zeros(n_samples, dtype=np.float32)
    pad_r = np.zeros(n_samples, dtype=np.float32)
    sub = np.zeros(n_samples, dtype=np.float32)

    # Sidechain pump synced to quarter-note kick (gives modern electronic pulse!)
    beat_phase = (t % beat_sec) / beat_sec
    sidechain = 0.42 + 0.58 * np.clip(beat_phase / 0.32, 0.0, 1.0) ** 0.7

    for ci, freqs in enumerate(chords):
        mask = (bar_idx == ci).astype(np.float32)
        # Smooth edges (~25ms) via simple box filter on mask
        k_len = max(1, int(0.025 * sr))
        if np.any(mask):
            kernel = np.ones(k_len, dtype=np.float32) / k_len
            mask = np.convolve(mask, kernel, mode="same")
        root = freqs[0]
        # Warm sub-bass with soft 2nd harmonic
        sub += mask * (
            0.30 * np.sin(2.0 * np.pi * root * t)
            + 0.10 * np.sin(2.0 * np.pi * (root * 2.0) * t)
        )
        # Rich detuned pad (stereo shimmer)
        p_l = np.zeros(n_samples, dtype=np.float32)
        p_r = np.zeros(n_samples, dtype=np.float32)
        for fi, f0 in enumerate(freqs[1:]):
            amp = 0.085 / (1.0 + 0.25 * fi)
            detune = 1.0 + (0.003 if fi % 2 == 0 else -0.003)
            p_l += amp * np.sin(2.0 * np.pi * f0 * t)
            p_r += amp * np.sin(2.0 * np.pi * (f0 * detune) * t + 0.4)
        pad_l += mask * p_l
        pad_r += mask * p_r

    # Subtle rhythmic pluck arpeggio (16th-note pulse on 0, 3, 6, 10, 12)
    step16 = beat_sec / 4.0
    arp_idx = (np.floor(t / step16).astype(np.int32)) % 16
    arp_t = t % step16
    arp_notes = np.array([220.0, 0, 0, 261.63, 0, 0, 329.63, 0, 220.0, 0, 293.66, 0, 329.63, 0, 392.0, 0], dtype=np.float32)
    arp_f = arp_notes[arp_idx]
    arp_env = np.where(arp_f > 0, np.exp(-arp_t * 26.0), 0.0).astype(np.float32)
    arp = 0.07 * arp_env * np.sin(2.0 * np.pi * np.maximum(arp_f, 1.0) * arp_t)

    # Punchy tight electronic kick on every beat
    bt = t % beat_sec
    kick_env = np.where(bt < 0.16, np.exp(-bt * 26.0), 0.0).astype(np.float32)
    # Instantaneous frequency sweep integrated: phase = 2*pi*(f_end*bt + (f_start-f_end)/k * (1 - exp(-k*bt)))
    k_phase = 2.0 * np.pi * (44.0 * bt + (135.0 / 34.0) * (1.0 - np.exp(-34.0 * bt)))
    kick = 0.42 * kick_env * np.sin(k_phase)

    # Crisp snare/clap on beats 2 and 4
    two_beats = beat_sec * 2.0
    st_snare = (t - beat_sec) % two_beats
    snare_valid = (t >= beat_sec) & (st_snare < 0.13)
    noise = rng.standard_normal(n_samples).astype(np.float32)
    # High-pass noise via 1st difference for crisp hats/snare
    hp_noise = np.empty_like(noise)
    hp_noise[0] = 0.0
    hp_noise[1:] = (noise[1:] - noise[:-1]) * 0.65
    snare_env = np.where(snare_valid, np.exp(-st_snare * 34.0), 0.0).astype(np.float32)
    snare_body = np.where(snare_valid, np.exp(-st_snare * 48.0) * np.sin(2.0 * np.pi * 190.0 * st_snare), 0.0).astype(np.float32)
    snare = 0.16 * snare_env * hp_noise + 0.11 * snare_body

    # 8th-note subtle closed hi-hat groove
    half_beat = beat_sec * 0.5
    ht = t % half_beat
    is_offbeat = ((np.floor(t / half_beat).astype(np.int32)) % 2) == 1
    hat_gain = np.where(is_offbeat, 0.065, 0.028).astype(np.float32)
    hat = hat_gain * np.where(ht < 0.04, np.exp(-ht * 125.0), 0.0).astype(np.float32) * hp_noise

    # Combine stereo music bed
    bed_l = (sub + pad_l * sidechain + arp + kick + snare + hat).astype(np.float32)
    bed_r = (sub + pad_r * sidechain + arp * 0.85 + kick + snare + hat).astype(np.float32)

    # Scene-cut whooshes, quiz ticks, and reveal chimes (NO harsh 440Hz beep!)
    sfx = np.zeros(n_samples, dtype=np.float32)
    for tr in tracks:
        cut_t = tr["start"]
        if tr["index"] > 0:
            # 160ms smooth filtered air whoosh leading into cut
            w_start = max(0, int((cut_t - 0.11) * sr))
            w_end = min(n_samples, int((cut_t + 0.08) * sr))
            if w_end > w_start:
                wt = np.linspace(0.0, 1.0, w_end - w_start, dtype=np.float32)
                w_env = np.clip(np.sin(np.pi * wt), 0.0, 1.0) ** 1.6
                w_noise = rng.standard_normal(w_end - w_start).astype(np.float32)
                # Band-pass smooth whoosh
                w_smooth = np.convolve(w_noise, np.ones(12, dtype=np.float32) / 12.0, mode="same")
                w_smooth = w_smooth - np.convolve(w_smooth, np.ones(48, dtype=np.float32) / 48.0, mode="same")
                sfx[w_start:w_end] += 0.24 * w_env * w_smooth
            # Crisp soft sub-pop click on exact cut
            p_start = max(0, int(cut_t * sr))
            p_end = min(n_samples, p_start + int(0.06 * sr))
            if p_end > p_start:
                pt = np.arange(p_end - p_start, dtype=np.float32) / sr
                sfx[p_start:p_end] += 0.16 * np.exp(-pt * 55.0) * np.sin(2.0 * np.pi * (280.0 * np.exp(-pt * 35.0) + 90.0) * pt)

        # Quiz countdown tick + reveal chord
        sc_layout = tr.get("layout", "")
        if sc_layout == "quiz_timer":
            cd_end = tr.get("countdown_end", 0.0)
            cd_secs = int(max(1, round(cd_end)))
            for sec_i in range(cd_secs):
                tk_t = tr["start"] + sec_i * (cd_end / max(1, cd_secs))
                ts0 = max(0, int(tk_t * sr))
                ts1 = min(n_samples, ts0 + int(0.035 * sr))
                if ts1 > ts0:
                    tt = np.arange(ts1 - ts0, dtype=np.float32) / sr
                    sfx[ts0:ts1] += 0.14 * np.exp(-tt * 95.0) * np.sin(2.0 * np.pi * 1200.0 * tt)
            # Reveal shimmer triad
            rev_t = tr["start"] + cd_end
            rs0 = max(0, int(rev_t * sr))
            rs1 = min(n_samples, rs0 + int(0.32 * sr))
            if rs1 > rs0:
                rt = np.arange(rs1 - rs0, dtype=np.float32) / sr
                renv = np.exp(-rt * 11.0)
                sfx[rs0:rs1] += 0.10 * renv * (
                    np.sin(2.0 * np.pi * 523.25 * rt)
                    + 0.7 * np.sin(2.0 * np.pi * 659.25 * rt)
                    + 0.6 * np.sin(2.0 * np.pi * 783.99 * rt)
                )

    # Assemble voiceover track
    voice = np.zeros(n_samples, dtype=np.float32)
    has_voice = False
    for tr in tracks:
        pcm = tr.get("pcm")
        if pcm is not None and len(pcm) > 0:
            has_voice = True
            start_i = int(round((tr["start"] + 0.03) * sr))
            end_i = min(n_samples, start_i + len(pcm))
            if end_i > start_i:
                voice[start_i:end_i] += pcm[: end_i - start_i]

    # Normalize voice peak cleanly & compute smooth ducking envelope
    if has_voice:
        v_peak = float(np.max(np.abs(voice)))
        if v_peak > 1e-4:
            voice = voice * (0.86 / v_peak)
        # Voice activity envelope smoothed over ~180ms
        v_abs = np.abs(voice)
        win = max(1, int(0.18 * sr))
        v_env = np.convolve(v_abs, np.ones(win, dtype=np.float32) / win, mode="same")
        # Duck music smoothly down to ~0.16 (-16dB relative) while speaking, 0.34 in gaps
        duck = np.clip(0.34 - 0.18 * np.clip(v_env * 9.0, 0.0, 1.0), 0.15, 0.34)
        mix_l = voice + bed_l * duck + sfx * 0.75
        mix_r = voice + bed_r * duck + sfx * 0.75
    else:
        mix_l = bed_l * 0.75 + sfx * 0.85
        mix_r = bed_r * 0.75 + sfx * 0.85

    # Gentle master fade in (30ms) & fade out (180ms)
    fi = min(n_samples, int(0.03 * sr))
    fo = min(n_samples, int(0.18 * sr))
    if fi > 1:
        ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)
        mix_l[:fi] *= ramp
        mix_r[:fi] *= ramp
    if fo > 1:
        ramp = np.linspace(1.0, 0.0, fo, dtype=np.float32)
        mix_l[-fo:] *= ramp
        mix_r[-fo:] *= ramp

    # Soft-clip & NaN safety
    mix_l = np.tanh(np.nan_to_num(mix_l, nan=0.0, posinf=1.0, neginf=-1.0) * 0.95).astype(np.float32)
    mix_r = np.tanh(np.nan_to_num(mix_r, nan=0.0, posinf=1.0, neginf=-1.0) * 0.95).astype(np.float32)

    # Compute per-frame audio RMS (30fps) for live audio-reactive equalizer
    fps = 30
    total_frames = max(1, int(math.ceil(total_duration * fps)))
    eq_src = voice if has_voice else (0.5 * (mix_l + mix_r))
    rms_per_frame = []
    spf = sr / float(fps)
    for fi_idx in range(total_frames):
        a = int(fi_idx * spf)
        b = min(n_samples, int((fi_idx + 1) * spf))
        if b > a:
            val = float(np.sqrt(np.mean(eq_src[a:b] ** 2)))
            rms_per_frame.append(clamp(val * 3.8, 0.04, 1.0))
        else:
            rms_per_frame.append(0.05)

    # Write raw stereo 16-bit WAV
    raw_wav = out_wav_path + ".raw.wav"
    interleaved = np.empty(n_samples * 2, dtype=np.int16)
    interleaved[0::2] = np.clip(mix_l * 32767.0, -32767, 32767).astype(np.int16)
    interleaved[1::2] = np.clip(mix_r * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(interleaved.tobytes())

    # Apply broadcast/Reels loudness normalization via ffmpeg loudnorm
    target_lufs = float(cfg.get("target_lufs", -13))
    target_lufs = clamp(target_lufs, -20.0, -9.0)
    af = f"acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120,loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=11"
    cmd = [
        ffmpeg_exe,
        "-y",
        "-i",
        raw_wav,
        "-af",
        af,
        "-ar",
        str(sr),
        "-ac",
        "2",
        out_wav_path,
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if res.returncode != 0 or not os.path.exists(out_wav_path):
        print("[warn] ffmpeg loudnorm failed; using raw mixed WAV.")
        shutil.move(raw_wav, out_wav_path)
    else:
        try:
            os.remove(raw_wav)
        except OSError:
            pass

    return rms_per_frame


# ---------------------------------------------------------------------------
# UI Primitives & Live Kinetic Word Captions
# ---------------------------------------------------------------------------
def _draw_kicker_pill(draw, x, y, text, theme, alpha=1.0, use_danger=False):
    f_mono = get_font("mono_bold", 24)
    lbl = clean_display_text(text).upper()
    tw, th = text_size(f_mono, lbl)
    col = theme["danger"] if use_danger else theme["accent"]
    fill = (col[0], col[1], col[2], 32)
    pad_x, pad_y = 22, 10
    x1 = min(SAFE_R, x + tw + pad_x * 2 + 20)
    y1 = y + th + pad_y * 2 + 2
    draw.rounded_rectangle(
        [x, y, x1, y1],
        radius=(y1 - y) // 2,
        fill=rgba(fill, alpha),
        outline=rgba(col, alpha * 0.88),
        width=2,
    )
    # Small glowing indicator dot
    dot_y = (y + y1) // 2
    draw.ellipse([x + 16, dot_y - 5, x + 26, dot_y + 5], fill=rgba(col, alpha))
    draw.text((x + 36, y + pad_y - 2), lbl, font=f_mono, fill=rgba(col, alpha))
    return y1


def _draw_live_captions(draw, st, words, theme, alpha=1.0):
    """Word-by-word kinetic caption pill synced to edge-tts WordBoundary timestamps."""
    if not words:
        return
    # Group words into chunks of 4 words max (or <=26 chars)
    chunks = []
    cur = []
    cur_chars = 0
    for w in words:
        wlen = len(w["text"])
        if cur and (len(cur) >= 4 or cur_chars + wlen > 25):
            chunks.append(cur)
            cur = [w]
            cur_chars = wlen
        else:
            cur.append(w)
            cur_chars += wlen + 1
    if cur:
        chunks.append(cur)

    # Pick active chunk
    active_chunk = chunks[0]
    active_word_idx = 0
    for ch in chunks:
        c_start = ch[0]["start"]
        c_end = ch[-1]["start"] + ch[-1]["dur"] + 0.12
        if st >= c_start - 0.08:
            active_chunk = ch
        if c_start - 0.08 <= st <= c_end:
            active_chunk = ch
            break

    for wi, w in enumerate(active_chunk):
        if st >= w["start"] - 0.03:
            active_word_idx = wi

    f_cap = get_font("body_bold", 34)
    space_w = text_size(f_cap, " ")[0] + 16
    word_widths = [text_size(f_cap, w["text"])[0] for w in active_chunk]
    total_w = sum(word_widths) + space_w * max(0, len(active_chunk) - 1)
    # Shrink slightly if chunk is wide
    if total_w > SAFE_W - 64:
        f_cap = get_font("body_bold", 28)
        space_w = text_size(f_cap, " ")[0] + 12
        word_widths = [text_size(f_cap, w["text"])[0] for w in active_chunk]
        total_w = sum(word_widths) + space_w * max(0, len(active_chunk) - 1)

    _, ch_h = text_size(f_cap, "Ag")
    pill_w = min(SAFE_W, total_w + 56)
    pill_h = ch_h + 34
    px0 = SAFE_CX - pill_w // 2
    py0 = 1218
    px1 = px0 + pill_w
    py1 = py0 + pill_h

    draw.rounded_rectangle(
        [px0, py0, px1, py1],
        radius=20,
        fill=rgba((10, 14, 22, 232), alpha),
        outline=rgba(theme["card_border"], alpha * 0.9),
        width=2,
    )

    cur_x = SAFE_CX - total_w // 2
    ty = py0 + (pill_h - ch_h) // 2 - 2
    accent = theme["accent"]
    for wi, (w, ww) in enumerate(zip(active_chunk, word_widths)):
        if wi == active_word_idx:
            # Active spoken word highlight pill
            draw.rounded_rectangle(
                [cur_x - 10, ty - 6, cur_x + ww + 10, ty + ch_h + 8],
                radius=11,
                fill=rgba(accent, alpha),
            )
            draw.text((cur_x, ty), w["text"], font=f_cap, fill=rgba((8, 11, 16, 255), alpha))
        else:
            col = WHITE if wi < active_word_idx else SLATE
            draw.text((cur_x, ty), w["text"], font=f_cap, fill=rgba(col, alpha))
        cur_x += ww + space_w


# ---------------------------------------------------------------------------
# Six Composable Animated Scene Renderers (Strict Safe Zone: x=[72..888], y=[295..1185])
# ---------------------------------------------------------------------------
def _draw_layout_hook_punch(draw, sc, st, dur, theme, alpha, slide_y, is_first_scene=False):
    accent = theme["accent"]
    kicker = sc.get("kicker", "AI LAB")
    headline = clean_display_text(sc.get("headline", ""))
    subtext = clean_display_text(sc.get("subtext", ""))

    # Punch-in scale illusion on Scene 0 (starts fully visible alpha=1.0 at t=0.00s!)
    if is_first_scene and st < 0.14:
        p = ease_out(st / 0.14)
        base_sz = int(112 + (1.0 - p) * 10)
        y_off = int((1.0 - p) * -10)
    else:
        base_sz = 108
        y_off = slide_y

    y = 335 + y_off
    ky1 = _draw_kicker_pill(draw, SAFE_L, y, kicker, theme, alpha=alpha)

    f_h1, h_lines, _ = fit_text_block(headline, "display", base_sz, 64, SAFE_W, 4)
    hl_set = _extract_highlight_set(headline, sc.get("highlight_words"))
    y_after_h = draw_highlighted_lines(
        draw, SAFE_L, ky1 + 38, h_lines, f_h1, WHITE, accent, hl_set, alpha=alpha, line_gap=20, max_w=SAFE_W
    )

    if subtext:
        sub_a = alpha if is_first_scene else alpha * ease_out(clamp(st / 0.18))
        sub_font, sub_lines, sub_sz = fit_text_block(subtext, "body", 42, 32, SAFE_W - 44, 4)
        sy0 = min(y_after_h + 34, 960)
        line_h = sub_sz + 14
        block_h = len(sub_lines) * line_h
        # Thick editorial accent bar on left (no clunky thin-bordered box!)
        draw.rounded_rectangle(
            [SAFE_L, sy0 + 4, SAFE_L + 8, sy0 + max(42, block_h - 4)],
            radius=4,
            fill=rgba(accent, sub_a),
        )
        cur_y = sy0
        for sl in sub_lines:
            draw.text((SAFE_L + 30, cur_y), sl, font=sub_font, fill=rgba(SLATE if len(sub_lines) > 2 else WHITE, sub_a))
            cur_y += line_h


def _draw_layout_terminal_log(draw, sc, st, dur, theme, alpha, slide_y):
    accent = theme["accent"]
    danger = theme["danger"]
    kicker = sc.get("kicker", "LIVE CODE")
    headline = clean_display_text(sc.get("headline", ""))
    subtext = clean_display_text(sc.get("subtext", ""))
    vdata = sc.get("visual_data") or {}
    lines = vdata.get("lines") or []
    if not lines:
        lines = [f"$ {headline.lower()[:34]}", subtext or "status: executing..."]

    ky1 = _draw_kicker_pill(draw, SAFE_L, 298 + slide_y, kicker, theme, alpha=alpha)
    f_h, h_lines, _ = fit_text_block(headline, "display", 66, 46, SAFE_W, 2)
    hl_set = _extract_highlight_set(headline, sc.get("highlight_words"))
    y_after = draw_highlighted_lines(
        draw, SAFE_L, ky1 + 22, h_lines, f_h, WHITE, accent, hl_set, alpha=alpha, line_gap=12, max_w=SAFE_W
    )

    # Terminal window card
    tx0, ty0, tx1, ty1 = SAFE_L, max(y_after + 24, 515) + slide_y, SAFE_R, 1145 + slide_y
    ty1 = min(ty1, 1175)
    draw.rounded_rectangle(
        [tx0, ty0, tx1, ty1],
        radius=22,
        fill=rgba((10, 14, 22, 245), alpha),
        outline=rgba(theme["card_border"], alpha),
        width=2,
    )
    # Top chrome bar
    draw.rounded_rectangle([tx0 + 2, ty0 + 2, tx1 - 2, ty0 + 48], radius=20, fill=rgba((20, 28, 42, 245), alpha))
    draw.rectangle([tx0 + 2, ty0 + 28, tx1 - 2, ty0 + 48], fill=rgba((20, 28, 42, 245), alpha))
    for di, dcol in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = tx0 + 28 + di * 24
        cy = ty0 + 25
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=rgba(dcol, alpha))
    f_tab = get_font("mono", 20)
    draw.text((tx0 + 114, ty0 + 14), "ai-to-1k // runtime.log", font=f_tab, fill=rgba(SLATE, alpha))

    # Progressive character typing across 78% of scene duration
    f_code = get_font("mono_bold", 27)
    wrapped_rows = []
    for raw_ln in lines[:8]:
        s = str(raw_ln)
        for wl in wrap_balanced(s, f_code, (tx1 - tx0) - 56, max_lines=2):
            wrapped_rows.append((s, wl))
    wrapped_rows = wrapped_rows[:11]

    total_chars = sum(len(r[1]) for r in wrapped_rows)
    type_progress = clamp(st / max(0.45, dur * 0.72))
    # Guarantee at least 18 chars visible immediately at frame 0 of scene
    chars_to_show = max(18, int(total_chars * type_progress))

    cy = ty0 + 68
    rem = chars_to_show
    cursor_pos = None
    for raw_src, row_txt in wrapped_rows:
        if rem <= 0:
            break
        visible = row_txt[:rem]
        rem -= len(row_txt)
        up = raw_src.upper()
        if raw_src.lstrip().startswith(("$", ">")):
            col = accent
        elif any(k in up for k in ("ERROR", "FAIL", "100%", "0.65S", "SKIP", "WARN", "- ")):
            col = danger
        elif any(k in up for k in ("OK", "PASS", "LIVE", "DONE", "READY", "+ ", "FIX")):
            col = theme["accent2"]
        elif raw_src.lstrip().startswith("#"):
            col = SLATE
        else:
            col = WHITE
        draw.text((tx0 + 28, cy), visible, font=f_code, fill=rgba(col, alpha))
        vw, vh = text_size(f_code, visible)
        cursor_pos = (tx0 + 28 + vw + 6, cy + 2, vh)
        cy += 44
        if cy > ty1 - 52:
            break

    # Blinking block cursor
    if cursor_pos and int(st * 5.0) % 2 == 0:
        cx, cy_c, ch = cursor_pos
        draw.rectangle([cx, cy_c, min(tx1 - 20, cx + 14), cy_c + max(24, ch)], fill=rgba(accent, alpha))


def _animate_stat_string(stat_str, progress):
    """Animate the first numeric value inside stat string (e.g. '0.65s' -> '0.42s', '100%' -> '84%')."""
    s = str(stat_str or "")
    m = re.search(r"(-?\d+(?:,\d+)*(?:\.\d+)?)", s)
    if not m:
        return s
    raw_num = m.group(1)
    has_comma = "," in raw_num
    decimals = len(raw_num.split(".")[1]) if "." in raw_num else 0
    target = float(raw_num.replace(",", ""))
    val = target * ease_out(progress)
    if decimals > 0:
        formatted = f"{val:,.{decimals}f}" if has_comma else f"{val:.{decimals}f}"
    else:
        formatted = f"{int(round(val)):,}" if has_comma else f"{int(round(val))}"
    return s[: m.start(1)] + formatted + s[m.end(1) :]


def _draw_layout_data_card(draw, sc, st, dur, theme, alpha, slide_y):
    accent = theme["accent"]
    danger = theme["danger"]
    kicker = sc.get("kicker", "LIVE DATA")
    headline = clean_display_text(sc.get("headline", ""))
    subtext = clean_display_text(sc.get("subtext", ""))
    vdata = sc.get("visual_data") or {}
    stat = str(vdata.get("stat", "") or "").strip()
    stat_label = clean_display_text(vdata.get("stat_label", "") or "").upper()
    bars = vdata.get("bars") or []

    ky1 = _draw_kicker_pill(draw, SAFE_L, 298 + slide_y, kicker, theme, alpha=alpha)
    f_h, h_lines, _ = fit_text_block(headline, "display", 62, 44, SAFE_W, 2)
    hl_set = _extract_highlight_set(headline, sc.get("highlight_words"))
    y = draw_highlighted_lines(
        draw, SAFE_L, ky1 + 20, h_lines, f_h, WHITE, accent, hl_set, alpha=alpha, line_gap=12, max_w=SAFE_W
    )
    y += 22

    # Hero Metric Stat Card
    if stat:
        card_h = 196
        is_bad = any(k in stat_label for k in ("SKIP", "DROP", "FAIL", "LOSS", "0.65")) or stat in ("0", "0.65s", "100%")
        stat_col = danger if is_bad else accent
        draw.rounded_rectangle(
            [SAFE_L, y, SAFE_R, y + card_h],
            radius=24,
            fill=rgba(theme["card"], alpha),
            outline=rgba(stat_col, alpha * 0.85),
            width=2,
        )
        draw.rounded_rectangle([SAFE_L, y + 24, SAFE_L + 8, y + card_h - 24], radius=4, fill=rgba(stat_col, alpha))
        anim_stat = _animate_stat_string(stat, clamp(st / 0.55))
        has_lower = any(ch.islower() for ch in anim_stat)
        stat_role = "display" if has_lower else "condensed"
        stat_sz = 104 if has_lower else 118
        f_stat = get_font(stat_role, stat_sz)
        if text_size(f_stat, anim_stat)[0] > SAFE_W - 80:
            f_stat = get_font(stat_role, 82)
        draw.text((SAFE_L + 36, y + (22 if has_lower else 18)), anim_stat, font=f_stat, fill=rgba(stat_col, alpha))
        if stat_label:
            f_sl = get_font("mono_bold", 24)
            draw.text((SAFE_L + 38, y + card_h - 46), stat_label, font=f_sl, fill=rgba(SLATE, alpha))
        y += card_h + 24

    # Animated Bar Chart Card
    if bars:
        bars = bars[:5]
        max_val = max([float(b.get("value", 0) or 0) for b in bars] + [1.0])
        row_h = min(84, max(64, (1150 - y - 36) // max(1, len(bars))))
        chart_h = len(bars) * row_h + 36
        draw.rounded_rectangle(
            [SAFE_L, y, SAFE_R, min(1178, y + chart_h)],
            radius=24,
            fill=rgba(theme["card"], alpha),
            outline=rgba(theme["card_border"], alpha),
            width=2,
        )
        f_lbl = get_font("mono_bold", 24)
        f_val = get_font("mono_bold", 26)
        unit = str(vdata.get("unit", "") or "")
        by = y + 22
        for bi, bar in enumerate(bars):
            lbl = clean_display_text(bar.get("label", f"#{bi+1}"))[:16]
            val = float(bar.get("value", 0) or 0)
            disp = str(bar.get("display", f"{val:g}{unit}"))
            p = ease_out(clamp((st - bi * 0.07) / 0.45))
            frac = clamp((val / max_val) * p)

            # Label & value row
            draw.text((SAFE_L + 28, by), lbl, font=f_lbl, fill=rgba(WHITE, alpha))
            vw, _ = text_size(f_val, disp)
            is_peak = val >= max_val * 0.98
            b_col = danger if (is_peak and any(k in (headline + stat_label).upper() for k in ("SKIP", "SWIPE", "DROP", "WORST"))) else (accent if is_peak else theme["accent2"])
            draw.text((SAFE_R - 28 - vw, by), disp, font=f_val, fill=rgba(b_col, alpha))

            # Bar track & fill
            track_y = by + 34
            track_x0 = SAFE_L + 28
            track_x1 = SAFE_R - 28
            draw.rounded_rectangle([track_x0, track_y, track_x1, track_y + 18], radius=9, fill=rgba((28, 38, 54, 235), alpha))
            fw = max(18, int((track_x1 - track_x0) * frac))
            draw.rounded_rectangle([track_x0, track_y, track_x0 + fw, track_y + 18], radius=9, fill=rgba(b_col, alpha))
            by += row_h
        y += chart_h + 16
    elif subtext:
        sf, sls, ssz = fit_text_block(subtext, "body", 40, 30, SAFE_W - 20, 4)
        for sl in sls:
            draw.text((SAFE_L, y), sl, font=sf, fill=rgba(WHITE, alpha))
            y += ssz + 14


def _draw_layout_split_vs(draw, sc, st, dur, theme, alpha, slide_y):
    accent = theme["accent"]
    accent2 = theme["accent2"]
    danger = theme["danger"]
    kicker = sc.get("kicker", "COMPARISON")
    headline = clean_display_text(sc.get("headline", ""))
    vdata = sc.get("visual_data") or {}

    left_label = clean_display_text(vdata.get("left_label", "BEFORE")).upper()
    left_text = clean_display_text(vdata.get("left_text", sc.get("subtext", "")))
    right_label = clean_display_text(vdata.get("right_label", "AFTER")).upper()
    right_text = clean_display_text(vdata.get("right_text", ""))

    ky1 = _draw_kicker_pill(draw, SAFE_L, 298 + slide_y, kicker, theme, alpha=alpha)
    f_h, h_lines, _ = fit_text_block(headline, "display", 62, 44, SAFE_W, 2)
    hl_set = _extract_highlight_set(headline, sc.get("highlight_words"))
    y = draw_highlighted_lines(
        draw, SAFE_L, ky1 + 18, h_lines, f_h, WHITE, accent, hl_set, alpha=alpha, line_gap=10, max_w=SAFE_W
    )

    top_y0 = max(y + 24, 505) + slide_y
    card_h = 285
    gap = 42
    bot_y0 = top_y0 + card_h + gap
    if bot_y0 + card_h > 1175:
        card_h = (1175 - top_y0 - gap) // 2
        bot_y0 = top_y0 + card_h + gap

    # Panel A (Top)
    col_a = danger if any(k in left_label for k in ("BEFORE", "OLD", "BAD", "MYTH", "HUMAN")) else accent2
    draw.rounded_rectangle(
        [SAFE_L, top_y0, SAFE_R, top_y0 + card_h],
        radius=24,
        fill=rgba(theme["card"], alpha),
        outline=rgba(col_a, alpha * 0.85),
        width=2,
    )
    draw.rounded_rectangle([SAFE_L, top_y0 + 22, SAFE_L + 8, top_y0 + card_h - 22], radius=4, fill=rgba(col_a, alpha))
    f_tag = get_font("mono_bold", 24)
    tw_a, th_a = text_size(f_tag, left_label)
    draw.rounded_rectangle(
        [SAFE_L + 30, top_y0 + 22, SAFE_L + 30 + tw_a + 32, top_y0 + 22 + th_a + 16],
        radius=12,
        fill=rgba((col_a[0], col_a[1], col_a[2], 36), alpha),
    )
    draw.text((SAFE_L + 46, top_y0 + 29), left_label, font=f_tag, fill=rgba(col_a, alpha))
    f_pa, a_lines, a_sz = fit_text_block(left_text, "body_bold", 42, 30, SAFE_W - 64, 3)
    ay = top_y0 + 82
    for al in a_lines:
        draw.text((SAFE_L + 32, ay), al, font=f_pa, fill=rgba(WHITE, alpha))
        ay += a_sz + 12

    # Panel B (Bottom — punches in quickly at 0.16s)
    p_b = ease_out(clamp((st - 0.12) / 0.22))
    b_alpha = alpha * (0.25 + 0.75 * p_b)
    b_slide = int((1.0 - p_b) * 26)
    by0 = bot_y0 + b_slide
    draw.rounded_rectangle(
        [SAFE_L, by0, SAFE_R, by0 + card_h],
        radius=24,
        fill=rgba(theme["card"], b_alpha),
        outline=rgba(accent, b_alpha * 0.95),
        width=3,
    )
    draw.rounded_rectangle([SAFE_L, by0 + 22, SAFE_L + 8, by0 + card_h - 22], radius=4, fill=rgba(accent, b_alpha))
    tw_b, th_b = text_size(f_tag, right_label)
    draw.rounded_rectangle(
        [SAFE_L + 30, by0 + 22, SAFE_L + 30 + tw_b + 32, by0 + 22 + th_b + 16],
        radius=12,
        fill=rgba((accent[0], accent[1], accent[2], 38), b_alpha),
    )
    draw.text((SAFE_L + 46, by0 + 29), right_label, font=f_tag, fill=rgba(accent, b_alpha))
    f_pb, b_lines, b_sz = fit_text_block(right_text, "body_bold", 42, 30, SAFE_W - 64, 3)
    by_txt = by0 + 82
    for bl in b_lines:
        draw.text((SAFE_L + 32, by_txt), bl, font=f_pb, fill=rgba(WHITE, b_alpha))
        by_txt += b_sz + 12

    # Glowing VS badge centered on seam
    vs_r = int(38 * (0.75 + 0.25 * ease_out_back(clamp((st - 0.08) / 0.25))))
    vcx, vcy = SAFE_CX, top_y0 + card_h + gap // 2
    draw.ellipse([vcx - vs_r, vcy - vs_r, vcx + vs_r, vcy + vs_r], fill=rgba(theme["bg"], alpha), outline=rgba(accent, alpha), width=3)
    f_vs = get_font("display", 30)
    vw, vh = text_size(f_vs, "VS")
    draw.text((vcx - vw // 2, vcy - vh // 2 - 2), "VS", font=f_vs, fill=rgba(accent, alpha))


def _draw_layout_quiz_timer(draw, sc, st, dur, theme, alpha, slide_y, countdown_end):
    accent = theme["accent"]
    danger = theme["danger"]
    kicker = sc.get("kicker", "BRAIN TEST")
    vdata = sc.get("visual_data") or {}
    prompt_txt = clean_display_text(vdata.get("prompt") or sc.get("headline", ""))
    answer_txt = clean_display_text(vdata.get("answer") or sc.get("subtext", ""))
    answer_note = clean_display_text(vdata.get("answer_note") or (sc.get("subtext", "") if vdata.get("answer") else ""))

    ky1 = _draw_kicker_pill(draw, SAFE_L, 298 + slide_y, kicker, theme, alpha=alpha)

    # Prompt Card (always visible from st=0.00s!)
    f_p, p_lines, p_sz = fit_text_block(prompt_txt, "display", 66, 44, SAFE_W - 64, 4)
    p_card_h = max(210, len(p_lines) * (p_sz + 14) + 64)
    py0 = ky1 + 24
    draw.rounded_rectangle(
        [SAFE_L, py0, SAFE_R, py0 + p_card_h],
        radius=26,
        fill=rgba(theme["card"], alpha),
        outline=rgba(theme["card_border"], alpha),
        width=2,
    )
    hl_set = _extract_highlight_set(prompt_txt, sc.get("highlight_words"))
    draw_highlighted_lines(
        draw, SAFE_L + 32, py0 + 32, p_lines, f_p, WHITE, accent, hl_set, alpha=alpha, line_gap=14, max_w=SAFE_W - 64
    )

    area_y0 = py0 + p_card_h + 36
    if st < countdown_end:
        # Countdown active
        rem_sec = max(0.0, countdown_end - st)
        disp_num = str(int(math.ceil(rem_sec)))
        frac = clamp(rem_sec / max(0.01, countdown_end))

        # Pulsing circular timer ring
        rcx, rcy = SAFE_CX, min(915, area_y0 + 135)
        rad = 112
        draw.ellipse([rcx - rad, rcy - rad, rcx + rad, rcy + rad], fill=rgba(theme["card"], alpha), outline=rgba((36, 48, 66, 230), alpha), width=12)
        # Progress arc
        ring_col = danger if rem_sec <= 1.0 else accent
        start_deg = -90
        end_deg = -90 + int(360 * frac)
        draw.arc([rcx - rad, rcy - rad, rcx + rad, rcy + rad], start=start_deg, end=end_deg, fill=rgba(ring_col, alpha), width=12)

        f_num = get_font("condensed", 136)
        nw, nh = text_size(f_num, disp_num)
        draw.text((rcx - nw // 2, rcy - nh // 2 - 12), disp_num, font=f_num, fill=rgba(ring_col, alpha))

        # Draining bar beneath
        bar_y = rcy + rad + 42
        draw.rounded_rectangle([SAFE_L, bar_y, SAFE_R, bar_y + 18], radius=9, fill=rgba((26, 36, 52, 235), alpha))
        draw.rounded_rectangle([SAFE_L, bar_y, SAFE_L + max(18, int(SAFE_W * frac)), bar_y + 18], radius=9, fill=rgba(ring_col, alpha))
        f_hint = get_font("mono_bold", 24)
        hint_lbl = "LOCK IN YOUR ANSWER..."
        hw, _ = text_size(f_hint, hint_lbl)
        draw.text((SAFE_CX - hw // 2, bar_y + 32), hint_lbl, font=f_hint, fill=rgba(SLATE, alpha))
    else:
        # Reveal Answer Card!
        rst = st - countdown_end
        rp = ease_out_back(clamp(rst / 0.22))
        r_slide = int((1.0 - clamp(rp)) * 28)
        ay0 = area_y0 + r_slide
        a_h = min(400, 1175 - ay0)
        # Subtle flash glow on reveal moment
        flash = clamp(1.0 - rst / 0.20)
        bg_fill = (
            min(255, int(theme["card"][0] + accent[0] * 0.22 * flash)),
            min(255, int(theme["card"][1] + accent[1] * 0.22 * flash)),
            min(255, int(theme["card"][2] + accent[2] * 0.22 * flash)),
            242,
        )
        draw.rounded_rectangle(
            [SAFE_L, ay0, SAFE_R, ay0 + a_h],
            radius=26,
            fill=rgba(bg_fill, alpha),
            outline=rgba(accent, alpha),
            width=3,
        )
        f_tag = get_font("mono_bold", 24)
        draw.text((SAFE_L + 32, ay0 + 26), "ANSWER", font=f_tag, fill=rgba(accent, alpha))
        f_ans, a_lines, a_sz = fit_text_block(answer_txt, "display", 66, 42, SAFE_W - 64, 3)
        ny = ay0 + 68
        for al in a_lines:
            draw.text((SAFE_L + 32, ny), al, font=f_ans, fill=rgba(WHITE, alpha))
            ny += a_sz + 12
        if answer_note:
            f_nt, n_lines, n_sz = fit_text_block(answer_note, "body", 34, 26, SAFE_W - 64, 3)
            ny += 12
            for nl in n_lines:
                if ny + n_sz < ay0 + a_h - 14:
                    draw.text((SAFE_L + 32, ny), nl, font=f_nt, fill=rgba(SLATE, alpha))
                    ny += n_sz + 10


def _draw_layout_list_cards(draw, sc, st, dur, theme, alpha, slide_y):
    accent = theme["accent"]
    kicker = sc.get("kicker", "KEY TAKEAWAYS")
    headline = clean_display_text(sc.get("headline", ""))
    vdata = sc.get("visual_data") or {}
    items = vdata.get("items") or []
    if not items:
        sub = str(sc.get("subtext", "") or "")
        items = [p.strip() for p in re.split(r"[;\n•]+", sub) if p.strip()] or [headline]
    items = items[:4]

    ky1 = _draw_kicker_pill(draw, SAFE_L, 298 + slide_y, kicker, theme, alpha=alpha)
    f_h, h_lines, _ = fit_text_block(headline, "display", 64, 44, SAFE_W, 2)
    hl_set = _extract_highlight_set(headline, sc.get("highlight_words"))
    y = draw_highlighted_lines(
        draw, SAFE_L, ky1 + 18, h_lines, f_h, WHITE, accent, hl_set, alpha=alpha, line_gap=12, max_w=SAFE_W
    )
    y += 26

    avail_h = max(320, 1170 - y)
    gap = 18
    card_h = min(148, max(108, (avail_h - gap * (len(items) - 1)) // len(items)))
    f_num = get_font("mono_bold", 28)

    for idx, item in enumerate(items):
        delay = idx * 0.16
        p = ease_out(clamp((st - delay) / 0.22)) if idx > 0 else 1.0
        ia = alpha * (0.15 + 0.85 * p)
        ix_off = int((1.0 - p) * 32)
        cy0 = y + idx * (card_h + gap)
        is_last = idx == len(items) - 1
        draw.rounded_rectangle(
            [SAFE_L + ix_off, cy0, SAFE_R + ix_off, cy0 + card_h],
            radius=22,
            fill=rgba(theme["card"], ia),
            outline=rgba(accent if is_last else theme["card_border"], ia * (0.95 if is_last else 0.9)),
            width=2,
        )
        # Number badge
        bx0 = SAFE_L + ix_off + 24
        by0 = cy0 + (card_h - 62) // 2
        draw.rounded_rectangle(
            [bx0, by0, bx0 + 62, by0 + 62],
            radius=14,
            fill=rgba(theme["pill_bg"], ia),
            outline=rgba(accent, ia * 0.9),
            width=2,
        )
        ntxt = f"{idx + 1:02d}"
        nw, nh = text_size(f_num, ntxt)
        draw.text((bx0 + (62 - nw) // 2, by0 + (62 - nh) // 2 - 2), ntxt, font=f_num, fill=rgba(accent, ia))

        # Item text
        txt = clean_display_text(item)
        f_it, it_lines, it_sz = fit_text_block(txt, "body_bold", 36, 26, SAFE_W - 134, 2)
        lh = it_sz + 8
        ty = cy0 + (card_h - len(it_lines) * lh) // 2
        for il in it_lines:
            draw.text((bx0 + 82, ty), il, font=f_it, fill=rgba(WHITE, ia))
            ty += lh


# ---------------------------------------------------------------------------
# Main 9:16 High-Retention Reel Renderer
# ---------------------------------------------------------------------------
def render_reel(
    day_num,
    followers,
    goal,
    scenes,
    out_dir,
    scene_len=2.4,
    config=None,
):
    """Render a snappy voiceover-driven vertical 1080x1920 (9:16) H.264/AAC Reel MP4 + cover JPEG."""
    os.makedirs(out_dir, exist_ok=True)
    cfg = {
        "renderer": "hyperframes",
        "voice": "en-US-AndrewNeural",
        "voice_rate": "+10%",
        "enable_tts": True,
        "visual_theme": "auto",
        "target_lufs": -13,
        "show_follower_bar": False,
    }
    if isinstance(config, dict):
        cfg.update(config)

    # Dispatch to HeyGen HyperFrames renderer by default, with seamless Pillow fallback
    want_renderer = str(cfg.get("renderer", "hyperframes") or "hyperframes").strip().lower()
    env_override = os.environ.get("REEL_RENDERER", "").strip().lower()
    if want_renderer == "hyperframes" and env_override != "pillow":
        try:
            try:
                import hyperframes_renderer as _hf_renderer
            except ImportError:
                from cloud import hyperframes_renderer as _hf_renderer
            return _hf_renderer.render_reel_hyperframes(
                day_num=day_num,
                followers=followers,
                goal=goal,
                scenes=scenes,
                out_dir=out_dir,
                scene_len=scene_len,
                config=cfg,
            )
        except Exception as exc:
            print(f"[warn] HyperFrames renderer failed ({exc}); falling back to Pillow renderer.")

    fps = 30
    scenes = list(scenes or [])[:7]
    if not scenes:
        raise ValueError("render_reel requires at least one scene")

    theme = resolve_theme(day_num, cfg.get("visual_theme", "auto"))
    accent = theme["accent"]
    ffmpeg_exe = _get_ffmpeg_exe()

    mp4_path = os.path.join(out_dir, f"day-{day_num:02d}-reel.mp4")
    cover_path = os.path.join(out_dir, f"day-{day_num:02d}-cover.jpg")

    with tempfile.TemporaryDirectory(prefix="aito1k_render_") as tmp_dir:
        wav_path = os.path.join(tmp_dir, "mix.wav")
        tracks, total_duration, tts_ok = _prepare_scene_timings(
            scenes, cfg, scene_len, ffmpeg_exe, tmp_dir
        )

        # Annotate quiz countdown durations on track dicts for audio tick sync
        for tr, sc in zip(tracks, scenes):
            layout = str(sc.get("layout", "hook_punch") or "hook_punch").strip().lower()
            tr["layout"] = layout
            if layout == "quiz_timer":
                vdata = sc.get("visual_data") or {}
                req_cd = float(vdata.get("countdown_seconds", 3) or 3)
                tr["countdown_end"] = clamp(req_cd, 1.5, max(1.5, tr["dur"] * 0.62))

        rms_per_frame = _synthesize_backing_and_mix(
            tracks, total_duration, theme, cfg, ffmpeg_exe, wav_path
        )
        print(
            f"[render] Day {day_num:02d} | {len(scenes)} scenes | {total_duration:.2f}s | "
            f"tts={'on' if tts_ok else 'fallback'} | theme={cfg.get('visual_theme', 'auto')}"
        )

        total_frames = max(1, int(math.ceil(total_duration * fps)))
        # Pre-render slightly oversized background for smooth zero-cost drift/parallax
        pad_w, pad_h = 80, 120
        base_bg_big = make_dark_tech_canvas(W + pad_w, H + pad_h, glow_top=True, theme=theme)

        # Deterministic floating bokeh particles
        particles = []
        for pi in range(22):
            seed_a = (pi * 97 + day_num * 31) % 997
            px = int((seed_a / 997.0) * W)
            py = int(((pi * 193 + day_num * 53) % 991) / 991.0 * H)
            pr = 2 + (pi % 4)
            spd = 18.0 + (pi % 5) * 9.0
            particles.append((px, py, pr, spd, pi * 0.7))

        f_hud = get_font("mono_bold", 25)
        f_mono_xs = get_font("mono_bold", 22)
        show_follower_bar = bool(cfg.get("show_follower_bar", False))

        cmd = [
            ffmpeg_exe,
            "-y",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-s",
            f"{W}x{H}",
            "-pix_fmt",
            "rgb24",
            "-r",
            str(fps),
            "-i",
            "-",
            "-i",
            wav_path,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            mp4_path,
        ]

        # Cover captured cleanly at t=0.20s (Scene 1 fully punched in, crisp hero frame)
        cover_frame_idx = min(total_frames - 1, int(0.20 * fps))
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for idx in range(total_frames):
                t = idx / float(fps)
                # Find active scene track
                tr = tracks[-1]
                for cand in tracks:
                    if t < cand["end"]:
                        tr = cand
                        break
                s_idx = tr["index"]
                sc = scenes[s_idx]
                st = max(0.0, t - tr["start"])
                dur = tr["dur"]
                layout = tr["layout"]

                # Smooth parallax background viewport drift (direct RGB + RGBA draw = 5x faster!)
                dx = int((0.5 + 0.5 * math.sin(t * 0.42)) * pad_w)
                dy = int((0.5 + 0.5 * math.cos(t * 0.31)) * pad_h)
                frame = base_bg_big.crop((dx, dy, dx + W, dy + H))
                draw = ImageDraw.Draw(frame, "RGBA")

                # Floating ambient particles
                for px, py, pr, spd, phase in particles:
                    cy_p = int((py - t * spd) % H)
                    cx_p = int((px + math.sin(t * 0.8 + phase) * 14) % W)
                    pa = 0.14 + 0.18 * (0.5 + 0.5 * math.sin(t * 2.2 + phase))
                    pcol = accent if pr % 2 == 0 else theme["accent2"]
                    draw.ellipse([cx_p - pr, cy_p - pr, cx_p + pr, cy_p + pr], fill=rgba(pcol, pa))

                # Subtle transition flash pulse on scene cut (>0)
                if s_idx > 0 and st < 0.10:
                    f_a = (1.0 - st / 0.10) * 0.25
                    draw.rectangle([0, 0, W, 12], fill=rgba(accent, f_a * 2.2))

                # Top segmented progress bar (story-style momentum inside safe zone y=214)
                n_sc = len(tracks)
                seg_gap = 10
                seg_w = (SAFE_W - seg_gap * (n_sc - 1)) / float(n_sc)
                for si in range(n_sc):
                    sx0 = int(SAFE_L + si * (seg_w + seg_gap))
                    sx1 = int(sx0 + seg_w)
                    draw.rounded_rectangle([sx0, 214, sx1, 220], radius=3, fill=(255, 255, 255, 36))
                    if si < s_idx:
                        draw.rounded_rectangle([sx0, 214, sx1, 220], radius=3, fill=rgba(accent, 0.92))
                    elif si == s_idx:
                        fill_px = max(6, int((sx1 - sx0) * clamp(st / max(0.05, dur))))
                        draw.rounded_rectangle([sx0, 214, sx0 + fill_px, 220], radius=3, fill=rgba(accent, 1.0))

                # Compact Top HUD (`DAY XX // AI LAB` + live audio-reactive equalizer)
                pulse = 0.55 + 0.45 * math.sin(t * 6.0)
                draw.ellipse([SAFE_L, 245, SAFE_L + 12, 257], fill=rgba(accent, pulse))
                draw.text((SAFE_L + 22, 238), f"DAY {day_num:02d} // AI LAB", font=f_hud, fill=rgba(SLATE, 0.95))

                # Live 14-bar audio-reactive equalizer on top-right inside safe zone (x <= 888)
                rms = rms_per_frame[min(idx, len(rms_per_frame) - 1)]
                eq_bars = 14
                eq_w = 6
                eq_gap = 5
                eq_x0 = SAFE_R - (eq_bars * (eq_w + eq_gap) - eq_gap)
                eq_cy = 252
                for bi in range(eq_bars):
                    wave_mod = 0.45 + 0.55 * abs(math.sin(t * 14.0 + bi * 0.72))
                    bh = max(4, int(26 * rms * wave_mod))
                    bx = eq_x0 + bi * (eq_w + eq_gap)
                    draw.rounded_rectangle([bx, eq_cy - bh // 2, bx + eq_w, eq_cy + bh // 2], radius=3, fill=rgba(accent, 0.85))

                # ZERO blank Frame 0: Scene 0 starts at alpha=1.0; subsequent scenes use snappy 0.09s slide-in (never 0.0)
                if s_idx == 0:
                    alpha = 1.0
                    slide_y = 0
                else:
                    p_in = ease_out(clamp(st / 0.10))
                    alpha = 0.65 + 0.35 * p_in
                    slide_y = int((1.0 - p_in) * 24)

                # Render active layout strictly inside safe zone
                if layout == "terminal_log":
                    _draw_layout_terminal_log(draw, sc, st, dur, theme, alpha, slide_y)
                elif layout == "data_card":
                    _draw_layout_data_card(draw, sc, st, dur, theme, alpha, slide_y)
                elif layout == "split_vs":
                    _draw_layout_split_vs(draw, sc, st, dur, theme, alpha, slide_y)
                elif layout == "quiz_timer":
                    _draw_layout_quiz_timer(draw, sc, st, dur, theme, alpha, slide_y, tr.get("countdown_end", 2.5))
                elif layout == "list_cards":
                    _draw_layout_list_cards(draw, sc, st, dur, theme, alpha, slide_y)
                else:
                    _draw_layout_hook_punch(draw, sc, st, dur, theme, alpha, slide_y, is_first_scene=(s_idx == 0))

                # Clean cover frame snapshot before live caption ticker (for ultra-clean 4:5 grid thumbnail)
                if idx == cover_frame_idx:
                    frame.save(cover_path, "JPEG", quality=93)

                # Live word-by-word kinetic captions synced to voiceover
                if tr.get("words"):
                    _draw_live_captions(draw, st, tr["words"], theme, alpha=alpha)

                # Optional follower bar ONLY when explicitly enabled in config (strictly inside safe zone!)
                if show_follower_bar:
                    draw_progress_bar(draw, SAFE_L, SAFE_R, 1340, followers, goal, f_mono_xs, accent=accent)

                proc.stdin.write(frame.tobytes())
        finally:
            if proc.stdin:
                proc.stdin.close()

        stderr = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg failed ({ret}): {stderr[-1200:]}")

    return mp4_path, cover_path
