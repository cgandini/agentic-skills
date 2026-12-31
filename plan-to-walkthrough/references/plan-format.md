# planta.json: the format modelo.py reads

One file per project. Metres, +X east, +Y north, z up, finished floor at 0. Bearings are compass degrees, as in `recorrido.json`: 0 = north, 90 = east, 180 = south. A full example is in `example/planta.json`. Keys that start with `_`, and `nota`, are ignored. Any other unknown key gives a warning, so typing errors show up. **\*** = required.

```
blender -b -P scripts/modelo.py -- planta.json              check, modelo.blend, control-planta.jpg, control-fachadas.jpg, recorrido.json if there is none
blender -b -P scripts/modelo.py -- planta.json --actualizar  after changing the plan: also refresh cuartos, puertas and plano; tomas stay
python3 scripts/modelo.py planta.json                       check only, without Blender (needs numpy)
```

**The one rule for drawing: everything meets on the wall axes.** Walls are given by their axis, and room and roof outlines run along those same axes. The program works out corners, thickness, floors and eaves.

## muros
| Key | Meaning |
|---|---|
| `id`* | "M1". Unique |
| `a`*, `b`* | Ends of the axis, [x, y]. Any angle |
| `espesor`* | Thickness. Usual: 0.20 to 0.30 outside, 0.10 to 0.15 partitions |
| `alto` | Leave it out (or `"techo"`) and the wall ends exactly under the roof, sloped or not. Or a height, or two: `[at a, at b]` |
| `material` | A name, or `[left, right]` of the direction a to b, for a different finish on each face |

```json
{"id": "M1", "a": [0, 0], "b": [7.2, 0], "espesor": 0.20, "material": ["revoque", "ladrillo"]}
```
Corners: both walls end on the same point. T: the partition ends on the axis of the other wall. Two walls may not cross: split one. A wall that ends 1 to 15 cm short of another is an error, because that is how slots are born.

## aberturas
| Key | Meaning |
|---|---|
| `codigo`* | "P-01" doors, "V-01" windows. Unique |
| `muro`*, `centro`* | Wall id, and distance along it from `a` to the middle of the opening |
| `ancho`*, `alto`*, `antepecho` | Width, height of the opening, height of the sill (0) |
| `tipo`* | `puerta`, `corrediza`, `ventana`, `paño fijo`, `vano` (nothing in it) |
| `abierta` | puerta: true (90 degrees), false or an angle up to 175. corrediza: true, false or a part from 0 to 1 |
| `bisagra`, `abre_hacia` | puerta: hinge on the side of `a` or `b`; opens to `izquierda` or `derecha`, looking from a to b |
| `corre_hacia` | corrediza: the leaves park on the side of `a` or `b` |
| `hojas` | corrediza: leaves (2). With 1, it slides over the face of the wall, on the `abre_hacia` side. ventana, paño fijo: vertical divisions |
| `hoja` | `vidrio` or `llena`. Default: a puerta is solid, a corrediza is glass |
| `material`, `material_hoja` | Frame, leaf |

```json
{"codigo": "P-02", "muro": "M2", "tipo": "puerta", "centro": 1.70, "ancho": 0.90, "alto": 2.05, "abierta": 105, "bisagra": "a", "abre_hacia": "derecha"}
```

## ambientes
| Key | Meaning |
|---|---|
| `nombre`*, `poligono`* | Name, and outline along the wall axes. Neighbours share the same line |
| `cielo` | Ceiling height, or `"techo"` (default): the underside of the roof is the ceiling |
| `piso`, `material_cielo` | Materials |
| `abierto` | true for a gallery or covered patio: no walls or door asked for, and it is not an indoor room for the camera |

```json
{"nombre": "Baño", "poligono": [[5.2, 2.6], [7.2, 2.6], [7.2, 5], [5.2, 5]], "cielo": 2.45, "piso": "ceramica"}
```
Two rooms with no wall between them (living and kitchen) are fine: the open side counts as a way through.

