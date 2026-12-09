# Tu primera marca

Acá armás la carpeta de trabajo y la marca de ejemplo, y comprobás que todo quedó bien. Son unos diez minutos. Si preferís, pedile a Claude Code que haga los pasos 1 a 4 y que te muestre el resultado del paso 6.

## 1. Creá la carpeta de trabajo

Es una carpeta tuya, fuera de las skills. Por ejemplo `~/mis-marcas`. Ahí van tus datos y las piezas de cada semana.

```bash
mkdir -p ~/mis-marcas/brands/mi-marca
```

Cambiá `mi-marca` por un nombre corto, en minúsculas y sin espacios (se llama slug). Si lo cambiás, cambialo igual en todos los comandos de esta página.

## 2. Indicá dónde está

Las skills buscan la carpeta en la variable `SOCIAL_OPS_HOME`. Para que quede fija, agregá esta línea al final de `~/.zshrc`:

```bash
export SOCIAL_OPS_HOME="$HOME/mis-marcas"
```

Cerrá y abrí la Terminal. Para una sola sesión alcanza con escribir esa línea en la Terminal antes de cada comando.

## 3. Copiá los ejemplos

Los comandos suponen que instalaste las skills en `~/.claude/skills/` (ver [`instalar.md`](instalar.md)). Copian la configuración general y el paquete completo de la marca: `brand.json`, `voice.md`, `pillars.md`, `corpus.md`, `competitors.json` y `learnings.md`.

```bash
cp ~/.claude/skills/social-ops/config.example.json ~/mis-marcas/config.json
cp ~/.claude/skills/social-ops/templates/brand-pack/* ~/mis-marcas/brands/mi-marca/
mv ~/mis-marcas/brands/mi-marca/brand.example.json ~/mis-marcas/brands/mi-marca/brand.json
```

Si usás `story-videos`, `tanda` o `reunion-semanal`, copiá también su ejemplo (`stories.example.json`, `outreach.example.json`, `reunion.example.json`) a la carpeta de la marca, sin la palabra `example`.

Las claves y para qué sirve cada una están en [`configuracion.md`](configuracion.md).

## 4. Completá lo que dice `<COMPLETAR`

Abrí cada archivo copiado y reemplazá cada valor que empieza con `<COMPLETAR` por el tuyo. El texto después de los dos puntos dice qué va. Ojo con dos:

- En `config.json`, `brands` lleva el slug de tu marca, el mismo nombre de la carpeta: `["mi-marca"]`.
- En `brand.json`, `slug` lleva ese mismo nombre.

Dejá el resto como está hasta que lo necesites. También podés pedirle a Claude Code: "Completá mi marca con la skill `social-ops`". La skill te hace como máximo 8 preguntas y escribe los archivos.

## 5. Guardá las claves de Postiz

Creá la carpeta y el archivo:

```bash
mkdir -p ~/.config/social-ops
cp ~/.claude/skills/social-ops/postiz.env.example ~/.config/social-ops/postiz.env
chmod 600 ~/.config/social-ops/postiz.env
```

Abrí `~/.config/social-ops/postiz.env` y completá las dos líneas (sus valores salen de tu cuenta de Postiz):

```text
POSTIZ_API_URL=
POSTIZ_API_KEY=
```

Ese archivo está fuera de tu carpeta de trabajo a propósito, para que no se suba ni se comparta por error.

## 6. Corré el control

```bash
node ~/.claude/skills/social-ops/scripts/doctor.mjs
```

Revisa `config.json` y los archivos de cada marca. Si algo falta, te dice en castellano qué y en qué archivo. Corregilo y volvé a correrlo hasta que diga "Todo en orden". Los "Avisos" no frenan: por ejemplo, si `tools.node_path` está vacío y Playwright lo instalaste de forma global, está bien.

## 7. Conectá tus redes

Pedile a Claude Code que corra `postiz.mjs channels` con la skill `social-ops`. Por cada red que aparezca, va su id en `brand.json` (`channels.<red>.postiz_integration_id`) y su `status` pasa de `"planned"` a `"connected"`. Mientras diga `"planned"`, no se programa nada en esa red.

## Y después

Pedile a Claude Code que haga una primera semana con tu marca. Los archivos de la marca (`voice.md`, `pillars.md`) mejoran cuanto más específicos sean: escribilos con tus palabras, no con las de un manual.
