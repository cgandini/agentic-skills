---
name: plan-to-walkthrough
description: Turn an architectural floor plan plus a few reference photos into a 3D model in Blender, photographic stills and a realistic walkthrough video whose geometry matches the plan, with the materials and furniture the client wants. Use when the user asks for a walkthrough, a render, an animated render, a video from the plan, a tour of a house, cabin, office or shop ("recorrido", "video del proyecto", "render animado", "video desde el plano", "caminata", "mejorá las imágenes"), wants to see the same project with other materials, colours or furniture, or wants to fix one that came out with moving walls, jumping furniture, a jerky camera, or light, shadows or a landscape that change along the video. Covers the questions and references to ask for, the heights and roof that a plan does not show, the finishes sheet and its board, reading the plan, the 3D model and its light, the camera as one continuous take, the grey preview, the photographic finish at no cost, the automatic checks and the final edit. For 2D plan sheets use floor-plans. Needs Blender; produces preliminary-design images, not construction documents.
---

# Plan to walkthrough: from floor plan and photos to video

Version 1.1 (2026-12-30). The whole path, from a CAD plan to the finished film, was run on a real house of 165 m2 (**one continuous take of 137 seconds**, 3,296 frames, no paid generation in the film), the pictures also on a second one of 163 m2, and the camera and the finish on a lakeside cabin (96 seconds). Not tried yet: several floor levels, and a real house in L with a pitched roof. Evidence: `references/learnings.md`.

What it gives is images for a preliminary design (anteproyecto): to approve a project with a client, sell it or show it. It is not a construction document and it does not replace a licensed architect: every height or measure nobody confirmed stays marked as assumed.

## 0. Requirements and the library

| Tool | For | Cost |
|---|---|---|
| Blender 5 (tested on 5.3.1; `B` below) | The 3D model, stills and every render | Free (blender.org) |
| Python 3.9+ with numpy and Pillow (`P` below) | Every check and every program that runs without Blender | Free |
| ffmpeg | Videos, contact sheets | Free |
| ezdxf, optional | `superponer.py`, to lay a DXF over the model (same `CAD_PYTHON` as `floor-plans`) | Free |
| Google Flow with Nano Banana, optional | The photographic finish of stills (section 6). Stills cost 0 credits when this was written; video edits cost credits | Account needed; read the cost Flow shows before every generation |

`B` is the Blender binary (on macOS `/Applications/Blender.app/Contents/MacOS/Blender`, on Linux and Windows `blender`). `P` is a Python with numpy and Pillow, such as `/opt/homebrew/bin/python3` on a Mac with Homebrew; the macOS system one has neither.

**The library is not complete in the repository.** It ships the catalogue (`biblioteca/catalogo.json`, `catalogo.jpg`), the material list (`materiales.json`, `materiales.jpg`) and our own textures. The rest is third-party and heavy:
- Free CC0 textures, skies, plants and stones from Poly Haven and ambientCG: `P scripts/fetch_library.py` downloads them (about 650 MB; `--list` says what is missing, `--dry-run` downloads nothing).
- BlenderKit furniture and fixtures (beds, wishbone chair, wall-hung toilet and bidet, shower, taps, lamps, olive, agave, grasses): their licence does not allow redistribution. `biblioteca/LICENSES.md` lists them, with how to get each one.

Without them the model still builds: a piece whose model is missing is drawn as a plain block, a material whose texture is missing gets its plain colour, and `modelo.py` warns about each one. Never redistribute a `.blend` that contains BlenderKit pieces (not to a client either).

**Read first:** `references/corrections.md` (corrections from earlier houses: rooms, pictures, order of work) and look at `biblioteca/catalogo.jpg` (furniture, fixtures and plants that are ready to use) and `biblioteca/materiales.jpg`. **Whatever is designed or learned goes back into the library: section 9b.**

**If only pictures are asked for, not a film** (the usual case): sections 2 and 4, then `fotos.py`. Everything about the camera path, the finish and the edit is left out.

## 1. The idea in five lines

