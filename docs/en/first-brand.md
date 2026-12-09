# Your first brand

Here you set up the workspace folder and the sample brand, and check that everything is in place. It takes about ten minutes. If you prefer, ask Claude Code to do steps 1 to 4 and show you the result of step 6.

## 1. Create the workspace folder

It is a folder of your own, outside the skills. For example `~/my-brands`. Your data and each week's pieces go there.

```bash
mkdir -p ~/my-brands/brands/my-brand
```

Replace `my-brand` with a short name, lowercase, no spaces (it is called a slug). If you change it, change it in every command on this page too.

## 2. Say where it is

The skills look for the folder in the `WEEKLY_SOCIAL_HOME` variable. To make it permanent, add this line at the end of `~/.zshrc`:

```bash
export WEEKLY_SOCIAL_HOME="$HOME/my-brands"
```

Close and reopen the Terminal. For a single session, type that line in the Terminal before each command.

## 3. Copy the examples

The commands assume you installed the skills in `~/.claude/skills/` (see [`install.md`](install.md)). They copy the general configuration and the full brand pack, in English: `voice.md`, `pillars.md`, `corpus.md`, `competitors.json` and `learnings.md`, plus `brand.json`.

```bash
cp ~/.claude/skills/weekly-social/config.example.json ~/my-brands/config.json
cp ~/.claude/skills/weekly-social/templates/brand-pack/en/* ~/my-brands/brands/my-brand/
cp ~/.claude/skills/weekly-social/templates/brand-pack/competitors.json ~/my-brands/brands/my-brand/
cp ~/.claude/skills/weekly-social/templates/brand-pack/brand.example.json ~/my-brands/brands/my-brand/brand.json
```

In `config.json`, set `"language": "en"` (or your variant's code). Anything that does not start with "es" makes the skill use the English templates.

If you use `screen-stories`, `daily-outreach` or `weekly-meeting`, also copy their example (`stories.example.json`, `outreach.example.json`, `meeting.example.json`) into the brand folder, without the word `example`.

The keys and what each one is for are in [`configuration.md`](configuration.md).

## 4. Fill in what says `FILL IN`

Open each copied file and replace every value that says `<COMPLETAR / FILL IN: ...>` (in the `.json` files) or `[COMPLETAR / FILL IN: ...]` (in the `.md` files) with yours. The text after the colon says what goes there, in both languages. Watch two of them:

- In `config.json`, `brands` holds the slug of your brand, the same as the folder name: `["my-brand"]`.
- In `brand.json`, `slug` holds that same name.

Leave the rest as it is until you need it. You can also ask Claude Code: "Fill in my brand with the `weekly-social` skill". The skill asks at most 8 questions and writes the files.

## 5. Save the Postiz keys

Create the folder and the file:

```bash
mkdir -p ~/.config/weekly-social
cp ~/.claude/skills/weekly-social/postiz.env.example ~/.config/weekly-social/postiz.env
chmod 600 ~/.config/weekly-social/postiz.env
```

Open `~/.config/weekly-social/postiz.env` and fill in the two lines (the values come from your Postiz account):

```text
POSTIZ_API_URL=
POSTIZ_API_KEY=
```

That file lives outside your workspace folder on purpose, so it is not uploaded or shared by mistake.

## 6. Run the check

```bash
node ~/.claude/skills/weekly-social/scripts/doctor.mjs
```

It checks `config.json` and each brand's files. If something is missing, it tells you what and in which file, in the language set in `config.json`. Fix it and run it again until it says everything is in order. Warnings do not block anything: for example, if `tools.node_path` is empty and you installed Playwright globally, that is fine.

## 7. Connect your social accounts

Ask Claude Code to run `postiz.mjs channels` with the `weekly-social` skill. For each network that shows up, its id goes into `brand.json` (`channels.<network>.postiz_integration_id`) and its `status` changes from `"planned"` to `"connected"`. While it says `"planned"`, nothing is scheduled on that network.

## Next

Ask Claude Code to run a first week with your brand. The brand files (`voice.md`, `pillars.md`) get better the more specific they are: write them in your own words, not a manual's.

This guide is also available in Spanish: [`docs/es/first-brand.md`](../es/first-brand.md).
