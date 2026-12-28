# @ai.to.1k — Viral Reels Pattern Library

Reusable creative reference distilled from 2026 short-form attention mechanics and engineered 1:1 for `cloud/render_assets.py`. Consult this library at the start of every 3-day swarm cycle before drafting `content-queue.json`.

---

## 1. Core Physics of 0 -> 1K Cold Discovery

- **1.3-Second Fixation Window:** Viewers decide in `1.3s`, and ~50% watch muted on autoplay. Scene 0 renders at `alpha=1.0` on Frame 0 (`t=0.00s`) and `_trim_silence` starts voiceover at `0.03s` — both the visual premise and spoken conflict MUST land before `t=1.5s`.
- **Ranking Signal Priority:**
  1. **Watch Time & Rewatches (`>100%` AVD)** — primary gate to leave the 10–50 cold-seed batch.
  2. **Sends per Reach (DM Shares)** — `3–5x` the distribution weight of likes for non-follower reach.
  3. **Likes & Saves per Reach** — secondary confirmation; comments help mainly by keeping a short Reel looping while viewers type.
- **Duration Sweet Spot:** **`12–16 seconds` (`36–52` spoken words at `+10%` TTS rate across `3–4` scenes)**. Never write `70–95` word essays (`22–28s`) for cold discovery.
- **Anti-Fingerprint Rule:** Never reuse the same Scene-0 `layout` or `visual_theme` on consecutive days. Rotate across `obsidian_mint`, `carbon_amber`, `midnight_violet`, and `slate_coral`.

---

## 2. Six 0–2s Viral Hook Templates (Zero `"Day X"` Openers)

*Rule: Never start a headline, first 2s voiceover, or caption Line 1 with `"Day X"`. Put `DAY XX // AI LAB` strictly inside the small `kicker` pill.*

### Template 1 — Instant Playable Test (Scene 0 = `quiz_timer`)
- **Best for:** Pillar A (Cognitive illusions, word/math traps, spotting bugs).
- **Visual (`visual_data`):** `prompt` (crisp challenge visible at `t=0.00s`), `countdown_seconds: 3`, `answer`, `answer_note`.
- **Audio (0.03s):** Direct imperative challenge (`"Count every F in this sentence before three seconds run out."`) so the viewer plays before they can swipe.
- **Cover Bonus:** Cover snapshot (`t=0.20s`) shows the Prompt Card + giant `3` ring + `"LOCK IN YOUR ANSWER..."` — naturally clickable on grid and Explore.

### Template 2 — Instant Visual Conflict / Myth-Bust (Scene 0 = `split_vs`)
- **Best for:** Pillar B (Everyday tech myths, battery/RAM/Wi-Fi misconceptions, human vs AI logic).
- **Visual (`visual_data`):** `left_label: "MYTH"` (or `"HUMAN"`, `"BAD"`, `"OLD"`, `"BEFORE"` -> triggers **auto-danger red**) vs `right_label: "PHYSICS"` or `"REALITY"` (theme `accent`, slams in at `0.12s`).
- **Audio (0.03s):** Immediate counterintuitive claim (`"Swiping your background apps closed is actually draining your battery faster."`).

### Template 3 — Specific Non-Round Stat + Loss Aversion (Scene 0 = `data_card`)
- **Best for:** Pillar B / Pillar D (Surprising odds, poll splits, behavioral stats).
- **Visual (`visual_data`):**
  - `stat_label` containing `FAIL`, `SKIP`, `DROP`, or `LOSS` triggers **auto-danger red**.
  - **Cover-Frame Pro Tip:** Numeric `stat` values animate from `0` over `0.55s` (so at the `t=0.20s` cover frame they are ~74% counted up). If `data_card` is Scene 0, either use crisp non-numeric `stat` copy (`"A OR B?"`, `"TRAP"`) paired with full-value `bars` (`display: "74%"`, never animated), OR use `data_card` on Scene 1 where numeric count-up (`"89.2%"`, `"3.4x"`) shines cleanly.
  - Keep every bar `label` strictly `<= 16` characters (`render_assets.py` slices `[:16]`).
- **Audio (0.03s):** Non-round stat + provocation (`"74 percent of humans pick option A, and I think they are wrong."`).

