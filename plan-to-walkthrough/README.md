# plan-to-walkthrough

## Español

De un plano y unas pocas fotos de referencia a un modelo 3D en Blender, imágenes con terminación de fotografía y un video recorrido realista, donde las paredes, las aberturas y los muebles están exactamente donde dice el plano. La casa se describe en un archivo (`planta.json`), las terminaciones en otro (`acabados.json`) y la cámara en un tercero (`recorrido.json`): así se puede cambiar un sillón, una piedra o la hora del día sin empezar de nuevo.

El método: el modelo 3D decide la geometría y la cámara; las fotos deciden el aspecto. Primero se aprueba todo barato (el plano sobre el modelo, el tablero de materiales, una imagen por ambiente, el video en gris) y recién después se hace lo que cuesta tiempo o dinero. La terminación fotográfica se pinta en unas pocas imágenes fijas y un programa la lleva a cada cuadro del video con la profundidad exacta del modelo, así que ninguna IA mueve una pared.

**Para quién:** estudios de arquitectura, desarrolladores inmobiliarios, constructoras, diseñadoras de interiores y cualquiera que necesite mostrar un proyecto que todavía no existe.

**Límite honesto:** son imágenes y videos de **anteproyecto**, para aprobar con un cliente, vender o mostrar. No son documentación de obra y no reemplazan a una profesional matriculada. Un plano no dice alturas: la skill pregunta techo, cielorrasos y antepechos, y todo lo que nadie confirmó queda marcado como supuesto (en naranja en la lámina de alturas).

### Un ejemplo real

Una casa de piedra de un proyecto real, la misma del ejemplo real de `floor-plans`. Así fue, paso a paso.

#### 1. El plano

Arranqué de la lámina en blanco y negro que hice con `floor-plans`. De ahí sale el `planta.json`, donde cada muro y cada mueble tiene su medida.

<p align="center"><img src="docs/media/plan.png" alt="Lámina en blanco y negro de una casa de piedra, con cotas" width="440"></p>

#### 2. La casa en 3D

Blender arma la casa con ese archivo, con los materiales y los muebles de la biblioteca de la skill. Mirándola desde arriba y sin techo, controlo que todo esté donde dice el plano.

<p align="center"><img src="docs/media/model-3d.jpg" alt="La misma casa en Blender, vista desde arriba sin techo, con muebles" width="460"></p>

#### 3. Del render a la foto

A la izquierda, el render de Blender. A la derecha, la misma imagen después de pasar por Nano Banana en Google Flow. La IA cambió la terminación, incluso el paisaje de la ventana. La cama y la ventana siguen en su lugar y ninguna pared se movió.

<p align="center"><img src="docs/media/render-blender.jpg" alt="Dormitorio con paredes de piedra, render de Blender" width="49%"> <img src="docs/media/render-finished.jpg" alt="El mismo dormitorio con terminación de foto" width="49%"></p>

#### 4. El recorrido

Unos segundos del video, que es una sola toma de un minuto y medio. La cámara y la geometría salen de Blender. La IA solo pintó unas pocas imágenes fijas, y un programa de la skill llevó esa terminación a cada cuadro con la profundidad exacta del modelo. Por eso la casa no se deforma cuando la cámara avanza. El GIF está achicado: el video original es de 1280x720.

<p align="center"><img src="docs/media/walkthrough.gif" alt="La cámara se acerca a la casa de piedra por el frente" width="640"></p>

### Qué necesitás

| Programa | Para qué | Costo |
|---|---|---|
| Claude Code | Es el que usa la skill | Cuenta de Claude con plan pago o créditos de API |
| Blender 5 (probado con 5.3.1) | Modelo 3D, imágenes y renders | Gratis (blender.org) |
| Python 3.9 o más nuevo, con numpy y Pillow | Los controles y todo lo que corre sin Blender | Gratis (`pip3 install numpy pillow`) |
| ffmpeg | Videos y hojas de contacto | Gratis (`brew install ffmpeg`) |
| ezdxf, opcional | Superponer un DXF al modelo (`superponer.py`) | Gratis |
| Google Flow con Nano Banana, opcional | La terminación fotográfica de las imágenes | Las imágenes costaban 0 créditos cuando se escribió esto; editar video sí cuesta créditos. Mirá el costo que muestra Flow antes de cada generación |

Una computadora con buena placa de video ayuda: en un Mac M2 Max, un cuadro de 1280x720 en Cycles tarda unos 18 a 35 segundos.

