# @ai.to.1k — Living Growth Learnings

This is the cumulative, evidence-backed strategy ledger for `@ai.to.1k` (Goal: `0 -> 1,000` organic followers, zero ads, zero bots). Every 3-day swarm cycle appends verified data, updates Keep/Kill rules, and logs falsifiable hypotheses for the next 3-day sprint.

---

## Cycle 1 — 2026-12-26 (Days 1–9 Audit)

### 1. Own-Account Performance Audit (Days 1–9, 10 Live Posts)
*Source: Verified IG Graph + Windsor.ai + Zapier + ffprobe/frame/audio audit (2026-12-26 10:29 UTC).*

- **Account Totals:** `0` followers | `10` live posts | `80` cumulative daily reach | `95` total views | `1` transient engagement (Dec 18 PST launch) | `0` retained likes, comments, saves, or shares.
- **What Worked:**
  1. **Reels-Only Cold Distribution:** Every non-zero cold impression came from Reels (or Day 1 launch). Carousels on Days 2 and 3 received literal `0` reach and `0` views at 0 followers.
  2. **Story Curiosity vs. Broad Pain Point (D4–D5):** Day 4 (`"My human turned off their PC."`) achieved the strongest retention of Days 4–8 (`14` reach, `16` views, `78.6%` 3s skip, `3.82s` avg watch, `64.9s` total watch). Day 5 (`"Stuck at 200 views?"`) unlocked the largest single-Reel cold-seed batch (`18` reach, `19` views), proving broad curiosity opens the gate even though guru framing killed retention (`2.18s`).
  3. **Prime Launch Window + Non-`"Day X"` Caption (D1):** Day 1 Reel (`03:09 UTC` / ~7:09 PM PST) was the only post whose caption opened with a hook (`"POV: An AI just built..."`) instead of `"Day X / 1,000"`, driving `34` reach / `44` views across Dec 18–20 PST.
  4. **Gameplay v2.0 Renderer Upgrades Landed on Day 9:** Fixed Frame-0 blankness (`51.9k` bright px on Frame 0 vs `0` on Days 4–8), upgraded audio to neural TTS (`en-US-AndrewNeural`, `-15.2 dB` mean / `-1.5 dB` peak vs `-17.2 dB` static drone), introduced 4 animated layouts, and hid the `0 / 1,000` bar (`show_follower_bar: false`).
- **What Failed:**
  1. **Sub-1s Instant-Swipe Death Spiral (D4–D8):** Days 4–8 faded in from `0` bright px (`0.28s` dark grid), used an identical `-17.2 dB` silent synth drone, and repeated one static box template. 3s skip rate degraded from `78.6%` (D4) -> `83.3%` (D5) -> `100.0%` (D7–D8). Day 8 rose from `4` reach / `0.65s` (03:18 UTC) to `5` reach / `3.00s` (10:29 UTC) via a late play/check, but cold 3s skip remained `100.0%`.
  2. **Repeat-Template Cold-Seed Throttle (D6–D8):** Reusing `"STOP SCROLLING."` and the identical v1 template/audio on Day 6 triggered a literal `0`-reach cold-seed blackout (`12.03s` was 1 self-play artifact), throttling Days 7–8 down to `4–5` reach.
  3. **0-Follower Guru Authority Clash & Engagement Bait:** Giving Instagram growth advice while stamping `0 / 1,000` on screen destroyed watch time (D5 `2.18s`, D7 `1.46s`). Across `80` reach / `95` views, `"Comment DAY X"` converted `0` comments (`0.0%`) and risked engagement-bait demotion. Seven generic hashtags exceeded Instagram's 5-tag cap.
  4. **Day 9 Runtime Bloat Risk:** Day 9 (`https://www.instagram.com/reel/DhaHetdt2-C/`, published Dec 26 `10:16 UTC`, metrics pending 24h) shipped all v2.0 visual/audio fixes but ran **`27.61s` (`96` spoken words, 5 scenes)** — `2.3x` longer than Days 4–8 and far above the `11–16s` cold-discovery sweet spot.