## muebles
| Key | Meaning |
|---|---|
| `tipo`* | cama, mesa de luz, mesa, silla, sofa, sillon, mesada, isla, placard, escritorio, estante, vanitory, inodoro, bidet, ducha, caja, cilindro |
| `centro`*, `frente` | Middle of the piece, and bearing its front looks at (0). Its back goes against the wall. Front of a bed = the feet |
| `medidas` | [width, depth, height]. Default: the usual size of each type. Height `"techo"` reaches the roof: posts, lamp cords |
| `z` | Height of its base (0): wall cupboards are a `placard` with `"z": 1.45` |
| `material`, `material2` | Main, and second: blanket, worktop, handles, shower glass |
| `bacha`, `anafe` | mesada, isla: sink and hob, metres from the middle. Positive = to the left of someone standing in front of it |
| `asset`, `objeto`, `asset_giro` | A `.blend` or `.glb` scaled to `medidas`; one object or collection in it; degrees to turn it so its front looks to +Y |
| `pieza`, `op` | A ready piece of the library instead of the plain block: `"pieza": "cama", "op": {"acento": "lino gris"}`. Without `medidas` it takes its usual size. `op.materiales` swaps materials: `{"roble": "negro"}`. Names in `biblioteca/catalogo.json` |
| `con_techo` | true: it goes away with the roof (hanging lamps, beams) |
| `id` | Used in messages. Default: type and number |

```json
{"id": "cama", "tipo": "cama", "centro": [8.80, 3.06], "frente": 168, "medidas": [1.60, 2.05, 1.00]}
```
Anything 3 cm high or less is a rug: other pieces may stand on it. Chairs may be tucked up to 30 cm under a table.

## techo
A list, one entry for each part of the house with its own roof. Say the kind and the program works out the slopes, the ridge, the hips and the walls under them.

| Key | Meaning |
|---|---|
| `id`*, `poligono`* | Name, and outline along the wall axes |
| `tipo` | `plano`, `un agua` (one slope), `dos aguas` (gable), `cuatro aguas` (hip, one slope per side), `mariposa` (butterfly, falls to the middle). Default: `plano`, or `un agua` if it has a slope. `dos aguas` and `cuatro aguas` take an outline in L, T, U, Z or cross, at any angle; `mariposa` does not |
| `alto`* | Height of the underside at its lowest point, over the wall axis (without eaves) |
| `pendiente` or `alto_max` | Slope (0.30 = 30%; 30 degrees is 0.58), or the height of the underside at its highest point, which is what people usually know |
| `sube_hacia` | `un agua`: the bearing towards which it goes up. It is the opposite of where the water falls |
| `cumbrera` | `dos aguas`, `mariposa`: bearing of the ridge or valley line, always in the middle. Default: along the longest side, or towards the other roof if it has `entra_en`. Not used in an outline with inward corners |
| `entra_en` | Name of the roof beside it that this one goes into. It goes on past the wall until it dies against the slope of the other, and the hidden part of both goes away |
| `parapeto` | `plano`: height of the low wall round it, over the top of the roof. It takes the material of the wall below. With `alero` 0 |
| `alero` | Metres past the outer face of the wall: one number, or a list with one value per side, in the order of the outline. `null` = that side ends inside a taller wall, or against another roof |
| `espesor`, `material`, `material_inferior` | Thickness (0.20), top and edges, underside |

```json
{"id": "T1", "poligono": [[0, -2.4], [7.2, -2.4], [7.2, 5], [0, 5]], "alto": 2.75, "pendiente": 0.10, "sube_hacia": 180, "alero": [0.5, 0, 0.5, 0.5]}
{"id": "T1", "poligono": [[0, 0], [9, 0], [9, 6], [0, 6]], "tipo": "dos aguas", "alto": 2.60, "alto_max": 4.10, "cumbrera": 90, "alero": 0.5}
```
A flat ceiling (`cielo`) may sit at the same height as the lowest point of a sloped roof.

### Wings that meet
| The house | How to write it |
|---|---|
| L, T, U, Z or cross, all the eaves at one height and one slope | One roof with the whole outline. Every side gets a slope (in `dos aguas`, the free ends are gables). A narrower wing gets a lower ridge by itself. All the sides with a slope need the same `alero`; the gable ends may have another |
| A wing that is lower, or has another slope | Two roofs. The lower one says `"entra_en": "T1"`. One of its sides lies, whole, on a side of the other |
| A lean-to against a taller wall | Two roofs, `alero` null on the side that touches the wall. No `entra_en` |

```json
{"id": "T1", "poligono": [[0, 0], [11, 0], [11, 5], [4.4, 5], [4.4, 10], [0, 10]], "tipo": "dos aguas", "alto": 2.60, "pendiente": 0.40, "alero": 0.5}
{"id": "T2", "poligono": [[5, 5], [8.5, 5], [8.5, 9], [5, 9]], "tipo": "dos aguas", "alto": 2.40, "pendiente": 0.50, "alero": 0.5, "entra_en": "T1"}
```
In an L, give the corner to the wing with the higher ridge. A roof that goes in may not be higher than the other one, at the eaves or at the ridge: the program says where and by how much. Two roofs that cross without `entra_en` give a warning.

