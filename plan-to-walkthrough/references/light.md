# Light, shadows and landscape that stay still

Read this once the take has its finish and **before showing it**. Stills finished one by one each come back with their own light and their own far landscape. Carried onto a moving camera, that shows as walls that change tone, shadows that breathe and hills that turn into other hills. Every fix here compares with the 3D, which does not drift. Cost: 0 credits, except the optional Flow step.

## 1. Name the fault first

| What is seen | Where it comes from | What fixes it |
|---|---|---|
| A wall goes from warm to grey, or darker, over 2 to 5 seconds | Each still has its own light | `luz_fija.py`, wall scale |
| Small shadows between stones fade and change shape | One still fades into the next | `luz_fija.py`, stone scale |
| Hills, lake or sky change texture or tone | Each still painted another landscape. `luz_fija.py` stops at 60 m | `paisaje_fijo.py` |
| The edge between water and land slides with the camera | Some stills painted water where the model has land, or the opposite | `paisaje_fijo.py --gancho` |
| Specks behind plants, faint seams, grain that shimmers | Limits of the carried finish | Flow, light-only prompt (`flow.md`) |
| A smudge or a straight cut in the far landscape | One bad still | It has a fixed direction: measure it once over several good frames and apply the same correction to every frame |

**Not faults, leave them alone:** water that is teal from above and grey from low down; a hill that gets lighter when the camera comes out from behind a tinted pane; shine that moves on glass, metal or a polished floor. If the 3D render also changes there, the change is real.

## 2. Prevent it

- One hour of the day, one sun and the same words for the light in every prompt. No still with a sky or a lake of its own invention: one landscape finished once (`fondos`).
- Before finishing stills, decide what is land and what is water at every edge of the picture, and check each still against the model there.
- Fewer stills that agree are better than many that do not.

## 3. The order

`$S` is the `scripts` folder of this skill, `PASES` the folder with the exact depth of the take, `BASE` the 3D frames. Every step writes to a new folder; nothing is overwritten.

```
python3 $S/luz_fija.py medir   --pases PASES --base BASE --video finished --mapa luz.npz
python3 $S/luz_fija.py aplicar --pases PASES --base BASE --video finished --mapa luz.npz --rango 0:N --png luz1
# optional, only if specks or seams remain: Flow by pieces, then unir_flow.py (flow.md)
python3 $S/luz_fija.py medir   --pases PASES --base BASE --video luz1 --mapa fina.npz --voxel .03 --suave 1.2 --lejos 14
python3 $S/luz_fija.py aplicar --pases PASES --base BASE --video luz1 --mapa fina.npz --voxel .03 --suave 1.2 --lejos 14 --rango 0:N --png luz2
blender -b -P $S/vidrios.py -- recorrido.json --gancho escena.py --salida previa          # once per model
python3 $S/paisaje_fijo.py --pases PASES --video luz2 --vidrios previa/vidrios.npz --fuentes 120,180,260 --rango 100:300 --png final
```

Try each step on 6 to 10 frames before the whole range (`--cuadros` in `paisaje_fijo.py`, a short `--rango` in `luz_fija.py`).

## 4. The house: `luz_fija.py`

It compares the finish with the 3D render at every point of the house and keeps one difference per point for the whole take.

- A part with other conditions (the house without its roof, day and night) needs its own map: `--rango` in `medir`. With one map for all, the rooms seen from above were burnt. Change maps behind something that covers the picture.
- Glass and shine are left alone, and shiny floors get a third of the correction (`--piso`).

## 5. The landscape: `paisaje_fijo.py`

It paints every far point with the same mix of a few good frames, whatever the frame.

- **Sources (`--fuentes`):** frames where one still rules alone, not in the middle of a fade. Together they must see all the landscape. Add one wherever new landscape comes in at the edge of the picture: otherwise it is filled from a frame that saw it badly (under a wooden ceiling, the hill came out with an orange stain).
- **Glass:** always run `vidrios.py` first. Without it, a hill seen through a tinted door left a dark patch on the same hill seen directly.
- **Start and end:** begin where the landscape comes into view and stop where it leaves; then no fade is needed. If it is already in view, use a long fade (`--entrada 170`, 7 seconds). One second is seen as a change of light.
- **Water or land:** write a hook with `cambiar(X, z, k)` that returns the points, where it is land and where it is water. Give the edge a natural shape (a headland, not a vertical line), fixed in the world. What no still shows can be taken as a mirror image of the slope beside it.
- Outlines of hills keep the detail of each frame; taken from the sources they come out dotted.

## 6. Check

| What | How | Pass |
|---|---|---|
| House | `control_luz.py` on the video and on the 3D render | "lento" within 10% of the render, "sombra fina" within 25% |
| Landscape | `control_paisaje.py` | colour under 1.5, detail over 0.95 |
| Camera and jumps | `control_video.py`, `control_saltos.py` | as in the table of `SKILL.md` |

Numbers are not enough. Look at frames beside the ones before the correction, enlarged 3 times: glass, plants with sky or water behind them, outline of the hills, edges of the picture, and every place where water meets land. Each check covers only its own part: on the first real project the house passed and the client found the lake moving.

## 7. What it gave on the first real project (96 seconds, 2307 frames)

Change of light on the same point of the house, 2 seconds apart (natural logarithm); the 3D render is the floor:

| Clip | As it was | Flow alone | `luz_fija.py` alone | 3D render |
|---|---|---|---|---|
| Way out to the gallery | 0.143 | 0.125 | 0.074 | 0.074 |
| Kitchen | 0.105 | 0.097 | 0.082 | 0.081 |

After every step: gallery 0.141 to 0.073 (render 0.076), arrival 0.136 to 0.096 (0.103), living room 0.094 to 0.070 (0.064). Shadow of one stone: gallery 0.089 to 0.048 (0.043). Landscape around 1:30, change of colour in one second: 0.9 to 2.6 before; 0.4 to 1.0 in the first full run of `paisaje_fijo.py`, with one moment at 1.5. The Flow pass cost 372 credits, tests included; what fixed the light cost nothing.
