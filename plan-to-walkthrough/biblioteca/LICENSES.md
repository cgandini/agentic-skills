# Licencias de la biblioteca / Library licenses

## Español

**Lo que viene en el repositorio** (uso libre, licencia MIT del repositorio):
- Los muebles, artefactos y plantas dibujados por código en `scripts/piezas.py`: todo lo que no figura abajo.
- `catalogo.json`, `catalogo.jpg`, `materiales.json`, `materiales.jpg` (las imágenes son renders y muestras hechos por nosotros).
- `texturas/calado.png`: dibujo propio.
- `texturas/piedra_laja/`: derivado propio de `stone_wall` de Poly Haven (CC0).

**Lo que se baja con `scripts/fetch_library.py`** (CC0 1.0: uso libre, también comercial, sin atribución obligatoria). No viene en el repositorio porque pesa unos 650 MB. La lista exacta está en `sources.json`.
- Texturas de Poly Haven (https://polyhaven.com/a/ más el nombre): oak_veneer_01, oak_wood_planks, rough_linen, smooth_concrete_floor, stone_wall, wood_planks, american_walnut_veneer, white_oak_veneer, terrazzo_tiles, clay_plaster, white_plaster_02, fabric_pattern_05, hessian_230, rustic_stone_wall, rock_wall_04, rust_coarse_01, bicolour_gravel, gravelly_sand, rocky_trail, red_laterite_soil_stones, brown_mud_rocks_01.
- Cielos de Poly Haven: kiara_6_afternoon y kiara_7_late-afternoon (4k, .hdr).
- Texturas de ambientCG (https://ambientcg.com/a/ más el nombre): Travertine005, Travertine009, Wicker001, Wicker010A, Wicker013.
- Modelos de Poly Haven: antique_ceramic_vase_01, bark_debris_01, boulder_01, carved_wooden_plate, ceramic_vase_02, didelta_spinosa, grass_medium_01, island_tree_01, lemon, namaqualand_boulder_02, _04 y _05, namaqualand_rocks_01, namaqualand_stones_01, othonna_cerarioides, searsia_burchellii, searsia_lucida, wild_rooibos_bush, wooden_stool_02.

**Lo que bajás vos** (no se puede redistribuir, o pesa más de lo que admite el repositorio). Sin estos archivos la pieza sale como un bloque liso y `modelo.py` te avisa cuál falta.
- `aparador_y_canasto.blend`: un aparador con canasto armado con dos modelos CC0 de Poly Haven, modern_wooden_cabinet (Patrik Pangerl) y wicker_basket_02 (Kuutti Siitonen). Bajalos, ponelos juntos en un .blend y guardalo con ese nombre.
- De BlenderKit, CC0 pero de más de 10 MB: cane_oak_bar_stool (Rafael Miranda Mota), tauari_bar_stool (Flareworks Studio).
- De BlenderKit con licencia "royalty free": se pueden usar en imágenes y videos comerciales, **pero no se pueden revender ni repartir como archivo 3D**. No le mandes a un cliente el `.blend` de un proyecto que los tenga, ni los subas a un repositorio abierto.

| Archivo | Autor | Pieza |
|---|---|---|
| ch24_wishbone_chair | polimesh | silla wishbone |
| wall_hung_toilet, wall_hung_bidet | Agustin Paternoster | inodoro y bidet suspendidos |
| black_shower_system | Dovydas Alytas | ducha |
| axor_wall_faucet | Jakub Marciak | grifería de la bacha y de la mesada de pared a pared |
| minimalist_bathroom_vanity | Arman Khachatryan | bacha y mesada de pared a pared: bacha de piedra, vaso y frasco |
| bed_slipson | Vixymiles | sábana, acolchado y almohadas |
| bed_ultima_throw | Mohammed Fouad | manta de los pies |
| kloe_rattan_pendant, sepherina_rattan_pendant | Duy Ngo | lámparas de ratán |
| dome_pendant_light | Jesse Kojo Kuntoh | lámpara domo |
| modern_wooden_lounge_chair | Arman Khachatryan | butaca de madera |
| minimalist_oak_coffee_table | Vicky Nguyen | mesa baja maciza |
| delta_trinsic_kitchen_faucet | Jed Skillins | grifería de cocina |
| ceramic_vases_set | Egemen Yurtseven | jarrones |
| pillow_plush | 3D Artist Jason | almohada mullida |
| pillow_linen_rustic | jhon maycon | almohadón rústico |
| agave_sisalana_maxtree | Maxtree | agave |
| montra_olive_tree | Pandora Land | olivo |
| pampas_grass | Tomasz Czerniak | pampa |
| dry_grass | Haseeb Ahmed | pasto seco bajo |
| grass_dead_dry_thin | Amanpreet Bajwa | pasto seco |

**Cómo bajar uno de BlenderKit**: instalá el complemento gratuito de BlenderKit en Blender (https://www.blenderkit.com) y creá una cuenta gratis. En un archivo vacío, buscá el modelo por su nombre (la columna "Pieza" ayuda), agregalo a la escena y guardá el archivo como `biblioteca/modelos/<archivo>.blend`, con el nombre exacto de la tabla. Las piezas se armaron con las versiones de diciembre de 2026: si el autor cambió el modelo, puede que haya que ajustar en `catalogo.json` los nombres de objetos de `"solo"` o `"variantes"`. Revisá la licencia que muestra BlenderKit para cada uno antes de usarlo.

**Si sumás algo a la biblioteca**: autor, licencia y link en este archivo; si no se puede repartir, va en `sources.json` (sección `manual`) y en `.gitignore`, nunca en el repositorio. Sin licencia clara, no entra.

## English

**What ships in the repository** (free to use, under the repository's MIT license):
- The furniture, fixtures and plants drawn by code in `scripts/piezas.py`: everything not listed below.
- `catalogo.json`, `catalogo.jpg`, `materiales.json`, `materiales.jpg` (the pictures are our own renders and swatches).
- `texturas/calado.png`: our own drawing.
- `texturas/piedra_laja/`: our own derivative of Poly Haven's `stone_wall` (CC0).

**What `scripts/fetch_library.py` downloads** (CC0 1.0: free to use, commercially too, no attribution required). It is not in the repository because it weighs about 650 MB. The exact list is in `sources.json`: Poly Haven textures, two Poly Haven skies (kiara_6_afternoon and kiara_7_late-afternoon, 4k .hdr), ambientCG textures (Travertine005, Travertine009, Wicker001, Wicker010A, Wicker013) and Poly Haven plant, stone and object models. The names are listed in the Spanish section above.

**What you get yourself** (it cannot be redistributed, or it is larger than the repository allows). Without these files the piece is drawn as a plain block and `modelo.py` tells you which one is missing.
- `aparador_y_canasto.blend`: a sideboard with a basket, assembled from two Poly Haven CC0 models, modern_wooden_cabinet (Patrik Pangerl) and wicker_basket_02 (Kuutti Siitonen). Download them, put them together in one .blend and save it under that name.
- From BlenderKit, CC0 but larger than 10 MB: cane_oak_bar_stool (Rafael Miranda Mota), tauari_bar_stool (Flareworks Studio).
- From BlenderKit under its "royalty free" license: usable in commercial images and videos, **but they may not be resold or shared as 3D files**. Do not send a client the `.blend` of a project that contains them, and do not upload them to a public repository. The table above lists file, author and piece.

**How to get one from BlenderKit**: install the free BlenderKit add-on in Blender (https://www.blenderkit.com) and make a free account. In an empty file, search the model by its name (the "Pieza" column helps), add it to the scene and save the file as `biblioteca/modelos/<file>.blend`, with the exact name in the table. The pieces were set up with the December 2026 versions: if an author changed a model, the object names in `"solo"` or `"variantes"` in `catalogo.json` may need updating. Check the license BlenderKit shows for each one before using it.

**If you add something to the library**: author, license and link in this file; if it cannot be shared, it goes in `sources.json` (section `manual`) and in `.gitignore`, never in the repository. No clear license, no entry.