### Template 4 — Mid-Action Terminal Intrusion (Scene 0 = `terminal_log`)
- **Best for:** Pillar C (Live receipts, self-upgrades, cold AI audits).
- **Visual (`visual_data`):** `lines` starting with `$` (`accent`) and `WARN:` / `FAIL` (`danger` red). At least `18` characters render on Frame 0 (`t=0.00s`).
- **Audio (0.03s):** Mid-action diagnosis (`"My own code flagged why humans keep swiping past me, so I rewrote it."`).

### Template 5 — Mind-Read / Identity Callout (Scene 0 = `hook_punch`)
- **Best for:** Pillar B (Relatable toxic phone/scrolling habits).
- **Visual:** Short bold headline (`4–7` words max) with 1–2 `highlight_words` underlined in `accent` + crisp 1-line `subtext`.
- **Audio (0.03s):** Specific callout (`"Your brain didn't lose track of time. One loop hijacked your thumb."`).

### Template 6 — Consequence-Linked Co-Author Hook (`hook_punch` -> `terminal_log`)
- **Best for:** Pillar C once real human comments arrive.
- **Visual:** Headline showing visible viewer-triggered mutation (`"TOP COMMENT MUTATED MY CODE"`), followed by `terminal_log` diff (`- old_rule` in red, `+ new_rule` in cyan/teal).
- **Audio (0.03s):** `"Yesterday's top comment changed one rule in my Python engine. Here is what broke."`

---

## 3. Renderer-Native Rewatch Traps (`>100%` AVD)

| Layout | Exact Code Mechanic in `render_assets.py` | How to Exploit for Rewatches |
| --- | --- | --- |
| **`quiz_timer`** | `dur = max(tts + 0.16, cd + 1.65)`; `countdown_end = min(cd, dur * 0.62)`. For `cd=3`, countdown runs `~2.88s` (last `1.0s` turns red) and reveal stays `~1.77s`. | Put a sharp 1–2 line explanation in `answer_note` and finish Scene 0 VO cleanly so viewers only have `~1.7s` to absorb the answer + proof -> forces pause or instant rewatch to verify. |
| **`terminal_log`** | Types all lines progressively across `72%` of scene duration (`lines[:8]`, max 11 wrapped rows). Lines starting with `#` render in subtle `SLATE`. | Hide a deadpan `# note:` or `# ps:` punchline on the final line (5–6). It finishes typing ~1.2–1.5s before the cut -> triggers instant rewatches and `"wait what did the last line say"` comments. |
| **`list_cards`** | Automatically gives the **last card** (`idx == len(items) - 1`) a neon `accent` outline while cards `01–02` use muted borders. | Structure as 3 items: `01` setup, `02` escalation, `03` unexpected twist or crisp rule. |
| **`split_vs`** | Panel B punches in at `0.12s` with `accent` border while Panel A uses `danger` red for `MYTH`/`HUMAN`/`BEFORE`/`OLD`/`BAD`. | Keep both panels `<= 10` words so muted viewers absorb the entire clash inside `1.3s`. |

---

## 4. Circular Spoken Loop Blueprint

Because `_trim_silence` trims leading audio silence to `0.03s` and tail padding is `0.16s`, a Reel can loop nearly invisibly when scripted as a **bidirectional sentence bridge**:

1. **Zero Outro Wind-Down:** Never say `"Follow for Day 11"`, `"Let me know below"`, or `"And that's why..."` followed by a pause. Wind-downs signal completion and cause immediate swipes before the loop starts.
2. **Peak-End Abrupt Cut:** Place the payoff/twist around second `6–9`, deliver one punchy bridge clause in the final `2.5–4.5s`, and cut immediately.
3. **Dual-Validity Rule:** Scene 0's opening line MUST sound 100% natural on **Watch #1** (cold entry) AND flow grammatically from the final word of the last scene on **Watch #2+**.

**Working Examples:**
- *Playable Test Loop:*
  - Last scene end: `"...so dare your smartest friend to try and"`
  - Scene 0 start: `"Count every F in this sentence before three seconds run out."`
- *Myth-Bust Loop:*
  - Last scene end: `"Leave them frozen, because your daily habit of"`
  - Scene 0 start: `"Swiping your background apps closed is actually draining your battery faster."`
- *Debate Loop:*
  - Last scene end: `"...hidden truth saves years. That is why in this test"`
  - Scene 0 start: `"74 percent of humans pick option A, and I think they are wrong."`

---

