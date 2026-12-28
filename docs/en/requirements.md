# Requirements

Not every skill needs everything. Install only what the skill you plan to use needs. The commands are for a Mac and are typed in the Terminal (find it with Spotlight, Cmd + Space, typing "Terminal"). If you prefer, ask Claude Code to install it for you and confirm the version.

On a Mac it helps to have Homebrew first, a program installer. Instructions are at https://brew.sh.

| Program | What for | Who uses it | How to install on a Mac |
|---|---|---|---|
| Node.js 20 or newer | Runs the `weekly-social` scripts (including `doctor.mjs`) and the publishing check | `weekly-social`, `screen-stories`, `daily-outreach`, `weekly-meeting` | `brew install node` |
| Python 3 | Builds the `screen-stories` videos, the `floor-plans` sheets and the `plan-to-walkthrough` checks | `screen-stories`, `floor-plans`, `plan-to-walkthrough` | `brew install python` |
| ffmpeg | Processes video and audio | `weekly-social` (reels), `screen-stories`, `plan-to-walkthrough` | `brew install ffmpeg` |
| Pillow (Python) | Builds the control sheet of each story (`sheet.py`) and the control pictures of the 3D model | `screen-stories`, `plan-to-walkthrough` | `pip3 install pillow` |
| numpy (Python) | The checks of the 3D model | `plan-to-walkthrough` | `pip3 install numpy` |
| poppler (`pdfinfo`, `pdftoppm`) | Checks the PDF carousels for LinkedIn and turns the sheets into PNG | `weekly-social` (PDF), `floor-plans` | `brew install poppler` |
| jq | Reads JSON files from the Terminal in some production steps | `weekly-social` | `brew install jq` |
| Playwright | Takes screenshots and records screens with a windowless browser | `weekly-social`, `screen-stories` | `npm install -g playwright`, then `npx playwright install chromium` |
| Postiz | Schedules and publishes to your social accounts | `weekly-social`, `weekly-meeting` | Account at https://postiz.com or your own install; see below |
| Google Chrome | Prints the sheets to PDF, windowless | `floor-plans` | https://www.google.com/chrome |
| Blender 5 | 3D model, stills and renders | `plan-to-walkthrough` | https://www.blender.org or `brew install --cask blender` |
| ezdxf (Python), optional | DXF files | `floor-plans`, `plan-to-walkthrough` | `python3 -m venv ~/.venvs/cad && ~/.venvs/cad/bin/pip install ezdxf` |
| LibreDWG, optional | DXF to DWG | `floor-plans` | `brew install libredwg` |
| PyMuPDF (Python), optional | Changes a plan that comes as a vector PDF | `floor-plans` | `pip3 install pymupdf` |

`delegate`, `plan-runner` and `human-text` need no extra program. `plan-runner` uses `delegate`, so install both together.

## Postiz

Postiz is a separate service: it does not come with the skills and no code from it was copied. The skills only talk to it through its API. You need two things from your account: the API address and a key. They go in `~/.config/weekly-social/postiz.env`, as explained in [`first-brand.md`](first-brand.md). The key is yours and is never shared or uploaded to any repository.

Before you rely on a Postiz feature, check it in your account. Limits and features change with the plan and the version.

## screen-stories only works on a Mac

In this version, `screen-stories` is tested only on macOS. There is no Windows or Linux version. The other skills do not depend on the operating system.

## Check what you installed

```bash
node --version
python3 --version
ffmpeg -version
npx playwright --version
python3 -c "import PIL; print(PIL.__version__)"
pdfinfo -v
jq --version
```

Each command should print a version number. If one says "command not found", it still needs to be installed.

## Music and fonts

The skills ship with no music and no fonts. You put your music in a folder of your own (`music.dir` in `config.json`), and it needs a license that lets you use it on social media. Each font has its own license too: check it before using the font in a piece.

This guide is also available in Spanish: [`docs/es/requirements.md`](../es/requirements.md).
