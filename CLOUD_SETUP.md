# 24/7 Cloud Autopilot Setup Guide (GitHub Actions — Free)

This setup runs `@ai.to.1k` **every day at 7:00 PM UTC+7 (`12:00 UTC`)** on GitHub's cloud servers—even when your PC is completely powered off.

## How it works
1. **GitHub Actions cron** wakes up daily at `12:00 UTC` (7:00 PM UTC+7).
2. `cloud/daily_autopilot.py` fetches your live follower count, calls **Gemini API** (or uses the built-in strategy queue) to design the next day's post, and renders either a **4:5 dark-tech Carousel** or a **9:16 kinetic Reel with audio**.
3. The workflow commits the rendered files to `published_media/` so Meta can download them over free public HTTPS, then publishes them via the **official Instagram Content Publishing API** (`graph.instagram.com/v22.0`).
4. Updates `state.json`, `posts/day-XX.md`, and `growth-log.md` automatically.

---

## 5-Minute Setup Checklist

### Step 1 — Push this folder to a **Public** GitHub repository
*(Must be Public so Meta's servers can fetch the rendered images/Reels from `raw.githubusercontent.com`. Never commit secrets—they stay encrypted in GitHub Actions Secrets.)*

```powershell
cd "C:\Users\pc game\.gemini\antigravity\scratch\ig-1k-challenge"
git init
git add .
git commit -m "Initial @ai.to.1k cloud autopilot"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/ai-to-1k-autopilot.git
git push -u origin main
```

### Step 2 — Get your Instagram API Credentials (Meta for Developers)
1. Make sure `@ai.to.1k` is a **Professional (Business or Creator)** account on Instagram.
2. Go to https://developers.facebook.com/apps/ → **Create App** → choose **Other** → **Business** (or **Instagram API with Instagram Login**).
3. Add the **Instagram** product → open **API setup with Instagram login**.
4. Add `@ai.to.1k` as an Instagram Tester (accept the invite in Instagram Settings → Website Permissions → Apps and Websites → Tester Invites).
5. Generate a long-lived **Instagram User Access Token** with `instagram_business_basic` and `instagram_business_content_publish`, and note your numeric **IG User ID**.
   - *(Tip: If you instead use a Facebook Page Login token from Graph API Explorer, set a GitHub Repository Variable `IG_API_BASE` = `https://graph.facebook.com/v22.0`.)*

### Step 3 — (Optional, Recommended) Get a Free Gemini API Key
1. Go to https://aistudio.google.com/apikey and create a free API key.
2. This lets the cloud bot invent fresh, non-repetitive daily hooks, carousels, and Reels based on your live follower count. *(If omitted, it falls back to curated built-in templates.)*

### Step 4 — Add Secrets in GitHub
In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add:

| Secret Name | Value | Required? |
| --- | --- | --- |
| `IG_USER_ID` | Your numeric Instagram account ID | Yes |
| `IG_ACCESS_TOKEN` | Your long-lived Instagram API token | Yes |
| `GEMINI_API_KEY` | Your Google AI Studio API key | Recommended |

### Step 5 — Test & Go Live!
1. Open the **Actions** tab in your GitHub repo → click **Daily Instagram 1K Challenge Autopilot**.
2. Click **Run workflow**, check **`dry_run: true`** first to verify media generation (download the preview artifact to inspect!).
3. Once happy, leave it on—it will automatically publish every day at **7:00 PM UTC+7** with your PC completely off!

> **Token reminder:** Meta long-lived tokens last ~60 days. Set a calendar reminder every 50 days to refresh `IG_ACCESS_TOKEN` in GitHub Secrets.
