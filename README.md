# AI → 1K Challenge (`@ai.to.1k`) — 24/7 Cloud Control Center

Everything for `@ai.to.1k` lives **100% in the cloud**—you do **not** need the original PC to run, edit, pause, or update it.

## Quick Links (Manage from Any PC or Phone)
- **Live Instagram:** https://www.instagram.com/ai.to.1k/
- **Edit AI Instructions in Browser:** [INSTRUCTIONS.md](INSTRUCTIONS.md) *(click the pencil icon to steer tone/topics)*
- **Edit Settings / Pause / Format:** [config.json](config.json) *(change `paused`, `default_format`, `scene_duration_seconds`, `extra_hashtags`, `custom_cta`)*
- **Run a Custom Post Now:** https://github.com/socmedexp2026/ai-to-1k-autopilot/actions → **Daily Instagram 1K Challenge Autopilot** → **Run workflow** *(type any `custom_instruction`)*
- **Daily Growth Log:** [growth-log.md](growth-log.md)
- **Zapier Publisher Workflow:** https://zapier.com/workflow/01a28cca-cfc5-72e4-92ef-e6015a1803ad *(Workflow ID: `01a28cca-cfc5-72e4-92ef-e6015a1803ad`, IG Business ID: `17841440310486533`)*

## How the Cloud Pipeline Works
1. **GitHub Actions** (`.github/workflows/daily-ig-post.yml`) runs every **weekday at 12:00 UTC (7:00 PM WIB)** and every **weekend at 09:00 UTC (4:00 PM WIB)**.
2. `cloud/daily_autopilot.py` reads `config.json`, `INSTRUCTIONS.md`, and `state.json`, renders a 9:16 vertical Reel with 120 BPM audio (or a 4:5 Carousel), commits the media to `published_media/`, and prepends the item to `feed.xml`.
3. **Zapier** (`Daily AI to 1K Instagram Autopilot`) detects the new item in `feed.xml`, uploads the Reel + custom cover to Meta Graph API, polls until Meta finishes transcoding, and publishes it to `@ai.to.1k`.

## Using Antigravity from a Different PC
On any other computer:
1. Open Antigravity (signed into your same account, with the **Zapier** plugin installed and connected).
2. Tell Antigravity:
   > *"Clone `https://github.com/socmedexp2026/ai-to-1k-autopilot.git` and update my `@ai.to.1k` Instagram autopilot to..."*
3. Everything—brand strategy, scripts, state, Zapier workflow ID, and post history—is already stored in this repo and on Zapier's servers.

## Optional: Enable Unlimited Fresh AI-Written Daily Scripts
Add a free `GEMINI_API_KEY` from https://aistudio.google.com/apikey under **Settings → Secrets and variables → Actions** in this GitHub repository. Without it, the autopilot cycles cleanly through the 7 built-in high-retention Reel scripts (and applies your `INSTRUCTIONS.md` / `custom_instruction` overrides).
