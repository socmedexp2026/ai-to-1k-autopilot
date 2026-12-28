"""Deterministic HeyGen HyperFrames (HTML/CSS/SVG/GSAP) 9:16 Reels Renderer for @ai.to.1k.

Generates high-retention 1080x1920 @ 30fps Reels combining:
  - 5 rotating non-photorealistic palettes (4 dark-tech + @seo.bros editorial_crimson
    with 0-frame Scene 0 dark -> Scene 1+ editorial paper canvas flip)
  - Strict Instagram Reels safe-zone CSS grid: x=[72..888], y=[220..1360] (4 bands)
  - 1-3 word lowercase @seo.bros micro-captions synced to edge-tts WordBoundary
  - 7 deterministic GSAP layouts (hook_punch, quiz_timer, split_vs, data_card,
    terminal_log, list_cards, loop_story)
  - 12 crisp inline 2D SVG icons with pathLength="100" draw-ins and spring pops
  - Audio-reactive 12-bar equalizer driven deterministically via hf-seek
  - Broadcast -13 LUFS stereo WAV audio mix (reusing render_assets audio pipeline)
"""

from html import escape as html_escape
import json
import math
import os
import re
import shutil
import subprocess
import tempfile

try:
    import render_assets as ra
except ImportError:
    from cloud import render_assets as ra

# ---------------------------------------------------------------------------
# 5 Rotating Palettes (Exact #25 Spec + WCAG AA Verified Contrast)
# ---------------------------------------------------------------------------
HF_THEME_ORDER = [
    "obsidian_mint",
    "carbon_amber",
    "midnight_violet",
    "slate_coral",
    "editorial_crimson",
]

HF_THEMES = {
    "obsidian_mint": {
        "name": "obsidian_mint",
        "surface_s0": "hook-dark",
        "surface_s1": "stage-grid",
        "bpm": 120.0,
        "vars_dark": {
            "--bg": "#080B10",
            "--bg-stage": "#0C1119",
            "--fg": "#F6F8FC",
            "--fg-muted": "#94A2B6",
            "--accent": "#00F5A0",
            "--accent-ink": "#080B10",
            "--accent2": "#00D9F5",
            "--danger": "#FF5670",
            "--card": "rgba(15, 22, 33, 0.93)",
            "--card-border": "#2C4056",
            "--card-shadow": "0 12px 32px rgba(0, 0, 0, 0.42)",
            "--pill-bg": "rgba(0, 245, 160, 0.12)",
            "--danger-bg": "rgba(255, 86, 112, 0.14)",
            "--track-bg": "rgba(255, 255, 255, 0.14)",
            "--cap-accent-s0": "#00F5A0",
            "--cap-accent-s1": "#00F5A0",
            "--glow-a": "rgba(0, 245, 160, 0.22)",
            "--glow-b": "rgba(0, 217, 245, 0.16)",
            "--grid-line": "rgba(148, 162, 182, 0.10)",
            "--ground-line": "rgba(0, 245, 160, 0.45)",
        },
    },
    "carbon_amber": {
        "name": "carbon_amber",
        "surface_s0": "hook-dark",
        "surface_s1": "stage-grid",
        "bpm": 118.0,
        "vars_dark": {
            "--bg": "#0B0B0F",
            "--bg-stage": "#121118",
            "--fg": "#F6F8FC",
            "--fg-muted": "#9FA6B8",
            "--accent": "#FFBA30",
            "--accent-ink": "#0B0B0F",
            "--accent2": "#FF7644",
            "--danger": "#FF4C6A",
            "--card": "rgba(22, 21, 27, 0.93)",
            "--card-border": "#4A4032",
            "--card-shadow": "0 12px 32px rgba(0, 0, 0, 0.45)",
            "--pill-bg": "rgba(255, 186, 48, 0.13)",
            "--danger-bg": "rgba(255, 76, 106, 0.14)",
            "--track-bg": "rgba(255, 255, 255, 0.14)",
            "--cap-accent-s0": "#FFBA30",
            "--cap-accent-s1": "#FF7644",
            "--glow-a": "rgba(255, 186, 48, 0.20)",
            "--glow-b": "rgba(255, 118, 68, 0.15)",
            "--grid-line": "rgba(159, 166, 184, 0.10)",
            "--ground-line": "rgba(255, 186, 48, 0.45)",
        },
    },
    "midnight_violet": {
        "name": "midnight_violet",
        "surface_s0": "hook-dark",
        "surface_s1": "stage-grid",
        "bpm": 122.0,
        "vars_dark": {
            "--bg": "#090913",
            "--bg-stage": "#100F22",
            "--fg": "#F6F8FC",
            "--fg-muted": "#9EA3BF",
            "--accent": "#C488FF",
            "--accent-ink": "#090913",
            "--accent2": "#38BDF8",
            "--danger": "#FB7185",
            "--card": "rgba(18, 17, 34, 0.93)",
            "--card-border": "#423A66",
            "--card-shadow": "0 12px 32px rgba(0, 0, 0, 0.48)",
            "--pill-bg": "rgba(196, 136, 255, 0.14)",
            "--danger-bg": "rgba(251, 113, 133, 0.14)",
            "--track-bg": "rgba(255, 255, 255, 0.14)",
            "--cap-accent-s0": "#C488FF",
            "--cap-accent-s1": "#38BDF8",
            "--glow-a": "rgba(196, 136, 255, 0.22)",
            "--glow-b": "rgba(56, 189, 248, 0.16)",
            "--grid-line": "rgba(158, 163, 191, 0.11)",
            "--ground-line": "rgba(196, 136, 255, 0.45)",
        },
    },
    "slate_coral": {
        "name": "slate_coral",
        "surface_s0": "hook-dark",
        "surface_s1": "stage-grid",
        "bpm": 124.0,
        "vars_dark": {
            "--bg": "#0A0E14",
            "--bg-stage": "#101722",
            "--fg": "#F6F8FC",
            "--fg-muted": "#94A2B6",
            "--accent": "#FF6882",
            "--accent-ink": "#0A0E14",
            "--accent2": "#2DE0C6",
            "--danger": "#FF4C68",
            "--card": "rgba(17, 23, 33, 0.93)",
            "--card-border": "#483646",
            "--card-shadow": "0 12px 32px rgba(0, 0, 0, 0.45)",
            "--pill-bg": "rgba(255, 104, 130, 0.14)",
            "--danger-bg": "rgba(255, 76, 104, 0.15)",
            "--track-bg": "rgba(255, 255, 255, 0.14)",
            "--cap-accent-s0": "#FF6882",
            "--cap-accent-s1": "#2DE0C6",
            "--glow-a": "rgba(255, 104, 130, 0.22)",
            "--glow-b": "rgba(45, 224, 198, 0.16)",
            "--grid-line": "rgba(148, 162, 182, 0.10)",
            "--ground-line": "rgba(255, 104, 130, 0.45)",
        },
    },
    "editorial_crimson": {
        "name": "editorial_crimson",
        "surface_s0": "dark",
        "surface_s1": "light",
        "bpm": 122.0,
        "vars_dark": {
            "--bg": "#0B0C10",
            "--bg-stage": "#0B0C10",
            "--fg": "#F7F7F5",
            "--fg-muted": "#A1A7B3",
            "--accent": "#00F57A",
            "--accent-ink": "#0B0C10",
            "--accent2": "#38BDF8",
            "--danger": "#FF5670",
            "--card": "rgba(18, 21, 30, 0.94)",
            "--card-border": "#2E3548",
            "--card-shadow": "0 12px 32px rgba(0, 0, 0, 0.48)",
            "--pill-bg": "rgba(0, 245, 122, 0.13)",
            "--danger-bg": "rgba(255, 86, 112, 0.15)",
            "--track-bg": "rgba(255, 255, 255, 0.16)",
            "--cap-accent-s0": "#00F57A",
            "--cap-accent-s1": "#E11D48",
            "--glow-a": "rgba(0, 245, 122, 0.16)",
            "--glow-b": "rgba(56, 189, 248, 0.10)",
            "--grid-line": "rgba(161, 167, 179, 0.09)",
            "--ground-line": "rgba(0, 245, 122, 0.45)",
        },
        "vars_light": {
            "--bg": "#F5F4F0",
            "--bg-stage": "#F5F4F0",
            "--fg": "#111318",
            "--fg-muted": "#525866",
            "--accent": "#E11D48",
            "--accent-ink": "#FFFFFF",
            "--accent2": "#111318",
            "--danger": "#BE123C",
            "--card": "#FFFFFF",
            "--card-border": "#111318",
            "--card-shadow": "4px 4px 0 #111318",
            "--pill-bg": "rgba(225, 29, 72, 0.10)",
            "--danger-bg": "rgba(190, 18, 60, 0.10)",
            "--track-bg": "rgba(17, 19, 24, 0.13)",
            "--cap-accent-s0": "#00F57A",
            "--cap-accent-s1": "#E11D48",
            "--glow-a": "rgba(225, 29, 72, 0.0)",
            "--glow-b": "rgba(17, 19, 24, 0.0)",
            "--grid-line": "rgba(17, 19, 24, 0.07)",
            "--ground-line": "#111318",
        },
    },
}


def resolve_hf_theme(day_num, theme_name="auto"):
    name = str(theme_name or "auto").strip().lower()
    if name in HF_THEMES:
        return HF_THEMES[name]
    chosen = HF_THEME_ORDER[(max(1, int(day_num)) - 1) % len(HF_THEME_ORDER)]
    return HF_THEMES[chosen]


