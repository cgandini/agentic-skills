# floor-plans

## Español

Láminas de arquitectura profesionales (planta, planta de techos, vistas, cortes) y archivos CAD (DXF y DWG) en blanco y negro, con el estilo de los legajos municipales de Argentina: muros cortados en negro, cuatro plumas, cotas con trazo oblicuo y coma decimal, locales numerados, planillas de locales, aberturas y superficies, y rótulo abajo a la derecha. Claude diseña la planta con criterios de arquitectura (nadie atraviesa un cuarto para llegar a otro, zonas separadas, orientación, servicios agrupados), busca referencias en ArchDaily y dibuja.

**Para quién:** arquitectas y arquitectos, estudios, desarrolladores inmobiliarios, constructoras y cualquiera que necesite mostrar o comparar opciones de una casa antes de encargar el proyecto.

**Límite honesto:** son láminas de **anteproyecto**, para pensar, comparar y mostrar. No reemplazan a una profesional matriculada: un plano para presentar en el municipio lo firma y lo responde alguien con matrícula. La skill explica qué tiene que tener ese legajo (`references/conventions.md`), pero nunca presenta sus láminas como aprobadas, y marca "[A CONFIRMAR]" lo que nadie confirmó.

### Un ejemplo real

Una casa de piedra de un proyecto real. Arranqué de este dibujo de la planta, en colores y sin cotas:

<p align="center"><img src="docs/media/drawing.jpg" alt="Dibujo de la planta de una casa de piedra, en colores y sin cotas" width="460"></p>

Con la skill lo pasé a esta lámina en blanco y negro, con los muros cortados en negro y todas las cotas. Para publicarla le recorté el rótulo. La misma lámina sale también en DXF y DWG, para seguir trabajando en cualquier programa de CAD.

<p align="center"><img src="docs/media/cad-sheet.png" alt="Lámina en blanco y negro de la misma casa, con cotas y locales numerados" width="600"></p>

### Qué necesitás

| Programa | Para qué | Costo |
|---|---|---|
| Claude Code | Es el que usa la skill | Cuenta de Claude con plan pago o créditos de API |
| Python 3.8 o más nuevo | Geometría y láminas. El ejemplo no necesita nada más | Gratis |
| Google Chrome o Chromium | Imprimir las láminas a PDF | Gratis |
| poppler (`pdftoppm`) | Pasar el PDF a PNG | Gratis (`brew install poppler`) |
| ezdxf, opcional | Archivos DXF | Gratis (`python3 -m venv ~/.venvs/cad && ~/.venvs/cad/bin/pip install ezdxf`) |
| LibreDWG, opcional | Pasar de DXF a DWG | Gratis (`brew install libredwg`) |
| PyMuPDF, opcional | Cambiar un plano que llega como PDF vectorial (`scripts/edit_pdf.py`) | Gratis (`pip3 install pymupdf`) |

Si el Python con ezdxf no es el de siempre, poné su ruta en la variable `CAD_PYTHON`.

### Instalación

Copiá la carpeta `floor-plans` a `~/.claude/skills/`. O pedíselo a Claude Code: "Instalá la skill `floor-plans` de https://github.com/cgandini/agentic-skills en mi carpeta de skills y decime si quedó". Si también vas a hacer renders o recorridos, instalá `plan-to-walkthrough` al lado: las dos leen el mismo `planta.json`.

### Un ejemplo con la casa inventada

`example/planta.json` es una casa inventada de unos 66 m²: estar y cocina, baño, un dormitorio girado y una galería. Desde la carpeta de la skill:

```bash
python3 example/draw_plans.py example/planta.json salida/      # salida/planos.html, 2 láminas A3
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu \
  --no-pdf-header-footer --print-to-pdf="$PWD/salida/planos.pdf" "file://$PWD/salida/planos.html"
pdftoppm -r 152 -png salida/planos.pdf salida/lamina                  # salida/lamina-1.png y -2.png
~/.venvs/cad/bin/python example/plans_dxf.py example/planta.json salida/   # salida/planos.dxf
dxf2dwg -y salida/planos.dxf -o salida/planos.dwg
```

Lo que sale se ve en `example/sheet-model.jpg` (planta 1:50) y `example/sheet-model-roof.jpg` (planta de techos). `draw_plans.py` termina con error si algún texto de cota pisa una línea.

