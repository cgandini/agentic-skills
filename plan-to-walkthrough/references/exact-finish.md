# The finish, carried from stills with exact geometry

Proven on the 11 shots of the first real project, a lakeside cabin (27 December 2026): exteriors, interiors, a mirror, windows, and a roof that falls. 0 credits. The camera, the walls and the furniture stay those of the 3D model, because no AI ever produces a frame of the video: it only paints stills, and a program carries that paint to every frame.

## The idea

1. The 3D model knows, for every pixel of every frame, which point of the house it is.
2. A few frames of the shot are finished as photographs in Nano Banana (0 credits).
3. Every pixel of every other frame looks up its own point in those stills and takes its finish.


## One continuous take, and stills that already exist

- The program is the same. Give the whole take its passes (`pases.py`, any lens change included) and list the stills by their frame in the take.
- A still made for another shot is still good: it is tied to a point of the model, not to a video. Write `--cuadro 750:T06-088.png@<passes of T06>@<3D frames of T06>@88`: the finished frame 88 of T06, used around frame 750 of the take. List it twice if the camera passes there twice. Checked on 27/12: the bed, the window and the deck of one shot fell exactly in place in another one with a different lens.
- Before making new stills, measure what the old ones already cover along the new path, and make stills only for the holes.
- With more than 12 stills, each frame only listens to the nearest ones in the list.
- **A still with a good room and a wrong landscape is still useful**: list it in `solo_cerca` and only what is near is taken from it. The landscape comes from its neighbours.
- **Erase instead of repainting**: any wrong area of a good still can be made transparent in its PNG. Keep the original beside it.
- A part that moved and stopped (a roof that fell) is matched with the stills of the shots where it was already still. The program does it. If a ceiling looks flat or too red while the walls look photographic, no still is reaching it: check that first.
- A half-painted frame with ghosts in it (reflections, stains) comes back from Nano Banana with the ghosts turned into objects. Paste the 3D frame over those areas before uploading it.

## One landscape behind all the windows

Ten stills of a kitchen paint ten different far shores, and the program can only choose between them: the hill jumps when the camera passes a mullion. So the view is not taken from those stills.

1. Make a `paisaje.json` with one shot placed inside the room, at eye height, looking out through the windows, with a wide lens. If the windows look to different sides, one frame for each side: never one that turns more than 45 degrees from the glass.
2. Render it with `--gancho gancho_paisaje.py` (the house is hidden from the camera but still casts its shadow), 48 samples, and run `pases.py` with the same hook.
3. Carry on it the outdoor stills that are already finished (`hibrido` with that frame): the landscape seen from the terrace and the one seen from the kitchen are then the same place.
4. Paint flat black what is not landscape and finish it in Flow with the "Paisaje fijo" prompt that `acabados.py --pedidos` writes. Say that the black is a mask and stays. Erase it (transparent) in the result.
5. List it in `fondos`: `[first frame, last frame, "P01-0000", {...}]`. It fades in and out in 12 frames. `luz_fondo` 0.2: one single number of light for the whole landscape, so nothing flickers.
6. Whatever the room stills painted behind the glass is ignored from then on. Those stills only have to be right inside.

Compare the finished landscape with the 3D before accepting it: the horizon, the shore line and the colour of the water. The first one had slate water and white blobs, and it would have been in every window.

## The steps

`P` is a Python with numpy and opencv, `B` is Blender. `T07` is a shot.

1. **Base**: the frames with materials (`previa.py --motor cycles --res 1280 --muestras 24`).
2. **Geometry**: `B -b -P pases.py -- recorrido.json --gancho escena_x.py --res 1280`. Depth and kind of surface of every frame. 1,731 frames took 6 minutes; it needs about 28 GB of memory on a heavy scene, so send it through the shared queue.
3. **First still**: finish one middle frame in Flow with the locked prompt. Compare it with the 3D frame before accepting it.
4. **Chain**: carry that still to the first and last frames, and finish those half-painted frames in Flow. They come back consistent with the first one, because most of the picture is already painted:
   `P proyectar_exacto.py --pases <pases>/T07 --base <frames>/T07 --cuadro 60:s060.png --agua 0 --ver 0,119 hoja.jpg --png salida/`
5. **Whole shot**: `P proyectar_exacto.py --pases ... --base ... --cuadro 0:a.png --cuadro 60:b.png --cuadro 119:c.png --out T07.mp4`. About a minute for a shot of 5 seconds.
6. **Look at it** and add a still where something is wrong (table below). Then run the checks.

Three stills are enough for a slow shot. A door crossing, a fast rise or a moving part needs 7 to 9.

## Where to put the stills

- The first and last frame, and one in the middle.
- The frame where each thing is seen for the first time: a window that comes out from behind a wall, the lake over the roof.
- For a part that moves: when it has just entered, when it is whole in the picture, and when it has stopped.

## What goes wrong and what fixes it