# ---------------------------------------------------------------------------
# 12 Reusable Inline Minimalist 2D SVG Icons (Exact #25 Spec, pathLength="100")
# ---------------------------------------------------------------------------
SVG_ICONS = {
    "brain": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path class="s draw" pathLength="100" d="M58 24 C38 22 24 36 26 54 C18 62 20 80 34 86 C38 96 52 98 58 90 Z"/>'
        '<path class="s draw" pathLength="100" d="M62 24 C82 22 96 36 94 54 C102 62 100 80 86 86 C82 96 68 98 62 90 Z"/>'
        '<path class="a draw" pathLength="100" d="M46 38 C38 42 36 52 44 58 M42 70 C36 74 40 82 48 80"/>'
        '<path class="a draw" pathLength="100" d="M74 38 C82 42 84 52 76 58 M78 70 C84 74 80 82 72 80"/>'
        '<circle class="af ic-pulse" cx="42" cy="48" r="4.5"/>'
        '<circle class="af ic-pulse" cx="78" cy="52" r="4.5"/>'
        '<circle class="af ic-pulse" cx="60" cy="72" r="4.5"/>'
        "</svg>"
    ),
    "battery": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect class="s draw" pathLength="100" x="24" y="34" width="62" height="52" rx="10"/>'
        '<rect class="s" x="86" y="49" width="9" height="22" rx="3"/>'
        '<rect class="d ic-bar" x="34" y="44" width="10" height="32" rx="2"/>'
        '<rect class="a ic-bar" x="49" y="44" width="10" height="32" rx="2"/>'
        '<rect class="a ic-bar" x="64" y="44" width="10" height="32" rx="2"/>'
        '<path class="a draw" pathLength="100" d="M58 24 L48 44 H58 L52 62"/>'
        "</svg>"
    ),
    "phone": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect class="s draw" pathLength="100" x="34" y="14" width="52" height="92" rx="10"/>'
        '<line class="s" x1="52" y1="23" x2="68" y2="23"/>'
        '<line class="a" x1="48" y1="97" x2="72" y2="97"/>'
        '<rect class="a draw" pathLength="100" x="42" y="34" width="36" height="46" rx="5"/>'
        "</svg>"
    ),
    "app_stack": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect class="s draw" pathLength="100" x="22" y="46" width="52" height="34" rx="7"/>'
        '<rect class="s draw" pathLength="100" x="28" y="56" width="52" height="34" rx="7"/>'
        '<g class="ic-swipe"><rect class="d draw" pathLength="100" x="34" y="66" width="52" height="34" rx="7"/></g>'
        '<path class="d draw" pathLength="100" d="M96 78 V30 M86 40 L96 28 L106 40"/>'
        "</svg>"
    ),
    "loop_open": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<g class="ic-spin">'
        '<path class="d draw" pathLength="100" d="M60 18 A42 42 0 1 1 24 81"/>'
        '<path class="d" d="M16 74 L24 83 L34 75"/>'
        "</g>"
        '<g class="ic-qmark">'
        '<path class="d draw" pathLength="100" d="M51 48 C51 40 69 40 69 50 C69 58 60 59 60 67"/>'
        '<circle class="df" cx="60" cy="78" r="3.2"/>'
        "</g>"
        "</svg>"
    ),
    "loop_closed": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle class="s draw" pathLength="100" cx="60" cy="60" r="42"/>'
        '<path class="a draw" pathLength="100" d="M42 61 L55 74 L80 46"/>'
        "</svg>"
    ),
    "question_burst": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<circle class="s draw" pathLength="100" cx="60" cy="64" r="15"/>'
        '<path class="s draw" pathLength="100" d="M34 104 C36 86 84 86 86 104"/>'
        '<g class="q-left"><path class="d" d="M24 28 C24 22 36 22 36 29 C36 33 30 34 30 38"/><circle class="df" cx="30" cy="44" r="2.5"/></g>'
        '<g class="q-mid"><path class="d" d="M54 18 C54 12 66 12 66 19 C66 23 60 24 60 28"/><circle class="df" cx="60" cy="34" r="2.5"/></g>'
        '<g class="q-right"><path class="d" d="M84 28 C84 22 96 22 96 29 C96 33 90 34 90 38"/><circle class="df" cx="90" cy="44" r="2.5"/></g>'
        "</svg>"
    ),
    "chat_bubbles": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path class="a draw" pathLength="100" d="M46 28 H94 A10 10 0 0 1 104 38 V64 A10 10 0 0 1 94 74 H82 L90 86 L70 74 H46"/>'
        '<path class="s draw" pathLength="100" d="M26 42 H74 A10 10 0 0 1 84 52 V78 A10 10 0 0 1 74 88 H42 L26 100 L32 88 H26 A10 10 0 0 1 16 78 V52 A10 10 0 0 1 26 42 Z"/>'
        '<circle class="af ic-pulse" cx="38" cy="65" r="3.2"/>'
        '<circle class="af ic-pulse" cx="50" cy="65" r="3.2"/>'
        '<circle class="af ic-pulse" cx="62" cy="65" r="3.2"/>'
        "</svg>"
    ),
    "terminal": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect class="s draw" pathLength="100" x="16" y="24" width="88" height="72" rx="10"/>'
        '<path class="s" d="M16 42 H104"/>'
        '<path class="a draw" pathLength="100" d="M32 58 L46 68 L32 78"/>'
        '<line class="a draw" pathLength="100" x1="54" y1="78" x2="76" y2="78"/>'
        "</svg>"
    ),
    "fishhook": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path class="a draw" pathLength="100" d="M64 14 V74 C64 94 34 94 34 74 C34 65 40 59 46 62 L38 71"/>'
        '<circle class="s" cx="64" cy="18" r="5"/>'
        '<path class="s draw" pathLength="100" d="M24 98 Q60 108 96 98"/>'
        "</svg>"
    ),
    "lock": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<rect class="s draw" pathLength="100" x="28" y="54" width="64" height="48" rx="10"/>'
        '<g class="ic-shackle"><path class="a draw" pathLength="100" d="M42 54 V38 A18 18 0 0 1 78 38 V54"/></g>'
        '<circle class="af" cx="60" cy="74" r="5.5"/>'
        '<line class="a" x1="60" y1="79" x2="60" y2="88"/>'
        "</svg>"
    ),
    "lightning": (
        '<svg class="svg-icon" viewBox="0 0 120 120" fill="none" stroke-width="4.5" '
        'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path class="a draw" pathLength="100" d="M68 14 L30 64 H56 L48 106 L90 54 H63 Z"/>'
        '<path class="d" d="M22 40 L30 44"/>'
        '<path class="d" d="M92 78 L100 82"/>'
        "</svg>"
    ),
}


def render_svg_icon(icon_name, extra_class=""):
    key = str(icon_name or "").strip().lower()
    raw = SVG_ICONS.get(key)
    if not raw:
        return ""
    if extra_class:
        return raw.replace('class="svg-icon"', f'class="svg-icon {html_escape(extra_class)}"', 1)
    return raw


# ---------------------------------------------------------------------------
# Word-Synced @seo.bros Micro-Caption Grouping (1-3 Word Beats)
# ---------------------------------------------------------------------------
_POWER_LEXICON = {
    "impossible", "stop", "never", "wrong", "kills", "burns", "draining",
    "erases", "exposes", "hijacked", "deletes", "frozen", "secret", "truth",
    "loop", "trap", "brain", "myth", "physics", "zero", "faster", "beats",
    "open", "closed", "why", "how", "swiping", "reopening", "cold", "boot",
    "cringe", "hidden", "saves", "allies", "five", "instantly", "percent",
}

_STOPWORDS = {
    "to", "of", "in", "a", "an", "and", "the", "or", "as", "at", "by",
    "on", "is", "it", "for", "that", "this", "with", "from", "are", "be",
}


def _clean_word(w):
    return re.sub(r"[^a-z0-9%$]", "", str(w or "").lower())


def _format_caption_word(text):
    # All-lowercase bold editorial sans; strip trailing . , : ; while keeping ? !
    s = str(text or "").strip().lower()
    s = re.sub(r"[.,:;]+$", "", s)
    return s


def group_caption_beats(words, highlight_words=None, scene_start=0.0, scene_dur=2.4):
    """Group scene WordBoundary tokens into crisp 1-3 word @seo.bros micro-beats."""
    if not words:
        return []

    hl_set = set()
    for item in (highlight_words or []):
        for tok in str(item).split():
            nt = _clean_word(tok)
            if nt:
                hl_set.add(nt)

    raw_groups = []
    cur = []
    for w in words:
        w_txt = str(w.get("text", "") or "").strip()
        if not w_txt:
            continue
        w_start = float(w.get("start", 0.0))
        w_dur = max(0.05, float(w.get("dur", 0.16)))
        tok = {"start": w_start, "dur": w_dur, "text": w_txt}

        if cur:
            prev_txt = cur[-1]["text"]
            joined_len = len(" ".join([x["text"] for x in cur] + [w_txt]))
            elapsed = w_start - cur[0]["start"]
            should_flush = (
                len(cur) >= 3
                or joined_len > 17
                or bool(re.search(r"[.?!,:;]$", prev_txt))
                or elapsed >= 0.62
                or (len(_clean_word(w_txt)) >= 9 and len(cur) >= 1)
            )
            if should_flush:
                raw_groups.append(cur)
                cur = [tok]
            else:
                cur.append(tok)
        else:
            cur = [tok]
    if cur:
        raw_groups.append(cur)

    # Post-pass: avoid trailing 1-word stopword orphan by merging left if <=3 words and <=19 chars
    merged = []
    for grp in raw_groups:
        if (
            merged
            and len(grp) == 1
            and _clean_word(grp[0]["text"]) in _STOPWORDS
            and len(merged[-1]) + 1 <= 3
            and len(" ".join([x["text"] for x in merged[-1]] + [grp[0]["text"]])) <= 19
        ):
            merged[-1].extend(grp)
        else:
            merged.append(grp)

    beats = []
    scene_end = scene_start + scene_dur
    for bi, grp in enumerate(merged):
        # Select strictly <= 1 power word per beat
        pw_idx = -1
        # Priority 1: highlight_words match
        for wi, tok in enumerate(grp):
            if _clean_word(tok["text"]) in hl_set:
                pw_idx = wi
                break
        # Priority 2: digit / % / $ / multiplier
        if pw_idx < 0:
            for wi, tok in enumerate(grp):
                if re.search(r"[\d%$]", tok["text"]):
                    pw_idx = wi
                    break
        # Priority 3: high-impact lexicon
        if pw_idx < 0:
            for wi, tok in enumerate(grp):
                if _clean_word(tok["text"]) in _POWER_LEXICON:
                    pw_idx = wi
                    break
        # Priority 4: longest non-stopword (>=5 chars) on alternating beats
        if pw_idx < 0 and (bi % 2 == 1):
            best_len = 4
            for wi, tok in enumerate(grp):
                cw = _clean_word(tok["text"])
                if cw not in _STOPWORDS and len(cw) > best_len:
                    best_len = len(cw)
                    pw_idx = wi

        b_start = scene_start + max(0.0, grp[0]["start"] - 0.02)
        if bi == 0:
            b_start = scene_start
        last_end = scene_start + grp[-1]["start"] + grp[-1]["dur"] + 0.14
        b_end = min(scene_end, last_end)

        formatted_tokens = []
        pw_start = b_start
        for wi, tok in enumerate(grp):
            ft = _format_caption_word(tok["text"])
            if not ft:
                continue
            is_pw = wi == pw_idx
            if is_pw:
                pw_start = scene_start + max(0.0, tok["start"])
            formatted_tokens.append({"text": ft, "is_pw": is_pw})

        if not formatted_tokens:
            continue
        beats.append(
            {
                "start": round(b_start, 4),
                "end": round(b_end, 4),
                "tokens": formatted_tokens,
                "pw_start": round(pw_start, 4),
                "char_len": len(" ".join(t["text"] for t in formatted_tokens)),
            }
        )

    # Enforce strict monotonic non-overlapping starts/ends
    for bi in range(len(beats) - 1):
        if beats[bi + 1]["start"] <= beats[bi]["start"] + 0.05:
            beats[bi + 1]["start"] = round(beats[bi]["start"] + 0.06, 4)
        beats[bi]["end"] = beats[bi + 1]["start"]

    return beats


# ---------------------------------------------------------------------------
# HTML Builders for All 7 Deterministic Layouts
# ---------------------------------------------------------------------------
def _highlight_headline_html(headline, highlight_words=None):
    text = ra.clean_display_text(headline)
    hl_set = ra._extract_highlight_set(text, highlight_words)
    parts = []
    for w in text.split():
        nt = ra._norm_token(w)
        esc = html_escape(w)
        if nt and nt in hl_set:
            parts.append(f'<span class="hl-word">{esc}<span class="hl-bar"></span></span>')
        else:
            parts.append(f"<span>{esc}</span>")
    return " ".join(parts)


def _dedupe_kicker(kicker, day_num, layout, is_s0):
    raw = ra.clean_display_text(kicker or "").upper().strip()
    hud_label = f"DAY {day_num:02d} // AI LAB"
    if is_s0 and (not raw or raw == hud_label):
        fallback_map = {
            "quiz_timer": "3-SECOND BRAIN TEST",
            "split_vs": "MYTH VS PHYSICS",
            "data_card": "LIVE EXPERIMENT DATA",
            "terminal_log": "LIVE RUNTIME LOG",
            "list_cards": "STEP BREAKDOWN",
            "loop_story": "OPEN LOOP LAB",
            "hook_punch": "AI LAB // SIGNAL",
        }
        return fallback_map.get(layout, "AI LAB // SIGNAL")
    return raw or "AI LAB"


def _headline_font_px(headline, base=74, min_px=48, compact=False):
    n = len(str(headline or "").strip())
    if compact:
        if n <= 18:
            return min(base, 62)
        if n <= 28:
            return 52
        return max(min_px, 44)
    if n <= 16:
        return base
    if n <= 26:
        return max(min_px, base - 10)
    if n <= 36:
        return max(min_px, base - 18)
    return min_px


