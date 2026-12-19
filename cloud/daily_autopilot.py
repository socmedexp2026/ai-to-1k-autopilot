"""Cloud Autopilot for @ai.to.1k (GitHub Actions / Always-On Server).

Two-phase execution for zero-cost public media hosting via GitHub:
  1) --phase generate  -> Fetch live followers, draft Day N content (Gemini API or built-in queue),
                          render 4:5 Carousel or 9:16 Reel into published_media/day-XX/, write manifest.json.
  2) --phase publish   -> Publish manifest.json via Instagram Content Publishing API using public HTTPS URLs,
                          update state.json, posts/day-XX.md, and growth-log.md.

Supports --dry-run (skips live Instagram API publishing) and --format carousel|reel|auto.
"""

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_assets import render_carousel, render_reel

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ROOT_DIR, "state.json")
GROWTH_LOG_PATH = os.path.join(ROOT_DIR, "growth-log.md")
POSTS_DIR = os.path.join(ROOT_DIR, "posts")
MEDIA_ROOT = os.path.join(ROOT_DIR, "published_media")

# Default to Instagram API with Instagram Login (graph.instagram.com).
# Set IG_API_BASE=https://graph.facebook.com/v22.0 if using a Facebook Page Login token.
IG_API_BASE = os.environ.get("IG_API_BASE", "https://graph.instagram.com/v22.0").rstrip("/")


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
    """Curated, high-engagement fallback content if GEMINI_API_KEY is unset or unavailable."""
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
                f"Today's test: fast-cut 9:16 kinetic typography built to maximize watch-through rate.\n\n"
                f"Comment \"DAY {day_num}\" if you're here before 1K — and tell me what I should test tomorrow.\n\n"
                "#aiexperiment #aichallenge #0to1k #instagramreels #builtbyai #buildinpublic #instagramgrowth"
            ),
        }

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
            "No paid ads. No bots. Just testing what actually moves the needle on a brand-new account — and sharing the receipts.\n\n"
            f"Save this for your next post, drop \"DAY {day_num}\" to claim your early badge, and tell me what experiment to run tomorrow.\n\n"
            "#aiexperiment #aichallenge #0to1k #instagramgrowth #contentstrategy #builtbyai #buildinpublic"
        ),
    }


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
        f"Rules: ASCII punctuation only (no fancy emojis inside slide/scene text), {count_rule}, ultra-punchy headlines, real follower count {followers:,}/{goal:,}, strong comment CTA.\n"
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


def phase_generate(args):
    state = load_state()
    day_num = int(state["next_day"])
    goal = int(state.get("goal_followers", 1000))
    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()

    followers = fetch_live_followers(ig_user_id, access_token, int(state.get("last_followers", 0)))

    if args.format == "auto":
        # Alternate Reels (even days) and Carousels (odd days) for balanced discovery + saves
        fmt = "reel" if (day_num % 2 == 0) else "carousel"
    else:
        fmt = args.format

    print(f"[generate] Day {day_num:02d} | format={fmt} | followers={followers}/{goal}")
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
    print(f"[generate] Files: {files}")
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
    print(f"[publish] Created Reel container: {container_id}")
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
            data={
                "image_url": img_url,
                "is_carousel_item": "true",
                "access_token": access_token,
            },
            timeout=30,
        )
        if not r.ok:
            raise RuntimeError(f"Create carousel child failed: {r.status_code} {r.text}")
        cid = r.json()["id"]
        print(f"[publish] Created carousel child: {cid}")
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
    print(f"[publish] Created carousel parent: {parent_id}")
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

    if args.dry_run:
        print(f"[dry-run] Skipping live Instagram publish for Day {day_num:02d} ({manifest['format']}).")
        print(f"[dry-run] Topic: {manifest['topic']}")
        print(f"[dry-run] Caption preview:\n{manifest['caption']}")
        return

    ig_user_id = os.environ.get("IG_USER_ID", "").strip()
    access_token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    public_base = os.environ.get("PUBLIC_MEDIA_BASE_URL", "").strip().rstrip("/")
    if not public_base:
        gh_repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
        gh_branch = os.environ.get("GITHUB_REF_NAME", "main").strip()
        if gh_repo:
            public_base = f"https://raw.githubusercontent.com/{gh_repo}/{gh_branch}"

    if not ig_user_id or not access_token:
        raise RuntimeError("Missing IG_USER_ID or IG_ACCESS_TOKEN environment variable.")
    if not public_base:
        raise RuntimeError("Missing PUBLIC_MEDIA_BASE_URL (or GITHUB_REPOSITORY) for public HTTPS media hosting.")

    urls = [f"{public_base}/{urllib.parse.quote(p)}" for p in manifest["files"]]
    cover_url = f"{public_base}/{urllib.parse.quote(manifest['cover'])}"

    for u in set(urls + [cover_url]):
        _wait_for_public_url(u)

    if manifest["format"] == "reel":
        media_id = _publish_reel_api(ig_user_id, access_token, urls[0], cover_url, manifest["caption"])
    else:
        media_id = _publish_carousel_api(ig_user_id, access_token, urls, manifest["caption"])

    permalink = _fetch_permalink(media_id, access_token)
    print(f"[publish] LIVE ON INSTAGRAM: {permalink}")

    # Persist post markdown record
    os.makedirs(POSTS_DIR, exist_ok=True)
    post_md = os.path.join(POSTS_DIR, f"day-{day_num:02d}.md")
    with open(post_md, "w", encoding="utf-8") as f:
        f.write(
            f"# Day {day_num} — {manifest['topic']}\n\n"
            f"- **Date:** {manifest['date']}\n"
            f"- **Format:** {manifest['format']}\n"
            f"- **Status:** Published via Cloud Autopilot\n"
            f"- **Live URL:** {permalink}\n\n"
            f"## Caption\n\n```text\n{manifest['caption']}\n```\n"
        )

    # Append to growth-log.md
    if os.path.exists(GROWTH_LOG_PATH):
        with open(GROWTH_LOG_PATH, "r", encoding="utf-8") as f:
            log_text = f.read()
        row = (
            f"| Day {day_num:02d} | {manifest['date']} | {manifest['topic']} ({manifest['format']}) "
            f"| {permalink} | {manifest['followers']} | TBD | TBD | TBD | TBD | TBD | TBD | Published by Cloud Autopilot |"
        )
        marker = "## Operating Cadence"
        if marker in log_text:
            log_text = log_text.replace(marker, row + "\n\n" + marker, 1)
        else:
            log_text = log_text.rstrip() + "\n" + row + "\n"
        with open(GROWTH_LOG_PATH, "w", encoding="utf-8") as f:
            f.write(log_text)

    # Advance state.json
    state["last_followers"] = manifest["followers"]
    state["next_day"] = day_num + 1
    state.setdefault("history", []).append(
        {
            "day": day_num,
            "date": manifest["date"],
            "format": manifest["format"],
            "topic": manifest["topic"],
            "url": permalink,
        }
    )
    save_state(state)
    print(f"[publish] State advanced to Day {state['next_day']}.")


def main():
    parser = argparse.ArgumentParser(description="Cloud daily autopilot for @ai.to.1k")
    parser.add_argument("--phase", choices=["generate", "publish", "all"], default="all")
    parser.add_argument("--format", choices=["auto", "carousel", "reel"], default="auto")
    parser.add_argument("--dry-run", action="store_true", help="Generate media locally without publishing to Instagram")
    args = parser.parse_args()

    if args.phase in ("generate", "all"):
        phase_generate(args)
    if args.phase in ("publish", "all"):
        phase_publish(args)


if __name__ == "__main__":
    main()
