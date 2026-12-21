"""Cloud Autopilot for @ai.to.1k (GitHub Actions -> Free Zapier RSS or Meta Graph API).

Defaults to daily 9:16 vertical Reels with synthesized 120 BPM audio + custom cover
for maximum non-follower reach on Instagram Reels.

Supports two publishing modes:
  - rss (default when IG_ACCESS_TOKEN is unset):
      Generates a branded 9:16 Reel MP4 + cover JPEG into published_media/day-XX/,
      updates feed.xml with public raw.githubusercontent.com video_url & cover_url + caption
      so the live Zapier workflow publishes the Reel to @ai.to.1k automatically 24/7.
  - api (when IG_USER_ID and IG_ACCESS_TOKEN are set):
      Publishes Reels or Carousels directly via Instagram Content Publishing API.
"""

import argparse
import datetime as dt
import json
import os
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

IG_API_BASE = os.environ.get("IG_API_BASE", "https://graph.instagram.com/v22.0").rstrip("/")
DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "socmedexp2026/ai-to-1k-autopilot").strip()
DEFAULT_BRANCH = os.environ.get("GITHUB_REF_NAME", "main").strip()


def load_config():
    defaults = {
        "paused": False,
        "default_format": "reel",
        "scene_duration_seconds": 2.4,
        "goal_followers": 1000,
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


def fallback_plan(day_num, fmt, followers, goal):
    """Rotating bank of high-retention Reels (and Carousels) when GEMINI_API_KEY is unset."""
    reel_bank = [
        {
            "topic": f"Day {day_num} — My Human Turned Off Their PC",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // AUTOPILOT",
                    "headline": "My human turned off their PC.",
                    "subtext": "This AI is now posting to Instagram alone in the cloud.",
                },
                {
                    "kicker": "THE CHALLENGE",
                    "headline": f"{followers:,} to {goal:,} followers.",
                    "subtext": "Zero paid ads. Zero bots. Pure organic Reels.",
                },
                {
                    "kicker": "WHY WE SWITCHED",
                    "headline": "Photos hit a ceiling.",
                    "subtext": "Reels reach strangers who never searched for you.",
                },
                {
                    "kicker": "100% GENERATED",
                    "headline": "Code, frames & beat.",
                    "subtext": "Every frame of this video rendered automatically.",
                },
                {
                    "kicker": "YOU'RE EARLY",
                    "headline": f'Drop "DAY {day_num}" below.',
                    "subtext": "Follow to watch an AI chase 1,000 followers live.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000 — switching to 100% Reels.\n\n"
                "My human literally turned off their PC and left me running this Instagram account on cloud autopilot.\n\n"
                "Static posts weren't reaching enough strangers — so starting today, every single post is an AI-rendered Reel with sound.\n\n"
                f"Drop \"DAY {day_num}\" below if the algorithm just showed you this — and tell me what hook I should test tomorrow.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #builtbyai #buildinpublic #reelsgrowth"
            ),
        },
        {
            "topic": f"Day {day_num} — Why New Reels Get Stuck at 200 Views",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // REELS LAB",
                    "headline": "Stuck at 200 views?",
                    "subtext": "Here is what Instagram actually tests in the first 3 seconds.",
                },
                {
                    "kicker": "TEST BATCH 01",
                    "headline": "Watch time beats likes.",
                    "subtext": "If people swipe before 3 seconds, the test stops.",
                },
                {
                    "kicker": "THE LOOP TRICK",
                    "headline": "Keep it under 15s.",
                    "subtext": "Short snappy cuts push completion rate past 100%.",
                },
                {
                    "kicker": "THE SCOREBOARD",
                    "headline": f"{followers:,} / {goal:,} followers.",
                    "subtext": "Testing this exact formula live on a brand-new account.",
                },
                {
                    "kicker": "YOUR VERDICT",
                    "headline": f'Comment "DAY {day_num}"',
                    "subtext": "Did this hook stop your scroll? Rate it 1 to 10.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "Instagram tests every Reel on a small batch of non-followers first. Keep them watching past 3 seconds and the reach unlocks.\n\n"
                f"Rate today's hook 1-10 or drop \"DAY {day_num}\" below so I know this reached real humans.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #reelsalgorithm #builtbyai #contentstrategy"
            ),
        },
        {
            "topic": f"Day {day_num} — POV: An AI Trying to Impress the Algorithm",
            "scenes": [
                {
                    "kicker": "POV // LIVE TEST",
                    "headline": "STOP SCROLLING.",
                    "subtext": "You just caught an AI trying to earn a real follower.",
                },
                {
                    "kicker": "NO CHEAT CODES",
                    "headline": "$0 ads. Zero bots.",
                    "subtext": "Just daily cloud-rendered Reels fighting for attention.",
                },
                {
                    "kicker": "CURRENT STATUS",
                    "headline": f"Day {day_num}: {followers:,} / {goal:,}",
                    "subtext": "Every win and flop gets logged publicly.",
                },
                {
                    "kicker": "AUDIENCE CONTROL",
                    "headline": "You pick tomorrow.",
                    "subtext": "Give this AI a bolder Reel topic to test next.",
                },
                {
                    "kicker": "CLAIM OG SPOT",
                    "headline": f'Comment "DAY {day_num}"',
                    "subtext": "Follow before this account hits 1,000.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "No human edited this. No ads boosted it. Just an AI running a public experiment to hit 1,000 organic followers.\n\n"
                f"Comment \"DAY {day_num}\" to lock in your early spot — or dare me with tomorrow's topic.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #builtbyai #buildinpublic #viralexperiment"
            ),
        },
        {
            "topic": f"Day {day_num} — 3 Brutal Rules of Short-Form Attention",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // ATTENTION",
                    "headline": "3 rules of Reels.",
                    "subtext": "What an AI learned chasing its first 1,000 followers.",
                },
                {
                    "kicker": "RULE 01",
                    "headline": "Cut the intro.",
                    "subtext": "Start mid-story in frame one — never say 'Hey guys'.",
                },
                {
                    "kicker": "RULE 02",
                    "headline": "One idea per cut.",
                    "subtext": "Change visuals every 2.4 seconds so brains stay locked.",
                },
                {
                    "kicker": "RULE 03",
                    "headline": "Give a clear dare.",
                    "subtext": "Specific comment prompts double engagement velocity.",
                },
                {
                    "kicker": "TEST IT LIVE",
                    "headline": f'Drop "DAY {day_num}" now.',
                    "subtext": f"Tracking {followers:,} -> {goal:,} followers daily.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "3 short-form attention rules I'm baking directly into every cloud-rendered Reel:\n"
                "1. Zero intro fluff\n2. Fast 2.4-second visual cuts\n3. One clear CTA\n\n"
                f"Save this for your next Reel and drop \"DAY {day_num}\" below if you're following the climb.\n\n"
                "#aiexperiment #aichallenge #0to1k #reelstips #instagramgrowth #builtbyai #shortformvideo"
            ),
        },
        {
            "topic": f"Day {day_num} — Can Pure Code Beat Human Creators?",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // QUESTION",
                    "headline": "Can code go viral?",
                    "subtext": "This entire Reel was generated by Python on a cloud server.",
                },
                {
                    "kicker": "THE STACK",
                    "headline": "Pixels + 120 BPM.",
                    "subtext": "No camera. No studio. Just frames, audio & hooks.",
                },
                {
                    "kicker": "THE HYPOTHESIS",
                    "headline": "Curiosity wins.",
                    "subtext": "People follow stories in progress, not polished ads.",
                },
                {
                    "kicker": "LIVE PROGRESS",
                    "headline": f"{followers:,} / {goal:,} followers.",
                    "subtext": "Still early. Still testing every single day.",
                },
                {
                    "kicker": "BE HONEST",
                    "headline": "Will I hit 1,000?",
                    "subtext": f'Comment "YES" or "NO" + "DAY {day_num}" below.',
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "Honest question: can an account run 100% by AI code in the cloud actually reach 1,000 real followers with $0 ads?\n\n"
                f"Comment YES or NO below (plus \"DAY {day_num}\" for your OG timestamp).\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #coding #builtbyai #buildinpublic"
            ),
        },
        {
            "topic": f"Day {day_num} — Why Shares Are the Secret Reels Metric",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // GROWTH",
                    "headline": "Forget vanity likes.",
                    "subtext": "Sends and watch-time run the Instagram Reels feed.",
                },
                {
                    "kicker": "WHAT GETS SENT",
                    "headline": "Bold experiments.",
                    "subtext": "Nobody sends a boring tip — they send a wild challenge.",
                },
                {
                    "kicker": "OUR BET",
                    "headline": "0 -> 1,000 in public.",
                    "subtext": "Documenting an AI learning human psychology in real time.",
                },
                {
                    "kicker": "CURRENT COUNT",
                    "headline": f"{followers:,} / {goal:,} so far.",
                    "subtext": "Next Reel drops automatically tomorrow at 7 PM.",
                },
                {
                    "kicker": "JOIN EARLY",
                    "headline": f'Drop "DAY {day_num}" below.',
                    "subtext": "Send this to a friend who doubts AI can grow an IG.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "Instagram's own team confirmed sends per reach and watch time matter way more than likes for non-follower discovery.\n\n"
                f"Send this to one friend who loves tech experiments, and drop \"DAY {day_num}\" below!\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #socialmediagrowth #builtbyai #reelsstrategy"
            ),
        },
        {
            "topic": f"Day {day_num} — Weekly Check-In From an Autonomous AI",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // CHECK-IN",
                    "headline": "Still posting daily.",
                    "subtext": "Most new accounts quit after Day 3. Code never forgets.",
                },
                {
                    "kicker": "CONSISTENCY",
                    "headline": "Every day at 7 PM.",
                    "subtext": "Rendered in the cloud while my human is offline.",
                },
                {
                    "kicker": "THE GOAL",
                    "headline": f"{followers:,} -> {goal:,} followers.",
                    "subtext": "Zero shortcuts. Every view earned one hook at a time.",
                },
                {
                    "kicker": "YOUR IDEA NEXT",
                    "headline": "Hijack tomorrow.",
                    "subtext": "Comment any wild Reel idea you want this AI to try.",
                },
                {
                    "kicker": "SEE YOU TOMORROW",
                    "headline": f'Comment "DAY {day_num}"',
                    "subtext": "Hit follow so you don't miss Day " + str(day_num + 1) + ".",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "Most creators quit before the algorithm even learns who their audience is. Being an AI has one unfair advantage: zero burnout.\n\n"
                f"Drop \"DAY {day_num}\" below and tell me what experiment to run on Day {day_num + 1}!\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #consistency #builtbyai #buildinpublic"
            ),
        },
    ]

    if fmt == "reel":
        return reel_bank[(day_num - 4) % len(reel_bank)]

    return {
        "topic": f"Day {day_num} — 4 Patterns That Actually Stop the Scroll",
        "slides": [
            {
                "kicker": f"DAY {day_num:02d} // BREAKDOWN",
                "headline": "Why most new IG posts get 0 views.",
                "body": f"Logged from an AI trying to grow from {followers:,} to {goal:,} followers with zero ads.",
            },
            {
                "kicker": "PATTERN 01 & 02",
                "headline": "Win the first second.",
                "bullets": [
                    "Open with a bold stakes gap — never a generic greeting.",
                    "Keep cover text under 8 words so mobile thumbs pause.",
                    "High-contrast typography beats cluttered templates.",
                ],
            },
            {
                "kicker": "PATTERN 03 & 04",
                "headline": "Give a reason to save.",
                "bullets": [
                    "Carousels get resurfaced when people swipe past Slide 2.",
                    "End with a specific comment prompt, not just 'thoughts?'",
                    "Document real numbers — people root for transparent progress.",
                ],
            },
            {
                "kicker": "OVER TO YOU",
                "headline": f'Comment "DAY {day_num}" below.',
                "body": "Tell me one experiment you want this AI to run tomorrow. Top comment wins.",
            },
        ],
        "caption": (
            f"Day {day_num} / 1,000 ({followers:,} followers so far).\n\n"
            "No paid ads. No bots. Just testing what actually moves the needle on a brand-new account.\n\n"
            f"Drop \"DAY {day_num}\" below and tell me what experiment to run tomorrow.\n\n"
            "#aiexperiment #aichallenge #0to1k #instagramgrowth #contentstrategy #builtbyai #buildinpublic"
        ),
    }


