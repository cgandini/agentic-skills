# Qué cambiás vos

Ninguna skill trae nombres, cuentas, rutas ni precios de nadie. Todo lo que es tuyo vive en tres lugares, y nunca dentro de la skill.

La fuente de verdad es el `SKILL.md` de cada skill: tiene una tabla "Configuration" (qué cambiás vos) con cada clave, el archivo donde va, para qué sirve y un ejemplo. Si esta página y esa tabla dicen algo distinto, vale la tabla. Los valores que te toca completar dicen `COMPLETAR / FILL IN`. Si ves un nombre propio, una ruta o una cuenta ajena en una skill, es un error: avisá.

## Lugar 1: secretos

Archivo `~/.config/weekly-social/postiz.env`, fuera de tu carpeta de trabajo.

| Variable | Para qué |
|---|---|
| `POSTIZ_API_URL` | Dirección de la API de tu Postiz |
| `POSTIZ_API_KEY` | Tu clave de la API |

## Lugar 2: `config.json` en tu carpeta de trabajo (`$WEEKLY_SOCIAL_HOME`)

| Clave | Para qué | Ejemplo |
|---|---|---|
| `owner_name` | Cómo te nombran los informes | "Juan" |
| `language` | Idioma de los informes, del chat y de las plantillas. Si empieza con "es" se usa castellano; si no, inglés; si falta, castellano | "es-AR", "en" |
| `timezone` | Zona horaria de los horarios de publicación | "America/Argentina/Buenos_Aires" |
| `brands` | Lista de marcas activas. El ejemplo trae un `COMPLETAR`: cambialo por el slug de tu marca, igual que su carpeta en `brands/` | ["mi-marca"] |
| `shared_dir` | Carpeta común a varias marcas, si tenés más de una | "../shared" |
| `music.dir` | Carpeta con tu música | "music/" |
| `music.log` | Registro de qué pista usaste | "music/music-log.csv" |
| `models.design`, `models.production`, `models.research`, `models.audit` | Qué modelo usa cada tipo de agente | "opus", "sonnet", "sonnet", "opus" |
| `effort.design` | Nivel de esfuerzo para diseño | "high" |
| `tools.node_path` | Dónde está Playwright. Dejalo en `null` si lo instalaste de forma global (`npm install -g playwright`) | null, o una ruta |
| `tools.chrome_bin` | Navegador sin ventana para grabar | una ruta |
| `postiz.calls_per_hour`, `postiz.reads_per_day` | Topes de llamadas a Postiz | 30, 25 |
| `browser.lock_file`, `browser.lock_minutes` | Turno del navegador compartido entre tareas | "outreach/.browser-lock", 60 |

## Lugar 3: carpeta de cada marca, `brands/<slug>/`

| Archivo | Quién lo usa | Qué lleva |
|---|---|---|
| `brand.json` | `weekly-social` y las demás | `slug`, `name`, `status`, `language`, `register`, `emoji_policy`, `hashtags`, `cadence` (publicaciones y historias por semana, días, horas, huecos reservados), `channels.<red>` (usuario, id de integración en Postiz, estado: `planned`, `pending` o `connected`, y `handle_check`), `reel`, `feed.cover_keep_clear` (esquinas que tapa la grilla de Instagram, en px), `design_system`, `forbidden`, `forbidden_terms`, `cta`, `media_host` |
| `stories.json` | `screen-stories` | Tipografías, colores y formato de tus historias. El detalle está en `screen-stories/references/brand-config.md` |
| `outreach.json` | `daily-outreach` | Por red: cuenta, tope diario, navegador, y `send_mode` ("manual" por defecto, o "browser"); esperas entre mensajes, mínimo de seguidores, archivo de reglas, máximo de tandas por día |
| `meeting.json` | `weekly-meeting` | Biblia y voz de la marca, carpeta de la semana, si hay blog, bloques de la reunión (blog, redes, pauta, financiación, web), agentes, título de la sesión |
| `voice.md` y `pillars.md` | `weekly-social`, `weekly-meeting`, `human-text` | Tu voz y tus temas, escritos con tus palabras |

## Cómo se completa

1. Copiá el `*.example.json` de la skill a su lugar sin la palabra `example`.
2. Reemplazá cada `<COMPLETAR / FILL IN: ...>` con tu valor. El texto después de los dos puntos dice qué va. En las plantillas `.md` el marcador lleva corchetes: `[COMPLETAR / FILL IN: ...]`.
3. Corré `node <carpeta de weekly-social>/scripts/doctor.mjs`. Si falta algo, te dice qué y dónde.

JSON no admite comentarios, por eso la explicación de cada clave está en la tabla del `SKILL.md` y en esta página.

## Sobre `daily-outreach`

Por defecto `daily-outreach` arma la lista y vos mandás cada mensaje a mano (`send_mode: "manual"`). Existe el modo `"browser"`, que envía desde el navegador, pero cada red tiene condiciones de uso propias y pueden prohibir la automatización. Leé las de cada red antes de activarlo. Es tu cuenta y tu decisión.

Esta guía también está en inglés: [`docs/en/configuration.md`](../en/configuration.md).
