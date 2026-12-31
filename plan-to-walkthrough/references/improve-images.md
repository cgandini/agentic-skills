# From render to photograph: finishing still images in Flow

The rule: the pictures must look like photography or a professional render, **without changing the architecture or the place of the furniture**. This is for pictures that are delivered as pictures. For stills that feed a video, use `exact-finish.md`, which is stricter.

## 1. What may change and what may not

| Locked, always | May be improved |
|---|---|
| Camera, framing, lens, crop | Texture of every surface: grain of the wood, weave of linen, veins, joints, plaster, stone with relief |
| Walls, ceilings, roof edges, openings, frames and how many panes they have | Light: soft real shadows, contact shadows, glow of the lamps that already exist, bounce, exposure |
| Every piece of furniture and fixture: how many, where, size, orientation, type | The same piece better made: seams, folds, soft edges, a real mattress, real taps |
| Colours and materials approved in `acabados.json` | Reflections, gloss, small imperfections, depth of the glass |
| Paintings: how many, where, size, frame | What is painted: a better abstract in the same palette, the same one in every picture of the room |
| Plants: how many, where, height | The plant itself: natural leaves, variety, soil, a better pot of the same size |
| What is seen through each window | Its quality: real sky, real hills, real grass |
| Number of lamps, stools, chairs, cushions | Small objects already there (vase, bowl, book), made credible |

Do not add furniture, people, text, brands, cars or animals. Do not remove anything either, not even something that looks wrong: that is a defect of the model and is fixed there.

## 2. Before starting

1. The render is final and approved. A change of plan afterwards makes the picture useless.
2. List for each picture what is in it, with **numbers**: "FOUR stools, THREE black pendants, ONE woven pendant, window of ONE pane on the left". The numbers come from `acabados.json` (`piezas_en`, `no_hay_en`) and from looking at the render, not from memory.
3. Order: by space. In each space, first the picture that shows most (the **anchor**); the others follow it.
4. Copies go in `render/fotos/`, same name as the render. `render/finales/` is never overwritten.
5. Ratio: 16:9 goes in as it is. A portrait picture (4:5, 5:6) goes on a canvas of the nearest ratio that Flow accepts, with flat grey bars, and is cropped back afterwards. Never let Flow crop or extend it.

## 3. In Flow

- Read the price before every generation. A Nano Banana still has cost 0 credits. **If it shows any credit, stop and ask.** No paid upscaler either.
- Upload the render, open it and press Edit. Not `/image`: it changes the crop. One picture per chat.
- Prompt (fill in the brackets, leave out what is not in the picture):

```
Edit this image. It is a 3D render of a real project; turn it into a professional architectural photograph.
LOCKED, identical to the original pixel positions: the camera, the framing, every wall, ceiling line, opening,
window frame, cabinet door line, and every piece of furniture and fixture. There are exactly [FOUR stools, THREE
black pendants, ...]. Do not move, resize, add or remove anything. There is no [people, text, extra objects, ...].
Improve only the finish: [floor: wide natural oak boards with real grain and matte sheen]; [sofas: light grey linen
with visible weave, seams and soft folds]; [walls: smooth warm white plaster]; [painting: same size, place and oak
frame, a refined abstract in warm white, sand, terracotta and black]; [plant: same place and height, natural leaves].
Light: [soft late afternoon sun from the same direction as in the original], gentle bounce, true contact shadows,
lamps that are on glow softly, no blown-out whites. Through the windows: [the same garden wall, pool and hills].
Full-frame camera, tilt-shift lens, straight verticals, natural colour, fine detail, no HDR look, no oversharpening.
```

- The other pictures of the same space: add a **crop** of the finished anchor (the painting, a sofa, the floor), never the whole picture: with a whole room attached Flow changes the framing. Say "the attached picture shows only the material and the painting; take nothing else from it".
- To correct one detail: Edit on the good result, "Change only <place>: <what>. Everything else stays pixel for pixel identical". At most two corrections in a row, then start again from the render.
- What is easy to lose: how many sliding panels a door has, handles, joints of cabinets, switches, the thin edge of a counter, feet of chairs, number of cushions.

## 4. Checks, every picture

