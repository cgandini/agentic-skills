# weekly-social

## Español

### Qué hace

Corre la semana de redes de una marca de punta a punta: mide lo de la semana pasada, investiga competencia y audiencia, propone una idea (vos la aprobás), escribe, produce las piezas, las revisa, te las muestra (vos aprobás cada una), las programa en Postiz y verifica que se hayan publicado. Aprende de los resultados y lo anota para la semana siguiente. No publica nada que no hayas aprobado vos en el chat.

### Qué cambiás vos

Tus datos viven en tu carpeta de trabajo (la variable `WEEKLY_SOCIAL_HOME`, por ejemplo `~/mis-marcas`), nunca dentro de la skill. La tabla "Configuration" de `SKILL.md` lista cada clave, en qué archivo está y un ejemplo. Lo principal:

- `config.json`: tu nombre, el idioma, la zona horaria y las marcas activas.
- `brands/<marca>/brand.json`: la identidad de la marca, cuánto y cuándo se publica, y los canales de Postiz.
- `brands/<marca>/voice.md` y `pillars.md`: cómo suena la marca y de qué habla.
- `~/.config/weekly-social/postiz.env`: dónde está tu Postiz y su clave. La clave la pegás vos.

Donde dice `COMPLETAR / FILL IN` entre ángulos o corchetes, falta que pongas algo tuyo.

### La primera vez

1. Creá tu carpeta de trabajo y definí `WEEKLY_SOCIAL_HOME` apuntando a ella.
2. Copiá `config.example.json` como `config.json`, y de `templates/brand-pack/` copiá `es/*`, `competitors.json` y `brand.example.json` (como `brand.json`) a `brands/<marca>/`.
3. Copiá `postiz.env.example` a `~/.config/weekly-social/postiz.env` y completalo.
4. Corré `node scripts/doctor.mjs`. Te dice qué falta, en tu idioma, hasta que diga "Todo en orden".
5. Corré `node scripts/postiz.mjs channels` y anotá el id de cada canal en `brand.json`.

La guía paso a paso está en `docs/es/first-brand.md` (en la raíz del repositorio).

### Requisitos

- Node 20 o más nuevo.
- Una cuenta de Postiz (propia o en la nube) con su clave de API.
- Opcional: Playwright (carruseles, imágenes y PDF) y la skill `brag` (reels con música).

### Comandos

- `week`: avanza la semana hasta la próxima aprobación tuya.
- `stage <n> [marca]`: corre una sola etapa.
- `daily`: arma el informe diario de las marcas.
- `status`: muestra en qué está cada marca y qué espera tu OK.
- `node scripts/doctor.mjs`: revisa que tu carpeta de trabajo esté completa.

## English

### What it does

Runs a brand's weekly social media pipeline end to end: it measures last week, researches competitors and audience, proposes one idea (you approve it), writes, produces the pieces, checks them, shows them to you (you approve each one), schedules them in Postiz and verifies they were published. It learns from the results and logs it for next week. It never publishes anything you have not approved in the chat.

### What you change

Your values live in your own workspace folder (the `WEEKLY_SOCIAL_HOME` variable, for example `~/my-brands`), never inside the skill. The "Configuration" table in `SKILL.md` lists every key, which file it is in and an example. The main ones:

- `config.json`: your name, language, time zone and active brands.
- `brands/<brand>/brand.json`: the brand's identity, how much and when to publish, and its Postiz channels.
- `brands/<brand>/voice.md` and `pillars.md`: how the brand sounds and what it talks about.
- `~/.config/weekly-social/postiz.env`: where your Postiz is and its key. You paste the key yourself.

Wherever you see `COMPLETAR / FILL IN` inside angle or square brackets, something of yours is still missing.

### First run

1. Create your workspace folder and set `WEEKLY_SOCIAL_HOME` to it.
2. Copy `config.example.json` as `config.json`, and from `templates/brand-pack/` copy `en/*`, `competitors.json` and `brand.example.json` (as `brand.json`) into `brands/<brand>/`.
3. Copy `postiz.env.example` to `~/.config/weekly-social/postiz.env` and fill it in.
4. Run `node scripts/doctor.mjs`. It tells you what is missing, in your language, until it says "All good".
5. Run `node scripts/postiz.mjs channels` and write each channel id into `brand.json`.

The step-by-step guide is `docs/en/first-brand.md` (at the repository root).

### Requirements

- Node 20 or newer.
- A Postiz account (self-hosted or cloud) with its API key.
- Optional: Playwright (carousels, images and PDFs) and the `brag` skill (reels with music).

### Commands

- `week`: moves the week forward until the next approval from you.
- `stage <n> [brand]`: runs a single stage.
- `daily`: writes the daily review report for the brands.
- `status`: shows where each brand is and what is waiting on your OK.
- `node scripts/doctor.mjs`: checks that your workspace folder is complete.
