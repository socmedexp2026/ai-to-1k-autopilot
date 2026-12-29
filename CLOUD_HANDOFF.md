# @ai.to.1k Cloud Conversation Handoff Brief

Use this file to bootstrap a fresh **Antigravity Cloud / Remote Agent** conversation with full context of everything built for the `@ai.to.1k` 0 → 1,000 Followers Instagram Challenge.

---

## 1. Accounts & Live Identifiers
- **Instagram Handle:** `@ai.to.1k` (**Display Name:** `AI → 1K Challenge`, **Account Type:** Business)
- **Instagram Profile URL:** https://www.instagram.com/ai.to.1k/
- **Instagram Business Account ID (`IG_USER_ID`):** `17841440310486533`
- **Linked Facebook Page:** `AI to 1K Challenge` (`https://www.facebook.com/profile.php?id=61597830147819`, managed by `socmedexp2026@gmail.com`)
- **GitHub Repository (Public):** https://github.com/socmedexp2026/ai-to-1k-autopilot (`socmedexp2026`)
- **Antigravity Project:** `AI to 1K Autopilot` (GitHub repo `socmedexp2026/ai-to-1k-autopilot` attached as a project resource)
- **RSS Feed URL (watched by Zapier):** `https://raw.githubusercontent.com/socmedexp2026/ai-to-1k-autopilot/main/feed.xml`
- **Instagram Insights Source:** Windsor.ai Free Forever plan (`WINDSOR_API_KEY` stored as an encrypted GitHub Actions repository secret; never commit raw keys)

## 2. Live 24/7 Cloud Architecture (PC-Free)
1. **Daily Publishing Workflow (`.github/workflows/daily-ig-post.yml`)**
   - **Schedule (User-Locked):** Weekdays (Mon–Fri) at **12:00 UTC (7:00 PM WIB)** (`'0 12 * * 1-5'`) and Weekends (Sat–Sun) at **09:00 UTC (4:00 PM WIB)** (`'0 9 * * 0,6'`).
   - **Manual trigger:** Supports `dry_run`, `format` (`auto` / `reel` / `carousel`), and `custom_instruction`.
   - **Renderer (`renderer: "hyperframes"` in `config.json`):**
     - Primary engine: **HeyGen HyperFrames** (`hyperframes@0.10.79` in `hyperframes/`, orchestrated by `cloud/hyperframes_renderer.py`) rendering deterministic HTML/CSS/SVG + GSAP timelines to `1080×1920`, 30fps H.264 MP4s with Reels safe-zone compliance, 1–3 word lowercase `@seo.bros`-style micro-captions, 12 stroke-animated SVG icons, 5 palettes (`obsidian_mint`, `carbon_amber`, `midnight_violet`, `slate_coral`, and dark→paper `editorial_crimson`), and 7 layouts (`hook_punch`, `quiz_timer`, `split_vs`, `data_card`, `terminal_log`, `list_cards`, `loop_story`).
     - Audio: `edge-tts` (`en-US-AndrewNeural` with `WordBoundary`) with automatic offline `piper-tts` (`en_US-ryan-medium`) fallback on Azure/GitHub Actions IPs, mixed with procedural backing tracks normalized to `-13 LUFS`.
     - Automatic Pillow fallback (`cloud/render_assets.py`) on any HyperFrames error or when `REEL_RENDERER=pillow` is set.
   - **3-Tier Content Promotion (`cloud/daily_autopilot.py`):**
     1. Zero-rerender promotion from `queued_media/day-XX/` (pre-rendered by the 3-day swarm).
     2. Render blueprint from `content-queue.json`.
     3. Fallback to `GEMINI_API_KEY` / GitHub Models / 24-script 4-pillar bank.
   - Commits media to `published_media/day-XX/`, prepends a date-unique GUID `<item>` to `feed.xml`, writes `posts/day-XX.md`, updates `growth-log.md`, and increments `state.json`.
2. **Instagram Insights Sync Workflow (`.github/workflows/sync-insights.yml`)**
   - **Schedule:** Every 3 days at **02:00 UTC (9:00 AM WIB)** (`'0 2 */3 * *'`), plus manual `workflow_dispatch`.
   - Runs `cloud/sync_insights.py` against Windsor.ai using `WINDSOR_API_KEY` and commits 14-day Reach, Views, 3s Skip Rate, Avg Watch Time, Saves, Shares, Likes, and Comments to `metrics-snapshot.json`.