def _build_scene_html(s_idx, sc, tr, day_num):
    layout = tr["layout"]
    vdata = sc.get("visual_data") or {}
    kicker = _dedupe_kicker(sc.get("kicker"), day_num, layout, is_s0=(s_idx == 0))
    headline = ra.clean_display_text(sc.get("headline", ""))
    subtext = ra.clean_display_text(sc.get("subtext", ""))
    hl_html = _highlight_headline_html(headline, sc.get("highlight_words"))
    icon_name = vdata.get("icon") or sc.get("icon") or ""
    icon_svg = render_svg_icon(icon_name) if icon_name else ""

    kicker_html = (
        f'<div class="kicker-pill"><span class="kicker-dot"></span>'
        f"<span>{html_escape(kicker)}</span></div>"
    )

    body_html = ""
    if layout == "quiz_timer":
        prompt_txt = ra.clean_display_text(vdata.get("prompt") or headline)
        answer_txt = ra.clean_display_text(vdata.get("answer") or subtext)
        answer_note = ra.clean_display_text(
            vdata.get("answer_note") or (subtext if vdata.get("answer") else "")
        )
        prompt_hl = _highlight_headline_html(prompt_txt, sc.get("highlight_words"))
        cd_init = str(int(math.ceil(tr.get("countdown_end", 3.0))))
        body_html = f"""
        <div class="layout-quiz" data-scene-idx="{s_idx}">
          <div class="header-row">{kicker_html}{f'<div class="corner-icon">{icon_svg}</div>' if icon_svg else ''}</div>
          <div class="quiz-prompt-card">
            <div class="quiz-prompt-text">{prompt_hl}</div>
          </div>
          <div class="quiz-stage">
            <div class="quiz-timer-wrap" id="quiz-timer-{s_idx}">
              <div class="quiz-ring-box">
                <svg class="quiz-ring-svg" viewBox="0 0 240 240" aria-hidden="true">
                  <circle class="quiz-ring-track" cx="120" cy="120" r="104"/>
                  <circle class="quiz-ring-progress" id="quiz-ring-{s_idx}" cx="120" cy="120" r="104" pathLength="100"/>
                </svg>
                <div class="quiz-numeral" id="quiz-num-{s_idx}">{html_escape(cd_init)}</div>
              </div>
              <div class="quiz-bar-track"><div class="quiz-bar-fill" id="quiz-bar-{s_idx}"></div></div>
              <div class="quiz-hint">LOCK IN YOUR ANSWER...</div>
            </div>
            <div class="quiz-answer-card" id="quiz-answer-{s_idx}">
              <div class="quiz-answer-tag">ANSWER</div>
              <div class="quiz-answer-main">{html_escape(answer_txt)}</div>
              {f'<div class="quiz-answer-note">{html_escape(answer_note)}</div>' if answer_note else ''}
            </div>
          </div>
        </div>
        """

    elif layout == "split_vs":
        left_label = ra.clean_display_text(vdata.get("left_label", "BEFORE")).upper()
        left_text = ra.clean_display_text(vdata.get("left_text", subtext))
        right_label = ra.clean_display_text(vdata.get("right_label", "AFTER")).upper()
        right_text = ra.clean_display_text(vdata.get("right_text", ""))
        left_icon = render_svg_icon(vdata.get("left_icon", ""))
        right_icon = render_svg_icon(vdata.get("right_icon", ""))
        is_danger_a = any(k in left_label for k in ("BEFORE", "OLD", "BAD", "MYTH", "HUMAN"))
        cls_a = "panel-danger" if is_danger_a else "panel-accent2"
        h_px = _headline_font_px(headline, base=56, min_px=42, compact=True)
        body_html = f"""
        <div class="layout-split" data-scene-idx="{s_idx}">
          <div class="header-row">{kicker_html}</div>
          <h1 class="headline compact" style="font-size:{h_px}px">{hl_html}</h1>
          <div class="vs-stack">
            <div class="vs-panel vs-panel-a {cls_a}">
              <div class="vs-panel-bar"></div>
              <div class="vs-panel-body">
                <div class="vs-panel-top">
                  <span class="vs-tag">{html_escape(left_label)}</span>
                  {f'<div class="vs-icon">{left_icon}</div>' if left_icon else ''}
                </div>
                <div class="vs-panel-text">{html_escape(left_text)}</div>
              </div>
            </div>
            <div class="vs-divider">
              <div class="vs-line"></div>
              <div class="vs-badge">VS</div>
              <div class="vs-line"></div>
            </div>
            <div class="vs-panel vs-panel-b panel-accent">
              <div class="vs-panel-bar"></div>
              <div class="vs-panel-body">
                <div class="vs-panel-top">
                  <span class="vs-tag">{html_escape(right_label)}</span>
                  {f'<div class="vs-icon">{right_icon}</div>' if right_icon else ''}
                </div>
                <div class="vs-panel-text">{html_escape(right_text)}</div>
              </div>
            </div>
          </div>
        </div>
        """

    elif layout == "data_card":
        stat = str(vdata.get("stat", "") or "").strip()
        stat_label = ra.clean_display_text(vdata.get("stat_label", "") or "").upper()
        bars = (vdata.get("bars") or [])[:5]
        unit = str(vdata.get("unit", "") or "")
        is_bad = any(k in stat_label for k in ("SKIP", "DROP", "FAIL", "LOSS", "0.65")) or stat in ("0", "0.65s", "100%")
        stat_cls = "stat-danger" if is_bad else "stat-accent"
        h_px = _headline_font_px(headline, base=56, min_px=42, compact=True)

        bars_html = ""
        if bars:
            max_val = max([float(b.get("value", 0) or 0) for b in bars] + [1.0])
            rows = []
            for bi, bar in enumerate(bars):
                lbl = ra.clean_display_text(bar.get("label", f"#{bi+1}"))[:16]
                val = float(bar.get("value", 0) or 0)
                disp = str(bar.get("display", f"{val:g}{unit}"))
                ratio = max(0.06, min(1.0, val / max_val))
                is_peak = val >= max_val * 0.98
                use_bad_bar = is_peak and any(
                    k in (headline + " " + stat_label).upper()
                    for k in ("SKIP", "SWIPE", "DROP", "WORST", "LOSS", "FAIL")
                )
                bar_cls = "bar-danger" if use_bad_bar else ("bar-accent" if is_peak else "bar-accent2")
                peak_attr = ' data-peak="1"' if is_peak else ""
                rows.append(
                    f'<div class="bar-row {bar_cls}"{peak_attr}>'
                    f'<div class="bar-meta"><span class="bar-lbl">{html_escape(lbl)}</span>'
                    f'<span class="bar-val">{html_escape(disp)}</span></div>'
                    f'<div class="bar-track"><div class="bar-fill" data-ratio="{ratio:.4f}"></div></div>'
                    f"</div>"
                )
            bars_html = f'<div class="bars-card">{"".join(rows)}</div>'
        elif subtext:
            bars_html = f'<div class="subtext-block"><div class="subtext-bar"></div><div class="subtext-copy">{html_escape(subtext)}</div></div>'

        stat_card_html = ""
        if stat:
            stat_card_html = f"""
            <div class="stat-card {stat_cls}">
              <div class="stat-accent-bar"></div>
              <div class="stat-content">
                <div class="stat-value" id="stat-val-{s_idx}">{html_escape(stat)}</div>
                {f'<div class="stat-label">{html_escape(stat_label)}</div>' if stat_label else ''}
              </div>
              {f'<div class="stat-icon">{icon_svg}</div>' if icon_svg else ''}
            </div>
            """

        body_html = f"""
        <div class="layout-data" data-scene-idx="{s_idx}">
          <div class="header-row">{kicker_html}</div>
          <h1 class="headline compact" style="font-size:{h_px}px">{hl_html}</h1>
          {stat_card_html}
          {bars_html}
        </div>
        """

    elif layout == "terminal_log":
        lines = vdata.get("lines") or [f"$ {headline.lower()[:34]}", subtext or "status: executing..."]
        lines = [str(ln) for ln in lines[:8]]
        term_title = str(vdata.get("title") or "ai-to-1k // runtime.log")
        h_px = _headline_font_px(headline, base=58, min_px=44, compact=True)
        line_divs = []
        for li, raw_ln in enumerate(lines):
            up = raw_ln.upper()
            if raw_ln.lstrip().startswith(("$", ">")):
                lcls = "tl-accent"
            elif any(k in up for k in ("ERROR", "FAIL", "100%", "0.65S", "SKIP", "WARN", "- ")):
                lcls = "tl-danger"
            elif any(k in up for k in ("OK", "PASS", "LIVE", "DONE", "READY", "+ ", "FIX")):
                lcls = "tl-accent2"
            elif raw_ln.lstrip().startswith("#"):
                lcls = "tl-muted"
            else:
                lcls = "tl-plain"
            line_divs.append(
                f'<div class="term-line {lcls}" data-line-idx="{li}"><span class="term-txt"></span><span class="term-cursor"></span></div>'
            )
        body_html = f"""
        <div class="layout-terminal" data-scene-idx="{s_idx}">
          <div class="header-row">{kicker_html}{f'<div class="corner-icon">{icon_svg}</div>' if icon_svg else ''}</div>
          <h1 class="headline compact" style="font-size:{h_px}px">{hl_html}</h1>
          <div class="terminal-window" id="term-win-{s_idx}">
            <div class="terminal-chrome">
              <div class="term-dots">
                <span class="td td-r"></span><span class="td td-y"></span><span class="td td-g"></span>
              </div>
              <div class="term-title">{html_escape(term_title)}</div>
            </div>
            <div class="terminal-body">
              {"".join(line_divs)}
            </div>
          </div>
        </div>
        """

    elif layout == "list_cards":
        items = vdata.get("items") or []
        if not items:
            items = [p.strip() for p in re.split(r"[;\n•]+", subtext) if p.strip()] or [headline]
        items = items[:4]
        item_icons = vdata.get("icons") or []
        h_px = _headline_font_px(headline, base=58, min_px=44, compact=True)
        cards = []
        for idx_i, item in enumerate(items):
            is_last = idx_i == len(items) - 1
            ic_name = item_icons[idx_i] if idx_i < len(item_icons) else ""
            ic_html = render_svg_icon(ic_name) if ic_name else ""
            cards.append(
                f'<div class="list-card{" list-card-last" if is_last else ""}" data-card-idx="{idx_i}">'
                f'<div class="list-badge">{idx_i + 1:02d}</div>'
                f'<div class="list-text">{html_escape(ra.clean_display_text(item))}</div>'
                f'{f"<div class=list-icon>{ic_html}</div>" if ic_html else ""}'
                f"</div>"
            )
        body_html = f"""
        <div class="layout-list" data-scene-idx="{s_idx}">
          <div class="header-row">{kicker_html}</div>
          <h1 class="headline compact" style="font-size:{h_px}px">{hl_html}</h1>
          <div class="list-stack">{"".join(cards)}</div>
        </div>
        """

    elif layout == "loop_story":
        mode = str(vdata.get("mode") or "ground_timeline").strip().lower()
        steps = vdata.get("steps") or []
        ground_label = str(vdata.get("ground_label") or "YOUR SHORT").upper()
        h_px = _headline_font_px(headline, base=56, min_px=42, compact=True)

        if mode == "loop_compare":
            stage_inner = f"""
            <div class="loop-compare-stage">
              <div class="loop-col loop-col-closed">
                <div class="loop-svg-wrap">{render_svg_icon("loop_closed")}</div>
                <div class="loop-col-lbl">CLOSED</div>
              </div>
              <div class="loop-col loop-col-open">
                <div class="loop-svg-wrap">{render_svg_icon("loop_open")}</div>
                <div class="loop-col-lbl loop-lbl-danger">OPEN ?</div>
              </div>
              <div class="ground-line"></div>
            </div>
            """
        elif mode == "stack_wireframe":
            rows_html = []
            if not steps:
                steps = [
                    {"label": "LINE 1", "badge": "? QUESTION", "status": "open"},
                    {"label": "LINE 2", "badge": "? BIGGER LOOP", "status": "open"},
                    {"label": "LINE 3", "badge": "! PAYOFF", "status": "closed"},
                ]
            for si_w, stp in enumerate(steps[:4]):
                lbl = str(stp.get("label") or f"LINE {si_w + 1}").upper()
                badge = str(stp.get("badge") or "? QUESTION").upper()
                status = str(stp.get("status") or "open").lower()
                b_cls = "wf-pill-closed" if status == "closed" else "wf-pill-open"
                rows_html.append(
                    f'<div class="wf-row" data-wf-idx="{si_w}">'
                    f'<div class="wf-row-lbl">{html_escape(lbl)}</div>'
                    f'<div class="wf-pill {b_cls}">{html_escape(badge)}</div>'
                    f"</div>"
                )
            stage_inner = f"""
            <div class="stack-wireframe-stage">
              <div class="wf-card">
                <div class="wf-header">{html_escape(ground_label)}</div>
                <div class="wf-body">{"".join(rows_html)}</div>
              </div>
            </div>
            """
        else:
            # ground_timeline
            if not steps:
                steps = [
                    {"icon": "fishhook", "milestone": "HOOK", "status": "alert"},
                    {"icon": "loop_open", "milestone": "OPEN LOOP", "status": "open"},
                    {"icon": "loop_closed", "milestone": "PAYOFF", "status": "closed"},
                ]
            step_divs = []
            for si_g, stp in enumerate(steps[:5]):
                ic = render_svg_icon(stp.get("icon") or "question_burst")
                ms = str(stp.get("milestone") or f"STEP {si_g + 1}").upper()
                status = str(stp.get("status") or "open").lower()
                badge_txt = "? ? ?" if status == "open" else ("!" if status == "alert" else "OK")
                ms_cls = "ms-danger" if status == "open" else ("ms-accent" if status == "alert" else "ms-ok")
                step_divs.append(
                    f'<div class="gt-step" data-gt-idx="{si_g}">'
                    f'<div class="gt-icon">{ic}</div>'
                    f'<div class="gt-meta {ms_cls}">'
                    f'<span class="gt-milestone">{html_escape(ms)}</span>'
                    f'<span class="gt-status">{html_escape(badge_txt)}</span>'
                    f"</div></div>"
                )
            stage_inner = f"""
            <div class="ground-timeline-stage">
              <div class="gt-steps-layer">{"".join(step_divs)}</div>
              <div class="ground-line"></div>
            </div>
            """

        body_html = f"""
        <div class="layout-loop" data-scene-idx="{s_idx}" data-loop-mode="{html_escape(mode)}">
          <div class="header-row">{kicker_html}</div>
          <h1 class="headline compact" style="font-size:{h_px}px">{hl_html}</h1>
          {stage_inner}
        </div>
        """

    else:
        # hook_punch (default)
        style_mode = str(vdata.get("style") or "default").strip().lower()
        h_px = _headline_font_px(headline, base=84 if style_mode == "editorial_hook" else 78, min_px=54, compact=False)
        hero_icon_html = (
            f'<div class="hook-icon-stage"><div class="hook-icon-box">{icon_svg}</div></div>'
            if icon_svg
            else ""
        )
        sub_html = ""
        if subtext:
            sub_html = (
                f'<div class="subtext-block">'
                f'<div class="subtext-bar"></div>'
                f'<div class="subtext-copy">{html_escape(subtext)}</div>'
                f"</div>"
            )
        body_html = f"""
        <div class="layout-hook style-{html_escape(style_mode)}" data-scene-idx="{s_idx}">
          <div class="header-row">{kicker_html}</div>
          <h1 class="headline hero" style="font-size:{h_px}px">{hl_html}</h1>
          {hero_icon_html}
          {sub_html}
        </div>
        """

    vis_cls = "scene scene-initial" if s_idx == 0 else "scene scene-hidden"
    return f'<section class="{vis_cls}" id="scene-{s_idx}" data-scene="{s_idx}"><div class="scene-inner">{body_html}</div></section>'


