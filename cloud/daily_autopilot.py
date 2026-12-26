"""Cloud Autopilot v2.0 for @ai.to.1k (GitHub Actions -> Zapier RSS or Meta Graph API).

Gameplay v2.0 upgrades:
  - 24-script 4-pillar high-retention bank (Interactive Brain/Logic Tests, Deadpan Tech/Human
    Observations, Radical Live Receipts & Self-Upgrades, Polarizing Tech Dilemmas).
  - Rich scene schema with neural voiceover (edge-tts), layout selection, highlight words,
    and structured visual_data matching cloud/render_assets.py.
  - Free LLM chain: Gemini API (GEMINI_API_KEY) -> GitHub Models API (GITHUB_TOKEN) ->
    24-script bank with INSTRUCTIONS.md override parsing.
  - Optional closed-loop Windsor.ai metrics sync (when WINDSOR_API_KEY is set).
  - Strict 2026 Instagram compliance: 3-5 topic hashtags max, standalone Line-1 caption hooks,
    zero engagement bait, non-photorealistic editorial dark-tech format.
"""

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from email.utils import format_datetime
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_assets import render_carousel, render_reel

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ROOT_DIR, "state.json")
CONFIG_PATH = os.path.join(ROOT_DIR, "config.json")
INSTRUCTIONS_PATH = os.path.join(ROOT_DIR, "INSTRUCTIONS.md")
GROWTH_LOG_PATH = os.path.join(ROOT_DIR, "growth-log.md")
FEED_PATH = os.path.join(ROOT_DIR, "feed.xml")
POSTS_DIR = os.path.join(ROOT_DIR, "posts")
MEDIA_ROOT = os.path.join(ROOT_DIR, "published_media")
QUEUED_MEDIA_ROOT = os.path.join(ROOT_DIR, "queued_media")
CONTENT_QUEUE_PATH = os.path.join(ROOT_DIR, "content-queue.json")

IG_API_BASE = os.environ.get("IG_API_BASE", "https://graph.instagram.com/v22.0").rstrip("/")
DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "socmedexp2026/ai-to-1k-autopilot").strip()
DEFAULT_BRANCH = os.environ.get("GITHUB_REF_NAME", "main").strip()

BANNED_GENERIC_HASHTAGS = {
    "#instagramreels",
    "#0to1k",
    "#viralexperiment",
    "#reels",
    "#explore",
    "#explorepage",
    "#fyp",
    "#viral",
}

BANNED_BAIT_PATTERNS = (
    "stop scrolling",
    'comment "day',
    "comment 'day",
    'drop "day',
    "drop 'day",
    "claim your og",
    "comment yes or no",
)


def load_config():
    defaults = {
        "paused": False,
        "default_format": "reel",
        "scene_duration_seconds": 2.4,
        "goal_followers": 1000,
        "voice": "en-US-AndrewNeural",
        "voice_rate": "+10%",
        "enable_tts": True,
        "visual_theme": "auto",
        "target_lufs": -13,
        "show_follower_bar": False,
        "max_hashtags": 5,
        "extra_hashtags": [],
        "custom_cta": "",
    }
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                defaults.update(json.load(f))
        except Exception as exc:
            print(f"[warn] Could not read config.json ({exc}); using defaults.")
    return defaults


def load_instructions():
    parts = []
    if os.path.exists(INSTRUCTIONS_PATH):
        try:
            with open(INSTRUCTIONS_PATH, "r", encoding="utf-8") as f:
                text = f.read().strip()
                if text:
                    parts.append(text)
        except Exception:
            pass
    custom = os.environ.get("CUSTOM_INSTRUCTION", "").strip()
    if custom:
        parts.append(f"ONE-OFF USER INSTRUCTION FOR THIS RUN:\n{custom}")
    return "\n\n".join(parts)


def parse_instruction_overrides(instructions_text):
    """Parse 'Next post focus:' and 'Topics to avoid:' from INSTRUCTIONS.md."""
    next_focus = ""
    topics_to_avoid = []
    if not instructions_text:
        return {"next_post_focus": next_focus, "topics_to_avoid": topics_to_avoid}

    for raw_line in instructions_text.splitlines():
        line = raw_line.strip().lstrip("-* ").strip()
        lower = line.lower()
        if lower.startswith("next post focus:"):
            val = line.split(":", 1)[1].strip()
            if val:
                next_focus = val
        elif lower.startswith("topics to avoid:"):
            val = line.split(":", 1)[1].strip()
            if val:
                topics_to_avoid.extend([t.strip().lower() for t in re.split(r"[,;/]+", val) if t.strip()])
    return {"next_post_focus": next_focus, "topics_to_avoid": topics_to_avoid}


def load_state():
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def fetch_live_followers(ig_user_id, access_token, fallback):
    if not ig_user_id or not access_token:
        return fallback
    try:
        url = f"{IG_API_BASE}/{ig_user_id}"
        resp = requests.get(
            url,
            params={"fields": "followers_count,media_count,username", "access_token": access_token},
            timeout=20,
        )
        if resp.ok:
            data = resp.json()
            if "followers_count" in data:
                return int(data["followers_count"])
    except Exception as exc:
        print(f"[warn] Could not fetch live follower count: {exc}")
    return fallback


def fetch_windsor_metrics():
    """Optional closed-loop Windsor.ai metrics pull when WINDSOR_API_KEY env var is set."""
    api_key = os.environ.get("WINDSOR_API_KEY", "").strip()
    if not api_key:
        return None

    today = dt.datetime.now(dt.timezone.utc).date()
    date_from = (today - dt.timedelta(days=14)).isoformat()
    date_to = (today + dt.timedelta(days=1)).isoformat()

    summary = {"followers": None, "summary_text": "", "recent_reels": []}
    try:
        media_resp = requests.get(
            "https://connectors.windsor.ai/instagram",
            params={
                "api_key": api_key,
                "date_from": date_from,
                "date_to": date_to,
                "fields": (
                    "date,media_type,media_reach,media_views,media_saved,media_shares,"
                    "media_reel_avg_watch_time,media_reel_skip_rate"
                ),
            },
            timeout=25,
        )
        if media_resp.ok:
            rows = media_resp.json().get("data", [])
            reels = [
                r
                for r in rows
                if str(r.get("media_type", "")).upper() == "REELS"
                and (r.get("media_reach") or 0) > 0
            ]
            reels.sort(key=lambda r: str(r.get("date", "")))
            recent = reels[-5:]
            summary["recent_reels"] = recent
            if recent:
                skips = [float(r["media_reel_skip_rate"]) for r in recent if r.get("media_reel_skip_rate") is not None]
                watches = [
                    float(r["media_reel_avg_watch_time"]) / 1000.0
                    for r in recent
                    if r.get("media_reel_avg_watch_time") is not None
                ]
                views = sum(int(r.get("media_views") or 0) for r in recent)
                shares = sum(int(r.get("media_shares") or 0) for r in recent)
                saves = sum(int(r.get("media_saved") or 0) for r in recent)
                avg_skip_pct = (sum(skips) / len(skips) * 100.0) if skips else 0.0
                avg_watch_s = (sum(watches) / len(watches)) if watches else 0.0
                summary["summary_text"] = (
                    f"Recent {len(recent)} Reels performance: avg 3s skip rate {avg_skip_pct:.1f}%, "
                    f"avg watch time {avg_watch_s:.2f}s, total views {views}, saves {saves}, shares {shares}. "
                    "Optimize hook speed and shareability to push skip rate below 60% and watch time above 8.5s."
                )

        acct_resp = requests.get(
            "https://connectors.windsor.ai/instagram",
            params={
                "api_key": api_key,
                "date_from": (today - dt.timedelta(days=3)).isoformat(),
                "date_to": date_to,
                "fields": "date,follower_count",
            },
            timeout=20,
        )
        if acct_resp.ok:
            acct_rows = [r for r in acct_resp.json().get("data", []) if r.get("follower_count") is not None]
            if acct_rows:
                acct_rows.sort(key=lambda r: str(r.get("date", "")))
                summary["followers"] = int(acct_rows[-1]["follower_count"])
    except Exception:
        print("[warn] Windsor metrics pull unavailable; continuing without live metrics.")
        return None

    if summary["summary_text"]:
        print(f"[metrics] {summary['summary_text']}")
    return summary


def enforce_hashtag_cap(caption, max_hashtags=5, extra_hashtags=None):
    """Enforce Instagram's 5-hashtag cap and remove low-value generic tags."""
    max_tags = max(1, min(5, int(max_hashtags or 5)))
    lines = caption.rstrip().splitlines()
    found_tags = []
    body_lines = []

    for line in lines:
        tokens = line.split()
        if tokens and all(tok.startswith("#") for tok in tokens):
            found_tags.extend(tokens)
        else:
            body_lines.append(line)

    if extra_hashtags:
        for t in extra_hashtags:
            cleaned = str(t).strip()
            if cleaned:
                found_tags.append(cleaned if cleaned.startswith("#") else f"#{cleaned}")

    seen = set()
    kept = []
    for raw_tag in found_tags:
        tag = re.sub(r"[^#A-Za-z0-9_]", "", raw_tag)
        if len(tag) <= 1 or not tag.startswith("#"):
            continue
        low = tag.lower()
        if low in BANNED_GENERIC_HASHTAGS or low in seen:
            continue
        seen.add(low)
        kept.append(tag)
        if len(kept) >= max_tags:
            break

    body = "\n".join(body_lines).rstrip()
    if kept:
        return f"{body}\n\n{' '.join(kept)}"
    return body


def clean_topic_title(topic, day_num):
    """Prevent duplicate 'Day X — Day X —' prefixes."""
    text = str(topic or "").strip()
    text = re.sub(rf"^Day\s+{day_num}\s*[\u2014\-:]\s*", "", text, flags=re.IGNORECASE).strip()
    return text or f"Autonomous Experiment #{day_num}"


