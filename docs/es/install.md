# Instalar las skills

Una skill es una carpeta con un archivo `SKILL.md` adentro. Claude Code las lee desde `~/.claude/skills/`. Instalar es dejar la carpeta ahí. No hace falta saber programar.

## Camino 1: pedírselo a Claude Code

Es el que uso yo y el que muestro en el curso.

1. Abrí Claude Code.
2. Escribí: "Instalá la skill `weekly-social` de https://github.com/cgandini/agentic-skills en mi carpeta de skills y decime si quedó".
3. Claude baja el repositorio, copia la carpeta y te avisa. Si algo falla, te dice qué.

Repetí el pedido con cada skill que quieras. Si querés todas, pedí "todas las skills".

## Camino 2: bajar el ZIP

1. Entrá a https://github.com/cgandini/agentic-skills.
2. Tocá el botón verde "Code" y después "Download ZIP".
3. Descomprimí el archivo. En Mac se hace con doble clic.
4. Copiá la carpeta de cada skill (por ejemplo `weekly-social`) adentro de `~/.claude/skills/`. En Mac, en el Finder, usá Ir, "Ir a la carpeta..." y pegá `~/.claude/skills`. Si la carpeta no existe, creala.

## Camino 3: git clone

Para quien ya usa git. En la terminal:

```bash
git clone https://github.com/cgandini/agentic-skills.git
mkdir -p ~/.claude/skills
cp -R agentic-skills/weekly-social ~/.claude/skills/
```

Cambiá `weekly-social` por la skill que quieras.

## Comprobá que funciona

Abrí Claude Code en cualquier carpeta y escribí: "¿Qué skills tenés instaladas?". Tienen que aparecer las que copiaste. Si no aparecen, cerrá Claude Code y abrilo de nuevo.

## Y después

1. Instalá lo que necesitan las skills: [`requirements.md`](requirements.md).
2. Armá tu primera marca: [`first-brand.md`](first-brand.md).
3. Si querés entender qué valores son tuyos: [`configuration.md`](configuration.md).

Si más adelante bajás una versión más nueva, mirá el [`CHANGELOG.md`](../../CHANGELOG.md) para ver qué cambió.

Esta guía también está en inglés: [`docs/en/install.md`](../en/install.md).