En el chat alcanza con algo como: "Con la skill floor-plans, dibujame la planta de esta casa" y el plano o la foto del croquis. Para una casa nueva, contale el terreno, la orientación, quién vive y qué necesita: propone 2 o 3 opciones distintas, cada una con su recorrido explicado.

### Lo que todavía no hace

- Dibuja planta y planta de techos completas. Vistas y cortes se arman con las mismas herramientas (`example/plan_sheet.py`), pero el ejemplo no los trae.
- Las láminas salen en castellano, como los legajos de los que sale el estilo.
- Una sola planta por casa: sin escaleras ni varios niveles en el ejemplo.

## English

Professional architectural sheets (floor plan, roof plan, elevations, sections) and CAD files (DXF and DWG) in black and white, in the style of Argentine municipal sets: cut walls in solid black, four pens, oblique-tick dimensions with a decimal comma, numbered rooms, tables of rooms, openings and areas, and a title block at the bottom right. Claude designs the layout with architectural criteria (no room is crossed to reach another, separate zones, orientation, grouped services), looks for references on ArchDaily, and draws.

**Who it is for:** architects, studios, developers, builders, and anyone who needs to show or compare options for a house before commissioning the project.

**Honest limit:** these are **preliminary design** sheets (anteproyecto), to think, compare and show. They do not replace a licensed professional: a plan submitted to a municipality is signed by someone licensed who answers for it. The skill explains what such a set must contain (`references/conventions.md`), but never presents its sheets as approved, and marks "[A CONFIRMAR]" what nobody confirmed.

### A real example

A stone house from a real project. I started from this drawing of the plan, in colour and with no dimensions:

<p align="center"><img src="docs/media/drawing.jpg" alt="Colour drawing of the plan of a stone house, with no dimensions" width="460"></p>

With the skill I turned it into this black and white sheet, with the cut walls in solid black and every dimension. I cropped the title block before publishing it. The same sheet also comes out as DXF and DWG, to keep working in any CAD program.

<p align="center"><img src="docs/media/cad-sheet.png" alt="Black and white sheet of the same house, with dimensions and numbered rooms" width="600"></p>

### Requirements

| Program | For | Cost |
|---|---|---|
| Claude Code | It runs the skill | A Claude account with a paid plan or API credits |
| Python 3.8 or newer | Geometry and sheets. The example needs nothing else | Free |
| Google Chrome or Chromium | Printing the sheets to PDF | Free |
| poppler (`pdftoppm`) | PDF to PNG | Free (`brew install poppler`) |
| ezdxf, optional | DXF files | Free (`python3 -m venv ~/.venvs/cad && ~/.venvs/cad/bin/pip install ezdxf`) |
| LibreDWG, optional | DXF to DWG | Free (`brew install libredwg`) |
| PyMuPDF, optional | Changing a plan that comes as a vector PDF (`scripts/edit_pdf.py`) | Free (`pip3 install pymupdf`) |

If the Python with ezdxf is not your usual one, put its path in the `CAD_PYTHON` variable.

### Install

Copy the `floor-plans` folder to `~/.claude/skills/`. Or ask Claude Code: "Install the `floor-plans` skill from https://github.com/cgandini/agentic-skills into my skills folder and tell me if it worked". If you will also make renders or walkthroughs, install `plan-to-walkthrough` next to it: both read the same `planta.json`.

### An example with the invented house

`example/planta.json` is an invented house of about 66 m²: living and kitchen, bathroom, a bedroom set at an angle and a gallery. From the skill folder, run the commands of the Spanish section above (the same commands). The result is in `example/sheet-model.jpg` (plan at 1:50) and `example/sheet-model-roof.jpg` (roof plan). `draw_plans.py` exits with an error if any dimension text lands on a line.

In the chat, something like this is enough: "With the floor-plans skill, draw the plan of this house", plus the plan or a photo of the sketch. For a new house, describe the site, the orientation, who lives there and what they need: it proposes 2 or 3 really different options, each with its walk-through explained.

### What it does not do yet

- It draws complete plans and roof plans. Elevations and sections are built with the same helpers (`example/plan_sheet.py`), but the example does not include them.
- The sheets come out in Spanish, like the sets this style comes from.
- One floor per house: no stairs or several levels in the example.

---

Licencia MIT / MIT License: ver / see `LICENSE` en la raíz del repositorio / at the root of the repository.
