# agentic-skills

**By Carolina L. Gandini, PhD** — Co-Founder @ [Imagine AI](https://imagineai.space) & Founder @ Padeler  
[LinkedIn](https://www.linkedin.com/in/carolina-gandini/) · [Interactive Guide in Spanish (`imagineai.space/recursos/delegate/`)](https://imagineai.space/recursos/delegate/) · [Raw Specification (`SKILL.md`)](https://imagineai.space/recursos/delegate/SKILL.md)

---

## ES · Qué es esto

Son las skills que uso para llevar las redes de mis marcas con Claude Code. Las armé para el curso de redes con IA y las dejé genéricas: ninguna trae mis marcas, mis cuentas ni mis rutas. Lo tuyo lo cargás vos en tu propia carpeta de trabajo.

| Skill | Qué hace | Para quién | Necesita configuración | Estado |
|---|---|---|---|---|
| [`delegate`](delegate/README.md) | Reparte el trabajo entre un modelo que decide y modelos más baratos que ejecutan | Quien trabaja con agentes de IA en proyectos largos | No | Publicada |
| [`plan-runner`](plan-runner/) | Ejecuta un plan de desarrollo por fases, cada una en su rama aislada | Quien programa con agentes y tiene un plan grande | No | En preparación |
| [`social-ops`](social-ops/) | Flujo semanal de redes: medir, investigar, escribir, producir, revisar, programar en Postiz y verificar | Quien maneja una o varias marcas en redes | Sí | En preparación |
| [`story-videos`](story-videos/) | Historias de Instagram a partir de grabaciones de pantallas reales (solo Mac en esta versión) | Quien muestra un producto o servicio en pantalla | Sí | En preparación |
| [`tanda`](tanda/) | Arma la lista de mensajes del día y espera tu aprobación en el chat. Por defecto vos los enviás a mano | Quien busca clientes por mensajes directos | Sí | En preparación |
| [`reunion-semanal`](reunion-semanal/) | La reunión de los lunes: repaso, propuestas, crítica, producción, revisión y programación | Quien planifica la semana de sus marcas | Sí | En preparación |
| [`texto-humano`](texto-humano/) | Saca de un texto en castellano las marcas de escritura de máquina | Quien publica textos escritos con IA | No | En preparación |

Las que dicen "Sí" leen datos tuyos (marca, voz, cuentas, horarios). Esos datos no viven dentro de la skill: están en tu carpeta de trabajo, y cada skill trae un `*.example.json` con valores de ejemplo para empezar.

### Cómo instalarlas

Hay tres caminos. Empezá por el primero.

1. **Pedírselo a Claude Code.** Abrí Claude Code y escribí: "Instalá la skill `social-ops` de https://github.com/cgandini/agentic-skills en mi carpeta de skills y decime si quedó". Así lo hago yo en el curso.
2. **Bajar el ZIP.** En GitHub, botón verde "Code", "Download ZIP". Descomprimilo y copiá la carpeta de la skill a `~/.claude/skills/`.
3. **Con git.** `git clone https://github.com/cgandini/agentic-skills.git` y copiá la carpeta de la skill a `~/.claude/skills/`.

El paso a paso con más detalle está en [`docs/instalar.md`](docs/instalar.md). Lo que necesitás tener instalado en la compu (Node, Python, ffmpeg y otros) está en [`docs/requisitos.md`](docs/requisitos.md).

### Antes de usarlas: qué cambiás vos

Cada persona pone sus valores en tres lugares: los secretos en `~/.config/social-ops/postiz.env`, la configuración general en `config.json` dentro de tu carpeta de trabajo, y los datos de cada marca en `brands/<marca>/`. Todo está explicado en [`docs/configuracion.md`](docs/configuracion.md). Para crear tu primera marca de punta a punta, seguí [`docs/primera-marca.md`](docs/primera-marca.md).

Las instrucciones de cada `SKILL.md` están en inglés. La documentación, los ejemplos y los mensajes de error están en castellano.

Los componentes de terceros y sus licencias están en [`THIRD_PARTY.md`](THIRD_PARTY.md). Los cambios por versión, en [`CHANGELOG.md`](CHANGELOG.md).

---

## EN · What this is

These are the skills I use to run social media for my brands with Claude Code. I built them for an online course on running social media with AI, and I made them generic: none of them ships with my brands, accounts or paths. You put your own data in your own workspace folder.

| Skill | What it does | Who it is for | Needs configuration | Status |
|---|---|---|---|---|
| [`delegate`](delegate/README.md) | Splits work between a deciding model and cheaper executing models | People running AI agents on long projects | No | Published |
| [`plan-runner`](plan-runner/) | Runs a multi-phase development plan, each phase in its own isolated branch | People coding with agents who have a large plan | No | In preparation |
| [`social-ops`](social-ops/) | Weekly social media workflow: measure, research, write, produce, review, schedule in Postiz, verify | People running one or more brands on social media | Yes | In preparation |
| [`story-videos`](story-videos/) | Instagram stories built from real screen recordings (Mac only in this version) | People who show a product or service on screen | Yes | In preparation |
| [`tanda`](tanda/) | Builds the day's outreach list and waits for your approval in the chat. By default you send the messages by hand | People who look for clients through direct messages | Yes | In preparation |
| [`reunion-semanal`](reunion-semanal/) | The Monday meeting: review, proposals, critique, production, review and scheduling | People planning the week for their brands | Yes | In preparation |
| [`texto-humano`](texto-humano/) | Removes machine-writing patterns from Spanish text | People who publish AI-assisted writing | No | In preparation |

### Install

Three ways, simplest first.

1. **Ask Claude Code.** Open Claude Code and type: "Install the `social-ops` skill from https://github.com/cgandini/agentic-skills into my skills folder and tell me if it worked".
2. **Download the ZIP.** On GitHub, green "Code" button, "Download ZIP". Unzip it and copy the skill folder to `~/.claude/skills/`.
3. **With git.** `git clone https://github.com/cgandini/agentic-skills.git` and copy the skill folder to `~/.claude/skills/`.

The guides in `docs/` are in Spanish. Each `SKILL.md` has a table titled "Configuration" (what you change) that lists every value you set, and that table is the source of truth.

Third-party components and licenses are in [`THIRD_PARTY.md`](THIRD_PARTY.md).

---

## License

Released under the [MIT License](./LICENSE).  
Copyright (c) 2026 Carolina L. Gandini, [Imagine AI](https://imagineai.space).