### La biblioteca de muebles y materiales

La skill trae un catálogo de 101 muebles, artefactos y plantas (`biblioteca/catalogo.jpg`) y 95 materiales (`biblioteca/materiales.jpg`). En el repositorio viene lo que se puede repartir y pesa poco: el catálogo, la lista de materiales, las imágenes y nuestras texturas. El resto se baja:

```bash
python3 scripts/fetch_library.py --list      # qué hay y qué falta
python3 scripts/fetch_library.py             # baja lo gratuito (CC0) de Poly Haven y ambientCG, unos 650 MB
```

Los muebles de BlenderKit (camas, silla wishbone, inodoro y bidet suspendidos, ducha, griferías, lámparas, olivo, agave, pastos) tienen una licencia que no permite repartirlos: `biblioteca/LICENSES.md` dice cómo bajar cada uno con una cuenta gratis. Sin ellos el modelo se arma igual: esa pieza sale como un bloque liso y el programa avisa cuál falta.

### Instalación

Copiá la carpeta `plan-to-walkthrough` a `~/.claude/skills/` y corré `fetch_library.py` una vez. O pedíselo a Claude Code: "Instalá la skill `plan-to-walkthrough` de https://github.com/cgandini/agentic-skills en mi carpeta de skills, bajá su biblioteca y decime si quedó". Para las láminas en 2D, instalá también `floor-plans`.

### Un ejemplo con la casa inventada

`example/` tiene una casa inventada de 66 m² con su plano, sus terminaciones, sus tomas y lo que devuelven los programas (`control-planta.jpg`, `alturas.jpg`, `hoja.jpg`, `fotos-con-piezas.jpg`). Copiá esa carpeta a otro lugar para probar, y desde ahí (`B` es Blender; en Mac `/Applications/Blender.app/Contents/MacOS/Blender`):

```bash
python3 <skill>/scripts/modelo.py planta-con-piezas.json              # revisa el plano en un segundo, sin Blender
B -b -P <skill>/scripts/modelo.py -- planta-con-piezas.json           # modelo.blend, control-planta.jpg, control-fachadas.jpg
python3 <skill>/scripts/alturas.py planta-con-piezas.json              # las preguntas de alturas que siguen abiertas
python3 <skill>/scripts/fotos.py planta-con-piezas.json --proponer     # una cámara por ambiente
B -b -P <skill>/scripts/fotos.py -- fotos.json todas 960 24 pruebas    # imágenes de prueba de todos los ambientes
```

En el chat alcanza con algo como: "Con la skill plan-to-walkthrough, armá las imágenes de esta casa" y el plano más unas fotos de lo que le gusta al cliente. Si solo se piden imágenes (lo más común), la skill no arma video.

### Lo que todavía no hace

Varias plantas o escaleras interiores, muros curvos, arcos, puertas que se esconden en el muro, revestimientos que cambian a lo largo de una pared, claraboyas y terreno con pendiente. El detalle está en `references/plan-format.md`, al final. Las preguntas para el cliente salen en castellano; los avisos de los programas, en inglés.

## English

From a floor plan and a few reference photos to a 3D model in Blender, stills with a photographic finish and a realistic walkthrough video, where walls, openings and furniture sit exactly where the plan says. The house is described in one file (`planta.json`), the finishes in another (`acabados.json`) and the camera in a third (`recorrido.json`), so a sofa, a stone or the hour of the day can change without starting again.

The method: the 3D model decides the geometry and the camera; the photos decide the look. Everything is approved cheap first (plan over model, board of materials, one still per room, the grey video), and only then made expensive. The photographic finish is painted on a few stills, and a program carries it to every frame of the video with the exact depth of the model, so no AI ever moves a wall.

**Who it is for:** architecture studios, developers, builders, interior designers, and anyone who needs to show a project that does not exist yet.

**Honest limit:** these are **preliminary design** images and videos (anteproyecto), to approve with a client, sell or show. They are not construction documents and do not replace a licensed professional. A floor plan says nothing about heights: the skill asks for the roof, ceilings and sills, and everything nobody confirmed stays marked as assumed (orange on the heights sheet).

### A real example

A stone house from a real project, the same one as in the real example of `floor-plans`. This is how it went, step by step.

#### 1. The plan

I started from the black and white sheet I made with `floor-plans`. From there comes `planta.json`, where every wall and every piece of furniture has its measurements.