1. **The 3D model decides the geometry and the camera.** It comes from the plan. No AI step may change it.
2. **The photos decide the look**: materials, furniture, light, landscape. They never decide geometry, unless they are photos of that same building.
3. **The film is one continuous take**: the camera walks from room to room through the real doors, and nothing is skipped. Cuts read as "missing scenes". Separate shots of 5 to 8 seconds are only for a finish that needs an AI video generator, or for clips that a web page opens one by one.
4. **Everything is approved cheap before it is made expensive**: plan over model, board of materials, one still per room, grey video, ten finished seconds, then the rest.
5. **What the model does not define, the AI invents.** If a lamp, a roof edge, the joints of a stone wall or a view matters, it goes in the model, not in the prompt.

**Three sheets, never mixed**: the house (`planta.json`), the finishes (`acabados.json`) and the walk (`recorrido.json`). That is what makes it possible to change a sofa, a stone or the hour without starting again: `acabados.py` compares two finishes sheets and says what has to be redone.

## 2. What to ask for at the start

Required: the plan (image, PDF, DWG or DXF) and 3 to 10 photos. Then get these from the plan itself, and ask only for what is missing, in one message:

| Data | If nobody knows |
|---|---|
| One real measurement, to scale the plan | Calibrate on a door (0.80 to 0.90 m) or a double bed, and say so. Two references that disagree by more than 5% are a question for the client |
| Heights and roof (below) | `alturas.py` has a usual value for each; it stays marked as assumed until somebody confirms it |
| North and what each side looks at | Ask: it decides the light and every window view |
| What the video must show, in what order | Entrance, social rooms, main bedroom and bath, outside |
| Where it will be shown (web, feed, stories) | 16:9; leave the centre safe for a 4:5 crop |

**Also ask what changes walls**: setbacks on the four sides, car, drying area, bathtub or shower, television, a photo of a facade and of a garden they like. The list is in `references/corrections.md`.

Each photo gets one line saying what it decides ("photo 3: stone and joints", "photo 5: view to the lake"). If two photos disagree on the same thing, pick one and say which.

**A floor plan says nothing about heights, so with only a plan always ask.** Ask first for sections, elevations or outside photos: they answer most of it. Then, for what they do not show:

- **Roof**: which kind (flat, flat behind a low wall, one slope, gable, hip, butterfly), if every part of the house has the same one, height inside at its lowest and highest point, which side it falls to, how far it goes past the walls, thin or thick edge.
- **Ceilings**, room by room: flat and at what height, or following the roof; exposed beams; double height.
- **Openings**: sill and top of each window, height of the doors, any that reach the ceiling.
- **Walls that stop short**, railings; **levels**, steps to get in, slope of the ground; **other floors**, mezzanine.
- **What hangs or stands high** and a plan leaves out: wall cupboards, shelves, hood, lamps, chimney, skylights, pergola.

`P alturas.py` prints these questions in Spanish. With a `planta.json` it asks only for what nobody answered, naming each window and room, and lists what was assumed with its figure. Write who said each thing in `"de_donde"` (`references/plan-format.md`): **a height nobody gave never passes as a fact**, and `modelo.py` warns until it is confirmed. If they do not know which roof they want, do not explain it: `--techos` draws their own house with four roofs and they choose by letter.

Send heights and finishes in the same message, heights first. Keep it short: what the photos already show is not asked, and for the small things send the assumed value and ask to correct it.

**Then the finishes**: `references/finishes.md` has the questions (materials, furniture, hour, view, what may be proposed, and one or two photos of what they do NOT want). Start the sheet with what the brief and the photos already say; `P acabados.py acabados.json` prints only what is missing, in Spanish, for one single message. Without references, do not ask twice: show one room in three versions and let them choose.

## 3. The stages and their gates

A gate is a file the user or the client looks at. Do not start a stage before the previous gate is approved. Skipping the grey video is what cost the most in the first real project.

| Stage | Output | Gate |
|---|---|---|
| 1. Plan to model | `planta.json`, `modelo.blend`, `control-planta.jpg`, `alturas.jpg` | **A**: the model from above with the plan's lines on top, wall over wall; and the four sides with their heights, nothing important left in orange |
| 2. Finishes | `acabados.json`, `tablero.jpg` | **B**: the board, every material with its real colour and where it goes |
| 3. Look | One finished still per room | **C**: contact sheet, all rooms side by side |
| 4. Camera | `recorrido.json`, grey video at 24 fps with a clock | **D**: the grey video and the plan with the path drawn |
| 5. Pilot | Ten finished seconds, with a window and a door in them | **E**: base and finished, side by side |
| 6. Production | The whole take | Automatic checks (section 7), then every window enlarged |
| 7. Delivery | Final video, web and feed versions | **F**: the video |

