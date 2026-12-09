# Requisitos

No todas las skills necesitan todo. Instalá solo lo que use la skill que vas a usar. Los comandos son para Mac y se escriben en la Terminal (la encontrás con Spotlight, Cmd + Espacio, escribiendo "Terminal"). Si preferís, pedile a Claude Code que lo instale por vos y que te confirme la versión.

En Mac conviene tener primero Homebrew, un instalador de programas. Las instrucciones están en https://brew.sh.

| Programa | Para qué | Quién lo usa | Cómo instalarlo en Mac |
|---|---|---|---|
| Node.js 20 o más nuevo | Corre los scripts de `social-ops` (incluido `doctor.mjs`) y el control de publicación | `social-ops`, `story-videos`, `tanda`, `reunion-semanal` | `brew install node` |
| Python 3 | Arma los videos de `story-videos` | `story-videos` | `brew install python` |
| ffmpeg | Procesa video y audio | `social-ops` (reels), `story-videos` | `brew install ffmpeg` |
| Pillow (Python) | Arma la hoja de control de cada historia (`sheet.py`) | `story-videos` | `pip3 install pillow` |
| poppler (`pdfinfo`, `pdftoppm`) | Revisa los carruseles en PDF para LinkedIn | `social-ops` (PDF) | `brew install poppler` |
| jq | Lee archivos JSON desde la Terminal en algunos pasos de producción | `social-ops` | `brew install jq` |
| Playwright | Saca capturas y graba pantallas con un navegador sin ventana | `social-ops`, `story-videos` | `npm install -g playwright` y después `npx playwright install chromium` |
| Postiz | Programa y publica en tus redes | `social-ops`, `reunion-semanal` | Cuenta en https://postiz.com o instalación propia; ver abajo |

## Postiz

Postiz es un servicio aparte: no viene con las skills y yo no copié código suyo. Las skills solo le hablan por su API. Necesitás dos datos de tu cuenta: la dirección de la API y una clave. Van en `~/.config/social-ops/postiz.env`, como explica [`primera-marca.md`](primera-marca.md). La clave es tuya y no se comparte ni se sube a ningún repositorio.

Antes de contar con una función de Postiz, comprobala en tu cuenta. Los límites y las funciones cambian según el plan y la versión.

## story-videos solo funciona en Mac

En esta versión, `story-videos` está probada solo en macOS. No tengo una versión para Windows ni Linux. El resto de las skills no depende del sistema.

## Cómo comprobar lo que instalaste

```
node --version
python3 --version
ffmpeg -version
npx playwright --version
python3 -c "import PIL; print(PIL.__version__)"
pdfinfo -v
jq --version
```

Cada comando tiene que devolver un número de versión. Si alguno dice "command not found", falta instalarlo.

## Música y tipografías

Las skills no traen música ni tipografías. La música la ponés vos en una carpeta tuya (`music.dir` en `config.json`) y tiene que tener una licencia que te permita usarla en redes. Cada tipografía también tiene su licencia: revisala antes de usarla en una pieza.
