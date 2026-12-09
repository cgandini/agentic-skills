# screen-stories

## Español

Historias de Instagram (1080x1920) armadas con grabaciones reales de pantalla: se graba con Playwright, se compone con una plantilla GSAP en Hyperframes, se renderiza y se le suma música.

**Solo Mac en la v1.** Los scripts son bash y usan herramientas de Mac. Windows y Linux todavía no.

### Qué cambiás vos
Todo está en dos archivos de tu carpeta de trabajo (`WEEKLY_SOCIAL_HOME`): `config.json` (idioma de los mensajes, carpeta de música, ruta de Playwright) y `brands/<tu-marca>/stories.json` (colores, tipografía, logo, la página que grabás). El detalle de cada clave está en `SKILL.md`, sección "Configuration — what you change".

### Qué necesitás
Python 3 (y Pillow), Node.js, ffmpeg, Playwright (`npm i playwright && npx playwright install chromium`). Hyperframes se corre solo con `npx`.

### Primera vez
1. Tené tu carpeta de trabajo (`WEEKLY_SOCIAL_HOME`) con un `config.json` (claves `language`, `music.dir`, `music.log`, `tools.node_path`). `SOCIAL_OPS_HOME` sigue funcionando como nombre alternativo.
2. Copiá `stories.example.json` a `brands/<tu-marca>/stories.json` y completá los valores que dicen COMPLETAR / FILL IN.
3. Corré `scripts/setup.sh`: baja GSAP de npm (no viene en este repositorio; se usa gratis bajo la licencia estándar de GSAP, https://gsap.com/standard-license).
4. Poné tu música en la carpeta `music.dir`. No se incluye ninguna: usá solo pistas que tengas derecho a usar.
5. Armá una historia de prueba con `scripts/new-story.sh <marca> <semana> <clave>` (los pasos siguientes están en `SKILL.md`, sección "Commands").

### Sonido de clic
`scripts/template/click.mp3` se generó con ffmpeg (ver `scripts/template/click-SOURCE.md`), sin material de terceros.

## English

Instagram Stories (1080x1920) built from real screen recordings: recorded with Playwright, composed with a GSAP template in Hyperframes, rendered and mixed with music.

**Mac only in v1.** The scripts are bash and use Mac tools. Windows and Linux are not supported yet.

### What you change
Everything lives in two files in your workspace folder (`WEEKLY_SOCIAL_HOME`): `config.json` (message language, music folder, Playwright path) and `brands/<your-brand>/stories.json` (colours, font, logo, the page you record). Every key is explained in `SKILL.md`, section "Configuration — what you change".

### Requirements
Python 3 (and Pillow), Node.js, ffmpeg, Playwright (`npm i playwright && npx playwright install chromium`). Hyperframes runs by itself through `npx`.

### First run
1. Have your workspace folder (`WEEKLY_SOCIAL_HOME`) with a `config.json` (keys `language`, `music.dir`, `music.log`, `tools.node_path`). `SOCIAL_OPS_HOME` still works as an alternative name.
2. Copy `stories.example.json` to `brands/<your-brand>/stories.json` and fill in every value that says COMPLETAR / FILL IN.
3. Run `scripts/setup.sh`: it downloads GSAP from npm (it is not in this repository; it is free to use under the GSAP Standard License, https://gsap.com/standard-license).
4. Put your music in the `music.dir` folder. None is included: use only tracks you have the right to use.
5. Build a test story with `scripts/new-story.sh <brand> <week> <key>` (the next steps are in `SKILL.md`, section "Commands").

### Click sound
`scripts/template/click.mp3` was generated with ffmpeg (see `scripts/template/click-SOURCE.md`), with no third-party material.
