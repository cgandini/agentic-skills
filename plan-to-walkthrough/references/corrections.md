# What was corrected, so that it comes right the first time

From two real houses of 165 and 163 m2 (December 2026): several rounds of pictures and more than thirty corrections. Each line is a default for the next house, not a law: what the brief or the client says wins. When a new correction comes up twice, add it here.

## Before drawing anything, ask in one message
These changed walls after the pictures were made, which is the most expensive moment:
1. **Setbacks on the four sides, and what may touch the boundary.** The client spoke of "the lateral setback" on a side where the plan stood on the boundary line. Windows, a patio or a wrapping window on a boundary wall depend on it.
2. Covered place for the car: how many, on which side.
3. Where clothes are dried. The laundry wants its own door to the outside.
4. Bathrooms: shower or bathtub, basin apart from the toilet or not, skylight or window.
5. Is there a television, and in which room.
6. Ceiling heights: one for the whole house or higher in front.
7. Facade and garden: one reference photo of each. "The front" and "the garden" were each redone once for lack of it.

## Rooms
| Room | Default |
|---|---|
| Kitchen | One single line of wall cupboards. The front is a bar with stools. No bare stretch of wall: tall units reach the corner. Flat fronts without handles, stone top, slim hood built in under the cupboards (`alacena` with `campana`), not a cylinder. **The L from the counter to the fridge** (the client's reference): the counter turns the corner, open lit oak niches where the two runs of cupboards meet (`nicho abierto`), then oven tower (`torre de hornos`), fridge and a narrow pantry at the outer end. All at one height and in one colour, the fridge column too: a single oak block among grey fronts looked odd. A low, thin window between counter and cupboards; it may turn the corner |
| Living | Seats only, no television. Big sofa against a wall and looking at the view; the two armchairs face it with a low back to the glass. Never the back of the big sofa against the main window. Glass towards the carport: a pane as tall as the glass door beside it, about 1.25 m wide, meeting it at the corner. Never a small high window there |
| Kitchen, easier to build | Concrete fronts are hard to make. White island with a plain grey melamine front, white and grey melamine cupboards, white counter and splashback: in `isla de hormigon` use `liso` and `listones`; in `cocina de pared`, `frente_alto`, `salpicadero` and `estante`. Prefer finishes that a local carpenter makes easily |
| Cushions | Leaning back on the sofa, never falling forward. Two or three, not a row |
| Dining | Wishbone chairs, big woven lamp |
| Study | Laptop, never a desktop monitor. The television goes here. Window over the desk |
| Bedrooms | Glass door to the garden, not a window. Desk against a wall, never in front of the door or the wardrobe. Linen bedding, big pillows, olive accents |
| Bathroom | Walk-in shower without a bathtub, toilet with cistern and bidet standing on the floor when the budget counts (wall-hung ones cost more), stone bowl, black taps. High, long, thin awning window |
| Curtains | Linen, open, with a black rail **from end to end of the window**, against the ceiling (`cortina`). A rail as short as the gathered cloth looks like a curtain that cannot move. In a bedroom, the camera shows the rail |
| Guest toilet | Near the living room, 1.50 x 1.40 is enough: counter from wall to wall **opposite the door** (`mesada de pared a pared`), basin and mirror in the centre of that wall, toilet beside the door. Ceiling as high as the bedrooms, so that the living room keeps its high window above it |
| Laundry | Glazed aluminium door straight to the outside instead of a window, solid wall above it. One folding rack (`tendedero plegable`) in the drying patio, not one on each wall |
| Dressing room | Open, without doors: clothes and light in sight, same high thin window. **Hanging clothes over drawers with a thin black pull** (`cajones`), one lit shoe module in the middle, bags and a hat, cloth boxes on top, few folded piles, colours from cream to brown and black. A wall of only shelves was rejected. No desk or dressing table in a narrow dressing room: a small armchair with its back to the window, to sit and put shoes on, clear of the door. No drawers in a corner: they do not open. The main picture shows the furniture almost whole, from the front, with the wall in front taken out (`corte`): say so when the real passage is narrow |
| Inner garden | Fixed glass from floor to ceiling |
| Front | No pair of columns beside the door. Door wide and tall (1.30 x 3.00), one volume set back from the other, one noble material on one block only, canopy, carport at the side. The stone turns the corner (`piedra_esquina.py`) and ends 0.50 m after the first side window, never as a flat sheet on the front. Cut-metal screen (`pantalla calada`) in the carport, without a car in front of it |
| Gallery | A long table rather than armchairs when people eat outside: `mesa de exterior`, `silla de exterior` every 0.64 m, two `farol de soga`, 1.20 m free behind the chairs on the barbecue side. Barbecue and counter are **one block**: no gap between them, fronts in line (`parrilla`; its `acero` option takes a matte black material) |
| Pool | Loungers in light grey aluminium with a thick sand cushion and a small slatted table between the two (`reposera de aluminio`, `mesita de aluminio`): 0.75 wide, 1.55 m between centres |
| Garden | Low concrete planters, large leaves, ferns, slim airy trees. No cypress rows, no lavender, no big olive in front of the facade. The back garden too, not only the front |

Nearly all of them are pieces of the library (`biblioteca/catalogo.jpg`): name them in `planta.json` instead of drawing them.

## Pictures
- **Small rooms from far away.** The camera stands outside the room and `corte` leaves out the wall in front (lens 50, 4 to 5 m). With a wide lens inside, a bathroom looks like a corridor.
- One picture for each thing that was asked for. If the client asked for a window, there has to be a picture where that window is seen.
- Look for what is in the way before the final render: an open door, a tree in front of the facade, clothes on the line. Move the camera or use `ocultar`.
- Outside, white walls burn: exposure around -0.9 and the sky lifted apart (`fotos.py` does it).
- An abstract canvas drawn with noise can look like a face. Look at it.
- Walls in the shade come out green (sun on the lawn) or blue (sky). `fotos.py` greys what bounces, not what is seen. A shaded side also needs about one stop more.
- With `corte`, a piece of furniture that touches the hidden wall shows a black end: it gets no light. Hide that wall with a hook of the project instead of only clipping it.
- A room that says nothing (blank walls and a door) is missing its objects: a laundry needs its washing machine and its door to the outside in the picture.
- Plants from free libraries can come out grey or orange under low sun: `helecho`, `hoja grande`, `arbusto` and `arbol fino` are the safe ones; the dry-land ones (olive, agave, pampas, grasses, rocks) suit a mountain garden. Try them small first.
- Regenerating `planta.json` drops the finishes: sofas and bedding came out white. Run `acabados.py` right after, always.
- Rooms too small to photograph from inside (toilet, laundry, bathroom): hide the wall in front of the camera. Cutting through it leaves black areas.
- Views from above: replace the sky picture with an even sky. The low sun inside it throws long black shadows. The floor plan and the axonometric view also get the photographic finish, like the rest.
- After changing a fixture, look for every picture that shows it through an open door. The old toilet was still in the picture of the next room.
- Any corrected view: 640 px draft first. One was rendered three times at full size for skipping it.
- **Dusk picture from the same model**: cut the highlights of the late sky with a MINIMUM node (no sun left), multiply by about (.26, .30, .40), add warm area lights in porch, carport and gallery, exposure +1.3 and `"cielo": .9`. Without those lights a dark facade comes out black.
- A grey facade comes out blue under the sky picture: choose its colour slightly warm (#575451), and it is seen neutral.
- A 0.16 partition that meets a 0.22 wall leaves a 3 cm step, seen as a black vertical line on a white wall: cover it with one plaster skin so both are flush.

## Order that costs least
Every change of plan was drawn in two places and rendered again. In this order nothing is rendered twice:
1. Questions above. 2. Plan in CAD, sent and approved. 3. `planta.json` with pieces of the library, `superponer.py`, no gaps. 4. `fotos.py` at 960 px for **all** the rooms, on one sheet. 5. Corrections in one go. 6. Final render of all of them, only once, after the plan is approved.

If a change arrives while something is rendering: stop the render, change plan and model together, look at the small pictures again. Do not finish a render that is already old.

Reference times on an M2 Max with other work running: building the model 2 to 4 minutes, a small picture 5 to 10 s, a final one of 1920 px and 64 samples 1 to 2 minutes.
