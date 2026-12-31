# Changelog

Una versión por repositorio, con etiquetas de git. Cada `SKILL.md` lleva además su propia versión en el encabezado.

One version per repository, tagged in git. Each `SKILL.md` also carries its own version in its header.

## [Unreleased]

### Agregado / Added
- `floor-plans` y `plan-to-walkthrough`: sus README muestran un ejemplo real paso a paso, con imágenes y un GIF del recorrido (`docs/media/` de cada skill).
  `floor-plans` and `plan-to-walkthrough`: their READMEs show a real example step by step, with pictures and a GIF of the walkthrough (`docs/media/` in each skill).
- `plan-to-walkthrough` 1.1: la biblioteca pasa de 71 a 101 piezas y de 69 a 95 materiales. Suma, entre otras, un living modular, mesas y sillas de roble, isla y cocina de pared, parrilla, mesa y sillas de exterior, reposeras de aluminio, cortinas, sanitarios de pie, tendedero y pileta de fibra. Dibujadas por código, sin modelos nuevos que bajar; la cama tapizada y la mesada de pared a pared usan además modelos de BlenderKit que ya estaban en la lista.
  `plan-to-walkthrough` 1.1: the library grows from 71 to 101 pieces and from 69 to 95 materials. Among others, a modular living room, oak tables and chairs, island and wall kitchen, barbecue, outdoor table and chairs, aluminium loungers, curtains, floor-standing bathroom fixtures, drying rack and fibreglass pool. Drawn by code, with no new models to download; the upholstered bed and the wall-to-wall vanity also use BlenderKit models that were already on the list.
- `plan-to-walkthrough`: programas nuevos `foto_real.py` (acabado de foto, última pasada), `parche_render.py` (un cambio chico sobre fotos ya terminadas), `fondo_lejos.py` (un paisaje lejano que salta) y `piedra_esquina.py` (piedra que da vuelta la esquina); `terreno.huecos` para una pileta enterrada; y lo aprendido en dos casas reales.
  `plan-to-walkthrough`: new programs `foto_real.py` (photographic look, last pass), `parche_render.py` (a small change on finished photos), `fondo_lejos.py` (a far landscape that jumps) and `piedra_esquina.py` (stone that turns a corner); `terreno.huecos` for a sunken pool; and what was learned on two real houses.
- `plan-to-walkthrough`: el vestidor abierto suma el módulo `cajones` (ropa colgada sobre cuatro cajones), anchos distintos por módulo, telas a elección y cajas forradas en tela.
  `plan-to-walkthrough`: the open dressing room gains the `cajones` module (hanging clothes over four drawers), a different width per module, a choice of fabrics and cloth boxes.

### Corregido / Fixed
- `plan-to-walkthrough`: `previa.py --suelo` no medía el piso en una toma continua; `mapa_libre.py` abría el modelo antes de saber cuál era; `luz_fija.py` dejaba bordes rotos junto a los blancos quemados; plantas vecinas y cortinas delante de una ventana ya no dan aviso falso.
  `plan-to-walkthrough`: `previa.py --suelo` did not measure the floor of a continuous take; `mapa_libre.py` opened the model before knowing which one; `luz_fija.py` left torn edges beside burnt whites; neighbouring plants and curtains in front of a window no longer raise a false warning.

## [2.1.0] - 2026-12-28

### Agregado / Added
- `floor-plans`: láminas de arquitectura en blanco y negro (planta, planta de techos, vistas y cortes) y archivos DXF y DWG, con el estilo de los legajos municipales de Argentina. Trae una casa inventada de ejemplo (`example/planta.json`) que se dibuja sin nada más que Python, la plantilla CAD y lo que pide un legajo municipal (`references/conventions.md`). Anteproyecto: no reemplaza a una profesional matriculada.
  `floor-plans`: black-and-white architectural sheets (plan, roof plan, elevations and sections) and DXF and DWG files, in the style of Argentine municipal sets. Ships an invented example house (`example/planta.json`) that draws with nothing but Python, the CAD template and what a municipal set requires (`references/conventions.md`). Preliminary design: it does not replace a licensed architect.
- `plan-to-walkthrough`: del plano y unas fotos a un modelo 3D en Blender, imágenes con terminación de foto y un video recorrido de una sola toma, con controles automáticos de geometría, luz y paisaje. Trae la misma casa inventada de ejemplo y el catálogo de 71 piezas y 69 materiales.
  `plan-to-walkthrough`: from a floor plan and a few photos to a 3D model in Blender, photographic stills and a single-take walkthrough video, with automatic checks of geometry, light and landscape. Ships the same invented example house and the catalogue of 71 pieces and 69 materials.
- `plan-to-walkthrough/scripts/fetch_library.py`: baja las texturas, cielos y modelos CC0 de Poly Haven y ambientCG que la biblioteca usa (unos 650 MB), en vez de guardarlos en el repositorio.
  `plan-to-walkthrough/scripts/fetch_library.py`: downloads the CC0 textures, skies and models from Poly Haven and ambientCG the library uses (about 650 MB), instead of storing them in the repository.

### No incluido / Not included
- Los modelos de BlenderKit de la biblioteca no se redistribuyen (licencia "royalty free", o más de 10 MB). `plan-to-walkthrough/biblioteca/LICENSES.md` dice cómo bajarlos; sin ellos, esas piezas salen como un bloque liso y `modelo.py` avisa.
  The library's BlenderKit models are not redistributed ("royalty free" license, or larger than 10 MB). `plan-to-walkthrough/biblioteca/LICENSES.md` says how to get them; without them those pieces are drawn as a plain block and `modelo.py` warns.

