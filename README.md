# agentic-skills

**By Carolina L. Gandini, PhD** — Co-Founder @ [Imagine AI](https://imagineai.space) & Founder @ Padeler  
[LinkedIn](https://www.linkedin.com/in/carolina-gandini/) · [Interactive Guide in Spanish (`imagineai.space/recursos/delegate/`)](https://imagineai.space/recursos/delegate/) · [Raw Specification (`SKILL.md`)](https://imagineai.space/recursos/delegate/SKILL.md)

---

## ES · Qué es esto

Son las skills que uso para llevar las redes de mis marcas con Claude Code. Las armé para el curso de redes con IA y las dejé genéricas: ninguna trae mis marcas, mis cuentas ni mis rutas. Lo tuyo lo cargás vos en tu propia carpeta de trabajo. Desde la v2.1.0 también están las dos que uso para arquitectura: láminas de planos y recorridos en 3D.

| Skill | Qué hace | Para quién | Necesita configuración | Estado |
|---|---|---|---|---|
| [`delegate`](delegate/README.md) | Reparte el trabajo entre un modelo que decide y modelos más baratos que ejecutan | Quien trabaja con agentes de IA en proyectos largos | No | Publicada (v2.0.0) |
| [`plan-runner`](plan-runner/README.md) | Ejecuta un plan de desarrollo por fases, cada una en su rama aislada | Quien programa con agentes y tiene un plan grande | No | Publicada (v2.0.0) |
| [`weekly-social`](weekly-social/README.md) | Flujo semanal de redes: medir, investigar, escribir, producir, revisar, programar en Postiz y verificar | Quien maneja una o varias marcas en redes | Sí | Publicada (v2.0.0) |
| [`screen-stories`](screen-stories/README.md) | Historias de Instagram a partir de grabaciones de pantallas reales (solo Mac en esta versión) | Quien muestra un producto o servicio en pantalla | Sí | Publicada (v2.0.0) |
| [`daily-outreach`](daily-outreach/README.md) | Arma la lista de mensajes del día y espera tu aprobación en el chat. Por defecto vos los enviás a mano | Quien busca clientes por mensajes directos | Sí | Publicada (v2.0.0) |
| [`weekly-meeting`](weekly-meeting/README.md) | La reunión de los lunes: repaso, propuestas, crítica, producción, revisión y programación | Quien planifica la semana de sus marcas | Sí | Publicada (v2.0.0) |
| [`human-text`](human-text/README.md) | Saca de un texto en castellano o en inglés las marcas de escritura de máquina | Quien publica textos escritos con IA | No | Publicada (v2.0.0) |
| [`floor-plans`](floor-plans/README.md) | Láminas de arquitectura (planta, techos, vistas, cortes) y archivos DXF y DWG, en blanco y negro, con el estilo de los legajos municipales de Argentina. Anteproyecto, no reemplaza a una profesional matriculada | Arquitectas, estudios, desarrolladores y constructoras | No | Nueva (v2.1.0) |
| [`plan-to-walkthrough`](plan-to-walkthrough/README.md) | Del plano y unas fotos a un modelo 3D en Blender, imágenes con terminación de foto y un video recorrido, sin que se muevan las paredes. Anteproyecto | Quien muestra o vende un proyecto que todavía no existe | No (necesita Blender) | Nueva (v2.1.0) |

Cada skill tiene su propio `README.md` en castellano y en inglés. Las que dicen "Sí" leen datos tuyos (marca, voz, cuentas, horarios). Esos datos no viven dentro de la skill: están en tu carpeta de trabajo, y cada skill trae un `*.example.json` con valores de ejemplo para empezar.

### Cómo instalarlas

Hay tres caminos. Empezá por el primero.

1. **Pedírselo a Claude Code.** Abrí Claude Code y escribí: "Instalá la skill `weekly-social` de https://github.com/cgandini/agentic-skills en mi carpeta de skills y decime si quedó". Así lo hago yo en el curso.
2. **Bajar el ZIP.** En GitHub, botón verde "Code", "Download ZIP". Descomprimilo y copiá la carpeta de la skill a `~/.claude/skills/`.
3. **Con git.** `git clone https://github.com/cgandini/agentic-skills.git` y copiá la carpeta de la skill a `~/.claude/skills/`.

El paso a paso con más detalle está en [`docs/es/install.md`](docs/es/install.md). Lo que necesitás tener instalado en la compu (Node, Python, ffmpeg y otros) está en [`docs/es/requirements.md`](docs/es/requirements.md).

### Antes de usarlas: qué cambiás vos

Cada persona pone sus valores en tres lugares: los secretos en `~/.config/weekly-social/postiz.env`, la configuración general en `config.json` dentro de tu carpeta de trabajo, y los datos de cada marca en `brands/<marca>/`. Todo está explicado en [`docs/es/configuration.md`](docs/es/configuration.md). Para crear tu primera marca de punta a punta, seguí [`docs/es/first-brand.md`](docs/es/first-brand.md).

Las instrucciones de cada `SKILL.md` están en inglés, para el modelo. Todo lo que lee una persona (READMEs, guías, plantillas y mensajes) existe en castellano rioplatense y en inglés. Las mismas guías en inglés están en [`docs/en/`](docs/en/).

Los componentes de terceros y sus licencias están en [`THIRD_PARTY.md`](THIRD_PARTY.md). Los cambios por versión, en [`CHANGELOG.md`](CHANGELOG.md).

---

## EN · What this is

These are the skills I use to run social media for my brands with Claude Code. I built them for an online course on running social media with AI, and I made them generic: none of them ships with my brands, accounts or paths. You put your own data in your own workspace folder. Since v2.1.0 the two I use for architecture are here too: plan sheets and 3D walkthroughs.

| Skill | What it does | Who it is for | Needs configuration | Status |
|---|---|---|---|---|
| [`delegate`](delegate/README.md) | Splits work between a deciding model and cheaper executing models | People running AI agents on long projects | No | Published (v2.0.0) |
| [`plan-runner`](plan-runner/README.md) | Runs a multi-phase development plan, each phase in its own isolated branch | People coding with agents who have a large plan | No | Published (v2.0.0) |
| [`weekly-social`](weekly-social/README.md) | Weekly social media workflow: measure, research, write, produce, review, schedule in Postiz, verify | People running one or more brands on social media | Yes | Published (v2.0.0) |
| [`screen-stories`](screen-stories/README.md) | Instagram stories built from real screen recordings (Mac only in this version) | People who show a product or service on screen | Yes | Published (v2.0.0) |
| [`daily-outreach`](daily-outreach/README.md) | Builds the day's outreach list and waits for your approval in the chat. By default you send the messages by hand | People who look for clients through direct messages | Yes | Published (v2.0.0) |
| [`weekly-meeting`](weekly-meeting/README.md) | The Monday meeting: review, proposals, critique, production, review and scheduling | People planning the week for their brands | Yes | Published (v2.0.0) |
| [`human-text`](human-text/README.md) | Removes machine-writing patterns from Spanish or English text | People who publish AI-assisted writing | No | Published (v2.0.0) |
| [`floor-plans`](floor-plans/README.md) | Architectural sheets (plan, roof plan, elevations, sections) and DXF and DWG files, in black and white, in the style of Argentine municipal sets. Preliminary design; it does not replace a licensed architect | Architects, studios, developers and builders | No | New (v2.1.0) |
| [`plan-to-walkthrough`](plan-to-walkthrough/README.md) | From a floor plan and a few photos to a 3D model in Blender, photographic stills and a walkthrough video, without the walls moving. Preliminary design | People who show or sell a project that does not exist yet | No (needs Blender) | New (v2.1.0) |

### Install

Three ways, simplest first.

1. **Ask Claude Code.** Open Claude Code and type: "Install the `weekly-social` skill from https://github.com/cgandini/agentic-skills into my skills folder and tell me if it worked".
2. **Download the ZIP.** On GitHub, green "Code" button, "Download ZIP". Unzip it and copy the skill folder to `~/.claude/skills/`.
3. **With git.** `git clone https://github.com/cgandini/agentic-skills.git` and copy the skill folder to `~/.claude/skills/`.

Each `SKILL.md` has a table titled "Configuration" (what you change) that lists every value you set, and that table is the source of truth.

Each skill has its own `README.md` in Spanish and English. Step-by-step guides: [`docs/en/install.md`](docs/en/install.md), [`docs/en/requirements.md`](docs/en/requirements.md), [`docs/en/first-brand.md`](docs/en/first-brand.md) and [`docs/en/configuration.md`](docs/en/configuration.md). The same guides in Spanish are in [`docs/es/`](docs/es/).

Third-party components and licenses are in [`THIRD_PARTY.md`](THIRD_PARTY.md). Changes by version are in [`CHANGELOG.md`](CHANGELOG.md).

---

## License

Released under the [MIT License](./LICENSE).  
Copyright (c) 2026 Carolina L. Gandini, [Imagine AI](https://imagineai.space).
