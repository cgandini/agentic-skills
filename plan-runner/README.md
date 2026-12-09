# plan-runner

## Español

Ejecuta un plan de desarrollo grande de punta a punta, fase por fase. Para cada fase arma un mini-plan, la trabaja en su propia rama aislada (un git worktree), la verifica corriendo el programa, la une a una rama del plan y limpia. Al final, une todo a `main` una sola vez.

**Cuándo usarla.** Cuando tenés un plan con varias fases (o querés que Claude lo arme) y querés que se ejecute sin que vos tengas que ir fase por fase. Frases que la activan: "ejecutá el plan", "seguí hasta terminar el plan", "construí esto por fases".

**Qué necesita.** La skill `delegate`: `plan-runner` le pide a `delegate` que redacte los pedidos de cada fase, que audite y que fije cuándo se considera "verificado". Instalá las dos juntas (ver [`docs/es/install.md`](../docs/es/install.md)). Necesitás git y un repositorio donde trabajar. No lleva configuración propia ni claves.

**Qué pasa al final: `AUTO_LAND`.** `delegate` tiene un ajuste llamado `AUTO_LAND`:

- `AUTO_LAND: false` (el valor por defecto): las fases se unen a la rama local del plan, pero no se sube nada, no se borran ramas remotas y no se une a `main`. Al terminar, Claude te muestra el estado verificado y te pregunta una sola vez antes de hacerlo.
- `AUTO_LAND: true`: cuando el plan está verificado, sube las ramas y une a `main` sin preguntar. Activalo solo si confiás en tu propio control de calidad.

Si algo de la verificación no es literalmente cierto, frena y te cuenta, en cualquiera de los dos casos.

**Modos.** Por defecto es interactivo: entre fases te cuenta qué construyó y confirma la dirección de la siguiente. Si le decís "seguí hasta terminar el plan", pasa a modo autónomo: no pregunta entre fases y anota las decisiones en un archivo del plan.

**Skills de terceros, opcionales.** `feature-planner` (escribe el plan si no traés uno) y `layered-design-system` (revisa el diseño si el trabajo tiene pantallas). Si no las tenés, la skill arma el plan a mano y avisa que se saltó esa revisión de diseño.

## English

Runs a large development plan end to end, phase by phase. For each phase it writes a mini-plan, works on it in its own isolated branch (a git worktree), verifies it by running the program, merges it into a plan branch and cleans up. At the end it lands everything on `main` once.

**When to use it.** When you have a plan with several phases (or want Claude to write one) and you want it executed without you stepping through each phase. Phrases that trigger it: "execute the plan", "continue until the plan is finished", "build this in phases".

**What it needs.** The `delegate` skill: `plan-runner` asks `delegate` to write the brief for each phase, to audit, and to define when something counts as "verified". Install both together (see [`docs/en/install.md`](../docs/en/install.md)). You need git and a repository to work in. It has no configuration of its own and no keys.

**What happens at the end: `AUTO_LAND`.** `delegate` has a setting called `AUTO_LAND`:

- `AUTO_LAND: false` (the default): phases merge into the local plan branch, but nothing is pushed, no remote branch is deleted, and nothing lands on `main`. When it finishes, Claude shows you the verified state and asks once before doing any of that.
- `AUTO_LAND: true`: once the plan is verified, it pushes the branches and lands on `main` without asking. Turn it on only if you trust your own quality checks.

In both cases, if any part of the verification is not literally true, it stops and tells you.

**Modes.** Interactive by default: between phases it tells you what it built and confirms the direction of the next one. If you say "continue until the plan is finished", it switches to autonomous mode: no questions between phases, and decisions are logged in a file in the plan folder.

**Optional third-party skills.** `feature-planner` (writes the plan if you do not bring one) and `layered-design-system` (checks the design if the work has screens). Without them, the skill writes the plan by hand and notes that the design check was skipped.
