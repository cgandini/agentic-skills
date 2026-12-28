# The finishes sheet: what the client expects, before anything is rendered

A render looks right at the first try when three things were decided before it: the materials, the light and what is seen outside. They are asked for, written in one file (`acabados.json`), shown as a board and approved. Everything else reads that file: the 3D model takes the materials, Flow gets its prompts, and a later change says what has to be redone.

There are three sheets, and they do not mix:

| Sheet | File | Says | Change it when |
|---|---|---|---|
| House | `planta.json` | walls, openings, rooms, where each piece of furniture stands | the plan changes |
| Finishes | `acabados.json` | materials, colours, light, view, which model of each piece, loose objects | taste changes |
| Walk | `recorrido.json` | the camera: stops, speeds, order | the film changes |

`P` is a Python with Pillow, such as `/opt/homebrew/bin/python3`.

## 1. The questions

Copy `example/acabados.json`, fill in what the brief already says, and run `P acabados.py acabados.json`. It prints **only what is still missing**, in Spanish, ready to send in one message. Never send the full list if the photos already answer half of it.

What has to be known at the end:

1. **3 to 10 reference photos, and what is liked in each one.** "This photo" is not an answer: one photo can be there for the stone and another for the light. Write it as `"toma"`.
2. **One or two photos of what they do NOT want.** It saves more rounds than any other question.
3. **Materials**: walls, floor, ceiling, joinery, counters, fabrics, outside floor. Brand or model if there is one.
4. **Furniture**: the style, and the pieces that must be there. A photo or a link of each piece that matters.
5. **Hour and weather.** Low sun, flat grey or lights on at dusk are three different films, and changing it later redoes everything.
6. **What is seen from each window.** Photos of the plot, with the direction they look at.
7. **What may be proposed** (cushions, plants, objects on a shelf) and what must be exactly what they chose.

If they have no references: do not ask again. Render the same room with three sheets (light and warm, dark and rustic, white and minimal), 1 still each, and let them choose and mix. It costs minutes, because only the materials change.

If two photos contradict each other, say which one was followed for each thing.

## 2. The sheet

```json
{
 "proyecto": "...", "estilo": "claro, cálido", "hora": "tarde, sol de costado",
 "luz_en": "soft late afternoon sunlight, warm, true contact shadows", "edificio_en": "small single-storey house",
 "referencias": [{"archivo": "fotos/02.jpg", "toma": "la piedra y sus juntas"}], "evitar": [{"archivo": "fotos/09.jpg", "por": "muy brillante"}],
 "inventar": "objetos chicos de cocina; nada de cuadros",
 "paisaje": {"es": "lago y cerros", "en": "a turquoise lake, ochre hills, snowy mountains behind", "fijo": true},
 "materiales": {
  "piedra": {"nombre": "Muro de piedra", "color": "#A3917A", "textura": "texturas/stone_wall", "medida": 2.2, "tenir": 0.9, "rugosidad": 0.9,
             "en": "irregular natural sandstone in ochre and grey, deep dark joints", "piezas": "wall stone",
             "muestra": "fotos/piedra-recorte.jpg", "referencia": "fotos/02.jpg", "modelo": ["revoque"]}},
 "muros":   {"M3": {"material": ["piedra", "piedra"]}},
 "muebles": {"sofa": {"asset": "modelos/sofa.glb", "medidas": [2.2, 0.95, 0.8]}},
 "ambientes": {
  "Cocina": {"materiales": {"Muros | Walls": "piedra", "Piso | Floor": "cemento"}, "plano": {"piso": "cemento"},
             "piezas": ["isla", "4 banquetas"], "piezas_en": ["the island", "FOUR stools"], "no_hay_en": ["wall cabinets", "second lamp"]}}
}
```

- `color` + `textura` + `tenir`: the picture gives the **grain**, the sheet gives the **colour**. `tenir` is how much grain (1 = as in the picture, 0.4 = quieter). Free textures almost never have the right colour: in the first test of this sheet the "linen" was sky blue, the "concrete" brown and the "grey stone" beige. With `tenir`, one good texture serves for any tone. Without it, the picture's own colours are used.
- Start from the library: a material whose name is in `biblioteca/materiales.json` only needs here what is different, and `"textura": "biblioteca:stone_wall"` uses a texture of the skill.
- `medida`: metres that one picture covers. **Wrong scale is the first thing that makes a render look false.** Check it against something known: a brick is 24 cm, a board 9 to 20 cm, a stone in a wall 20 to 50 cm.
- `piezas`: the name in English of the unit that repeats (wall stone, brick, tile, board). It goes in the prompt as LOCKED one by one. See the rule below.
- `modelo`: names of the plan's materials that this one replaces, if they are not the same.
- `muebles`, `muros`, `techo`: changes by `id`, same place in the plan. `plano` inside a room changes that room's floor or ceiling.
- Zones are written `"Spanish | English"`: the first goes on the board, the second in the prompt.
- `no_hay_en`: what the AI tends to add in that kind of room. A bare kitchen wall gets cabinets, an empty wall gets a niche.