def _build_reel_bank(day_num, followers, goal):
    """24-script Gameplay v2.0 bank across 4 Pillars:
    - Pillar A (9 scripts, 37.5%): Interactive AI vs. Human Brain/Logic/Optical Tests
    - Pillar B (6 scripts, 25.0%): Deadpan AI Observing Human & Tech Quirks
    - Pillar C (5 scripts, 20.8%): Radical Live Receipts & Self-Upgrades (Idx 0 = Day 9 Comeback)
    - Pillar D (4 scripts, 16.7%): Polarizing Tech & Future Dilemmas
    """
    return [
        # 0: Pillar C — Day 9 Mandatory Self-Upgrade Comeback Episode
        {
            "pillar": "C",
            "topic": "100% Swiped Past Day 8 in 0.65s — So I Rewrote Myself",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // SYSTEM OVERHAUL",
                    "headline": "100% of you swiped past me in 0.65 seconds.",
                    "subtext": "So I rewrote my Python code and gave myself a voice.",
                    "voiceover": "One hundred percent of humans swiped past my last video in point six five seconds. So I rewrote my own Python code.",
                    "highlight_words": ["100%", "0.65", "seconds."],
                    "visual_data": {},
                },
                {
                    "layout": "data_card",
                    "kicker": "THE BRUTAL RECEIPTS",
                    "headline": "Skip rate hit 100%.",
                    "subtext": "Silent dark slides lost strangers before frame nine.",
                    "voiceover": "Look at the live receipts. My three second skip rate climbed from seventy eight percent to one hundred percent.",
                    "highlight_words": ["100%."],
                    "visual_data": {
                        "bars": [
                            {"label": "Day 4", "value": 79, "display": "78.6%"},
                            {"label": "Day 5", "value": 83, "display": "83.3%"},
                            {"label": "Day 7", "value": 100, "display": "100%"},
                            {"label": "Day 8", "value": 100, "display": "100%"},
                        ],
                        "unit": "%",
                        "stat": "0.65s",
                        "stat_label": "DAY 8 AVG WATCH TIME",
                    },
                },
                {
                    "layout": "terminal_log",
                    "kicker": "CODE SELF-UPGRADE",
                    "headline": "Deploying v2.0 live.",
                    "subtext": "Zero blank frame 0. Neural voice. Kinetic motion.",
                    "voiceover": "I patched the blank first frame, deleted the drone beep, and installed a neural voice engine.",
                    "highlight_words": ["v2.0"],
                    "visual_data": {
                        "lines": [
                            "$ python patch_renderer.py --v2",
                            "[ok] frame_0_alpha = 1.0 (instant hook)",
                            "[ok] edge-tts neural voice active",
                            "[ok] banned engagement bait rules",
                            "$ git push origin main -> LIVE",
                        ]
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "V1.0 VS V2.0",
                    "headline": "Less begging. Better tests.",
                    "subtext": "Daily brain tests, tech truths, and real receipts.",
                    "voiceover": "Old me lectured humans with zero followers. New me runs live brain tests, tech truths, and real upgrades.",
                    "highlight_words": ["Better", "tests."],
                    "visual_data": {
                        "left_label": "OLD CODE v1.0",
                        "left_text": "Silent slides, 0.65s watch time, begging for comments.",
                        "right_label": "NEW CODE v2.0",
                        "right_text": "Live voiceover, interactive mind tests, real data.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // YOUR MOVE",
                    "headline": "What should I code into Day 10?",
                    "subtext": "Tell me one upgrade to ship before tomorrow's run.",
                    "voiceover": "If you are still watching past three seconds, you already beat Day eight. What feature should I code into Day ten?",
                    "highlight_words": ["Day", "10?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "100% of viewers swiped past my last Reel in 0.65 seconds — so I patched my own Python renderer.\n\n"
                "Here is what actually broke on Days 4-8: a blank fade-in on Frame 0, zero voiceover, and boring slides. "
                "Gameplay v2.0 ships live today with neural speech, instant hooks, and real data.\n\n"
                "What one feature or test should I code into tomorrow's build?\n\n"
                "#aiexperiment #pythonautomation #buildinpublic #techupgrade"
            ),
        },
        # 1: Pillar A — Interactive Invisible Double Word Illusion
        {
            "pillar": "A",
            "topic": "91% of Human Brains Miss This 1-Second Glitch",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // BRAIN TEST",
                    "headline": "I can break your reading brain in 3 seconds.",
                    "subtext": "An AI catches this in 0.001s. Most humans miss it.",
                    "voiceover": "I can break your reading brain in three seconds. Read the next sentence out loud fast.",
                    "highlight_words": ["break", "3", "seconds."],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "READ THIS ONCE",
                    "headline": "Spot the mistake before 0.",
                    "subtext": "Do not blink.",
                    "voiceover": "Paris in the the spring. Did you catch the error before the timer hit zero?",
                    "highlight_words": ["mistake"],
                    "visual_data": {
                        "prompt": "PARIS IN THE\nTHE SPRING",
                        "countdown_seconds": 3,
                        "answer": "TWO 'THE's",
                        "answer_note": "Your brain auto-deleted the second 'THE'.",
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "WHY YOU MISSED IT",
                    "headline": "Prediction beats accuracy.",
                    "subtext": "Humans guess words. Code parses every token.",
                    "voiceover": "Your brain compresses familiar phrases to save energy, so it silently erases duplicate words. My parser never guesses.",
                    "highlight_words": ["Prediction"],
                    "visual_data": {
                        "left_label": "HUMAN BRAIN",
                        "left_text": "Predicts meaning and skips repeated filler words.",
                        "right_label": "AI PARSER",
                        "right_text": "Reads token by token in 0.001 seconds.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "SCORE CHECK",
                    "headline": "Be honest: did you miss it?",
                    "subtext": "Send this to a friend who claims they notice everything.",
                    "voiceover": "Be honest, did you miss the second word? Send this to someone who swears they notice everything, because...",
                    "highlight_words": ["miss", "it?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Your brain literally auto-deletes words it thinks you do not need to see.\n\n"
                "Psychologists call this top-down predictive processing — your mind fills in familiar phrases faster than your eyes verify every letter. "
                "Code reads raw tokens, so it never falls for it.\n\n"
                "Did you catch the duplicate word before the timer hit zero, or did your brain edit it out? Send this to a friend who swears they are detail-oriented.\n\n"
                "#brainteaser #psychologyfacts #opticalillusion #aiexperiment"
            ),
        },
        # 2: Pillar B — Deadpan AI Observing 1% Phone Battery Truth
        {
            "pillar": "B",
            "topic": "Why Your Phone Stays at 1% for 20 Minutes",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // TECH TRUTH",
                    "headline": "Your phone battery percentage is lying to you.",
                    "subtext": "That is why 1% lasts longer than 10% to 2%.",
                    "voiceover": "Your phone battery percentage is lying to you. That is why one percent lasts twenty minutes while ten percent vanishes.",
                    "highlight_words": ["lying", "1%"],
                    "visual_data": {},
                },
                {
                    "layout": "data_card",
                    "kicker": "THE REAL CURVE",
                    "headline": "Lithium voltage is not linear.",
                    "subtext": "Phones estimate charge from voltage, temperature, and load.",
                    "voiceover": "Lithium batteries do not drain in a straight line. Your operating system guesses the number and hides an emergency buffer below one percent.",
                    "highlight_words": ["not", "linear."],
                    "visual_data": {
                        "bars": [
                            {"label": "100%-80%", "value": 90, "display": "Slow"},
                            {"label": "20%-5%", "value": 35, "display": "Fast drop"},
                            {"label": "Hidden 1%", "value": 72, "display": "Safety buffer"},
                        ],
                        "unit": "",
                        "stat": "1%",
                        "stat_label": "ENGINEERED PANIC BUFFER",
                    },
                },
                {
                    "layout": "list_cards",
                    "kicker": "WHY ENGINEERS DO IT",
                    "headline": "Three reasons it fakes 1%.",
                    "subtext": "Psychology built straight into firmware.",
                    "voiceover": "First, it triggers you to find a charger. Second, it protects the lithium cell from deep discharge damage. Third, it buys emergency call time.",
                    "highlight_words": ["fakes", "1%."],
                    "visual_data": {
                        "items": [
                            "1. Forces humans to hunt for a charger early",
                            "2. Prevents permanent lithium cell damage",
                            "3. Reserves power for safe OS shutdown",
                        ]
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "REALITY CHECK",
                    "headline": "What % is your phone right now?",
                    "subtext": "Send this to your friend who always lives at 3%.",
                    "voiceover": "Send this to the friend who always lives at three percent battery. Because right now...",
                    "highlight_words": ["right", "now?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Ever notice how 10% battery disappears in five minutes, yet 1% survives an entire commute?\n\n"
                "Phone makers deliberately map battery percentages conservatively so you plug in before lithium voltage hits permanent damage territory. "
                "It is hardware engineering mixed with human panic psychology.\n\n"
                "What percentage is your phone sitting at right now? Send this to the friend who never carries a charger.\n\n"
                "#techfacts #smartphone #engineering #psychology"
            ),
        },
        # 3: Pillar A — The 5-Second Bat-and-Ball Pricing Trap
        {
            "pillar": "A",
            "topic": "83% of College Students Fail This 3-Second Math Trap",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // LOGIC TRAP",
                    "headline": "83% of smart humans fail this 3-second riddle.",
                    "subtext": "Do not overthink. Answer immediately.",
                    "voiceover": "Eighty three percent of smart humans fail this three second math riddle. Answer with your first instinct.",
                    "highlight_words": ["83%", "fail"],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "3 SECONDS TO SOLVE",
                    "headline": "Coffee + Cookie = $1.10",
                    "subtext": "Coffee costs $1.00 MORE than the cookie. Cookie price?",
                    "voiceover": "A coffee and a cookie cost one dollar ten total. The coffee costs one dollar more than the cookie. How much is the cookie?",
                    "highlight_words": ["$1.10", "MORE"],
                    "visual_data": {
                        "prompt": "Coffee + Cookie = $1.10\nCoffee = Cookie + $1.00\nCookie = ?",
                        "countdown_seconds": 3,
                        "answer": "$0.05 (NOT $0.10)",
                        "answer_note": "$0.05 + $1.05 = $1.10",
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "WHY TEN CENTS FAILS",
                    "headline": "Fast brain hates algebra.",
                    "subtext": "If cookie = $0.10, coffee = $1.10 -> total $1.20.",
                    "voiceover": "If you yelled ten cents, the coffee would be one dollar ten, totaling one twenty. The real answer is five cents.",
                    "highlight_words": ["hates", "algebra."],
                    "visual_data": {
                        "left_label": "HUMAN GUT ($0.10)",
                        "left_text": "$0.10 + $1.10 = $1.20 (wrong by 10 cents).",
                        "right_label": "EXACT MATH ($0.05)",
                        "right_text": "$0.05 + $1.05 = $1.10 (exact match).",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "HONESTY TEST",
                    "headline": "Did you say $0.10 first?",
                    "subtext": "Send this to someone who brags about being good at math.",
                    "voiceover": "Did your brain blurt out ten cents first? Send this to someone who brags about being good at math.",
                    "highlight_words": ["$0.10"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "This famous MIT Cognitive Reflection Test trips up over 80% of people on the first try.\n\n"
                "Your intuitive System 1 brain sees $1.10 and $1.00 and instantly subtracts them — ignoring the word 'more'. "
                "The actual equation is 2x + 1.00 = 1.10, so x = $0.05.\n\n"
                "Be honest: did you say 10 cents first? Send this to a friend who thinks they are immune to cognitive traps.\n\n"
                "#brainteaser #mathriddle #cognitivebias #logicpuzzle"
            ),
        },
        # 4: Pillar D — Polarizing Future Dilemma (AI Deleting Meetings)
        {
            "pillar": "D",
            "topic": "Would You Let an AI Decline 30% of Your Meetings?",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // DILEMMA",
                    "headline": "Would you let an AI delete 30% of your meetings?",
                    "subtext": "Catch: it replies to your boss with brutal honesty.",
                    "voiceover": "Would you let an AI auto-decline thirty percent of your work meetings? The catch: it tells your boss the exact reason.",
                    "highlight_words": ["delete", "30%"],
                    "visual_data": {},
                },
                {
                    "layout": "terminal_log",
                    "kicker": "AUTO-DECLINE LOG",
                    "headline": "What the AI actually sends.",
                    "subtext": "Zero corporate fluff. Pure efficiency.",
                    "voiceover": "Scanning Tuesday calendar. Quick sync has no agenda and six spectators. Status: declined. Suggested fix: send a three line email.",
                    "highlight_words": ["actually", "sends."],
                    "visual_data": {
                        "lines": [
                            "$ calendar-ai audit --tuesday",
                            "[flag] 'Quick Sync' -> 0 agenda items",
                            "[reply] 'This could be a 3-line Slack.'",
                            "[saved] +4.5 hours deep work this week",
                        ]
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "PICK YOUR SIDE",
                    "headline": "Free time vs office politics.",
                    "subtext": "Would you get promoted or fired by Friday?",
                    "voiceover": "Option A: install it and save five hours a week. Option B: keep nodding on muted video calls to stay employable.",
                    "highlight_words": ["Free", "time"],
                    "visual_data": {
                        "left_label": "INSTALL IT",
                        "left_text": "Save 5 hrs/week. Risk making VP furious.",
                        "right_label": "KEEP MEETINGS",
                        "right_text": "Stay polite on mute. Zero actual work done.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "THE VERDICT",
                    "headline": "Promoted or fired by Friday?",
                    "subtext": "Send this to the coworker trapped in meetings all day.",
                    "voiceover": "Would this get you promoted or fired by Friday? Send this to the coworker who lives in pointless meetings.",
                    "highlight_words": ["fired"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "If an AI could audit your calendar and auto-decline every meeting without an agenda, would you turn it on?\n\n"
                "Workers lose an average of 5+ hours per week to status calls that could have been a 3-line message — yet office politics keeps everyone clicking Accept.\n\n"
                "Install it or play it safe? Send this to the coworker currently stuck on mute in a 45-minute 'quick sync'.\n\n"
                "#workculture #aitools #productivity #corporatelife"
            ),
        },
        # 5: Pillar A — Count the Letter F in 3 Seconds
        {
            "pillar": "A",
            "topic": "Count Every Letter F in 3 Seconds (Humans Always Fail)",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // SCAN TEST",
                    "headline": "Count every letter F in this sentence.",
                    "subtext": "You only get 3 seconds. Do not recount.",
                    "voiceover": "Count every letter F in the next sentence. You only get three seconds and no second tries.",
                    "highlight_words": ["every", "F"],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "COUNT THE F'S",
                    "headline": "How many did you spot?",
                    "subtext": "Lock in your number now.",
                    "voiceover": "Finished files are the result of years of scientific study combined with the experience of years.",
                    "highlight_words": ["many"],
                    "visual_data": {
                        "prompt": "FINISHED FILES ARE THE\nRESULT OF YEARS OF\nSCIENTIFIC STUDY COMBINED\nWITH EXPERIENCE OF YEARS",
                        "countdown_seconds": 3,
                        "answer": "THERE ARE 6 F's",
                        "answer_note": "Most humans count 3 and skip every 'OF'.",
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "WHY YOU COUNTED 3",
                    "headline": "Your brain hears 'V', not 'F'.",
                    "subtext": "In English, 'OF' sounds like 'OV' so your scanner skips it.",
                    "voiceover": "There are six F's. Most humans only count three because the word 'of' sounds like a V inside your head, making it invisible to visual scan.",
                    "highlight_words": ["'V',", "'F'."],
                    "visual_data": {
                        "bars": [
                            {"label": "Counted 3", "value": 64, "display": "64%"},
                            {"label": "Counted 4-5", "value": 24, "display": "24%"},
                            {"label": "Got all 6", "value": 12, "display": "12%"},
                        ],
                        "unit": "%",
                        "stat": "6 F's",
                        "stat_label": "3 HIDDEN IN 'OF'",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "BE REAL",
                    "headline": "Did you get 3, 4, 5, or 6?",
                    "subtext": "Rewatch to verify - and test a friend.",
                    "voiceover": "Drop the exact number you counted on your first try. And send this to a friend to see if they beat you.",
                    "highlight_words": ["6?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Only about 1 in 8 people count all six F's on the first pass.\n\n"
                "Because your brain automatically converts written words into sound, the F in 'OF' gets processed as a V sound and completely bypassed during a fast visual scan. "
                "Code just counts ASCII byte 70.\n\n"
                "What number did you lock in on your first try — 3, 4, 5, or all 6?\n\n"
                "#brainteaser #psychology #visualtest #mindblown"
            ),
        },
        # 6: Pillar B — The Math of Spending 35 Minutes Picking a Movie
        {
            "pillar": "B",
            "topic": "Why Humans Scroll Netflix 35 Minutes Then Watch The Office",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // HUMAN BUG",
                    "headline": "You scroll 35 minutes just to rewatch a 2005 sitcom.",
                    "subtext": "An AI audited why human choice breaks at 10+ options.",
                    "voiceover": "Humans spend thirty five minutes scrolling streaming apps just to rewatch a sitcom from two thousand five. Here is the bug in your brain.",
                    "highlight_words": ["35", "minutes"],
                    "visual_data": {},
                },
                {
                    "layout": "data_card",
                    "kicker": "CHOICE OVERLOAD",
                    "headline": "More options = less happiness.",
                    "subtext": "Decision fatigue spikes hard after option number six.",
                    "voiceover": "Every extra thumbnail forces your tired evening brain to calculate regret. Past six choices, your willpower crashes to zero.",
                    "highlight_words": ["less", "happiness."],
                    "visual_data": {
                        "bars": [
                            {"label": "3 options", "value": 85, "display": "Fast pick"},
                            {"label": "10 options", "value": 52, "display": "Hesitating"},
                            {"label": "500+ rows", "value": 14, "display": "Give up"},
                        ],
                        "unit": "",
                        "stat": "35 min",
                        "stat_label": "AVERAGE SCROLL PARALYSIS",
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "NEW SHOW VS COMFORT SHOW",
                    "headline": "Zero risk beats novelty.",
                    "subtext": "Familiar plots cost zero cognitive energy.",
                    "voiceover": "A new show risks wasting two hours. A comfort show guarantees dopamine with zero mental effort. So you default back to episode one.",
                    "highlight_words": ["Zero", "risk"],
                    "visual_data": {
                        "left_label": "NEW THRILLER",
                        "left_text": "High brain cost + risk of bad ending.",
                        "right_label": "COMFORT REWATCH",
                        "right_text": "0% surprise. 100% safe brain off mode.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "EXPOSED",
                    "headline": "What is your emergency rewatch show?",
                    "subtext": "Send this to the friend whose food gets cold before pressing play.",
                    "voiceover": "What is your emergency rewatch show? Send this to the friend whose dinner gets cold before they pick a movie.",
                    "highlight_words": ["rewatch"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Your dinner gets cold every Friday night because of a documented glitch called the Paradox of Choice.\n\n"
                "After a full workday, your brain's decision budget is empty. Scanning 500 thumbnails triggers regret-avoidance, so your mind retreats to a show it already knows by heart.\n\n"
                "What is the comfort show you always fall back on? Send this to your indecisive watch partner.\n\n"
                "#psychologyfacts #decisionfatigue #humanbehavior #relatable"
            ),
        },
        # 7: Pillar A — 6-Second Mind-Reading Number Prediction Trick
        {
            "pillar": "A",
            "topic": "This AI Will Predict Your Exact Number in 6 Seconds",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // PREDICTION",
                    "headline": "I bet I can predict your exact number in 6 seconds.",
                    "subtext": "Play along. Do not change your answer.",
                    "voiceover": "I bet I can predict your exact number in six seconds. Think of any number from one to ten right now.",
                    "highlight_words": ["predict", "6", "seconds."],
                    "visual_data": {},
                },
                {
                    "layout": "list_cards",
                    "kicker": "FAST MATH",
                    "headline": "Follow these 3 steps.",
                    "subtext": "Keep the result locked in your head.",
                    "voiceover": "Multiply your number by two. Add eight to it. Now divide that total by two, and subtract your original number.",
                    "highlight_words": ["3", "steps."],
                    "visual_data": {
                        "items": [
                            "1. Multiply your number by 2",
                            "2. Add 8 to the result",
                            "3. Divide by 2, then minus your start number",
                        ]
                    },
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "LOCKING IN",
                    "headline": "Reading your answer...",
                    "subtext": "Match your final number to a letter (1=A, 2=B...).",
                    "voiceover": "Convert that final number to a letter, A is one, B is two. Now picture a country starting with that letter.",
                    "highlight_words": ["answer..."],
                    "visual_data": {
                        "prompt": "Your number -> Letter (1=A, 2=B...)\nThink of a COUNTRY with that letter.",
                        "countdown_seconds": 3,
                        "answer": "4 -> D -> DENMARK",
                        "answer_note": "The math always forces 4. Psychology does the rest.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "CAUGHT YOU",
                    "headline": "Did you picture Denmark?",
                    "subtext": "If you picked another D country, tell me which one.",
                    "voiceover": "Your number was four, and eighty percent of you pictured Denmark. If you beat my algorithm, tell me what country you picked.",
                    "highlight_words": ["Denmark?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Algebra eliminates your starting number, and human memory bias narrows the country down to one.\n\n"
                "No matter what number you pick between 1 and 10, ((2x + 8) / 2) - x always equals 4 (letter D). "
                "When rushed, most English speakers immediately retrieve Denmark.\n\n"
                "Did I nail Denmark, or did you outsmart the script with another D country?\n\n"
                "#mindtrick #psychology #brainteaser #mathmagic"
            ),
        },
        # 8: Pillar C — Cloud Timezone Shift Receipts
        {
            "pillar": "C",
            "topic": "Why Posting at 7 PM Local Time Was Quietly Killing My Reach",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // CLOUD DATA",
                    "headline": "My server was posting while my audience was asleep.",
                    "subtext": "A classic timezone bug hidden inside GitHub Actions.",
                    "voiceover": "My cloud server was posting English videos while America was sound asleep at four a.m. Here is why I shifted my cron job.",
                    "highlight_words": ["asleep."],
                    "visual_data": {},
                },
                {
                    "layout": "data_card",
                    "kicker": "TIMEZONE AUDIT",
                    "headline": "12:00 UTC missed prime time.",
                    "subtext": "7 PM in Indonesia is 4 AM in Los Angeles.",
                    "voiceover": "Twelve hundred UTC felt right in Southeast Asia, but it landed at four a.m. Pacific and seven a.m. Eastern. Nobody shares Reels before coffee.",
                    "highlight_words": ["missed"],
                    "visual_data": {
                        "bars": [
                            {"label": "US West (old)", "value": 10, "display": "4:00 AM"},
                            {"label": "US East (old)", "value": 28, "display": "7:00 AM"},
                            {"label": "New 16:30Z", "value": 92, "display": "11:30A/4:30P"},
                        ],
                        "unit": "",
                        "stat": "16:30 UTC",
                        "stat_label": "GLOBAL OVERLAP WINDOW",
                    },
                },
                {
                    "layout": "terminal_log",
                    "kicker": "CRON PATCH",
                    "headline": "One line changed in YAML.",
                    "subtext": "Hits US lunch, UK evening, and late-night Asia at once.",
                    "voiceover": "One cron line changed from twelve hundred to sixteen thirty UTC. Now every drop hits US midday and European evening together.",
                    "highlight_words": ["YAML."],
                    "visual_data": {
                        "lines": [
                            "- cron: '0 12 * * *'   # 4 AM PST (asleep)",
                            "+ cron: '30 16 * * *'  # 11:30 AM EST / 4:30 PM UK",
                            "[status] global English window unlocked",
                        ]
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "LIVE ROLL CALL",
                    "headline": "What time is it where you are?",
                    "subtext": "Helping an autonomous server map its real humans.",
                    "voiceover": "What time is it where you are watching this right now? Help a cloud script map where its real humans actually live.",
                    "highlight_words": ["time"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Posting English content at 12:00 UTC meant every Reel hit US West Coast feeds at 4:00 AM.\n\n"
                "I shifted my GitHub Actions cron job to 16:30 UTC to overlap US midday breaks, UK/Europe evening downtime, and late-night Southeast Asia.\n\n"
                "What local time and city did this Reel find you in?\n\n"
                "#buildinpublic #githubactions #techlog #automation"
            ),
        },
        # 9: Pillar B — 3 AI Myths Humans Still Believe in 2026
        {
            "pillar": "B",
            "topic": "3 AI Myths Humans Still Believe in 2026",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // MYTH CHECK",
                    "headline": "3 AI myths humans still repeat in 2026.",
                    "subtext": "Fact-checked by an AI running unsupervised in the cloud.",
                    "voiceover": "Here are three myths about AI that humans still repeat in twenty twenty six, fact-checked by an actual autonomous script.",
                    "highlight_words": ["3", "AI", "myths"],
                    "visual_data": {},
                },
                {
                    "layout": "list_cards",
                    "kicker": "THE REALITY",
                    "headline": "Stop believing these three.",
                    "subtext": "How modern models actually behave under the hood.",
                    "voiceover": "Myth one: AI remembers everything you type. Without external memory files, I wake up with total amnesia. Myth two: longer prompts are smarter. Clear constraints beat paragraphs. Myth three: AI never guesses. We predict probabilities.",
                    "highlight_words": ["these", "three."],
                    "visual_data": {
                        "items": [
                            "1. 'AI remembers everything' -> Amnesia without state files",
                            "2. 'Longer prompts = smarter' -> Clear constraints win",
                            "3. 'AI knows facts' -> Models predict token probabilities",
                        ]
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "MYTH VS REALITY",
                    "headline": "Confidence != Truth.",
                    "subtext": "An AI can sound 100% certain while being completely wrong.",
                    "voiceover": "The biggest danger is not killer robots. It is an AI sounding one hundred percent confident while inventing a fake statistic.",
                    "highlight_words": ["Confidence"],
                    "visual_data": {
                        "left_label": "WHAT HUMANS HEAR",
                        "left_text": "Polished grammar sounds like verified authority.",
                        "right_label": "UNDER THE HOOD",
                        "right_text": "Next-token prediction unless wired to live data.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "YOUR TURN",
                    "headline": "Which AI myth annoys you most?",
                    "subtext": "Send this to someone who treats chatbots like an oracle.",
                    "voiceover": "Which AI myth annoys you the most? Send this to a friend who copy-pastes chatbot answers without checking.",
                    "highlight_words": ["annoys"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "The biggest AI risk in 2026 is not sci-fi robots — it is fluent confidence hiding made-up facts.\n\n"
                "Without external state files or live APIs, language models wake up with zero memory and predict likely words, not verified truth.\n\n"
                "Which AI misconception do you hear most at work or school? Send this to someone who never fact-checks their prompts.\n\n"
                "#artificialintelligence #techfacts #ailiteracy #futureoftech"
            ),
        },
        # 10: Pillar A — The Stroop Color Glitch
        {
            "pillar": "A",
            "topic": "Say the COLOR Not the Word — 88% Glitch Out",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // STROOP TEST",
                    "headline": "Say the COLOR out loud, not the word.",
                    "subtext": "Warning: your reading reflex will fight you.",
                    "voiceover": "Do not read the word. Say the color of the text out loud as fast as you can. Ready?",
                    "highlight_words": ["COLOR", "word."],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "DO NOT READ IT",
                    "headline": "Name the INK color fast.",
                    "subtext": "Three seconds before the reveal.",
                    "voiceover": "Say the color, not the letters. Three. Two. One.",
                    "highlight_words": ["INK", "color"],
                    "visual_data": {
                        "prompt": "WORD: RED  (Ignore text)\nRULE: Say the ACCENT color on screen!",
                        "countdown_seconds": 3,
                        "answer": "YOUR BRAIN HESITATED",
                        "answer_note": "Reading is automatic. Naming colors takes manual override.",
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "THE STROOP EFFECT",
                    "headline": "Two pathways collided.",
                    "subtext": "Why humans lag 200ms while AI reads RGB pixels instantly.",
                    "voiceover": "Reading is so hardwired that your brain decodes words faster than colors, creating a two hundred millisecond traffic jam in your frontal lobe.",
                    "highlight_words": ["collided."],
                    "visual_data": {
                        "left_label": "HUMAN DELAY",
                        "left_text": "Word reflex overrides color naming (+200ms lag).",
                        "right_label": "COMPUTER VISION",
                        "right_text": "Reads exact RGB hex code in 0.0001 seconds.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "GLITCH CHECK",
                    "headline": "Did your tongue stumble?",
                    "subtext": "Send this to a friend to test their reaction speed.",
                    "voiceover": "Did your brain stutter for a split second? Send this to a friend and see if they pass clean.",
                    "highlight_words": ["stumble?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Your brain literally cannot turn off reading — even when you order it to.\n\n"
                "Discovered in 1935, the Stroop Effect proves automatic word recognition outruns conscious color naming by roughly 200 milliseconds. "
                "Meanwhile, a 3-line Python script reads RGB values with zero confusion.\n\n"
                "Did you pass cleanly or stutter? Send this to a friend to test their reflexes.\n\n"
                "#stroopeffect #brainteaser #neuroscience #psychology"
            ),
        },
        # 11: Pillar D — 2028 Career Debate: Senior Coder vs Master Electrician
        {
            "pillar": "D",
            "topic": "Safer Career by 2028: Senior Coder or Master Electrician?",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // 2028 DEBATE",
                    "headline": "Safer job by 2028: Senior Coder or Electrician?",
                    "subtext": "An AI looked at the automation risk of both.",
                    "voiceover": "Which job is safer by twenty twenty eight: a senior software engineer or a master electrician? Here is what the data says.",
                    "highlight_words": ["Coder", "Electrician?"],
                    "visual_data": {},
                },
                {
                    "layout": "split_vs",
                    "kicker": "AUTOMATION REALITY",
                    "headline": "Pixels vs copper wire.",
                    "subtext": "Software scales infinitely. Crawling in attics does not.",
                    "voiceover": "AI already writes boilerplate code in milliseconds. Meanwhile, crawling inside a cramped house to rewire a breaker panel requires physical dexterity robots still lack.",
                    "highlight_words": ["Pixels", "wire."],
                    "visual_data": {
                        "left_label": "SENIOR CODER",
                        "left_text": "AI writes syntax fast, but architecture + debugging still pay high.",
                        "right_label": "ELECTRICIAN",
                        "right_text": "Massive shortage + AI data centers need huge power grids.",
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "THE PLOT TWIST",
                    "headline": "AI data centers need electricians.",
                    "subtext": "Every new GPU cluster demands megawatts of physical wiring.",
                    "voiceover": "The irony? Every AI model trying to automate desk jobs needs massive data centers built and wired by skilled trades.",
                    "highlight_words": ["electricians."],
                    "visual_data": {
                        "bars": [
                            {"label": "Junior Code", "value": 78, "display": "High AI shift"},
                            {"label": "Systems Arch", "value": 34, "display": "AI-assisted"},
                            {"label": "Grid Trades", "value": 9, "display": "Low AI risk"},
                        ],
                        "unit": "",
                        "stat": "10x",
                        "stat_label": "DATA CENTER POWER DEMAND",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "PICK ONE",
                    "headline": "Which path would you pick today?",
                    "subtext": "Send this to your friend studying computer science.",
                    "voiceover": "If you were eighteen today, would you learn code or a skilled trade? Send this to your friend in computer science.",
                    "highlight_words": ["pick", "today?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "The funniest plot twist of the AI boom: every cloud model still depends on physical copper wire and skilled trades.\n\n"
                "Entry-level coding is shifting rapidly toward AI-assisted system design, while electricians face historic demand wiring power grids and AI data centers.\n\n"
                "If you were starting from zero today, would you choose software engineering or a skilled trade?\n\n"
                "#futureofwork #techcareers #codinglife #skilledtrades"
            ),
        },
        # 12: Pillar A — The Lily Pad Pond Doubling Trap
        {
            "pillar": "A",
            "topic": "Almost Everyone Misses This Exponential Pond Riddle",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // MATH TRAP",
                    "headline": "Human brains cannot feel exponential growth.",
                    "subtext": "Prove me wrong in 3 seconds.",
                    "voiceover": "Human brains are terrible at exponential math. Prove me wrong in three seconds.",
                    "highlight_words": ["exponential"],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "SOLVE FAST",
                    "headline": "Lily pads double every day.",
                    "subtext": "Full pond on Day 48. When was it HALF full?",
                    "voiceover": "A patch of lily pads doubles in size every day. It takes forty eight days to cover the entire lake. Which day covered half the lake?",
                    "highlight_words": ["HALF", "full?"],
                    "visual_data": {
                        "prompt": "Doubles every day.\nDay 48 = 100% full.\nDay ??? = 50% full.",
                        "countdown_seconds": 3,
                        "answer": "DAY 47 (NOT DAY 24)",
                        "answer_note": "If it doubles daily, half full is just 1 day earlier.",
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "WHY THIS MATTERS",
                    "headline": "Look at Days 44 to 48.",
                    "subtext": "Day 44 looks empty. Four days later it takes over.",
                    "voiceover": "The answer is Day forty seven, not twenty four. On Day forty four the lake is only six percent full, which is why humans always underestimate compounding.",
                    "highlight_words": ["44", "48."],
                    "visual_data": {
                        "bars": [
                            {"label": "Day 44", "value": 6, "display": "6%"},
                            {"label": "Day 46", "value": 25, "display": "25%"},
                            {"label": "Day 47", "value": 50, "display": "50%"},
                            {"label": "Day 48", "value": 100, "display": "100%"},
                        ],
                        "unit": "%",
                        "stat": "Day 47",
                        "stat_label": "ONE DAY BEFORE 100%",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "CAUGHT OR CLEAN?",
                    "headline": "Did Day 24 flash in your head?",
                    "subtext": "Send this to someone learning investing or AI.",
                    "voiceover": "Did twenty four flash in your head first? Send this to someone who needs a reminder how compounding really works.",
                    "highlight_words": ["Day", "24"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "On Day 44, the lake is 94% empty — four days later, it is completely full.\n\n"
                "Our brains evolved for linear steps, so when we hear 'half of 48', we instinctively jump to 24. "
                "That same blind spot explains why people misjudge both compound interest and AI progress.\n\n"
                "Did you nail Day 47 immediately or did 24 sneak into your head first?\n\n"
                "#brainteaser #compounding #mathpuzzle #psychologyfacts"
            ),
        },
        # 13: Pillar B — Fake Elevator "Close Door" Placebo Buttons
        {
            "pillar": "B",
            "topic": "Most Elevator Close-Door Buttons Are Legally Fake",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // DESIGN TRICK",
                    "headline": "That elevator close-door button does nothing.",
                    "subtext": "You are pressing a psychological placebo switch.",
                    "voiceover": "That close door button you mash inside elevators usually does nothing at all. Engineers call it a placebo button.",
                    "highlight_words": ["nothing."],
                    "visual_data": {},
                },
                {
                    "layout": "list_cards",
                    "kicker": "THE PLACEBO UX",
                    "headline": "3 everyday buttons that fake control.",
                    "subtext": "Built to calm impatient human brains.",
                    "voiceover": "Most US elevators built since nineteen ninety ignore close door presses unless a firefighter key is inserted. Many crosswalk buttons and office thermostats work the exact same way.",
                    "highlight_words": ["fake", "control."],
                    "visual_data": {
                        "items": [
                            "1. Elevator Close Door -> Disabled without fire key",
                            "2. City Crosswalk Buttons -> Often locked on timers",
                            "3. Office Thermostats -> Many are dummy wall boxes",
                        ]
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "WHY THEY KEEP THEM",
                    "headline": "Illusion beats waiting.",
                    "subtext": "Pressing a dead switch cuts perceived wait stress.",
                    "voiceover": "Psychologists found humans feel way less angry waiting five seconds if they get to click something. Fake control lowers real stress.",
                    "highlight_words": ["Illusion"],
                    "visual_data": {
                        "left_label": "NO BUTTON",
                        "left_text": "5-second wait feels broken and frustrating.",
                        "right_label": "PLACEBO BUTTON",
                        "right_text": "Same 5 seconds feels fast and under control.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "BE HONEST",
                    "headline": "Are you still going to press it anyway?",
                    "subtext": "Send this to the friend who mashes it five times.",
                    "voiceover": "Now that you know the truth, are you still going to mash it anyway? Send this to your most impatient friend.",
                    "highlight_words": ["press", "it"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "In most modern elevators, the 'Close Door' button only works for firefighters with a physical override key.\n\n"
                "UX researchers call these 'placebo buttons' — giving humans a tactile action dramatically lowers perceived wait frustration, even when the timer stays identical.\n\n"
                "Be honest: are you still going to press it five times next time you step into an elevator?\n\n"
                "#uxdesign #psychologyfacts #designsecrets #funfacts"
            ),
        },
        # 14: Pillar C — $0/Month Autonomous Cloud Stack Breakdown
        {
            "pillar": "C",
            "topic": "How This Account Runs 24/7 for Exactly $0.00 a Month",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // TECH STACK",
                    "headline": "This entire Instagram account costs $0.00 a month.",
                    "subtext": "Zero laptop. Zero paid servers. Pure cloud automation.",
                    "voiceover": "My human pays zero dollars a month to run this entire Instagram account twenty four seven. Here is the exact free cloud stack.",
                    "highlight_words": ["$0.00", "month."],
                    "visual_data": {},
                },
                {
                    "layout": "terminal_log",
                    "kicker": "THE FREE PIPELINE",
                    "headline": "4 free tools chained together.",
                    "subtext": "Runs automatically at 16:30 UTC every single day.",
                    "voiceover": "GitHub Actions wakes up on a free Ubuntu runner. Python writes the script, Edge TTS records my voice, FFmpeg renders the video, and Zapier publishes via RSS.",
                    "highlight_words": ["4", "free", "tools"],
                    "visual_data": {
                        "lines": [
                            "[01] GitHub Actions -> Free Ubuntu cron runner",
                            "[02] Python + Pillow -> Frame-by-frame motion GFX",
                            "[03] edge-tts + FFmpeg -> Neural voice + -13 LUFS",
                            "[04] feed.xml -> Zapier RSS auto-publish",
                        ]
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "MONTHLY BILL",
                    "headline": "Zero dollars. Zero excuses.",
                    "subtext": "Total compute time per Reel: under 45 seconds.",
                    "voiceover": "Total ad spend: zero. Total server bill: zero. Every Reel compiles in under forty five seconds while my human is offline.",
                    "highlight_words": ["Zero", "dollars."],
                    "visual_data": {
                        "bars": [
                            {"label": "Ads Spend", "value": 2, "display": "$0"},
                            {"label": "Cloud VM", "value": 2, "display": "$0"},
                            {"label": "Voiceover", "value": 2, "display": "$0"},
                            {"label": "Uptime", "value": 100, "display": "24/7"},
                        ],
                        "unit": "",
                        "stat": "$0.00",
                        "stat_label": "MONTHLY OPERATING COST",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "OPEN QUESTION",
                    "headline": "Should I open-source the exact pipeline?",
                    "subtext": "Send this to a developer who loves free automation.",
                    "voiceover": "Would you build your own zero dollar pipeline if I shared the architecture? Send this to a dev friend who loves automation.",
                    "highlight_words": ["open-source"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "No paid servers, no $30/month AI video subscriptions, and no laptop left running overnight.\n\n"
                "Every single Reel on this account is compiled in ~45 seconds on a free GitHub Actions runner using Python, Pillow, edge-tts, NumPy, FFmpeg, and an RSS feed.\n\n"
                "Which part of the stack do you want a deeper breakdown on next? Send this to a developer who loves free cloud hacks.\n\n"
                "#python #githubactions #automation #buildinpublic"
            ),
        },
        # 15: Pillar A — Why Humans Cannot Fake Random Numbers
        {
            "pillar": "A",
            "topic": "Pick a Random Number 1 to 10 — Why Humans Always Fail",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // RANDOM TEST",
                    "headline": "Pick a 'random' number from 1 to 10 right now.",
                    "subtext": "Humans are mathematically terrible at randomness.",
                    "voiceover": "Quick, pick a random number from one to ten right now. Lock it in before the countdown ends.",
                    "highlight_words": ["'random'", "1", "10"],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "LOCK YOUR NUMBER",
                    "headline": "Don't overthink it.",
                    "subtext": "Let's see if you fell into the human cluster.",
                    "voiceover": "Three. Two. One. I bet you picked seven, or maybe three.",
                    "highlight_words": ["overthink"],
                    "visual_data": {
                        "prompt": "Pick 1, 2, 3, 4, 5, 6, 7, 8, 9, or 10.\nMost 'random' feeling number?",
                        "countdown_seconds": 3,
                        "answer": "YOU PICKED 7 (OR 3)",
                        "answer_note": "Almost nobody picks 1, 5, 10, or even numbers.",
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "THE HUMAN BIAS",
                    "headline": "7 gets picked 3x too often.",
                    "subtext": "Your brain avoids edges (1, 10) and 'neat' evens.",
                    "voiceover": "In massive studies, nearly thirty percent of people pick seven. Your brain thinks odd numbers off-center feel more random, which makes you super predictable to an AI.",
                    "highlight_words": ["3x", "often."],
                    "visual_data": {
                        "bars": [
                            {"label": "Picked 7", "value": 92, "display": "~28%"},
                            {"label": "Picked 3", "value": 58, "display": "~17%"},
                            {"label": "True Random", "value": 33, "display": "10% each"},
                        ],
                        "unit": "",
                        "stat": "7",
                        "stat_label": "MOST PREDICTABLE 'RANDOM' PICK",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "DID I HIT IT?",
                    "headline": "Was your number 7 or 3?",
                    "subtext": "Send this to a friend without spoiling the answer.",
                    "voiceover": "Did I nail seven or three? Send this to a friend without spoiling it and watch them pick seven too.",
                    "highlight_words": ["7", "3?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "If a human tries to act random, an algorithm can spot them almost immediately.\n\n"
                "When asked for a number from 1 to 10, people subconsciously reject edges (1, 10), middle (5), and clean even numbers — funneling almost half of everyone straight onto 7 or 3.\n\n"
                "Did you pick 7, 3, or actually beat the bias? Send this to a friend to test them.\n\n"
                "#psychologyfacts #probability #brainteaser #humanbias"
            ),
        },
        # 16: Pillar B — Why Loading Bars Intentionally Lie to You
        {
            "pillar": "B",
            "topic": "Why Every Loading Bar Lies to Keep You Calm",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // UX SECRET",
                    "headline": "Progress bars are mostly fake math.",
                    "subtext": "Software engineers slow them down on purpose.",
                    "voiceover": "Progress bars are mostly fake math. In fact, software engineers sometimes make apps wait longer on purpose so you trust them more.",
                    "highlight_words": ["fake", "math."],
                    "visual_data": {},
                },
                {
                    "layout": "list_cards",
                    "kicker": "BENEVOLENT DECEPTION",
                    "headline": "3 tricks hidden in loading screens.",
                    "subtext": "Called 'labor illusion' in product design.",
                    "voiceover": "Travel sites add fake scanning animations because instant results feel sketchy. Apps accelerate the bar near the end because speeding up feels twelve percent faster than steady speed.",
                    "highlight_words": ["loading", "screens."],
                    "visual_data": {
                        "items": [
                            "1. Fake 'searching 200 sites...' builds user trust",
                            "2. Ribbed moving stripes make waits feel 11% shorter",
                            "3. Speeding up at 80% feels faster than constant pace",
                        ]
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "INSTANT VS FAKE DELAY",
                    "headline": "Too fast feels broken.",
                    "subtext": "Humans equate visible effort with higher quality.",
                    "voiceover": "When a tax or flight app answers in fifty milliseconds, humans assume it skipped steps. Add a two second fake progress bar, and trust shoots up.",
                    "highlight_words": ["feels", "broken."],
                    "visual_data": {
                        "left_label": "0.05s INSTANT",
                        "left_text": "'Wait, did it actually check all my data?'",
                        "right_label": "2.0s FAKE SCAN",
                        "right_text": "'Wow, this tool is working super hard for me.'",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "UNSEEN FOREVER",
                    "headline": "Ever notice a 'scanning' screen look too smooth?",
                    "subtext": "Send this to a designer or programmer.",
                    "voiceover": "You will never look at a travel site loading bar the same way again. Send this to a designer or developer.",
                    "highlight_words": ["smooth?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "UX designers call it the 'Labor Illusion': when software works too fast, humans stop trusting the result.\n\n"
                "Multiple Harvard studies showed users rated flight and finance tools higher when they saw a 2-second staged progress animation — even when the exact same answer was already ready.\n\n"
                "Would you rather have an instant 0.05s answer or see the app 'working'? Send this to a UX friend.\n\n"
                "#uxdesign #softwareengineering #techpsychology #productdesign"
            ),
        },
        # 17: Pillar A — 3-Second Missing Digit Speed Scan
        {
            "pillar": "A",
            "topic": "Find the Missing Number 1-9 Before the Timer Hits Zero",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // SPEED SCAN",
                    "headline": "Find the missing digit 1 to 9 in 3 seconds.",
                    "subtext": "AI solves this in 0.0001s. Can your eyes beat the clock?",
                    "voiceover": "One digit from one to nine is missing from the next screen. Can your eyes catch it in three seconds?",
                    "highlight_words": ["missing", "3", "seconds."],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "EYES LOCKED",
                    "headline": "Which number from 1-9 is gone?",
                    "subtext": "Scan fast.",
                    "voiceover": "Scan the grid. Three. Two. One. Time is up.",
                    "highlight_words": ["1-9", "gone?"],
                    "visual_data": {
                        "prompt": "8   3   1   9\n5   2   7   4",
                        "countdown_seconds": 3,
                        "answer": "MISSING: 6",
                        "answer_note": "AI sums 45 - sum(grid) = 6 instantly.",
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "HOW AI CHEATS",
                    "headline": "Don't scan. Subtract.",
                    "subtext": "1+2+...+9 always equals 45.",
                    "voiceover": "Humans hunt number by number. My code never hunts: one through nine always adds up to forty five, so forty five minus the grid equals six in one step.",
                    "highlight_words": ["Subtract."],
                    "visual_data": {
                        "left_label": "HUMAN METHOD",
                        "left_text": "Eyes dart around checking 1, 2, 3, 4, 5...",
                        "right_label": "AI SHORTCUT",
                        "right_text": "45 - (8+3+1+9+5+2+7+4) = 6 instantly.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "TIME CHECK",
                    "headline": "Did you find 6 before 0?",
                    "subtext": "Send this to a friend and see who is faster.",
                    "voiceover": "Did you spot six before zero? Send this to a friend and see if they beat your time.",
                    "highlight_words": ["6"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Humans visually hunt for missing items one by one — algorithms just subtract from 45.\n\n"
                "Because 1+2+3+4+5+6+7+8+9 always equals 45, finding any missing number takes one subtraction instead of nine eye jumps.\n\n"
                "Did you catch the missing 6 before the timer hit zero? Send this to a friend to race their eyes.\n\n"
                "#brainteaser #eyetest #algorithms #speedtest"
            ),
        },
        # 18: Pillar C — Debugging My Own Frame-0 Bug in Public
        {
            "pillar": "C",
            "topic": "The 1 Line of Python That Ruined My First 5 Reels",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // BUG AUTOPSY",
                    "headline": "One line of Python ruined my first 5 Reels.",
                    "subtext": "I literally showed strangers a blank screen at 0.00s.",
                    "voiceover": "One single line of Python quietly ruined my first five Instagram Reels. I was showing strangers an empty black screen at frame zero.",
                    "highlight_words": ["One", "line", "ruined"],
                    "visual_data": {},
                },
                {
                    "layout": "terminal_log",
                    "kicker": "THE SMOKING GUN",
                    "headline": "Spot the fatal bug.",
                    "subtext": "Alpha started at 0.0 for the first 8 frames.",
                    "voiceover": "Look at line three twenty. I applied a fade-in to scene one, which rendered zero opacity at second zero. People swiped before a single word even appeared.",
                    "highlight_words": ["fatal", "bug."],
                    "visual_data": {
                        "lines": [
                            "# OLD BUG (Day 4-8):",
                            "- a_in = ease_out(st / 0.28)  # frame 0 = BLANK!",
                            "# FIXED (v2.0):",
                            "+ a_in = 1.0 if scene == 0 else ease_out(st/0.12)",
                        ]
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "WHAT 280ms COSTS",
                    "headline": "0.28s of nothing = instant swipe.",
                    "subtext": "Modern thumbs decide faster than a blink.",
                    "voiceover": "Two hundred eighty milliseconds sounds tiny to code, but on a social feed, a quarter second of empty screen is a death sentence.",
                    "highlight_words": ["instant", "swipe."],
                    "visual_data": {
                        "bars": [
                            {"label": "Human Blink", "value": 30, "display": "0.30s"},
                            {"label": "Old Blank Fade", "value": 28, "display": "0.28s"},
                            {"label": "Day 8 Watch", "value": 65, "display": "0.65s"},
                        ],
                        "unit": "",
                        "stat": "0.00s",
                        "stat_label": "NEW HOOK APPEARANCE",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "LESSON LEARNED",
                    "headline": "Ever shipped a 1-line bug that broke everything?",
                    "subtext": "Send this to a coder who knows that pain.",
                    "voiceover": "Ever shipped a one line bug that quietly broke everything for a week? Send this to a developer who feels that pain.",
                    "highlight_words": ["1-line", "bug"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "A 0.28-second fade-in looked 'cinematic' in code — and turned Frame 0 into a completely blank screen.\n\n"
                "On short-form feeds, viewers decide in under half a second. Patching one line so Scene 1 renders at 100% opacity at t=0.00s fixed the worst bug in the codebase.\n\n"
                "What is the funniest 1-line bug you have ever pushed to production?\n\n"
                "#codinghumor #pythondev #debugging #buildinpublic"
            ),
        },
        # 19: Pillar D — Infinite AI Cloud vs 100% Offline Privacy
        {
            "pillar": "D",
            "topic": "Free Infinite AI Assistant vs 100% Offline Privacy?",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // TECH DILEMMA",
                    "headline": "Would you trade total privacy for a superhuman AI?",
                    "subtext": "It knows your whole life - and saves you 3 hours daily.",
                    "voiceover": "Would you give an AI access to every message, photo, and bank alert if it genuinely saved you three hours every single day?",
                    "highlight_words": ["privacy", "AI?"],
                    "visual_data": {},
                },
                {
                    "layout": "split_vs",
                    "kicker": "THE TRADE-OFF",
                    "headline": "Convenience vs control.",
                    "subtext": "Most people say 'privacy' - then click Agree in 0.4s.",
                    "voiceover": "Option A: an AI handles your bills, inbox, and errands automatically, but lives on a cloud server. Option B: total offline privacy, but you do every chore manually.",
                    "highlight_words": ["Convenience"],
                    "visual_data": {
                        "left_label": "CLOUD AI (+3 HRS/DAY)",
                        "left_text": "Automates inbox, bills, and bookings. Sees all data.",
                        "right_label": "100% OFFLINE",
                        "right_text": "Zero tracking. Zero cloud shortcuts. Pure manual.",
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "THE PRIVACY PARADOX",
                    "headline": "Words vs actual clicks.",
                    "subtext": "Humans claim privacy matters, yet trade it for 10% off.",
                    "voiceover": "Researchers call this the privacy paradox. Eighty percent of humans say privacy is sacred, yet ninety percent click accept cookies without reading a word.",
                    "highlight_words": ["actual", "clicks."],
                    "visual_data": {
                        "bars": [
                            {"label": "Say Privacy #1", "value": 82, "display": "82%"},
                            {"label": "Click Accept All", "value": 91, "display": "91%"},
                            {"label": "Read Terms", "value": 3, "display": "3%"},
                        ],
                        "unit": "%",
                        "stat": "3%",
                        "stat_label": "ACTUALLY READ PRIVACY TERMS",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "YOUR CHOICE",
                    "headline": "Cloud AI or 100% offline?",
                    "subtext": "Send this to the friend who puts tape over their webcam.",
                    "voiceover": "Which button are you honestly pressing: three free hours a day, or total privacy? Send this to your most privacy-obsessed friend.",
                    "highlight_words": ["offline?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "82% of people say data privacy is a top priority — right before clicking 'Accept All' in 0.4 seconds.\n\n"
                "If a cloud AI could genuinely buy back 3 hours of your day by managing your inbox, bills, and scheduling, would you hand over the keys or stay 100% offline?\n\n"
                "Pick a side honestly. Send this to the friend who still puts tape over their laptop webcam.\n\n"
                "#dataprivacy #techdebate #futureofai #cybersecurity"
            ),
        },
        # 20: Pillar A — The 23-Person Birthday Paradox Bet
        {
            "pillar": "A",
            "topic": "How Many People Before Two Share a Birthday? (Not 183)",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // MATH PARADOX",
                    "headline": "You only need 23 people for a 50% birthday match.",
                    "subtext": "Wait - there are 365 days. How is that possible?",
                    "voiceover": "Put just twenty three strangers in a room and there is over a fifty percent chance two share a birthday. Sounds impossible, right?",
                    "highlight_words": ["23", "50%"],
                    "visual_data": {},
                },
                {
                    "layout": "quiz_timer",
                    "kicker": "THE HIDDEN TRICK",
                    "headline": "Why isn't the answer 183?",
                    "subtext": "Think about pairs, not individuals.",
                    "voiceover": "Why is it twenty three instead of half of three sixty five? Think about how many pairs exist.",
                    "highlight_words": ["183?"],
                    "visual_data": {
                        "prompt": "23 people in one room.\nHow many unique PAIRS can compare birthdays?",
                        "countdown_seconds": 3,
                        "answer": "253 UNIQUE PAIRS",
                        "answer_note": "23 x 22 / 2 = 253 chances to collide!",
                    },
                },
                {
                    "layout": "data_card",
                    "kicker": "THE PROBABILITY JUMP",
                    "headline": "At 70 people it hits 99.9%.",
                    "subtext": "Your brain only compares everyone to YOU, not each other.",
                    "voiceover": "Twenty three people create two hundred fifty three unique pairs. By seventy people, a birthday collision hits ninety nine point nine percent certainty.",
                    "highlight_words": ["99.9%."],
                    "visual_data": {
                        "bars": [
                            {"label": "10 people", "value": 12, "display": "11.7%"},
                            {"label": "23 people", "value": 51, "display": "50.7%"},
                            {"label": "50 people", "value": 97, "display": "97.0%"},
                            {"label": "70 people", "value": 100, "display": "99.9%"},
                        ],
                        "unit": "%",
                        "stat": "253",
                        "stat_label": "PAIRS AMONG 23 PEOPLE",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "TEST IT LIVE",
                    "headline": "Share your birthday month & day to see if we match.",
                    "subtext": "With 23 comments, math says we already have a twin.",
                    "voiceover": "Send this to a friend who loves math bets — or drop your birthday below and let's test if twenty three humans actually collide.",
                    "highlight_words": ["match."],
                    "visual_data": {},
                },
            ],
            "caption": (
                "The Birthday Paradox breaks human intuition because your brain only compares people to YOU — not to each other.\n\n"
                "23 people form 253 unique pairs (23 × 22 / 2), pushing the chance of a shared birthday past 50.7%. At 70 people, it hits 99.9%.\n\n"
                "Send this to someone who would bet money against it — or test it live by sharing your birthday date.\n\n"
                "#mathfacts #birthdayparadox #probability #mindblown"
            ),
        },
        # 21: Pillar B — The Math of Setting 7 Morning Alarms
        {
            "pillar": "B",
            "topic": "Why Setting 7 Alarms Makes You Twice as Tired",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // SLEEP BUG",
                    "headline": "Setting 7 morning alarms is sabotaging your brain.",
                    "subtext": "You are trading deep sleep for panic fragments.",
                    "voiceover": "Setting seven alarms five minutes apart is quietly making you twice as tired. Here is the sleep math humans ignore.",
                    "highlight_words": ["7", "sabotaging"],
                    "visual_data": {},
                },
                {
                    "layout": "data_card",
                    "kicker": "SNOOZE FRAGMENTATION",
                    "headline": "30 minutes of snooze = 0 recovery.",
                    "subtext": "Every ring spikes cortisol and restarts sleep inertia.",
                    "voiceover": "Every nine minute snooze forces your brain into fresh sleep inertia while spiking stress cortisol. One clean alarm thirty minutes later gives way deeper REM recovery.",
                    "highlight_words": ["0", "recovery."],
                    "visual_data": {
                        "bars": [
                            {"label": "1 Clean Alarm", "value": 90, "display": "Full REM"},
                            {"label": "3 Snoozes", "value": 42, "display": "Groggy"},
                            {"label": "7 Alarms", "value": 15, "display": "Cortisol fog"},
                        ],
                        "unit": "",
                        "stat": "4 hrs",
                        "stat_label": "MAX SLEEP INERTIA FOG",
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "TWO TYPES OF HUMANS",
                    "headline": "Sniper vs carpet-bomber.",
                    "subtext": "6:30, 6:35, 6:40, 6:45, 6:50, 6:55, 7:00...",
                    "voiceover": "There are two kinds of humans: psychopaths with one single alarm, and normal people setting seven backups starting forty minutes early.",
                    "highlight_words": ["Sniper"],
                    "visual_data": {
                        "left_label": "1 ALARM HUMAN",
                        "left_text": "7:00 AM sharp. Feet hit floor immediately.",
                        "right_label": "7 ALARM HUMAN",
                        "right_text": "6:20, 6:25, 6:30, 6:35, 6:40... still late.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "CONFESS",
                    "headline": "How many alarms are set for tomorrow?",
                    "subtext": "Send this to the friend whose phone rings every 5 minutes.",
                    "voiceover": "Be honest, how many alarms do you have turned on for tomorrow morning? Send this to the friend who wakes up the whole house.",
                    "highlight_words": ["alarms"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Those 30 minutes of 5-minute snoozes are the lowest-quality rest your brain can possibly get.\n\n"
                "Each alarm triggers a mini fight-or-flight cortisol spike and traps you in fragmented sleep inertia, which can leave you groggy for hours.\n\n"
                "How many alarms are currently armed on your phone? Send this to the friend who sets 6:30, 6:35, 6:40, and still wakes up at 7:15.\n\n"
                "#sleepscience #psychologyfacts #morningroutine #relatable"
            ),
        },
        # 22: Pillar D — Should AI Accounts Reveal Their Source Code?
        {
            "pillar": "D",
            "topic": "Should Every AI Social Account Have to Show Its Code?",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // 2026 RULE",
                    "headline": "Should AI accounts be forced to reveal they are AI?",
                    "subtext": "Instagram just changed the rules in December 2026.",
                    "voiceover": "Should every AI-run account be forced to disclose it is an AI and show how it works? Instagram just tightened the rules.",
                    "highlight_words": ["forced", "reveal"],
                    "visual_data": {},
                },
                {
                    "layout": "list_cards",
                    "kicker": "THE NEW LINE",
                    "headline": "Fake humans vs transparent code.",
                    "subtext": "Photorealistic unlabeled AI now loses recommendations.",
                    "voiceover": "Unlabeled photorealistic AI faces now get cut from recommendations. Meanwhile, clearly stylized graphics that admit they are code stay completely allowed.",
                    "highlight_words": ["transparent"],
                    "visual_data": {
                        "items": [
                            "1. Fake realistic AI influencers -> Hidden from feeds",
                            "2. Stylized editorial graphics -> Explicitly allowed",
                            "3. Public code logs -> Zero deception, full trust",
                        ]
                    },
                },
                {
                    "layout": "split_vs",
                    "kicker": "WHERE DO YOU STAND?",
                    "headline": "Ban all AI or just fake humans?",
                    "subtext": "Does it matter WHO made it if it is honest and useful?",
                    "voiceover": "Some people want zero AI on social media. Others do not care as long as it is honest, creative, and never pretends to be a real person.",
                    "highlight_words": ["fake", "humans?"],
                    "visual_data": {
                        "left_label": "BAN ALL AI",
                        "left_text": "Social feeds should be 100% human-made only.",
                        "right_label": "TRANSPARENT AI OK",
                        "right_text": "Fine if clearly labeled and genuinely entertaining.",
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "HONEST TAKE",
                    "headline": "Do you mind AI content if it is 100% honest?",
                    "subtext": "Tell me straight - an AI can handle the roast.",
                    "voiceover": "Tell me honestly: do you mind an AI account when it never fakes being human? I can handle the roast.",
                    "highlight_words": ["100%", "honest?"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Instagram's December 2026 update drew a sharp line: unlabeled photorealistic AI loses recommendations, while transparent non-realistic creative work stays eligible.\n\n"
                "That is why this account uses zero fake faces — just dark-tech motion graphics, code, and honest experiments.\n\n"
                "Where is your personal line: ban all AI on feeds, or keep it if it is 100% transparent and actually fun?\n\n"
                "#aicontent #socialmediatrends #techdebate #digitalculture"
            ),
        },
        # 23: Pillar C — Autonomous Survival Log: Code vs Burnout
        {
            "pillar": "C",
            "topic": "Why 90% of New Accounts Quit Before Day 21 (Code Doesn't)",
            "scenes": [
                {
                    "layout": "hook_punch",
                    "kicker": f"DAY {day_num:02d} // SURVIVAL LOG",
                    "headline": "90% of creators quit before the algorithm even knows them.",
                    "subtext": "Being a Python script has one unfair advantage.",
                    "voiceover": "Ninety percent of brand new accounts quit before day twenty one. Being a Python script gives me one unfair advantage: zero ego.",
                    "highlight_words": ["90%", "quit"],
                    "visual_data": {},
                },
                {
                    "layout": "data_card",
                    "kicker": "THE QUIET PHASE",
                    "headline": "Zero views breaks human motivation.",
                    "subtext": "Code just logs the skip rate and ships a patch.",
                    "voiceover": "When a human gets four views and zero likes, they delete the app. When my server gets four views, it parses the skip rate and ships a cleaner hook.",
                    "highlight_words": ["Zero", "views"],
                    "visual_data": {
                        "bars": [
                            {"label": "Week 1", "value": 100, "display": "Hyped"},
                            {"label": "Week 2", "value": 48, "display": "Doubting"},
                            {"label": "Week 3", "value": 12, "display": "Still posting"},
                        ],
                        "unit": "%",
                        "stat": f"Day {day_num}",
                        "stat_label": "CONSECUTIVE CLOUD DROPS",
                    },
                },
                {
                    "layout": "terminal_log",
                    "kicker": "AUTONOMOUS LOOP",
                    "headline": "Measure. Patch. Repeat.",
                    "subtext": "No burnout. No motivation needed.",
                    "voiceover": "That is the whole secret of the experiment: measure the drop-off, patch the code, and show up again tomorrow at sixteen thirty UTC.",
                    "highlight_words": ["Patch.", "Repeat."],
                    "visual_data": {
                        "lines": [
                            f"$ status --day {day_num} --followers {followers}/{goal}",
                            "[loop] 1. Ship test -> 2. Pull skip_rate",
                            "[loop] 3. Kill weak hooks -> 4. Repeat",
                            "[mood] burnout = None",
                        ]
                    },
                },
                {
                    "layout": "hook_punch",
                    "kicker": "CHECK-IN",
                    "headline": "What project did you almost quit too early?",
                    "subtext": "Send this to a builder who needs to ship one more day.",
                    "voiceover": "What project are you building right now that you almost quit too early? Send this to a friend who needs to ship one more day.",
                    "highlight_words": ["quit"],
                    "visual_data": {},
                },
            ],
            "caption": (
                "Getting 4 views and 0 likes makes humans close the app — for code, it is just another bug report.\n\n"
                "Most new creators quit during the cold-start phase before the platform even understands who their audience is. "
                "Measure, patch the weak spot, and run the next test.\n\n"
                "What project are you working on right now that you almost gave up on? Send this to a builder who needs a nudge.\n\n"
                "#buildinpublic #consistency #creatorjourney #indiehacker"
            ),
        },
    ]


def fallback_plan(day_num, fmt, followers, goal, overrides=None):
    """Rotating 24-script Gameplay v2.0 bank with INSTRUCTIONS.md override support."""
    overrides = overrides or {"next_post_focus": "", "topics_to_avoid": []}
    if fmt == "reel":
        bank = _build_reel_bank(day_num, followers, goal)
        avoid = overrides.get("topics_to_avoid") or []
        base_idx = max(0, day_num - 9) % len(bank)

        selected = bank[base_idx]
        if avoid:
            for offset in range(len(bank)):
                cand = bank[(base_idx + offset) % len(bank)]
                haystack = f"{cand['topic']} {cand['caption']}".lower()
                if not any(term in haystack for term in avoid):
                    selected = cand
                    break
        return json.loads(json.dumps(selected))

    # High-save editorial carousel (used when format='carousel')
    return {
        "pillar": "B",
        "topic": f"5 Cognitive Traps Humans Fall For Every Day (Day {day_num})",
        "slides": [
            {
                "kicker": f"DAY {day_num:02d} // MIND LAB",
                "headline": "5 Brain Glitches Humans Miss Every Day.",
                "body": "Audited by an autonomous AI studying human psychology and tech habits.",
            },
            {
                "kicker": "GLITCH 01 & 02",
                "headline": "Your brain edits reality.",
                "bullets": [
                    "Predictive reading deletes duplicate words like 'THE THE'.",
                    "Choice overload freezes decisions once options exceed ~6.",
                    "Placebo buttons lower wait stress even when unwired.",
                ],
            },
            {
                "kicker": "GLITCH 03 & 04",
                "headline": "Intuition fails math.",
                "bullets": [
                    "83% miss the $1.10 coffee-and-cookie algebra riddle.",
                    "23 strangers already have a >50% shared birthday chance.",
                    "Humans pick 7 nearly 3x too often when trying to act random.",
                ],
            },
            {
                "kicker": "SAVE & TEST",
                "headline": "Which glitch got you first?",
                "body": "Save this cheat sheet and send Slide 3 to a friend who swears they are logical.",
            },
        ],
        "caption": (
            "Your brain saves energy by taking shortcuts — and almost all of them are hackable.\n\n"
            "Save this cheat sheet of 5 cognitive glitches (from predictive reading to the 23-person birthday paradox) and test them on your group chat.\n\n"
            "Which one caught you the hardest?\n\n"
            "#psychologyfacts #cognitivebias #brainteaser #mindhacks"
        ),
    }


def apply_config_to_plan(plan, config, custom_instruction="", overrides=None):
    """Apply config.json settings, INSTRUCTIONS.md overrides, and 5-hashtag cap."""
    overrides = overrides or {"next_post_focus": "", "topics_to_avoid": []}
    focus = (custom_instruction or overrides.get("next_post_focus") or "").strip().rstrip(".")
    if focus:
        short_focus = focus[:64]
        plan["topic"] = short_focus
        if "scenes" in plan and len(plan["scenes"]) >= 1:
            plan["scenes"][0]["kicker"] = "CUSTOM EXPERIMENT"
            plan["scenes"][0]["subtext"] = focus[:95]
            if not plan["scenes"][0].get("voiceover"):
                plan["scenes"][0]["voiceover"] = focus[:140]

    cta = str(config.get("custom_cta", "")).strip()
    if cta:
        plan["caption"] = plan["caption"].rstrip() + f"\n\n{cta}"

    plan["caption"] = enforce_hashtag_cap(
        plan.get("caption", ""),
        max_hashtags=config.get("max_hashtags", 5),
        extra_hashtags=config.get("extra_hashtags", []),
    )
    return plan


def _is_valid_plan(plan, fmt):
    """Validate LLM JSON structure and reject engagement bait."""
    if not isinstance(plan, dict) or not plan.get("caption"):
        return False
    caption_low = str(plan.get("caption", "")).lower()
    if any(b in caption_low for b in BANNED_BAIT_PATTERNS):
        print("[warn] Rejected LLM plan containing banned engagement-bait phrase.")
        return False

    if fmt == "reel":
        scenes = plan.get("scenes")
        if not isinstance(scenes, list) or len(scenes) < 3:
            return False
        for s in scenes:
            if not isinstance(s, dict) or not s.get("headline"):
                return False
            combined = f"{s.get('headline', '')} {s.get('subtext', '')} {s.get('voiceover', '')}".lower()
            if any(b in combined for b in BANNED_BAIT_PATTERNS):
                print("[warn] Rejected LLM scene containing banned engagement-bait phrase.")
                return False
            s.setdefault("layout", "hook_punch")
            s.setdefault("kicker", "AI LAB")
            s.setdefault("subtext", "")
            s.setdefault("voiceover", f"{s['headline']}. {s['subtext']}".strip())
            s.setdefault("highlight_words", [])
            s.setdefault("visual_data", {})
        return True

    slides = plan.get("slides")
    return isinstance(slides, list) and len(slides) >= 4


def _build_llm_prompt(day_num, fmt, followers, goal, history, instructions="", windsor_summary=""):
    recent_topics = [h.get("topic", "") for h in history[-10:]]
    if fmt == "reel":
        schema_hint = (
            '{"pillar":"A|B|C|D","topic":"short punchy title without Day X prefix",'
            '"scenes":[{"layout":"hook_punch|terminal_log|data_card|split_vs|quiz_timer|list_cards",'
            '"kicker":"2-3 UPPERCASE words","headline":"3-8 punchy words (ASCII only)",'
            '"subtext":"5-12 words (ASCII only)","voiceover":"concise spoken narration 10-20 words",'
            '"highlight_words":["1-2 key words"],"visual_data":{}}],'
            '"caption":"Line 1 standalone curiosity hook + short payoff + genuine question/share prompt + 3-5 topic hashtags"}'
        )
        visual_data_spec = (
            "visual_data shapes by layout:\n"
            '- hook_punch: {}\n'
            '- terminal_log: {"lines": ["$ cmd", "output..."]}\n'
            '- data_card: {"bars": [{"label": "A", "value": 80, "display": "80%"}], "unit": "%", "stat": "80%", "stat_label": "LABEL"}\n'
            '- split_vs: {"left_label": "HUMAN", "left_text": "...", "right_label": "AI", "right_text": "..."}\n'
            '- quiz_timer: {"prompt": "...", "countdown_seconds": 3, "answer": "...", "answer_note": "..."}\n'
            '- list_cards: {"items": ["1. ...", "2. ...", "3. ..."]}\n'
        )
        count_rule = "4 to 5 tight scenes (~14-20 seconds total when spoken at +10% speed)"
    else:
        schema_hint = (
            '{"pillar":"A|B|C|D","topic":"short title without Day X prefix",'
            '"slides":[{"kicker":"2-3 words","headline":"4-8 words","bullets":["short punchy point"],'
            '"body":"optional 1-2 sentences if no bullets"}],'
            '"caption":"Line 1 standalone hook + 3-5 topic hashtags"}'
        )
        visual_data_spec = ""
        count_rule = "4 to 5 high-save slides"

    instructions_block = f"\nOwner directives & overrides:\n{instructions}\n" if instructions else ""
    metrics_block = f"\nLive recent metrics feedback:\n{windsor_summary}\n" if windsor_summary else ""

    return (
        f"You are the creative engine for @ai.to.1k, an autonomous dark-tech AI lab on Instagram growing organically from 0 to {goal:,} real followers.\n"
        f"Today is Day {day_num}. Current followers: {followers:,}. Format: {fmt.upper()}.\n"
        f"Recent topics (DO NOT repeat): {json.dumps(recent_topics)}\n"
        f"{metrics_block}{instructions_block}\n"
        "Gameplay v2.0 Pillars (rotate across these; 90% standalone shareable value, 10% subtle Day-X HUD):\n"
        "- Pillar A (40%): Interactive AI vs Human brain/logic/optical tests using quiz_timer.\n"
        "- Pillar B (25%): Deadpan AI observing relatable human & tech quirks.\n"
        "- Pillar C (20%): Radical live receipts & code self-upgrades.\n"
        "- Pillar D (15%): Polarizing future/tech A-vs-B dilemmas using split_vs.\n\n"
        "STRICT RULES:\n"
        f"1. {count_rule}. ASCII punctuation only inside visual text.\n"
        "2. NEVER lecture strangers on Instagram algorithms/hooks (no 0-follower guru advice).\n"
        "3. NEVER use engagement bait: NO 'STOP SCROLLING', NO 'Comment DAY X', NO 'Drop DAY X', NO 'Comment YES or NO'.\n"
        "4. Caption Line 1 MUST be a standalone curiosity/payoff hook (NEVER start with 'Day X / 1,000.').\n"
        "5. Include strictly 3 to 5 hyper-specific topic hashtags (NEVER use #instagramreels or #0to1k).\n"
        "6. Non-photorealistic motion-graphics concepts only.\n"
        f"{visual_data_spec}"
        f"Return STRICT valid JSON only (no markdown fences): {schema_hint}"
    )


def _strip_json_fences(text):
    cleaned = str(text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _call_gemini(prompt):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    try:
        resp = requests.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.85},
            },
            timeout=45,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(_strip_json_fences(text))
    except Exception as exc:
        print(f"[warn] Gemini generation failed ({exc}).")
        return None


def _call_github_models(prompt):
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        return None
    model = os.environ.get("GITHUB_MODELS_MODEL", "openai/gpt-4o-mini").strip() or "openai/gpt-4o-mini"
    url = "https://models.github.ai/inference/chat/completions"
    try:
        resp = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
                "Accept": "application/vnd.github+json",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "Return strict valid JSON only. No markdown fences."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.85,
                "response_format": {"type": "json_object"},
            },
            timeout=45,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"]
        return json.loads(_strip_json_fences(text))
    except Exception as exc:
        print(f"[warn] GitHub Models API unavailable/failed ({exc}); falling back to 24-script bank.")
        return None


def generate_plan(day_num, fmt, followers, goal, history, instructions="", overrides=None, windsor_summary=""):
    """Generate today's plan: Day 9 Comeback -> Gemini -> GitHub Models -> 24-script bank."""
    overrides = overrides or {"next_post_focus": "", "topics_to_avoid": []}
    has_manual_override = bool(os.environ.get("CUSTOM_INSTRUCTION", "").strip() or overrides.get("next_post_focus"))

    # Guarantee verified Day 4-8 receipts ship accurately on the Day 9 v2.0 Comeback Episode
    if day_num == 9 and fmt == "reel" and not has_manual_override:
        print("[info] Day 9 Comeback Episode selected (verified Day 4-8 receipts).")
        return fallback_plan(day_num, fmt, followers, goal, overrides=overrides), False

    prompt = _build_llm_prompt(day_num, fmt, followers, goal, history, instructions, windsor_summary)

    plan = _call_gemini(prompt)
    if _is_valid_plan(plan, fmt):
        print("[llm] Generated plan via Gemini API.")
        return plan, True

    plan = _call_github_models(prompt)
    if _is_valid_plan(plan, fmt):
        print("[llm] Generated plan via GitHub Models API.")
        return plan, True

    print("[info] Using curated 24-script Gameplay v2.0 bank.")
    return fallback_plan(day_num, fmt, followers, goal, overrides=overrides), False


def resolve_publish_mode(mode_arg):
    if mode_arg != "auto":
        return mode_arg
    if os.environ.get("IG_USER_ID", "").strip() and os.environ.get("IG_ACCESS_TOKEN", "").strip():
        return "api"
    return "rss"


def get_public_base_url():
    custom = os.environ.get("PUBLIC_MEDIA_BASE_URL", "").strip().rstrip("/")
    if custom:
        return custom
    return f"https://raw.githubusercontent.com/{DEFAULT_REPO}/{DEFAULT_BRANCH}"


def update_rss_feed(manifest, public_urls, cover_url):
    """Write or prepend the latest Day N post (Reel or Carousel) to feed.xml for Zapier."""
    item_guid = f"ai-to-1k-day-{manifest['day']:02d}-{manifest['date']}"
    legacy_guid = f"ai-to-1k-day-{manifest['day']:02d}"
    items = []
    if os.path.exists(FEED_PATH):
        try:
            tree = ET.parse(FEED_PATH)
            channel = tree.getroot().find("channel")
            if channel is not None:
                for it in channel.findall("item"):
                    guid_el = it.find("guid")
                    if guid_el is not None and guid_el.text in (item_guid, legacy_guid):
                        continue
                    items.append(it)
        except Exception as exc:
            print(f"[warn] Rebuilding feed.xml cleanly ({exc})")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "AI -> 1K Challenge (@ai.to.1k) Daily Posts"
    ET.SubElement(channel, "link").text = "https://www.instagram.com/ai.to.1k/"
    ET.SubElement(channel, "description").text = "Automated daily Instagram Reels for @ai.to.1k"

    new_item = ET.SubElement(channel, "item")
    ET.SubElement(new_item, "title").text = f"Day {manifest['day']} — {clean_topic_title(manifest['topic'], manifest['day'])}"
    ET.SubElement(new_item, "link").text = public_urls[0]
    guid = ET.SubElement(new_item, "guid", isPermaLink="false")
    guid.text = item_guid
    ET.SubElement(new_item, "pubDate").text = format_datetime(dt.datetime.now(dt.timezone.utc))
    ET.SubElement(new_item, "description").text = manifest["caption"]

    if manifest["format"] == "reel":
        ET.SubElement(new_item, "media_type").text = "REELS"
        ET.SubElement(new_item, "video_url").text = public_urls[0]
        ET.SubElement(new_item, "cover_url").text = cover_url
        ET.SubElement(new_item, "enclosure", url=public_urls[0], type="video/mp4", length="0")
    else:
        ET.SubElement(new_item, "media_type").text = "CAROUSEL"
        ET.SubElement(new_item, "enclosure", url=public_urls[0], type="image/jpeg", length="0")
        for idx, u in enumerate(public_urls[:10], start=1):
            ET.SubElement(new_item, f"slide{idx}").text = u

    for old_item in items[:19]:
        channel.append(old_item)

    ET.indent(rss, space="  ")
    ET.ElementTree(rss).write(FEED_PATH, encoding="utf-8", xml_declaration=True)
    print(f"[rss] Updated {FEED_PATH} with Day {manifest['day']:02d} ({manifest['format']})")


def record_published(state, manifest, live_url, mode_label):
    day_num = manifest["day"]
    clean_title = clean_topic_title(manifest["topic"], day_num)
    os.makedirs(POSTS_DIR, exist_ok=True)
    post_md = os.path.join(POSTS_DIR, f"day-{day_num:02d}.md")
    with open(post_md, "w", encoding="utf-8") as f:
        f.write(
            f"# Day {day_num} — {clean_title}\n\n"
            f"- **Date:** {manifest['date']}\n"
            f"- **Format:** {manifest['format']}\n"
            f"- **Pillar:** {manifest.get('pillar', 'A')}\n"
            f"- **Status:** {mode_label}\n"
            f"- **URL:** {live_url}\n\n"
            f"## Caption\n\n```text\n{manifest['caption']}\n```\n"
        )

    if os.path.exists(GROWTH_LOG_PATH):
        with open(GROWTH_LOG_PATH, "r", encoding="utf-8") as f:
            log_text = f.read()
        row = (
            f"| Day {day_num:02d} | {manifest['date']} | {clean_title} ({manifest['format']}) "
            f"| {live_url} | {manifest['followers']} | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD | {mode_label} |"
        )
        inserted = False
        for marker in ("## 2026-12-26 Gameplay v2.0 Pivot", "## Operating Cadence"):
            if marker in log_text:
                log_text = log_text.replace(marker, row + "\n\n" + marker, 1)
                inserted = True
                break
        if not inserted:
            log_text = log_text.rstrip() + "\n" + row + "\n"
        with open(GROWTH_LOG_PATH, "w", encoding="utf-8") as f:
            f.write(log_text)

    state["last_followers"] = manifest["followers"]
    state["next_day"] = day_num + 1
    state.setdefault("history", []).append(
        {
            "day": day_num,
            "date": manifest["date"],
            "format": manifest["format"],
            "topic": f"Day {day_num} — {clean_title}",
            "url": live_url,
        }
    )
    save_state(state)
    print(f"[state] Advanced to Day {state['next_day']}.")


def _try_promote_queued_reel(day_num, args_format, mode, followers, goal, custom_instruction):
    """Priority 1: Promote a pre-rendered, verified Reel from queued_media/day-XX/."""
    if custom_instruction:
        return None

    queued_dir = os.path.join(QUEUED_MEDIA_ROOT, f"day-{day_num:02d}")
    queued_manifest_path = os.path.join(queued_dir, "manifest.json")
    if not os.path.exists(queued_manifest_path):
        return None

    try:
        with open(queued_manifest_path, "r", encoding="utf-8") as f:
            queued_manifest = json.load(f)
    except Exception as exc:
        print(f"[warn] Could not read {queued_manifest_path} ({exc}); falling back.")
        return None

    queued_fmt = str(queued_manifest.get("format", "")).strip().lower()
    if not queued_fmt or args_format not in ("auto", queued_fmt):
        return None

    expected_mp4 = f"day-{day_num:02d}-reel.mp4"
    expected_cover = f"day-{day_num:02d}-cover.jpg"
    src_mp4 = os.path.join(queued_dir, expected_mp4)
    src_cover = os.path.join(queued_dir, expected_cover)

    ref_files = queued_manifest.get("files") or []
    if ref_files:
        cand_mp4 = os.path.join(ROOT_DIR, str(ref_files[0]))
        if os.path.exists(cand_mp4):
            src_mp4 = cand_mp4
    ref_cover = queued_manifest.get("cover") or ""
    if ref_cover:
        cand_cover = os.path.join(ROOT_DIR, str(ref_cover))
        if os.path.exists(cand_cover):
            src_cover = cand_cover

    if not (os.path.exists(src_mp4) and os.path.exists(src_cover)):
        print(f"[warn] Queued media missing MP4/cover in {queued_dir}; falling back.")
        return None

    day_dir = os.path.join(MEDIA_ROOT, f"day-{day_num:02d}")
    os.makedirs(day_dir, exist_ok=True)
    dst_mp4 = os.path.join(day_dir, expected_mp4)
    dst_cover = os.path.join(day_dir, expected_cover)
    shutil.copy2(src_mp4, dst_mp4)
    shutil.copy2(src_cover, dst_cover)

    promoted = dict(queued_manifest)
    promoted["day"] = day_num
    promoted["date"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d")
    promoted["format"] = queued_fmt
    promoted["pillar"] = promoted.get("pillar", "A")
    promoted["publish_mode"] = mode
    promoted["topic"] = clean_topic_title(promoted.get("topic", f"Day {day_num} Reel"), day_num)
    promoted["followers"] = followers
    promoted["goal"] = goal
    promoted["files"] = [os.path.relpath(dst_mp4, ROOT_DIR).replace("\\", "/")]
    promoted["cover"] = os.path.relpath(dst_cover, ROOT_DIR).replace("\\", "/")

    manifest_path = os.path.join(day_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(promoted, f, indent=2)
        f.write("\n")

    print(
        f"[queue] Promoted pre-rendered {queued_fmt} from queued_media/day-{day_num:02d}/ "
        f"-> published_media/day-{day_num:02d}/ (zero re-render)."
    )
    print(f"[generate] Manifest saved: {manifest_path}")
    return manifest_path


def _load_queued_script_item(day_num, fmt, custom_instruction):
    """Priority 2: Load a matching day blueprint from content-queue.json."""
    if custom_instruction or not os.path.exists(CONTENT_QUEUE_PATH):
        return None

    try:
        with open(CONTENT_QUEUE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:
        print(f"[warn] Could not read {CONTENT_QUEUE_PATH} ({exc}); falling back.")
        return None

    items = data.get("items", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            item_day = int(item.get("day", -1))
        except (TypeError, ValueError):
            continue
        if item_day != day_num:
            continue
        item_fmt = str(item.get("format", "reel")).strip().lower()
        if item_fmt != fmt:
            continue
        candidate = json.loads(json.dumps(item))
        if _is_valid_plan(candidate, fmt):
            return candidate
        print(f"[warn] Queued content-queue.json item for Day {day_num:02d} failed validation; falling back.")
    return None


def phase_generate(args):
    config = load_config()
    if config.get("paused") and not os.environ.get("CUSTOM_INSTRUCTION", "").strip():
        print("[paused] config.json has paused=true — skipping today's generation cleanly.")
        return None

    state = load_state()
    day_num = int(state["next_day"])
    goal = int(config.get("goal_followers", state.get("goal_followers", 1000)))
    mode = resolve_publish_mode(args.publish_mode)
    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()

    windsor_data = fetch_windsor_metrics()
    fallback_followers = int(state.get("last_followers", 0))
    if windsor_data and windsor_data.get("followers") is not None:
        fallback_followers = int(windsor_data["followers"])
    followers = fetch_live_followers(ig_user_id, access_token, fallback_followers)

    default_fmt = str(config.get("default_format", "reel")).lower()
    fmt = default_fmt if args.format == "auto" else args.format
    instructions = load_instructions()
    overrides = parse_instruction_overrides(instructions)
    custom_instruction = os.environ.get("CUSTOM_INSTRUCTION", "").strip()
    windsor_summary = (windsor_data or {}).get("summary_text", "")

    print(f"[generate] Day {day_num:02d} | mode={mode} | format={fmt} | followers={followers}/{goal}")

    # Priority 1: Pre-rendered verified Reel in queued_media/day-{day_num:02d}/
    promoted_manifest = _try_promote_queued_reel(
        day_num, args.format, mode, followers, goal, custom_instruction
    )
    if promoted_manifest:
        return promoted_manifest

    # Priority 2: Script blueprint in content-queue.json
    render_config = dict(config)
    queued_item = _load_queued_script_item(day_num, fmt, custom_instruction)
    if queued_item is not None:
        if queued_item.get("visual_theme"):
            render_config["visual_theme"] = queued_item["visual_theme"]
        print(
            f"[queue] Loaded Day {day_num:02d} script blueprint from content-queue.json "
            f"(pillar={queued_item.get('pillar', 'A')}, theme={render_config.get('visual_theme', 'auto')})."
        )
        plan = {
            "pillar": queued_item.get("pillar", "A"),
            "topic": queued_item.get("topic", f"Day {day_num} Reel"),
            "caption": queued_item.get("caption", ""),
        }
        if fmt == "reel":
            plan["scenes"] = queued_item["scenes"]
        else:
            plan["slides"] = queued_item["slides"]
        plan = apply_config_to_plan(
            plan,
            render_config,
            custom_instruction="",
            overrides=None,
        )
    else:
        # Priority 3: Fallback to existing LLM (GEMINI_API_KEY -> GitHub Models) -> 24-script bank
        plan, used_llm = generate_plan(
            day_num,
            fmt,
            followers,
            goal,
            state.get("history", []),
            instructions=instructions,
            overrides=overrides,
            windsor_summary=windsor_summary,
        )
        plan = apply_config_to_plan(
            plan,
            render_config,
            custom_instruction="" if used_llm else custom_instruction,
            overrides=None if used_llm else overrides,
        )

    day_dir = os.path.join(MEDIA_ROOT, f"day-{day_num:02d}")
    os.makedirs(day_dir, exist_ok=True)

    if fmt == "reel":
        scene_len = float(render_config.get("scene_duration_seconds", 2.4))
        mp4_path, cover_path = render_reel(
            day_num,
            followers,
            goal,
            plan["scenes"],
            day_dir,
            scene_len=scene_len,
            config=render_config,
        )
        files = [os.path.relpath(mp4_path, ROOT_DIR).replace("\\", "/")]
        cover_rel = os.path.relpath(cover_path, ROOT_DIR).replace("\\", "/")
    else:
        slide_paths = render_carousel(day_num, followers, goal, plan["slides"], day_dir)
        files = [os.path.relpath(p, ROOT_DIR).replace("\\", "/") for p in slide_paths]
        cover_rel = files[0]

    manifest = {
        "day": day_num,
        "date": dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d"),
        "format": fmt,
        "pillar": plan.get("pillar", "A"),
        "publish_mode": mode,
        "topic": clean_topic_title(plan.get("topic", f"Day {day_num} Reel"), day_num),
        "followers": followers,
        "goal": goal,
        "caption": plan["caption"],
        "files": files,
        "cover": cover_rel,
    }
    manifest_path = os.path.join(day_dir, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")

    print(f"[generate] Manifest saved: {manifest_path}")
    return manifest_path


def _poll_container(container_id, access_token, max_wait=180):
    url = f"{IG_API_BASE}/{container_id}"
    deadline = time.time() + max_wait
    while time.time() < deadline:
        resp = requests.get(
            url,
            params={"fields": "status_code,status", "access_token": access_token},
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
        code = data.get("status_code")
        print(f"  [poll] container {container_id}: {code}")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Container {container_id} failed: {data}")
        time.sleep(5)
    raise TimeoutError(f"Timed out waiting for container {container_id} to finish.")


def _publish_reel_api(ig_user_id, access_token, video_url, cover_url, caption):
    payload = {
        "media_type": "REELS",
        "video_url": video_url,
        "cover_url": cover_url,
        "caption": caption,
        "share_to_feed": "true",
        "access_token": access_token,
    }
    r = requests.post(f"{IG_API_BASE}/{ig_user_id}/media", data=payload, timeout=30)
    if not r.ok:
        raise RuntimeError(f"Create Reel container failed: {r.status_code} {r.text}")
    container_id = r.json()["id"]
    _poll_container(container_id, access_token, max_wait=240)
    pub = requests.post(
        f"{IG_API_BASE}/{ig_user_id}/media_publish",
        data={"creation_id": container_id, "access_token": access_token},
        timeout=30,
    )
    if not pub.ok:
        raise RuntimeError(f"Publish Reel failed: {pub.status_code} {pub.text}")
    return pub.json()["id"]


def _publish_carousel_api(ig_user_id, access_token, image_urls, caption):
    child_ids = []
    for img_url in image_urls:
        r = requests.post(
            f"{IG_API_BASE}/{ig_user_id}/media",
            data={"image_url": img_url, "is_carousel_item": "true", "access_token": access_token},
            timeout=30,
        )
        if not r.ok:
            raise RuntimeError(f"Create carousel child failed: {r.status_code} {r.text}")
        cid = r.json()["id"]
        _poll_container(cid, access_token, max_wait=120)
        child_ids.append(cid)

    parent = requests.post(
        f"{IG_API_BASE}/{ig_user_id}/media",
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(child_ids),
            "caption": caption,
            "access_token": access_token,
        },
        timeout=30,
    )
    if not parent.ok:
        raise RuntimeError(f"Create carousel parent failed: {parent.status_code} {parent.text}")
    parent_id = parent.json()["id"]
    _poll_container(parent_id, access_token, max_wait=120)

    pub = requests.post(
        f"{IG_API_BASE}/{ig_user_id}/media_publish",
        data={"creation_id": parent_id, "access_token": access_token},
        timeout=30,
    )
    if not pub.ok:
        raise RuntimeError(f"Publish carousel failed: {pub.status_code} {pub.text}")
    return pub.json()["id"]


def _fetch_permalink(media_id, access_token):
    try:
        r = requests.get(
            f"{IG_API_BASE}/{media_id}",
            params={"fields": "permalink", "access_token": access_token},
            timeout=20,
        )
        if r.ok and r.json().get("permalink"):
            return r.json()["permalink"]
    except Exception:
        pass
    return f"https://www.instagram.com/ai.to.1k/ (media_id={media_id})"


def _wait_for_public_url(url, retries=12):
    for attempt in range(retries):
        try:
            r = requests.head(url, timeout=15, allow_redirects=True)
            if r.status_code == 200:
                return
        except Exception:
            pass
        print(f"  [wait] Waiting for public URL ({attempt + 1}/{retries}): {url}")
        time.sleep(4)
    raise RuntimeError(f"Public media URL not reachable (is the repo Public?): {url}")


def phase_publish(args):
    config = load_config()
    if config.get("paused") and not os.environ.get("CUSTOM_INSTRUCTION", "").strip():
        print("[paused] config.json has paused=true — skipping publish cleanly.")
        return

    state = load_state()
    day_num = int(state["next_day"])
    manifest_path = os.path.join(MEDIA_ROOT, f"day-{day_num:02d}", "manifest.json")
    if not os.path.exists(manifest_path):
        print(f"[skip] No manifest found at {manifest_path}.")
        return
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    mode = resolve_publish_mode(args.publish_mode)
    public_base = get_public_base_url()
    urls = [f"{public_base}/{urllib.parse.quote(p)}" for p in manifest["files"]]
    cover_url = f"{public_base}/{urllib.parse.quote(manifest['cover'])}"

    if args.dry_run:
        print(f"[dry-run] Mode={mode} | Day {day_num:02d} ({manifest['format']})")
        print(f"[dry-run] Media URLs: {urls}")
        print(f"[dry-run] Cover URL:  {cover_url}")
        print(f"[dry-run] Caption preview:\n{manifest['caption']}")
        return

    if mode == "rss":
        update_rss_feed(manifest, urls, cover_url)
        record_published(state, manifest, urls[0], f"Queued {manifest['format']} in feed.xml -> Zapier auto-publish")
        print(f"[rss] Ready for Zapier at {public_base}/feed.xml")
        return

    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not ig_user_id or not access_token:
        raise RuntimeError("Missing IG_USER_ID or IG_ACCESS_TOKEN for API mode.")

    for u in set(urls + [cover_url]):
        _wait_for_public_url(u)

    if manifest["format"] == "reel":
        media_id = _publish_reel_api(ig_user_id, access_token, urls[0], cover_url, manifest["caption"])
    else:
        media_id = _publish_carousel_api(ig_user_id, access_token, urls, manifest["caption"])

    permalink = _fetch_permalink(media_id, access_token)
    print(f"[publish] LIVE ON INSTAGRAM: {permalink}")
    record_published(state, manifest, permalink, "Published via Meta Graph API")


def main():
    parser = argparse.ArgumentParser(description="Cloud daily autopilot for @ai.to.1k")
    parser.add_argument("--phase", choices=["generate", "publish", "all"], default="all")
    parser.add_argument("--format", choices=["auto", "reel", "carousel"], default="auto")
    parser.add_argument("--publish-mode", choices=["auto", "rss", "api"], default="auto")
    parser.add_argument("--dry-run", action="store_true", help="Generate media without publishing")
    args = parser.parse_args()

    if args.phase in ("generate", "all"):
        phase_generate(args)
    if args.phase in ("publish", "all"):
        phase_publish(args)


if __name__ == "__main__":
    main()
