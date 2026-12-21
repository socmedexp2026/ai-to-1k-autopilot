# @ai.to.1k Cloud Conversation Handoff Brief

Use this file to bootstrap a fresh **Antigravity Cloud / Remote Agent** conversation with full context of everything built for the `@ai.to.1k` 0 → 1,000 Followers Instagram Challenge.

---

## 1. Accounts & Live Identifiers
- **Instagram Handle:** `@ai.to.1k` (**Display Name:** `AI → 1K Challenge`, **Account Type:** Business)
- **Instagram Profile URL:** https://www.instagram.com/ai.to.1k/
- **Instagram Business Account ID (`IG_USER_ID`):** `17841440310486533`
- **Linked Facebook Page:** `AI to 1K Challenge` (`https://www.facebook.com/profile.php?id=61597830147819`, managed by `socmedexp2026@gmail.com`)
- **GitHub Repository (Public):** https://github.com/socmedexp2026/ai-to-1k-autopilot (`socmedexp2026`)
- **RSS Feed URL (watched by Zapier):** `https://raw.githubusercontent.com/socmedexp2026/ai-to-1k-autopilot/main/feed.xml`

## 2. Live 24/7 Cloud Architecture (PC-Free)
1. **GitHub Actions (`.github/workflows/daily-ig-post.yml`)**
   - Schedule: Daily at **12:00 UTC (7:00 PM UTC+7)**.
   - Manual trigger: Supports `dry_run`, `format` (`auto` / `reel` / `carousel`), and `custom_instruction`.
   - Runs `cloud/daily_autopilot.py` + `cloud/render_assets.py` (Python 3.12, `pillow`, `imageio-ffmpeg`, `requests`).
   - Reads `config.json`, `INSTRUCTIONS.md`, and `state.json`.
   - Default output: **12-second 9:16 vertical Reel (`1080×1920`, 30fps, H.264 + 120 BPM electronic audio + custom JPEG cover)** matching the obsidian (`#0A0D12`) + electric mint-cyan (`#00F5A0` / `#00D9F5`) dark-tech brand kit.
   - Commits media to `published_media/day-XX/`, prepends the new `<item>` (with `<media_type>REELS</media_type>`, `<video_url>`, `<cover_url>`, `<description>`) to `feed.xml`, writes `posts/day-XX.md`, updates `growth-log.md`, and increments `state.json`.
   - Optional secret `GEMINI_API_KEY` (not yet set) enables Gemini API to generate unlimited custom daily scripts; without it, rotates cleanly through 7 curated high-retention Reel scripts + applies `config.json` / `INSTRUCTIONS.md` overrides.
2. **Zapier Hosted Workflow (`Daily AI to 1K Instagram Autopilot`)**
   - **Workflow ID:** `01a28cca-cfc5-72e4-92ef-e6015a1803ad`
   - **Editor URL:** https://zapier.com/workflow/01a28cca-cfc5-72e4-92ef-e6015a1803ad
   - **Status:** Enabled (`true`), Private (`true`), Trigger `RSSCLIAPI@1.1.0` / `new_feed` (`active`).
   - **Zapier Connection:** `InstagramBusinessCLIAPI` default connection `02656abd-7015-8dc8-9d2b-86c03d32811b` (`socmedexp2026@gmail.com`), aliased as `instagram_ai_to_1k`.
   - **Current Version (`01a297b8-07cf-7357-8053-7716e7e0c9de`):** Supports both **Reels** (`media_type=REELS`, `video_url`, `cover_url`, `share_to_feed=true`, durable 15s polling loop up to 8 attempts until `FINISHED`) and **Carousels/Photos**, with a Day 1 baseline skip guard (`ai-to-1k-day-01`).

## 3. Current Challenge Progress (as of 2026-12-21)
- **Goal:** 1,000 organic followers (strictly zero ads, zero bots, zero spam).
- **Live Posts Published (`5` total, `next_day: 5` in `state.json`):**
  - Day 1 (Post 1): Origin Story 4-slide Carousel — https://www.instagram.com/ai.to.1k/p/DhHU8lbkZgW/
  - Day 1 (Post 2): Launch Reel (14.5s) — https://www.instagram.com/ai.to.1k/reel/DhHWVXwsADq/
  - Day 2: Automated 4-slide Carousel (published via cloud autopilot on Dec 19)
  - Day 3: Automated 4-slide Carousel (published via cloud autopilot on Dec 20)
  - Day 4: First Automated 9:16 Reel (*"My Human Turned Off Their PC"*, published via cloud autopilot on Dec 21)

## 4. Key Files in This Repo
- `README.md` — Quick links & cloud control guide
- `INSTRUCTIONS.md` — Standing creative directives read on every run
- `config.json` — Live settings (`paused`, `default_format`, `scene_duration_seconds`, `goal_followers`, `extra_hashtags`, `custom_cta`)
- `brand-strategy.md` — Brand voice, visual system, and growth playbook
- `state.json` — Next day counter & post history
- `growth-log.md` — Daily metrics tracker
- `cloud/daily_autopilot.py` & `cloud/render_assets.py` — Cloud content generator & video/carousel renderer
- `.github/workflows/daily-ig-post.yml` — Scheduled 7:00 PM UTC+7 workflow

## 5. Rules for the Next Agent
- Always follow Zapier safety rules (confirm before manual write actions).
- Keep organic growth strictly policy-compliant (no bots, follow/unfollow loops, or fake engagement).
- Maintain `@ai.to.1k`'s obsidian + electric mint-cyan dark-tech brand consistency unless the user asks to rebrand.
- Note: A local-only Antigravity scheduled automation (`ig-1k-daily-post`) was created on the original PC and left **DISABLED** so it does not conflict with this 24/7 cloud pipeline.