A room may follow the roof (`"cielo": "techo"`) through the meeting: the valley shows from inside too. Look at every meeting in the two views from above of `control-fachadas.jpg`.

Per shot, in `recorrido.json`: `"techo": "oculto"`, or `"techo": [0.45, 0.88]` to make it fall in that part of the shot, from `"techo_desde": 22` metres above. The ceilings move with it. At the start of the fall it must be out of frame.

## exterior
| Key | Meaning |
|---|---|
| `terreno` | `{"z": -0.32, "material", "lado": 160, "huecos": [[x from, y from, x to, y to]]}`. Below the floor of the house. `huecos`: rectangles left open, for a sunken pool (`pileta de fibra`): the hole goes under its rim, 2 to 4 cm inside the outer edge |
| `pisos` | Decks and paths: `{"nombre", "poligono", "z", "material"}` |
| `escalones` | `{"desde": [x, y] middle of the top edge, "baja_hacia": bearing, "ancho", "cantidad", "huella", "z": top level, "material"}`. The rise is worked out so the last one lands on the ground |
| `fondo` | Nothing: plain sky. `{"hdri": file}`. Or `{"panorama": picture, "rumbo": bearing of its middle, "abarca": degrees it covers, "distancia": 60, "horizonte": 0.5}`; with `abarca` 360 it wraps the whole sky. `fuerza`: brightness |
| `sol` | `{"rumbo": 215, "altura": 42, "fuerza": 3.5}`: where the sun is |

## materiales
```json
"madera de piso": {"color": "#B9946B", "rugosidad": 0.45, "textura": "texturas/oak_floor", "medida": 2.0}
```
`color` is used in the grey preview and when there is no texture. `textura` is a folder with the pictures as Poly Haven or ambientCG name them (colour, roughness, normal), and `medida` is how many metres one picture covers. `tenir` (0 to 1): keep only the grain of the picture and give it the `color`; 1 = full grain, 0.4 = quieter. Also `metal` (0 or 1), `vidrio` (true), `emite` (light, for lamp shades). `"textura": "biblioteca:rough_linen"` is a texture of the skill (oak_veneer_01, oak_wood_planks, rough_linen, smooth_concrete_floor, stone_wall, wood_planks). `grano` adds what a flat colour lacks, without a picture: marmol, revoque, pasto, agua, juntas (60 x 60 tiles), hoja. All the names of `biblioteca/materiales.json` are ready to use. Also ready, and free to redefine: revoque, cielorraso, piso, techo, carpinteria, hoja, vidrio, madera, tela, ropa de cama, loza, piedra, frente de mueble, metal, negro, terreno.

## de_donde: who said each height
```json
"de_donde": {"cortes": "no hay", "techo": "cliente, 28/12", "alto del techo": "supuesto", "ventanas": "supuesto", "V-02": "foto 3"}
```
Topics: cortes, techo, alto del techo, aleros, cielorrasos, ventanas, puertas, paredes bajas, niveles, otros pisos, no se ve en planta, norte. The name of a roof, room or opening overrides its topic. Anything that starts with `supuesto` is an assumption: `modelo.py` warns about it and `alturas.jpg` shows it in orange. A topic that is not here is a question that nobody answered.

```
python3 scripts/alturas.py                                      all the questions, when there is only a plan
python3 scripts/alturas.py planta.json                          the ones still open, and what was assumed
python3 scripts/alturas.py planta.json --lamina alturas.jpg     the four sides with their heights and the roof from above, to approve (after building the model)
python3 scripts/alturas.py planta.json --techos carpeta         four plans with other roofs; build them, run it again, and it writes techos.jpg to choose from
```

## fotos and plano
`fotos` is the record of the look, not used by the program: `{"archivo": "fotos/02.jpg", "decide": "stone and joints"}`.

`plano`: `{"imagen": "plano.png", "origen": [x, y] of its top left corner, "px_m": pixels per metre, "ventana": [x0, y0, x1, y1]}`. With an image, `control-planta.jpg` shows the plan's lines in red over the model. Without it, the wall outlines and room names, and that drawing becomes the `plano` of `recorrido.json`.

## Not possible yet
More than one floor level or stairs inside, curved walls, openings with an arch or a sloped top, corner windows without a post, pocket doors, wall finishes that change along one face (bathroom tiles), a roof that goes into two others, or a wing with inward corners that goes into another, dormers, curved roofs, a ridge that is not in the middle (draw it as two `un agua`), skylights, ground that is not flat.
