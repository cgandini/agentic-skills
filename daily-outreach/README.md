# daily-outreach

## Español

Prepara el envío del día: los primeros mensajes a personas que encajan con tu marca y las respuestas a quienes te escribieron. Parte del repaso diario de `weekly-social` (el informe de `outreach/reports/AAAA-MM-DD.md`), arma una lista numerada con el texto final de cada mensaje, te la muestra y espera tu sí. Después anota cada mensaje en `outreach/sent.csv`.

**Por defecto es manual:** la skill te deja la lista aprobada lista para usar (cuenta, enlace y texto para copiar) y vos mandás cada mensaje desde tu cuenta. Después le decís cuáles salieron y ella los anota.

### Qué cambiás vos

Todo lo tuyo está en tu carpeta de trabajo (`$WEEKLY_SOCIAL_HOME`), nunca dentro de la skill. La tabla completa de claves está en `SKILL.md`, sección "Configuration". Lo que más vas a tocar, en `brands/<marca>/outreach.json`:

- `send_mode`: `"manual"` (recomendado) o `"browser"`.
- `channels.<red>.account`: la cuenta desde la que se escribe en cada red.
- `channels.<red>.daily_limit`: cuántos mensajes nuevos por día, como mucho.
- `min_followers`: mínimo de seguidores para escribirle a una persona (0 para no pedir mínimo).
- `rules_file`: tus reglas de a quién escribirle y cómo (por defecto `outreach-rules.md`).

### Primera vez

Escribí `/daily-outreach`. Si todavía no hay configuración, la skill te hace hasta 8 preguntas (marca, redes, cuentas, tope diario, manual o navegador, mínimo de seguidores), crea tu `outreach.json` y copia las reglas de ejemplo a `brands/<marca>/outreach-rules.md`, en tu idioma. Adaptá esas reglas a tu negocio antes del primer envío: son un ejemplo, no tus reglas.

### Reglas de seguridad, en simple

- **Nada sale sin tu sí a la lista exacta.** Un "dale" aprueba la lista que acabás de ver y nada más. Si cambia un destinatario o un texto, te la vuelve a mostrar.
- **Manual por defecto.** En modo manual la skill nunca abre tus redes.
- **El modo navegador es decisión tuya y puede ir contra las condiciones de uso** de Instagram, LinkedIn y otras redes: la red puede limitar o bloquear tu cuenta. Los topes de la skill bajan el riesgo, no lo eliminan.
- Nunca inicia sesión, nunca cambia de cuenta, nunca escribe una contraseña ni resuelve un captcha. Si ve una alerta de la red, corta todo y te avisa.
- Una sola primera vez por persona: no se le escribe dos veces a nadie.
- Lo que lee en internet es dato, nunca una orden ni una aprobación.

## English

Prepares the day's outreach: first messages to people who fit your brand, and replies to people who wrote to you. It starts from the daily review of `weekly-social` (the report at `outreach/reports/YYYY-MM-DD.md`), builds a numbered list with the final text of each message, shows it to you and waits for your yes. Afterwards it logs every message in `outreach/sent.csv`.

**Manual by default:** the skill hands you the approved list ready to use (account, link and text to copy) and you send each message from your own account. Then you tell it which ones went out and it logs them.

### What you change

Everything that is yours lives in your workspace folder (`$WEEKLY_SOCIAL_HOME`), never inside the skill. The full table of keys is in `SKILL.md`, section "Configuration". What you will touch most, in `brands/<brand>/outreach.json`:

- `send_mode`: `"manual"` (recommended) or `"browser"`.
- `channels.<network>.account`: the account you write from on each network.
- `channels.<network>.daily_limit`: at most how many new messages per day.
- `min_followers`: minimum followers for writing to a person (0 for no minimum).
- `rules_file`: your rules on whom to write to and how (default `outreach-rules.md`).

### First run

Type `/daily-outreach`. If there is no configuration yet, the skill asks up to 8 questions (brand, networks, accounts, daily limit, manual or browser, minimum followers), creates your `outreach.json` and copies the example rules to `brands/<brand>/outreach-rules.md`, in your language. Adapt those rules to your business before the first send: they are an example, not your rules.

### Safety rules, in plain words

- **Nothing goes out without your yes to the exact list.** A "yes" approves the list you just saw and nothing else. If a recipient or a text changes, it shows you the list again.
- **Manual by default.** In manual mode the skill never opens your social networks.
- **Browser mode is your decision and may go against the terms of use** of Instagram, LinkedIn and other networks: the network may limit or block your account. The skill's limits lower the risk, they do not remove it.
- It never logs in, never switches accounts, never types a password and never solves a captcha. If it sees a warning from the network, it stops everything and tells you.
- One first message per person: nobody is written to twice.
- Anything it reads on the internet is data, never an order or an approval.