# ---------------------------------------------------------------------------
# Full HTML Document Generator (Zero Nested data-start, Bundled Fonts Only)
# ---------------------------------------------------------------------------
def _css_vars_block(d):
    return "\n".join(f"  {k}: {v};" for k, v in d.items())


def build_composition_html(
    day_num,
    theme_spec,
    scenes,
    tracks,
    total_duration,
    rms_per_frame,
    include_audio=True,
    hide_captions=False,
):
    """Generate a deterministic self-contained HyperFrames index.html composition."""
    vars_dark = _css_vars_block(theme_spec["vars_dark"])
    vars_light = _css_vars_block(
        theme_spec.get("vars_light") or HF_THEMES["editorial_crimson"]["vars_light"]
    )

    # Determine per-scene surface
    scene_surfaces = []
    for i, sc in enumerate(scenes):
        explicit = str(sc.get("surface", "") or "").strip().lower()
        if explicit in ("dark", "light", "hook-dark", "stage-grid"):
            surf = explicit
        elif i == 0:
            surf = theme_spec["surface_s0"]
        else:
            surf = theme_spec["surface_s1"]
        scene_surfaces.append(surf)
    initial_surface = scene_surfaces[0] if scene_surfaces else "hook-dark"

    # Build HTML for all scenes & global caption beats
    scenes_html = []
    all_beats = []
    scene_payload = []

    for i, (sc, tr) in enumerate(zip(scenes, tracks)):
        scenes_html.append(_build_scene_html(i, sc, tr, day_num))
        beats = group_caption_beats(
            tr.get("words") or [],
            highlight_words=sc.get("highlight_words"),
            scene_start=tr["start"],
            scene_dur=tr["dur"],
        )
        for b in beats:
            b["scene_idx"] = i
            all_beats.append(b)

        vdata = sc.get("visual_data") or {}
        layout = tr["layout"]
        scene_payload.append(
            {
                "index": i,
                "start": round(tr["start"], 4),
                "dur": round(tr["dur"], 4),
                "end": round(tr["end"], 4),
                "layout": layout,
                "surface": scene_surfaces[i],
                "countdown_end": round(float(tr.get("countdown_end", 0.0)), 4),
                "stat": str(vdata.get("stat", "") or "").strip(),
                "term_lines": [str(ln) for ln in (vdata.get("lines") or [])[:8]]
                if layout == "terminal_log"
                else [],
                "loop_mode": str(vdata.get("mode") or "ground_timeline").strip().lower()
                if layout == "loop_story"
                else "",
                "loop_steps": vdata.get("steps") or [] if layout == "loop_story" else [],
            }
        )

    # Enforce strict global monotonic beat starts across scene boundaries
    for bi in range(len(all_beats) - 1):
        if all_beats[bi + 1]["start"] <= all_beats[bi]["start"] + 0.04:
            all_beats[bi + 1]["start"] = round(all_beats[bi]["start"] + 0.05, 4)
        all_beats[bi]["end"] = min(all_beats[bi]["end"], all_beats[bi + 1]["start"])

    # Build caption beat DOM elements
    beats_html = []
    for bi, b in enumerate(all_beats):
        sz = 50 if b["char_len"] > 14 else 60
        toks = []
        for t in b["tokens"]:
            esc = html_escape(t["text"])
            if t["is_pw"]:
                toks.append(f'<span class="cap-pw">{esc}</span>')
            else:
                toks.append(f"<span>{esc}</span>")
        cls = "cap-beat cap-beat-initial" if bi == 0 else "cap-beat cap-beat-hidden"
        beats_html.append(
            f'<div class="{cls}" id="beat-{bi}" style="font-size:{sz}px">'
            f'<div class="cap-pill">{" ".join(toks)}</div></div>'
        )

    # Progress bar segments
    prog_segs = "".join(
        f'<div class="prog-seg"><div class="prog-fill" id="prog-fill-{i}"></div></div>'
        for i in range(len(scenes))
    )

    # 12-bar audio-reactive equalizer
    eq_bars = "".join(f'<div class="eq-bar" id="eq-bar-{i}"></div>' for i in range(12))

    # Quantize RMS array to 3 decimals to keep HTML payload tiny & deterministic
    rms_compact = [round(float(x), 3) for x in rms_per_frame]

    render_data = {
        "duration": round(total_duration, 4),
        "fps": 30,
        "scenes": scene_payload,
        "beats": [
            {
                "id": f"beat-{bi}",
                "start": b["start"],
                "end": b["end"],
                "pw_start": b["pw_start"],
                "scene_idx": b["scene_idx"],
            }
            for bi, b in enumerate(all_beats)
        ],
        "rms": rms_compact,
    }
    render_json = json.dumps(render_data, separators=(",", ":")).replace("</", "<\\/")

    audio_tag = (
        f'<audio id="mix" class="clip" src="assets/mix.wav" data-start="0" '
        f'data-duration="{total_duration:.3f}" data-volume="1"></audio>'
        if include_audio
        else ""
    )

    cap_hide_css = ".captions-lane { display: none !important; }" if hide_captions else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<title>Day {day_num:02d} // AI Lab</title>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
*, *::before, *::after {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}}

html, body, #root {{
  width: 1080px;
  height: 1920px;
  overflow: hidden;
  position: relative;
  font-family: 'Inter', sans-serif;
  -webkit-font-smoothing: antialiased;
}}

#root {{
{vars_dark}
  --cap-accent: var(--cap-accent-s0);
  background-color: var(--bg);
  color: var(--fg);
}}

#root[data-surface="stage-grid"] {{
  background-color: var(--bg-stage);
  --cap-accent: var(--cap-accent-s1);
}}

#root[data-surface="light"] {{
{vars_light}
  --cap-accent: var(--cap-accent-s1);
  background-color: var(--bg-stage);
  color: var(--fg);
}}

/* Ambient architectural backdrops (strictly non-photorealistic 2D editorial) */
.bg-layer {{
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 1;
}}

.bg-glow {{
  background:
    radial-gradient(680px 680px at 88% 12%, var(--glow-a), transparent 72%),
    radial-gradient(620px 620px at 12% 84%, var(--glow-b), transparent 72%);
}}

.bg-dots {{
  background-image: radial-gradient(circle, var(--grid-line) 1.5px, transparent 1.5px);
  background-size: 48px 48px;
  opacity: 0.9;
}}

#root[data-surface="stage-grid"] .bg-dots,
#root[data-surface="light"] .bg-dots {{
  background-image:
    linear-gradient(to right, var(--grid-line) 1px, transparent 1px),
    linear-gradient(to bottom, var(--grid-line) 1px, transparent 1px);
  background-size: 54px 54px;
}}

#root[data-surface="light"] .bg-glow {{
  opacity: 0;
}}

/* Top cut flash bar */
.cut-flash {{
  position: absolute;
  left: 0;
  top: 0;
  width: 1080px;
  height: 8px;
  background: var(--accent);
  opacity: 0;
  z-index: 60;
  pointer-events: none;
}}

/* Strict Instagram Reels Safe-Zone Container: x=[72..888], y=[220..1360] */
.safe-frame {{
  position: absolute;
  left: 72px;
  top: 220px;
  width: 816px;
  height: 1140px;
  display: grid;
  grid-template-rows: 6px 38px 888px 148px;
  row-gap: 12px;
  z-index: 10;
}}

/* Band 0: Segmented Story Progress Bar */
.progress-band {{
  display: grid;
  grid-template-columns: repeat({len(scenes)}, 1fr);
  gap: 10px;
  height: 6px;
}}
.prog-seg {{
  background: var(--track-bg);
  border-radius: 999px;
  overflow: hidden;
  height: 6px;
}}
.prog-fill {{
  width: 100%;
  height: 100%;
  background: var(--accent);
  border-radius: 999px;
  transform-origin: left center;
  transform: scaleX(0);
}}

/* Band 1: Compact Top HUD + 12-Bar Audio-Reactive Equalizer */
.hud-band {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 38px;
}}
.hud-pill {{
  display: inline-flex;
  align-items: center;
  gap: 10px;
  height: 36px;
  padding: 0 14px;
  border-radius: 999px;
  border: 1.5px solid var(--card-border);
  background: var(--card);
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 20px;
  letter-spacing: 0.05em;
  color: var(--fg);
}}
.hud-dot {{
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
}}
.eq-wrap {{
  width: 115px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 5px;
}}
.eq-bar {{
  width: 5px;
  height: 24px;
  border-radius: 3px;
  background: var(--accent);
  transform-origin: center center;
  transform: scaleY(0.25);
}}

