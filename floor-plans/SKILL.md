---
name: floor-plans
description: Draw professional architectural plan sheets (floor plans, roof plans, elevations, sections) and CAD files (DXF/DWG) in a black-and-white house style learned from real Argentine municipal sets and a Buenos Aires tender set. Use when the user asks for a floor plan, a plan sheet, a roof plan, an elevation or section, a DWG/DXF, to redesign or compare floor-plan options, or to change a plan that already exists ("plano", "planta", "lámina", "plano de planta", "corte", "vista", "pasame el DWG", "rediseñá la planta", "compará opciones de planta", "cambiá este plano"). Covers the design rules for a good plan, references on ArchDaily, the drawing conventions, the planta.json to SVG to PDF to PNG pipeline, the CAD template and the self-check before delivering. Produces preliminary design (anteproyecto) sheets; it does not replace a licensed architect.
---

# Floor plans

Version 1.0 (2026-12-28). Sheets for a preliminary design (anteproyecto): to think a house through, compare options and show a client. A set for a building permit needs a licensed professional who signs it; this skill says what such a set must contain (`references/conventions.md`) but never presents its sheets as approved.

## 0. Requirements

| Tool | For | Check |
|---|---|---|
| Python 3.8+ | Geometry and the SVG sheets. `example/` needs nothing else | `python3 --version` |
| Google Chrome or Chromium | Printing the HTML sheets to PDF (headless) | the path below |
| poppler (`pdftoppm`) | PDF to PNG | `pdftoppm -v` |
| ezdxf (Python package), optional | DXF files | `"$CAD_PYTHON" -c "import ezdxf"` |
| LibreDWG (`dxf2dwg`, `dwgread`), optional | DWG files | `dxf2dwg --version` |
| PyMuPDF, optional | `scripts/edit_pdf.py`, to change a plan that comes as a vector PDF | `python3 -c "import fitz"` |

`CAD_PYTHON` is the Python that has ezdxf. If it is not set, the scripts use `~/.venvs/cad/bin/python` when it exists, else the Python that runs them. A clean way to get one: `python3 -m venv ~/.venvs/cad && ~/.venvs/cad/bin/pip install ezdxf`.

## 1. Who does the work

- Designing a plan or drawing sheets goes to the strongest model available (for example Opus), not a small one. A layout needs judgement at every step.
- Before delegating a layout, walk it yourself (section 2): a flawed layout in the brief gets drawn faithfully. The project's own requirements go in the brief, not in this skill.

## 2. How to design a house (general principles)

These are criteria to reason with, not a checklist: each project's site, program and client decide the plan. The one rule that is never broken is the first.

- **No room is crossed to reach another.** Circulation (hall, corridor, gallery) is its own space. You never walk through a bedroom, a bathroom or a service room to reach a different room.
- **Zoning.** Separate the social zone (living, dining, kitchen, gallery), the private zone (bedrooms and their baths) and the service zone (laundry, storage, machines). Decide how they connect and where the transitions are: the access, a hall, a corridor.
- **The access** sets up the whole house. From the entrance, a visitor should reach the social zone and a bathroom without entering the private zone.
- **Site and orientation.** Read the view, the sun (in the southern hemisphere, north is the sunny side), the prevailing wind, the slope and the climate. The rooms where people spend time get the best orientation and the view. Rooms that need neither go where there is no view.
- **Climate.** Decide which routes must stay under roof, how the house protects itself (eaves, galleries, compact volumes) and where the outdoor spaces are sheltered.
- **Grouping services.** Kitchens, bathrooms and laundry share plumbing walls where possible: it costs less and makes for a simpler, more orderly plan.
- **Light and ventilation.** Every habitable room gets a window to the outside. Bathrooms get one where possible.
- **Proportion and furniture.** Size each room for the furniture it must hold and the space to move around it. Draw the furniture to prove it fits, and check that doors and furniture do not collide.
- **Structure and building.** Align walls, keep spans reasonable, and use simple roofs. A plan that is easy to build is part of a good design.
- **Program and use.** Who lives there, how many people, and whether it is a home or a rental. The same footprint can suit a family, two couples or a host plus guests. Make that explicit when comparing options.
- **Self-check before drawing.** For each option, walk through it on paper: from the access to every room, then the day-to-day routes (bedroom to bathroom, kitchen to dining, kitchen to outside). Include that walk-through in the report.

