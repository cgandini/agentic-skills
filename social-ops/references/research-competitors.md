# Stage 1a: Competitor method

Load when running stage 1, or when the owner asks about competitors, outliers, patterns or competitor ads. Stage 1 also loads `research-audience.md`. Read `safety.md` rules 11 to 16 first.

**Goal:** per brand, find angles that work for others, separate pattern from fluke, and turn the survivors into at most 5 test briefs. **Never clone.** The output is a mechanism applied to the brand's own facts.

**Inputs:** `brands/<slug>/competitors.json`, `learnings.md`, `pillars.md`, previous weeks' `research/` snapshots.
**Outputs:** `weeks/<W>/research/<slug>/` (raw snapshots, `outliers.json`, post breakdowns) and the competitor section of `digest.md`.

Every number below marked **(heuristic)** is a working threshold chosen by judgment, not a validated result. Say so wherever you report a conclusion that rests on one.

## Method

### 1. The set (review every quarter)
- Per company brand: 5 direct, 3 aspirational, 3 from an adjacent market, 3 from other languages. For a personal brand: 8 people in the same field who post in the brand's language.
- Drop any account with fewer than 12 posts in the last 90 days.
- If `competitors.json` was last modified more than 90 days ago, add "refresh the competitor set" to the digest. Changing the set is proposed to the owner, not done silently.

### 2. Collect weekly
- Only posts **7 days old or more**, so the numbers have settled.
- Sources and what each gives (all logged-out; see `safety.md`):

| Source | Gives | How | Status |
|---|---|---|---|
| Instagram Business Discovery | followers, likes, comments, views of professional accounts; no reach or saves | official API, brand's own token | safe |
| YouTube Data API | views, likes, comments | official API | grey: do not keep stats beyond 30 days |
| TikTok Commercial Content API | EU ads: dates, reach, advertiser | application required; eligibility unconfirmed | safe if granted |
| Meta Ad Library | creatives, dates, platforms | web, logged-out | grey if automated: low volume, or ask the owner to paste |
| TikTok Top Ads, Google Ads Transparency | featured ads | web | human or very light |
| LinkedIn Ad Library | ads by keyword | web | **human only**; never automate |
| Cookie-less public scraper (for example Apify) | public posts and comments | no session, no owner token | grey |
| Paid trackers (Sandcastles, Socialinsider) | outliers, multi-network tracking | MCP | unconfirmed; only if the owner has chosen one |

- Save every raw pull as a snapshot in `weeks/<W>/research/<slug>/`. Conclusions must be traceable to a snapshot.
- If a source cannot be collected within the rules, write "not collected: <source>, <reason>" in the digest. A hole in the data is reported, never filled.
- `scripts/outliers.mjs` defines the `posts.json` input format; read its usage before writing the file. There is no collector script: collection is done by the agent with the sources above.

### 3. Outlier score
- Metric: **views for video; likes + 3 x comments for everything else.**
- Baseline: the **median of up to 20 previous posts of the same account and the same format, excluding paid posts. Minimum 8 posts**; fewer and the account is not scored.
- `outlier = metric / baseline`.
- **Flag a post if `outlier >= 3` and robust z >= 2 (heuristic)**, with `z = (ln m - median(ln m)) / (1.4826 x MAD(ln m))`.
- Run `node scripts/outliers.mjs <posts.json> --min-baseline 8`. Do not compute z by hand; the script owns the zero-value handling.

### 4. Discard paid and collab posts
- Search the ad libraries for the same creative with a start date within +-7 days of the post. A platform's `view_count` mixes paid and organic reach, so a match makes the post paid.
- Also discard: collabs and co-authored posts, giveaways, trending-audio spikes.
- Record the evidence for each discard in the breakdown (field 3).

### 5. Tag each surviving outlier
Fill `templates/post-breakdown.md` (ten fields). You usually cannot watch a video; work from the caption, on-screen text, transcript, thumbnail and top comments, and write "not observed" for what you could not see. Never invent a frame or a line.

Add the **counterfactual test** to the tags (adapted from viral-reverse-engineering). For each layer (hook, emotional or share driver, format and packaging, topic and angle, CTA, distribution factors), ask: **"Remove this. Would it still pop?"**
- `DRIVER`: the post collapses without it. Usually 1 or 2 layers.
- `SUPPORTING`: helped, not the cause.
- `INCIDENTAL`: present, did not matter. Do not copy it.
- `CONFOUND`: audience size, a news moment, a trending sound, luck. Not a content lesson.

Then name the **share trigger** in plain terms (identity, high-arousal emotion, social currency, practical value, relatability, topicality, story). The top three comments are the best evidence. [O]; the only measured result behind it is that high-arousal emotion drives sharing (Berger and Milkman, 2012, one newspaper; seen only in a snippet) [M, weak].

Finish with one line: **the mechanism** ("a relatable first-person hook plus a price comparison drove the saves; the audio was incidental"). The mechanism is the only thing that moves to the digest, never the surface.

### 6. Pattern or fluke
- **Pattern (heuristic):** the same hook type, format and angle in **3 or more posts, in 3 or more different weeks within an 8-week window**, each at **1.5x to 2x the baseline or more**. To claim something about the market (not one account), you need **2 or more accounts**.
- **Fluke:** a single spike, paid, collab, giveaway or trending audio.
- One week of data is **"to watch"**, not a conclusion. Accounts that post less than once a week need a 12-week window, or the answer is "no conclusion".
- Check survivorship: if you only looked at winners, say so. A tactic seen in winners proves nothing without the posts that used it and flopped.

### 7. Ads as demand signal
The nearest thing to commercial evidence visible from outside. No spend data exists.
- **Tier A:** same angle running 60 days or more, 3 or more variants, stable offer.
- **Tier B:** 30 to 59 days.
- **Tier C:** only view counts.
- To see a competitor's ads, read the public ad libraries (for example Meta's Ad Library) logged-out, following `safety.md` rules 11 and 12. Do not carry one brand's positioning over to another.

### 8. Verdict per angle
For each angle that survived: `works`, `does not work`, or `gap for us`.
- At most **5 gaps** per brand per week, each with its evidence (snapshot references, tier, outlier numbers) and a **test brief**: the idea in one line, the format, the hypothesis it would test, and the real fact the brand would need.
- Each verdict carries an evidence tag: [M] measured here with the sample stated, [O] judgment.

## What does not work for them (log these too)
- A format that went from 20% or more of their posts to 0 within 8 weeks (heuristic).
- A baseline that fell 30% or more against the previous 8 weeks (heuristic).
- Ads that died in under 14 days with no variants.
- Comments full of complaints, unanswered questions ("how much?") or only bots. Unanswered questions are demand the brand could answer; pass them to `research-audience.md`.

## Done when
- Every account in the set is either scored, or listed with the reason it was not (too few posts, not collected).
- Every flagged outlier has a breakdown with a mechanism line, or a documented discard reason.
- The digest section lists at most 5 gaps per brand, each with evidence and a test brief, and states the window each conclusion rests on.