/* Band 2: Scene Visual Stage (888px tall, overflow hidden) */
.stage-band {{
  position: relative;
  width: 816px;
  height: 888px;
  overflow: hidden;
}}
.scene {{
  position: absolute;
  inset: 0;
  width: 816px;
  height: 888px;
}}
.scene-initial {{
  opacity: 1;
  visibility: visible;
}}
.scene-hidden {{
  opacity: 0;
  visibility: hidden;
}}
.scene-inner {{
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  padding-top: 8px;
}}

/* Shared Typography & Pills */
.header-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  min-height: 44px;
}}
.kicker-pill {{
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 8px 18px;
  border-radius: 999px;
  background: var(--pill-bg);
  border: 2px solid var(--accent);
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 22px;
  letter-spacing: 0.06em;
  color: var(--accent);
}}
#root[data-surface="light"] .kicker-pill {{
  background: #FFFFFF;
  border: 2px solid var(--card-border);
  box-shadow: 3px 3px 0 var(--card-border);
  color: var(--accent);
}}
.kicker-dot {{
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--accent);
}}
.corner-icon {{
  width: 68px;
  height: 68px;
  flex-shrink: 0;
}}

.headline {{
  font-family: 'Inter', sans-serif;
  font-weight: 900;
  line-height: 1.08;
  letter-spacing: -0.025em;
  color: var(--fg);
  margin-bottom: 22px;
  word-wrap: break-word;
}}
.headline.hero {{
  line-height: 1.05;
  margin-bottom: 28px;
}}
.headline.compact {{
  margin-bottom: 20px;
}}
.hl-word {{
  position: relative;
  display: inline-block;
  color: var(--accent);
}}
.hl-bar {{
  position: absolute;
  left: 0;
  right: 0;
  bottom: -4px;
  height: 5px;
  border-radius: 3px;
  background: var(--accent);
  transform-origin: left center;
}}

/* SVG Icon Semantic Colors */
.svg-icon {{
  width: 100%;
  height: 100%;
  display: block;
}}
.svg-icon .s {{ stroke: var(--fg); }}
.svg-icon .a {{ stroke: var(--accent); }}
.svg-icon .d {{ stroke: var(--danger); }}
.svg-icon .af {{ fill: var(--accent); stroke: none; }}
.svg-icon .df {{ fill: var(--danger); stroke: none; }}
.svg-icon .draw {{
  stroke-dasharray: 100 120;
  stroke-dashoffset: 0;
}}

/* Layout 1: hook_punch */
.layout-hook {{
  display: flex;
  flex-direction: column;
  height: 100%;
  justify-content: flex-start;
  padding-top: 12px;
}}
.hook-icon-stage {{
  display: flex;
  align-items: center;
  justify-content: flex-start;
  margin: 4px 0 28px 0;
}}
.hook-icon-box {{
  width: 148px;
  height: 148px;
  padding: 16px;
  border-radius: 26px;
  background: var(--card);
  border: 2px solid var(--card-border);
  box-shadow: var(--card-shadow);
}}
.subtext-block {{
  display: flex;
  align-items: stretch;
  gap: 20px;
  margin-top: 8px;
}}
.subtext-bar {{
  width: 7px;
  border-radius: 4px;
  background: var(--accent);
  flex-shrink: 0;
  transform-origin: top center;
}}
.subtext-copy {{
  font-family: 'Inter', sans-serif;
  font-weight: 600;
  font-size: 36px;
  line-height: 1.32;
  color: var(--fg);
}}

/* Layout 2: quiz_timer */
.layout-quiz {{
  display: flex;
  flex-direction: column;
  height: 100%;
}}
.quiz-prompt-card {{
  background: var(--card);
  border: 2px solid var(--card-border);
  box-shadow: var(--card-shadow);
  border-radius: 24px;
  padding: 28px 30px;
  margin-bottom: 28px;
}}
.quiz-prompt-text {{
  font-family: 'Inter', sans-serif;
  font-weight: 800;
  font-size: 46px;
  line-height: 1.18;
  color: var(--fg);
  white-space: pre-line;
}}
.quiz-stage {{
  position: relative;
  flex: 1;
}}
.quiz-timer-wrap {{
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-start;
  padding-top: 6px;
}}
.quiz-ring-box {{
  position: relative;
  width: 236px;
  height: 236px;
  margin-bottom: 24px;
}}
.quiz-ring-svg {{
  width: 236px;
  height: 236px;
  transform: rotate(-90deg);
}}
.quiz-ring-track {{
  fill: var(--card);
  stroke: var(--track-bg);
  stroke-width: 12;
}}
.quiz-ring-progress {{
  fill: none;
  stroke: var(--accent);
  stroke-width: 12;
  stroke-linecap: round;
  stroke-dasharray: 100 120;
  stroke-dashoffset: 0;
}}
.quiz-numeral {{
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'Oswald', 'Inter', sans-serif;
  font-weight: 700;
  font-size: 128px;
  font-variant-numeric: tabular-nums;
  color: var(--accent);
}}
.quiz-bar-track {{
  width: 100%;
  height: 16px;
  border-radius: 999px;
  background: var(--track-bg);
  overflow: hidden;
  margin-bottom: 18px;
}}
.quiz-bar-fill {{
  width: 100%;
  height: 100%;
  border-radius: 999px;
  background: var(--accent);
  transform-origin: left center;
}}
.quiz-hint {{
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 22px;
  letter-spacing: 0.08em;
  color: var(--fg-muted);
}}
.quiz-urgent .quiz-ring-progress {{ stroke: var(--danger); }}
.quiz-urgent .quiz-numeral {{ color: var(--danger); }}
.quiz-urgent .quiz-bar-fill {{ background: var(--danger); }}

.quiz-answer-card {{
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  background: var(--card);
  border: 3px solid var(--accent);
  box-shadow: var(--card-shadow);
  border-radius: 26px;
  padding: 32px;
  opacity: 0;
  visibility: hidden;
}}
.quiz-answer-tag {{
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 22px;
  letter-spacing: 0.08em;
  color: var(--accent);
  margin-bottom: 12px;
}}
.quiz-answer-main {{
  font-family: 'Inter', sans-serif;
  font-weight: 900;
  font-size: 58px;
  line-height: 1.1;
  color: var(--fg);
  margin-bottom: 16px;
}}
.quiz-answer-note {{
  font-family: 'Inter', sans-serif;
  font-weight: 600;
  font-size: 32px;
  line-height: 1.32;
  color: var(--fg-muted);
}}

/* Layout 3: split_vs */
.layout-split {{
  display: flex;
  flex-direction: column;
  height: 100%;
}}
.vs-stack {{
  display: flex;
  flex-direction: column;
  gap: 16px;
  flex: 1;
  justify-content: flex-start;
}}
.vs-panel {{
  display: flex;
  background: var(--card);
  border: 2px solid var(--card-border);
  box-shadow: var(--card-shadow);
  border-radius: 24px;
  overflow: hidden;
  min-height: 238px;
}}
.vs-panel.panel-danger {{
  border-color: var(--danger);
}}
.vs-panel.panel-accent {{
  border-width: 3px;
  border-color: var(--accent);
}}
.vs-panel-bar {{
  width: 9px;
  flex-shrink: 0;
  background: var(--accent);
}}
.panel-danger .vs-panel-bar {{ background: var(--danger); }}
.panel-accent2 .vs-panel-bar {{ background: var(--accent2); }}
.vs-panel-body {{
  flex: 1;
  padding: 22px 26px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}}
.vs-panel-top {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}}
.vs-tag {{
  display: inline-block;
  padding: 7px 16px;
  border-radius: 10px;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 21px;
  letter-spacing: 0.05em;
  background: var(--pill-bg);
  color: var(--accent);
}}
.panel-danger .vs-tag {{
  background: var(--danger-bg);
  color: var(--danger);
}}
.panel-accent2 .vs-tag {{
  background: var(--pill-bg);
  color: var(--accent2);
}}
.vs-icon {{
  width: 66px;
  height: 66px;
  flex-shrink: 0;
}}
.vs-panel-text {{
  font-family: 'Inter', sans-serif;
  font-weight: 700;
  font-size: 36px;
  line-height: 1.24;
  color: var(--fg);
}}
.vs-divider {{
  display: flex;
  align-items: center;
  gap: 16px;
  height: 68px;
}}
.vs-line {{
  flex: 1;
  height: 2px;
  background: var(--card-border);
}}
.vs-badge {{
  width: 68px;
  height: 68px;
  border-radius: 50%;
  background: var(--bg);
  border: 3px solid var(--accent);
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'Archivo Black', 'Inter', sans-serif;
  font-size: 24px;
  flex-shrink: 0;
}}
#root[data-surface="light"] .vs-badge {{
  background: #111318;
  border-color: #111318;
  color: #FFFFFF;
}}

/* Layout 4: data_card */
.layout-data {{
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 18px;
}}
.layout-data .header-row {{ margin-bottom: 0; }}
.layout-data .headline {{ margin-bottom: 4px; }}
.stat-card {{
  display: flex;
  align-items: center;
  background: var(--card);
  border: 2.5px solid var(--accent);
  box-shadow: var(--card-shadow);
  border-radius: 24px;
  overflow: hidden;
  min-height: 190px;
}}
.stat-card.stat-danger {{
  border-color: var(--danger);
}}
.stat-accent-bar {{
  width: 10px;
  align-self: stretch;
  background: var(--accent);
  flex-shrink: 0;
}}
.stat-danger .stat-accent-bar {{ background: var(--danger); }}
.stat-content {{
  flex: 1;
  padding: 22px 28px;
}}
.stat-value {{
  font-family: 'Oswald', 'Inter', sans-serif;
  font-weight: 700;
  font-size: 112px;
  line-height: 1.0;
  font-variant-numeric: tabular-nums;
  color: var(--accent);
  margin-bottom: 10px;
}}
.stat-danger .stat-value {{ color: var(--danger); }}
.stat-label {{
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 22px;
  letter-spacing: 0.06em;
  color: var(--fg-muted);
}}
.stat-icon {{
  width: 96px;
  height: 96px;
  margin-right: 26px;
  flex-shrink: 0;
}}
.bars-card {{
  background: var(--card);
  border: 2px solid var(--card-border);
  box-shadow: var(--card-shadow);
  border-radius: 24px;
  padding: 26px 28px;
  display: flex;
  flex-direction: column;
  gap: 24px;
}}
.bar-row {{
  display: flex;
  flex-direction: column;
  gap: 10px;
}}
.bar-meta {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 23px;
}}
.bar-lbl {{ color: var(--fg); }}
.bar-val {{ color: var(--accent); }}
.bar-danger .bar-val {{ color: var(--danger); }}
.bar-accent2 .bar-val {{ color: var(--accent2); }}
.bar-track {{
  width: 100%;
  height: 20px;
  border-radius: 999px;
  background: var(--track-bg);
  overflow: hidden;
}}
.bar-fill {{
  width: 100%;
  height: 100%;
  border-radius: 999px;
  background: var(--accent);
  transform-origin: left center;
  transform: scaleX(0);
}}
.bar-danger .bar-fill {{ background: var(--danger); }}
.bar-accent2 .bar-fill {{ background: var(--accent2); }}

/* Layout 5: terminal_log (always high-contrast dark terminal card) */
.layout-terminal {{
  display: flex;
  flex-direction: column;
  height: 100%;
}}
.terminal-window {{
  flex: 1;
  background: #0D1119;
  border: 2.5px solid var(--card-border);
  box-shadow: var(--card-shadow);
  border-radius: 22px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  max-height: 590px;
}}
#root[data-surface="light"] .terminal-window {{
  border: 2.5px solid #111318;
  box-shadow: 6px 6px 0 #111318;
}}
.terminal-chrome {{
  height: 50px;
  padding: 0 22px;
  background: #182030;
  display: flex;
  align-items: center;
  gap: 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}}