| What you see | Cause | Fix |
|---|---|---|
| A blurred or bluish strip inside a window | No still shows that piece of landscape | One more still at that frame |
| The landscape through a window changes during the shot | Two stills painted different mountains | `--solo-cerca <frame>` for the wrong one: it is used only for what is near |
| The same hill or shore has another shape in the next pane | Each still painted its own landscape | One landscape for all the windows (section above) |
| A strip of gravel, sand or grass changes tone at a line that moves with the camera | Two neighbouring stills with another tone in the same material | Match the tone in the PNG: average of that strip by columns, towards the still that is right. Same for a snowy range with more haze in one still: mean and contrast of the far pixels (`z` of the pass) towards the other. No need to generate again |
| Shrub turned into a pale cut-out, tuft or rock floating in the water | At the shore, the still and the model disagree | `borrar_contradicciones.py STILL.png=PASS.npz ...` erases both cases in all the stills |
| Thin dark line on the background, moving with the landscape | The painted edge of a wall in another still, a few pixels out of place | Find it by leaving one still out at a time; erase a band of 15 to 20 px beside that edge |
| Dirty edge around a window | The still painted thicker jambs than the model | `--margen 31`, or for one still only `--margen 31,90:13` |
| A speck of another colour stuck to an edge | The still painted a notch that the model does not have, and the view behind it got glued to the wall | Paint the notch over in that still |
| A flat patch in the water, or a bright glow around a cushion in front of a window | It was hidden in every still, or `--margen` is too wide around that object | One more still, with a small margin of its own: `--margen 31,138:7` |
| A vertical seam in the view through a window, moving with the camera | The still at the start painted other hills than the one in the middle | Carry the middle still to the first frame with `--solo-cerca 0`, finish it again, and use only its view (keep the old room) |
| A thin dashed vertical line in the same place | The edge of a painted window frame got glued to the landscape | `--margen 25` |
| A bare strip while something moves out of the way (a wall that uncovers a hill) | No still shows that moment | One or two stills inside that second. Say in the prompt that the wall keeps its width and has no window. If it still moves the wall, take a frame where the wall is already out |
| Posts, a chimney or a tree floating over the landscape, near a glass door | The model has the door open (or clear glass) and the still painted reflections on it. The program took them for landscape | **Erase the glass from that still**: save it as PNG with that area transparent. Transparent areas are not used, and the 3D frame, already toned by its surroundings, shows there. Only if that looks poor, a new still |
| The outline of a roof or a wall stays drawn in the sky | The still that had that sky hidden gives its place to the next one too sharply | The program already blends sky, and water with `--lago`, widely between stills |
| A thin line beside every edge, a few pixels away, only in some frames | Edge pixels mix two surfaces. Carried to a frame that was not rendered, they draw a line | `completar_base.py` already leaves them out. Look at a roof against the sky, enlarged 4 times |
| Shadows of a moving part turn blue-green | The sky of the 3D scene tints them | The program already neutralises it |
| Flow invented an object (a niche, a tree, a jar) | The frame was too empty or the prompt did not name what is there | Send the frame again, naming what is and what is not in it. If it is small, paste that area from the half-painted frame |

## The prompt for a half-painted frame

One paragraph, in this order:

1. "This frame of an architectural shot is only partly finished: most areas already look like a real photograph, others still look like a 3D render, or are plain, blurred, smeared or stained. Complete it so that the whole frame is ONE real photograph, with exactly the finish, colours, light, sky and landscape that the photographic areas already have; those areas stay as they are. Keep this exact frame: same 16:9 crop, camera and lens."
2. "Everything is LOCKED in position, size, outline and count:" and the list of what this frame shows, piece by piece.
3. "IMPORTANT for this frame:" what is unfinished and what must be there; and what must NOT be there ("no lake, no horizon", "never invent an alcove, a door or a second window").
4. "Add, remove, move or replace nothing: no people, no extra objects. The attached images are surface samples, never objects or layout to copy."
5. Each material by name, and the light.

- Attach only surface samples: the stone, a board with the other materials. **Never attach a photo of the landscape or another view of the same place**: it copies that picture and moves the camera.
- Save the result at full size (a capture of the picture at 1400 px or more is enough for a 1280 px video).

## Checks

- `control_video.py base.mp4 finished.mp4`: 0% outside limits in the 11 shots, no lag.
- `control_saltos.py <3D frames> finished.mp4`: change between neighbouring frames that the 3D frames do not have. A peak that stands out can be a pop: look at that frame.
- When two shots are one continuous move (the camera ends where the next one starts), use the last frame of the first clip as the first still of the second. Then compare the cut with the same cut in the 3D frames: the difference must be similar.
- After changing the program, run the old and the new version on the same sample frames and compare before writing any clip. A change of one number once broke every shot, and only this comparison showed it.
- Contact sheet of all the shots together: same stone, same wood, same hour.
- **Look enlarged at every window, at three or four moments of each shot**, and at borders of moving parts, thin lines and water. The numbers do not see these defects: all the shots had passed when a seam in a bedroom window, a bare hill and a glow were found by eye in the finished film.

## Limits

- Plants do not move. Water has a slow ripple added by the program (`--agua`, 0 to stop it).
- People, fire, curtains or anything that must move by itself needs another method.
- Every finished still must match its 3D frame. If Flow moved a wall, do not use it.
