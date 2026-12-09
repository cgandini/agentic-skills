# Componentes de terceros / Third-party components

## Español

Esta tabla junta lo que se adaptó, lo que se usa sin copiar y lo que no se distribuye a propósito. Solo lleva datos que verifiqué en los repositorios o archivos originales. Lo que no verifiqué lo marco como "sin verificar".

| Qué | De quién | Licencia | Cómo se usa acá |
|---|---|---|---|
| Social Media Skills | Frank Heijdenrijk | MIT (Copyright 2026 Frank Heijdenrijk) | Ideas adaptadas en `weekly-social/references/` y `weekly-social/templates/`. El aviso MIT completo está en `weekly-social/ATTRIBUTION.md` |
| instagram-skills | Sergey Bulaev | MIT (Copyright 2026 Sergey Bulaev) | Ideas adaptadas en `weekly-social/references/` (`rubric.md`, `writing.md`, `qa-review.md`, `safety.md`). El aviso MIT completo está en `weekly-social/ATTRIBUTION.md` |
| blader/humanizer | Siqi Chen | MIT (Copyright 2025 Siqi Chen) | Inspiración de las categorías de `human-text`, que tiene patrones propios en castellano y en inglés, escritos de nuevo. Sus patrones salen de una guía de Wikipedia sobre señales de escritura con IA. El aviso MIT completo está en `human-text/NOTICE.md` |
| GSAP 3.15.1 | Webflow | "Standard no charge license" (https://gsap.com/standard-license). Se puede usar gratis, también en trabajos comerciales. No es código abierto y no permite sublicenciar | NO está incluida en este repositorio. `screen-stories/scripts/setup.sh` descarga esa versión exacta (`gsap@3.15.1`) de npm a tu máquina |
| Sonido de clic | Generado con ffmpeg para este repositorio | Sin copyright de terceros | Es un tono sintético. Si cambiás el archivo por otro, anotá su fuente y su licencia en un `<nombre>-SOURCE.md` al lado (por ejemplo `click-SOURCE.md` para `click.mp3`) |
| Música | Ninguna | No aplica | No se incluye ninguna pista. Cada persona usa la suya, con licencia que permita su uso en redes, en la carpeta `music.dir` de `config.json` |
| `brag` | Sin verificar | Sin verificar | Dependencia opcional, no incluida. `weekly-social` funciona sin ella para placas y carruseles; para reels pide instalarla. Verificá su licencia antes de redistribuir nada de ella |
| Hyperframes 0.10.25 | Su autor, vía npm | Apache-2.0 | No se copia. `screen-stories` y `weekly-social` la bajan con `npx -y hyperframes@0.10.25` cuando la necesitan (versión fija, para que una versión nueva no cambie nada sin que lo sepas) |
| Postiz | Su autor | AGPL-3.0 | Servicio externo. No se copió código de Postiz: los scripts solo llaman a su API |
| Node.js, Python 3, ffmpeg, Playwright | Sus respectivos proyectos | Cada una la suya | No se redistribuyen. Se instalan aparte (ver `docs/es/requirements.md`) |
| Tipografías | Cada fuente tiene su autor | Cada una la suya | Ninguna va dentro de las skills. `stories.json` apunta a archivos que pone cada persona; revisá la licencia de cada fuente |

La licencia de este repositorio es MIT (`LICENSE`). Lo que figura acá con otra licencia mantiene la suya.

## English

This table lists what was adapted, what is used without copying, and what is deliberately not distributed. It only holds facts I verified in the original repositories or files. Anything I did not verify is marked "unverified".

| What | From whom | License | How it is used here |
|---|---|---|---|
| Social Media Skills | Frank Heijdenrijk | MIT (Copyright 2026 Frank Heijdenrijk) | Ideas adapted in `weekly-social/references/` and `weekly-social/templates/`. The full MIT notice is in `weekly-social/ATTRIBUTION.md` |
| instagram-skills | Sergey Bulaev | MIT (Copyright 2026 Sergey Bulaev) | Ideas adapted in `weekly-social/references/` (`rubric.md`, `writing.md`, `qa-review.md`, `safety.md`). The full MIT notice is in `weekly-social/ATTRIBUTION.md` |
| blader/humanizer | Siqi Chen | MIT (Copyright 2025 Siqi Chen) | Inspiration for the categories in `human-text`, which has its own patterns in Spanish and English, written from scratch. Its patterns come from a Wikipedia guide on signs of AI writing. The full MIT notice is in `human-text/NOTICE.md` |
| GSAP 3.15.1 | Webflow | "Standard no charge license" (https://gsap.com/standard-license). Free to use, including in commercial work. Not open source and does not allow sublicensing | NOT included in this repository. `screen-stories/scripts/setup.sh` downloads that exact version (`gsap@3.15.1`) from npm to your machine |
| Click sound | Generated with ffmpeg for this repository | No third-party copyright | A synthetic tone. If you swap the file for another one, record its source and license in a `<name>-SOURCE.md` next to it (for example `click-SOURCE.md` for `click.mp3`) |
| Music | None | Not applicable | No track is included. Each person uses their own, with a license that allows use on social media, in the `music.dir` folder of `config.json` |
| `brag` | Unverified | Unverified | Optional dependency, not included. `weekly-social` works without it for posts and carousels; for reels it asks you to install it. Check its license before redistributing anything from it |
| Hyperframes 0.10.25 | Its author, via npm | Apache-2.0 | Not copied. `screen-stories` and `weekly-social` download it with `npx -y hyperframes@0.10.25` when they need it (pinned version, so a new release cannot change anything without you knowing) |
| Postiz | Its author | AGPL-3.0 | External service. No Postiz code was copied: the scripts only call its API |
| Node.js, Python 3, ffmpeg, Playwright | Their respective projects | Each its own | Not redistributed. Installed separately (see `docs/en/requirements.md`) |
| Fonts | Each font has its own author | Each its own | None ships inside the skills. `stories.json` points to files each person provides; check each font's license |

This repository is licensed under MIT (`LICENSE`). Anything listed here under another license keeps its own.
