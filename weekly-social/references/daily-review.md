# Daily review

Load for the `daily` command. It produces one report per day with the things that need the owner's eye: pieces that went out, replies to draft, and people or accounts worth writing to. **Nothing in this skill sends anything.** It never sends DMs, comments, follows or likes, never opens Instagram or LinkedIn with a logged-in session, and never switches accounts in a browser. Sending is done only by the separate `daily-outreach` skill, item by item, after the owner approves each one in the chat. Read `safety.md` first.

## Output

- One file per day: `$WEEKLY_SOCIAL_HOME/outreach/reports/YYYY-MM-DD.md` (the date in `config.timezone`). All brands go in the same file; every item is tagged with its brand slug.
- Create the folders if they do not exist. If today's file exists, append a new section with the time instead of overwriting it.
- `$WEEKLY_SOCIAL_HOME/outreach/seen.csv` is optional. If it does not exist, do not create it unless the owner asks. **This is the one definition of the file**; `daily-outreach` and its `reglas-ejemplo.md` link here.
  - Header: `date,brand,account,status`. One row per person or account ever proposed for a brand. `account` is the profile link or handle as written in the report.
  - `status` is one of `proposed` (in a report, not sent yet), `sent` (a first message went out) or `skipped` (left out for good: the owner took it out, too few followers, or already in a conversation).
  - The review appends a `proposed` row for each new person it proposes. Only `daily-outreach` changes `status` afterwards.
  - The review never proposes a person whose row is `sent` or `skipped`, nor anyone in `outreach/sent.csv` with status `sent`. A `proposed` row may be proposed again (for example after a batch was cut short); say "ya propuesto el <date>" on the item.

## What goes in the report

1. **Published pieces** per brand: state from `postiz.mjs verify` (stage 8), with links. Failures first.
2. **Replies to draft** for comments the owner pasted: one per comment, in the brand's register (the same text also goes to `weeks/<W>/replies.md`).
3. **Proposals**, numbered, one block per item, in the format defined in `templates/<lang>/outreach-rules.md` (copied to `brands/<slug>/outreach-rules.md`), section 6, of the `daily-outreach` skill (`daily-outreach/references/reglas-ejemplo.md` in the folder where the skills are installed). Read it and follow it; do not copy it here, so there is one definition. The item header carries the brand, the channel and the type (first message or reply).

## How to find the people

- Public sources only, logged out: public web pages, public search results, the brand's own audience signals from stage 1. Apply `safety.md` rules 11 to 13. If a source cannot be read within those rules, write "not collected".
- Every item has a source link and the date it was read. Anything the item says about the person (followers, what they sell, a recent post) must be visible in that source. If you could not verify a figure, write "to-verify".
- Never invent a person, an account, a number or a result. Never promise anything on the brand's behalf that the brand pack does not state.
- Apply the writing rules of the brand's `voice.md` and the rules in the brand's `outreach-rules.md` (from `daily-outreach`'s `templates/<lang>/outreach-rules.md`) (who to write to, what proof is needed, what a good first message has, what is never done).
- If there is nothing worth proposing today, say so in one line. Do not fill the report.

## Close

Tell the owner where the report is and how many items it has per brand. If the owner wants to send some, they approve the exact list in the chat and run `daily-outreach`; this skill's job ends at the report.