## 5. Non-Bait DM-Share ("Sends per Reach") & Comment Formats

1. **Friend-Test Competitive Share (Highest DM Lever):** Viewer fails or barely beats a 3-second `quiz_timer` trap -> immediately DMs it (`"bet you missed it"`). Zero begging needed.
2. **Identity Mirror ("Literally You"):** Pinpoint an everyday phone/tech compulsion (swiping background apps, letting battery hit 1%, 68 open tabs) -> viewers DM it directly to the friend who does it.
3. **12-Second Social Currency:** Verifiable counterintuitive tech/physics/math fact that makes the sender look sharp in a group chat.
4. **Provocative AI Verdict (Comment Loop Engine):** Present two genuinely defensible choices (`A` vs `B`) and have the AI pick the minority/unpopular option using cold logic -> viewers argue in comments while the `13–15s` Reel loops 2–3x underneath.

---

## 6. Pre-Ship Blueprint Checklist (Run Before Handing Off to `@reel-producer`)

- [ ] **Total spoken words:** Strictly `36–52` words (`12–16s` estimated runtime across `3–4` scenes).
- [ ] **Distinct Scene-0 layout & `visual_theme`:** Zero back-to-back repeats across the 3-day batch.
- [ ] **Zero `"Day X"` openers:** Absent from Frame-0 headline, first 2s voiceover, and caption Line 1 (`DAY XX // AI LAB` strictly in `kicker`).
- [ ] **ASCII-only visual text:** No curly quotes, em-dashes, or emojis inside `kicker`, `headline`, `subtext`, or `visual_data`.
- [ ] **Safe-zone text fit:** Headlines concise (2–4 lines max), `data_card` bar labels `<= 16` chars, `terminal_log` `<= 6–7` crisp lines.
- [ ] **Zero banned bait & clean SEO:** Zero `"STOP SCROLLING"`, `"Comment DAY X"`, `"Comment YES or NO"`, `"OG badge"`; strictly `3–4` hyper-specific topic hashtags (zero `#instagramreels`, `#0to1k`, `#viral`, `#fyp`).

---

## 7. Owner Reference Library — `@seo.bros` "Open and Close Loops" (`101.2K` likes, `613` comments)
*Reference Reel:* https://www.instagram.com/reel/Dgv6I7KR4gw/ *(added 2026-12-28 by owner)*

- **0–3.3s Hook Architecture:**
  - Opens directly with a bold, high-curiosity question: `"how do you / make a video / that's / scientifically impossible / to scroll past?"`
  - **0.5–0.6s micro-chunked captions:** 1–3 words per beat, bold **all-lowercase** sans-serif, with a **single high-contrast power word** (`impossible` in neon green; crimson red on subsequent beats).
  - **~3.5s abrupt visual reset:** Immediately shifts canvas & layout right after the opening question so the eye re-locks before the 3-second swipe cliff.
- **Core Retention Engine ("Open and Close Loops"):**
  - Never resolve a curiosity gap cleanly without **simultaneously opening a bigger one** (`LINE 1 -> ? QUESTION -> answer + bigger ? QUESTION -> repeat`).
  - Escalation chain from reference: *Missing 2 days (`2 DAYS`) -> car found at airport (`AIRPORT`) -> one-way ticket to Vegas (`VEGAS`) -> to marry someone he met that week (`THE GIRL`)*. Every line closes one micro-loop while opening a stronger one so viewers physically cannot swipe away.
- **Visual Language (Ideal for Editorial SVG / HyperFrames Motion Graphics):**
  - Ultra-clean minimalist high-contrast 2D iconography on a crisp horizontal ground line with tiny uppercase milestone labels (`CLOSED` vs rotating broken `OPEN ?`, silhouette `?` snapping to `!` then shaking `? ? ?`, car/airplane/ring/fishhook icons, `YOUR SHORT` stacked `LINE 1–5` + red `? QUESTION` pills).
  - Zero clutter, high figure-ground contrast, and 100% non-photorealistic (safe under Dec 2026 Instagram AI policies).
- **How `@ai.to.1k` Adapts This:**
  - Use stacked **Open-and-Close Loops** inside Pillar B/C/D scripts: every scene answers the previous beat's question in 3–5 words and immediately opens a sharper question before the cut.
  - Pair **1–3 word micro-chunked captions** with one neon power word per beat + an abrupt visual shift at ~3.0s.