## 3. The commands

```
P acabados.py acabados.json                             the missing questions
P acabados.py acabados.json --planta planta.json        materials, furniture and walls into the plan. Then modelo.py --actualizar
P acabados.py acabados.json --tablero tablero.jpg       the board to approve
P acabados.py acabados.json --pedidos pedidos.md        the Flow prompts of every room, all with the same words
P acabados.py nuevo.json --contra acabados.json         what changed and what has to be redone
```

**Approve the board before rendering**, and after it one still per room. Look at the board yourself first: a texture with the wrong colour or an obvious repeat is seen there in a second.

## 4. What makes the 3D look good before any AI

The finish copies what it finds. A flat 3D frame comes back as a flat photograph.

1. **Every pattern exists in the model.** Stone by stone, board by board, with its joints. A plain wall "to be turned into stone" gets different stones in every still, and the film boils. The AI refines a stone, it never decides where it is.
2. **Relief, not only a picture**: normal map always, and for stone real joints. Roughness of its own for each material: honed stone 0.4, matte lacquer 0.5, plaster 0.9, fabric 1.
3. **Edges are never sharp.** A bevel of 2 to 6 mm on furniture and counters catches the light. Furniture from `modelo.py` has it.
4. **Light as a photographer does.** Outside: low sun (23 to 35 degrees) from the side, warm, and a much weaker sky. Inside: a soft light at every window and a very light fill from the ceiling, invisible to the camera, so that room and view are both well exposed. `gancho_modelo.py` places them (`"luz"` in `recorrido.json`: `ventana` 8 W per m2 of glass, `cielorraso` 1.6 W per m2 of floor). Without them the room is dark, or the view burns to white: both were seen in the first test.
   - With an HDRI that already has the sun in it, put `"sol": {"fuerza": 0}` or keep it very low: two suns, two shadows.
5. **AgX, medium high contrast.** White balance between 6500 K (neutral) and 7600 K (golden afternoon). Exposure almost equal inside and outside (0 to 0.5 stops apart).
6. **Colours a little darker and less saturated than they seem.** A white wall is 0.75 to 0.8, never 1. Real wood is less orange than its texture.
7. **A few real objects**: the pieces of the list, no more. Good free models: Poly Haven, BlenderKit. Keep `LICENSES.md`.

Numbers that worked on the first real project (stone house, sunset side light): sun 13 at 23 degrees, colour (1, 0.80, 0.58), soft edge 1.6 degrees; sky 0.36 for light and 0.30 for the camera; 7600 K; fill lights of 2 to 3 W per m2; exposure 0.12 to 0.26 outside and 1.4 times that inside; 24 samples with denoiser.

## 5. Five approvals, each cheap

| | What is shown | What it settles |
|---|---|---|
| 1 | The model from above, with the plan's lines | the plan was understood |
| 2 | The board | materials and furniture |
| 3 | One finished still per room | the final look |
| 4 | The grey walk with a clock | camera, order, speeds |
| 5 | Ten finished seconds, including a window and a door | the video quality |

After the fifth, produce the rest without stopping.

## 6. What a change costs

`--contra` compares the two sheets and lists it. In general:

| Change | Base (3D) | Finished stills | Everything else stays |
|---|---|---|---|
| Colour or material of one thing | frames where it is seen | only of that room | other rooms, camera |
| One piece of furniture | frames where it is seen | stills where it is seen | the rest. Check the clearance if it is bigger |
| Loose object | a few frames | 1 or 2 | almost all |
| Landscape | nothing, or the frames outside | the fixed landscape, 1 or 2 | every interior |
| A stretch faster, same path | none: frames are left out | none | all |
| A stretch slower, same path | new in-between frames, filled by `completar_base.py` without Cycles | none | all |
| Path of the camera | the new stretch | those of the new stretch | the rest |
| Hour or light | everything | everything | only the camera |
| A wall or an opening | almost everything | almost everything | |

So: settle hour and walls first, furniture and colours last. Frames where a thing is seen are found by rendering the take in grey with only that object in colour, or by eye on the contact sheet.
