# story-videos

Historias de Instagram (1080x1920) armadas con grabaciones reales de pantalla: se graba con Playwright, se compone con una plantilla GSAP en Hyperframes, se renderiza y se le suma música.

**Solo Mac en la v1.** Los scripts son bash y usan herramientas de Mac. Windows y Linux todavía no.

## Qué necesitás
Python 3 (y Pillow), Node.js, ffmpeg, Playwright (`npm i playwright && npx playwright install chromium`). Hyperframes se corre solo con `npx`.

## Primera vez
1. Tené tu carpeta de trabajo (`SOCIAL_OPS_HOME`) con un `config.json` (claves `music.dir`, `music.log`, `tools.node_path`).
2. Copiá `stories.example.json` a `brands/<tu-marca>/stories.json` y completá los valores que dicen COMPLETAR.
3. Corré `scripts/setup.sh`: baja GSAP de npm (no viene en este repositorio; se usa gratis bajo la licencia estándar de GSAP, https://gsap.com/standard-license).
4. Poné tu música en la carpeta `music.dir`. No se incluye ninguna: usá solo pistas que tengas derecho a usar.

El detalle de qué cambia cada persona está en `SKILL.md`, sección "Configuration — what you change".

## Sonido de clic
`scripts/template/click.mp3` se generó con ffmpeg (ver `scripts/template/click-SOURCE.md`), sin material de terceros.