<p align="center"><img src="docs/media/plan.png" alt="Black and white sheet of a stone house, with dimensions" width="440"></p>

#### 2. The house in 3D

Blender builds the house from that file, with the materials and furniture from the skill's library. Looking at it from above with no roof, I check that everything sits where the plan says.

<p align="center"><img src="docs/media/model-3d.jpg" alt="The same house in Blender, seen from above with no roof, with furniture" width="460"></p>

#### 3. From render to photo

On the left, the Blender render. On the right, the same image after Nano Banana in Google Flow. The AI changed the finish, even the view through the window. The bed and the window are still in their place and no wall moved.

<p align="center"><img src="docs/media/render-blender.jpg" alt="Bedroom with stone walls, Blender render" width="49%"> <img src="docs/media/render-finished.jpg" alt="The same bedroom with a photographic finish" width="49%"></p>

#### 4. The walkthrough

A few seconds of the video, which is one single take of a minute and a half. The camera and the geometry come from Blender. The AI only painted a few stills, and a program in the skill carried that finish to every frame with the exact depth of the model. That is why the house does not warp as the camera moves. The GIF is scaled down: the original video is 1280x720.

<p align="center"><img src="docs/media/walkthrough.gif" alt="The camera moves towards the front of the stone house" width="640"></p>

### Requirements

| Program | For | Cost |
|---|---|---|
| Claude Code | It runs the skill | A Claude account with a paid plan or API credits |
| Blender 5 (tested on 5.3.1) | 3D model, stills and renders | Free (blender.org) |
| Python 3.9 or newer, with numpy and Pillow | The checks and everything that runs without Blender | Free (`pip3 install numpy pillow`) |
| ffmpeg | Videos and contact sheets | Free (`brew install ffmpeg`) |
| ezdxf, optional | Laying a DXF over the model (`superponer.py`) | Free |
| Google Flow with Nano Banana, optional | The photographic finish of stills | Stills cost 0 credits when this was written; video edits do cost credits. Read the cost Flow shows before every generation |

A computer with a good GPU helps: on an M2 Max Mac, one 1280x720 Cycles frame takes about 18 to 35 seconds.

### The furniture and materials library

The skill comes with a catalogue of 101 pieces of furniture, fixtures and plants (`biblioteca/catalogo.jpg`) and 95 materials (`biblioteca/materiales.jpg`). The repository ships what may be shared and is light: the catalogue, the material list, the pictures and our own textures. The rest is downloaded: `python3 scripts/fetch_library.py --list` says what is missing, and `python3 scripts/fetch_library.py` downloads the free CC0 pieces from Poly Haven and ambientCG (about 650 MB).

BlenderKit furniture (beds, wishbone chair, wall-hung toilet and bidet, shower, taps, lamps, olive, agave, grasses) comes under a license that does not allow sharing it: `biblioteca/LICENSES.md` says how to get each one with a free account. Without them the model still builds: that piece is drawn as a plain block and the program says which one is missing.

### Install

Copy the `plan-to-walkthrough` folder to `~/.claude/skills/` and run `fetch_library.py` once. Or ask Claude Code: "Install the `plan-to-walkthrough` skill from https://github.com/cgandini/agentic-skills into my skills folder, download its library and tell me if it worked". For 2D sheets, install `floor-plans` too.

### An example with the invented house

`example/` holds an invented house of 66 m² with its plan, finishes, shots and what the programs give back (`control-planta.jpg`, `alturas.jpg`, `hoja.jpg`, `fotos-con-piezas.jpg`). Copy that folder somewhere else to try it, and run the commands of the Spanish section above from there.

In the chat, something like this is enough: "With the plan-to-walkthrough skill, make the pictures of this house", plus the plan and a few photos of what the client likes. If only pictures are asked for (the usual case), the skill does not make a video.

### What it does not do yet

Several floors or stairs inside, curved walls, arches, pocket doors, finishes that change along one wall, skylights and sloping ground. The detail is at the end of `references/plan-format.md`. The questions for the client are in Spanish; the programs' warnings are in English.

---

Licencia MIT para el código y nuestras imágenes (ver `LICENSE` en la raíz del repositorio); las piezas de terceros mantienen la suya (`biblioteca/LICENSES.md`).
MIT License for the code and our own pictures (see `LICENSE` at the root of the repository); third-party pieces keep their own licenses (`biblioteca/LICENSES.md`).