Stages 2 and 4 do not depend on each other: do them at the same time.

## 4. The model

- Write the plan as `planta.json` (format in `references/plan-format.md`, a full example in `example/`) and build it with `scripts/modelo.py`. A change in the plan is a change in that file, never a patch in the .blend.
  - `P modelo.py planta.json` checks the plan in a second, without Blender. It names what is wrong: an opening past the end of its wall, a wardrobe across a door, a room without a door, a wall that stops short of another.
  - `B -b -P modelo.py -- planta.json` builds `modelo.blend`, checks that it is closed, draws `control-planta.jpg` and `control-fachadas.jpg` (four sides, and two views from above where the ridges and valleys show; gate A) and starts `recorrido.json`. After changing the plan, add `--actualizar`.
  - It is a clean model with real sizes. **Furniture comes from the library**: `"pieza": "sofa"` on a piece of `planta.json` replaces the block with a real sofa, at the size of the plan. There are 101: living, kitchen, bedroom, bathroom, dressing room, lamps, garden (some need the downloads of section 0). Names, sizes and options in `biblioteca/catalogo.json`, pictures in `biblioteca/catalogo.jpg`. Another model of your own goes through `asset`.
  - Materials with these names need no definition: they are in `biblioteca/materiales.json` with their texture (roble, marmol, porcelanato, deck, pasto, agua, lino..., piedra fachada). Change only what this house does differently.
  - With a CAD file, `P superponer.py plano.dxf planta.json` draws its lines in red over the model: wall over wall.
  - `P alturas.py planta.json --lamina alturas.jpg` writes the heights on the four sides, with who said each one, and what was assumed in orange. It is the only gate where a wrong ceiling or roof shows before the camera is inside.
  - A house in L, T, U or Z: if all its wings have the same roof, draw one roof over the whole outline and the valleys come out by themselves. If one wing is lower, it is another roof with `entra_en`.
  - It does not cover several floor levels, curved walls or pocket doors. Those need a model made by hand, with its own hook.
- **Stills**: `P fotos.py planta.json --proponer` writes a first camera for every room. `B -b -P fotos.py -- fotos.json todas 960 24 pruebas` and `P fotos.py --hoja pruebas hoja.jpg` give a sheet of all of them in a few minutes. Correct the cameras, then `todas 1920 64 finales`.
- If a model already exists, use it, and check it with `--rendijas` before anything else.
- Real openings in their real place, with their sill and lintel heights. Doors that the camera crosses are open.
- Furniture where the plan draws it, at real size. Loose objects that appear in two shots exist in the model.
- **No gaps.** A slot of a few centimetres between a wall and a window frame shows as a bright line, and the AI finish fills it differently in every shot. Run `previa.py --rendijas`: from inside a room, a ray may only leave through glass or through an open door. Joints that do not let light through still show as black lines on a facade once it has materials: look at every window in the stills.
- The view through each window is part of the model (terrain, photo backdrop wide enough for every angle). Look at it from every shot: a photo backdrop shows its cut edge from the side.
- **Materials and light come from the finishes sheet**: `P acabados.py acabados.json --planta planta.json`, then `modelo.py --actualizar`. Every pattern (stones, boards, tiles) exists in the model with its real size: the AI refines a stone, it never decides where it is. `references/finishes.md`, section 4, has the light and the numbers that make the 3D look good before any AI.
- Free assets: Poly Haven and ambientCG (CC0), BlenderKit free. Keep a `LICENSES.md` in the project.

## 5. The camera

### One continuous take (default)

1. `B -b -P mapa_libre.py -- recorrido.json --gancho escena_x.py --zona x0,y0,x1,y1 --out mapa.npz` loads the model once and saves where a person can walk. Draw the map with a metre grid, look at it, and design the path on it: each try takes a second, without Blender.
2. In `recorrido.json`, one shot with `"tipo": "continuo"` and `"paradas"`: a list of keys with `dur` (seconds from the previous one), `p`, `rumbo`, `cabeceo`, `lente` and `nombre`. **The speed of each stretch is its `dur`**: that is what gets edited when someone says "faster here". Limits: `"continuo": {"giro": 42, "vel": 2.4, "ojos": 1.6, "holgura": 0.25}`.
3. `previa.py --fotos 48` gives a contact sheet of the whole take in about two minutes. Then the full grey frames (`--rango A:B` splits them in lanes) and `borrador.py`, which writes the clock and the name of each stretch on the video, so the client can answer "second 48".