**When a new design is made or something new is learned, it goes into the skill**, in the same task: a solution or a preference as a line in the list below (or in `plan-to-walkthrough/references/corrections.md` if that skill is installed), a drawing rule in section 3, a useful script in `scripts/`.

### Defaults learned from corrections on a real house (December 2026)

Defaults for a house, unless the brief says otherwise. If `plan-to-walkthrough` is installed next to this skill, its `references/corrections.md` has the room-by-room list, with furniture.

- **Settle the setbacks of the four sides first**, and write them on the plan. No window, patio or wrapping window on a boundary wall without saying that it has to be confirmed.
- Bathrooms in two parts: basin in an anteroom, toilet and shower inside. Two bathrooms mirror each other on one plumbing wall. Leave the spacing of toilet and bidet of the original plan alone.
- Laundry about 2.50 m wide, with its own door to a small drying patio, open to the side.
- A garden of about 1.50 m that enters between two bedrooms, with fixed glass from floor to ceiling, gives light to the corridor.
- An open study on the corridor, with the television. The living has no television.
- Bedrooms with glass doors to the garden. Bathrooms and dressing room with high, long, thin awning windows. Skylights only where no window is possible.
- Front rooms at least 1 m higher than the bedrooms (3.80 and 2.80 inside). Give beams, slab and parapet as preliminary, for the engineer.
- Covered place for the car at the side of the living.
- Guest toilet near the living, 1.50 x 1.40: counter from wall to wall opposite the door, basin and mirror **in the centre of that wall**, toilet beside the door. Write the free space in front of the toilet and warn when it is under 0.60 m.
- Laundry door in glazed aluminium, 0.90 x 2.10, opening outwards, with solid wall above it.
- "Antebaño" and "toilette" get mixed up in conversation: when a change names one, repeat which room it is, by its place, before drawing.
- Furniture in the plan is a decision, not decoration: the desk away from doors and wardrobes, no bare walls in the kitchen, the big sofa looking at the view.

## 2b. Look for references on ArchDaily before designing

Before proposing options, look at built houses in a similar context, such as region, climate, terrain, material or size. ArchDaily (archdaily.com) publishes projects with photos, floor plans and sections, and lets you filter them by URL. Plataforma Arquitectura (plataformaarquitectura.cl) is its Spanish edition, with the same projects.

**Filters by URL** (verified on 2026-12-11). The search page loads its results with JavaScript, so read it with a browser, not with a plain fetch.
- Category and country: `https://www.archdaily.com/search/projects/categories/houses/country/argentina`
- Plus material: `.../country/argentina/materials/stone`
- Plus year: `.../country/argentina/year/2024`
- Free text, for a region or a theme: add `?q=patagonia`, `?q=mountain`, `?q=cabin lake`.
- In the page, there are also filters for Architects, Area and Color.
- Other useful categories: `cabins-and-lodges`, `hotels`, `residential-architecture`.
- **For screening many projects quickly**, there is a JSON endpoint: `https://www.archdaily.com/search/api/v1/us/projects/<same filters>?q=...&page=N`. It returns area, year and location for each result. Call it from inside a tab already open on archdaily.com.
- Seen on 2026-12-11: the "stone" filter for Argentina mostly returns large houses (300 to 1500 m²). For mountain and lake settings, the best references came from the Chilean lakes and from Patagonia.

**First decide the scope of the job.** It changes what you search for and what you deliver.
- **Editing part of an existing project** (restructuring the bedroom wing, redoing a kitchen):
  - Everything that was not asked about stays as it is.
  - Search only for that module: rooms with the same program and a similar size ("a bedroom wing of 2 bedrooms + 2 baths, about 80 m²").
  - In each reference, judge only that part of its plan.
  - Deliver options for the module, drawn inside the existing project, plus the current plan for comparison.
