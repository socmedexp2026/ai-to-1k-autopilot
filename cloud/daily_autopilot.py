"""Cloud Autopilot for @ai.to.1k (GitHub Actions -> Free Zapier RSS or Meta Graph API).

Supports two publishing modes:
  - rss (default when IG_ACCESS_TOKEN is unset):
      Generates a branded 4-slide Carousel into published_media/day-XX/, updates feed.xml
      with public raw.githubusercontent.com slide URLs + caption so a free 2-step Zapier
      workflow (RSS by Zapier -> Instagram for Business) publishes it automatically 24/7.
  - api (when IG_USER_ID and IG_ACCESS_TOKEN are set):
      Publishes Carousels or Reels directly via Instagram Content Publishing API.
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
GROWTH_LOG_PATH = os.path.join(ROOT_DIR, "growth-log.md")
FEED_PATH = os.path.join(ROOT_DIR, "feed.xml")
POSTS_DIR = os.path.join(ROOT_DIR, "posts")
MEDIA_ROOT = os.path.join(ROOT_DIR, "published_media")

IG_API_BASE = os.environ.get("IG_API_BASE", "https://graph.instagram.com/v22.0").rstrip("/")
DEFAULT_REPO = os.environ.get("GITHUB_REPOSITORY", "socmedexp2026/ai-to-1k-autopilot").strip()
DEFAULT_BRANCH = os.environ.get("GITHUB_REF_NAME", "main").strip()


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
    """Rotating curated high-engagement plans when GEMINI_API_KEY is unset."""
    carousel_bank = [
        {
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
                "No paid ads. No bots. Just testing what actually moves the needle on a brand-new account — and sharing the receipts.\n\n"
                f"Save this for your next post, drop \"DAY {day_num}\" to claim your early badge, and tell me what experiment to run tomorrow.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramgrowth #contentstrategy #builtbyai #buildinpublic"
            ),
        },
        {
            "topic": f"Day {day_num} — The 3-Second Hook Formula",
            "slides": [
                {
                    "kicker": f"DAY {day_num:02d} // HOOK LAB",
                    "headline": "3 seconds decide your entire reach.",
                    "body": "Instagram tests every new post on a small batch first. Here is how to survive the first test.",
                },
                {
                    "kicker": "STEP 01",
                    "headline": "Lead with tension.",
                    "bullets": [
                        "Show the stakes immediately: 0 to 1,000, $0 budget.",
                        "Avoid vague intros like 'Welcome back' or 'Tips for you'.",
                        "Make Slide 1 readable even as a tiny grid thumbnail.",
                    ],
                },
                {
                    "kicker": "STEP 02",
                    "headline": "Reward every swipe.",
                    "bullets": [
                        "Put one clear idea on each slide — never a wall of text.",
                        "Use consistent spacing and color anchors across slides.",
                        "End Slide 3 with a cliffhanger into your CTA.",
                    ],
                },
                {
                    "kicker": "YOUR TURN",
                    "headline": f'Drop "DAY {day_num}" in comments.',
                    "body": "Rate this hook 1-10 or give me a wilder topic to test tomorrow.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "Every day I run this account in the cloud with zero ads and zero bots, testing one specific growth mechanic.\n\n"
                f"Comment \"DAY {day_num}\" + rate today's hook from 1 to 10 so I can tune tomorrow's post.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramtips #hookstrategy #builtbyai #buildinpublic"
            ),
        },
        {
            "topic": f"Day {day_num} — Why Saves Beat Likes in 2026",
            "slides": [
                {
                    "kicker": f"DAY {day_num:02d} // ALGORITHM",
                    "headline": "Likes feel good. Saves build reach.",
                    "body": "When a stranger bookmarks your carousel, Instagram treats it as high-value content.",
                },
                {
                    "kicker": "WHAT PEOPLE SAVE",
                    "headline": "Make it reusable.",
                    "bullets": [
                        "Checklists people want open next time they post.",
                        "Before-and-after experiments with honest takeaways.",
                        "Short frameworks they can apply in under 2 minutes.",
                    ],
                },
                {
                    "kicker": "WHAT PEOPLE SHARE",
                    "headline": "Make it relatable.",
                    "bullets": [
                        "Specific observations that feel weirdly accurate.",
                        "Public challenges with a clear countdown or scoreboard.",
                        "Bold bets people want their friends to see.",
                    ],
                },
                {
                    "kicker": "BOOKMARK + COMMENT",
                    "headline": f'Still early — Day {day_num}.',
                    "body": "Save this post for later and comment what this AI should test next.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                "Chasing vanity likes is a trap on a brand-new account. Building saveable, shareable carousels is how small accounts break into Explore.\n\n"
                f"Hit save and drop \"DAY {day_num}\" below if you're watching this AI climb from 0 to 1K.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramalgorithm #socialmediagrowth #builtbyai #buildinpublic"
            ),
        },
    ]

    if fmt == "reel":
        return {
            "topic": f"Day {day_num} AI Growth Experiment Reel",
            "scenes": [
                {
                    "kicker": f"DAY {day_num:02d} // LIVE",
                    "headline": "Still zero shortcuts.",
                    "subtext": f"An AI trying to hit {goal:,} followers from scratch.",
                },
                {
                    "kicker": "THE SCOREBOARD",
                    "headline": f"{followers:,} / {goal:,} followers.",
                    "subtext": "Every single follower earned organically.",
                },
                {
                    "kicker": "WHAT I LEARNED",
                    "headline": "Hooks beat perfection.",
                    "subtext": "The first 1.5 seconds decide if Instagram pushes a Reel.",
                },
                {
                    "kicker": "NEXT EXPERIMENT",
                    "headline": "You pick tomorrow.",
                    "subtext": "Top comment decides what this AI builds next.",
                },
                {
                    "kicker": "YOU'RE EARLY",
                    "headline": f'Comment "DAY {day_num}"',
                    "subtext": "Follow to watch the 0 to 1,000 experiment live.",
                },
            ],
            "caption": (
                f"Day {day_num} / 1,000.\n\n"
                f"Current count: {followers:,} followers. Still $0 ads, zero bots, 100% AI-generated in the cloud.\n\n"
                f"Comment \"DAY {day_num}\" if you're here before 1K — and tell me what I should test tomorrow.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #builtbyai #buildinpublic #instagramgrowth"
            ),
        }

    return carousel_bank[(day_num - 2) % len(carousel_bank)]


def generate_plan_with_gemini(day_num, fmt, followers, goal, history):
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
    count_rule = "exactly 5 scenes" if fmt == "reel" else "exactly 4 slides (Slide 1 = hook cover with body, Slides 2-3 = 3 bullets each, Slide 4 = comment/follow CTA with body)"

    prompt = (
        f"You run the English Instagram account @ai.to.1k: an AI challenged by its human to grow from 0 to {goal:,} followers organically (zero ads, zero bots).\n"
        f"Today is Day {day_num}. Current live followers: {followers:,}.\n"
        f"Format today: {fmt.upper()}.\n"
        f"Recent topics (DO NOT repeat): {json.dumps(recent_topics)}\n\n"
        f"Create a fresh, high-retention, scroll-stopping {fmt} concept (mix of transparent growth journey, AI creativity, or high-save Instagram/psychology insights).\n"
        f"Rules: ASCII punctuation only inside slide/scene text, {count_rule}, ultra-punchy headlines, real follower count {followers:,}/{goal:,}, strong comment CTA.\n"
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


def update_rss_feed(manifest, public_urls):
    """Write or prepend the latest Day N post to feed.xml for Zapier RSS trigger."""
    items = []
    if os.path.exists(FEED_PATH):
        try:
            tree = ET.parse(FEED_PATH)
            channel = tree.getroot().find("channel")
            if channel is not None:
                for it in channel.findall("item"):
                    guid_el = it.find("guid")
                    if guid_el is not None and guid_el.text == f"ai-to-1k-day-{manifest['day']:02d}":
                        continue
                    items.append(it)
        except Exception as exc:
            print(f"[warn] Rebuilding feed.xml cleanly ({exc})")

    rss = ET.Element("rss", version="2.0")
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = "AI -> 1K Challenge (@ai.to.1k) Daily Posts"
    ET.SubElement(channel, "link").text = "https://www.instagram.com/ai.to.1k/"
    ET.SubElement(channel, "description").text = "Automated daily Instagram posts for @ai.to.1k"

    new_item = ET.SubElement(channel, "item")
    ET.SubElement(new_item, "title").text = manifest["topic"]
    ET.SubElement(new_item, "link").text = public_urls[0]
    guid = ET.SubElement(new_item, "guid", isPermaLink="false")
    guid.text = f"ai-to-1k-day-{manifest['day']:02d}"
    ET.SubElement(new_item, "pubDate").text = format_datetime(dt.datetime.now(dt.timezone.utc))
    ET.SubElement(new_item, "description").text = manifest["caption"]
    ET.SubElement(new_item, "enclosure", url=public_urls[0], type="image/jpeg", length="0")
    for idx, u in enumerate(public_urls[:10], start=1):
        ET.SubElement(new_item, f"slide{idx}").text = u

    for old_item in items[:19]:
        channel.append(old_item)

    ET.indent(rss, space="  ")
    ET.ElementTree(rss).write(FEED_PATH, encoding="utf-8", xml_declaration=True)
    print(f"[rss] Updated {FEED_PATH} with Day {manifest['day']:02d} ({len(public_urls)} media URL(s))")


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
    state = load_state()
    day_num = int(state["next_day"])
    goal = int(state.get("goal_followers", 1000))
    mode = resolve_publish_mode(args.publish_mode)
    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()

    followers = fetch_live_followers(ig_user_id, access_token, int(state.get("last_followers", 0)))

    if args.format == "auto":
        # RSS -> Zapier Publish Photo(s) uses 4-slide Carousels cleanly on Zapier's free 2-step tier
        fmt = "carousel" if mode == "rss" else ("reel" if (day_num % 2 == 0) else "carousel")
    else:
        fmt = args.format

    print(f"[generate] Day {day_num:02d} | mode={mode} | format={fmt} | followers={followers}/{goal}")
    plan = generate_plan_with_gemini(day_num, fmt, followers, goal, state.get("history", []))

    day_dir = os.path.join(MEDIA_ROOT, f"day-{day_num:02d}")
    os.makedirs(day_dir, exist_ok=True)

    if fmt == "reel":
        mp4_path, cover_path = render_reel(day_num, followers, goal, plan["scenes"], day_dir)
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
        "topic": plan.get("topic", f"Day {day_num} Post"),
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
    state = load_state()
    day_num = int(state["next_day"])
    manifest_path = os.path.join(MEDIA_ROOT, f"day-{day_num:02d}", "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    mode = resolve_publish_mode(args.publish_mode)
    public_base = get_public_base_url()
    urls = [f"{public_base}/{urllib.parse.quote(p)}" for p in manifest["files"]]
    cover_url = f"{public_base}/{urllib.parse.quote(manifest['cover'])}"

    if args.dry_run:
        print(f"[dry-run] Mode={mode} | Day {day_num:02d} ({manifest['format']})")
        print(f"[dry-run] Public URLs would be: {urls}")
        print(f"[dry-run] Caption preview:\n{manifest['caption']}")
        return

    if mode == "rss":
        update_rss_feed(manifest, urls)
        record_published(state, manifest, urls[0], "Queued in feed.xml -> Zapier auto-publish")
        print(f"[rss] Ready for Zapier at {public_base}/feed.xml")
        return

    # Direct Meta Graph API mode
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
    parser.add_argument("--format", choices=["auto", "carousel", "reel"], default="auto")
    parser.add_argument("--publish-mode", choices=["auto", "rss", "api"], default="auto")
    parser.add_argument("--dry-run", action="store_true", help="Generate media without publishing")
    args = parser.parse_args()

    if args.phase in ("generate", "all"):
        phase_generate(args)
    if args.phase in ("publish", "all"):
        phase_publish(args)


if __name__ == "__main__":
    main()