- `rumbo` is not wrapped: 180 to 270 turns right, 180 to -90 turns left. Plan the turns so the camera keeps turning the same way; every change of direction costs seconds.
- At eye height the camera may glide over low furniture (coffee table, armchairs). Walls, trees and tall furniture still count.
- Look for frames where a bare wall fills the picture: they happen when leaving a room. Turn first and walk after, or aim at the door across the room.
- Keep half a metre or more from plants at eye height.
- Something that falls or closes: `"techo_s": [start, end]`, with `"techo_curva": "golpe"` for a real fall that speeds up (about one second), and it must start outside the picture.
- The opening is the 3D model seen from above. No 2D sheet unless it is asked for (it was tried and taken out on the first real project).

### Separate shots

Limits. They live in `recorrido.json`, and `scripts/camara.py` refuses a path that breaks them:

| | On foot | Aerial |
|---|---|---|
| Duration of a shot | 5 to 8 s | 5 to 8 s |
| Speed | up to 1.0 m/s, 0.6 inside rooms | no peak above 1.5 times the mean |
| Turn | up to 15 degrees/s and 60 degrees per shot | up to 12 degrees/s |
| Lens | one per shot, never changes while moving | same |
| Height | 1.60 m over the floor under the camera; it follows steps | free |
| Clearance | 0.35 m, or 0.25 m through a door | |

- **Duration comes from the path.** Never squeeze a path into a fixed number of seconds.
- **No shot turns around to find the next room.** End the shot and cut. Keep the walking direction across the cut, so it reads as one visit.
- Order the shots as a real visit, through the real doors. Never through a wall, a window or a piece of furniture.
- Each shot starts and ends on something worth seeing. A frame full of door edge or bare wall is a failed shot even when the numbers pass.
- Give the kitchen, the main bedroom and the view two shots each before adding secondary rooms.
- **Two shots of the same place need clearly different views** (30 degrees or more, or a different distance). Otherwise the cut looks like a skip.
- **Anything that enters the picture must start outside it**, such as a falling roof. Otherwise it pops in on one frame.
- **Render the grey preview first**, with `scripts/previa.py`. Moving a camera costs minutes here and hours later.

The commands, from the project's folder (`B` and `P` as in section 0):

```
P camara.py recorrido.json                      limits, no Blender needed: seconds
B -b -P previa.py -- recorrido.json --suelo     floor heights, once per model (needs the shots written)
B -b -P previa.py -- recorrido.json --control   clearance
B -b -P previa.py -- recorrido.json --rendijas  gaps in the model
B -b -P previa.py -- recorrido.json             grey frames; run again to resume
P previa.py recorrido.json --montar             video, contact sheet, camera plan
```

A model that was not built with `modelo.py` needs its own hook, a small .py with the project's functions: add `--gancho escena_x.py`, and copy the contract from the docstring of `scripts/gancho_modelo.py`.

## 6. The look and the finish

**Base render.** Cycles, 1280x720, 24 samples. For a continuous take render **1 of every 4 frames** (`previa.py --salto 4`) plus every frame where something moves by itself (`--rango A:B`), and fill the rest with `completar_base.py`: it looks every pixel up in the rendered neighbours with the exact depth from `pases.py`, so nothing is guessed. Measured against true frames: mean error 2.0 to 2.4 of 255, when neighbouring frames differ by 7 to 14. Check it once per project with `--probar`. Never use optical-flow interpolation (ffmpeg, RIFE): it burns ghosts around windows and furniture.

In a continuous take each stop can carry `"expo"` (stops of exposure): a room needs more light than the garden, and the change is gradual between stops.

**Pictures to deliver** (sale, report, "mejorá las imágenes"): `references/improve-images.md`. Only finish improves; architecture and furniture stay in their place.

**One still per room.** Render the middle frame of a shot and finish it in Nano Banana (inside Flow, no credits) with one input image and the prompt that `P acabados.py acabados.json --pedidos pedidos.md` writes for that room: same words for the same material in every room. The base of that prompt is in `references/flow.md`. Check it with the red-line overlay. Then **take back to the model** what the still added and the client liked: the lamp, the floor tone, the roof edge.