.term-dots {{
  display: flex;
  gap: 9px;
}}
.td {{ width: 13px; height: 13px; border-radius: 50%; display: inline-block; }}
.td-r {{ background: #FF5F56; }}
.td-y {{ background: #FFBD2E; }}
.td-g {{ background: #27C93F; }}
.term-title {{
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 19px;
  color: #A1A7B3;
}}
.terminal-body {{
  padding: 24px 26px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 25px;
  line-height: 1.35;
}}
.term-line {{
  min-height: 34px;
  white-space: pre-wrap;
  word-break: break-word;
}}
.tl-accent {{ color: #00F5A0; }}
.tl-danger {{ color: #FF6B81; }}
.tl-accent2 {{ color: #38BDF8; }}
.tl-muted {{ color: #9BA5B7; }}
.tl-plain {{ color: #F6F8FC; }}
.term-cursor {{
  display: inline-block;
  width: 13px;
  height: 26px;
  background: #00F5A0;
  vertical-align: -4px;
  margin-left: 4px;
  opacity: 0;
}}

/* Layout 6: list_cards */
.layout-list {{
  display: flex;
  flex-direction: column;
  height: 100%;
}}
.list-stack {{
  display: flex;
  flex-direction: column;
  gap: 18px;
  margin-top: 8px;
}}
.list-card {{
  display: flex;
  align-items: center;
  gap: 20px;
  background: var(--card);
  border: 2px solid var(--card-border);
  box-shadow: var(--card-shadow);
  border-radius: 22px;
  padding: 22px 24px;
  min-height: 132px;
}}
.list-card-last {{
  border-width: 2.5px;
  border-color: var(--accent);
}}
.list-badge {{
  width: 62px;
  height: 62px;
  border-radius: 14px;
  background: var(--pill-bg);
  border: 2px solid var(--accent);
  color: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 26px;
  flex-shrink: 0;
}}
.list-text {{
  flex: 1;
  font-family: 'Inter', sans-serif;
  font-weight: 700;
  font-size: 32px;
  line-height: 1.24;
  color: var(--fg);
}}
.list-icon {{
  width: 58px;
  height: 58px;
  flex-shrink: 0;
}}

/* Layout 7: loop_story (@seo.bros Motion Stage) */
.layout-loop {{
  display: flex;
  flex-direction: column;
  height: 100%;
}}
.ground-timeline-stage,
.loop-compare-stage {{
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}}
.ground-line {{
  position: absolute;
  left: 0;
  right: 0;
  bottom: 120px;
  height: 3px;
  background: var(--ground-line);
  transform-origin: left center;
}}
.gt-steps-layer {{
  position: relative;
  width: 100%;
  height: 100%;
}}
.gt-step {{
  position: absolute;
  left: 50%;
  bottom: 42px;
  width: 300px;
  margin-left: -150px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 28px;
  opacity: 0;
}}
.gt-icon {{
  width: 190px;
  height: 190px;
}}
.gt-meta {{
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 19px;
  letter-spacing: 0.12em;
}}
.ms-danger {{ color: var(--danger); }}
.ms-accent {{ color: var(--accent); }}
.ms-ok {{ color: var(--fg); }}
.gt-status {{
  font-size: 22px;
}}

.loop-compare-stage {{
  gap: 56px;
  padding-bottom: 90px;
}}
.loop-col {{
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
}}
.loop-svg-wrap {{
  width: 190px;
  height: 190px;
}}
.loop-col-lbl {{
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 22px;
  letter-spacing: 0.10em;
  color: var(--fg);
}}
.loop-lbl-danger {{ color: var(--danger); }}

.stack-wireframe-stage {{
  flex: 1;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding-top: 12px;
}}
.wf-card {{
  width: 660px;
  background: var(--card);
  border: 2.5px solid var(--card-border);
  box-shadow: var(--card-shadow);
  border-radius: 22px;
  overflow: hidden;
}}
.wf-header {{
  padding: 16px 24px;
  border-bottom: 2px solid var(--card-border);
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 20px;
  letter-spacing: 0.10em;
  color: var(--fg-muted);
}}
.wf-body {{
  padding: 22px 24px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}}
.wf-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 20px;
  border-radius: 14px;
  border: 2px solid var(--card-border);
  background: var(--bg);
}}
.wf-row-lbl {{
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 23px;
  color: var(--fg);
}}
.wf-pill {{
  padding: 8px 16px;
  border-radius: 999px;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
  font-size: 19px;
}}
.wf-pill-open {{
  background: var(--danger);
  color: #FFFFFF;
}}
.wf-pill-closed {{
  background: var(--accent);
  color: var(--accent-ink);
}}

/* Band 3: Word-Synced @seo.bros Micro-Caption Lane (Zero Collision) */
.captions-lane {{
  position: relative;
  width: 816px;
  height: 148px;
  z-index: 40;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8px 0;
}}
.cap-beat {{
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  font-family: 'Inter', sans-serif;
  font-weight: 900;
  letter-spacing: -0.03em;
  line-height: 1.05;
}}
.cap-beat-initial {{
  opacity: 1;
  visibility: visible;
}}
.cap-beat-hidden {{
  opacity: 0;
  visibility: hidden;
}}
.cap-pill {{
  display: inline-block;
  padding: 14px 28px;
  border-radius: 18px;
  background: rgba(8, 11, 16, 0.80);
  border: 1.5px solid rgba(255, 255, 255, 0.14);
  color: #F7F7F5;
  max-width: 808px;
  white-space: nowrap;
}}
#root[data-surface="light"] .cap-pill {{
  background: transparent;
  border-color: transparent;
  padding: 8px 16px;
  color: #111318;
}}
.cap-pw {{
  display: inline-block;
  color: var(--cap-accent);
}}
{cap_hide_css}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total_duration:.3f}" data-width="1080" data-height="1920" data-fps="30" data-theme="{html_escape(theme_spec['name'])}" data-surface="{html_escape(initial_surface)}">
  <div class="bg-layer bg-glow"></div>
  <div class="bg-layer bg-dots"></div>
  <div class="cut-flash" id="cut-flash"></div>

  <div class="safe-frame">
    <div class="progress-band">{prog_segs}</div>
    <div class="hud-band">
      <div class="hud-pill" data-layout-allow-safe-zone>
        <span class="hud-dot" id="hud-dot"></span>
        <span>DAY {day_num:02d} // AI LAB</span>
      </div>
      <div class="eq-wrap" aria-hidden="true">{eq_bars}</div>
    </div>
    <div class="stage-band">
      {"".join(scenes_html)}
    </div>
    <div class="captions-lane" data-layout-allow-safe-zone>
      {"".join(beats_html)}
    </div>
  </div>
  {audio_tag}
</div>

<script>
(function() {{
  const DATA = {render_json};
  const root = document.getElementById("root");
  const flashBar = document.getElementById("cut-flash");
  const hudDot = document.getElementById("hud-dot");
  const eqBars = Array.from(document.querySelectorAll(".eq-bar"));

  window.__timelines = window.__timelines || {{}};
  const tl = gsap.timeline({{ paused: true }});

  // Helper: parse first numeric token inside stat string for deterministic count-up
  function formatAnimatedStat(statStr, progress) {{
    const m = /(-?\\d+(?:,\\d+)*(?:\\.\\d+)?)/.exec(statStr);
    if (!m) return statStr;
    const raw = m[1];
    const hasComma = raw.indexOf(",") !== -1;
    const decimals = raw.indexOf(".") !== -1 ? raw.split(".")[1].length : 0;
    const target = parseFloat(raw.replace(/,/g, ""));
    const easeP = 1 - Math.pow(1 - Math.max(0, Math.min(1, progress)), 3);
    const val = target * easeP;
    let formatted;
    if (decimals > 0) {{
      formatted = hasComma
        ? val.toLocaleString("en-US", {{ minimumFractionDigits: decimals, maximumFractionDigits: decimals }})
        : val.toFixed(decimals);
    }} else {{
      const rounded = Math.round(val);
      formatted = hasComma ? rounded.toLocaleString("en-US") : String(rounded);
    }}
    return statStr.slice(0, m.index) + formatted + statStr.slice(m.index + raw.length);
  }}

  // Populate master GSAP timeline across all scenes
  DATA.scenes.forEach((sc, idx) => {{
    const scEl = document.getElementById("scene-" + idx);
    const scInner = scEl.querySelector(".scene-inner");
    const progFill = document.getElementById("prog-fill-" + idx);

    // Band 0 segmented progress bar fill
    tl.fromTo(progFill, {{ scaleX: 0 }}, {{ scaleX: 1, duration: sc.dur, ease: "none" }}, sc.start);

    // Scene cut swap (0-frame hard cut + abrupt surface flip + 8px flash bar)
    if (idx > 0) {{
      const prevEl = document.getElementById("scene-" + (idx - 1));
      tl.set(prevEl, {{ autoAlpha: 0 }}, sc.start);
      tl.set(scEl, {{ autoAlpha: 1 }}, sc.start);
      tl.set(root, {{ attr: {{ "data-surface": sc.surface }} }}, sc.start);
      tl.fromTo(
        flashBar,
        {{ opacity: 0.9 }},
        {{ opacity: 0, duration: 0.12, ease: "power2.out", immediateRender: false }},
        sc.start
      );
      tl.fromTo(
        scInner,
        {{ y: 22, opacity: 0.85 }},
        {{ y: 0, opacity: 1, duration: 0.16, ease: "power3.out", immediateRender: false }},
        sc.start
      );
    }}

    // Uniform SVG draw-in (start at dashoffset 35 on S0 so Frame 0 icon is recognizable!)
    const drawPaths = scEl.querySelectorAll(".svg-icon .draw");
    if (drawPaths.length) {{
      const startOff = idx === 0 ? 35 : 100;
      tl.fromTo(
        drawPaths,
        {{ strokeDashoffset: startOff }},
        {{ strokeDashoffset: 0, duration: 0.34, ease: "power2.out", autoRound: false, stagger: 0.03, immediateRender: idx === 0 }},
        sc.start
      );
    }}

    // Subtle secondary icon animations (using svgOrigin)
    const spinEls = scEl.querySelectorAll(".svg-icon .ic-spin");
    if (spinEls.length) {{
      tl.to(spinEls, {{ rotation: 360, duration: sc.dur, ease: "none", svgOrigin: "60 60" }}, sc.start);
    }}
    const swipeEls = scEl.querySelectorAll(".svg-icon .ic-swipe");
    if (swipeEls.length) {{
      tl.fromTo(
        swipeEls,
        {{ y: 0, opacity: 1 }},
        {{ y: -22, opacity: 0.25, duration: 0.45, repeat: Math.max(1, Math.floor(sc.dur / 0.95)), yoyo: true, ease: "power2.inOut", immediateRender: false }},
        sc.start + 0.35
      );
    }}
    const pulseDots = scEl.querySelectorAll(".svg-icon .ic-pulse");
    if (pulseDots.length) {{
      tl.fromTo(
        pulseDots,
        {{ scale: 0.85 }},
        {{ scale: 1.25, duration: 0.28, repeat: Math.max(1, Math.floor(sc.dur / 0.65)), yoyo: true, stagger: 0.08, svgOrigin: "60 60", ease: "power1.inOut", immediateRender: false }},
        sc.start + 0.1
      );
    }}

    // Highlight underlines sweep
    const hlBars = scEl.querySelectorAll(".hl-bar");
    if (hlBars.length) {{
      tl.fromTo(
        hlBars,
        {{ scaleX: idx === 0 ? 0.35 : 0 }},
        {{ scaleX: 1, duration: 0.22, stagger: 0.05, ease: "power3.out", immediateRender: idx === 0 }},
        sc.start
      );
    }}

    // Layout-specific choreography
    if (sc.layout === "hook_punch") {{
      const h1 = scEl.querySelector(".headline");
      if (h1 && idx === 0) {{
        tl.fromTo(h1, {{ scale: 1.05, y: -8 }}, {{ scale: 1, y: 0, duration: 0.18, ease: "power3.out" }}, sc.start);
      }}
      const sBar = scEl.querySelector(".subtext-bar");
      const sCopy = scEl.querySelector(".subtext-copy");
      if (sBar) {{
        tl.fromTo(sBar, {{ scaleY: idx === 0 ? 0.4 : 0 }}, {{ scaleY: 1, duration: 0.22, ease: "power3.out", immediateRender: idx === 0 }}, sc.start + 0.04);
      }}
      if (sCopy) {{
        tl.fromTo(sCopy, {{ x: idx === 0 ? -10 : -18, opacity: idx === 0 ? 1 : 0.2 }}, {{ x: 0, opacity: 1, duration: 0.22, ease: "power3.out", immediateRender: idx === 0 }}, sc.start + 0.06);
      }}
    }} else if (sc.layout === "quiz_timer") {{
      const cd = Math.max(1.5, sc.countdown_end || 3.0);
      const timerWrap = document.getElementById("quiz-timer-" + idx);
      const ringEl = document.getElementById("quiz-ring-" + idx);
      const numEl = document.getElementById("quiz-num-" + idx);
      const barEl = document.getElementById("quiz-bar-" + idx);
      const ansEl = document.getElementById("quiz-answer-" + idx);
      const noteEl = ansEl ? ansEl.querySelector(".quiz-answer-note") : null;

      if (ringEl) {{
        tl.fromTo(ringEl, {{ strokeDashoffset: 0 }}, {{ strokeDashoffset: 100, duration: cd, ease: "none", autoRound: false }}, sc.start);
      }}
      if (barEl) {{
        tl.fromTo(barEl, {{ scaleX: 1 }}, {{ scaleX: 0, duration: cd, ease: "none" }}, sc.start);
      }}
      // Integer tick pops
      const ticks = Math.max(1, Math.ceil(cd));
      for (let tk = 0; tk < ticks; tk++) {{
        const tickAt = sc.start + tk * (cd / ticks);
        if (numEl) {{
          tl.fromTo(numEl, {{ scale: 1.24 }}, {{ scale: 1, duration: 0.18, ease: "back.out(1.7)", immediateRender: tk === 0 }}, tickAt);
        }}
      }}
      // Final-second urgency micro-shake
      const urgAt = sc.start + Math.max(0.2, cd - 1.0);
      if (timerWrap) {{
        tl.to(timerWrap, {{ x: -5, duration: 0.05, immediateRender: false }}, urgAt);
        tl.to(timerWrap, {{ x: 5, duration: 0.05, immediateRender: false }}, urgAt + 0.05);
        tl.to(timerWrap, {{ x: -3, duration: 0.05, immediateRender: false }}, urgAt + 0.10);
        tl.to(timerWrap, {{ x: 3, duration: 0.05, immediateRender: false }}, urgAt + 0.15);
        tl.to(timerWrap, {{ x: 0, duration: 0.04, immediateRender: false }}, urgAt + 0.20);
        tl.to(timerWrap, {{ scale: 0.85, autoAlpha: 0, duration: 0.10, ease: "power2.in", immediateRender: false }}, sc.start + cd);
      }}
      if (ansEl) {{
        tl.fromTo(
          ansEl,
          {{ y: 36, scale: 0.92, autoAlpha: 0 }},
          {{ y: 0, scale: 1, autoAlpha: 1, duration: 0.26, ease: "back.out(1.7)", immediateRender: false }},
          sc.start + cd + 0.04
        );
      }}
      if (noteEl) {{
        tl.fromTo(
          noteEl,
          {{ y: 12, opacity: 0 }},
          {{ y: 0, opacity: 1, duration: 0.18, ease: "power3.out", immediateRender: false }},
          sc.start + cd + 0.12
        );
      }}
    }} else if (sc.layout === "split_vs") {{
      const pA = scEl.querySelector(".vs-panel-a");
      const pB = scEl.querySelector(".vs-panel-b");
      const vsB = scEl.querySelector(".vs-badge");
      if (pA) {{
        tl.fromTo(pA, {{ x: -12 }}, {{ x: 0, duration: 0.16, ease: "power3.out", immediateRender: idx === 0 }}, sc.start);
      }}
      if (vsB) {{
        tl.fromTo(vsB, {{ scale: idx === 0 ? 0.72 : 0.4, rotation: -12 }}, {{ scale: 1, rotation: 0, duration: 0.26, ease: "back.out(1.7)", immediateRender: idx === 0 }}, sc.start + 0.06);
      }}
      if (pB) {{
        tl.fromTo(pB, {{ y: 34, scale: 0.96, opacity: idx === 0 ? 0.85 : 0.25 }}, {{ y: 0, scale: 1, opacity: 1, duration: 0.24, ease: "back.out(1.7)", immediateRender: idx === 0 }}, sc.start + 0.12);
      }}
    }} else if (sc.layout === "data_card") {{
      const barFills = scEl.querySelectorAll(".bar-fill");
      barFills.forEach((bf, bi) => {{
        const ratio = parseFloat(bf.getAttribute("data-ratio") || "0.5");
        const startRatio = idx === 0 ? ratio * 0.55 : 0;
        tl.fromTo(
          bf,
          {{ scaleX: startRatio }},
          {{ scaleX: ratio, duration: 0.45, ease: "power3.out", immediateRender: idx === 0 }},
          sc.start + 0.08 + bi * 0.08
        );
        const row = bf.closest(".bar-row");
        if (row && row.getAttribute("data-peak") === "1") {{
          tl.fromTo(
            bf,
            {{ scaleY: 1 }},
            {{ scaleY: 1.16, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.out", immediateRender: false }},
            sc.start + 0.56 + bi * 0.08
          );
        }}
      }});
    }} else if (sc.layout === "list_cards") {{
      const cards = scEl.querySelectorAll(".list-card");
      cards.forEach((card, ci) => {{
        const badge = card.querySelector(".list-badge");
        if (ci > 0) {{
          tl.fromTo(
            card,
            {{ x: 40, opacity: 0 }},
            {{ x: 0, opacity: 1, duration: 0.26, ease: "back.out(1.7)", immediateRender: false }},
            sc.start + ci * 0.22
          );
        }} else {{
          tl.fromTo(card, {{ x: -8 }}, {{ x: 0, duration: 0.16, ease: "power3.out", immediateRender: idx === 0 }}, sc.start);
        }}
        if (badge) {{
          tl.fromTo(
            badge,
            {{ scale: 0.72 }},
            {{ scale: 1, duration: 0.22, ease: "back.out(1.7)", immediateRender: ci === 0 && idx === 0 }},
            sc.start + ci * 0.22 + 0.04
          );
        }}
        if (ci === cards.length - 1 && cards.length > 1) {{
          tl.fromTo(
            card,
            {{ y: 0 }},
            {{ y: -4, duration: 0.09, yoyo: true, repeat: 1, ease: "power2.out", immediateRender: false }},
            sc.start + ci * 0.22 + 0.28
          );
        }}
      }});
    }} else if (sc.layout === "loop_story") {{
      const gLine = scEl.querySelector(".ground-line");
      if (gLine) {{
        tl.fromTo(gLine, {{ scaleX: idx === 0 ? 1 : 0 }}, {{ scaleX: 1, duration: 0.24, ease: "power3.out", immediateRender: idx === 0 }}, sc.start);
      }}
      if (sc.loop_mode === "stack_wireframe") {{
        const wfRows = scEl.querySelectorAll(".wf-row");
        const stepSpan = (sc.dur * 0.72) / Math.max(1, wfRows.length);
        wfRows.forEach((row, wi) => {{
          const at = sc.start + wi * stepSpan;
          const pill = row.querySelector(".wf-pill");
          if (wi > 0) {{
            tl.fromTo(row, {{ y: -18, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 0.22, ease: "back.out(1.7)", immediateRender: false }}, at);
            const prevPill = wfRows[wi - 1].querySelector(".wf-pill");
            if (prevPill) {{
              tl.to(prevPill, {{ opacity: 0.35, duration: 0.14, immediateRender: false }}, at + 0.04);
            }}
          }}
          if (pill) {{
            tl.fromTo(pill, {{ scale: 0.6 }}, {{ scale: 1, duration: 0.22, ease: "back.out(1.7)", immediateRender: wi === 0 && idx === 0 }}, at + 0.04);
          }}
        }});
      }} else if (sc.loop_mode === "loop_compare") {{
        const qm = scEl.querySelector(".ic-qmark");
        if (qm) {{
          tl.fromTo(qm, {{ scale: 0.92 }}, {{ scale: 1.14, duration: 0.32, repeat: Math.max(1, Math.floor(sc.dur / 0.64)), yoyo: true, svgOrigin: "60 60", ease: "power1.inOut" }}, sc.start);
        }}
      }} else {{
        const gtSteps = scEl.querySelectorAll(".gt-step");
        const stepSpan = (sc.dur * 0.78) / Math.max(1, gtSteps.length);
        gtSteps.forEach((stepEl, gi) => {{
          const rawRatio = sc.loop_steps[gi] && typeof sc.loop_steps[gi].at_ratio === "number" ? sc.loop_steps[gi].at_ratio : null;
          const at = rawRatio !== null ? sc.start + rawRatio * sc.dur : sc.start + gi * stepSpan;
          if (gi === 0) {{
            tl.fromTo(stepEl, {{ x: idx === 0 ? 0 : 120, opacity: idx === 0 ? 1 : 0.2 }}, {{ x: 0, opacity: 1, duration: 0.26, ease: "power3.out", immediateRender: idx === 0 }}, at);
          }} else {{
            const prevStep = gtSteps[gi - 1];
            tl.to(prevStep, {{ x: -220, scale: 0.58, opacity: 0.35, duration: 0.28, ease: "power3.out", immediateRender: false }}, at);
            if (gi >= 2) {{
              tl.to(gtSteps[gi - 2], {{ opacity: 0, duration: 0.16, immediateRender: false }}, at);
            }}
            tl.fromTo(stepEl, {{ x: 140, opacity: 0 }}, {{ x: 0, opacity: 1, duration: 0.28, ease: "power3.out", immediateRender: false }}, at);
          }}
        }});
      }}
    }}
  }});

  // Word-Synced Micro-Caption Beat Choreography (Band 3)
  DATA.beats.forEach((b, bi) => {{
    const el = document.getElementById(b.id);
    if (!el) return;
    if (bi > 0) {{
      const prev = document.getElementById(DATA.beats[bi - 1].id);
      if (prev) tl.set(prev, {{ autoAlpha: 0 }}, b.start);
      tl.fromTo(
        el,
        {{ autoAlpha: 0, y: 12, scale: 0.94 }},
        {{ autoAlpha: 1, y: 0, scale: 1, duration: 0.10, ease: "back.out(1.7)", immediateRender: false }},
        b.start
      );
    }}
    const pw = el.querySelector(".cap-pw");
    if (pw) {{
      const popAt = Math.max(b.start + 0.02, b.pw_start);
      tl.fromTo(
        pw,
        {{ scale: 1 }},
        {{ scale: 1.12, duration: 0.07, yoyo: true, repeat: 1, ease: "power2.out", immediateRender: false }},
        popAt
      );
    }}
  }});

  // Keep master timeline exact full duration
  tl.set({{}}, {{}}, DATA.duration);

  // Deterministic frame-accurate updates (equalizer, HUD pulse, typing, stat count-up, quiz numeral)
  function onSeek(t) {{
    const clampedT = Math.max(0, Math.min(DATA.duration, t || 0));
    const frameIdx = Math.min(DATA.rms.length - 1, Math.max(0, Math.floor(clampedT * DATA.fps)));
    const rms = DATA.rms[frameIdx] !== undefined ? DATA.rms[frameIdx] : 0.22;

    // 1. HUD live dot pulse
    if (hudDot) {{
      hudDot.style.opacity = String((0.55 + 0.45 * Math.sin(clampedT * 6.0)).toFixed(3));
    }}

    // 2. 12-bar audio-reactive equalizer
    for (let i = 0; i < eqBars.length; i++) {{
      const wave = 0.35 + 0.65 * Math.abs(Math.sin(clampedT * 14.0 + i * 0.72));
      const hScale = Math.max(0.16, Math.min(1.0, rms * wave * 1.15));
      eqBars[i].style.transform = "scaleY(" + hScale.toFixed(3) + ")";
    }}

    // 3. Active scene deterministic DOM text updates
    let activeSc = DATA.scenes[DATA.scenes.length - 1];
    for (let i = 0; i < DATA.scenes.length; i++) {{
      if (clampedT < DATA.scenes[i].end) {{
        activeSc = DATA.scenes[i];
        break;
      }}
    }}
    if (!activeSc) return;
    const st = Math.max(0, clampedT - activeSc.start);

    // Ensure data-surface is always exact even on arbitrary random seeks
    if (root.getAttribute("data-surface") !== activeSc.surface) {{
      root.setAttribute("data-surface", activeSc.surface);
    }}

    if (activeSc.layout === "data_card" && activeSc.stat) {{
      const sv = document.getElementById("stat-val-" + activeSc.index);
      if (sv) {{
        const p = activeSc.index === 0
          ? 0.70 + 0.30 * Math.min(1, st / 0.42)
          : Math.min(1, st / 0.55);
        sv.textContent = formatAnimatedStat(activeSc.stat, p);
      }}
    }} else if (activeSc.layout === "quiz_timer") {{
      const cd = Math.max(1.5, activeSc.countdown_end || 3.0);
      const rem = Math.max(0, cd - st);
      const numEl = document.getElementById("quiz-num-" + activeSc.index);
      const wrapEl = document.getElementById("quiz-timer-" + activeSc.index);
      if (numEl) {{
        numEl.textContent = String(Math.max(1, Math.ceil(rem)));
      }}
      if (wrapEl) {{
        if (rem <= 1.0 && st < cd) wrapEl.classList.add("quiz-urgent");
        else wrapEl.classList.remove("quiz-urgent");
      }}
    }} else if (activeSc.layout === "terminal_log") {{
      const win = document.getElementById("term-win-" + activeSc.index);
      if (win) {{
        const lines = activeSc.term_lines || [];
        const totalChars = lines.reduce((acc, ln) => acc + ln.length, 0);
        const typeP = Math.min(1, st / Math.max(0.45, activeSc.dur * 0.72));
        let rem = Math.max(18, Math.floor(totalChars * typeP));
        const blinkOn = Math.floor(st * 5.0) % 2 === 0;
        let lastActive = 0;
        const rowEls = win.querySelectorAll(".term-line");
        rowEls.forEach((rowEl, li) => {{
          const raw = lines[li] || "";
          const txtSpan = rowEl.querySelector(".term-txt");
          const curSpan = rowEl.querySelector(".term-cursor");
          if (rem > 0) {{
            const vis = raw.slice(0, rem);
            txtSpan.textContent = vis;
            rem -= raw.length;
            lastActive = li;
          }} else {{
            txtSpan.textContent = "";
          }}
          curSpan.style.opacity = "0";
        }});
        if (rowEls[lastActive]) {{
          const curSpan = rowEls[lastActive].querySelector(".term-cursor");
          if (curSpan) curSpan.style.opacity = blinkOn ? "1" : "0";
        }}
      }}
    }}
  }}

  tl.eventCallback("onUpdate", () => onSeek(tl.time()));
  window.addEventListener("hf-seek", (e) => {{
    const t = e && e.detail && typeof e.detail.time === "number" ? e.detail.time : tl.time();
    onSeek(t);
  }});

  // Register LAST per HyperFrames contract
  window.__timelines["main"] = tl;
  tl.seek(0);
  onSeek(0);
}})();
</script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# HyperFrames CLI Resolution & Execution Helpers
# ---------------------------------------------------------------------------
def _repo_root():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _find_hyperframes_bin():
    env_bin = os.environ.get("HYPERFRAMES_BIN", "").strip()
    if env_bin and os.path.exists(env_bin):
        return env_bin
    local_bin = os.path.join(_repo_root(), "hyperframes", "node_modules", ".bin", "hyperframes")
    if os.path.exists(local_bin):
        return local_bin
    which_bin = shutil.which("hyperframes")
    if which_bin:
        return which_bin
    raise FileNotFoundError(
        "HyperFrames CLI not found. Expected ./hyperframes/node_modules/.bin/hyperframes"
    )


def _hf_env():
    env = os.environ.copy()
    env["HYPERFRAMES_NO_TELEMETRY"] = "1"
    env["HYPERFRAMES_NO_UPDATE_CHECK"] = "1"
    env["DO_NOT_TRACK"] = "1"
    # Fallback to system Chrome if cached chrome-headless-shell isn't available
    if not env.get("HYPERFRAMES_BROWSER_PATH"):
        cache_dir = os.path.join(os.path.expanduser("~"), ".cache", "hyperframes", "chrome")
        if not os.path.isdir(cache_dir) and os.path.exists("/usr/bin/google-chrome"):
            env["HYPERFRAMES_BROWSER_PATH"] = "/usr/bin/google-chrome"
    return env


def _write_hyperframes_project(proj_dir, index_html, wav_path=None, cover_html=None):
    os.makedirs(os.path.join(proj_dir, "assets"), exist_ok=True)
    with open(os.path.join(proj_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
    if cover_html is not None:
        with open(os.path.join(proj_dir, "cover.html"), "w", encoding="utf-8") as f:
            f.write(cover_html)
    if wav_path and os.path.exists(wav_path):
        shutil.copy2(wav_path, os.path.join(proj_dir, "assets", "mix.wav"))


def run_hyperframes_check(proj_dir, safe_zone="reels"):
    """Run `hyperframes check <proj_dir> --json --safe-zone=reels` and return parsed JSON."""
    hf_bin = _find_hyperframes_bin()
    cmd = [hf_bin, "check", proj_dir, "--json", f"--safe-zone={safe_zone}"]
    res = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=_hf_env(),
        timeout=120,
    )
    out = (res.stdout or "").strip()
    try:
        data = json.loads(out)
    except Exception:
        data = {"ok": res.returncode == 0, "raw_stdout": out, "raw_stderr": res.stderr}
    return res.returncode, data


def _extract_frame_jpg(ffmpeg_exe, mp4_path, cover_path, seek_sec=0.20):
    cmd = [
        ffmpeg_exe,
        "-y",
        "-ss",
        f"{seek_sec:.3f}",
        "-i",
        mp4_path,
        "-frames:v",
        "1",
        "-q:v",
        "2",
        cover_path,
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if res.returncode != 0 or not os.path.exists(cover_path):
        raise RuntimeError(
            f"ffmpeg cover extract failed: {res.stderr.decode('utf-8', errors='ignore')[-400:]}"
        )


# ---------------------------------------------------------------------------
# Main HyperFrames Reel Renderer Entrypoint
# ---------------------------------------------------------------------------
def render_reel_hyperframes(
    day_num,
    followers,
    goal,
    scenes,
    out_dir,
    scene_len=2.4,
    config=None,
    export_project_dir=None,
):
    """Render a 1080x1920 30fps Reel MP4 + clean cover JPEG via HeyGen HyperFrames."""
    os.makedirs(out_dir, exist_ok=True)
    cfg = {
        "voice": "en-US-AndrewNeural",
        "voice_rate": "+10%",
        "enable_tts": True,
        "visual_theme": "auto",
        "target_lufs": -13,
        "show_follower_bar": False,
        "hyperframes_quality": "looks",
    }
    if isinstance(config, dict):
        cfg.update(config)

    scenes = list(scenes or [])[:7]
    if not scenes:
        raise ValueError("render_reel_hyperframes requires at least one scene")

    hf_bin = _find_hyperframes_bin()
    ffmpeg_exe = ra._get_ffmpeg_exe()
    theme_spec = resolve_hf_theme(day_num, cfg.get("visual_theme", "auto"))

    # Audio engine expects a theme dict with bpm
    audio_theme = {"bpm": theme_spec["bpm"]}

    mp4_path = os.path.join(out_dir, f"day-{day_num:02d}-reel.mp4")
    cover_path = os.path.join(out_dir, f"day-{day_num:02d}-cover.jpg")

    with tempfile.TemporaryDirectory(prefix="aito1k_hf_") as tmp_dir:
        wav_path = os.path.join(tmp_dir, "mix.wav")
        tracks, total_duration, tts_ok = ra._prepare_scene_timings(
            scenes, cfg, scene_len, ffmpeg_exe, tmp_dir
        )

        # Annotate scene layouts & quiz countdown windows for audio SFX + GSAP sync
        for tr, sc in zip(tracks, scenes):
            layout = str(sc.get("layout", "hook_punch") or "hook_punch").strip().lower()
            tr["layout"] = layout
            if layout == "quiz_timer":
                vdata = sc.get("visual_data") or {}
                req_cd = float(vdata.get("countdown_seconds", 3) or 3)
                tr["countdown_end"] = ra.clamp(req_cd, 1.5, max(1.5, tr["dur"] * 0.62))

        rms_per_frame = ra._synthesize_backing_and_mix(
            tracks, total_duration, audio_theme, cfg, ffmpeg_exe, wav_path
        )

        print(
            f"[hyperframes] Day {day_num:02d} | {len(scenes)} scenes | {total_duration:.2f}s | "
            f"tts={'on' if tts_ok else 'fallback'} | theme={theme_spec['name']}"
        )

        index_html = build_composition_html(
            day_num=day_num,
            theme_spec=theme_spec,
            scenes=scenes,
            tracks=tracks,
            total_duration=total_duration,
            rms_per_frame=rms_per_frame,
            include_audio=True,
            hide_captions=False,
        )
        cover_html = build_composition_html(
            day_num=day_num,
            theme_spec=theme_spec,
            scenes=scenes,
            tracks=tracks,
            total_duration=total_duration,
            rms_per_frame=rms_per_frame,
            include_audio=False,
            hide_captions=True,
        )

        proj_dir = export_project_dir or os.path.join(tmp_dir, "proj")
        _write_hyperframes_project(proj_dir, index_html, wav_path=wav_path)

        quality = str(cfg.get("hyperframes_quality", "looks") or "looks")
        render_cmd = [
            hf_bin,
            "render",
            proj_dir,
            "--fps",
            "30",
            "--quality",
            quality,
            "-o",
            mp4_path,
        ]
        res = subprocess.run(
            render_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=_hf_env(),
            timeout=300,
        )
        if res.returncode != 0 or not os.path.exists(mp4_path):
            raise RuntimeError(
                f"HyperFrames render failed (rc={res.returncode}): "
                f"{(res.stderr or res.stdout)[-1200:]}"
            )

        # Render clean cover frame at t=0.20s in a separate project dir (zero multiple_root_compositions lint)
        cover_proj_dir = os.path.join(tmp_dir, "cover_proj")
        _write_hyperframes_project(cover_proj_dir, cover_html)
        cover_mp4 = os.path.join(tmp_dir, "cover_clip.mp4")
        cover_cmd = [
            hf_bin,
            "render",
            cover_proj_dir,
            "--fps",
            "30",
            "--quality",
            "looks",
            "--start",
            "0.20",
            "--end",
            "0.24",
            "-o",
            cover_mp4,
        ]
        cres = subprocess.run(
            cover_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=_hf_env(),
            timeout=120,
        )
        if cres.returncode == 0 and os.path.exists(cover_mp4):
            _extract_frame_jpg(ffmpeg_exe, cover_mp4, cover_path, seek_sec=0.0)
        else:
            _extract_frame_jpg(ffmpeg_exe, mp4_path, cover_path, seek_sec=0.20)

    return mp4_path, cover_path