- **A new project:**
  - Search for whole houses in a similar context (region, climate, terrain, program, size).
  - Look for different approaches: compact or spread out, in pavilions, courtyard, linear.
  - Deliver 2 to 3 complete concepts that really differ from each other, not variations of one idea.
- If it is not clear which case applies, the request usually says so: "reestructurar", "mejorar esta parte", "cambiar el ala" (edit) against "un proyecto nuevo", "una casa para..." (new). Ask only if it is truly ambiguous.

**How to use it:**
1. Choose 2 to 3 searches for the scope you decided: the region, the terrain (mountain, lake, slope), the material (stone, wood, concrete), and the size of the module or of the whole house.
2. Open 5 to 8 relevant projects. In each, read the floor plan and section from the gallery (the images titled Plan or Section) and the technical sheet (area, year, architects).
3. Write a short table: project, link, area, and what to learn from it (zoning, use of the view, shelter from the climate, a construction detail).
4. Present it as inspiration, citing each project and its architects. Never copy a plan: take ideas from it.

Work in a new tab and close it when you finish. Do not log in or accept anything beyond the cookie banner (decline what is optional). Do not put images in the deliverable without saying where they come from.

## 3. Drawing conventions (black and white)

**Pens:**

| Pen | mm | Used for |
|---|---|---|
| PEN_F | 0.12 | dimensions, hatching, reference lines |
| PEN_T | 0.20 | openings, furniture, table rules |
| PEN_M | 0.35 | elevation outlines, roof, table frames |
| PEN_G | 0.60 | terrain, sheet frame, title block |

**Walls and lines:**
- Cut walls are solid black.
- Exterior walls are 0.20 to 0.30 m; partitions are 0.10 to 0.15 m.
- Furniture and fixtures are thin grey lines. No colour.

**Text and rooms** (the sheets are in Spanish, as the sets this style comes from):
- Font: Arial Narrow.
- Rooms: a number in a circle, the name, net m² (inside the walls) and NPT ±0,00.

**Openings:**
- Codes P-01... for doors and V-01... for windows.
- Each code has a row in the openings table: type, width x height, sill.
- Draw the door swings.

**Dimensions:**
- Overall chains with the total on at least two sides, plus partial chains. Oblique ticks, decimal comma, 2 decimals.
- The note: "Las cotas prevalecen sobre las medidas a escala. Verificar en obra."

**Sheet and title block:**
- A north arrow on every plan; if the true north is unknown, mark it "N (a confirmar)".
- An arrow toward the main view when it helps (for example, LAGO).
- A scale bar. Plans at 1:100 on A3 landscape, or 1:50 for municipal sets and small houses.
- The title block (rótulo) bottom right, with: obra, ubicación, contenido, escala, fecha and "Lámina N de T".
- Tables: a planilla de locales (Nº, local, m²) and a surface summary: cubierta, semicubierta (eaves and galleries count at 100 %) and descubierta.
- For an image traced as a plan, add: "Medidas aproximadas, escaladas desde la imagen. Verificar."