**The finish: stills carried with exact geometry** (`references/exact-finish.md`, read it before starting). This is the default. It gives the most photographic result, costs 0 credits and cannot move a wall, because no AI produces a frame of the video.

1. `pases.py` writes the depth and the kind of surface of every frame.
2. Finish one frame of the shot in Nano Banana. Carry it to the other key frames with `proyectar_exacto.py`, finish those too, and so on: 3 stills for a slow shot, 7 to 9 for a door crossing or a moving part.
3. `proyectar_exacto.py` writes the whole shot from those stills.
4. Look at it, add a still where something is wrong, run the checks.
5. **One landscape behind all the windows** (default for any room with a view). The landscape is rendered once without the house (`gancho_paisaje.py`), finished once, and used behind every pane for as long as the room lasts (`fondos` in the finish file). Painted still by still, the same hill changes shape from window to window: it was the last defect to be solved in the first real project and the one that took longest.
6. With a lake, a pool or the sea in the picture, add `--lago`. Without it, water that no still shows keeps the mirror-like reflections of the 3D, which come out as white stains.
7. For a long take, describe it in `acabado.json` and let `acabado_continuo.py` do the routine (its docstring has every key):
   - `cobertura.py` first: finish only the moments below 60 to 70%.
   - `hibrido 680,712`: those frames with what the stills already cover. Finish them in Nano Banana, then `captura 680=screen.jpg`.
   - `cadena 0:N`: fills and finishes in blocks **while the base render is still running**, so defects show up in the first minutes and not at the end.
   - A stretch that has to be redone goes to a new revision (`parte 360:760 --rev 2`). Nothing is deleted, and `armar final.mp4` takes the newest revision of each frame.

**Last pass: light, shadows and landscape that stay still** (`references/light.md`, read it before showing any take finished with stills). Stills finished one by one never share the same light or the same hills, so walls drift from warm to grey, shadows between stones change, and the lake and the mountains turn into others while the camera moves. 0 credits:
   1. `luz_fija.py`: one light per point of the house, first at the scale of a wall, last at the scale of a stone.
   2. `vidrios.py` once, then `paisaje_fijo.py`: one landscape for the whole take. The first tool stops at 60 m, so this one is not optional when there is a view.
   3. Flow between both scales of step 1, only if specks or seams remain (`references/flow.md`).
   4. `control_luz.py` for the house and `control_paisaje.py` for the landscape. Then look at enlarged frames.

**Speed.** Faster without losing frames: same frames, higher rate (2x = 48 frames per second). Show the grey video at 1.5x too, and let the client choose there. Dropping every other frame at 24 makes a fast camera look jerky.

**Other finishes, for what this one cannot do:**
- **Blender only.** When the model already has real materials and there is no time for stills.
- **Flow "Edit this video", shot by shot.** For things that must move by themselves (people, fire, plants in the wind). It costs 12 to 24 credits per shot and it can drift or be timid. State the cost and get an OK before generating. One shot per clip, never longer than 8 s; the same references for every shot of a space; never "first and last frame" between two different pictures of a room. Details in `references/flow.md`.

## 7. Automatic checks

| Check | How | Pass |
|---|---|---|
| Camera limits | `python3 scripts/camara.py recorrido.json` | exit 0 |
| Clearance | `previa.py --control`; also runs before every render | no shot below the minimum |
| The model is closed | `modelo.py` does it after building, with random rays from every room | "closed". It finds holes that no shot has seen |
| Gaps seen by the camera, for any model | `previa.py --rendijas`, then look at `rendijas.jpg` | no red. Red on an open door means the door is missing from `puertas`, or needs a wider `vano` |
| The clip follows the camera | `python3 scripts/control_video.py base.mp4 terminado.mp4` | OK: outside limits 5% or less |
| Geometry of a still | red-line overlay (`references/flow.md`) | lines on the edges |
| No pops or flicker | `python3 scripts/control_saltos.py <3D frames> finished.mp4` | OK. LOOK means: open that frame; it can be a window coming into view |
| The light stays still | `python3 scripts/control_luz.py name clip 0 192`, and the same on the 3D render | within 10% of the render in "lento", 25% in "sombra fina" |
| The landscape stays the same | `python3 scripts/control_paisaje.py --pases ... --video ...`, then open the seconds it lists | colour under 1.5, detail over 0.95; no edge that slides |
| Same look between shots | contact sheet: last frame of each shot beside the first of the next | same stone, floor, roof edge, lamps and hour of the day |