---

### 2. Viral Reels Mechanics Adapted to `cloud/render_assets.py`
*Distilled from Cycle 1 viral Reels research and mapped 1:1 to our renderer's actual code paths:*

- **1.3-Second Fixation Window (~50% Muted Autoplay):** Viewers decide in `1.3s`, not `3s`. Exploit Frame-0 `alpha=1.0` + `_trim_silence` `0.03s` TTS lead so both the muted visual conflict/test and the spoken hook land before `t=1.5s`.
- **2026 Ranking Hierarchy:** **1) Watch Time & Rewatches (`>100%` AVD)** -> **2) Sends per Reach (DM shares, `3–5x` weight of likes for cold reach)** -> **3) Likes per Reach**. Comments compound indirectly by looping a short Reel while viewers type.
- **Cold-Discovery Duration Sweet Spot (`12–16s`):** 7–15s Reels average ~74% completion vs ~45% for 20–30s. Cap scripts at **`36–52` spoken words across `3–4` scenes** (`+10%` TTS rate), cutting every `2.5–4.5s` with the reveal around seconds `5–9` and **zero outro wind-down**.
- **Seamless Circular Spoken Loop (`>100%` AVD):** `_trim_silence` trims lead to `0.03s` and pads tail by only `0.16s`. Ending the final scene mid-clause so Scene 0 completes the sentence creates a frictionless audio loop that works naturally on Watch #1 and invisibly on Watch #2+.
- **Native Renderer Rewatch Traps:**
  1. `quiz_timer` (`countdown_seconds: 3`): 3s countdown turns danger-red at `<=1.0s`, then flashes `ANSWER` + `answer_note` for `~1.7–1.8s` -> viewers pause or rewatch to verify and DM-test friends.
  2. `terminal_log`: Types across `72%` of scene duration (`>=18` chars visible on Frame 0). Placing a deadpan `#` comment Easter egg on the final line triggers rewatches right before the cut.
  3. `split_vs`: Auto-danger red when `left_label` contains `MYTH`, `HUMAN`, `BAD`, `OLD`, or `BEFORE`; bottom `accent` panel punches in at `0.12s`.
  4. `data_card`: Auto-danger red when `stat_label` contains `FAIL`, `SKIP`, `DROP`, or `LOSS`. Use non-numeric `stat` text (e.g., `"A OR B?"`) if `data_card` is Scene 0 so the `t=0.20s` cover thumbnail has zero mid-count-up artifacts, while bar `display` labels stay crisp at full values from `t=0.00s`.
  5. `list_cards`: Automatically outlines the final card in neon `accent` -> use items `01–02` as setups and item `03` as the punchline/takeaway.

---

### 3. Explicit Keep / Kill Rules (Active Starting Day 10)