The full detail, and what a municipal set requires (title block 18 x 30, the municipality's checklist, the ventilation table), is in `references/conventions.md`.

## 4. Pipeline

1. **Geometry** in metres. Write the house as a `planta.json` (the format of `plan-to-walkthrough`, `references/plan-format.md` there; `example/planta.json` here): walls on their axes, openings by wall and distance, rooms, furniture, roofs. One file feeds the sheets, the CAD and, if wanted, the 3D model. If the plan comes from an image, calibrate it on a known object (a double bed is 1.60 x 2.00; a single bed 0.90 x 1.90), cross-check with a second object, and report the m/px.
2. **Drawing**: SVG in an HTML file, one A3 sheet per page. `example/house.py` turns `planta.json` into 2D geometry (wall pieces cut at the openings, door swings, net room areas, roof outlines with eaves, areas on a 2 cm grid); `example/plan_sheet.py` has the drawing helpers (`cota`, `cadena_h`/`cadena_v`, `circ_num`, `rotulo_local`, `simbolo_nivel`, `norte`, `barra`, `rotulo`, `tabla`, `verificar`); `example/draw_plans.py` draws the plan and the roof plan of the example house. Copy them into the project and adapt the sheet; do not import from the skill folder.
   ```
   python3 example/draw_plans.py planta.json out/        writes out/planos.html; exit 1 if any dimension text lands on a line
   ```
3. **PDF** (on a Mac the binary is `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`; on Linux `google-chrome` or `chromium`):
   `<chrome> --headless=new --disable-gpu --no-pdf-header-footer --user-data-dir=<tmp>/chp --virtual-time-budget=8000 --print-to-pdf=out/planos.pdf file://<absolute path>/out/planos.html`
   Then delete the temporary profile.
4. **PNG:** `pdftoppm -r 152 -png out/planos.pdf out/lamina`. Look at copies downscaled to 1600 px or less, plus crops of every corner.
5. **CAD:**
   - `"$CAD_PYTHON" example/plans_dxf.py planta.json out/` starts from `templates/architecture-template.dxf` (`ezdxf.readfile`), draws in model space in metres on the A-* layers, uses the dimension style ARQ50 (ARQ100 at 1:100) and fills in the A3 title block in paper space.
   - Convert to DWG with `dxf2dwg -y out/planos.dxf -o out/planos.dwg`, and check it with `dwgread out/planos.dwg -O json -o /dev/null`, which must end in SUCCESS.
6. **Comparison:** when there are options, add a JPG with the plans side by side, cropped to the house, about 2400 px wide.

### Changing a plan that already exists

- Work on the vector file, never on a tracing of the picture. If the source is a vector PDF, `scripts/edit_pdf.py` reads its lines and lets you delete, cut, move, mirror and draw in metres, and writes PDF, PNG, DXF and DWG. Keep one script that applies every change in order: each new request is one more step, and the earlier ones stay.
- After moving or deleting something, look at that corner enlarged (180 to 200 dpi): loose lines, a dimension that measures the old wall, hatching left behind, labels over lines, the dashed line of the boundary.
- One change touches several sheets: plan, elevations, section, areas, notes, title. If an opening changes, its elevation changes.
- If there is a 3D model (`plan-to-walkthrough`), change `planta.json` in the same step and check it with its `superponer.py`.
- Name the file by what makes the version different (`plano-v2-patio-tendedero`), and keep only the last one plus the ones it is compared with.

## 5. Before delivering

- Walk through each option (section 2): no room is crossed to reach another.
- No text overlaps a line, especially dimension text and room labels (`verificar()` in the example; `draw_plans.py` exits 1 on a clash).
- The four sides have an elevation if they have openings that were discussed.
- Say in the message what the change drags along (area, light, structure, boundary), and what has to be confirmed with the architect or the municipality.
- Areas add up: the room sum plus walls is about the covered total.
- Mark what is assumed ("[A CONFIRMAR]") and say that the sheets are a preliminary design.
- Send the PNGs to the user (often on a phone), plus the PDF and the DWG.

## 6. References

- `references/conventions.md`: what real municipal and tender sets contain, and what to apply to a client sheet and to a future municipal set.
- `example/`: an invented house of about 66 m² (living and kitchen, bathroom, a bedroom at an angle, gallery), its `planta.json`, the scripts, and `sheet-model.jpg` and `sheet-model-roof.jpg`, the plan and roof sheets they produce. This is the approved style.
- `templates/architecture-template.dxf` and `.dwg`. Regenerate them with `"$CAD_PYTHON" templates/create_dxf_template.py templates/`. They have 25 layers with pens, the ARQ text style, the ARQ100 and ARQ50 dimension styles, metres as units, and an A3 layout with frame, title block and a 1:100 viewport.
- If the user has real sets of their own to learn from, study them as `references/conventions.md` does. They carry owners' names, addresses and cadastral data: use them as a style reference only, and never copy that data into a deliverable or into this skill.