A very high score (above 0.9) in `control_video.py` can also mean that Flow changed almost nothing. Look at the picture too.

If a shot fails twice with the same base, fix the base or the camera. Do not write a longer prompt.

## 8. The edit

- `P montar_final.py recorrido.json --clips <finished shots> --out final.mp4` joins the shots with straight cuts and lays the 2D sheet over the first one. The sheet goes on last, so no AI step touches it.
- A continuous take needs no edit. What follows is for separate shots, or for an opening sheet if it is asked for.
- Opening: the 2D plan laid exactly over the first top view of the model, then a cross-dissolve. It needs no AI because both match.
  - The plan is **black and white, like a sheet on paper**: frame, few dimensions, title block, black walls, thin grey furniture. Never a coloured plan. Follow the drawing conventions of `floor-plans`.
  - Draw it for the screen, not for print: at the size of the video no line thinner than 1 px, room names 15 px or taller, no tables, no numeric scale.
  - Take its geometry from the model that is rendered, so walls and furniture fall on top of each other in the dissolve.
  - In `recorrido.json`, `"apertura"` sets the timing: `fijo_s` seconds of sheet alone, then the paper dissolves in `funde_s` while the lines stay drawn on the model, and `lineas_s` later (default 0) the lines are gone too. 2.0 / 2.0 / 1.2 in a 7 s shot reads well: the lines prove that plan and house match.
- Straight cuts between shots. No cross-fades between rooms: two different spaces on top of each other look like a mistake.
- One colour grade over the whole film, after all the shots are in.
- Deliver the 16:9 master, a light web version and, if it goes to social media, 4:5 (feed) or 9:16 (stories).

## 9. Who does what, and cost

- Plan reading, model, camera and look go to the strongest model available (for example Opus). Uploading to Flow and assembling can go to a smaller one.
- One Blender render at a time per machine. Long batches can stop without an error: make them resumable and count the frames at the end.
- Reference times, on an M2 Max shared with other sessions: grey 960x540, 0.5 s per frame; Cycles 1280x720 at 24 samples, about 34 s per frame indoors. Assembling a heavy scene takes 2 to 3 minutes each time, so ask for several things in one run.
- Before producing, write down: number of shots, seconds, hours of render (time one frame and multiply), number of stills (4 to 5 per shot on average) and Flow credits, if any. Wait for the OK on credits.
- Keep the project's data (`planta.json`, `recorrido.json`, scene script) in the client's folder. This skill holds only what is general: never put a client's name, address or files in it.

## 9a. Changing a house that is already finished

The usual case after the first film: a fixture turns, a piece changes, a rail is missing. Do not start again.
1. Plan first, then `planta.json`, and the model rebuilt. Keep the old model and its passes: they say where the piece was.
2. List what shows the change: photos (also through open doors and in views from above), seconds of the film, sheets, CAD, budget texts, web page.
3. Photos: `parche_render.py` takes only what changed from the new render of the same camera. No Flow.
4. Film: work out which frames see the piece by placing it on the old depth, and render only those. Everything else stays as approved. New stills only if the camera path changes.
5. Join the new stretch, then again `luz_fija.py`, the landscape, `foto_real.py` and all the checks of section 7 **on the whole film**, looking closely at both joins.
6. A far landscape that jumps in one window: `fondo_lejos.py`.
7. Show it, and publish only after a yes.

## 9b. Every new design and every lesson goes into the library

**When a new design is made or something new is learned, it is added to the library.** Do it in the same task, without being asked; a project is not finished while a good piece lives only in its folder.

