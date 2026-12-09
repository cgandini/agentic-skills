# Changelog

Una versión por repositorio, con etiquetas de git. Cada `SKILL.md` lleva además su propia versión en el encabezado.

## [Unreleased]

### Agregado

- Skills nuevas: `social-ops`, `story-videos`, `tanda`, `reunion-semanal`, `texto-humano` y `plan-runner`.
- Contrato común de configuración. Los valores de cada persona viven fuera de las skills, en tres lugares: `~/.config/social-ops/postiz.env`, `config.json` en la carpeta de trabajo (`$SOCIAL_OPS_HOME`) y `brands/<slug>/`.
- Cada `SKILL.md` que lee datos propios lleva las secciones "Configuration — what you change" y "First run", y trae su `*.example.json` con valores neutros.
- `social-ops/scripts/doctor.mjs`: revisa la configuración y avisa en castellano qué falta.
- `docs/`: `instalar.md`, `requisitos.md`, `primera-marca.md` y `configuracion.md`.
- `THIRD_PARTY.md` con los componentes de terceros y sus licencias.
- `tools/check-private.mjs` y su prueba: control previo a publicar (términos privados, rutas, correos, teléfonos, IPv4, claves, el marcador de campo pendiente, archivos prohibidos).

### Cambiado

- El `README.md` de la raíz ahora es el índice del repositorio. El de `delegate` pasó a `delegate/README.md`.
- `tanda` ahora arma la lista y deja el envío a mano por defecto (`send_mode: "manual"`).
- `story-videos` queda declarada solo Mac en esta versión.

### No incluido

- Música y `gsap.min.js`: no se redistribuyen. `story-videos/scripts/setup.sh` baja GSAP; la música la ponés vos.

## 1.x (`delegate`)

Según `git log`:

- 2026-12-08: sincronizada con la última versión (sesiones por ola, ciclo de arreglos sin re-auditorías de rutina).
- 2026-11-12: los auditores de nivel 2 proponen mejoras, no solo defectos.
- 2026-11-06: la re-auditoría la hace el mismo auditor, solo sobre el diff.
- 2026-11-04: revisión en frío de los briefs de un proyecto grande antes de lanzar una ola. MiniMax Code como cuarta plataforma.
- 2026-10-29: los hallazgos triviales de una auditoría se cierran sin re-auditar.
- 2026-10-18: primera versión multiplataforma de la skill (juicio contra ejecución).