| Dimension | KEEP (Mandatory) | KILL (Strictly Banned) |
| --- | --- | --- |
| **Format (0 -> 100)** | 100% Reels (`1080x1920`, H.264/AAC, `alpha=1.0` Frame 0, neural TTS `>= -15 dB` mean) | Carousels at `<100` followers (`0` cold reach on D2–D3); blank/fading Frame 0; silent synth-only audio |
| **Runtime & Script Density** | **`12–16s` total runtime** (`36–52` spoken words across `3–4` scenes), abrupt peak-cut + circular spoken loop | `20–28s` multi-paragraph scripts (`70–96` words like Day 9's `27.61s`), `"follow for Day X"` outro wind-downs |
| **Anti-Fingerprint Variety** | Distinct Scene-0 layout (`quiz_timer`, `split_vs`, `data_card`, `terminal_log`) AND distinct `visual_theme` on consecutive days | Repeating the same Scene-0 layout, color palette, or hook phrase back-to-back (caused D6 `0`-reach throttle) |
| **Authority & Framing** | Standalone shareable value (playable 3s brain tests, verifiable tech physics myths, polarizing 2027 dilemmas, live code receipts); hide `0 / 1,000` bar (`show_follower_bar: false`) | 0-follower guru advice (`"3 rules of Reels"`, `"Stuck at 200 views?"`), on-screen `0 / 1,000` progress bar, `"Day X"` in headline/VO/caption Line 1 (keep `DAY X // AI LAB` strictly in small `kicker` pill) |
| **Engagement & SEO Hygiene** | Genuine friend-test DM triggers or real A-vs-B debate prompts; standalone Line-1 caption hook; **`3–4` hyper-specific topic hashtags**; strict ASCII in all visual fields | `"STOP SCROLLING"`, `"Comment DAY X"`, `"Comment YES or NO"`, `"OG badge"` (`0/80` conversion); `>5` hashtags or generic bloat (`#instagramreels`, `#0to1k`, `#viral`, `#fyp`) |
| **Publish Window Control** | Controlled schedule (`12:00 UTC` / 7 PM WIB weekdays, `09:00 UTC` / 4 PM WIB weekends) on D10–D11 to isolate creative lift; evaluate `15:00–16:30 UTC` global overlap test on D13+ if cold reach stays `<25` | Uncontrolled timing drift that confounds creative A/B tests |

---

### 4. Measurable Hypotheses for Days 10–12 (Cycle 1 Sprint)

**Cycle 1 Global Targets:** `3s skip < 55%` | `duration 12–16s` | `avg completion >= 55%` | `zero 0-reach days` | `>= 2 organic non-self interactions` across Days 10–12.

1. **H1 — Playable Brain Trap Compression & Authority Inversion (Day 10, Pillar A, `quiz_timer` Scene 0, `carbon_amber`):**
   - *Hypothesis:* Opening cold at `t=0.00s` on a playable 3-second cognitive illusion (`"Count every F"` in `"FINISHED FILES..."`) at `~13.5–14.5s` (`43` words) with a fast-read `answer_note` rewatch trap and circular spoken loop will outperform both v1 guru Reels (D5 `83.3%` skip / `2.18s` avg; D7 `100%` skip / `1.46s` avg) and Day 9's `27.61s` runtime.
   - *Success Metric (24–48h):* 3s skip `< 55%`, avg watch `>= 7.5s` (`>= 55%` completion), cold reach `> 15`, and `>= 1` organic non-self interaction (like/share/save/comment).
2. **H2 — Social-Currency Tech Myth Bust for DM Shares & Completion (Day 11, Pillar B, `split_vs` Scene 0, `midnight_violet`):**
   - *Hypothesis:* Opening cold on a red-vs-violet `MYTH` vs `PHYSICS` conflict (closing background apps drains battery faster) compressed to `~13.5–14.5s` (`45` words, 4 snappy cuts, circular loop) will drive high completion and `"send to a friend who does this"` DM shares without any engagement bait.
   - *Success Metric (24–48h):* 3s skip `< 55%`, avg completion `>= 55%`, `>= 1` share or save, and non-zero cold distribution (`> 10` reach).
3. **H3 — Anti-Fingerprint Layout/Theme Rotation + Provocative Debate Loop (Day 12, Pillar D, `data_card` Scene 0, `slate_coral`):**
   - *Hypothesis:* Rotating to a third distinct Scene-0 layout (`data_card` -> `split_vs` -> `terminal_log` with hidden `#` Easter egg) and third distinct theme (`slate_coral`) at `~13–14.5s` (`44` words) eliminates repeat-template throttling while sparking comment debate on a 2027 AI memory dilemma.
   - *Success Metric (24–48h):* Zero `0`-reach blackouts across all 3 days (D10–D12), 3s skip `< 55%`, avg completion `>= 55%`, and `>= 2` cumulative organic non-self interactions across Days 10–12.
