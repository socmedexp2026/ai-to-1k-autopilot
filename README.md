# AI → 1K Challenge (`@ai.to.1k`) — 24/7 Cloud Control Center

Everything for `@ai.to.1k` lives **100% in the cloud**—you do **not** need a local PC to run, edit, pause, learn, or publish.

## Quick Links (Manage from Any PC or Phone)
- **GitHub Repository:** https://github.com/socmedexp2026/ai-to-1k-autopilot
- **Live Instagram:** https://www.instagram.com/ai.to.1k/
- **Edit AI Instructions in Browser:** [INSTRUCTIONS.md](INSTRUCTIONS.md) *(creative rules, hooks, `@seo.bros` Open-and-Close Loops directives)*
- **Edit Settings / Pause / Renderer:** [config.json](config.json) *(change `paused`, `renderer`, `default_format`, `enable_tts`, `visual_theme`, `show_follower_bar`, `max_hashtags`, `custom_cta`)*
- **GitHub Actions Workflows:** https://github.com/socmedexp2026/ai-to-1k-autopilot/actions
  - **Daily Instagram 1K Challenge Autopilot** (`.github/workflows/daily-ig-post.yml`) — publishes daily; supports manual `Run workflow` with `custom_instruction` or `dry_run`
  - **Sync Instagram Insights Snapshot** (`.github/workflows/sync-insights.yml`) — syncs 14-day Windsor.ai Instagram Insights every 3 days into [metrics-snapshot.json](metrics-snapshot.json)
- **Compounding Learning & Content Queue:** [learnings.md](learnings.md) · [viral-patterns.md](viral-patterns.md) · [content-queue.json](content-queue.json) · [growth-log.md](growth-log.md)
- **Zapier Publisher Workflow:** https://zapier.com/workflow/01a28cca-cfc5-72e4-92ef-e6015a1803ad *(Workflow ID: `01a28cca-cfc5-72e4-92ef-e6015a1803ad`, IG Business ID: `17841440310486533`)*
- **Cloud Handoff Brief:** [CLOUD_HANDOFF.md](CLOUD_HANDOFF.md)

## How the Cloud Pipeline Works
1. **Daily Publishing (`.github/workflows/daily-ig-post.yml`)** runs every **weekday at 12:00 UTC (7:00 PM WIB)** and every **weekend at 09:00 UTC (4:00 PM WIB)**.
2. **3-Tier Reel Promotion & HyperFrames Renderer (`cloud/daily_autopilot.py`, `cloud/render_assets.py`, `cloud/hyperframes_renderer.py`, `hyperframes/`):**
   - **Tier 1:** Promotes pre-rendered, verified HyperFrames Reels directly from `queued_media/day-XX/` with zero re-render.
   - **Tier 2:** Renders queued blueprints from `content-queue.json` using **HeyGen HyperFrames** (HTML/CSS/SVG + GSAP → `1080×1920` 30fps MP4, `edge-tts` neural voiceover with offline `piper-tts` fallback, `-13 LUFS` audio mix, automatic Pillow fallback if needed).
   - **Tier 3:** Generates fresh scripts via `GEMINI_API_KEY` / GitHub Models or the 24-script 4-pillar bank.
   - Commits media to `published_media/day-XX/`, prepends the `<item>` to [feed.xml](feed.xml), writes `posts/day-XX.md`, updates [growth-log.md](growth-log.md) and [state.json](state.json).
3. **Zapier (`Daily AI to 1K Instagram Autopilot`)** watches `feed.xml`, uploads the Reel + custom cover to Meta Graph API, polls until transcoding finishes, and publishes to `@ai.to.1k`.
4. **3-Day Autonomous Learning Loop:**
   - `.github/workflows/sync-insights.yml` runs every 3 days at **02:00 UTC (9:00 AM WIB)** using the encrypted `WINDSOR_API_KEY` GitHub Actions secret to pull Reach, Views, 3s Skip Rate, Avg Watch Time, Saves, and Shares into [metrics-snapshot.json](metrics-snapshot.json).
   - An Antigravity scheduled 4-agent swarm runs every 3 days at **10:00 AM WIB** (`0 10 */3 * *`, `Asia/Jakarta`), grades prior hypotheses in [learnings.md](learnings.md), researches new viral hooks into [viral-patterns.md](viral-patterns.md), and pre-renders the next 3 days of HyperFrames Reels into `queued_media/`.

## Using Antigravity from Any PC or Conversation
This repository is attached to the **AI to 1K Autopilot** Antigravity Project, so any new conversation in that project automatically clones `socmedexp2026/ai-to-1k-autopilot`. On any other machine or fresh chat:
1. Open Antigravity with **GitHub** and **Zapier** connected.
2. Read [CLOUD_HANDOFF.md](CLOUD_HANDOFF.md), [learnings.md](learnings.md), [state.json](state.json), and [config.json](config.json).

## GitHub Actions Secrets
Configured under **Settings → Secrets and variables → Actions**:
- `WINDSOR_API_KEY` *(configured)* — Windsor.ai Instagram Insights connector for `sync-insights.yml`.
- `GEMINI_API_KEY` *(optional)* — Google AI Studio key for Tier 3 script generation (falls back to GitHub Models / 24-script bank).