| What is new | Where it goes |
|---|---|
| Furniture, fixture, lamp or plant drawn by us | Function in `scripts/piezas.py`, name in `HACER`, entry in `biblioteca/catalogo.json` |
| A model from outside (.blend, .gltf) | File in `biblioteca/modelos/`, entry in `catalogo.json` with `"modelo": {"archivo", "solo" or "variantes", "giro", "vuelco", "manda", "mats"}`. No code: it keeps its own materials and proportions |
| Material or texture | Folder in `biblioteca/texturas/`, entry in `materiales.json`, square in `materiales.jpg`. Name it by what is seen, not by its file name |
| A solution (how a counter meets the fridge, a glazed corner, a compartment bathroom) | Its pieces as above, plus a line in the table "Rooms" of `references/corrections.md`: what, sizes, why |
| A correction or a taste of the user | `references/corrections.md` |
| A drawing rule | `floor-plans/SKILL.md`, section 2 or 3 |
| A failure of a program | Fix the script here, not only in the project |

Then: `catalogo.py` for its picture and **look at it** (facing the front, right way up, right colour, size as asked); author, licence and link in `biblioteca/LICENSES.md`, and in `biblioteca/sources.json` if it is downloaded rather than shipped. Without a clear licence it does not go in. Nothing with a client's name, address or data.

## 10. References

- `references/corrections.md`: what was corrected in earlier houses, by room, and the order that avoids rendering twice.
- `biblioteca/`: 101 pieces (`catalogo.jpg`), 95 materials (those with texture in `materiales.jpg`) and two skies, afternoon and late afternoon. `LICENSES.md` says what each one allows and which ones are downloaded (section 0). Everything new goes in it: section 9b.
- `references/finishes.md`: the questions, the finishes sheet, what makes the 3D look good, the approvals and what each change costs.
- `references/plan-format.md`: every key of `planta.json`.
- `references/exact-finish.md`: the finish, step by step: stills, chain, prompts, defects and fixes.
- `references/improve-images.md`: from render to photograph in Flow, for pictures that are delivered as pictures: what is locked, what may improve, prompt, checks. Check with `scripts/control_imagen.py`.
- `references/light.md`: light, shadows and landscape that change along the take: causes, order, commands, checks.
- `references/flow.md`: prompts, costs and mechanics of Google Flow.
- `references/learnings.md`: what was tried on two real projects and on the example house, with numbers.
- `example/`: an invented house of 66 m2 with its plan, its finishes, its shots and what the programs give back. Copy it to start. `planta-con-piezas.json` is the same house with the furniture of the library, and `fotos-con-piezas.jpg` what `fotos.py --proponer` gives for it without touching a camera.
- `scripts/`: `fetch_library.py` (downloads the free CC0 pieces of the library), `modelo.py` (plan to 3D), `piezas.py` (the library's furniture and plants), `fotos.py` (stills and contact sheet), `superponer.py` (CAD lines over the model), `catalogo.py` (picture of each piece), `alturas.py` (roof and heights: questions, who said it, sheet to approve, four roofs to choose from), `acabados.py` (finishes sheet: questions, board, prompts, cost of a change), `gancho_modelo.py` (scene hook for those models, with the light of the rooms), `gancho_paisaje.py` (the landscape without the house), `borrar_contradicciones.py` (erases in the stills what contradicts the model at the water), `limpiar_vidrios.py` (erases the strip of landscape beside frames, taps and plants), `camara.py` (limits), `previa.py` (grey video, checks and base render), `control_video.py` (does the clip follow the camera), `control_saltos.py` (pops and flicker), `control_luz.py` (same light on the same point), `control_paisaje.py` (same hills, water and sky all along), `pases.py` (exact geometry of every frame), `mapa_libre.py` (where a person can walk), `borrador.py` (draft with clock), `completar_base.py` (the frames that were not rendered, by exact depth), `cobertura.py` (what the finished stills already cover), `acabado_continuo.py` (the finish of a long take, from one file), `proyectar_exacto.py` (finished stills onto the whole shot), `luz_fija.py` (one light per point of the house for the whole take), `paisaje_fijo.py` (one landscape for the whole take: hills, water and sky), `vidrios.py` (position of the panes of glass, for the previous one), `unir_flow.py` (joins the pieces that went through Flow, without cuts), `montar_final.py` (final video), `proyectar_cuadros.py` (older version without geometry: only for a clip that has no 3D model behind it), `igualar_color.py` (colour only), `foto_real.py` (photographic look, last pass over photos and film: shutter, lens, film, grain), `parche_render.py` (a small change of the model carried onto finished photos), `fondo_lejos.py` (a far landscape that jumps in a few frames, taken from good ones), `piedra_esquina.py` (split stone that turns a corner), `suavizar_flow.py` (removes Flow's small tugs).
