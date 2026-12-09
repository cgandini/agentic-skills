# Install the skills

A skill is a folder with a `SKILL.md` file inside. Claude Code reads skills from `~/.claude/skills/`. Installing means putting the folder there. You do not need to know how to code.

## Way 1: ask Claude Code

This is the one I use and the one I show in the course.

1. Open Claude Code.
2. Type: "Install the `weekly-social` skill from https://github.com/cgandini/agentic-skills into my skills folder and tell me if it worked".
3. Claude downloads the repository, copies the folder and tells you. If something fails, it tells you what.

Repeat the request for each skill you want. If you want all of them, ask for "all the skills".

## Way 2: download the ZIP

1. Go to https://github.com/cgandini/agentic-skills.
2. Click the green "Code" button, then "Download ZIP".
3. Unzip the file. On a Mac, double-click it.
4. Copy the folder of each skill (for example `weekly-social`) into `~/.claude/skills/`. On a Mac, in the Finder, use Go, "Go to Folder..." and paste `~/.claude/skills`. If the folder does not exist, create it.

## Way 3: git clone

For people who already use git. In the terminal:

```bash
git clone https://github.com/cgandini/agentic-skills.git
mkdir -p ~/.claude/skills
cp -R agentic-skills/weekly-social ~/.claude/skills/
```

Replace `weekly-social` with the skill you want.

## Check that it works

Open Claude Code in any folder and type: "Which skills do you have installed?". The ones you copied should show up. If they do not, close Claude Code and open it again.

## Next

1. Install what the skills need: [`requirements.md`](requirements.md).
2. Set up your first brand: [`first-brand.md`](first-brand.md).
3. To understand which values are yours: [`configuration.md`](configuration.md).

If you download a newer version later, read the [`CHANGELOG.md`](../../CHANGELOG.md) to see what changed.

This guide is also available in Spanish: [`docs/es/install.md`](../es/install.md).
