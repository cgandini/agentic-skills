# Componentes de terceros

Esta tabla junta lo que se adaptó, lo que se usa sin copiar y lo que no se distribuye a propósito. Solo lleva datos que verifiqué en los repositorios o archivos originales. Lo que no verifiqué lo marco como "sin verificar".

| Qué | De quién | Licencia | Cómo se usa acá |
|---|---|---|---|
| Social Media Skills | Frank Heijdenrijk | MIT (Copyright 2026 Frank Heijdenrijk) | Ideas adaptadas en `social-ops/references/` y `social-ops/templates/`. El aviso MIT completo está en `social-ops/ATTRIBUTION.md` |
| instagram-skills | Sergey Bulaev | MIT (Copyright 2026 Sergey Bulaev) | Ideas adaptadas en `social-ops/references/` (`rubric.md`, `writing.md`, `qa-review.md`, `safety.md`). El aviso MIT completo está en `social-ops/ATTRIBUTION.md` |
| blader/humanizer | Siqi Chen | MIT (Copyright 2025 Siqi Chen) | Inspiración de las categorías de `texto-humano`, que es una versión propia en castellano. Sus patrones salen de una guía de Wikipedia sobre señales de escritura con IA |
| GSAP 3.15.1 | Webflow | "Standard no charge license" (https://gsap.com/standard-license). Se puede usar gratis, también en trabajos comerciales. No es código abierto y no permite sublicenciar | NO está incluida en este repositorio. `story-videos/scripts/setup.sh` descarga esa versión exacta (`gsap@3.15.1`) de npm a tu máquina |
| Sonido de clic | Generado con ffmpeg para este repositorio | Sin copyright de terceros | Es un tono sintético. Si cambiás el archivo por otro, anotá su fuente y su licencia en un `<nombre>-SOURCE.md` al lado (por ejemplo `click-SOURCE.md` para `click.mp3`) |
| Música | Ninguna | No aplica | No se incluye ninguna pista. Cada persona usa la suya, con licencia que permita su uso en redes, en la carpeta `music.dir` de `config.json` |
| `brag` | Sin verificar | Sin verificar | Dependencia opcional, no incluida. `social-ops` funciona sin ella para placas y carruseles; para reels pide instalarla. Verificá su licencia antes de redistribuir nada de ella |
| Hyperframes 0.10.25 | Su autor, vía npm | Apache-2.0 | No se copia. `story-videos` y `social-ops` la bajan con `npx -y hyperframes@0.10.25` cuando la necesitan (versión fija, para que una versión nueva no cambie nada sin que lo sepas) |
| Postiz | Su autor | AGPL-3.0 | Servicio externo. No se copió código de Postiz: los scripts solo llaman a su API |
| Node.js, Python 3, ffmpeg, Playwright | Sus respectivos proyectos | Cada una la suya | No se redistribuyen. Se instalan aparte (ver `docs/requisitos.md`) |
| Tipografías | Cada fuente tiene su autor | Cada una la suya | Ninguna va dentro de las skills. `stories.json` apunta a archivos que pone cada persona; revisá la licencia de cada fuente |

La licencia de este repositorio es MIT (`LICENSE`). Lo que figura acá con otra licencia mantiene la suya.