1. `P control_imagen.py render.png foto.png --salida control/` : aligns nothing on purpose. It says how much of the render's strong lines are still in their place, in a grid, and writes a sheet with render, photo and red lines. Under 0.80 overall, or a red cell that is not a plant, a painting, cloth or the landscape: look at it enlarged.
2. **Count** what was listed in section 2. The program does not count.
3. Look at the four corners and at every window, enlarged.
4. Side by side with the other pictures of the same space: same painting, floor, sofa colour, plant, hour of the day.
5. Reject it if anything moved, even if it is prettier. Three failed tries on the same picture: leave the render, or keep the photo only outside the bad area (paste the render there with a soft mask) and say so.

Ask of every finished picture: would a photographer have left this light like this? If it only looks sharper, it is not finished: the usual lack is contact shadow, texture of cloth, and a window brighter than the room.

## 5. Delivery

- `render/fotos/<name>.png` at the size Flow gives, plus one sheet `render/fotos/antes-y-despues.jpg`.
- They are improved renders, not photographs of a built house. When they are used to sell, say "imagen ilustrativa".
- Write in section 6 what worked and what failed, with the exact sentence. A better texture or plant goes to the library (SKILL.md, 9b).

## 6. What was learned

- **28/12/2026, living room, approved at the first round.** Nano Banana 3, 2k, original ratio, thinking High: 0 credits, about 1 minute per try, 3 tries. Lines 0.99. This is the look to repeat: visible linen weave, boucle, wool rug, real contact shadows, neutral daylight, painting with brush texture and the same design.
- The first try has the best finish and **invents small things**: skirting boards, hinges, a lever handle, a door stop, a socket, houses on the hill. The line check does not see them. Put them all in a FORBIDDEN list in the first prompt, "because they do not exist in this house", next to the exact counts.
- **One clean pass from the render beats chained corrections.** A correction of the dining room with five points invented a steel hood, a socket, oven displays and a sided roof; done again from the render with those things forbidden it gave 1.00.
- The line score does not see invented details: rejected tries scored 0.97 to 0.99. Always compare render and photo enlarged, zone by zone.
- A correction can erase a neighbour (part of the black door frame went away). Look at the whole picture again after every correction.
- Each chained edit adds a faint weave to plain walls. Two at most, each with 2 to 4 local details, then start again from the render.
- Say what is seen through **every** window, even the smallest (paving, lawn, hill, plain wall in shade): otherwise Flow simplifies it, fills it with leaves or burns it white.
- Describe a lamp by its shape: "one solid closed bell-shaped cone in matte black metal with a narrow rounded top (no straps, no open triangle)". Do not write "one continuous line": it gives a pointed cone.
- Ovens: "a plain narrow brushed steel strip on top, one horizontal handle and plain black glass; no knobs, no display, no logo". It may still draw a display.
- Erase very small inventions (letters, displays, a joint, a latch) by hand on the finished picture instead of generating again, and say so in the notes.
- If you leave the page while it generates, the picture shown is still the render: open the history and download the last version.
- The address is flow.google.com. The upload tool refuses files with hard links: upload a copy. After uploading, do not reload the page until the tiles show the pictures: it cancels the upload.
- **30/12/2026, a house of 163 m2, 25 pictures in one afternoon, 0 credits.** Several pictures can generate at once: send one, leave after about 4 seconds, open the next.
- **Never name in the common text a material that is not in that picture.** "Natural stone wall" in the text of all the exteriors put stone on a plain pillar of the gallery. One text per group: with stone, without stone, interior.
- Small things far away or behind glass are where it invents most: a ceiling fan, a steel barbecue, another shelf material, erased door frames. The line check gave 0.93 to 0.98 on those. Enlarge **the background** of every picture, not only the subject.
- For those, do not generate again: put the piece of the render back, from a list of rectangles, with `cv2.seamlessClone` when plain walls surround it, and with colour fitted on the ring when it is on a dark or contrasty edge. Rectangle edges go on plain areas, never through a cabinet front (it leaves a gradient).
- Portraits on a 3:4 canvas with grey bars came back exact: crop with the same fractions.
- **Changing one piece in finished pictures** (two loungers, 5 pictures at the first try, 0 credits): new render from the same camera, `parche_render.py` puts the piece into the approved photo, that composite goes through Flow ("only X was pasted in and still looks computer generated; change only it"), and from the result **only the box around the piece** is kept. Outside the box Flow had reinvented the barbecue again.