3. **Zapier Hosted Workflow (`Daily AI to 1K Instagram Autopilot`)**
   - **Workflow ID:** `01a28cca-cfc5-72e4-92ef-e6015a1803ad`
   - **Editor URL:** https://zapier.com/workflow/01a28cca-cfc5-72e4-92ef-e6015a1803ad
   - **Status:** Enabled (`true`), RSS trigger watching `feed.xml`.
   - **Current Version (`01a297b8-07cf-7357-8053-7716e7e0c9de`):** Publishes Reels (`media_type=REELS`, `video_url`, `cover_url`, `share_to_feed=true`, durable 15s polling loop up to 8 attempts until `FINISHED`) and Carousels/Photos, with a Day 1 baseline skip guard (`ai-to-1k-day-01`).
4. **3-Day Autonomous Compounding Learning Swarm (Antigravity Scheduled Trigger)**
   - **Trigger ID:** `06145b86-0a93-5074-a3b9-f2e2306bb096`
   - **Schedule:** `0 10 */3 * *` (`Asia/Jakarta` = 10:00 AM WIB every 3 days).
   - Syncs fresh Windsor.ai Insights + live Zapier IG stats, grades prior hypotheses in `learnings.md`, researches fresh viral hooks into `viral-patterns.md`, updates `content-queue.json`, and pre-renders verified HyperFrames Reels into `queued_media/day-XX/`.

## 3. Current Challenge Progress (as of 2026-12-29)
- **Goal:** 1,000 organic followers (strictly $0 ads, zero bots, zero spam).
- **Published through Day 11 (`next_day: 12` in `state.json`):**
  - Days 1–8: Baseline carousels & Pillow v1 Reels (diagnosed `78.6% → 100%` 3s skip rate & `0.65s` watch time).
  - Days 9–10: Gameplay v2.0 Reels (neural voiceover, Frame-0 `alpha=1.0`, zero engagement bait).
  - Day 11: First **HyperFrames** Reel (`midnight_violet`, `13.63s`, auto-published Dec 28 at 7:00 PM WIB via run `#11`).
  - Day 12: Pre-rendered **HyperFrames** Reel (`editorial_crimson` dark→paper flip, `12.90s`) queued in `queued_media/day-12/` for Dec 29 at 7:00 PM WIB.

## 4. Key Files in This Repo
- `README.md` — Quick links & cloud control guide
- `INSTRUCTIONS.md` — Standing creative & `@seo.bros` Open-and-Close Loops directives
- `config.json` — Live settings (`paused`, `renderer`, `default_format`, `enable_tts`, `visual_theme`, `show_follower_bar`, `max_hashtags`, `custom_cta`)
- `brand-strategy.md` — Brand voice, visual system, and growth playbook
- `learnings.md` — Compounding 3-day experiment log, hypothesis scorecard, and proven/retired tactics
- `viral-patterns.md` — Researched viral Reel hooks & retention patterns (including §7 `@seo.bros` reference)
- `content-queue.json` & `queued_media/` — Pre-planned and pre-rendered HyperFrames Reels ready for promotion
- `metrics-snapshot.json` — Latest 14-day Windsor.ai Instagram Insights snapshot
- `state.json` & `growth-log.md` — Next day counter, post history, and daily metrics tracker
- `cloud/hyperframes_renderer.py`, `cloud/render_assets.py`, `cloud/daily_autopilot.py`, `cloud/sync_insights.py` — Rendering, publishing, and insights scripts
- `hyperframes/` — HeyGen HyperFrames Node project (`package.json`, `package-lock.json`, `hyperframes.json`)
- `.github/workflows/daily-ig-post.yml` & `.github/workflows/sync-insights.yml` — Scheduled GitHub Actions workflows

## 5. Rules for the Next Agent
- Always follow Zapier safety rules (reads are free; confirm before any manual Zapier write action).
- Keep organic growth strictly policy-compliant (no bots, follow/unfollow loops, engagement bait, or photorealistic AI faces).
- Preserve the user's posting schedule (**Mon–Fri 7:00 PM WIB**, **Sat–Sun 4:00 PM WIB**).
- Never print, echo, or commit `WINDSOR_API_KEY` or any credentials to git.
- Keep `show_follower_bar: false` while followers `< 100` and cap hashtags at 3–5 topic-specific tags.