### Changed / Cambiado
- weekly-social: the review page (`review.html`) is ordered by publishing time, with an agenda per brand, a heading per day ("Monday 15", today, tomorrow) and cards titled with day and time in the owner's time zone. Status and QA in words, labels in the workspace language (`config.json`: `language`, `timezone`).
- weekly-social: la página de revisión (`review.html`) va en orden de publicación, con una agenda por marca, un título por día ("Lunes 15", hoy, mañana) y tarjetas que dicen el día y la hora en la zona de la persona. Estado y control en palabras, etiquetas en el idioma del espacio de trabajo (`config.json`: `language`, `timezone`).

## [2.0.0] - 2026-12-09

### Agregado / Added

- Skills nuevas: `weekly-social`, `screen-stories`, `daily-outreach`, `weekly-meeting`, `human-text` y `plan-runner`.
  New skills: `weekly-social`, `screen-stories`, `daily-outreach`, `weekly-meeting`, `human-text` and `plan-runner`.
- Contrato común de configuración. Los valores de cada persona viven fuera de las skills, en tres lugares: `~/.config/weekly-social/postiz.env`, `config.json` en la carpeta de trabajo (`$WEEKLY_SOCIAL_HOME`; la variable vieja `SOCIAL_OPS_HOME` sigue funcionando como alias) y `brands/<slug>/`.
  Shared configuration contract. Each person's values live outside the skills, in three places: `~/.config/weekly-social/postiz.env`, `config.json` in the workspace folder (`$WEEKLY_SOCIAL_HOME`; the old `SOCIAL_OPS_HOME` still works as an alias) and `brands/<slug>/`.
- Cada `SKILL.md` que lee datos propios lleva las secciones "Configuration — what you change" y "First run", y trae su `*.example.json` con valores neutros.
- `weekly-social/scripts/doctor.mjs`: revisa la configuración y avisa qué falta, en el idioma de `config.json`.
  `weekly-social/scripts/doctor.mjs`: checks the configuration and says what is missing, in the language set in `config.json`.
- `docs/es/` y `docs/en/`: `install.md`, `requirements.md`, `first-brand.md` y `configuration.md`, con los mismos nombres en los dos idiomas.
  `docs/es/` and `docs/en/`: `install.md`, `requirements.md`, `first-brand.md` and `configuration.md`, same file names in both languages.
- Un `README.md` bilingüe (castellano primero, inglés después) en cada skill.
  A bilingual `README.md` (Spanish first, English second) in every skill.
- `THIRD_PARTY.md` con los componentes de terceros y sus licencias, en castellano y en inglés.
  `THIRD_PARTY.md` with third-party components and their licenses, in Spanish and English.
- `tools/check-private.mjs` y su prueba: control previo a publicar (términos privados, rutas, correos, teléfonos, IPv4, claves, el marcador de campo pendiente, archivos prohibidos). La salida está en castellano y en inglés.
  `tools/check-private.mjs` and its test: pre-publish check (private terms, paths, emails, phone numbers, IPv4, keys, the fill-in marker, forbidden files). Output in Spanish and English.
- `human-text` trabaja en castellano y en inglés, con patrones propios para cada idioma en `references/`.
  `human-text` works in Spanish and English, with its own patterns for each language in `references/`.

### Cambiado / Changed

- Renombrado al inglés (`social-ops` a `weekly-social`, `story-videos` a `screen-stories`, `tanda` a `daily-outreach`, `reunion-semanal` a `weekly-meeting`, `texto-humano` a `human-text`); todo lo que lee una persona, en castellano y en inglés.
  Renamed to English (`social-ops` to `weekly-social`, `story-videos` to `screen-stories`, `tanda` to `daily-outreach`, `reunion-semanal` to `weekly-meeting`, `texto-humano` to `human-text`); everything for people, in English and Spanish.
- El `README.md` de la raíz ahora es el índice del repositorio. El de `delegate` pasó a `delegate/README.md`.
  The root `README.md` is now the repository index. The `delegate` one moved to `delegate/README.md`.
- `daily-outreach` ahora arma la lista y deja el envío a mano por defecto (`send_mode: "manual"`).
  `daily-outreach` now builds the list and leaves sending to you by default (`send_mode: "manual"`).
- `screen-stories` queda declarada solo Mac en esta versión.
  `screen-stories` is declared Mac-only in this version.

### No incluido / Not included

- Música y `gsap.min.js`: no se redistribuyen. `screen-stories/scripts/setup.sh` baja GSAP; la música la ponés vos.
  Music and `gsap.min.js`: not redistributed. `screen-stories/scripts/setup.sh` downloads GSAP; you supply the music.

## 1.x (`delegate`)

Según `git log` / According to `git log`:

- 2026-12-08: sincronizada con la última versión (sesiones por ola, ciclo de arreglos sin re-auditorías de rutina).
- 2026-11-12: los auditores de nivel 2 proponen mejoras, no solo defectos.
- 2026-11-06: la re-auditoría la hace el mismo auditor, solo sobre el diff.
- 2026-11-04: revisión en frío de los briefs de un proyecto grande antes de lanzar una ola. MiniMax Code como cuarta plataforma.
- 2026-10-29: los hallazgos triviales de una auditoría se cierran sin re-auditar.
- 2026-10-18: primera versión multiplataforma de la skill (juicio contra ejecución).