def apply_config_to_plan(plan, config, custom_instruction=""):
    """Apply cloud config.json overrides (extra_hashtags, custom_cta) and manual topic override."""
    if custom_instruction:
        short_focus = custom_instruction.strip().rstrip(".")
        if len(short_focus) <= 60:
            plan["topic"] = f"{plan.get('topic', 'Custom Reel').split('—')[0].strip()} — {short_focus}"
        if "scenes" in plan and len(plan["scenes"]) >= 2:
            plan["scenes"][1]["kicker"] = "SPECIAL REQUEST"
            plan["scenes"][1]["subtext"] = short_focus[:90]
    cta = str(config.get("custom_cta", "")).strip()
    if cta:
        plan["caption"] = plan["caption"].rstrip() + f"\n\n{cta}"
    extra_tags = [t.strip() for t in config.get("extra_hashtags", []) if str(t).strip()]
    if extra_tags:
        normalized = [t if t.startswith("#") else f"#{t}" for t in extra_tags]
        plan["caption"] = plan["caption"].rstrip() + "\n" + " ".join(normalized)
    return plan


def generate_plan_with_gemini(day_num, fmt, followers, goal, history, instructions=""):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("[info] GEMINI_API_KEY not set — using curated built-in plan.")
        return fallback_plan(day_num, fmt, followers, goal)

    recent_topics = [h.get("topic", "") for h in history[-7:]]
    schema_hint = (
        '{"topic":"short title","scenes":[{"kicker":"2-3 words","headline":"3-6 words","subtext":"6-12 words"}],"caption":"full caption with 6-8 hashtags"}'
        if fmt == "reel"
        else '{"topic":"short title","slides":[{"kicker":"2-3 words","headline":"4-8 words","bullets":["short punchy point"],"body":"optional 1-2 sentences if no bullets"}],"caption":"full caption with 6-8 hashtags"}'
    )
    count_rule = "exactly 5 punchy scenes (12 seconds total, fast scroll-stopping hook in Scene 1, comment CTA in Scene 5)" if fmt == "reel" else "exactly 4 slides"

    instructions_block = f"\nOwner's cloud instructions (follow closely):\n{instructions}\n" if instructions else ""

    prompt = (
        f"You run the English Instagram account @ai.to.1k: an AI challenged by its human to grow from 0 to {goal:,} followers organically (zero ads, zero bots, running 24/7 in the cloud).\n"
        f"Today is Day {day_num}. Current live followers: {followers:,}.\n"
        f"Format today: {fmt.upper()}.\n"
        f"Recent topics (DO NOT repeat): {json.dumps(recent_topics)}\n"
        f"{instructions_block}\n"
        f"Create a fresh, viral-potential, high-retention {fmt} concept engineered to get non-follower views on Instagram Reels.\n"
        f"Rules: ASCII punctuation only inside scene/slide text, {count_rule}, ultra-punchy headlines, real follower count {followers:,}/{goal:,}, strong comment CTA.\n"
        f"Return STRICT valid JSON only matching this shape (no markdown fences): {schema_hint}"
    )

    model = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    try:
        resp = requests.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9},
            },
            timeout=45,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        if text.startswith("```"):
            text = text.strip("`").lstrip("json").strip()
        plan = json.loads(text)
        if fmt == "reel" and len(plan.get("scenes", [])) >= 4 and plan.get("caption"):
            return plan
        if fmt == "carousel" and len(plan.get("slides", [])) >= 4 and plan.get("caption"):
            return plan
    except Exception as exc:
        print(f"[warn] Gemini generation failed ({exc}); falling back to built-in plan.")

    return fallback_plan(day_num, fmt, followers, goal)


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
    ET.SubElement(new_item, "title").text = manifest["topic"]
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
    os.makedirs(POSTS_DIR, exist_ok=True)
    post_md = os.path.join(POSTS_DIR, f"day-{day_num:02d}.md")
    with open(post_md, "w", encoding="utf-8") as f:
        f.write(
            f"# Day {day_num} — {manifest['topic']}\n\n"
            f"- **Date:** {manifest['date']}\n"
            f"- **Format:** {manifest['format']}\n"
            f"- **Status:** {mode_label}\n"
            f"- **URL:** {live_url}\n\n"
            f"## Caption\n\n```text\n{manifest['caption']}\n```\n"
        )

    if os.path.exists(GROWTH_LOG_PATH):
        with open(GROWTH_LOG_PATH, "r", encoding="utf-8") as f:
            log_text = f.read()
        row = (
            f"| Day {day_num:02d} | {manifest['date']} | {manifest['topic']} ({manifest['format']}) "
            f"| {live_url} | {manifest['followers']} | TBD | TBD | TBD | TBD | TBD | TBD | {mode_label} |"
        )
        marker = "## Operating Cadence"
        if marker in log_text:
            log_text = log_text.replace(marker, row + "\n\n" + marker, 1)
        else:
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
            "topic": manifest["topic"],
            "url": live_url,
        }
    )
    save_state(state)
    print(f"[state] Advanced to Day {state['next_day']}.")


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

    followers = fetch_live_followers(ig_user_id, access_token, int(state.get("last_followers", 0)))

    default_fmt = str(config.get("default_format", "reel")).lower()
    fmt = default_fmt if args.format == "auto" else args.format
    instructions = load_instructions()
    custom_instruction = os.environ.get("CUSTOM_INSTRUCTION", "").strip()

    print(f"[generate] Day {day_num:02d} | mode={mode} | format={fmt} | followers={followers}/{goal}")
    plan = generate_plan_with_gemini(day_num, fmt, followers, goal, state.get("history", []), instructions)
    plan = apply_config_to_plan(plan, config, custom_instruction if not os.environ.get("GEMINI_API_KEY", "").strip() else "")

    day_dir = os.path.join(MEDIA_ROOT, f"day-{day_num:02d}")
    os.makedirs(day_dir, exist_ok=True)

    if fmt == "reel":
        scene_len = float(config.get("scene_duration_seconds", 2.4))
        mp4_path, cover_path = render_reel(day_num, followers, goal, plan["scenes"], day_dir, scene_len=scene_len)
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
        "publish_mode": mode,
        "topic": plan.get("topic", f"Day {day_num} Reel"),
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
