# Requisitos

No todas las skills necesitan todo. Instalá solo lo que use la skill que vas a usar. Los comandos son para Mac y se escriben en la Terminal (la encontrás con Spotlight, Cmd + Espacio, escribiendo "Terminal"). Si preferís, pedile a Claude Code que lo instale por vos y que te confirme la versión.

En Mac conviene tener primero Homebrew, un instalador de programas. Las instrucciones están en https://brew.sh.

| Programa | Para qué | Quién lo usa | Cómo instalarlo en Mac |
|---|---|---|---|
| Node.js 20 o más nuevo | Corre los scripts de `weekly-social` (incluido `doctor.mjs`) y el control de publicación | `weekly-social`, `screen-stories`, `daily-outreach`, `weekly-meeting` | `brew install node` |
| Python 3 | Arma los videos de `screen-stories`, las láminas de `floor-plans` y los controles de `plan-to-walkthrough` | `screen-stories`, `floor-plans`, `plan-to-walkthrough` | `brew install python` |
| ffmpeg | Procesa video y audio | `weekly-social` (reels), `screen-stories`, `plan-to-walkthrough` | `brew install ffmpeg` |
| Pillow (Python) | Arma la hoja de control de cada historia (`sheet.py`) y las imágenes de control del modelo 3D | `screen-stories`, `plan-to-walkthrough` | `pip3 install pillow` |
| numpy (Python) | Los controles del modelo 3D | `plan-to-walkthrough` | `pip3 install numpy` |
| poppler (`pdfinfo`, `pdftoppm`) | Revisa los carruseles en PDF para LinkedIn y pasa las láminas a PNG | `weekly-social` (PDF), `floor-plans` | `brew install poppler` |
| jq | Lee archivos JSON desde la Terminal en algunos pasos de producción | `weekly-social` | `brew install jq` |
| Playwright | Saca capturas y graba pantallas con un navegador sin ventana | `weekly-social`, `screen-stories` | `npm install -g playwright` y después `npx playwright install chromium` |
| Postiz | Programa y publica en tus redes | `weekly-social`, `weekly-meeting` | Cuenta en https://postiz.com o instalación propia; ver abajo |
| Google Chrome | Imprime las láminas a PDF, sin ventana | `floor-plans` | https://www.google.com/chrome |
| Blender 5 | Modelo 3D, imágenes y renders | `plan-to-walkthrough` | https://www.blender.org o `brew install --cask blender` |
| ezdxf (Python), opcional | Archivos DXF | `floor-plans`, `plan-to-walkthrough` | `python3 -m venv ~/.venvs/cad && ~/.venvs/cad/bin/pip install ezdxf` |
| LibreDWG, opcional | Pasa de DXF a DWG | `floor-plans` | `brew install libredwg` |
| PyMuPDF (Python), opcional | Cambia un plano que llega como PDF vectorial | `floor-plans` | `pip3 install pymupdf` |

`delegate`, `plan-runner` y `human-text` no necesitan ningún programa aparte. `plan-runner` usa `delegate`, así que instalá las dos juntas.

## Postiz

Postiz es un servicio aparte: no viene con las skills y no se copió código suyo. Las skills solo le hablan por su API. Necesitás dos datos de tu cuenta: la dirección de la API y una clave. Van en `~/.config/weekly-social/postiz.env`, como explica [`first-brand.md`](first-brand.md). La clave es tuya y no se comparte ni se sube a ningún repositorio.

Antes de contar con una función de Postiz, comprobala en tu cuenta. Los límites y las funciones cambian según el plan y la versión.

## screen-stories solo funciona en Mac

En esta versión, `screen-stories` está probada solo en macOS. No hay versión para Windows ni Linux. El resto de las skills no depende del sistema.

## Cómo comprobar lo que instalaste

```bash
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

Esta guía también está en inglés: [`docs/en/requirements.md`](../en/requirements.md).
