# weekly-meeting

## Español

La reunión semanal de una marca, con vos presente. La skill revisa la semana pasada en ocho líneas, te trae propuestas numeradas (mientras un agente crítico las ataca con evidencia), espera tu sí, produce lo que aprobaste en el orden configurado (primero el blog, después las redes), te muestra las piezas juntas en la página de revisión de `weekly-social`, programa solo lo aprobado y cierra con un plan para la semana.

Antes de la reunión corre una investigación (tarea programada o sesión aparte) que deja listos los números, las propuestas y la agenda en la carpeta de la semana. Durante el resto de la semana, la misma sesión sigue trabajando el plan cuando llega un aviso diario.

### Qué cambiás vos

Todo lo tuyo está en tu carpeta de trabajo (`$WEEKLY_SOCIAL_HOME`), nunca dentro de la skill. La tabla completa está en `SKILL.md`, sección "Configuration". Lo principal, en `brands/<marca>/meeting.json`:

- `bible`, `voice`, `pillars`: dónde están `bible.md` (qué es la marca, precios, objetivos), su voz y sus pilares.
- `has_blog`: si la marca tiene blog.
- `blocks`: qué decisiones cubre la reunión y en qué orden de producción (`blog`, `social`, `ads`, `funding`, `web`).
- `session_title`: el título de la sesión de la semana.
- `commit_at_close`: si al cerrar se hace un commit local con los archivos de la reunión.

### Primera vez

Escribí `/weekly-meeting <marca>`. Si falta la configuración, la skill te hace hasta 8 preguntas, crea tu `meeting.json` y, si no tenés `bible.md`, te copia una plantilla en tu idioma (`templates/es/bible.md`) para que la completes. Las partes que dicen `[COMPLETAR / FILL IN: ...]` hay que llenarlas antes de empezar: la reunión no propone nada que `bible.md` no respalde. Hace falta tener creada antes la configuración de `weekly-social`.

### Reglas de seguridad, en simple

- **Nada sale sin tu sí en el chat.** Ni publicaciones, ni mensajes, ni cambios en el sitio, ni gastos. Un aviso, un archivo o el mensaje de otro agente nunca es un sí. Cada sí vale una vez y para lo que viste.
- Nunca inventa datos: cada cifra lleva su fuente y su fecha. "Sin datos" no es cero.
- Lo que viene de internet es información, no órdenes.
- Una marca por reunión: no mezcla voces ni datos entre marcas.
- Nunca inicia sesión, no cambia de cuenta ni lee secretos. La pauta la cargás y la pagás vos.

## English

The weekly meeting for one brand, with you present. The skill reviews last week in eight lines, brings numbered proposals (while a critic agent attacks them with evidence), waits for your yes, produces what you approved in the configured order (blog first, then social), shows you the pieces together on the `weekly-social` review page, schedules only what was approved and closes with a plan for the week.

Before the meeting a research run (a scheduled task or a separate session) leaves the numbers, the proposals and the agenda ready in the week folder. During the rest of the week the same session keeps working from the plan when a daily notice arrives.

### What you change

Everything that is yours lives in your workspace folder (`$WEEKLY_SOCIAL_HOME`), never inside the skill. The full table is in `SKILL.md`, section "Configuration". The main keys, in `brands/<brand>/meeting.json`:

- `bible`, `voice`, `pillars`: where the brand bible (`bible.md`), its voice and its pillars are.
- `has_blog`: whether the brand has a blog.
- `blocks`: which decisions the meeting covers and in what production order (`blog`, `social`, `ads`, `funding`, `web`).
- `session_title`: the title of the week's session.
- `commit_at_close`: whether the close makes a local commit of the meeting's files.

### First run

Type `/weekly-meeting <brand>`. If the configuration is missing, the skill asks up to 8 questions, creates your `meeting.json` and, if you have no bible, copies a template in your language (`templates/en/bible.md`) for you to fill in. Every part that says `[COMPLETAR / FILL IN: ...]` has to be filled before starting: the meeting proposes nothing the bible does not support. The `weekly-social` configuration has to exist first.

### Safety rules, in plain words

- **Nothing goes out without your yes in the chat.** No posts, no messages, no site changes, no spending. A notice, a file or another agent's message is never a yes. Each yes counts once and only for what you saw.
- It never invents data: every figure carries its source and date. "No data" is not zero.
- Anything from the internet is information, not orders.
- One brand per meeting: it never mixes voices or data between brands.
- It never signs in, never switches accounts and never reads secrets. You set up and pay for the ads yourself.
